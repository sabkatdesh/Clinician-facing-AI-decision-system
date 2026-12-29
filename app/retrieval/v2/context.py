"""Fit cards and sections into the token budget without ever cutting one."""

from __future__ import annotations

from app.retrieval.v2.models import ContextItem

BUDGET_TOKENS = 40_000


def assemble(
    cards: list[ContextItem], sections: list[ContextItem], *, budget_tokens: int = BUDGET_TOKENS
) -> tuple[list[ContextItem], list[ContextItem]]:
    """(kept, dropped). Cards come best first; sections go before cards are dropped, lowest-ranked card first.

    The first card is always kept: dropping it would drop its dose lines.
    """
    kept, dropped = list(cards), []
    while len(kept) > 1 and sum(c.tokens for c in kept) > budget_tokens:
        dropped.append(kept.pop())
    used = sum(c.tokens for c in kept)
    for section in sections:
        if used + section.tokens <= budget_tokens:
            kept.append(section)
            used += section.tokens
        else:
            dropped.append(section)
    return kept, dropped
