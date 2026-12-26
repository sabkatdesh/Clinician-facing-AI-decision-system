from collections import Counter

from app.ingestion.assemble import reading_order
from app.ingestion.models import Line
from app.ingestion.text import join_lines, vocabulary


def _line(name, x0, y0, x1):
    return Line(name, 1, (x0, y0, x1, y0 + 10), (x0, y0, x1, y0 + 10), name, "f", 10, "f", 10, False)


def _names(lines):
    return [line.id for line in lines]


def test_two_columns():
    lines = [_line("r1", 320, 50, 550), _line("l2", 40, 62, 280), _line("l1", 40, 50, 280), _line("r2", 320, 62, 550)]
    assert _names(reading_order(lines, 612, 2)) == ["l1", "l2", "r1", "r2"]


def test_full_width_band():
    lines = [
        _line("r1", 320, 50, 550), _line("l1", 40, 50, 280), _line("wide", 40, 100, 550),
        _line("l2", 40, 150, 280), _line("r2", 320, 150, 550),
    ]  # fmt: skip
    assert _names(reading_order(lines, 612, 2)) == ["l1", "r1", "wide", "l2", "r2"]


def test_pieces_of_one_printed_line():
    lines = [_line("b", 120, 50.5, 200), _line("a", 40, 50, 110), _line("c", 40, 62, 200)]
    assert _names(reading_order(lines, 612, 1)) == ["a", "b", "c"]


def test_rotated(parsed, book):
    page = next(p for p in parsed[0] if p.number == 4)
    assert page.width > page.height
    table = next(t for t in book.tables if t.number == "1.2")
    assert table.rows == [["AGE", "SIGN", "TEST"], ["1 mo\nor 2 mo", "Cold toes", "Look"], ["", "Warm toes", "Touch"]]


def test_furniture(book):
    assert Counter(book.roles.values())["furniture"] == 4
    assert not any("RUNNING HEADER" in s.text for s in book.sections)


def test_advert_box_is_dropped(book):
    assert Counter(book.roles.values())["dropped"] == 2
    assert not any("advert" in s.text or "Website" in s.text for s in book.sections)


def test_text_continues_over_the_page_break(book):
    treatment = next(s for s in book.sections if s.title == "Treatment")
    assert treatment.text.endswith("Delta continues the treatment.")
    assert (treatment.page_start, treatment.page_end) == (2, 3)


def test_hyphens(book):
    zebra = next(s for s in book.sections if s.title == "Zebra Fever")
    assert "striped rash" in zebra.text  # the book has "striped"
    treatment = next(s for s in book.sections if s.title == "Treatment")
    assert "amber-coated" in treatment.text  # two known words, "ambercoated" is not one


def test_number_ranges_keep_their_hyphen():
    lines = ["for 1-", "2 weeks"]
    assert join_lines(lines, vocabulary(lines)) == "for 1-2 weeks"


def test_figures(book):
    figures = {f.number: f for f in book.figures}
    assert figures["1.1"].kind == "vector" and len(figures["1.1"].label_line_ids) == 1
    assert figures["1.2"].kind == "raster"
    titles = {s.key: s.title for s in book.sections}
    assert titles[figures["1.1"].section_key] == "Treatment"
    assert titles[figures["1.2"].section_key] == "Clinical Features"
