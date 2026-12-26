from app.ingestion.tables import merge_rows, number_check


def _table(book, number):
    return next(t for t in book.tables if t.number == number)


def test_merge_continued(book):
    table = _table(book, "1.1")
    assert table.rows == [
        ["DRUG", "DOSE"], ["Amber tea", "10 mg/kg"], ["Salt tea", "2.5 mg/kg"], ["Cold tea", "40 mg/kg"],
    ]  # fmt: skip
    assert (table.pages, table.labels, table.header_rows) == ([2, 3], ["1", "2"], 1)
    assert table.caption == "Doses of Tea" and table.notes == "mg, Milligram."
    assert not table.needs_review


def test_table_belongs_to_the_citing_section(book):
    titles = {s.key: s.title for s in book.sections}
    assert titles[_table(book, "1.1").section_key] == "Etiology"
    assert titles[_table(book, "1.2").section_key] == "3 Lantern Itch"


def test_table_text_is_not_in_the_sections(book):
    assert not any("mg/kg" in s.text or "Milligram" in s.text for s in book.sections)


def test_number_check_catches_change():
    cells = [["Amber tea", "10 mg/kg"], ["Salt tea", "2.5 mg/kg"]]
    assert number_check("Amber tea 10 mg/kg Salt tea 2.5 mg/kg", cells) == {}
    assert number_check("Amber tea 10 mg/kg Salt tea 25 mg/kg", cells) == {"2.5": 1, "25": -1}


def test_different_widths_are_flagged():
    rows, same = merge_rows([["A", "B"], ["1", "2"]], 1, [["3", "4", "5"]])
    assert rows[-1] == ["3", "4", "5"] and rows[0] == ["A", "B", ""] and not same


def test_dosing_flag(book):
    assert _table(book, "1.1").is_dosing and not _table(book, "1.2").is_dosing
