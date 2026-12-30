"""
server.py — FastAPI application.

Endpoints:
  Auth
    POST /auth/signup          — register a new doctor
    POST /auth/login           — login, returns JWT
    GET  /auth/me              — current doctor profile

  Pipeline
    POST /pipeline/start       — start a new pipeline run
    POST /pipeline/resume/{thread_id} — resume a paused HITL
    GET  /pipeline/state/{thread_id}  — current state + pause point

  Sessions
    GET  /sessions             — all sessions for authenticated doctor
    GET  /sessions/{thread_id} — single session detail

  Patients
    GET  /patients             — all patients for authenticated doctor
    GET  /patients/{patient_id} — single patient + session history
    GET  /patients/{patient_id}/reports — all final reports for a patient
"""

import base64
import binascii
import logging
import os
import uuid
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Depends, Header, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv
load_dotenv()

from supabase import create_client, Client
from supabase_auth.errors import AuthRetryableError
from app.clinical import ranges
from app.llm import lab_photo
from app.pipeline.diagnosis.answers import check as check_answer
from app.pipeline.diagnosis.intake import IntakeForm
from app.db.supabase_db import (
    signup_doctor,
    login_doctor,
    get_doctor_profile,
    create_patient,
    get_patient,
    get_doctor_patients,
    delete_patient,
    create_session,
    get_session_by_thread,
    get_doctor_sessions,
    update_session_task_id,
    log_hitl_pause,
    log_hitl_resume,
    park_session,
    get_parked,
    get_final_report,
    get_patient_reports,
    delete_session,
    claim_session,
    release_claim,
)
from app.worker.celery_app import run_pipeline_task, resume_pipeline_task
from app.pipeline.graph import get_pipeline_state
from app.config import SUPABASE_URL, SUPABASE_ANON_KEY, allowed_origins, lab_photo_enabled
from app.errors import is_transient, user_message

logger = logging.getLogger(__name__)

RETRY_FAILED = "retry_failed"
AWAIT_REPORT = "hitl_3b_await_report"
QUESTIONS = "hitl_3b_missing_data"

app = FastAPI(
    title       = "Clinical AI Platform",
    description = "Multi-doctor clinical decision support system",
    version     = "1.0.0",
)

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
async def serve_frontend():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=False,  # the frontend sends a Bearer token, not cookies
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────────────────
# AUTH HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _get_anon_client() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)


