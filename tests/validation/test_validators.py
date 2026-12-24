import copy

from app.schemas.clinical import AIIntegration1Output, SystemicExaminationCoT
from app.validation.validators import (
    handle_incomplete_output,
    handle_incomplete_systemic_exam_output,
    normalize_exam_output,
    validate_ai_integration_output,
    validate_systemic_examination_cot,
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


def test_valid_exam_cot_passes(load_fixture):
    output = SystemicExaminationCoT(**load_fixture("exam_cot_valid"))
    ok, errors = validate_systemic_examination_cot(output)
    assert ok is True
    assert errors == []


def test_diagnoses_are_extracted_from_step_6_conclusion(load_fixture):
    output = SystemicExaminationCoT(**load_fixture("exam_cot_step6_conclusion"))
    assert output.primary_diagnosis is None
    ok, errors = validate_systemic_examination_cot(output)
    assert ok is True, errors
    assert output.primary_diagnosis == "Community-acquired pneumonia"
    assert output.alternative_diagnosis_1 == "Bronchiolitis"
    assert output.alternative_diagnosis_2_confidence == 0.05


def test_incomplete_exam_cot_reports_every_gap(load_fixture):
    output = SystemicExaminationCoT(**load_fixture("exam_cot_incomplete"))
    ok, errors = validate_systemic_examination_cot(output)
    assert ok is False
    assert "Step 4 is None - reasoning incomplete" in errors
    assert "Further investigations list is missing or empty" in errors
    assert "HITL requirement flag is missing" in errors


def test_incomplete_exam_cot_is_flagged_for_human_review(load_fixture):
    output = SystemicExaminationCoT(**load_fixture("exam_cot_incomplete"))
    _, errors = validate_systemic_examination_cot(output)
    flagged = handle_incomplete_systemic_exam_output(output, errors)
    assert flagged.requires_hitl is True
    assert "Human review required" in flagged.hitl_reason


# ── normalize_exam_output ─────────────────────────────────────────


def test_normalize_exam_output_lowercases_enum_like_fields(load_fixture):
    data = load_fixture("exam_raw_mixed_case")
    result = normalize_exam_output(copy.deepcopy(data))
    assert result["rs_examination"]["wheeze_type"] == "polyphonic"
    assert result["rs_examination"]["breath_sounds_character"] == "bronchial"
    assert result["cns_examination"]["consciousness_level"] == "alert"


def test_normalize_exam_output_tolerates_missing_systems_and_non_strings():
    assert normalize_exam_output({}) == {}
    result = normalize_exam_output({"rs_examination": {"wheeze_type": None}})
    assert result["rs_examination"]["wheeze_type"] is None
