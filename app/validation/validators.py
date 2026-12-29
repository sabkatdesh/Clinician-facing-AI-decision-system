from typing import List, Tuple
from app.schemas.clinical import AIIntegration1Output


# ─────────────────────────────────────────────
# AI INTEGRATION 1 VALIDATOR
# ─────────────────────────────────────────────

def validate_ai_integration_output(output: AIIntegration1Output) -> Tuple[bool, List[str]]:
    """
    Validate AI Integration 1 output for completeness.
    Returns: (is_valid, list_of_errors)
    """
    errors = []

    # Check all 6 steps
    steps = [output.step_1, output.step_2, output.step_3, output.step_4, output.step_5, output.step_6]
    for i, step in enumerate(steps, 1):
        if step is None:
            errors.append(f"Step {i} is None - reasoning incomplete")
        elif step.step_number is None or step.reasoning is None or step.conclusion is None:
            errors.append(f"Step {i} is incomplete - missing required fields")

    # Check recommendations
    if output.primary_recommendation is None:
        errors.append("Primary recommendation is missing")
    elif output.primary_recommendation.exam_types is None or len(output.primary_recommendation.exam_types) == 0:
        errors.append("Primary recommendation has no exam types")

    if output.alternative_1 is None:
        errors.append("Alternative 1 recommendation is missing")
    elif output.alternative_1.exam_types is None or len(output.alternative_1.exam_types) == 0:
        errors.append("Alternative 1 has no exam types")

    if output.alternative_2 is None:
        errors.append("Alternative 2 recommendation is missing")
    elif output.alternative_2.exam_types is None or len(output.alternative_2.exam_types) == 0:
        errors.append("Alternative 2 has no exam types")

    # Check overall assessment
    if output.overall_confidence is None:
        errors.append("Overall confidence is missing")

    if output.clinical_summary is None:
        errors.append("Clinical summary is missing")

    # Check HITL flag
    if output.requires_hitl is None:
        errors.append("HITL requirement flag is missing")

    is_valid = len(errors) == 0
    return is_valid, errors


def handle_incomplete_output(output: AIIntegration1Output, errors: List[str]) -> AIIntegration1Output:
    """
    If output is incomplete, flag for HITL immediately.
    """
    output.requires_hitl = True
    output.hitl_reason = f"AI output validation failed with errors: {', '.join(errors)}. Human review required to complete analysis."
    return output
