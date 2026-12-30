"""Lab results typed by the doctor: what is accepted, and the finding each result becomes (M07b).

Ranges and flags come from app.clinical.ranges. "Not available" and "awaiting" never become findings.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictFloat, StrictInt, model_validator

from app.clinical import ranges

FLAG_WORDS = {"low": "below", "high": "above", "in_range": "within"}


class Lab(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    test: str
    status: Literal["result", "not_available", "awaiting"] = "result"
    value: StrictInt | StrictFloat | str | None = None
    unit: str | None = None
    source: Literal["typed", "photo"] = "typed"
    confirmed: bool = False

    @model_validator(mode="after")
    def _checked(self):
        if self.test not in ranges.catalog():
            raise ValueError("unknown test")
        if self.status != "result":
            self.value = None
            return self
        if self.value is None:
            raise ValueError("type the result")
        if self.source == "photo" and not self.confirmed:
            raise ValueError("confirm every value read from the photo")
        ranges.assess(self.test, self.value, self.unit, None)  # LabError is a ValueError
        return self


def merge(earlier: list[dict], new: list[dict]) -> list[dict]:
    """One entry per test; what was typed last wins."""
    replaced = {lab["test"] for lab in new}
    return [lab for lab in earlier if lab["test"] not in replaced] + list(new)


def rows(labs: list[dict], child: ranges.Child | None) -> list[str]:
    """One line per result, with the flag for this child where a sourced range exists."""
    out = []
    for lab in labs:
        if lab.get("status", "result") != "result":
            continue
        result = ranges.assess(lab["test"], lab["value"], lab.get("unit"), child)
        value = result["value"]
        if result["unit"] is None:
            out.append(f"{result['name']}: {value}")
            continue
        word = FLAG_WORDS.get(result["flag"])
        note = f" ({word} the range for age)" if word else ""
        out.append(f"{result['name']} {value:.10g} {result['unit']}{note}")
    return out
