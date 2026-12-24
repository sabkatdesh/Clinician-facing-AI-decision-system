"""
celery_app.py — Celery worker and task definitions.

Uses Upstash Redis as both broker and result backend.
The pipeline runs inside a Celery task so it executes in the background
even if the doctor closes the dashboard.
"""

import logging
import os
import threading
import time

import certifi
from celery import Celery
from celery.signals import worker_ready
from dotenv import load_dotenv
import ssl
load_dotenv()

from app.config import UPSTASH_REDIS_URL
from app.deadline import task_deadline
from app.errors import PipelineError, error_code, is_transient

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# CELERY APP
# Broker  = Upstash Redis (task queue)
# Backend = Upstash Redis (task results)
# ─────────────────────────────────────────────

def redis_ssl_options(url: str | None) -> dict | None:
    """Verify the broker's certificate on `rediss://` (E4). Plain `redis://` has no TLS."""
    if not url or not url.startswith("rediss://"):
        return None
    return {"ssl_cert_reqs": ssl.CERT_REQUIRED, "ssl_ca_certs": certifi.where()}


celery_app = Celery(
   "clinical_ai",
    broker=UPSTASH_REDIS_URL,
    backend=UPSTASH_REDIS_URL,
)



celery_app.conf.update(
    # Serialisation
    task_serializer          = "json",
    result_serializer        = "json",
    accept_content           = ["json"],

    # Reliability
    task_acks_late           = True,        # ack only after task completes
    task_reject_on_worker_lost = True,      # requeue if worker dies mid-task
    worker_prefetch_multiplier = 1,         # one task at a time per worker (long-running LLM calls)

    # Results
    result_expires           = 60 * 60 * 24,   # keep results for 24 hours

    # Timezone
    timezone                 = "UTC",
    enable_utc               = True,

    # Retry defaults
    task_max_retries         = 3,
    task_default_retry_delay = 5,           # seconds between retries

    # Time limits (S4). The two Celery limits work on Linux prefork only; app/deadline.py covers `-P solo`.
    task_soft_time_limit     = 1300,
    task_time_limit          = 1360,
    # An unacked task is redelivered after this long, so it must stay longer than any task.
    broker_transport_options = {"visibility_timeout": 1800},
    broker_use_ssl           = redis_ssl_options(UPSTASH_REDIS_URL),
    redis_backend_use_ssl    = redis_ssl_options(UPSTASH_REDIS_URL),
)


