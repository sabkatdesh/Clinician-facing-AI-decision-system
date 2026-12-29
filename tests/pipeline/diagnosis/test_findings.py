"""Findings of one child, built by code from the intake summary and the exam (M06a). Synthetic data only."""

import pytest

from app.errors import NoFindings
from app.pipeline.diagnosis.findings import age_in_months, build_findings, retrieval_findings

INTAKE = {
    "name": "Synthetic Child",
    "contact_number": "01700000000",
    "address": "Synthetic Road",
    "patient_id": "MRN-1",
    "age_months": 24,
    "sex": "F",
    "complaints": ["fever for 3 days"],
    "findings": [{"text": "cough", "status": "present"}, {"text": "rash", "status": "absent"}],
    "vitals": {"temperature_c": 39.1, "respiratory_rate": 52, "heart_rate": None},
}
TEXT = "PATIENT: Synthetic Child, 8mo, female\n\nCHIEF COMPLAINTS: fever (3d)"
EXAM = [
    {"system": "RS", "label": "Crackles", "status": "present", "value": "fine"},
    {"system": "RS", "label": "Wheeze", "status": "absent"},
]


def _by_text(findings):
    return {item["text"]: item["status"] for item in findings["items"]}


def test_ids_are_stable_and_statuses_kept():
    findings = build_findings(INTAKE, EXAM, "ignored when structured findings exist", TEXT)
    assert [i["id"] for i in findings["items"]] == [f"f{n}" for n in range(1, len(findings["items"]) + 1)]
    assert _by_text(findings) == {
        "fever for 3 days": "present",
        "cough": "present",
        "rash": "absent",
        "Temperature 39.1 C": "value",
        "Respiratory rate 52/min": "value",
        "RS: Crackles (fine)": "present",
        "RS: Wheeze": "absent",
    }


def test_unassessed_left_out():
    text = "RESPIRATORY SYSTEM:\n- Wheeze: Absent\n- Heart sounds: Not assessed\n- Crackles: Present (fine)"
    findings = build_findings(INTAKE, None, text, TEXT)
    exam = {t: s for t, s in _by_text(findings).items() if "Wheeze" in t or "Crackles" in t or "Heart" in t}
    assert exam == {"Wheeze": "absent", "Crackles: Present (fine)": "present"}


def test_text_only():
    findings = build_findings(INTAKE, [], "RS: fine crackles at the right base, no wheeze.", TEXT)
    assert _by_text(findings)["RS: fine crackles at the right base, no wheeze."] == "present"


def test_no_identity():
    findings = build_findings(INTAKE, EXAM, "", TEXT)
    for secret in ("Synthetic Child", "01700000000", "Synthetic Road", "MRN-1"):
        assert secret not in str(findings)


def test_age_months():
    assert age_in_months("PATIENT: A, 8mo, female") == 8
    assert age_in_months("PATIENT: A, 3y, male | Tel: 1") == 36
    assert age_in_months("PATIENT: A, 1y 6mo, male") == 18
    assert age_in_months("no patient line, 5y") is None
    # the printed age wins over the model's
    assert build_findings(INTAKE, EXAM, "", TEXT)["age_months"] == 8
    assert build_findings(INTAKE, EXAM, "", "free text")["age_months"] == 24


def test_nothing_to_work_with():
    with pytest.raises(NoFindings):
        build_findings({"complaints": [], "findings": [], "vitals": {}}, [], "  ", "free text")


def test_retrieval_findings():
    findings = build_findings(INTAKE, EXAM, "", TEXT)
    out = retrieval_findings(findings)
    assert out.complaint == "fever for 3 days"
    assert out.positives == ["cough", "RS: Crackles (fine)"]
    assert out.negatives == ["rash", "RS: Wheeze"]
    assert out.vitals == {"temperature_c": 39.1, "respiratory_rate": 52}
    assert (out.age_months, out.sex) == (8, "F")


def test_answers_to_questions_become_findings():
    log = [{"claim": "green spots", "status": "present"}, {"claim": "purple nails", "status": "absent"},
           {"claim": "a count", "status": "value", "value": "7"}, {"claim": "a culture", "status": "awaiting"},
           {"claim": "a film", "status": "not_available"}]  # fmt: skip

    out = build_findings({"complaints": ["cough"]}, None, "", "", log)

    assert [(i["text"], i["status"]) for i in out["items"]] == [
        ("cough", "present"), ("green spots", "present"), ("purple nails", "absent"), ("a count: 7", "value"),
    ]  # fmt: skip
    asked = retrieval_findings(out)
    assert asked.positives == ["green spots", "a count: 7"] and asked.negatives == ["purple nails"]