async def get_current_doctor(authorization: str = Header(...)) -> dict:
    """
    FastAPI dependency — validates the Bearer JWT from Supabase Auth.
    Returns the decoded user dict with at least {"id": "<doctor_uid>"}.

    Usage:
        doctor = Depends(get_current_doctor)
        doctor["id"]  →  auth.uid()
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail      = "Missing or malformed Authorization header.",
        )

    token = authorization.removeprefix("Bearer ").strip()

    try:
        sb   = _get_anon_client()
        user = sb.auth.get_user(token)
        if not user or not user.user:
            raise HTTPException(status_code=401, detail="Invalid or expired token.")
        return {"id": user.user.id, "email": user.user.email}
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("token check failed: %s", type(exc).__name__)
        # A 401 signs the doctor out, so it is only for a token that was refused.
        code = getattr(exc, "status", None)
        if isinstance(exc, AuthRetryableError) or is_transient(exc) or code == 429 or (code or 0) >= 500:
            raise HTTPException(status_code=503, detail="Sign-in could not be checked. Please try again.")
        raise HTTPException(status_code=401, detail="Token validation failed.")


# ─────────────────────────────────────────────────────────────────────────────
# REQUEST / RESPONSE SCHEMAS
# ─────────────────────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    email:     EmailStr
    password:  str
    full_name: str
    hospital:  str


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class StartPipelineRequest(BaseModel):
    chief_complain: str  # kept as the record of what was entered
    intake:         IntakeForm | None = None


class ResumeRequest(BaseModel):
    resume_type: str    # "hitl_1_recommendation_approval" | "hitl_2_exam_input" | ...
    payload:     dict   # HITL-specific response fields


# ─────────────────────────────────────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(req: SignupRequest):
    """Register a new doctor account."""
    try:
        response = signup_doctor(
            email     = req.email,
            password  = req.password,
            full_name = req.full_name,
            hospital  = req.hospital,
        )
        if not response.user:
            raise HTTPException(status_code=400, detail="Signup failed.")
        return {
            "message": "Account created. Check your email to confirm.",
            "user_id": response.user.id,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/auth/login")
async def login(req: LoginRequest):
    """Login and receive a JWT access token."""
    try:
        response = login_doctor(req.email, req.password)
        if not response.session:
            raise HTTPException(status_code=401, detail="Invalid credentials.")
        return {
            "access_token":  response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type":    "bearer",
            "doctor_id":     response.user.id,
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))


@app.get("/auth/me")
async def me(doctor: dict = Depends(get_current_doctor)):
    """Return the current doctor's profile."""
    profile = get_doctor_profile(doctor["id"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return profile


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/pipeline/start", status_code=status.HTTP_202_ACCEPTED)
async def start_pipeline(
    req:    StartPipelineRequest,
    doctor: dict = Depends(get_current_doctor),
):
    """
    Start a new pipeline run for a patient.

    1. Creates a patient row in Supabase.
    2. Creates a session row.
    3. Enqueues a Celery task to run the pipeline in the background.
    4. Returns thread_id so the dashboard can poll for state.
    """
    doctor_id = doctor["id"]
    thread_id = str(uuid.uuid4())

    # Create patient (demographics filled later by Stage 1A)
    patient_id = create_patient(
        doctor_id          = doctor_id,
        chief_complain_raw = req.chief_complain,
    )

    # Create session
    session_id = create_session(
        thread_id  = thread_id,
        doctor_id  = doctor_id,
        patient_id = patient_id,
    )

    # Enqueue background task
    task = run_pipeline_task.delay(
        thread_id     = thread_id,
        chief_complain = req.chief_complain,
        doctor_id     = doctor_id,
        session_id    = session_id,
        patient_id    = patient_id,
        intake        = req.intake.model_dump(exclude_none=True) if req.intake else None,
    )

    # Store Celery task ID in session
    update_session_task_id(session_id, task.id)

    return {
        "thread_id":  thread_id,
        "session_id": session_id,
        "patient_id": patient_id,
        "task_id":    task.id,
        "message":    "Pipeline started in background.",
    }


@app.post("/pipeline/resume/{thread_id}", status_code=status.HTTP_202_ACCEPTED)
async def resume_pipeline(
    thread_id: str,
    req:       ResumeRequest,
    doctor:    dict = Depends(get_current_doctor),
):
    """
    Resume a paused pipeline after a HITL response.

    req.resume_type — which HITL is being answered:
        "hitl_1_recommendation_approval"
        "hitl_2_exam_input"
        "hitl_3b_missing_data"
        "hitl_3_diagnosis_approval"

    req.payload — HITL-specific fields (app/pipeline/diagnosis/answers.py), e.g.:
        hitl_1: {"approved": true}
        hitl_1 modified: {"approved": false, "modified_recommendation": "..."}
        hitl_2: {"exam_findings": [{"code", "system", "label", "status", "value"}]} (or {"exam_text": "..."})
        hitl_3b: {"answers": [{"item_id", "status": present|absent|value|not_available|awaiting, "value"}], "note"}
        hitl_3: {"decision": "confirm", "slug": "..."} | {"decision": "other", "diagnosis_text": "..."}
                | {"decision": "undetermined"}, each with an optional "note"
        retry_failed: {}  — run a failed session again from where it stopped
        hitl_3b_await_report: as hitl_3b, partly filled, with something "awaiting" — no task; the case stays paused

    409 when the session is not waiting for this answer or was started before M06; 422 for a bad payload; 503 when the task could not be queued.
    """
    doctor_id = doctor["id"]

    session = get_session_by_thread(thread_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["doctor_id"] != doctor_id:
        raise HTTPException(status_code=403, detail="Not your session.")

    # Map resume_type → HITL label for logging
    hitl_label_map = {
        "hitl_1_recommendation_approval": "hitl_1",
        "hitl_2_exam_input":              "hitl_2",
        "hitl_3b_missing_data":           "hitl_3b",
        "hitl_3_diagnosis_approval":      "hitl_3",
    }
    if req.resume_type == RETRY_FAILED:
        _refuse_legacy(get_pipeline_state(thread_id))
        return _retry_failed(session, doctor_id)

    if req.resume_type == AWAIT_REPORT:
        return _await_report(session, doctor_id, req.payload)

    hitl_label = hitl_label_map.get(req.resume_type)
    if not hitl_label:
        raise HTTPException(status_code=400, detail=f"Unknown resume_type: {req.resume_type}")

    graph_state = get_pipeline_state(thread_id)
    _refuse_legacy(graph_state)
    not_waiting = HTTPException(status_code=409, detail="This case is not waiting for that answer. Please refresh.")
    if graph_state.get("paused_at") != req.resume_type:
        raise not_waiting
    try:
        payload = check_answer(req.resume_type, req.payload, graph_state.get("values") or {})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    if not claim_session(session["id"], "paused_hitl", req.resume_type):
        raise not_waiting
    checkpoint_id = graph_state.get("checkpoint_id")

    try:
        # Log what the doctor was shown; the Celery task adds the answer.
        hitl_log_id = log_hitl_pause(
            session_id     = session["id"],
            doctor_id      = doctor_id,
            hitl_number    = hitl_label,
            hitl_type      = req.resume_type,
            displayed_data = graph_state.get("interrupt"),
            key            = checkpoint_id,
        )
        task = resume_pipeline_task.delay(
            thread_id              = thread_id,
            resume_type            = req.resume_type,
            payload                = payload,
            doctor_id              = doctor_id,
            session_id             = session["id"],
            patient_id             = session["patient_id"],
            hitl_log_id            = hitl_log_id,
            expected_checkpoint_id = checkpoint_id,
        )
    except Exception as exc:
        _undo_claim(session["id"], "paused_hitl", req.resume_type, exc)

    return {
        "thread_id": thread_id,
        "task_id":   task.id,
        "message":   f"Resuming from {req.resume_type} in background.",
    }


def _await_report(session: dict, doctor_id: str, draft: dict) -> dict:
    """Keep what was filled in and mark the case. Nothing runs, expires or closes it (ADR 0006)."""
    graph_state = get_pipeline_state(session["thread_id"])
    _refuse_legacy(graph_state)
    not_waiting = HTTPException(status_code=409, detail="This case is not waiting for that answer. Please refresh.")
    if graph_state.get("paused_at") != QUESTIONS:
        raise not_waiting
    try:
        payload = check_answer(AWAIT_REPORT, draft, graph_state.get("values") or {})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    log_id = log_hitl_pause(
        session_id     = session["id"],
        doctor_id      = doctor_id,
        hitl_number    = "hitl_3b",
        hitl_type      = AWAIT_REPORT,
        displayed_data = graph_state.get("interrupt"),
        key            = graph_state.get("checkpoint_id"),
    )
    log_hitl_resume(log_id, payload)
    if not park_session(session["id"]):
        raise not_waiting
    return {"thread_id": session["thread_id"], "task_id": None, "message": "Waiting for the report."}


def _refuse_legacy(graph_state: dict) -> None:
    """A case from the graph before M06 stays as it is: not resumed, not retried, not closed."""
    if graph_state.get("legacy"):
        raise HTTPException(
            status_code=409, detail=user_message("legacy_session"), headers={"X-Error-Code": "legacy_session"}
        )


def _retry_failed(session: dict, doctor_id: str) -> dict:
    if not claim_session(session["id"], "failed"):
        raise HTTPException(status_code=409, detail="This case has not failed. Please refresh.")
    try:
        task = resume_pipeline_task.delay(
            thread_id   = session["thread_id"],
            resume_type = RETRY_FAILED,
            payload     = {},
            doctor_id   = doctor_id,
            session_id  = session["id"],
            patient_id  = session["patient_id"],
            hitl_log_id = "",
        )
    except Exception as exc:
        _undo_claim(session["id"], "failed", None, exc)

    return {"thread_id": session["thread_id"], "task_id": task.id, "message": "Retrying in background."}


def _undo_claim(session_id: str, status_before: str, paused_at: Optional[str], exc: Exception):
    logger.error("could not queue the resume task (%s)", type(exc).__name__)
    release_claim(session_id, status_before, paused_at)
    raise HTTPException(status_code=503, detail="Could not queue the case. Please try again.") from None


def _state_for_api(session: dict) -> dict:
    """The graph's state with the status taken from the session row (S9).

    The graph alone reports a queued run as complete, and still shows the old pause just after an answer.
    """
    graph_state = get_pipeline_state(session["thread_id"])
    graph_state.pop("checkpoint_id", None)
    graph_state.pop("interrupt", None)
    values = graph_state.get("values") or {}
    # the cards and the raw samples are the system's working data, not the doctor's screen
    graph_state["values"] = {k: v for k, v in values.items() if k not in ("cards", "differential_samples")}

    stored = session.get("status")
    if stored == "paused_hitl":
        graph_state.update(status="paused", paused_at=session.get("paused_at"))
    elif stored == "completed":
        graph_state.update(status="complete", paused_at=None, next=[])
    elif stored == "failed":
        code = str(session.get("current_stage") or "").removeprefix("error:")
        graph_state.update(status="failed", paused_at=None, error=user_message(code))
    else:
        graph_state.update(status="running", paused_at=None)
    if graph_state.get("legacy") and stored != "completed":
        graph_state.update(paused_at=None, error=user_message("legacy_session"))
    return graph_state


@app.get("/pipeline/state/{thread_id}")
async def pipeline_state(
    thread_id: str,
    doctor:    dict = Depends(get_current_doctor),
):
    """
    Return the current LangGraph state for a thread.

    Response includes:
      - paused_at: which HITL the graph is waiting at (or None)
      - status: "running" | "paused" | "complete" | "failed" (with "error", a message safe to show)
      - values: full pipeline state dict
      - session: Supabase session metadata
    """
    doctor_id = doctor["id"]

    session = get_session_by_thread(thread_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["doctor_id"] != doctor_id:
        raise HTTPException(status_code=403, detail="Not your session.")

    out = {"thread_id": thread_id, "session": session, **_state_for_api(session)}
    if session.get("status") == "paused_hitl" and session.get("current_stage") == "awaiting_report":
        draft = get_parked(session["id"]) or {}
        out["parked"] = {"since": session.get("updated_at"), **draft}
    return out


@app.get("/reference-ranges")
async def reference_ranges(
    age_months: int | None = Query(None, ge=0, le=12 * 19),
    age_days:   int | None = Query(None, ge=0, le=365),
    sex:        Literal["M", "F", "Other"] | None = None,
    doctor:     dict = Depends(get_current_doctor),
):
    """The tests the lab screen offers, with this child's ranges and where each comes from. No model is used."""
    return {
        "tests": ranges.reference(ranges.for_child(age_days, age_months, sex)),
        "photo": lab_photo_enabled(),
    }


class LabReportFile(BaseModel):
    file: str  # base64 of a JPEG, PNG or PDF


@app.post("/lab-reports/extract")
def extract_lab_report(req: LabReportFile, doctor: dict = Depends(get_current_doctor)):
    """
    Read known test values from a photo of a report (M07b). The file is not kept. Every value still
    needs the doctor's confirmation; the resume route refuses an unconfirmed one.
    """
    if not lab_photo_enabled():
        raise HTTPException(status_code=404, detail="Not found.")
    if len(req.file) > lab_photo.MAX_BYTES * 4 // 3 + 4:
        raise HTTPException(status_code=413, detail="The file is over 4 MB.")
    try:
        data = base64.b64decode(req.file, validate=True)
        if len(data) > lab_photo.MAX_BYTES:
            raise HTTPException(status_code=413, detail="The file is over 4 MB.")
        return lab_photo.extract(data)
    except binascii.Error:
        raise HTTPException(status_code=422, detail="The file could not be read.")
    except lab_photo.ReportFileError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except HTTPException:
        raise
    except Exception as exc:  # the model call; never pass its text on
        logger.warning("lab photo could not be read (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="The report could not be read. Type the values instead.")


# ─────────────────────────────────────────────────────────────────────────────
# SESSIONS ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/sessions")
async def list_sessions(doctor: dict = Depends(get_current_doctor)):
    """Return all sessions for the authenticated doctor, newest first."""
    return get_doctor_sessions(doctor["id"])


@app.get("/sessions/{thread_id}")
async def get_session(thread_id: str, doctor: dict = Depends(get_current_doctor)):
    """Return a single session and its current graph state."""
    session = get_session_by_thread(thread_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["doctor_id"] != doctor["id"]:
        raise HTTPException(status_code=403, detail="Not your session.")

    return {
        "session":     session,
        "graph_state": _state_for_api(session),
    }


# ─────────────────────────────────────────────────────────────────────────────
# PATIENTS ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/patients")
async def list_patients(doctor: dict = Depends(get_current_doctor)):
    """Return all patients for the authenticated doctor, newest first."""
    return get_doctor_patients(doctor["id"])


@app.get("/patients/{patient_id}")
async def get_patient_detail(patient_id: str, doctor: dict = Depends(get_current_doctor)):
    """Return a patient record. Doctor-ownership enforced by RLS + explicit check."""
    patient = get_patient(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    if patient["doctor_id"] != doctor["id"]:
        raise HTTPException(status_code=403, detail="Not your patient.")
    return patient


@app.get("/patients/{patient_id}/reports")
async def get_reports(patient_id: str, doctor: dict = Depends(get_current_doctor)):
    """Return all final reports for a patient."""
    patient = get_patient(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    if patient["doctor_id"] != doctor["id"]:
        raise HTTPException(status_code=403, detail="Not your patient.")
    return get_patient_reports(patient_id)


@app.delete("/patients/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient_route(patient_id: str, doctor: dict = Depends(get_current_doctor)):
    """Delete a patient and all associated sessions/reports."""
    patient = get_patient(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    if patient["doctor_id"] != doctor["id"]:
        raise HTTPException(status_code=403, detail="Not your patient.")
    delete_patient(patient_id)


@app.delete("/sessions/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session_route(thread_id: str, doctor: dict = Depends(get_current_doctor)):
    """Delete a single session by thread_id."""
    session = get_session_by_thread(thread_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["doctor_id"] != doctor["id"]:
        raise HTTPException(status_code=403, detail="Not your session.")
    delete_session(thread_id)


# ─────────────────────────────────────────────────────────────────────────────
# HEALTH CHECK
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok"}
