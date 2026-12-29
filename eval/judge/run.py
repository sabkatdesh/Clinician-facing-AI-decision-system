"""The judged part of a retrieval run: a fixed subset of queries, and the calibration sheet for the doctor."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from eval.judge.judge import Complete, judge_query
from eval.retrieval.runner import mean, proportion

CLAIMS = 60


def _order(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def judged(system: Any, facts: dict, queries: list, complete: Complete, n: int) -> tuple[dict, list[dict]]:
    """(metrics, rows). The same `n` queries every time: chosen by a hash of their id."""
    texts = {fact.id: fact.text for file in facts.values() for fact in file.facts}
    rows = []
    for query in sorted(queries, key=lambda q: _order(q.id))[:n]:
        items = [i.text for i in system.context(query.disease, query.text).items]
        row = judge_query(query.text, items, [texts[f] for f in query.fact_ids], complete)
        rows.append(row | {"id": query.id, "context": items})

    def total(key: str) -> tuple[int, int]:
        pairs = [r[key] for r in rows if r[key]]
        return sum(p[0] for p in pairs), sum(p[1] for p in pairs)

    relevancy = [r["answer_relevancy"] for r in rows if r["answer_relevancy"] is not None]
    metrics = {
        "faithfulness": proportion(*total("faithfulness")),
        "context_recall": proportion(*total("context_recall")),
        "context_precision": mean([r["context_precision"] for r in rows if r["context_precision"] is not None]),
        "answer_relevancy": proportion(sum(relevancy), len(relevancy)),
        "judge_unreadable": proportion(sum(r["faithfulness"] is None for r in rows), len(rows)),
    }
    return metrics, rows


def write_calibration(rows: list[dict], folder: Path) -> int:
    """claims.jsonl (with the judge's verdict) and a sheet without it, so the doctor is not led. Git-ignored."""
    claims = [
        {"id": f"{r['id']}#{n}", "text": s["text"], "source": "\n\n".join(r["context"]), "judge": s["supported"]}
        for r in rows
        for n, s in enumerate(r["statements"], 1)
    ]
    chosen = sorted(claims, key=lambda c: _order(c["id"]))[:CLAIMS]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "claims.jsonl").write_text(
        "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chosen), encoding="utf-8"
    )
    sheet = ["# Calibration: is each statement supported by its source?", ""]
    for claim in chosen:
        sheet += [f"## {claim['id']}", f"Statement: {claim['text']}", "", "Source:", "", claim["source"], ""]
    (folder / "calibration-sheet.md").write_text("\n".join(sheet), encoding="utf-8")
    return len(chosen)
