"""The cards the differential may read: retrieval v2 finds them from the findings (ADR 0018)."""

from __future__ import annotations

from app.errors import ConfigError
from app.pipeline.diagnosis.ages import for_age
from app.pipeline.diagnosis.doses import without_doses
from app.pipeline.diagnosis.findings import retrieval_findings
from app.retrieval.v2.cards import fetch_cards
from app.retrieval.v2.service import Retriever

TOP = 8
CLOSEST = 3  # cards still read when the search judged that none explains the findings


def for_diagnosis(card: dict, age_months: int | None) -> dict:
    """What the diagnosis step may read: claims for this age, with no treatment amount in them."""
    return without_doses(for_age(card, age_months))


def find(findings: dict, retriever: Retriever) -> tuple[dict, dict]:
    """(what retrieval said, slug -> card). "Not in the knowledge base" needs two abstentions (R29)."""
    names = {d.slug: d.name for d in retriever.registry}
    served = sorted(names.get(r["slug"], r["slug"]) for r in retriever.store.current_cards(retriever.beta))
    if not served:
        raise ConfigError("no disease card is served: check KNOWLEDGE_DB_URL and CARDS_BETA")
    asked = retrieval_findings(findings)
    found = retriever.candidates_for(asked, k=TOP)
    abstentions = 0
    if found.abstain:
        found = retriever.candidates_for(asked, k=TOP)
        abstentions = 1 + bool(found.abstain)
    not_in_kb = abstentions == 2
    chosen = [] if not_in_kb else [c.slug for c in found.candidates]
    read = found.hybrid_order[:CLOSEST] if not_in_kb else chosen
    # every later step (prompt, verifier, danger signs, report) reads these copies
    age = findings.get("age_months")
    cards = {slug: for_diagnosis(c, age) for slug, c in fetch_cards(read, retriever.store, beta=retriever.beta)}
    retrieval = {
        "status": "not_in_kb" if not_in_kb else "ok",
        "abstentions": abstentions,
        "candidates": [{"slug": s, "name": names.get(s, s)} for s in chosen if s in cards],
        "closest": [{"slug": s, "name": names.get(s, s)} for s in read if s in cards] if not_in_kb else [],
        "coverage": served,
    }
    return retrieval, cards
