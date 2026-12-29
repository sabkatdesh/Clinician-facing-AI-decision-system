"""Keep a claim that states another age group away from this child (R34).

Only an age group stated as the claim's own scope counts: a "[...]" or "...:" prefix, or an opening "For a child
aged ...," clause. A sentence that only mentions an age ("most are under 2 years") stays: hiding a claim by a wrong
reading is worse than showing one more.
"""

from __future__ import annotations

import re

_UNIT = r"(months?|years?)"
_RANGE = re.compile(rf"(\d+)\s*{_UNIT}?\s*(?:up to|to|-)\s*(?:under )?(\d+)\s*{_UNIT}", re.IGNORECASE)
_BELOW = re.compile(rf"\b(?:under|up to|below)\s+(\d+)\s*{_UNIT}", re.IGNORECASE)
_ABOVE = re.compile(rf"\b(?:over|above|after|from)\s+(\d+)\s*{_UNIT}", re.IGNORECASE)
_OPENING = re.compile(
    rf"^(?:for|in) (?:a |an )?(?:sick )?(?:child|infants?)\b[^,]*\d+\s*{_UNIT}[^,]*|"
    rf"^(?:under|over|up to|below|above|from|after) \d+\s*{_UNIT}[^,]*",
    re.IGNORECASE,
)


def _scope(claim: str) -> str:
    if claim.startswith("["):
        return claim[1 : claim.find("]")]
    head, colon, _ = claim.partition(":")
    if colon and len(head) <= 90:
        return head
    opening = _OPENING.match(claim)
    return opening.group(0) if opening else ""


def _months(number: str, unit: str) -> int:
    return int(number) * (12 if unit.lower().startswith("year") else 1)


def _bounds(claim: str) -> tuple[int, int | None]:
    """[low, high) in months that the claim says it is about."""
    scope = _scope(claim).strip()
    if not scope or scope.lower().startswith(("most", "typical", "risk", "vaccinated")):
        return 0, None
    low, high = 0, None
    if found := _RANGE.search(scope):
        first, first_unit, last, last_unit = found.groups()
        low, high = _months(first, first_unit or last_unit), _months(last, last_unit)
    elif found := _BELOW.search(scope):
        high = _months(*found.groups())
    elif found := _ABOVE.search(scope):
        low = _months(*found.groups())
    elif re.match(r"neonat(?:es?|al meningitis)\b", scope, re.IGNORECASE):
        high = 1
    elif re.match(r"young infants?\b", scope, re.IGNORECASE):
        high = 2
    elif re.fullmatch(r"infants", scope, re.IGNORECASE):
        high = 12
    elif re.match(r"older children\b", scope, re.IGNORECASE):
        low = 12
    return low, high


def applies(claim: str, age_months: int | None) -> bool:
    """False only when the claim says it is about an age this child does not have."""
    if age_months is None:
        return True
    low, high = _bounds(claim)
    return age_months >= low and (high is None or age_months < high)


def _shown(claim: str, field: str, age_months: int | None) -> bool:
    if applies(claim, age_months):
        return True
    # a danger sign written for under-fives is still a danger sign in an older child
    high = _bounds(claim)[1]
    return field == "red_flags" and high is not None and high >= 12 and age_months >= high


def for_age(card: dict, age_months: int | None) -> dict:
    """A copy of the card without the claims about other ages."""
    fields = {
        name: {**value, "claims": [c for c in value["claims"] if _shown(c["text"], name, age_months)]}
        if "claims" in value
        else value
        for name, value in card["fields"].items()
    }
    return {**card, "fields": fields}
