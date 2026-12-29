"""Deterministic retrieval metrics (M05a). No model is called here."""

from __future__ import annotations

import math
import random
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

Ref = tuple[str, str, int]  # (source slug, section path, ordinal)


@dataclass
class Item:
    """One piece of retrieved context, whichever system retrieved it."""

    kind: str  # "card" | "section"
    slug: str | None
    tokens: int
    text: str = ""
    units: dict[str, str] = field(default_factory=dict)  # card: claim or dose id -> its line
    sections: set[Ref] = field(default_factory=set)
    licensed: bool = False  # section: the source allows commercial use


def _normal(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().replace("–", "-").replace("—", "-")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = " ".join(text.split())
    text = re.sub(r" ?([/-]) ?", r"\1", text)
    return re.sub(r"(?<=\d) (?=[a-zµ%°])", "", text)


def contains_value(text: str, value: str) -> bool:
    """A number with its unit, not as part of a longer number."""
    needle = _normal(value)
    if not needle:
        return False
    pattern = re.escape(needle)
    if needle[0].isdigit():
        pattern = r"(?<![\d.])" + pattern
    if needle[-1].isdigit():
        pattern += r"(?!\d|\.\d)"
    return re.search(pattern, _normal(text)) is not None


def contains_numbers(text: str, value: str) -> bool:
    """A lenient reading of a value: every number in it is in the text, whatever the words around it.

    It cannot tell "under 90" from "over 90", so it is reported beside the strict metric and never gates.
    """
    numbers = re.findall(r"\d+(?:\.\d+)?", _normal(value))
    return bool(numbers) and all(re.search(rf"(?<![\d.]){re.escape(n)}(?!\.?\d)", _normal(text)) for n in numbers)


def present(
    fact: Any, sections: Sequence[Ref] | set[Ref], items: Sequence[Item], slug: str, holds=contains_value
) -> bool:
    """The fact's claim or section was retrieved, and its values are in that text."""
    matched = []
    for item in items:
        if item.kind == "card" and item.slug == slug:
            matched += [item.units[i] for i in fact.anchors.card if i in item.units]
        elif item.kind == "section" and item.sections & set(sections):
            matched.append(item.text)
    text = "\n".join(matched)
    return bool(matched) and all(holds(text, value) for value in fact.values)


def card_fidelity(facts: Sequence[Any], sections: dict, items: Sequence[Item], slug: str) -> tuple[int, int]:
    """Of the facts the card holds, how many reach the context through the card."""
    cards = [i for i in items if i.kind == "card"]
    anchored = [f for f in facts if f.anchors.card]
    return sum(present(f, sections.get(f.id, ()), cards, slug) for f in anchored), len(anchored)


def recall_at_k(cases: Sequence[tuple[set[str], Sequence[str]]], k: int) -> tuple[int, int]:
    """(expected or acceptable diseases, ranked diseases) per case -> (hits, cases)."""
    return sum(bool(wanted & set(ranked[:k])) for wanted, ranked in cases), len(cases)


def mrr(cases: Sequence[tuple[set[str], Sequence[str]]]) -> float:
    ranks = [next((1 / n for n, slug in enumerate(ranked, 1) if slug in wanted), 0.0) for wanted, ranked in cases]
    return sum(ranks) / len(ranks) if ranks else 0.0


def noise(items: Sequence[Item], slug: str, relevant: set[Ref]) -> tuple[int, int]:
    """(irrelevant tokens, all tokens) of a query about one disease."""
    good = sum(
        i.tokens
        for i in items
        if (i.kind == "card" and i.slug == slug) or (i.kind == "section" and i.sections & relevant)
    )
    total = sum(i.tokens for i in items)
    return total - good, total


def unlicensed(items: Sequence[Item]) -> int:
    """Pieces of book text whose source does not allow commercial use (ADR 0008)."""
    return sum(i.kind == "section" and not i.licensed for i in items)


def wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval of a proportion."""
    if not n:
        return 0.0, 1.0
    p = hits / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def bootstrap(values: Sequence[float], rounds: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% confidence interval of a mean; seeded so the same values give the same interval."""
    if not values:
        return 0.0, 1.0
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(rounds))
    return means[int(rounds * 0.025)], means[int(rounds * 0.975) - 1]


def percentile(values: Sequence[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q / 100
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)