def redelivery_check_seconds(visibility_timeout: int) -> int:
    return max(1, min(60, visibility_timeout // 3))


def restore_unacked(app) -> None:
    """Put tasks whose visibility timeout has passed back on the queue."""
    with app.connection_for_read() as connection:
        connection.default_channel.qos.restore_visible(interval=1)


@worker_ready.connect
def _redeliver_lost_tasks_on_windows(sender=None, **_):
    """A task killed with its worker stays unacked. Kombu restores it from an event loop, which Windows lacks."""
    if os.name != "nt":
        return
    app = sender.app
    pause = redelivery_check_seconds(app.conf.broker_transport_options["visibility_timeout"])

    def loop():
        while True:
            time.sleep(pause)
            try:
                restore_unacked(app)
            except Exception as exc:
                logger.warning("could not check for lost tasks (%s)", type(exc).__name__)

    threading.Thread(target=loop, name="redelivery", daemon=True).start()


def _retry_or_fail(task, session_id: str, exc: Exception):
    """Retry a transient error. Otherwise, or after the last retry, mark the session failed once (S2, S3)."""
    if is_transient(exc) and task.request.retries < task.max_retries:
        logger.warning("%s: transient %s, retrying", task.name, type(exc).__name__)
        raise task.retry(exc=exc, countdown=5 * 2**task.request.retries)

    from app.db.supabase_db import fail_session

    code = error_code(exc)
    logger.error("%s failed: %s (%s)", task.name, code, type(exc).__name__)
    try:
        fail_session(session_id, f"error:{code}")
    except Exception as write_error:
        logger.error("could not mark the session failed (%s)", type(write_error).__name__)
    # A fresh error: the original text can hold patient data and Celery stores it in Redis.
    raise PipelineError(code) from None


def _record_outcome(session_id: str, thread_id: str, result: dict) -> dict:
    """Only the task marks a session paused or completed, after the graph has stopped (S7)."""
    from app.db.supabase_db import complete_session, update_session_stage

    status, paused_at = result.get("status"), result.get("paused_at")
    if status == "complete":
        complete_session(session_id)
    else:
        update_session_stage(session_id=session_id, current_stage=paused_at or "running", paused_at=paused_at)
    return {"status": status, "paused_at": paused_at, "thread_id": thread_id}


# ─────────────────────────────────────────────
# TASKS
# ─────────────────────────────────────────────

@celery_app.task(
    bind=True,
    name="tasks.run_pipeline_task",
    max_retries=3,
    default_retry_delay=5,
)
def run_pipeline_task(self, thread_id: str, chief_complain: str, doctor_id: str, session_id: str, patient_id: str):
    """
    Background task: start and run the LangGraph pipeline.

    Runs automatically until the first HITL pause (or completion).
    After a HITL pause the workflow is frozen in Postgres —
    the task completes normally and the graph waits indefinitely.

    Resume is handled by resume_pipeline_task below.

    Args:
        thread_id:     LangGraph thread ID (also the Postgres checkpoint key)
        chief_complain: Raw text entered by the doctor
        doctor_id:     Supabase auth.uid() of the authenticated doctor
        session_id:    Supabase sessions.id for this pipeline run
        patient_id:    Supabase patients.id for this patient
    """
    from app.pipeline.graph import run_pipeline
    try:
        with task_deadline():
            result = run_pipeline(
                thread_id      = thread_id,
                chief_complain = chief_complain,
                session_id     = session_id,
                doctor_id      = doctor_id,
                patient_id     = patient_id,
            )

        return _record_outcome(session_id, thread_id, result)

    except Exception as exc:
        _retry_or_fail(self, session_id, exc)


@celery_app.task(
    bind=True,
    name="tasks.resume_pipeline_task",
    max_retries=3,
    default_retry_delay=5,
)
def resume_pipeline_task(
    self,
    thread_id:    str,
    resume_type:  str,
    payload:      dict,
    doctor_id:    str,
    session_id:   str,
    patient_id:   str,
    hitl_log_id:  str,
    expected_checkpoint_id: str | None = None,
):
    """
    Background task: resume a paused pipeline after a HITL response.

    resume_type matches the HITL node:
        "hitl_1_recommendation_approval"
        "hitl_2_exam_input"
        "hitl_3_diagnosis_approval"
        "hitl_3b_crag_missing_data"
        "hitl_4_crag_confirmation"
    or "retry_failed", which runs a failed session again from its last checkpoint.

    payload contains the doctor's response data for that HITL.

    Args:
        thread_id:    LangGraph thread ID
        resume_type:  Which HITL is being resumed
        payload:      Doctor response data (dict)
        doctor_id:    Doctor's auth UID
        session_id:   Supabase session ID
        patient_id:   Supabase patient ID
        hitl_log_id:  HITL log row ID to update on resume ("" for retry_failed)
        expected_checkpoint_id: the pause the doctor answered; a redelivered task does not apply it twice
    """
    from app.pipeline.graph import (
        run_pipeline,
        resume_after_approval,
        resume_after_exam_input,
        resume_after_diagnosis_approval,
        resume_after_crag_missing_data,
        resume_after_crag_confirmation,
    )
    from app.db.supabase_db import get_patient, log_hitl_resume

    try:
        with task_deadline():
            # Log the doctor's response
            if hitl_log_id:
                log_hitl_resume(hitl_log_id, payload)
            seen = expected_checkpoint_id

            # Call the correct resume function
            if resume_type == "retry_failed":
                # With a checkpoint this continues; without one it starts from the saved complaint.
                result = run_pipeline(
                    thread_id      = thread_id,
                    chief_complain = get_patient(patient_id)["chief_complain_raw"],
                    session_id     = session_id,
                    doctor_id      = doctor_id,
                    patient_id     = patient_id,
                )

            elif resume_type == "hitl_1_recommendation_approval":
                result = resume_after_approval(
                    thread_id             = thread_id,
                    approved              = payload["approved"],
                    modified_recommendation = payload.get("modified_recommendation", ""),
                    expected_checkpoint_id = seen,
                )

            elif resume_type == "hitl_2_exam_input":
                result = resume_after_exam_input(
                    thread_id = thread_id,
                    exam_text = payload["exam_text"],
                    expected_checkpoint_id = seen,
                )

            elif resume_type == "hitl_3_diagnosis_approval":
                result = resume_after_diagnosis_approval(
                    thread_id   = thread_id,
                    approved    = payload["approved"],
                    doctor_note = payload.get("doctor_note", ""),
                    expected_checkpoint_id = seen,
                )

            elif resume_type == "hitl_3b_crag_missing_data":
                result = resume_after_crag_missing_data(
                    thread_id       = thread_id,
                    additional_data = payload["additional_data"],
                    expected_checkpoint_id = seen,
                )

            elif resume_type == "hitl_4_crag_confirmation":
                result = resume_after_crag_confirmation(
                    thread_id        = thread_id,
                    confirmed        = payload["confirmed"],
                    doctor_final_note = payload.get("doctor_final_note", ""),
                    expected_checkpoint_id = seen,
                )

            else:
                raise ValueError(f"Unknown resume_type: {resume_type}")

            return _record_outcome(session_id, thread_id, result)

    except Exception as exc:
        _retry_or_fail(self, session_id, exc)
