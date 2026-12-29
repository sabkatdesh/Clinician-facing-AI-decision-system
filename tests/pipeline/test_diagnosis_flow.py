"""The M06a graph from the complaint to the doctor's decision. Fake models and database, synthetic data."""

import io
from unittest.mock import MagicMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

import app.pipeline.graph as graph
from app.schemas.clinical import AIIntegration1Output, ExaminationRecommendation, IntakeSummary
from tests.pipeline.diagnosis.conftest import CARDS

COMPLAINT = "PATIENT: Test Child, 1y 8mo, male\nCough for 3 days"
EXAM = "RS: Blue rash\nRS: Green spots: Absent"
RETRIEVAL = {
    "status": "ok", "abstentions": 0, "closest": [], "coverage": ["Fooitis", "Baritis"],
    "candidates": [{"slug": "fooitis", "name": "Fooitis"}, {"slug": "baritis", "name": "Baritis"}],
}  # fmt: skip
SUPPORTED = {
    "ranked": [{"slug": "fooitis", "links": [{"finding_id": "f2", "claim_id": "c1", "relation": "supports"}]}],
    "outside_kb": [], "none_fits": False,
}  # fmt: skip


class Chain:
    def __init__(self, result):
        self.invoke = lambda *_: result


@pytest.fixture
def flow(monkeypatch):
    """Runs a thread to HITL 3. `flow.run(retrieval=..., replies=...)`."""
    db = MagicMock()
    saver = InMemorySaver()
    exam = ExaminationRecommendation(rank=1, exam_types=["RS"], confidence_score=0.5, why_recommended="synthetic")
    rec = AIIntegration1Output(primary_recommendation=exam, alternative_1=exam, alternative_2=exam)
    monkeypatch.setattr(graph, "db", db)
    monkeypatch.setattr(graph, "get_checkpointer", lambda: saver)
    monkeypatch.setattr(graph, "get_retriever", lambda: None)
    monkeypatch.setattr(graph, "structured_chief_complaints", Chain(IntakeSummary(complaints=["cough"], age_months=3)))
    monkeypatch.setattr(graph, "systemic_examination_recommendation", Chain(rec))
    monkeypatch.setattr(graph, "validate_ai_integration_output", lambda _: (True, []))
    graph.get_app.cache_clear()

    class Flow:
        def run(self, retrieval=RETRIEVAL, replies=(SUPPORTED,)):
            monkeypatch.setattr(graph.candidates, "find", lambda findings, retriever: (retrieval, CARDS))
            monkeypatch.setattr(graph.differential, "sample", lambda *a, **k: list(replies))
            graph.run_pipeline("t1", COMPLAINT, session_id="s1", doctor_id="d1", patient_id="p1")
            graph.resume_after_approval("t1", approved=True)
            return graph.resume_after_exam_input("t1", EXAM)

    flow = Flow()
    flow.db = db
    yield flow
    graph.get_app.cache_clear()


def test_reaches_hitl_3(flow):
    state = flow.run()

    assert state["paused_at"] == "hitl_3_diagnosis_approval"
    values = state["values"]
    assert values["findings"]["age_months"] == 20  # the printed age wins over the model's
    assert values["patient_info"]["age_months"] == 20
    top = values["differential"]["ranked"][0]
    assert top["slug"] == "fooitis" and top["supports"][0]["finding"] == "RS: Blue rash"
    assert state["interrupt"]["differential"] == values["differential"]
    assert not flow.db.save_final_report.called and not flow.db.complete_session.called


def test_report_written_once(flow):
    first = flow.run()
    decision = {"decision": "confirm", "slug": "fooitis", "note": "seen"}

    for _ in range(2):  # the second call is a redelivery
        state = graph.resume_after_diagnosis_approval("t1", decision, expected_checkpoint_id=first["checkpoint_id"])

    assert state["status"] == "complete"
    assert flow.db.save_final_report.call_count == 1
    report = flow.db.save_final_report.call_args.args[3]
    assert (report["verdict"], report["final_diagnosis"]) == ("confirmed", "Fooitis")
    assert report["doctor_confirmed"] and report["doctor_final_note"] == "seen"
    assert report["supporting_evidence"] == ["RS: Blue rash — blue rash (Synthetic Guide p.12)"]


