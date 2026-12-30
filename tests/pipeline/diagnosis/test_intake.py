"""The structured intake becomes the 1A summary by code (M07a). Synthetic data."""

import pytest

from app.pipeline.diagnosis.intake import IntakeForm, to_summary


def _summary(**form):
    return to_summary(IntakeForm.model_validate(form))


@pytest.mark.parametrize(
    "age, months",
    [
        ({"age_years": 1, "age_months": 8}, 20),
        ({"age_months": 5}, 5),
        ({"age_years": 2}, 24),
        ({"age_days": 12}, 0),
        ({"age_days": 75}, 2),
        ({}, None),
    ],
)
def test_age_in_months(age, months):
    assert _summary(**age).age_months == months


def test_fahrenheit_is_converted_and_celsius_kept():
    assert _summary(vitals={"temperature": 101, "temperature_unit": "F"}).vitals.temperature_c == 38.3
    assert _summary(vitals={"temperature": 38.5}).vitals.temperature_c == 38.5


def test_complaints_signs_and_history():
    summary = _summary(
        name="Test Child",
        sex="Other",
        complaints=[
            {"name": "Cough", "duration": 3, "duration_unit": "days", "severity": "severe", "progression": "worse"},
            {"name": "Fever"},
        ],
        signs=[{"text": "Pallor", "status": "absent"}],
        allergies=["None known"],
        medications=["None"],
        history=["Born preterm"],
        vitals={"respiratory_rate": 48, "weight_kg": 8.2},
    )

    assert summary.complaints == ["Cough for 3 days (severe, worse)", "Fever"]
    assert [(f.text, f.status) for f in summary.findings] == [("Pallor", "absent")]
    assert summary.sex is None and summary.history == ["Born preterm"]
    assert summary.vitals.respiratory_rate == 48 and summary.drug_allergies == ["None known"]


@pytest.mark.parametrize(
    "bad",
    [
        {"age_months": 12},
        {"age_days": -1},
        {"complaints": [{"name": " "}]},
        {"vitals": {"spo2": 140}},
        {"vitals": {"temperature": 38, "temperature_unit": "K"}},
        {"surprise": 1},
    ],
)
def test_refuses_impossible_values(bad):
    with pytest.raises(ValueError):
        IntakeForm.model_validate(bad)
