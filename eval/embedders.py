"""Embedding benchmark (M05b): Titan V2 against Cohere embed-v4, both 1024 dimensions, on the card index.

Vector search only, in memory, over the same rows and the same vignettes, so only the embedding differs.
It does not cover the section chunks.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import math
import threading
from pathlib import Path
from typing import Any

from eval.retrieval import datasets as ds
from eval.retrieval import metrics as m
from eval.retrieval.runner import proportion

GAIN_TO_SWITCH = 0.03  # owner decision: re-embed only for this much more recall@8 on test


class CachedEmbedder:
    """Eval only: a vector already paid for is read from data/eval/ (git-ignored). Latency is probed without it."""

    def __init__(self, inner: Any, path: Path):
        self.inner, self.path = inner, path
        self.model_id, self.hits = inner.model_id, 0
        self._lock = threading.Lock()
        self.cache: dict[str, list[float]] = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.cache[row["key"]] = row["vector"]

    def embed_query(self, text: str) -> list[float]:
        key = hashlib.sha256(f"{self.model_id}\n{text}".encode()).hexdigest()
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        vector = self.inner.embed_query(text)
        self.cache[key] = vector
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"key": key, "vector": vector}) + "\n")
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(t) for t in texts]


class MemoryIndex:
    """The store's `card_index_search` over vectors held in memory; no word search."""

    def __init__(self, rows: list[dict], vectors: list[list[float]]):
        self.rows = rows
        self.vectors = [self._unit(v) for v in vectors]

    @staticmethod
    def _unit(vector: list[float]) -> list[float]:
        length = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / length for x in vector]

    def card_index_search(self, text, vector, *, embedding_model, beta, limit=50):
        query = self._unit(vector)
        scores = [sum(a * b for a, b in zip(query, v, strict=True)) for v in self.vectors]
        best = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:limit]
        return [self.rows[i] for i in best], []


def recall(index: MemoryIndex, embedder: Any, vignettes: list) -> dict:
    from app.retrieval.v2.candidates import search_candidates
    from app.retrieval.v2.models import Findings

    cases = []
    for vignette in (v for v in vignettes if v.expected):
        found = search_candidates(Findings(**vignette.findings.model_dump()), index, embedder, k=8, beta=True)
        cases.append((vignette.id, {vignette.expected, *vignette.acceptable}, [c.slug for c in found]))
    out = {}
    for split, chosen in (("all", cases), ("test", [c for c in cases if ds.split_of(c[0]) == "test"])):
        for k in (1, 3, 8):
            out[f"recall_at_{k}_{split}"] = proportion(*m.recall_at_k([c[1:] for c in chosen], k))
    out["mrr_all"] = {"value": m.mrr([c[1:] for c in cases]), "n": len(cases)}
    return out


def benchmark() -> int:
    from app.ingestion.budget import CostMeter
    from app.knowledge.embeddings import batch_embedder, card_embedder
    from eval.retrieval import cli

    store, titan = cli._dev_store(), batch_embedder()
    meter = CostMeter(cli.LEDGER, cli.CAP_USD)
    spent = meter.spent()
    cohere = card_embedder(patient=True, meter=meter)
    stored = store.card_index_all(cohere.model_id)  # the rows and vectors retrieval v2 searches
    rows = [{k: r[k] for k in ("id", "slug", "field", "item_id", "text")} for r in stored]
    vignettes = ds.load_vignettes()
    results = {
        cohere.model_id: recall(
            MemoryIndex(rows, [r["embedding"] for r in stored]),
            CachedEmbedder(cohere, cli.EMBEDDINGS),
            vignettes,
        ),
        titan.model_id: recall(
            MemoryIndex(rows, titan.embed_documents([r["text"] for r in rows])),
            CachedEmbedder(titan, cli.EMBEDDINGS),
            vignettes,
        ),
    }
    gain = results[cohere.model_id]["recall_at_8_test"]["value"] - results[titan.model_id]["recall_at_8_test"]["value"]
    result = {
        "suite": "embedding-benchmark",
        "rows": len(rows),
        "vignettes_in_kb": sum(1 for v in vignettes if v.expected),
        "gain_recall_at_8_test": gain,
        "cohere_wins": gain >= GAIN_TO_SWITCH,
        "results": results,
        "cost_usd_run": round(meter.spent() - spent, 4),
    }
    path = cli.RESULTS / f"{datetime.date.today()}-{cli._git('rev-parse', '--short', 'HEAD')}-embedding-benchmark.json"
    path.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0
