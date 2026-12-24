"""S9: the API status comes from the session row, so a queued or failed run is never reported as complete."""

import pytest

EMPTY_GRAPH = {"values": {}, "paused_at": None, "next": [], "status": "complete", "checkpoint_id": None}


def _state(client):
    return client.get("/pipeline/state/thread-1").json()


@pytest.mark.parametrize("status", ["starting", "running"])
def test_new_session_is_running(backend, client, status):
    backend.session.update(status=status, paused_at=None)
    backend.graph = dict(EMPTY_GRAPH)

    body = _state(client)

    assert (body["status"], body["paused_at"]) == ("running", None)


def test_after_resume_is_running(backend, client):
    backend.session.update(status="running", paused_at=None)  # claimed; the checkpoint still shows the old pause

    body = _state(client)

    assert (body["status"], body["paused_at"]) == ("running", None)


def test_paused_and_completed(backend, client):
    body = _state(client)
    assert (body["status"], body["paused_at"]) == ("paused", "hitl_3b_crag_missing_data")
    assert "interrupt" not in body and "checkpoint_id" not in body

    backend.session.update(status="completed", paused_at=None)
    assert _state(client)["status"] == "complete"


def test_failed_has_safe_message(backend, client):
    backend.session.update(status="failed", paused_at=None, current_stage="error:llm_timeout")

    body = _state(client)

    assert body["status"] == "failed"
    assert "did not answer in time" in body["error"]

    backend.session.update(current_stage="Traceback: synthetic clinical text")  # a row written before M01
    assert "synthetic clinical text" not in _state(client)["error"]


def test_session_route_uses_the_same_status(backend, client):
    backend.session.update(status="failed", paused_at=None, current_stage="error:internal_error")

    assert client.get("/sessions/thread-1").json()["graph_state"]["status"] == "failed"
