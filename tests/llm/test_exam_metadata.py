"""The exam time and doctor id are ours to record, never the model's to invent. Synthetic data only."""

from datetime import datetime

import pytest

from app.llm.stage_rules import EXAM_RULES


@pytest.mark.parametrize("value", ["not recorded", "", None, "2024-01-01T00:00:00"])
def test_model_supplied_exam_time_is_replaced(value):
    before = datetime.now()
    data = EXAM_RULES["normalize"]({"examination_datetime": value, "examining_physician_id": "x"}, {})
    assert datetime.fromisoformat(data["examination_datetime"]) >= before
    assert data.get("examining_physician_id") is None
