"""Checks done by code, before any agent reads the card: format, citations, numbers, copying and conflicts."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from pydantic import ValidationError

from app.cards.schema import Card, Cite, Dose

COPY_WORDS = 10  # this many shared words in a row with a cited page means redraft (ADR 0017)


@dataclass(frozen=True)
class SectionRef:
    labels: frozenset[str]  # printed pages the section covers


class Library(Protocol):
    def priority(self, source: str) -> int | None: ...
    def section(self, source: str, key: str) -> SectionRef | None: ...
    def page_text(self, source: str, label: str) -> str: ...


@dataclass(frozen=True)
class Problem:
    kind: str  # schema | citation | dose | number | copy | conflict
    where: str
    detail: str


@dataclass(frozen=True)
class CheckReport:
    problems: list[Problem]
    claims: int = 0
    doses: int = 0

    @property
    def ok(self) -> bool:
        return not self.problems


_TOKEN = re.compile(r"\d+(?:[.,]\d+)?|[^\W\d_]+|[^\w\s]")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_DASHES = str.maketrans(dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2212", "-"))


def _nfkc(text: str) -> str:
    """NFKC, but "1\u00bd" stays a 1 and a half (plain NFKC glues it into 11/2)."""
    return unicodedata.normalize("NFKC", re.sub(r"(?<=\d)(?=[\u00bc-\u00be\u2150-\u215e])", " ", text))


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(_nfkc(text).translate(_DASHES).lower())


def _words(text: str) -> list[str]:
    return [t for t in _tokens(text) if t[0].isalnum()]


def _numbers(text: str) -> set[str]:
    return {t for t in _tokens(text) if t[0].isdigit()}


def _values(printed: str) -> set[str]:
    """The numbers of a printed amount, a fraction also as its decimal value."""
    found = {n.replace(",", "") for n in _numbers(printed)}
    for grouped in re.findall(r"(?<!\d)\d{1,3}(?:[ \u00a0\u2009,]\d{3})+(?!\d)", _nfkc(printed)):
        found.add(re.sub(r"\D", "", grouped))
    for top, bottom in re.findall(r"(\d+)\s*[/\u2044]\s*([1-9]\d*)", _nfkc(printed)):
        found.add(format((Decimal(top) / Decimal(bottom)).normalize(), "f"))
    for whole, top, bottom in re.findall(r"(?<![\d.])(\d+) (\d+)\s*[/\u2044]\s*([1-9]\d*)", _nfkc(printed)):
        found.add(format((int(whole) + Decimal(top) / Decimal(bottom)).normalize(), "f"))
    return found


def _contains(haystack: list[str], needle: list[str]) -> bool:
    n = len(needle)
    return n > 0 and any(haystack[i : i + n] == needle for i in range(len(haystack) - n + 1))


def longest_shared_run(text: str, source: str) -> int:
    """The longest run of consecutive words that both texts have."""
    mine, theirs = _words(text), _words(source)
    best, row = 0, [0] * (len(theirs) + 1)
    for word in mine:
        previous = 0
        for j, other in enumerate(theirs, 1):
            previous, row[j] = row[j], previous + 1 if word == other else 0
            best = max(best, row[j])
    return best


def _pages(cites: list[Cite], library: Library) -> list[str]:
    return [library.page_text(c.source, c.page) for c in cites]


def check_citations(card: Card, library: Library) -> list[Problem]:
    problems = []
    items = [*card.claims(), *(("doses", dose) for dose in card.doses)]
    for where, item in items:
        for cite in item.cites:
            at = f"{where}/{item.id}"
            if library.priority(cite.source) is None:
                problems.append(Problem("citation", at, f"unknown source {cite.source!r}"))
                continue
            section = library.section(cite.source, cite.section_key)
            if section is None:
                problems.append(Problem("citation", at, f"unknown section {cite.source}:{cite.section_key}"))
            elif cite.page not in section.labels:
                problems.append(Problem("citation", at, f"page {cite.page} is not in section {cite.section_key}"))
    return problems


def _unbulleted(text: str) -> str:
    """A bullet glyph that reads as a lone "X" in one book's text layer can land inside a dose."""
    return re.sub(r"(?<!\S)X(?!\S)", " ", text)


def _dose_problems(dose: Dose, pages: list[str]) -> list[str]:
    wrong = []
    pages = [_unbulleted(p) for p in pages]
    printed = _tokens(_unbulleted(dose.printed))
    home = [p for p in pages if _contains(_tokens(p), printed)]
    if not home:
        wrong.append(f"{dose.printed!r} is not printed on a cited page")
    if dose.unit:
        unit = _tokens(dose.unit)
        if any(t.isalpha() for t in printed) and not _contains(printed, unit):
            wrong.append(f"unit {dose.unit!r} differs from the printed text {dose.printed!r}")
        elif home and not any(_contains(_tokens(p), unit) for p in home):
            wrong.append(f"unit {dose.unit!r} is not on the cited page")
    for name in ("amount_min", "amount_max"):
        value = getattr(dose, name)
        if value is not None and value not in {Decimal(n) for n in _values(dose.printed)}:
            wrong.append(f"{name} {value} is not in {dose.printed!r}")
    on_page = set().union(*map(_numbers, pages)) if pages else set()
    for name in ("frequency", "duration", "max_dose", "limits"):
        if missing := _numbers(getattr(dose, name) or "") - on_page:
            wrong.append(f"{name}: {', '.join(sorted(missing))} is not on a cited page")
    return wrong


def check_numbers(card: Card, library: Library) -> list[Problem]:
    problems = [
        Problem("dose", f"doses/{dose.id}", detail)
        for dose in card.doses
        for detail in _dose_problems(dose, _pages(dose.cites, library))
    ]
    for where, claim in card.claims():
        on_page = set().union(*map(_numbers, _pages(claim.cites, library)))
        if missing := _numbers(claim.text) - on_page:
            problems.append(Problem("number", f"{where}/{claim.id}", f"{', '.join(sorted(missing))} not on the page"))
    return problems


def check_overlap(card: Card, library: Library) -> list[Problem]:
    problems = []
    for where, claim in card.claims():
        run = max(longest_shared_run(claim.text, page) for page in _pages(claim.cites, library))
        if run >= COPY_WORDS:
            problems.append(Problem("copy", f"{where}/{claim.id}", f"{run} words in a row are copied"))
    return problems


def check_conflicts(card: Card, library: Library) -> list[Problem]:
    problems = []
    for conflict in card.conflicts:
        rank = {
            p.id: min((library.priority(c.source) or 101) for c in p.cites) for p in conflict.positions
        }  # fmt: skip
        if rank[conflict.preferred] != min(rank.values()):
            problems.append(Problem("conflict", f"conflict:{conflict.topic}", "preferred is not the highest source"))
    return problems


def run_all(data: dict, library: Library) -> CheckReport:
    try:
        card = Card.model_validate(data)
    except ValidationError as error:
        found = [
            Problem("schema", ".".join(str(x) for x in e["loc"]) or "card", e["msg"]) for e in error.errors()
        ]  # fmt: skip
        return CheckReport(found)
    problems = [
        p for check in (check_citations, check_numbers, check_overlap, check_conflicts) for p in check(card, library)
    ]
    return CheckReport(problems, claims=len(list(card.claims())), doses=len(card.doses))
