"""E6: no schema the model fills asks it for an id or a timestamp."""

import pytest

from app.schemas.clinical import IntakeSummary
from app.schemas.diagnosis import DifferentialReply

INVENTED = {"integration_id", "session_id", "ai_model", "created_at", "admission_datetime", "examination_datetime"}


@pytest.mark.parametrize("schema", [IntakeSummary, DifferentialReply])
def test_no_ids_or_timestamps(schema):
    names = set()
    stack = [schema.model_json_schema()]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            names |= set(node.get("properties", {}))
            stack += node.values()
        elif isinstance(node, list):
            stack += node
    assert not names & INVENTED


def test_intake_accepts_nulls_for_lists():
    summary = IntakeSummary.model_validate({"complaints": None, "findings": None, "vitals": None, "medications": None})
    assert summary.complaints == [] and summary.findings == [] and summary.vitals.temperature_c is None


def test_absent_findings_are_named_without_the_negation():
    """ "no seizures [absent]" reads as two negatives, so 1A is asked for the sign alone."""
    from app.llm.prompts import template_structured_step_1

    assert "without the negation" in template_structured_step_1.format(info="x")
