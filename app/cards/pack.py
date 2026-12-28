"""The source pack of one disease: every section about it, page by page, for the drafter and the validator."""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass
from pathlib import Path

from app.cards.checks import SectionRef
from app.cards.registry import Disease
from app.ingestion.assemble import Book
from app.ingestion.models import Figure, Section, Table, from_json
from app.ingestion.profile import load_profile
from app.ingestion.run import ROOT, Ingestion
from app.ingestion.text import join_lines
from app.ingestion.transcript import load_pages, read_transcript

SOURCES = ("bd-dengue-2025", "bd-imci-2019", "who-pocket-book", "mollah", "nelson-essentials")
CHARS_PER_SOURCE = 45_000  # what one agent can read of one book without losing the rest
MENTIONS = 3  # a section naming the disease this often is picked even when its heading does not
ALWAYS = {"bd-imci-2019": ("check for general danger signs",)}  # applies to every sick child, names no disease


@dataclass(frozen=True)
class Part:
    label: str  # printed page
    text: str


@dataclass
class Source:
    slug: str
    priority: int
    sections: list[Section]
    parts: dict[str, list[Part]]  # section key -> its text on each page
    tables: list[Table]
    figures: list[Figure]
    refs: dict[str, frozenset[str]]  # section key -> printed pages it covers
    pages: dict[str, str]  # printed page -> the whole text of that page


@dataclass(frozen=True)
class Pick:
    section: Section
    why: str  # "heading" | "text" | "always"


def page_refs(refs: dict[str, frozenset[str]], tables: list[Table], figures: list[Figure]):
    """A section's tables and figures can stand on a later page than its text; those pages can be cited too."""
    out = dict(refs)
    for key, labels in [(t.section_key, t.labels) for t in tables] + [(f.section_key, [f.label]) for f in figures]:
        if key in out:
            out[key] |= frozenset(labels)
    return out


def load_source(name: str) -> Source:
    profile = load_profile(name)
    run = Ingestion(profile, ROOT / profile.file)
    slug, priority = profile.source.slug, profile.source.priority
    if profile.parser == "transcript":
        folder = run.store.root.parent / "transcript"
        book = read_transcript(folder, profile)
        pages = {s.label_start: str(load_pages(folder)[s.page_start]["text"]) for s in book.sections}
        parts = {s.key: [Part(s.label_start, s.text)] for s in book.sections}
        refs = {s.key: frozenset({s.label_start}) for s in book.sections}
        return Source(slug, priority, book.sections, parts, [], [], refs, pages)

    import pymupdf

    saved = run.store.get("book", f"{run.parser}-all")
    if saved is None:
        raise FileNotFoundError(f"{name} is not parsed; run `python -m app.ingestion.run qa --profile {name}`")
    book = from_json(Book, saved)
    parsed = run.load_pages()
    labels = {p.number: p.label for p in parsed}
    lines = {x.id: x for p in parsed for x in p.lines}
    vocab = run.vocabulary()
    parts, refs = {}, {}
    for s in book.sections:
        by_page: dict[int, list[str]] = {}
        for line_id in s.line_ids:
            if line_id in lines:
                by_page.setdefault(lines[line_id].page, []).append(lines[line_id].text)
        parts[s.key] = [Part(labels[n], join_lines(text, vocab)) for n, text in sorted(by_page.items())]
        refs[s.key] = frozenset(labels[n] for n in range(s.page_start, s.page_end + 1) if n in labels)
    with pymupdf.open(run.pdf) as document:
        pages = {label: document[n - 1].get_text("text") for n, label in labels.items()}
    refs = page_refs(refs, book.tables, book.figures)
    return Source(slug, priority, book.sections, parts, book.tables, book.figures, refs, pages)


def _pattern(disease: Disease) -> re.Pattern[str]:
    terms = sorted({disease.name, *disease.synonyms}, key=len, reverse=True)
    words = "|".join(r"\s+".join(map(re.escape, term.split())) for term in terms)
    return re.compile(rf"(?<!\w)(?:{words})(?!\w)", re.IGNORECASE)


def _rejoined(path: str) -> str:
    """A large first letter can be parsed as its own word ("S evere")."""
    return re.sub(r"(?<!\w)([B-HJ-Z]) (?=[a-z])", r"\1", path)


