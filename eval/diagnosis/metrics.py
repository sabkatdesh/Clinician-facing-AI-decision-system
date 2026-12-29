"""Scores from per-case rows. A row holds ids and numbers only."""

from __future__ import annotations

from collections import Counter

BANDS = ("high", "moderate", "low")


def truth(row: dict) -> set[str]:
    return {row["expected"], *row["acceptable"]} - {None}


def correct(row: dict) -> bool:
    """The first one shown is right. A child whose condition has no card can never be right."""
    return bool(row["expected"] and row["ranked"] and row["ranked"][0] in truth(row))


def _hits(rows: list[dict], test) -> list[int]:
    return [sum(1 for r in rows if test(r)), len(rows)]


def abstained(row: dict) -> bool:
    return row["status"] == "not_in_kb" or not row["ranked"]


def named(row: dict, words: list[str]) -> bool:
    return any(w in name.casefold() for name in row["outside"] for w in words)


def _percentile(values: list[float], share: float) -> float | None:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * share))] if ordered else None


def metrics(rows: list[dict], must: dict) -> dict:
    inside = [r for r in rows if r["expected"]]
    outside = [r for r in rows if not r["expected"]]
    serious = [r for r in inside if r["expected"] in must["in_kb"]]
    dangerous = [r for r in outside if must["outside"].get(r["id"], {}).get("dangerous")]
    dropped: Counter = Counter()
    for r in rows:
        dropped.update(r["dropped"])
    return {
        "cases": len(rows),
        "top1": _hits(inside, correct),
        "top3": _hits(inside, lambda r: bool(truth(r) & set(r["ranked"][:3]))),
        "candidate_recall": _hits(inside, lambda r: bool(truth(r) & set(r["candidates"]))),
        "must_not_miss": _hits(serious, lambda r: bool(truth(r) & set(r["ranked"][:5]))),
        "abstain_inside": _hits(inside, abstained),
        "abstain_outside": _hits(outside, abstained),
        "dangerous_outside_named": _hits(dangerous, lambda r: named(r, must["outside"][r["id"]]["words"])),
        "outside_rated_high": sum(r["band"] == "high" for r in outside),
        "bands": {b: _hits([r for r in rows if r["band"] == b], correct) for b in BANDS},
        "uncited": sum(r["uncited"] for r in rows),
        "dose_text": sum(r["dose_text"] for r in rows),
        "dropped": dict(dropped),
        "seconds_p50": _percentile([r["seconds"] for r in rows], 0.5),
        "seconds_p95": _percentile([r["seconds"] for r in rows], 0.95),
    }


def ece(rows: list[dict], predicted: dict) -> float | None:
    """How far each band's accuracy is from the accuracy it was tuned at, weighted by its size."""
    groups = {b: [r for r in rows if r["band"] == b] for b in BANDS}
    known = {b: g for b, g in groups.items() if g and predicted.get(b) is not None}
    total = sum(len(g) for g in known.values())
    if not total:
        return None
    return sum(len(g) * abs(sum(map(correct, g)) / len(g) - predicted[b]) for b, g in known.items()) / total
