"""Table accuracy against hand-checked gold tables (M03a). The report holds ids and numbers, never cell text."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from difflib import SequenceMatcher
from pathlib import Path

from app.ingestion.text import fold, numbers

GOLD_DIR = Path(__file__).with_name("datasets") / "tables"
MIN_ACCURACY = 0.98
Rows = list[list[str]]


def normal(cell: str) -> str:
    """Unicode forms, dashes and spacing do not count; a space between two digits does."""
    text = fold(cell)
    text = re.sub("[\u2010-\u2015\u2212]", "-", text).translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"'})
    return re.sub(r"(?<!\d)\s+|\s+(?!\d)", "", " ".join(text.split()))


def align(gold: Rows, found: Rows) -> list[tuple[int | None, int | None]]:
    """Row pairs that keep the order and make the most cells agree, so one extra row costs only itself."""

    def score(a: list[str], b: list[str]) -> float:
        same = sum(x == y and bool(x) for x, y in zip(a, b, strict=False))
        return same + 0.01 + 0.5 * SequenceMatcher(None, "|".join(a), "|".join(b)).ratio()

    best = [[0.0] * (len(found) + 1) for _ in range(len(gold) + 1)]
    for i in range(len(gold) - 1, -1, -1):
        for j in range(len(found) - 1, -1, -1):
            best[i][j] = max(best[i + 1][j], best[i][j + 1], best[i + 1][j + 1] + score(gold[i], found[j]))
    pairs, i, j = [], 0, 0
    while i < len(gold) and j < len(found):
        if best[i][j] == best[i + 1][j + 1] + score(gold[i], found[j]):
            pairs.append((i, j))
            i, j = i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            pairs.append((i, None))
            i += 1
        else:
            pairs.append((None, j))
            j += 1
    return pairs + [(k, None) for k in range(i, len(gold))] + [(None, k) for k in range(j, len(found))]


def score_table(gold: Rows, found: Rows) -> dict:
    """Cells: equal non-empty cells / the larger of the two non-empty counts. Empty cells earn nothing."""
    left, right = ([[normal(c) for c in row] for row in rows] for rows in (gold, found))
    width = max((len(row) for row in left + right), default=0)
    left, right = ([row + [""] * (width - len(row)) for row in rows] for rows in (left, right))
    equal, wrong, blank = 0, 0, [""] * width
    for i, j in align(left, right):
        a, b = left[i] if i is not None else blank, right[j] if j is not None else blank
        for x, y in zip(a, b, strict=True):
            equal += x == y and bool(x)
            want, got = numbers(x), numbers(y)
            wrong += max((want - got).total(), (got - want).total())
    cells = max(sum(bool(c) for row in rows for c in row) for rows in (left, right)) if width else 0
    return {"cells": cells, "equal": equal, "wrong_numbers": wrong}


def load_gold(folder: Path = GOLD_DIR, split: str = "all", checked_only: bool = True) -> list[dict]:
    tables = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("table-*.json"))]
    tables = [t for t in tables if t.get("checked_by") or not checked_only]
    return [t for t in tables if split in ("all", t["split"])]


def evaluate(gold: Iterable[dict], found: dict[str, Rows]) -> dict:
    rows = []
    for table in gold:
        result = score_table(table["rows"], found.get(table["number"], []))
        rows.append(
            {
                "number": table["number"],
                "split": table["split"],
                "dosing": table["is_dosing"],
                "missing": table["number"] not in found,
                **result,
            }
        )

    def accuracy(part: list[dict]) -> float | None:
        cells = sum(r["cells"] for r in part)
        return round(sum(r["equal"] for r in part) / cells, 5) if cells else None

    held_out = [r for r in rows if r["split"] == "test"]
    summary = {
        "tables": len(rows),
        "cells": sum(r["cells"] for r in rows),
        "accuracy": accuracy(rows),
        "accuracy_held_out": accuracy(held_out),
        "held_out_tables": len(held_out),
        "wrong_numbers": sum(r["wrong_numbers"] for r in rows),
        "dosing_tables": sum(r["dosing"] for r in rows),
        "dosing_errors": sum(r["wrong_numbers"] for r in rows if r["dosing"]),
        "missing_tables": sum(r["missing"] for r in rows),
    }
    return {"summary": summary, "tables": rows, "failures": gate(summary)}


def gate(summary: dict) -> list[str]:
    problems = []
    if not summary["tables"]:
        return ["no checked gold table"]
    for key in ("accuracy", "accuracy_held_out"):
        if summary[key] is not None and summary[key] < MIN_ACCURACY:
            problems.append(f"{key} is under {MIN_ACCURACY:.0%}")
    if summary["dosing_errors"]:
        problems.append("a number in a dosing table is wrong")
    return problems


def to_markdown(result: dict, title: str) -> str:
    head = [f"### {title}", "", "| Metric | Value |", "| --- | --- |"]
    head += [f"| {key.replace('_', ' ')} | {value} |" for key, value in result["summary"].items()]
    body = ["", "| Table | Split | Dosing | Cells | Equal | Wrong numbers |", "| --- | --- | --- | --- | --- | --- |"]
    body += [
        f"| {r['number']} | {r['split']} | {'yes' if r['dosing'] else ''} | {r['cells']} | {r['equal']} "
        f"| {r['wrong_numbers']} |"
        for r in result["tables"]
    ]
    return "\n".join([*head, *body, "", "Gate: " + ("; ".join(result["failures"]) or "pass")])
