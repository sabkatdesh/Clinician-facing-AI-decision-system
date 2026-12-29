"""The retrieval eval set (M05a): must-have facts, queries and findings vignettes, all in our own words."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.cards.checks import longest_shared_run
from eval.retrieval.metrics import contains_value

DATASETS = Path(__file__).resolve().parents[1] / "datasets"
COPY_LIMIT = 10  # consecutive words shared with a cited page, the same limit as the cards (ADR 0017)
Lang = Literal["en", "bn", "banglish"]
Status = Literal["draft", "approved"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceRef(_Strict):
    source: str
    section_key: str
    page: str  # the printed page


class Anchors(_Strict):
    card: list[str] = []  # claim or dose ids of this disease's card


class Fact(_Strict):
    id: str = Field(pattern=r"^[a-z0-9-]+-F\d{2,}$")
    category: Literal["criteria", "feature", "exam", "investigation", "management", "dose", "red_flag"]
    table: bool = False
    text: str = Field(min_length=1)
    values: list[str] = []  # numbers with units that retrieved text must hold, as the page prints them
    source: list[SourceRef] = Field(min_length=1)
    anchors: Anchors = Anchors()

    @property
    def is_dose(self) -> bool:
        return self.table or self.category == "dose"

    @model_validator(mode="after")
    def _values_for_doses(self):
        if self.is_dose and not self.values:
            raise ValueError("a dose or table fact needs values")
        return self


class _Dataset(_Strict):
    version: int
    status: Status = "draft"
    approved_by: str | None = None

    @model_validator(mode="after")
    def _approved_needs_name(self):
        if self.status == "approved" and not self.approved_by:
            raise ValueError("an approved file needs approved_by")
        return self


def _unique(ids: list[str]) -> None:
    if len(ids) != len(set(ids)):
        raise ValueError("ids must be unique")


class FactFile(_Dataset):
    disease: str
    card_hash: str
    facts: list[Fact]

    @model_validator(mode="after")
    def _ids(self):
        _unique([f.id for f in self.facts])
        return self


class Query(_Strict):
    id: str
    disease: str
    text: str
    lang: Lang
    fact_ids: list[str] = []


class QueryFile(_Dataset):
    queries: list[Query]

    @model_validator(mode="after")
    def _ids(self):
        _unique([q.id for q in self.queries])
        return self


class Findings(_Strict):
    age_months: int | None = None
    sex: str | None = None
    complaint: str
    positives: list[str]
    negatives: list[str] = []
    vitals: dict[str, float | str] = {}


class Vignette(_Strict):
    id: str
    expected: str | None  # None: nothing in the knowledge base fits
    acceptable: list[str] = []
    findings: Findings
    lang: Lang


class VignetteFile(_Dataset):
    vignettes: list[Vignette]

    @model_validator(mode="after")
    def _ids(self):
        _unique([v.id for v in self.vignettes])
        return self


def split_of(item_id: str) -> str:
    """Fixed by the id, so nobody can move an item to the split it does better in."""
    return "tune" if int(hashlib.sha256(item_id.encode()).hexdigest(), 16) % 5 < 2 else "test"


@dataclass(frozen=True)
class Truth:
    """What one disease's facts are checked against."""

    card_hash: str
    card_ids: set[str]
    sections: Mapping[tuple[str, str], tuple[str, int]]  # (source, section key) -> (path, ordinal)
    page_text: Mapping[tuple[str, str], str]  # (source, printed page) -> text


def section_refs(fact: Fact, sections: Mapping[tuple[str, str], tuple[str, int]]) -> set[tuple[str, str, int]]:
    """The database names of the sections a fact comes from."""
    return {
        (s.source, *sections[s.source, s.section_key]) for s in fact.source if (s.source, s.section_key) in sections
    }


def check_facts(file: FactFile, truth: Truth) -> list[str]:
    problems = []
    if file.card_hash != truth.card_hash:
        problems.append(f"{file.disease}: the card changed since the anchors were set")
    for fact in file.facts:
        problems += [f"{fact.id}: unknown card id {i}" for i in fact.anchors.card if i not in truth.card_ids]
        pages = []
        for ref in fact.source:
            if (ref.source, ref.section_key) not in truth.sections:
                problems.append(f"{fact.id}: unknown section {ref.source} {ref.section_key}")
            if (ref.source, ref.page) not in truth.page_text:
                problems.append(f"{fact.id}: unknown page {ref.source} {ref.page}")
            else:
                pages.append(truth.page_text[ref.source, ref.page])
        for value in fact.values:
            if pages and not any(contains_value(page, value) for page in pages):
                problems.append(f"{fact.id}: value {value!r} is not on the cited page")
        if any(longest_shared_run(fact.text, page) >= COPY_LIMIT for page in pages):
            problems.append(f"{fact.id}: copied wording")
    return problems


def check_queries(file: QueryFile, fact_ids: Mapping[str, set[str]]) -> list[str]:
    problems = []
    for query in file.queries:
        if query.disease not in fact_ids:
            problems.append(f"{query.id}: no facts for {query.disease}")
            continue
        problems += [f"{query.id}: unknown fact {i}" for i in query.fact_ids if i not in fact_ids[query.disease]]
    return problems


def check_vignettes(file: VignetteFile, diseases: set[str]) -> list[str]:
    return [
        f"{v.id}: unknown disease {name}"
        for v in file.vignettes
        for name in [*([v.expected] if v.expected else []), *v.acceptable]
        if name not in diseases
    ]


def _read(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_facts(folder: Path = DATASETS / "facts") -> dict[str, FactFile]:
    files = [FactFile.model_validate(_read(p)) for p in sorted(folder.glob("*.yaml"))]
    return {f.disease: f for f in files}


def load_queries(folder: Path = DATASETS / "retrieval" / "queries") -> list[Query]:
    return [q for p in sorted(folder.glob("*.yaml")) for q in QueryFile.model_validate(_read(p)).queries]


def load_vignettes(folder: Path = DATASETS / "retrieval" / "vignettes") -> list[Vignette]:
    return [v for p in sorted(folder.glob("*.yaml")) for v in VignetteFile.model_validate(_read(p)).vignettes]


def folder_hash(*folders: Path) -> str:
    """One short name for the exact content of a dataset."""
    digest = hashlib.sha256()
    for path in sorted(p for folder in folders for p in folder.glob("*.yaml")):
        digest.update(path.name.encode() + path.read_text(encoding="utf-8").encode())
    return digest.hexdigest()[:12]
