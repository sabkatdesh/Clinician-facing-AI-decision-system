"""S7: an answer is accepted only for the pause the graph is really at, and only once. Plus retry and E5."""

from concurrent.futures import ThreadPoolExecutor

HITL_3B = "hitl_3b_crag_missing_data"


def _resume(client, resume_type=HITL_3B, payload=None):
    body = {"resume_type": resume_type, "payload": payload or {"additional_data": "synthetic"}}
    return client.post("/pipeline/resume/thread-1", json=body)


def test_wrong_type_409(backend, client):
    response = _resume(client, "hitl_4_crag_confirmation", {"confirmed": True})

    assert response.status_code == 409
    assert backend.enqueued == [] and backend.logged == []


def test_second_resume_409(backend, client):
    assert _resume(client).status_code == 202
    assert _resume(client).status_code == 409
    assert len(backend.enqueued) == 1
    assert backend.enqueued[0]["expected_checkpoint_id"] == "checkpoint-1"


def test_parallel_resumes_enqueue_once(backend, client):
    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = sorted(pool.map(lambda _: _resume(client).status_code, range(5)))

    assert codes == [202, 409, 409, 409, 409]
    assert len(backend.enqueued) == 1


def test_pause_payload_is_logged(backend, client):
    _resume(client)

    assert backend.logged[0]["displayed_data"] == backend.graph["interrupt"]
    assert backend.logged[0]["key"] == "checkpoint-1"


def test_unknown_type_400(backend, client):
    assert _resume(client, "nonsense").status_code == 400


def test_retry_failed_continues(backend, client):
    backend.session.update(status="failed", paused_at=None, current_stage="error:llm_timeout")

    assert _resume(client, "retry_failed", {"ignored": True}).status_code == 202
    assert backend.enqueued[0]["resume_type"] == "retry_failed"
    assert backend.enqueued[0]["payload"] == {}
    assert backend.session["status"] == "running"


def test_retry_of_a_session_that_did_not_fail_409(backend, client):
    assert _resume(client, "retry_failed").status_code == 409
    assert backend.enqueued == []


def test_enqueue_failure_503_releases_claim(backend, client):
    backend.enqueue_error = ConnectionError("synthetic")

    assert _resume(client).status_code == 503
    assert (backend.session["status"], backend.session["paused_at"]) == ("paused_hitl", HITL_3B)

    backend.session.update(status="failed", paused_at=None)
    assert _resume(client, "retry_failed").status_code == 503
    assert backend.session["status"] == "failed"
