"""Rows that the publisher separated with space only, not with a line. All text here is invented."""

from app.ingestion.geometry import TableRegion
from app.ingestion.models import Line, ParsedPage, Word
from app.ingestion.parsers.rules import grid_from_rules

LEFT = (0, 100, 200, 300)


def _grid(rows: list[list[list[tuple[int, str]]]], columns: int):
    """rows -> cells -> (offset from the row's top, text). A rule is drawn between rows only."""
    lines, rules, top = [], [], 0.0
    for row in rows:
        rules += [(LEFT[c], top, LEFT[c] + 95, top) for c in range(columns)]
        bottom = top
        for column, cell in enumerate(row):
            for offset, text in cell:
                y = top + 2 + offset
                box = (LEFT[column] + 4, y, LEFT[column] + 60, y + 8)
                name = f"1:{len(lines)}:0"
                lines.append(Line(name, 1, box, box, text, "Body", 8, "Body", 8, False, (Word(box, text),)))
                bottom = max(bottom, y + 10)
        top = bottom
    body = (0, 0, LEFT[columns - 1] + 95, top)
    rules += [(LEFT[c], top, LEFT[c] + 95, top) for c in range(columns)]
    page = ParsedPage(1, "1", 612, 783, lines, [], rules, [])
    region = TableRegion("1.1", "Teas", False, (0, -10, 395, 0), body, True, (), tuple(x.id for x in lines), ())
    return grid_from_rules(page, region)


HEAD = [[(0, "Tea")], [(0, "Leaf")], [(0, "Dose")]]


def test_space_after_a_short_cell_separates_rows():
    """The dose waits for the longer leaf name, so the second dose belongs to the second leaf."""
    row = [[(0, "Amber")], [(0, "Long leaf"), (9, "name"), (21, "Short leaf")], [(0, "1 mg"), (21, "2 mg")]]
    table = _grid([HEAD, row], 3)
    assert table.cells[1:] == [["Amber", "Long leaf\nname", "1 mg"], ["", "Short leaf", "2 mg"]]
    assert not table.unsure_rows


def test_independent_lists_stay_in_one_row():
    """Tightly set lists that only sometimes line up say nothing about each other."""
    first = [[(0, "Amber")], [(0, "a"), (12, "b"), (24, "c")], [(0, "x"), (12, "y")]]
    second = [[(0, "Jade")], [(0, "d"), (12, "e")], [(0, "z"), (12, "w")]]
    table = _grid([HEAD, first, second], 3)
    assert table.cells[1:] == [["Amber", "a\nb\nc", "x\ny"], ["Jade", "d\ne", "z\nw"]]
    assert not table.unsure_rows


def test_lists_that_always_line_up_are_rows_but_marked():
    first = [[(0, "Amber")], [(0, "mild"), (12, "severe")], [(0, "1 mg"), (12, "2 mg")]]
    second = [[(0, "Jade")], [(0, "mild"), (12, "severe")], [(0, "3 mg"), (12, "4 mg")]]
    table = _grid([HEAD, first, second], 3)
    assert table.cells[1:] == [
        ["Amber", "mild", "1 mg"], ["", "severe", "2 mg"], ["Jade", "mild", "3 mg"], ["", "severe", "4 mg"],
    ]  # fmt: skip
    assert table.unsure_rows


def test_no_row_starts_inside_a_paragraph():
    row = [[(0, "Amber")], [(0, "a"), (21, "b")], [(0, "one"), (9, "long"), (18, "text"), (27, "goes on")]]
    assert len(_grid([HEAD, row], 3).cells) == 2


def test_new_row_with_a_new_label():
    row = [[(0, "Amber"), (30, "Jade")], [(0, "a"), (9, "b"), (18, "c"), (30, "d")]]
    table = _grid([[[(0, "Tea")], [(0, "Leaf")]], row], 2)
    assert table.cells[1:] == [["Amber", "a\nb\nc"], ["Jade", "d"]]


def test_level_entries_in_one_row_only_are_marked_not_split():
    """Another row shows the lists are independent, so this one stays whole, but a person should look."""
    first = [[(0, "Amber"), (12, "Jade")], [(0, "a"), (12, "b")]]
    second = [[(0, "Salt"), (12, "Cold")], [(0, "c")]]
    third = [[(0, "Mint"), (12, "Rose")], [(0, "d"), (9, "d2"), (21, "e")]]
    table = _grid([[[(0, "Tea")], [(0, "Leaf")]], first, second, third], 2)
    assert len(table.cells) == 4 and table.unsure_rows


def test_heading_over_several_columns_goes_to_the_first():
    names = [("Tea", 4, 14), ("Doses", 202, 2), ("mean", 104, 14), ("range", 204, 14)]
    names += [("Amber", 4, 26), ("1", 104, 26), ("2", 204, 26), ("Salt", 4, 42), ("3", 104, 42), ("4", 204, 42)]
    lines = []
    for i, (text, x, y) in enumerate(names):
        box = (x, y, x + 40, y + 8)
        lines.append(
            Line(f"1:{i}:0", 1, box, box, text, "Head" if y < 20 else "Body", 8, "Body", 8, False, (Word(box, text),))
        )
    rules = [
        (100, 12, 295, 12),
        (0, 24, 95, 24),
        (100, 24, 195, 24),
        (200, 24, 295, 24),
        (0, 40, 295, 40),
        (0, 56, 295, 56),
    ]
    region = TableRegion("1.1", "T", False, (0, -9, 295, 0), (0, 0, 295, 56), True, (), tuple(x.id for x in lines), ())
    table = grid_from_rules(ParsedPage(1, "1", 612, 783, lines, [], rules, []), region)
    assert table.cells == [["Tea", "Doses", ""], ["", "mean", "range"], ["Amber", "1", "2"], ["Salt", "3", "4"]]


def test_a_little_spare_space_is_proof_enough():
    """Two lines of a label (9 + 15) beside two short paragraphs (12 + 12): the third entry was moved down by 3."""
    first = [[(0, "Amber")], [(0, "a"), (12, "b"), (21, "b2"), (36, "c")], [(0, "1"), (12, "2"), (24, "3"), (36, "4")]]
    second = [[(0, "Jade")], [(0, "d")], [(0, "5"), (12, "6")]]
    table = _grid([HEAD, first, second], 3)
    assert [row[2] for row in table.cells[1:]] == ["1", "2\n3", "4", "5\n6"]
