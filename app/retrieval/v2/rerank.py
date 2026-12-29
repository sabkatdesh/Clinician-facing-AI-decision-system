"""One model call that reorders the candidates. A bad reply never loses the hybrid order."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable

from app.retrieval.v2.models import Candidate, Findings

logger = logging.getLogger(__name__)

PROMPT_VERSION = "rerank-1"
SYSTEM = (
    "You help a pediatric doctor in a district hospital. Order the candidate conditions by how well they explain "
    "the child's findings, most likely first. Use the candidate ids exactly. Use only the listed candidates. "
    "If none of them can explain the findings, answer with an empty list: the knowledge base then has no card. "
    'Reply with JSON only: {"order": ["id", ...]}'
)


def prompt(f: Findings, candidates: list[Candidate]) -> str:
    lines = [
        f"Age in months: {f.age_months}",
        f"Sex: {f.sex}",
        f"Complaint: {f.complaint}",
        "Present: " + "; ".join(f.positives),
        "Absent: " + "; ".join(f.negatives),
        "Vitals: " + json.dumps(f.vitals),
        "",
        "Candidates:",
    ]
    for c in candidates:
        lines.append(f"- id: {c.slug} | name: {c.name}")
        lines += [f"    {text[:200]}" for text in c.matched[:2]]
    return "\n".join(lines)


def _order(reply: str) -> list[str] | None:
    match = re.search(r"\{.*\}", reply, re.DOTALL)
    if not match:
        return None
    try:
        order = json.loads(match[0])["order"]
    except (ValueError, KeyError, TypeError):
        return None
    return order if isinstance(order, list) else None


def rerank(f: Findings, candidates: list[Candidate], complete: Callable[[str, str], str]) -> list[Candidate]:
    """Invented and repeated names are dropped, missing ones keep their order. An empty answer abstains."""
    if not candidates:
        return []
    order = _order(complete(SYSTEM, prompt(f, candidates)))
    if order is None:
        logger.warning("rerank reply could not be read")
        return candidates
    if not order:
        return []
    by_slug = {c.slug: c for c in candidates}
    chosen = [by_slug[s] for s in dict.fromkeys(o for o in order if isinstance(o, str)) if s in by_slug]
    if not chosen:
        return candidates
    return chosen + [c for c in candidates if c not in chosen]
