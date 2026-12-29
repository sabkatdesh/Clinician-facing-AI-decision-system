"""A test client for app.api.server with the database, the graph and the queue faked. Synthetic data only."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.api.server as server

HITL_3 = "hitl_3_diagnosis_approval"


class Backend:
    def __init__(self):
        self.session = {
            "id": "session-1",
            "thread_id": "thread-1",
            "doctor_id": "doctor-1",
            "patient_id": "patient-1",
            "status": "paused_hitl",
            "paused_at": HITL_3,
            "current_stage": HITL_3,
        }
        self.graph = {
            "values": {"chief_complain": "synthetic", "differential": {"ranked": [{"slug": "fooitis"}]}},
            "paused_at": HITL_3,
            "next": ["hitl_diagnosis_node"],
            "status": "paused",
            "checkpoint_id": "checkpoint-1",
            "interrupt": {"type": "diagnosis_approval"},
        }
        self.enqueued: list[dict] = []
        self.logged: list[dict] = []
        self.enqueue_error: Exception | None = None

    def claim(self, session_id, from_status, paused_at=None):
        if self.session["status"] != from_status or (paused_at and self.session["paused_at"] != paused_at):
            return False
        self.session.update(status="running", paused_at=None)
        return True

    def release(self, session_id, status, paused_at=None):
        self.session.update(status=status, paused_at=paused_at)

    def delay(self, **kwargs):
        if self.enqueue_error:
            raise self.enqueue_error
        self.enqueued.append(kwargs)
        return SimpleNamespace(id="task-1")

    def log(self, **kwargs):
        self.logged.append(kwargs)
        return "log-1"


@pytest.fixture
def backend(monkeypatch):
    fake = Backend()
    monkeypatch.setattr(server, "get_session_by_thread", lambda thread_id: dict(fake.session))
    monkeypatch.setattr(server, "get_pipeline_state", lambda thread_id: dict(fake.graph))
    monkeypatch.setattr(server, "claim_session", fake.claim)
    monkeypatch.setattr(server, "release_claim", fake.release)
    monkeypatch.setattr(server, "log_hitl_pause", fake.log)
    monkeypatch.setattr(server, "resume_pipeline_task", SimpleNamespace(delay=fake.delay))
    return fake


@pytest.fixture
def client():
    server.app.dependency_overrides[server.get_current_doctor] = lambda: {"id": "doctor-1"}
    yield TestClient(server.app)
    server.app.dependency_overrides.clear()
