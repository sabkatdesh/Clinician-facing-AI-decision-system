"""Per-stage clean-up and minimum fields for `structured_chain`. Only what stops the next node from working.

Completeness beyond this is still judged by app/validation/validators.py, which flags the case for the doctor.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from app.config import llm_settings
from app.validation.validators import normalize_exam_output, validate_systemic_examination_cot

_RECOMMENDATIONS = ("primary_recommendation", "alternative_1", "alternative_2")
_DIAGNOSES = ("primary_diagnosis", "alternative_diagnosis_1", "alternative_diagnosis_2")
_EXAMS = (
    "cvs_examination",
    "rs_examination",
    "cns_examination",
    "git_examination",
    "gus_examination",
    "msk_examination",
)


def _require_recommendations(output) -> list[str]:
    missing = []
    for name in _RECOMMENDATIONS:
        rec = getattr(output, name)
        if rec is None or not rec.exam_types or rec.confidence_score is None:
            missing.append(f"{name} (exam_types, confidence_score)")
    return missing


def _require_exam_findings(output) -> list[str]:
    found = any(getattr(output, name) is not None for name in _EXAMS) or output.overall_findings_summary
    return [] if found else ["findings for at least one examined system"]


def _normalize_exam(data: dict, inputs: dict) -> dict:
    data = normalize_exam_output(data)
    data["examination_datetime"] = datetime.now().isoformat()  # ours to record, never the model's (E6)
    data["examining_physician_id"] = None
    return data


def _normalize_cot(data: dict, inputs: dict) -> dict:
    for name in _DIAGNOSES:  # sometimes {"diagnosis": ..., "confidence": ...} instead of a string
        value = data.get(name)
        if isinstance(value, dict):
            data[name] = value.get("diagnosis") or value.get("diagnosis_name")
            if data.get(f"{name}_confidence") is None:
                data[f"{name}_confidence"] = value.get("confidence")
    # E6: facts about the run are filled here, not invented by the model.
    data["integration_id"] = str(uuid.uuid4())
    data["session_id"] = "unassigned"
    data["ai_model"] = llm_settings()["model_id"]
    data["created_at"] = datetime.now().isoformat()
    return data


def _require_diagnoses(output) -> list[str]:
    validate_systemic_examination_cot(output)  # also fills diagnoses from the step 6 conclusion
    return [name for name in _DIAGNOSES if not getattr(output, name)]


RECOMMENDATION_RULES = {"require": _require_recommendations}
EXAM_RULES = {"normalize": _normalize_exam, "require": _require_exam_findings}
COT_RULES = {"normalize": _normalize_cot, "require": _require_diagnoses}
