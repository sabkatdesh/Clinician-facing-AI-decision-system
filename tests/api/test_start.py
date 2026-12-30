"""POST /pipeline/start with and without the structured intake (M07a). Synthetic data only."""

from types import SimpleNamespace

import pytest

import app.api.server as server

TEXT = "PATIENT: Test Child, 1y 8mo, Male\nCHIEF COMPLAINTS: Cough (3d)"
INTAKE = {"age_years": 1, "age_months": 8, "sex": "M", "complaints": [{"name": "Cough"}]}


@pytest.fixture
def started(monkeypatch):
    queued = []
    monkeypatch.setattr(server, "create_patient", lambda **k: "patient-1")
    monkeypatch.setattr(server, "create_session", lambda **k: "session-1")
    monkeypatch.setattr(server, "update_session_task_id", lambda *a: None)
    delay = lambda **k: queued.append(k) or SimpleNamespace(id="task-1")  # noqa: E731
    monkeypatch.setattr(server, "run_pipeline_task", SimpleNamespace(delay=delay))
    return queued


def test_intake_is_queued(started, client):
    response = client.post("/pipeline/start", json={"chief_complain": TEXT, "intake": INTAKE})

    assert response.status_code == 202
    assert started[0]["intake"]["complaints"][0]["name"] == "Cough"
    assert started[0]["chief_complain"] == TEXT


def test_text_alone_still_starts(started, client):
    assert client.post("/pipeline/start", json={"chief_complain": TEXT}).status_code == 202
    assert started[0].get("intake") is None


def test_bad_intake_422(started, client):
    body = {"chief_complain": TEXT, "intake": {**INTAKE, "age_months": 40}}

    assert client.post("/pipeline/start", json=body).status_code == 422
    assert started == []
