"""A claim that carries a treatment amount is not shown, or sent to the model, while the diagnosis is open."""

import pytest

from app.pipeline.diagnosis.doses import has_dose, without_doses
from tests.pipeline.diagnosis.conftest import card


@pytest.mark.parametrize(
    "text", ["give blood at 10 ml/kg once", "cut feeds to 100 ml/kg/day", "synthomycin 7 mg/kg", "one 500 mg tablet"]
)
def test_treatment_amounts(text):
    assert has_dose(text)


@pytest.mark.parametrize(
    "text",
    [
        "urine output under 1 ml/kg/h",
        "glucose below 45 mg/dL",
        "lead above 5 mcg/dl",
        "weight under 2500 g",
        "glucose under 40 mg/100 ml",
        "weight gain under 5 g/kg per day",
        "fever for 7 days",
        "protein over 40 mg/m2/h",
    ],  # fmt: skip
)
def test_findings_and_lab_limits(text):
    assert not has_dose(text)


def test_claim_and_its_citation_both_go():
    source = card("fooitis", {"red_flags": [("c1", "give 10 ml/kg if pale"), ("c2", "not able to drink")]})

    out = without_doses(source)

    assert [c["id"] for c in out["fields"]["red_flags"]["claims"]] == ["c2"]
    assert [c["claim_id"] for c in out["citations"]] == ["c2"]
    assert len(source["citations"]) == 2  # the card itself is untouched


@pytest.mark.parametrize("text", ["insulin 0.1 units/kg/hour", "start 10 ml/kg/hour", "give 0.05 U/kg per hour"])
def test_treatment_rates_are_doses(text):
    assert has_dose(text)


def test_urine_output_is_not_a_dose():
    assert not has_dose("urine output below 0.5 ml/kg/hour")
