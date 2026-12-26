from dataclasses import replace

import pytest

from app.ingestion.outline import read_outline
from app.ingestion.qa import failures, report, to_markdown
from app.ingestion.run import Ingestion


@pytest.fixture
def check(pdf, parsed, profile, tmp_path):
    raw = Ingestion(profile, pdf, tmp_path).raw_lines([p.number for p in parsed[0]])
    return lambda book: report(book, parsed[0], read_outline(pdf, profile), raw)


def test_clean_book_passes(check, book):
    result = check(book)
    assert failures(result) == []
    assert (result["outline_covered"], result["outline_nodes"], result["text_coverage"]) == (11, 11, 1.0)
    assert (result["words_missing"], result["orphan_lines"], result["lines_used_twice"]) == (0, [], [])


def test_dropped_line(check, book):
    """Text that never reached a section is found although every line has a role."""
    sections = [replace(s, text="") if s.title == "Clinical Features" else s for s in book.sections]
    result = check(replace(book, sections=sections))
    assert result["words_missing"] == 13 and "more than 1% of the words are missing" in failures(result)


def test_duplicate_line(check, book):
    first, second, *rest = book.sections
    stolen = replace(second, line_ids=[*second.line_ids, first.line_ids[0]])
    result = check(replace(book, sections=[first, stolen, *rest]))
    assert result["lines_used_twice"] == [first.line_ids[0]] and "lines are used twice" in failures(result)


def test_orphan(check, book):
    lost = next(i for i, role in book.roles.items() if role == "section")
    result = check(replace(book, roles={i: r for i, r in book.roles.items() if i != lost}))
    assert result["orphan_lines"] == [lost] and result["text_coverage"] < 1


def test_heading_not_found_fails(check, book):
    lost = book.sections[3].key
    result = check(replace(book, anchor_methods={**book.anchor_methods, lost: "page"}))
    assert "headings were not found on their page" in failures(result)


def test_missing_section(check, book):
    result = check(replace(book, sections=book.sections[:-1]))
    assert "outline coverage is not 100%" in failures(result)


def test_report_has_no_book_text(check, book):
    text = to_markdown(check(book)).lower()
    assert not any(word in text for word in ("stripe", "amber", "zebra", "salt"))
