"""Does the parsed book hold everything the PDF holds, once? Numbers and page references only, never book text."""

from __future__ import annotations

import hashlib
from collections import Counter

from app.ingestion.assemble import Book
from app.ingestion.models import ParsedPage
from app.ingestion.outline import Node
from app.ingestion.text import join_lines, tokens, vocabulary

ASSIGNED = ("section", "title", "table", "figure", "figure_label")
SET_ASIDE = ("furniture", "dropped")


def _size(text: str) -> int:
    return len("".join(text.split()))


def fingerprint(book: Book) -> str:
    parts = [f"{s.key}:{s.content_hash}" for s in book.sections]
    parts += [f"{t.number}:{t.content_hash}" for t in book.tables]
    parts += [f"{f.number}:{f.content_hash}" for f in book.figures]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def report(book: Book, pages: list[ParsedPage], nodes: list[Node], raw_pages: dict[int, list[str]]) -> dict:
    """`raw_pages` holds each page's lines read straight from the PDF, without our parser."""
    lines = {x.id: x for p in pages for x in p.lines}
    sizes: Counter[str] = Counter()
    for line_id, line in lines.items():
        sizes[book.roles.get(line_id, "orphan")] += _size(line.text)
    content = sum(sizes.values()) - sum(sizes[role] for role in SET_ASIDE)
    assigned = sum(sizes[role] for role in ASSIGNED)

    owners = [i for s in book.sections for i in s.line_ids]
    owners += [i for t in book.tables for i in t.line_ids]
    owners += [i for f in book.figures for i in [*f.line_ids, *f.label_line_ids]]
    twice = sorted(i for i, n in Counter(owners).items() if n > 1)
    orphans = sorted(set(lines) - set(book.roles))

    vocab = vocabulary(text for page in raw_pages.values() for text in page)
    raw: Counter[str] = Counter()
    for page in raw_pages.values():
        raw.update(tokens(join_lines(page, vocab)))
    aside = tokens(" ".join(lines[i].text for i, role in book.roles.items() if role in SET_ASIDE and i in lines))
    label_text = " ".join(lines[i].text for i, role in book.roles.items() if role == "figure_label" and i in lines)
    stored: Counter[str] = Counter()
    repeated: Counter[str] = Counter()
    for s in book.sections:
        printed_title = " ".join(lines[i].text for i in s.line_ids if book.roles.get(i) == "title" and i in lines)
        stored.update(tokens(f"{printed_title} {s.text}"))
    for t in book.tables:
        cells = " ".join(cell for row in t.rows for cell in row)
        stored.update(tokens(f"table {t.number} {t.caption} {cells} {t.notes}"))
        header = " ".join(cell for row in t.rows[: t.header_rows] for cell in row)
        for _ in t.pages[1:]:  # printed again on every further page, kept once
            repeated.update(tokens(f"table {t.number} {t.caption} cont'd {header}"))
    for f in book.figures:
        stored.update(tokens(" ".join(lines[i].text for i in f.line_ids if i in lines)))
    content_raw = raw - aside - tokens(label_text)
    missing = content_raw - stored - repeated
    extra = stored - raw

    here = {n.key for n in nodes if n.page in set(book.pages)}
    made = Counter(s.key for s in book.sections)
    methods = Counter(book.anchor_methods[k] for k in here if k in book.anchor_methods)
    keys = [n.key for n in nodes]
    return {
        "pages": len(pages),
        "outline_nodes": len(here),
        "outline_covered": sum(made[key] == 1 for key in here),
        "anchors": dict(sorted(methods.items())),
        "not_anchored": [[keys.index(k), n.page] for n in nodes if book.anchor_methods.get(k := n.key) == "page"],
        "headings_without_outline": [[page, len(ids)] for page, ids, _ in book.extra_headings],
        "characters": dict(sorted(sizes.items())),
        "text_coverage": round(assigned / content, 5) if content else 1.0,
        "orphan_lines": orphans,
        "lines_used_twice": twice,
        "words_raw": sum(content_raw.values()),
        "words_missing": sum(missing.values()),
        "words_missing_share": round(sum(missing.values()) / max(1, sum(content_raw.values())), 5),
        "words_extra": sum(extra.values()),
        "sections": len(book.sections),
        "sections_with_text": sum(bool(s.text) for s in book.sections),
        "tables": len(book.tables),
        "tables_dosing": sum(t.is_dosing for t in book.tables),
        "tables_to_review": [[t.number, t.pages[0]] for t in book.tables if t.needs_review],
        "captions_without_table": book.orphan_captions,
        "figures": dict(sorted(Counter(f.kind for f in book.figures).items())),
        "pages_almost_empty": [p.number for p in pages if sum(_size(x.text) for x in p.lines) < 50],
        "fingerprint": fingerprint(book),
    }


def failures(result: dict) -> list[str]:
    checks = {
        "outline coverage is not 100%": result["outline_covered"] == result["outline_nodes"],
        "headings were not found on their page": not result["not_anchored"],
        "text coverage is under 99%": result["text_coverage"] >= 0.99,
        "more than 1% of the words are missing": result["words_missing_share"] <= 0.01,
        "lines are used twice": not result["lines_used_twice"],
    }
    return [name for name, passed in checks.items() if not passed]


def to_markdown(result: dict) -> str:
    """Numbers only, safe for the milestone file."""

    def short(value):
        if isinstance(value, list) and len(value) > 12:
            return f"{len(value)} items"
        return value if not isinstance(value, dict) else ", ".join(f"{k} {v}" for k, v in value.items())

    rows = [f"| {key.replace('_', ' ')} | {short(value)} |" for key, value in result.items()]
    verdict = "; ".join(failures(result)) or "all QA gates pass"
    return "\n".join(["| Metric | Value |", "| --- | --- |", *rows, "", f"Result: {verdict}"])
