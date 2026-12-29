"""What goes into retrieval v2 and what comes out."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Findings:
    """De-identified findings of one child."""

    complaint: str = ""
    age_months: int | None = None
    sex: str | None = None
    positives: list[str] = field(default_factory=list)
    negatives: list[str] = field(default_factory=list)
    vitals: dict = field(default_factory=dict)


@dataclass
class Candidate:
    slug: str
    name: str
    score: float
    matched: list[str] = field(default_factory=list)  # the index texts that matched best


@dataclass
class ContextItem:
    kind: str  # "card" | "section"
    slug: str
    ref: str  # card: the disease name; section: its path
    text: str
    tokens: int
    citations: list[str] = field(default_factory=list)
    licensed: bool = False
    units: dict[str, str] = field(default_factory=dict)  # card: claim or dose id -> its line
    sections: set[tuple[str, str, int]] = field(default_factory=set)  # section items: (source, path, ordinal)


@dataclass
class Retrieved:
    candidates: list[Candidate] = field(default_factory=list)
    items: list[ContextItem] = field(default_factory=list)
    abstain: str | None = None
    timings_ms: dict[str, float] = field(default_factory=dict)
    hybrid_order: list[str] = field(default_factory=list)  # before the rerank


def tokens(text: str) -> int:
    return len(text) // 4
