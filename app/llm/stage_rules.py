"""Per-stage minimum fields for `structured_chain`. Only what stops the next node from working.

Completeness beyond this is still judged by app/validation/validators.py, which flags the case for the doctor.
"""

from __future__ import annotations

_RECOMMENDATIONS = ("primary_recommendation", "alternative_1", "alternative_2")


def _require_recommendations(output) -> list[str]:
    missing = []
    for name in _RECOMMENDATIONS:
        rec = getattr(output, name)
        if rec is None or not rec.exam_types or rec.confidence_score is None:
            missing.append(f"{name} (exam_types, confidence_score)")
    return missing


RECOMMENDATION_RULES = {"require": _require_recommendations}
