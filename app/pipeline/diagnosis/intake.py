"""The intake form as data, and the 1A summary made from it by code (M07a). No model reads it."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.clinical import ranges
from app.schemas.clinical import IntakeFinding, IntakeSummary, IntakeVitals


class _Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Complaint(_Form):
    name: str = Field(min_length=1)
    duration: int | None = Field(default=None, ge=0)
    duration_unit: Literal["hours", "days", "weeks", "months"] = "days"
    onset: Literal["sudden", "gradual"] | None = None
    severity: Literal["mild", "moderate", "severe", "critical"] | None = None
    progression: Literal["better", "same", "worse"] | None = None

    def text(self) -> str:
        text = self.name
        if self.duration is not None:
            text += f" for {self.duration} {self.duration_unit}"
        notes = [self.severity, f"{self.onset} onset" if self.onset else None, self.progression]
        notes = ", ".join(n for n in notes if n)
        return f"{text} ({notes})" if notes else text


class Vitals(_Form):
    """The numbers as typed. The limits only refuse typing mistakes; they judge nothing (ADR 0004)."""

    temperature: float | None = Field(default=None, ge=25, le=115)
    temperature_unit: Literal["C", "F"] = "C"
    heart_rate: float | None = Field(default=None, gt=0, le=400)
    respiratory_rate: float | None = Field(default=None, gt=0, le=200)
    spo2: float | None = Field(default=None, gt=0, le=100)
    bp_systolic: float | None = Field(default=None, gt=0, le=300)
    bp_diastolic: float | None = Field(default=None, gt=0, le=250)
    weight_kg: float | None = Field(default=None, gt=0, le=300)
    height_cm: float | None = Field(default=None, gt=0, le=250)


class IntakeForm(_Form):
    name: str | None = None
    patient_id: str | None = None
    contact_number: str | None = None
    age_years: int | None = Field(default=None, ge=0, le=130)
    age_months: int | None = Field(default=None, ge=0, le=11)
    age_days: int | None = Field(default=None, ge=0, le=365)
    sex: Literal["M", "F", "Other"] | None = None
    complaints: list[Complaint] = Field(default_factory=list)
    vitals: Vitals = Field(default_factory=Vitals)
    signs: list[IntakeFinding] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    medications: list[str] = Field(default_factory=list)
    history: list[str] = Field(default_factory=list)


def age_in_months(form: IntakeForm) -> int | None:
    """Completed months. Days count only when no years or months were given (a young infant)."""
    if form.age_years is None and form.age_months is None:
        return None if form.age_days is None else form.age_days // 30
    return (form.age_years or 0) * 12 + (form.age_months or 0)


def child(form: dict | None, age_months: int | None, sex: str | None) -> ranges.Child | None:
    """Who the ranges are for. The form's days matter in the first weeks; a text intake has months only."""
    if not form:
        return ranges.for_child(None, age_months, sex)
    typed = form.get("age_years") is not None or form.get("age_months") is not None
    months = (form.get("age_years") or 0) * 12 + (form.get("age_months") or 0) if typed else None
    return ranges.for_child(form.get("age_days"), months, form.get("sex") or sex)


def to_summary(form: IntakeForm) -> IntakeSummary:
    vitals = form.vitals.model_dump(exclude={"temperature", "temperature_unit"})
    temperature = form.vitals.temperature
    if temperature is not None and form.vitals.temperature_unit == "F":
        temperature = round((temperature - 32) * 5 / 9, 1)
    return IntakeSummary(
        name=form.name or None,
        patient_id=form.patient_id or None,
        contact_number=form.contact_number or None,
        age_months=age_in_months(form),
        sex=form.sex,
        complaints=[c.text() for c in form.complaints],
        findings=form.signs,
        vitals=IntakeVitals(temperature_c=temperature, **vitals),
        medications=[m for m in form.medications if m],
        drug_allergies=[a for a in form.allergies if a],
        history=[h for h in form.history if h],
    )
