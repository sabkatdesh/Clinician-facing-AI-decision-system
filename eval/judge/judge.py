"""One judged query: an answer from the context, then faithfulness, relevancy, context precision and recall."""

from __future__ import annotations

import json
import re
from collections.abc import Callable

from eval.judge import prompts

Complete = Callable[[str, str], str]


def _json(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.S)
    try:
        value = json.loads(match.group()) if match else None
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _flags(value: dict | None, key: str, size: int) -> list[bool] | None:
    flags = (value or {}).get(key)
    return flags if isinstance(flags, list) and len(flags) == size and all(type(f) is bool for f in flags) else None


def precision_at_k(flags: list[bool]) -> float:
    """Mean precision@k over the relevant items (0 when none is relevant)."""
    scores, hits = [], 0
    for k, relevant in enumerate(flags, 1):
        hits += relevant
        if relevant:
            scores.append(hits / k)
    return sum(scores) / len(scores) if scores else 0.0


def judge_query(question: str, items: list[str], facts: list[str], complete: Complete) -> dict:
    """A reply that cannot be read leaves its metric None: it is never counted as a pass."""
    context = "\n\n".join(f"[{n}] {text}" for n, text in enumerate(items, 1))
    answer = complete(prompts.GENERATE, f"CONTEXT\n{context}\n\nQUESTION\n{question}")
    said = _json(complete(prompts.ANSWER, f"CONTEXT\n{context}\n\nQUESTION\n{question}\n\nANSWER\n{answer}"))
    listed = "\n".join(f"{n}. {fact}" for n, fact in enumerate(facts, 1))
    seen = _json(complete(prompts.CONTEXT, f"QUESTION\n{question}\n\nCONTEXT ITEMS\n{context}\n\nFACTS\n{listed}"))
    statements = [
        s for s in (said or {}).get("statements", []) if isinstance(s, dict) and type(s.get("supported")) is bool
    ]
    relevant, found = _flags(seen, "relevant_items", len(items)), _flags(seen, "facts_in_context", len(facts))
    return {
        "question": question,
        "answer": answer,
        "statements": statements,
        "faithfulness": (sum(s["supported"] for s in statements), len(statements)) if statements else None,
        "answer_relevancy": (said or {}).get("answers_question") if said else None,
        "context_precision": precision_at_k(relevant) if relevant is not None else None,
        "context_recall": (sum(found), len(found)) if found is not None else None,
    }