def select_sections(
    disease: Disease, source: Source, always: tuple[str, ...] | None = None
) -> tuple[list[Pick], list[Section]]:
    """(picked, left out although they mention the disease). The section type is never used (R15)."""
    pattern = _pattern(disease)
    wanted = ALWAYS.get(source.slug, ()) if always is None else always
    pages = set(disease.extra_pages.get(source.slug, ()))
    by_heading, by_text, left_out = [], [], []
    for section in source.sections:
        mentions = len(pattern.findall(section.text))
        if any(phrase in section.path.lower() for phrase in wanted):
            by_heading.append(Pick(section, "always"))
        elif any(part.label in pages for part in source.parts.get(section.key, ())):
            by_heading.append(Pick(section, "page"))
        elif pattern.search(section.path) or pattern.search(_rejoined(section.path)):
            by_heading.append(Pick(section, "heading"))
        elif mentions >= MENTIONS:
            by_text.append((mentions, section))
        elif mentions:
            left_out.append(section)
    by_text.sort(key=lambda item: -item[0])
    picks, used = [], 0
    for pick in by_heading + [Pick(s, "text") for _, s in by_text]:
        size = sum(len(part.text) for part in source.parts.get(pick.section.key, ()))
        if pick.why == "text" and used + size > CHARS_PER_SOURCE and picks:  # a heading match is never cut
            left_out.append(pick.section)
            continue
        used += size
        picks.append(pick)
    picks.sort(key=lambda p: p.section.seq)
    return picks, left_out


def _source_text(source: Source, picks: list[Pick]) -> str:
    out = [f"# {source.slug} (priority {source.priority}; lower number wins)"]
    keys = {p.section.key for p in picks}
    for pick in picks:
        section = pick.section
        out += ["", f"## section_key: {section.key}", f"{section.path} (picked by {pick.why})"]
        for part in source.parts.get(section.key, []):
            out += ["", f"### page {part.label}", part.text]
        for table in (t for t in source.tables if t.section_key == section.key):
            mark = " (check this table on the page)" if table.needs_review else ""
            out += ["", f"### table {table.number}, page {', '.join(table.labels)}: {table.caption}{mark}"]
            out += [" | ".join(row) for row in table.rows]
            out += [table.notes] if table.notes else []
    for figure in (f for f in source.figures if f.section_key in keys):
        note = "not checked: do not take steps from it"
        out += ["", f"Figure {figure.number}, page {figure.label}: {figure.caption} ({note})"]
    return "\n".join(out) + "\n"


def write_pack(disease: Disease, sources: list[Source], folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    index = [f"# Source pack: {disease.slug} ({disease.name})", "Names searched: " + ", ".join(
        [disease.name, *disease.synonyms]), ""]  # fmt: skip
    for source in sorted(sources, key=lambda s: s.priority):
        picks, left_out = select_sections(disease, source)
        if picks:
            text = _source_text(source, picks)
            (folder / f"{source.slug}.md").write_text(text, encoding="utf-8")
        size = sum(len(x.text) for p in picks for x in source.parts.get(p.section.key, ()))
        state = f"{source.slug}.md, {len(picks)} sections, {size} characters" if picks else "nothing found"
        index.append(f"## {source.slug} (priority {source.priority}): {state}")
        if left_out:
            index.append("Mention the disease but are not in the file:")
            index += [f"- {s.path} (page {s.label_start}, section_key {s.key})" for s in left_out[:40]]
        index.append("")
    (folder / "index.md").write_text("\n".join(index), encoding="utf-8")
    return folder


class PackLibrary:
    """What the code checks read: the same books the packs were made from."""

    def __init__(self, sources: list[Source]):
        self.sources = {s.slug: s for s in sources}

    def priority(self, source: str) -> int | None:
        return self.sources[source].priority if source in self.sources else None

    def section(self, source: str, key: str) -> SectionRef | None:
        labels = self.sources[source].refs.get(key) if source in self.sources else None
        return SectionRef(labels) if labels is not None else None

    def page_text(self, source: str, label: str) -> str:
        return self.sources[source].pages.get(label, "") if source in self.sources else ""


@functools.lru_cache(maxsize=1)
def all_sources() -> tuple[Source, ...]:
    return tuple(load_source(name) for name in SOURCES)
