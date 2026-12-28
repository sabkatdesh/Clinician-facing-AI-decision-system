"""The disease card (M04a, ADR 0017). Every claim is cited; an empty field says so instead of guessing."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FIELD_NAMES = (
    "definition", "diagnostic_criteria", "clinical_features", "required_exams", "investigations", "differentials",
    "first_line_management", "escalation", "red_flags", "contraindications", "complications", "follow_up",
)  # fmt: skip


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Cite(_Strict):
    source: str
    section_key: str
    page: str  # the printed page
    table: str | None = None
    figure: str | None = None


class Claim(_Strict):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    cites: list[Cite] = Field(min_length=1)


class Dose(_Strict):
    id: str = Field(min_length=1)
    drug: str = Field(min_length=1)
    indication: str
    route: str | None = None
    printed: str = Field(min_length=1)  # the amount exactly as the source prints it (ADR 0004)
    amount_min: Decimal | None = None
    amount_max: Decimal | None = None
    unit: str | None = None
    per: Literal["kg/dose", "kg/day", "dose", "day", "m2/day"] | None = None
    frequency: str | None = None
    duration: str | None = None
    max_dose: str | None = None
    limits: str | None = None
    cites: list[Cite] = Field(min_length=1)

    @field_validator("amount_min", "amount_max", mode="before")
    @classmethod
    def _fraction(cls, value):
        """Tablet doses are printed as "1/2" or "1/4", large ones as "50 000"."""
        if isinstance(value, str) and re.fullmatch(r"\s*\d{1,3}(?:[ \u00a0\u2009,]\d{3})+\s*", value):
            return Decimal(re.sub(r"\D", "", value))
        if isinstance(value, str) and (parts := re.fullmatch(r"\s*(\d+)\s*/\s*([1-9]\d*)\s*", value)):
            return Decimal(parts[1]) / Decimal(parts[2])
        return value


class CardField(_Strict):
    status: Literal["covered", "not_in_sources"]
    claims: list[Claim] = []

    @model_validator(mode="after")
    def _status_matches(self):
        if (self.status == "covered") != bool(self.claims):
            raise ValueError("a field is 'covered' exactly when it has claims")
        return self


class Conflict(_Strict):
    topic: str
    positions: list[Claim] = Field(min_length=2)
    preferred: str  # id of the position whose source ranks highest

    @model_validator(mode="after")
    def _preferred_exists(self):
        if self.preferred not in {p.id for p in self.positions}:
            raise ValueError("preferred must be the id of one position")
        return self


class Card(_Strict):
    disease: str
    format_version: Literal["1"] = "1"
    status: Literal["draft", "ai_checked"] = "draft"  # `signed` exists only in the database, by a doctor (ADR 0016)
    definition: CardField
    diagnostic_criteria: CardField
    clinical_features: CardField
    required_exams: CardField
    investigations: CardField
    differentials: CardField
    first_line_management: CardField
    escalation: CardField
    red_flags: CardField
    contraindications: CardField
    complications: CardField
    follow_up: CardField
    doses: list[Dose] = []
    conflicts: list[Conflict] = []
    doctor_questions: list[str] = []

    def claims(self):
        """(where, claim) for every claim, conflict positions included."""
        for name in FIELD_NAMES:
            for claim in getattr(self, name).claims:
                yield name, claim
        for conflict in self.conflicts:
            for claim in conflict.positions:
                yield f"conflict:{conflict.topic}", claim

    @model_validator(mode="after")
    def _ids_unique(self):
        ids = [claim.id for _, claim in self.claims()] + [dose.id for dose in self.doses]
        if len(ids) != len(set(ids)):
            raise ValueError("claim and dose ids must be unique in a card")
        return self
