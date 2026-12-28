from app.ingestion.models import Line
from app.ingestion.outline import SEPARATOR, anchor, build_nodes, nodes_from_headings


def _by_path(book):
    return {(s.path, s.occurrence): s for s in book.sections}


def test_every_node_once(book, parsed):
    _, nodes = parsed
    assert [s.key for s in book.sections] == [n.key for n in nodes]
    assert len({s.key for s in book.sections}) == 11
    assert set(book.anchor_methods.values()) == {"heading"}


def test_repeated_titles_in_order(book):
    sections = _by_path(book)
    first = sections[SEPARATOR.join(["Part One", "Zebra Fever", "Etiology"]), 0]
    second = sections[SEPARATOR.join(["Part One", "Harbor Cough", "Etiology"]), 0]
    assert first.text.startswith("Bravo") and second.text.startswith("Echo")


def test_same_path_twice_gets_its_own_key():
    nodes = build_nodes([(1, "A", 1), (2, "Case", 1), (2, "Case", 2)])
    assert [n.occurrence for n in nodes] == [0, 0, 1] and len({n.key for n in nodes}) == 3


def test_wrapped_heading(book):
    section = next(s for s in book.sections if s.title.startswith("Long Heading"))
    assert section.text.startswith("Golf is short.") and "Over Two Lines" not in section.text


def test_box_across_the_columns_is_read_last(book):
    sections = {s.title: s.text for s in book.sections}
    assert sections["Key Points"] == "Kilo is left in the box. Lima is right in the box."
    assert sections["Clinical Features"].endswith("Right column text above the box.")


def _anchor_one(title, printed, font="Helvetica-Bold", profile=None):
    lines = [
        Line(str(i), 1, (0, i, 9, i + 1), (0, i, 9, i + 1), t, font, 11, font, 11, False) for i, t in enumerate(printed)
    ]
    return anchor(build_nodes([(1, title, 1)]), {1: lines}, profile)[0]


def test_heading_inside_a_paragraph(profile):
    found = _anchor_one("Etiology.", ["Text before.", "Etiology. Salt is the cause."], "Times-Roman", profile)
    assert (found.method, found.index, found.line_ids) == ("run_in", 1, ())  # the line stays in the text


def test_heading_spelled_differently(profile):
    found = _anchor_one(
        "Amber (Salt Tea) and Cold Toes", ["Other", "Amber (Salt Teas)", "and Cold Toes"], profile=profile
    )
    assert (found.method, found.line_ids) == ("similar", ("1", "2"))
    assert _anchor_one("Quite Another Title", ["Other", "Amber"], profile=profile).method == "page"


def test_missing_reported(parsed, profile):
    from app.ingestion.assemble import assemble

    pages, nodes = parsed
    ghost = build_nodes([(1, "Not Printed Anywhere", 5)])
    book = assemble(pages, [*nodes, *ghost], profile)
    assert book.anchor_methods[ghost[0].key] == "page"


def test_font_fallback(book):
    assert [text for _, _, text in book.extra_headings] == ["Heading Without Outline"]
    assert any("Heading Without Outline" in s.text for s in book.sections)  # kept in the running text


def test_page_labels(book):
    labels = {s.title: (s.page_start, s.label_start) for s in book.sections}
    assert labels["Zebra Fever"] == (2, "1") and labels["3 Lantern Itch"] == (5, "3")
    assert next(t for t in book.tables if t.number == "1.2").labels == ["2.e1"]


def _heading(i, page, text, font, size, y, x=10):
    return Line(f"{page}:{i}", page, (x, y, x + 50, y + size), (x, y, x + 50, y + size), text, font, size, font, size,
                False)  # fmt: skip


def test_from_headings(profile):
    levels = [
        {"font": "Big", "size": 18, "level": 1},
        {"font": "Mid", "size": 9, "level": 4, "match": "^Chart"},
        {"font": "Mid", "size": 9, "level": 2},
    ]
    outline = profile.outline.model_copy(update={"source": "headings"}).model_dump()
    with_levels = profile.model_copy(update={"outline": type(profile.outline)(**outline | {"heading_levels": levels})})
    flows = {
        3: [
            _heading(0, 3, "07", "Big", 18, 10),  # a chapter number, not a title
            _heading(1, 3, "Zebra and", "Big", 18, 60),  # a title over two lines
            _heading(2, 3, "Harbor", "Big", 18, 80),
            _heading(3, 3, "plain text", "Body", 10, 110),
            _heading(4, 3, "1.1", "Mid", 9, 130),  # number and title on one row
            _heading(5, 3, "Lantern Itch", "Mid", 9, 130, x=80),
            _heading(6, 3, "Second Topic", "Mid", 9, 300),
            _heading(7, 3, "Chart 3. Steps", "Mid", 9, 400),
        ]
    }
    nodes = nodes_from_headings(flows, with_levels)
    assert [(n.level, n.title) for n in nodes] == [
        (1, "Zebra and Harbor"),
        (2, "1.1 Lantern Itch"),
        (2, "Second Topic"),
        (4, "Chart 3. Steps"),
    ]
    assert nodes[1].parent_key == nodes[0].key and nodes[1].page == 3
