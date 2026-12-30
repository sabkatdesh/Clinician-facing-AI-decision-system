"""Structured intake and exam reach the diagnosis unchanged, with no 1A model call (M07a)."""

from app.pipeline.diagnosis.findings import build_findings, retrieval_findings
from tests.pipeline.test_diagnosis_flow import COMPLAINT, Chain, flow, graph  # noqa: F401

INTAKE = {"age_years": 1, "age_months": 8, "sex": "M", "complaints": [{"name": "Cough"}]}
FINDINGS = [
    {"code": "rs.chest_indrawing", "system": "RS", "label": "Lower chest wall indrawing", "status": "present",
     "value": "severe"},
    {"code": "rs.wheeze", "system": "RS", "label": "Wheeze", "status": "absent"},
]  # fmt: skip


def _no_model(*_):
    raise AssertionError("1A must not call the model for a structured intake")


def test_exam_reaches_differential(flow, monkeypatch):  # noqa: F811
    seen = {}

    def sample(findings, cards, retrieval, n):
        seen.update(findings)
        return []

    broken = Chain(None)
    broken.invoke = _no_model
    monkeypatch.setattr(graph, "structured_chief_complaints", broken)
    monkeypatch.setattr(graph.candidates, "find", lambda findings, retriever: ({"status": "ok"}, {}))
    monkeypatch.setattr(graph.differential, "sample", sample)
    monkeypatch.setattr(graph.verifier, "verify", lambda *a: {})
    merged = {"status": "not_in_kb", "ranked": []}
    monkeypatch.setattr(graph.verifier, "merge", lambda *a: merged)
    monkeypatch.setattr(graph.confidence, "assess", lambda *a: {"band": "high"})

    graph.run_pipeline("t1", COMPLAINT, session_id="s1", doctor_id="d1", patient_id="p1", intake=INTAKE)
    graph.resume_after_approval("t1", approved=True)
    state = graph.resume_after_exam_input("t1", "", FINDINGS)

    assert state["values"]["patient_info"]["age_months"] == 20
    exam = [(i["text"], i["status"]) for i in seen["items"] if i["origin"] == "exam"]
    assert exam == [("RS: Lower chest wall indrawing (severe)", "present"), ("RS: Wheeze", "absent")]
    shaped = retrieval_findings(seen)
    assert shaped.positives == ["RS: Lower chest wall indrawing (severe)"] and shaped.negatives == ["RS: Wheeze"]


def test_vignette_prompt_unchanged():
    """Item codes are for the screen only: the findings the prompt is made from do not change."""
    intake = {"age_months": 20, "sex": "M", "complaints": ["cough"]}
    plain = [{k: v for k, v in f.items() if k != "code"} for f in FINDINGS]

    assert build_findings(intake, FINDINGS, "", COMPLAINT) == build_findings(intake, plain, "", COMPLAINT)
