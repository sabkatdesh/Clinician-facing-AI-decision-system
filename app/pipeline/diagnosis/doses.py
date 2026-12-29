"""Keep treatment amounts out of the diagnosis step (M06b).

Some cards write an amount inside a danger sign or a complication ("give blood 10 ml/kg"). Before the diagnosis is
chosen, such a claim is neither shown nor sent to the model. The card is not changed.
"""

from __future__ import annotations

import re

# an amount per kg, or a drug-sized amount on its own; urine output and lab concentrations are not doses
DOSE = re.compile(
    r"\d\s*(?:mg|mcg|micrograms?|g|ml|units?|u|iu)\s*/\s*kg"
    r"|\d\s*(?:mg|mcg|micrograms?)\b(?!\s*/\s*(?:\d*\s*(?:d?l|ml)\b|m2|m²|mmol))",
    re.IGNORECASE,
)


_GROWTH = re.compile(r"weight (?:gain|loss)[^.;]*?g\s*/\s*kg", re.IGNORECASE)  # a rate of growth, not a dose


_URINE = re.compile(r"urine[^;]{0,60}?ml\s*/\s*kg\s*(?:/|per)\s*h(?:our|r)?", re.IGNORECASE)  # an output, not a dose


def has_dose(text: str) -> bool:
    return bool(DOSE.search(_URINE.sub("", _GROWTH.sub("", text))))


def without_doses(card: dict) -> dict:
    """`card` as `served_card` returns it, minus the claims that carry an amount, and their citations."""
    fields, removed = {}, set()
    for name, value in card["fields"].items():
        claims = value.get("claims")
        if claims is None:
            fields[name] = value
            continue
        removed |= {c["id"] for c in claims if has_dose(c["text"])}
        fields[name] = {**value, "claims": [c for c in claims if not has_dose(c["text"])]}
    citations = [c for c in card.get("citations", []) if c["claim_id"] not in removed]
    return {**card, "fields": fields, "citations": citations}
