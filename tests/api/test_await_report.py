"""A case waiting for a report parks at HITL 3b. It starts no task and never moves on its own (ADR 0006)."""

import app.api.server as server

PAUSE = "hitl_3b_missing_data"
PARK = "hitl_3b_await_report"
ITEMS = [{"item_id": "a:c1", "field": "investigations"}, {"item_id": "a:c2", "field": "clinical_features"}]
DRAFT = {"answers": [{"item_id": "a:c2", "status": "present"}], "labs": [{"test": "hb", "status": "awaiting"}]}


def _at_questions(backend):
    backend.session.update(paused_at=PAUSE, current_stage=PAUSE, updated_at="t0")
    backend.graph.update(paused_at=PAUSE, values={"missing_items": ITEMS}, interrupt={"type": "missing_data"})


def _post(client, resume_type, payload):
    return client.post("/pipeline/resume/thread-1", json={"resume_type": resume_type, "payload": payload})


def test_parks(backend, client):
    _at_questions(backend)
    before = dict(backend.graph)

    response = _post(client, PARK, DRAFT)

    assert response.status_code == 202 and response.json()["task_id"] is None
    assert backend.enqueued == []
    assert (backend.session["status"], backend.session["paused_at"]) == ("paused_hitl", PAUSE)
    assert backend.session["current_stage"] == "awaiting_report"
    assert backend.parked["labs"][0]["status"] == "awaiting"
    assert backend.graph == before


def test_returns(backend, client):
    _at_questions(backend)
    _post(client, PARK, DRAFT)

    state = client.get("/pipeline/state/thread-1").json()

    assert state["status"] == "paused" and state["paused_at"] == PAUSE
    assert state["parked"]["answers"] == DRAFT["answers"] and state["parked"]["since"] == "t0"
    assert backend.enqueued == []  # reading it moves nothing

    answer = {"answers": [{"item_id": "a:c1", "status": "not_available"}]}
    assert _post(client, PAUSE, answer).status_code == 202
    assert backend.enqueued[0]["resume_type"] == PAUSE


def test_a_case_that_is_not_parked_has_no_draft(backend, client):
    _at_questions(backend)

    assert "parked" not in client.get("/pipeline/state/thread-1").json()


def test_race(backend, client, monkeypatch):
    """Another tab answered after this one read the case: the park is refused."""
    _at_questions(backend)
    real = server.get_pipeline_state

    def answered_meanwhile(thread_id):
        backend.session.update(status="running", paused_at=None)
        return real(thread_id)

    monkeypatch.setattr(server, "get_pipeline_state", answered_meanwhile)

    assert _post(client, PARK, DRAFT).status_code == 409
    assert backend.session["current_stage"] == PAUSE


def test_needs_something_awaited(backend, client):
    _at_questions(backend)

    assert _post(client, PARK, {"answers": DRAFT["answers"]}).status_code == 422
    assert _post(client, PARK, {"answers": [{"item_id": "zz", "status": "awaiting"}]}).status_code == 422
    assert backend.session["current_stage"] == PAUSE


def test_only_at_the_questions(backend, client):
    assert _post(client, PARK, DRAFT).status_code == 409
