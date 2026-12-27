"""Figures: where the drawing is, and the notes that a person or Claude wrote about it. No model is called."""

from dataclasses import replace

import pymupdf
import pytest
import yaml

from app.ingestion.figures import FigureNote, NotesError, describe_all, figure_region, load_notes, render


@pytest.fixture
def figure(book):
    return book.figures[0]


@pytest.fixture
def tell(book, parsed, profile):
    pages = {p.number: p for p in parsed[0]}
    return lambda notes, rules=profile: describe_all(book, pages, rules, notes, "someone")


def note(**values):
    return FigureNote(**({"kind": "picture", "purpose": "Shows tea."} | values))


def test_picture_note_is_searchable(tell, figure):
    told = tell({figure.number: note()})[figure.number]
    assert (told.text, told.search_text, told.model, told.needs_review) == (
        "Shows tea.", "Shows tea.", "someone", False)  # fmt: skip


def test_unchecked_flowchart_steps_never_reach_search(tell, figure):
    told = tell({figure.number: note(kind="flowchart", steps=["Salty? -> [Yes] Drink"])})[figure.number]
    assert told.text == "Shows tea.\n- Salty? -> [Yes] Drink"
    assert told.search_text == "Shows tea."
    assert told.needs_review and told.reasons == ["flowchart steps not checked by a doctor"]


def test_checked_flowchart_is_searchable(tell, figure):
    checked = note(kind="flowchart", steps=["Salty? -> [Yes] Drink"], doubts=["Which arrow?"], checked_by="Dr. Test")
    told = tell({figure.number: checked})[figure.number]
    assert told.search_text == told.text and "Drink" in told.text and not told.needs_review


def test_unknown_number_flagged(tell, figure):
    told = tell({figure.number: note(purpose="Shows 987 cups.")})[figure.number]
    assert told.needs_review and told.reasons == ["numbers not on the page: 987"]


def test_doubt_flagged(tell, figure):
    told = tell({figure.number: note(doubts=["The label is unclear."])})[figure.number]
    assert told.needs_review and told.reasons == ["doubt: The label is unclear."]
    assert "unclear" not in told.search_text


def test_missing_note_keeps_the_caption(tell, figure):
    told = tell({})[figure.number]
    assert (told.text, told.search_text, told.model) == (figure.caption, figure.caption, None)
    assert told.needs_review and told.reasons == ["no note written"]


def test_caption_only_needs_no_note(tell, figure, profile):
    rules = profile.describe.model_copy(update={"caption_only": [figure.number]})
    told = tell({}, profile.model_copy(update={"describe": rules}))[figure.number]
    assert (told.text, told.model, told.needs_review) == (figure.caption, None, False)


def test_note_for_an_unknown_figure_is_refused(tell):
    with pytest.raises(NotesError):
        tell({"99.99": note()})


def write(folder, name, value):
    (folder / name).write_text(yaml.safe_dump(value), encoding="utf-8")


def test_notes_are_read_from_every_file(tmp_path):
    write(tmp_path, "a.yaml", {"1.1": {"kind": "picture", "purpose": "One."}})
    write(tmp_path, "b.yaml", {"1.2": {"kind": "chart", "purpose": "Two."}})
    assert {n: x.purpose for n, x in load_notes(tmp_path).items()} == {"1.1": "One.", "1.2": "Two."}
    assert load_notes(tmp_path / "missing") == {}


@pytest.mark.parametrize("bad", [{"kind": "poem", "purpose": "x"}, {"kind": "chart", "purpose": " "},
                                 {"kind": "chart", "purpose": "x", "step": []}])  # fmt: skip
def test_bad_note_names_the_figure(tmp_path, bad):
    write(tmp_path, "a.yaml", {"1.1": bad})
    with pytest.raises(NotesError, match="1.1"):
        load_notes(tmp_path)


def test_same_figure_twice_is_refused(tmp_path):
    for name in ("a.yaml", "b.yaml"):
        write(tmp_path, name, {"1.1": {"kind": "picture", "purpose": "One."}})
    with pytest.raises(NotesError, match="1.1"):
        load_notes(tmp_path)


def test_render_gives_a_picture(book, parsed, profile, pdf, figure):
    page = next(p for p in parsed[0] if p.number == figure.page)
    assert pymupdf.Pixmap(render(pdf, page, figure_region(figure, page, book, profile))).width > 50


def test_region_holds_the_drawing_and_the_caption(book, parsed, profile):
    page = next(p for p in parsed[0] if p.number == 3)
    (figure,) = [f for f in book.figures if f.page == 3]
    box = figure_region(figure, page, book, profile)
    assert box[0] <= 306 and 298 <= box[1] <= 312 and 348 <= box[3] <= 360  # label to caption, no text above it


def test_region_never_takes_running_text(book, parsed, profile):
    page = next(p for p in parsed[0] if p.number == 3)
    (figure,) = [f for f in book.figures if f.page == 3]
    crossing = replace(page, images=[(200.0, 190.0, 420.0, 340.0)])  # reaches into the other column
    box = figure_region(figure, crossing, book, profile)
    inside = [
        x for x in page.lines if book.roles[x.id] == "section" and box[1] < x.bbox[1] < box[3] and x.bbox[2] < 306
    ]
    assert len(inside) <= 2


def test_sideways_figure_uses_the_whole_page(book, parsed, profile):
    page = next(p for p in parsed[0] if p.number == 3)
    (figure,) = [f for f in book.figures if f.page == 3]
    turned = replace(page, lines=[replace(x, rotated=x.id in figure.line_ids) for x in page.lines])
    assert figure_region(figure, turned, book, profile) is None


def test_drawing_beside_its_caption(book, parsed, profile):
    page = next(p for p in parsed[0] if p.number == 3)
    (figure,) = [f for f in book.figures if f.page == 3]
    beside = [
        replace(x, bbox=(60.0, 420.0, 100.0, 430.0)) if book.roles[x.id] == "figure_label"
        else replace(x, bbox=(320.0, 560.0, 500.0, 572.0)) if x.id in figure.line_ids else x
        for x in page.lines
    ]  # fmt: skip
    box = figure_region(figure, replace(page, lines=beside, images=[(42.0, 400.0, 290.0, 580.0)]), book, profile)
    assert box == (42.0, 400.0, 500.0, 580.0)
