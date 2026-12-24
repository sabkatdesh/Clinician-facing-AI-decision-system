"""What the two tasks write after the graph stops, and how retry_failed restarts a run."""

import pytest

import app.db.supabase_db as db
import app.pipeline.graph as graph
from app.worker.celery_app import resume_pipeline_task, run_pipeline_task


@pytest.fixture
def writes(monkeypatch):
    written: list[tuple] = []
    monkeypatch.setattr(db, "update_session_stage", lambda **kwargs: written.append(("stage", kwargs["paused_at"])))
    monkeypatch.setattr(db, "complete_session", lambda session_id: written.append(("completed", session_id)))
    monkeypatch.setattr(db, "fail_session", lambda session_id, error: written.append(("failed", error)))
    monkeypatch.setattr(db, "get_patient", lambda patient_id: {"chief_complain_raw": "synthetic complaint"})
    monkeypatch.setattr(db, "log_hitl_resume", lambda *a: written.append(("hitl", a[0])))
    return written


def test_retry_failed_uses_the_saved_complaint(monkeypatch, writes):
    seen = []
    result = {"status": "paused", "paused_at": "hitl_2_exam_input"}
    monkeypatch.setattr(graph, "run_pipeline", lambda **kwargs: seen.append(kwargs) or result)

    resume_pipeline_task.apply(args=("thread-1", "retry_failed", {}, "doctor-1", "session-1", "patient-1", ""))

    assert seen[0]["chief_complain"] == "synthetic complaint"
    assert writes == [("stage", "hitl_2_exam_input")]  # no HITL row for a retry


def test_a_completed_run_is_marked_completed(monkeypatch, writes):
    monkeypatch.setattr(graph, "run_pipeline", lambda **kwargs: {"status": "complete", "paused_at": None})

    run_pipeline_task.apply(args=("thread-1", "synthetic", "doctor-1", "session-1", "patient-1"))

    assert writes == [("completed", "session-1")]