def test_out_of_kb_output(flow):
    retrieval = {**RETRIEVAL, "status": "not_in_kb", "abstentions": 2, "candidates": [],
                 "closest": [{"slug": "fooitis", "name": "Fooitis"}]}  # fmt: skip

    out = flow.run(retrieval=retrieval)["values"]["differential"]

    assert out["status"] == "not_in_kb" and out["ranked"] == []
    assert out["coverage"] == ["Fooitis", "Baritis"] and out["closest"][0]["slug"] == "fooitis"
    assert out["other_possibilities"][0]["claims"][0]["sources"]


def test_unsourced_names_stay_apart(flow):
    reply = {**SUPPORTED, "outside_kb": [{"name": "Quux fever", "finding_ids": ["f2"]}]}

    out = flow.run(replies=[reply])["values"]["differential"]

    assert [x["name"] for x in out["outside_kb"]] == ["Quux fever"]
    assert "Quux fever" not in [d["name"] for d in out["ranked"]]


MISSING = {
    "ranked": [
        {"slug": "fooitis", "links": [{"finding_id": "f2", "claim_id": "c1", "relation": "supports"}],
         "missing": ["c2"]},
        {"slug": "baritis", "links": [], "missing": ["c1"]},
    ],
    "outside_kb": [], "none_fits": False,
}  # fmt: skip
LOOP_PAUSE = "hitl_3b_missing_data"


def _answers(state, status="present"):
    return [{"item_id": x["item_id"], "status": status} for x in state["values"]["missing_items"]]


def test_low_confidence_asks(flow):
    state = flow.run(replies=[MISSING])

    assert state["paused_at"] == LOOP_PAUSE and state["values"]["confidence"]["band"] != "high"
    items = state["values"]["missing_items"]
    assert [x["item_id"] for x in items] == ["baritis:c1", "fooitis:c2"]
    assert state["interrupt"]["items"] == items and state["interrupt"]["round"] == 1
    assert not flow.db.save_final_report.called

    after = graph.resume_after_missing_data("t1", _answers(state), expected_checkpoint_id=state["checkpoint_id"])

    assert "green spots" in [i["text"] for i in after["values"]["findings"]["items"]]
    assert after["values"]["missing_round"] == 1


def test_two_rounds_at_most(flow):
    greedy = {**MISSING, "ranked": [{"slug": "fooitis", "links": [], "missing": ["c1", "c2", "c3"]},
                                    {"slug": "baritis", "links": [], "missing": ["c1", "c2"]}]}  # fmt: skip
    state = flow.run(replies=[greedy])
    rounds = 0
    while state["paused_at"] == LOOP_PAUSE:
        one = _answers(state, "not_available")[:1]  # leaves plenty still to ask
        state = graph.resume_after_missing_data("t1", one, expected_checkpoint_id=state["checkpoint_id"])
        rounds += 1
        assert rounds <= 2

    assert rounds == 2 and state["paused_at"] == "hitl_3_diagnosis_approval"
    assert not state["values"]["missing_items"]
    graph.resume_after_diagnosis_approval("t1", {"decision": "undetermined"})
    assert flow.db.save_final_report.call_args.args[3]["total_crag_attempts"] == 3


def test_redelivered_answers_are_counted_once(flow):
    first = flow.run(replies=[MISSING])

    for _ in range(2):
        state = graph.resume_after_missing_data("t1", _answers(first), expected_checkpoint_id=first["checkpoint_id"])

    assert state["values"]["missing_round"] == 1 and len(state["values"]["answer_log"]) == 2


@pytest.mark.parametrize("problems", [[], ["a required part is missing"]])
def test_exam_advice_survives_a_cp1252_stdout(monkeypatch, problems):
    """A Windows worker with redirected output cannot print an emoji."""
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(io.BytesIO(), encoding="cp1252"))
    monkeypatch.setattr(graph, "systemic_examination_recommendation", MagicMock())
    monkeypatch.setattr(graph, "validate_ai_integration_output", lambda _: (not problems, problems))
    monkeypatch.setattr(graph, "handle_incomplete_output", lambda recommendation, errors: recommendation)

    assert "exam_recommendation" in graph.stage_1b({"patient_info": {}})


@pytest.mark.parametrize("node", ["hitl_approval_node", "hitl_exam_input_node"])
def test_pause_nodes_survive_a_cp1252_stdout(monkeypatch, node):
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(io.BytesIO(), encoding="cp1252"))
    monkeypatch.setattr(graph, "interrupt", lambda payload: None)
    advice = MagicMock(clinical_summary="temperature \u2265 38")
    for name in ("primary_recommendation", "alternative_1", "alternative_2"):
        getattr(advice, name).confidence_score = 0.5

    assert getattr(graph, node)({"exam_recommendation": advice}) == {}
