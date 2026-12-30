"""Age-specific reference ranges, read from ranges.yaml and applied by code (ADR 0004, 0022).

A flag is a hint for the doctor, not a red-flag alert. No band for a test or an age means no flag.
"""

from __future__ import annotations

import math
from functools import cache
from pathlib import Path
from typing import NamedTuple

import yaml

_DAYS_PER_MONTH = 30.4375
_DAYS = {"d": 1, "mo": _DAYS_PER_MONTH, "y": 12 * _DAYS_PER_MONTH}  # exact in binary, so edges hold
LIMITS = ("low", "high", "low_to", "high_from")


class LabError(ValueError):
    """A result that cannot be what it says: unknown test or unit, or an impossible value."""


class Child(NamedTuple):
    age_days: float
    sex: str | None


@cache
def _file() -> dict:
    return yaml.safe_load(Path(__file__).with_name("ranges.yaml").read_text(encoding="utf-8"))


def catalog() -> dict[str, dict]:
    """Every test and vital sign the engine knows, by code."""
    return {**_file()["tests"], **_file()["vitals"]}


def vital_codes() -> set[str]:
    return set(_file()["vitals"])


def for_child(age_days: int | None, age_months: int | None, sex: str | None) -> Child | None:
    """`age_months` is completed months; `age_days` is what is left over. None without an age."""
    if age_months is None and not age_days:
        return None
    return Child((age_months or 0) * _DAYS_PER_MONTH + (age_days or 0), sex)


def _days(age: str) -> float:
    number = age.rstrip("dmoy")
    return int(number) * _DAYS[age[len(number) :]]


def _band(test: dict, child: Child | None) -> dict | None:
    if child is None:
        return None
    for band in test.get("bands", []):
        if _days(band["from"]) <= child.age_days < _days(band["to"]) and band.get("sex") in (None, child.sex):
            return band
    return None


def _test(code: str) -> dict:
    test = catalog().get(code)
    if test is None:
        raise LabError("unknown test")
    return test


def _cited(band: dict | None) -> dict:
    if band is None:
        return {"range": None, "source": None}
    source = f"{_file()['sources'][band['source']]} p.{band['page']}"
    return {"range": {k: band[k] for k in LIMITS if k in band}, "source": source}


def _flag(value: float, limits: dict | None) -> str:
    if limits is None:
        return "no_range"
    if value < limits.get("low", -math.inf) or value <= limits.get("low_to", -math.inf):
        return "low"
    if value > limits.get("high", math.inf) or value >= limits.get("high_from", math.inf):
        return "high"
    return "in_range"


def assess(code: str, value: float | str, unit: str | None, child: Child | None) -> dict:
    """The value in the test's own unit, with its flag and where the range comes from."""
    test = _test(code)
    head = {"test": code, "name": test["name"]}
    if "qualitative" in test:
        if value not in test["qualitative"]:
            raise LabError("this test is positive or negative")
        return {**head, "value": value, "unit": None, "flag": "no_range", "range": None, "source": None}
    units = test["units"]
    unit = unit or next(iter(units))
    if unit not in units:
        raise LabError("unknown unit for this test")
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise LabError("a number is needed")
    low, high = test["possible"]
    converted = round(float(value) * units[unit], 2)
    if not low <= converted <= high:  # NaN and infinity fail this too
        raise LabError("not a possible value")
    cited = _cited(_band(test, child))
    return {**head, "value": converted, "unit": next(iter(units)), "flag": _flag(converted, cited["range"]), **cited}


def reference(child: Child | None) -> list[dict]:
    """What the screens need: every test with its units and, for this child, its range and source."""
    return [
        {
            "test": code,
            "name": test["name"],
            "units": list(test.get("units", {})),
            "factors": test.get("units", {}),  # so the screen can hint while the doctor types
            "qualitative": test.get("qualitative"),
            "vital": code in _file()["vitals"],
            **_cited(_band(test, child)),
        }
        for code, test in catalog().items()
    ]
