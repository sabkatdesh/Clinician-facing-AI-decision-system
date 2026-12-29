"""Which diseases fit these findings: hybrid search over the card index, fused across the search texts."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from app.knowledge.fusion import rrf
from app.retrieval.v2.findings import query_texts
from app.retrieval.v2.models import Candidate, Findings

PER_DISEASE = 3  # claims shown for a disease
SMOOTHING = 10  # reciprocal rank fusion over disease ranks
JOINED_WEIGHT = 3.0  # the text with every finding counts more than one finding alone


def score_diseases(rows: dict, rankings: list[tuple[list, float]], k: int) -> list[Candidate]:
    """rows: id -> index row. rankings: (row ids best first, weight), one per search text and method.

    A disease takes one rank per ranking (its best row), so neither a long card nor a sentence that many cards
    share can win by repeating itself inside one search.
    """
    total: dict[str, float] = {}
    for ids, weight in rankings:
        for rank, slug in enumerate(dict.fromkeys(rows[i]["slug"] for i in ids), 1):
            total[slug] = total.get(slug, 0.0) + weight / (SMOOTHING + rank)
    matched: dict[str, list[str]] = {}
    for row_id, _ in rrf([ids for ids, _ in rankings], weights=[w for _, w in rankings]):
        texts = matched.setdefault(rows[row_id]["slug"], [])
        if len(texts) < PER_DISEASE:
            texts.append(rows[row_id]["text"])
    found = [Candidate(slug, slug, score, matched.get(slug, [])) for slug, score in total.items() if score > 0]
    return sorted(found, key=lambda c: (-c.score, c.slug))[:k]


def search_candidates(
    f: Findings,
    store: Any,
    embedder: Any,
    *,
    k: int = 15,
    weights: tuple[float, float] = (1.0, 1.0),
    beta: bool = False,
) -> list[Candidate]:
    texts = query_texts(f)
    if not texts:
        return []

    def search(text: str):
        return store.card_index_search(text, embedder.embed_query(text), embedding_model=embedder.model_id, beta=beta)

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(search, texts))  # in the order of the texts
    rankings, rows = [], {}
    for number, found in enumerate(results):
        for ranking, weight in zip(found, weights, strict=True):
            rows.update({r["id"]: r for r in ranking})
            rankings.append(([r["id"] for r in ranking], weight * (JOINED_WEIGHT if number == 0 else 1.0)))
    return score_diseases(rows, rankings, k) if rows else []
