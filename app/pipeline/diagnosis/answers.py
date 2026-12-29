"""What the doctor's answer to each pause must look like. Checked before the session is claimed."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

# questions about these ask for a result: "yes" would record the card claim itself as true
RESULT_FIELDS = ("required_exams", "investigations")


class _Answer(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class Approval(_Answer):
    approved: bool
    modified_recommendation: str | None = None


class ExamFinding(_Answer):
    system: str = Field(min_length=1)
    label: str = Field(min_length=1)
    status: Literal["present", "absent"]
    value: str | None = None


class ExamInput(_Answer):
    exam_text: str = Field(min_length=1)
    exam_findings: list[ExamFinding] | None = None


class Decision(_Answer):
    decision: Literal["confirm", "other", "undetermined"]
    slug: str | None = None
    diagnosis_text: str | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _complete(self):
        if self.decision == "confirm" and not self.slug:
            raise ValueError("choose a condition from the list")
        if self.decision == "other" and not self.diagnosis_text:
            raise ValueError("type the diagnosis")
        return self


class MissingAnswer(_Answer):
    item_id: str = Field(min_length=1)
    status: Literal["present", "absent", "value", "not_available", "awaiting"]
    value: str | None = None

    @model_validator(mode="after")
    def _complete(self):
        if self.status == "value" and not self.value:
            raise ValueError("type the value")
        return self


class MissingAnswers(_Answer):
    answers: list[MissingAnswer] = Field(min_length=1)
    note: str | None = None


ANSWERS = {
    "hitl_1_recommendation_approval": Approval,
    "hitl_2_exam_input": ExamInput,
    "hitl_3_diagnosis_approval": Decision,
    "hitl_3b_missing_data": MissingAnswers,
}


def check(resume_type: str, payload: dict, values: dict) -> dict:
    """The payload, cleaned. ValueError with a message the doctor can act on."""
    try:
        answer = ANSWERS[resume_type].model_validate(payload)
    except ValidationError as exc:
        error = exc.errors()[0]
        where = ".".join(str(x) for x in error["loc"])
        raise ValueError(f"{where}: {error['msg']}" if where else error["msg"]) from None
    if isinstance(answer, Decision) and answer.decision == "confirm":
        listed = [d["slug"] for d in (values.get("differential") or {}).get("ranked", [])]
        if answer.slug not in listed:
            raise ValueError("that condition is not in this case's list")
    if isinstance(answer, MissingAnswers):
        asked = {x["item_id"] for x in values.get("missing_items") or []}
        given = [a.item_id for a in answer.answers]
        if len(given) != len(set(given)) or not set(given) <= asked:
            raise ValueError("those answers do not match the open questions")
        tests = {x["item_id"] for x in values.get("missing_items") or [] if x.get("field") in RESULT_FIELDS}
        if any(a.item_id in tests and a.status in ("present", "absent") for a in answer.answers):
            raise ValueError("type the result of that test or examination, or say it cannot be checked")
    return answer.model_dump(exclude_none=True)
