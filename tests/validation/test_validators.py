from app.schemas.clinical import AIIntegration1Output
from app.validation.validators import (
    handle_incomplete_output,
    validate_ai_integration_output,
)

# ── AI integration 1 ──────────────────────────────────────────────


def test_valid_ai_integration_output_passes(load_fixture):
    output = AIIntegration1Output(**load_fixture("ai_integration_valid"))
    ok, errors = validate_ai_integration_output(output)
    assert ok is True
    assert errors == []


def test_incomplete_ai_integration_output_lists_each_problem(load_fixture):
    output = AIIntegration1Output(**load_fixture("ai_integration_incomplete"))
    ok, errors = validate_ai_integration_output(output)
    assert ok is False
    assert "Step 3 is None - reasoning incomplete" in errors
    assert "Alternative 2 recommendation is missing" in errors
    assert "Clinical summary is missing" in errors
    assert "HITL requirement flag is missing" in errors


def test_recommendation_without_exam_types_is_an_error(load_fixture):
    data = load_fixture("ai_integration_valid")
    data["primary_recommendation"]["exam_types"] = []
    ok, errors = validate_ai_integration_output(AIIntegration1Output(**data))
    assert ok is False
    assert "Primary recommendation has no exam types" in errors


def test_incomplete_output_is_flagged_for_human_review(load_fixture):
    output = AIIntegration1Output(**load_fixture("ai_integration_incomplete"))
    _, errors = validate_ai_integration_output(output)
    flagged = handle_incomplete_output(output, errors)
    assert flagged.requires_hitl is True
    assert "Step 3 is None" in flagged.hitl_reason


# ── Systemic examination CoT ──────────────────────────────────────
