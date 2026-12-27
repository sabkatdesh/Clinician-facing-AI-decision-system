"""Figures -> text. A person or Claude looks at the page and writes a note; the pipeline only reads the notes.

Notes are YAML files in data/ingestion/<slug>/notes/ (git-ignored, ADR 0008). No model is called here: vision models
misread the arrows of flowcharts (known-issues R14). No dose is ever read from a note (ADR 0004).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Literal

import pymupdf
import yaml
from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError

from app.ingestion.assemble import Book
from app.ingestion.geometry import by_rows, center, contains, table_regions, union
from app.ingestion.models import Box, Figure, ParsedPage
from app.ingestion.profile import BookProfile
from app.ingestion.text import numbers

MAX_SIDE, MAX_PIXELS = 1560, 1_150_000  # a size that is still easy to read

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class NotesError(ValueError):
    """A notes file is wrong."""


class FigureNote(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["flowchart", "chart", "diagram", "picture"]  # flowchart = anything a doctor could act on
    purpose: Text
    steps: list[Text] = []  # one arrow each: "box -> [label] box"
    doubts: list[Text] = []  # what the writer could not decide
    checked_by: Text | None = None  # the doctor who compared the note with the page


@dataclass(frozen=True)
class FigureText:
    text: str  # stored with the figure
    search_text: str  # goes into the chunks: never an unchecked decision step
    model: str | None  # who wrote it; None = the caption only
    needs_review: bool
    reasons: list[str] = field(default_factory=list)


def load_notes(folder: Path) -> dict[str, FigureNote]:
    notes: dict[str, FigureNote] = {}
    for path in sorted(folder.glob("*.yaml")):
        for number, value in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).items():
            if number in notes:
                raise NotesError(f"figure {number} has two notes")
            try:
                notes[number] = FigureNote.model_validate(value)
            except ValidationError as exc:
                where = ", ".join(".".join(map(str, e["loc"])) for e in exc.errors())
                raise NotesError(f"figure {number} in {path.name}: {where}") from None
    return notes


def _shared_width(a: Box, x0: float, x1: float) -> float:
    return min(a[2], x1) - max(a[0], x0)


def figure_region(figure: Figure, page: ParsedPage, book: Book, profile: BookProfile) -> Box | None:
    """The drawing above a caption, up to the nearest running text, table or other caption. None = not found."""
    boxes = {x.id: x.bbox for x in page.lines}
    captions = {f.number: union(boxes[i] for i in f.line_ids) for f in book.figures if f.page == page.number}
    caption = captions[figure.number]
    if any(x.rotated for x in page.lines if x.id in figure.line_ids):
        return None  # the drawing is printed sideways to its caption
    text = [boxes[i] for i in boxes if book.roles.get(i) == "section"]
    tables = [union([t.band, t.body]) for t in table_regions(page, profile) if t.drawn]
    walls = [boxes[i] for i in boxes if book.roles.get(i) in ("section", "title", "furniture")]
    walls += tables + [box for number, box in captions.items() if number != figure.number]
    labels = [boxes[i] for i in boxes if book.roles.get(i) == "figure_label"]
    adverts = [center(boxes[i]) for i in boxes if book.roles.get(i) == "dropped"]
    art = [
        box
        for box in [*(f.bbox for f in page.fills), *page.rules, *page.images, *labels]
        if (box[2] - box[0]) * (box[3] - box[1]) < 0.8 * page.width * page.height  # not the page background
        and not (box[3] - box[1] < 2 and box[2] - box[0] > 0.7 * page.width)  # nor the line under the running header
        and box[3] > profile.layout.margin_top
        and not (box[3] - box[1] < 200 and any(contains(box, a) for a in adverts))
        and not any(t[0] <= center(box)[0] <= t[2] and t[1] <= center(box)[1] <= t[3] for t in tables)
    ]
    middle = page.width / 2
    x0, x1 = (0.0, middle) if center(caption)[0] < middle else (middle, page.width)
    if caption[0] < middle - 20 and caption[2] > middle + 20:
        x0, x1 = 0.0, page.width
    found = None
    while True:
        top = max((w[3] for w in walls if w[3] <= caption[1] + 4 and _shared_width(w, x0, x1) > 15), default=0)
        mine = [b for b in art if b[1] >= top - 6 and b[3] <= caption[1] + 12 and x0 <= center(b)[0] <= x1]
        box = union([*mine, caption]) if mine else None
        if box is None or (found and box[3] - box[1] < 0.8 * (found[3] - found[1])):
            break  # widening ran into the other column's text: keep the narrower result
        if sum(contains(box, center(t)) for t in text) > 2:
            break  # running text is not part of a drawing
        found = box
        wider = min(x0, box[0]), max(x1, box[2])
        if wider == (x0, x1):
            break
        x0, x1 = wider
    if found and caption[1] - found[1] >= 25:
        return found
    # The caption stands beside the drawing: take the drawing that reaches over the caption's height.
    beside = [b for b in art if not any(contains(w, center(b)) for w in captions.values())]
    if len(captions) > 1 or not beside:
        return None
    box = union([*beside, caption])
    drawing = union(beside)
    level = drawing[1] < caption[1] and drawing[3] > caption[1]
    return box if level and sum(contains(box, center(t)) for t in text) <= 2 else None


def label_text(figure: Figure, page: ParsedPage, book: Book, box: Box | None) -> str:
    """The page's own text inside the figure (on the whole page when the figure was not found)."""
    captions = {i for f in book.figures for i in f.line_ids}
    inside = [
        x
        for x in page.lines
        if x.id not in captions
        and (book.roles.get(x.id) == "figure_label" if box is None else contains(box, center(x.bbox)))
    ]
    return " | ".join(x.text for x in by_rows(inside))


