"""S7: an answer is accepted only for the pause the graph is really at, and only once. Plus retry and E5."""

from concurrent.futures import ThreadPoolExecutor

import pytest

HITL_3 = "hitl_3_diagnosis_approval"


def _resume(client, resume_type=HITL_3, payload=None):
    body = {"resume_type": resume_type, "payload": payload or {"decision": "undetermined"}}
    return client.post("/pipeline/resume/thread-1", json=body)


def test_wrong_type_409(backend, client):
    response = _resume(client, "hitl_2_exam_input", {"exam_text": "synthetic"})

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
    assert (backend.session["status"], backend.session["paused_at"]) == ("paused_hitl", HITL_3)

    backend.session.update(status="failed", paused_at=None)
    assert _resume(client, "retry_failed").status_code == 503
    assert backend.session["status"] == "failed"


@pytest.mark.parametrize(
    "payload",
    [
        {"decision": "confirm"},
        {"decision": "confirm", "slug": "not-listed"},
        {"decision": "other", "diagnosis_text": "  "},
        {"approved": True},
    ],
)
def test_hitl_3_payload_422(backend, client, payload):
    assert _resume(client, payload=payload).status_code == 422
    assert backend.enqueued == [] and backend.session["status"] == "paused_hitl"


@pytest.mark.parametrize("exam", [{"exam_text": " "}, {"exam_text": "x", "exam_findings": [{"label": "no system"}]}])
def test_hitl_2_payload_422(backend, client, exam):
    backend.session.update(paused_at="hitl_2_exam_input")
    backend.graph.update(paused_at="hitl_2_exam_input")

    assert _resume(client, "hitl_2_exam_input", exam).status_code == 422


def test_hitl_4_removed(backend, client):
    assert _resume(client, "hitl_4_crag_confirmation", {"confirmed": True}).status_code == 400


def test_internal_state_stays_on_the_server(backend, client):
    backend.graph["values"] = {"cards": {"x": 1}, "differential_samples": [1], "differential": {}}

    assert client.get("/pipeline/state/thread-1").json()["values"] == {"differential": {}}


HITL_3B = "hitl_3b_missing_data"
ASKED = {"item_id": "fooitis:c2", "claim": "cough"}


def _waiting_for_answers(backend):
    backend.session.update(paused_at=HITL_3B)
    backend.graph.update(paused_at=HITL_3B, values={"missing_items": [ASKED]})


def test_3b_answers_accepted(backend, client):
    _waiting_for_answers(backend)

    response = _resume(client, HITL_3B, {"answers": [{"item_id": "fooitis:c2", "status": "awaiting"}]})

    assert response.status_code == 202 and backend.enqueued[0]["payload"]["answers"][0]["status"] == "awaiting"


@pytest.mark.parametrize(
    "answers",
    [
        [{"item_id": "baritis:c9", "status": "present"}],
        [{"item_id": "fooitis:c2", "status": "value"}],
        [{"item_id": "fooitis:c2", "status": "present"}, {"item_id": "fooitis:c2", "status": "absent"}],
        [{"item_id": "fooitis:c2", "status": "probably"}],
        [],
    ],
)
def test_3b_unknown_item_422(backend, client, answers):
    _waiting_for_answers(backend)

    assert _resume(client, HITL_3B, {"answers": answers}).status_code == 422
    assert backend.enqueued == []


FINDING = {"code": "rs.wheeze", "system": "RS", "label": "Wheeze", "status": "absent"}


@pytest.mark.parametrize(
    "payload",
    [
        {"exam_findings": [FINDING]},
        {"exam_text": "synthetic"},
        {"exam_text": "synthetic", "exam_findings": [{"system": "RS", "label": "Wheeze", "status": "absent"}]},
    ],
)
def test_exam_payloads(backend, client, payload):
    backend.session.update(paused_at="hitl_2_exam_input")
    backend.graph.update(paused_at="hitl_2_exam_input")

    assert _resume(client, "hitl_2_exam_input", payload).status_code == 202
    assert backend.enqueued[0]["payload"] == payload


@pytest.mark.parametrize("payload", [{}, {"exam_findings": []}, {"exam_text": "  ", "exam_findings": []}])
def test_empty_exam_refused(backend, client, payload):
    backend.session.update(paused_at="hitl_2_exam_input")
    backend.graph.update(paused_at="hitl_2_exam_input")

    assert _resume(client, "hitl_2_exam_input", payload).status_code == 422
    assert backend.enqueued == []


HB = {"test": "hb", "value": 8.2, "unit": "g/dL", "status": "result", "source": "typed", "confirmed": False}
SEEN = [{"system": "RS", "label": "Wheeze", "status": "absent"}]


def _at(backend, pause, values=None):
    backend.session.update(paused_at=pause)
    backend.graph.update(paused_at=pause, values=values or backend.graph["values"])


def test_lab_payloads(backend, client):
    _at(backend, "hitl_2_exam_input")
    payload = {"exam_findings": SEEN, "labs": [HB, {"test": "wbc", "status": "awaiting"}]}

    assert _resume(client, "hitl_2_exam_input", payload).status_code == 202
    assert backend.enqueued[0]["payload"]["labs"][0] == HB


@pytest.mark.parametrize(
    "lab",
    [
        {"test": "nonsense", "value": 1},
        {"test": "hb", "value": 8, "unit": "mmol/L"},
        {"test": "hb", "value": 800},
        {"test": "hb", "value": "low"},
        {"test": "hb"},
        {"test": "nonsense", "status": "awaiting"},
        {**HB, "source": "photo"},  # not confirmed by the doctor
    ],
)
def test_bad_lab_refused(backend, client, lab):
    _at(backend, "hitl_2_exam_input")

    assert _resume(client, "hitl_2_exam_input", {"exam_findings": SEEN, "labs": [lab]}).status_code == 422
    assert backend.enqueued == []


def test_one_test_twice_refused(backend, client):
    _at(backend, "hitl_2_exam_input")

    assert _resume(client, "hitl_2_exam_input", {"exam_findings": SEEN, "labs": [HB, HB]}).status_code == 422


def test_answer_with_a_result(backend, client):
    items = [{"item_id": "a:c1", "field": "investigations"}]
    _at(backend, "hitl_3b_missing_data", {"missing_items": items})
    result = {"test": "hb", "value": 8.2}
    payload = {"answers": [{"item_id": "a:c1", "status": "value", "result": result}]}

    assert _resume(client, "hitl_3b_missing_data", payload).status_code == 202
    assert backend.enqueued[0]["payload"]["answers"][0]["result"]["value"] == 8.2
