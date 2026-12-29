"""Retrieval v2 in the shape `rag_node` already returns."""

from __future__ import annotations

import functools

from app.cards.registry import load_registry
from app.config import cards_beta
from app.retrieval.v2.cards import resolve_disease
from app.retrieval.v2.service import Retriever

KEYS = ("primary_results", "alt1_results", "alt2_results")


@functools.lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    from app.knowledge.embeddings import card_embedder, get_embedder
    from app.knowledge.store import get_store
    from app.retrieval.v2.llm import completer

    return Retriever(
        get_store(), get_embedder(), completer(), load_registry(), beta=cards_beta(), index_embedder=card_embedder()
    )


def _result(item) -> dict:
    return {
        "content": item.text,
        "chapter_title": item.ref,
        "subsection_title": "disease card" if item.kind == "card" else "book section",
        "page_start": None,
        "page_end": None,
        "source_title": "Disease card" if item.kind == "card" else "; ".join(item.citations),
    }


def rag_results_for(names: list[str], complaint: str, retriever: Retriever | None = None) -> dict:
    """A diagnosis with no card gets an empty list: CRAG's evidence rule then applies."""
    retriever = retriever or get_retriever()
    out = {}
    for key, name in zip(KEYS, names, strict=True):
        slug = resolve_disease(name, retriever.registry)
        found = retriever.context_for(slug, complaint, audience="product").items if slug else []
        out[key] = [_result(item) for item in found]
    return out