def render(pdf: Path, page: ParsedPage, box: Box | None) -> bytes:
    """The figure as PNG, upright. Kept in memory only."""
    with pymupdf.open(pdf) as document, pymupdf.open() as upright:
        source = document[page.number - 1]
        sheet = upright.new_page(width=page.width, height=page.height)
        sideways = abs(source.rect.width - page.width) > 1
        sheet.show_pdf_page(sheet.rect, document, page.number - 1, rotate=-90 if sideways else 0)
        clip = (pymupdf.Rect(box) + (-6, -6, 6, 6)) & sheet.rect if box else sheet.rect
        scale = min(4.0, MAX_SIDE / max(clip.width, clip.height), (MAX_PIXELS / (clip.width * clip.height)) ** 0.5)
        return sheet.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip).tobytes("png")


def describe_all(
    book: Book, pages: dict[int, ParsedPage], profile: BookProfile, notes: dict[str, FigureNote], written_by: str
) -> dict[str, FigureText]:
    """Figure number -> its text. The page's own numbers check the numbers in the note."""
    if unknown := notes.keys() - {f.number for f in book.figures}:
        raise NotesError(f"notes for figures that are not in the book: {sorted(unknown)}")

    def one(figure: Figure) -> FigureText:
        note = notes.get(figure.number)
        if note is None:
            skipped = figure.number in profile.describe.caption_only
            return FigureText(figure.caption, figure.caption, None, not skipped, [] if skipped else ["no note written"])
        text = "\n".join([note.purpose, *(f"- {s}" for s in note.steps)])
        if note.checked_by:
            return FigureText(text, text, written_by, False)
        page = pages[figure.page]
        printed = f"{figure.caption} {label_text(figure, page, book, figure_region(figure, page, book, profile))}"
        reasons = [f"doubt: {d}" for d in note.doubts]
        if note.kind == "flowchart":
            reasons.append("flowchart steps not checked by a doctor")
        if wrong := sorted(numbers(text).keys() - numbers(printed).keys()):
            reasons.append("numbers not on the page: " + ", ".join(wrong))
        return FigureText(text, note.purpose if note.kind == "flowchart" else text, written_by, bool(reasons), reasons)

    return {f.number: one(f) for f in book.figures}
