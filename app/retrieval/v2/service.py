"""The two questions retrieval answers: which diseases fit, and what is known about one of them."""

from __future__ import annotations

import functools
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.cards.registry import Disease, load_registry
from app.config import cards_beta
from app.retrieval.v2 import candidates as cand
from app.retrieval.v2 import cards as card_reader
from app.retrieval.v2.context import assemble
from app.retrieval.v2.fallback import section_fallback
from app.retrieval.v2.models import Findings, Retrieved
from app.retrieval.v2.rerank import rerank

NOT_IN_KB = "not_in_knowledge_base"


@dataclass
class Retriever:
    store: Any
    embedder: Any
    complete: Callable[[str, str], str]
    registry: list[Disease]
    beta: bool = False
    pool: int = 60  # candidates given to the rerank: all 42 carded diseases today
    weights: tuple[float, float] = (1.0, 0.5)  # vector, words: chosen on the tune split
    index_embedder: Any = None  # the card index's model; `embedder` (the section chunks') if not given

    def candidates_for(self, f: Findings, *, k: int = 8) -> Retrieved:
        start = time.perf_counter()
        found = cand.search_candidates(
            f, self.store, self.index_embedder or self.embedder, k=self.pool, weights=self.weights, beta=self.beta
        )
        searched = time.perf_counter()
        names = {d.slug: d.name for d in self.registry}
        for candidate in found:
            candidate.name = names.get(candidate.slug, candidate.slug)
        ranked = rerank(f, found, self.complete)
        end = time.perf_counter()
        return Retrieved(
            candidates=ranked[:k],
            abstain=None if ranked else NOT_IN_KB,
            timings_ms={"search": (searched - start) * 1000, "rerank": (end - searched) * 1000},
            hybrid_order=[c.slug for c in found],
        )

    def context_for(self, slug: str, query: str, *, purpose: str = "all", audience: str = "product") -> Retrieved:
        start = time.perf_counter()
        cards = [
            card_reader.render(s, c, purpose) for s, c in card_reader.fetch_cards([slug], self.store, beta=self.beta)
        ]
        sections = []
        if query.strip():
            sections = section_fallback(query, slug, self.store, self.embedder, audience=audience)
        items, _ = assemble(cards, sections)
        return Retrieved(
            items=items,
            abstain=None if items else NOT_IN_KB,
            timings_ms={"context": (time.perf_counter() - start) * 1000},
        )


@functools.lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    """The pipeline's retriever. Built on first use: nothing connects at import time."""
    from app.knowledge.embeddings import get_embedder, pipeline_card_embedder
    from app.knowledge.store import get_store
    from app.retrieval.v2.llm import completer

    return Retriever(
        get_store(), get_embedder(), completer(), load_registry(),
        beta=cards_beta(), index_embedder=pipeline_card_embedder(),
    )  # fmt: skip
