"""The whole app on this machine for browser checks: no Supabase tables, no queue, no login service (M07a).

    .venv\\Scripts\\python.exe scripts\\e2e_server.py                 # fake model and one synthetic card
    .venv\\Scripts\\python.exe scripts\\e2e_server.py --real-model    # paid Bedrock calls, the dev card index

Then run the frontend (`npm run dev`) and sign in with any e-mail and password: nothing is checked.
Everything is kept in memory and lost on exit. Listens on 127.0.0.1 only. Synthetic cases only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
DOCTOR = "local-doctor"

PATIENTS: dict[str, dict] = {}
SESSIONS: dict[str, dict] = {}  # by session id
HITL: dict[str, dict] = {}
REPORTS: dict[str, dict] = {}

CARD = {
    "disease": "Synthetic fever",
    "label": "AI-checked, not doctor-reviewed",
    "fields": {
        "clinical_features": {"claims": [{"id": "c1", "text": "cough with fast breathing"}]},
        "diagnostic_criteria": {"claims": [{"id": "c2", "text": "a synthetic rash on the trunk"}]},
        "investigations": {"claims": [{"id": "c3", "text": "haemoglobin is low"}]},
    },
    "doses": {"items": []},
    "citations": [{"claim_id": c, "source": "Synthetic Guide", "page": 1} for c in ("c1", "c2", "c3")],
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _touch(session_id: str, **changes) -> None:
    SESSIONS[session_id].update(changes, updated_at=_now())


def fake_database():
    """The functions of app.db.supabase_db the app uses, on dictionaries."""

    def create_patient(doctor_id, chief_complain_raw):
        row = {"id": str(uuid.uuid4()), "doctor_id": doctor_id, "chief_complain_raw": chief_complain_raw}
        PATIENTS[row["id"]] = {**row, "name": None, "age": None, "gender": None, "created_at": _now()}
        return row["id"]

    def create_session(thread_id, doctor_id, patient_id):
        session_id = str(uuid.uuid4())
        SESSIONS[session_id] = {
            "id": session_id,
            "thread_id": thread_id,
            "doctor_id": doctor_id,
            "patient_id": patient_id,
            "status": "starting",
            "current_stage": None,
            "paused_at": None,
            "created_at": _now(),
            "updated_at": _now(),
        }
        return session_id

    def update_session_stage(session_id, current_stage, paused_at=None):
        status = "paused_hitl" if paused_at else "running"
        _touch(session_id, current_stage=current_stage, paused_at=paused_at, status=status)

    def claim_session(session_id, from_status, paused_at=None):
        row = SESSIONS[session_id]
        if row["status"] != from_status or (paused_at and row["paused_at"] != paused_at):
            return False
        _touch(session_id, status="running", paused_at=None)
        return True

    def park_session(session_id):
        row = SESSIONS[session_id]
        if (row["status"], row["paused_at"]) != ("paused_hitl", "hitl_3b_missing_data"):
            return False
        _touch(session_id, current_stage="awaiting_report")
        return True

    def get_parked(session_id):
        rows = [r for r in HITL.values() if r["session_id"] == session_id and r["hitl_type"] == "hitl_3b_await_report"]
        return rows[-1].get("doctor_response") if rows else None

    def get_session_by_thread(thread_id):
        return next((dict(s) for s in SESSIONS.values() if s["thread_id"] == thread_id), None)

    def with_patient(row):
        patient = PATIENTS[row["patient_id"]]
        return {**row, "patients": {k: patient[k] for k in ("name", "age", "gender")}}

    def log_hitl_pause(session_id, doctor_id, hitl_number, hitl_type, displayed_data, key=None):
        log_id = f"{session_id}:{hitl_type}:{key or uuid.uuid4()}"
        HITL[log_id] = {"session_id": session_id, "hitl_type": hitl_type, "displayed_data": displayed_data}
        return log_id

    def update_patient(patient_id, info):
        sex = {"M": "Male", "F": "Female"}.get(info.get("sex"))
        age = None if info.get("age_months") is None else info["age_months"] // 12
        PATIENTS[patient_id].update(name=info.get("name"), age=age, gender=sex)

    return {
        "create_patient": create_patient,
        "create_session": create_session,
        "update_session_stage": update_session_stage,
        "update_session_task_id": lambda session_id, task_id: None,
        "complete_session": lambda session_id: _touch(session_id, status="completed", paused_at=None),
        "fail_session": lambda session_id, error: _touch(session_id, status="failed", current_stage=error),
        "claim_session": claim_session,
        "park_session": park_session,
        "get_parked": get_parked,
        "release_claim": lambda session_id, status, paused_at=None: _touch(
            session_id, status=status, paused_at=paused_at
        ),
        "get_session_by_thread": get_session_by_thread,
        "get_doctor_sessions": lambda doctor_id: [with_patient(s) for s in reversed(SESSIONS.values())],
        "get_doctor_patients": lambda doctor_id: list(PATIENTS.values()),
        "get_patient": PATIENTS.get,
        "get_patient_reports": lambda patient_id: [r for r in REPORTS.values() if r["patient_id"] == patient_id],
        "update_patient_from_stage_1a": update_patient,
        "log_stage": lambda **row: None,
        "log_hitl_pause": log_hitl_pause,
        "log_hitl_resume": lambda log_id, response: HITL[log_id].update(doctor_response=response),
        "save_final_report": lambda session_id, patient_id, doctor_id, report: REPORTS.update(
            {session_id: {**report, "session_id": session_id, "patient_id": patient_id}}
        ),
        "login_doctor": lambda email, password: SimpleNamespace(
            session=SimpleNamespace(access_token="local", refresh_token="local"), user=SimpleNamespace(id=DOCTOR)
        ),
        "get_doctor_profile": lambda doctor_id: {
            "id": DOCTOR,
            "email": "doctor@example.test",
            "full_name": "Test Doctor",
            "hospital": "Synthetic Hospital",
            "created_at": _now(),
        },
    }


class Queue:
    """Runs tasks one at a time on a thread, so the screens see "running" as they would with a worker."""

    def __init__(self, task, pool):
        self.task, self.pool = task, pool

    def delay(self, **kwargs):
        # through JSON, as the broker would send it
        payload = json.loads(json.dumps(kwargs))
        self.pool.submit(self.task.apply, kwargs=payload)
        return SimpleNamespace(id=str(uuid.uuid4()))


def environment(real_model: bool) -> None:
    """app/config.py loads .env over the process environment; here the environment is set once, in full."""
    import dotenv

    if real_model:
        values = {k: v for k, v in dotenv.dotenv_values(ROOT / ".env").items() if v}
        os.environ.update(values)
        os.environ["KNOWLEDGE_DB_URL"] = values["DEV_SUPABASE_DB_URL"]
        os.environ["CARDS_BETA"] = "true"
    os.environ["LAB_PHOTO_ENABLED"] = "true"  # local only, synthetic reports
    for name in list(os.environ):
        if name.startswith("LANGFUSE_"):
            del os.environ[name]
    dotenv.load_dotenv = lambda *args, **kwargs: False


def fake_model() -> None:
    sys.path.insert(0, str(ROOT / "tests" / "live"))
    import fake_worker
    from langchain_core.messages import AIMessage
    from langchain_core.runnables import RunnableLambda

    import app.llm.clients as clients
    import app.llm.lab_photo as lab_photo
    import app.pipeline.graph as graph

    # one usable value and one in a unit nobody uses, so both outcomes show on screen
    read = {"results": [{"test": "hb", "value": 8.2, "unit": "g/dL"}, {"test": "platelets", "value": 90, "unit": "?"}]}
    lab_photo._llm = lambda: RunnableLambda(lambda prompt: AIMessage(content=json.dumps(read)))
    original = fake_worker.reply_for

    def reply_for(prompt: str) -> str:
        reply = original(prompt)
        if '"ranked"' not in prompt:
            return reply
        data = json.loads(reply)
        data["ranked"][0]["missing"] = ["c2", "c3"]  # so the follow-up questions (HITL 3b) are asked
        return json.dumps(data)

    fake_worker.reply_for = reply_for
    model = fake_worker.FakeModel()
    clients.get_llm = lambda: model
    clients.get_llm_for = lambda *args: model
    listed = [{"slug": "synthetic-fever", "name": "Synthetic fever"}]
    retrieval = {"status": "ok", "abstentions": 0, "candidates": listed, "closest": [], "coverage": ["Synthetic fever"]}
    graph.get_retriever = lambda: None
    graph.candidates.find = lambda findings, retriever: (retrieval, {"synthetic-fever": CARD})


def build(real_model: bool):
    """The patched FastAPI app."""
    environment(real_model)
    sys.path.insert(0, str(ROOT))
    import app.db.supabase_db as db

    for name, function in fake_database().items():
        setattr(db, name, function)

    from langgraph.checkpoint.memory import InMemorySaver

    import app.api.server as server
    import app.pipeline.graph as graph

    saver = InMemorySaver()
    graph.get_checkpointer = lambda: saver
    if not real_model:
        fake_model()
    pool = ThreadPoolExecutor(max_workers=1)
    server.run_pipeline_task = Queue(server.run_pipeline_task, pool)
    server.resume_pipeline_task = Queue(server.resume_pipeline_task, pool)
    server.app.dependency_overrides[server.get_current_doctor] = lambda: {"id": DOCTOR}
    return server.app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--real-model", action="store_true", help="paid Bedrock calls and the dev card index")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    import uvicorn

    uvicorn.run(build(args.real_model), host="127.0.0.1", port=args.port)
