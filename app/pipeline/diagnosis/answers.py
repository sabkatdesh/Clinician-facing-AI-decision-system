"""What the doctor's answer to each pause must look like. Checked before the session is claimed."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.pipeline.diagnosis.labs import Lab

# questions about these ask for a result: "yes" would record the card claim itself as true
RESULT_FIELDS = ("required_exams", "investigations")


class _Answer(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class Approval(_Answer):
    approved: bool
    modified_recommendation: str | None = None


class ExamFinding(_Answer):
    code: str | None = None  # the form's item id; nothing in the diagnosis reads it
    system: str = Field(min_length=1)
    label: str = Field(min_length=1)
    status: Literal["present", "absent"]
    value: str | None = None


class ExamInput(_Answer):
    exam_findings: list[ExamFinding] | None = None
    exam_text: str | None = None  # clients from before M07a
    labs: list[Lab] | None = None  # reports already in hand

    @model_validator(mode="after")
    def _something(self):
        if not self.exam_findings and not self.exam_text:
            raise ValueError("record at least one examination finding")
        return self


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
    result: Lab | None = None  # the value of a known test, instead of text

    @model_validator(mode="after")
    def _complete(self):
        if self.result and (self.status != "value" or self.result.status != "result"):
            raise ValueError("a test result answers the question with a value")
        if self.status == "value" and not (self.value or self.result):
            raise ValueError("type the value")
        return self


class MissingAnswers(_Answer):
    answers: list[MissingAnswer] = Field(default_factory=list)
    labs: list[Lab] | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _something(self):
        if not self.answers and not self.labs:
            raise ValueError("answer at least one question")
        return self


class Parked(MissingAnswers):
    """A half-answered round set aside until a report arrives."""

    @model_validator(mode="after")
    def _waiting(self):
        statuses = [a.status for a in self.answers] + [lab.status for lab in self.labs or []]
        if "awaiting" not in statuses:
            raise ValueError("mark the report you are waiting for as awaiting")
        return self


ANSWERS = {
    "hitl_3b_await_report": Parked,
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
    if isinstance(answer, ExamInput | MissingAnswers):
        labs = list(answer.labs or [])
        if isinstance(answer, MissingAnswers):
            labs += [a.result for a in answer.answers if a.result]
        if len({lab.test for lab in labs}) != len(labs):
            raise ValueError("each test can be entered once")
    if isinstance(answer, MissingAnswers):
        asked = {x["item_id"] for x in values.get("missing_items") or []}
        given = [a.item_id for a in answer.answers]
        if len(given) != len(set(given)) or not set(given) <= asked:
            raise ValueError("those answers do not match the open questions")
        tests = {x["item_id"] for x in values.get("missing_items") or [] if x.get("field") in RESULT_FIELDS}
        if any(a.item_id in tests and a.status in ("present", "absent") for a in answer.answers):
            raise ValueError("type the result of that test or examination, or say it cannot be checked")
    return answer.model_dump(exclude_none=True)
