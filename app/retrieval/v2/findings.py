"""Turn findings into search texts."""

from __future__ import annotations

from app.retrieval.v2.models import Findings

MAX_POSITIVES = 12  # one embedding call each


def age_band(months: int | None) -> str:
    if months is None:
        return ""
    if months < 2:
        return "young infant"
    if months < 12:
        return "infant"
    return "young child" if months < 60 else "child"


def query_texts(f: Findings) -> list[str]:
    """One joined text and one per positive finding. Negatives are left out: search cannot read "no"."""
    band = age_band(f.age_months)
    joined = ". ".join(t.strip() for t in [band, f.complaint, *f.positives] if t and t.strip())
    single = [f"{band}: {p}" if band else p for p in f.positives[:MAX_POSITIVES] if p.strip()]
    return [t for t in dict.fromkeys([joined, *single]) if t]


def from_state(complaint: str, exam: dict | None = None) -> Findings:
    """The pipeline's complaint and structured examination. Only text values are read."""
    positives = []
    for value in (exam or {}).values():
        values = value if isinstance(value, list) else [value]
        positives += [v for v in values if isinstance(v, str) and v.strip()]
    return Findings(complaint=complaint or "", positives=positives)
