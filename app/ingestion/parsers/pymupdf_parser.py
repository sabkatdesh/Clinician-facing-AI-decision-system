"""PyMuPDF parser. `pymupdf` uses its table finder; `rules` reads the cells from the drawn lines and fills."""

from __future__ import annotations

import contextlib
import functools
import io
import re
from pathlib import Path

import pymupdf

from app.ingestion.geometry import center, contains, table_regions
from app.ingestion.models import Box, Fill, Line, ParsedPage, ParsedTable, Word
from app.ingestion.parsers.rules import grid_from_rules
from app.ingestion.profile import BookProfile
from app.ingestion.text import raised

_FLAGS = pymupdf.TEXTFLAGS_WORDS & ~pymupdf.TEXT_PRESERVE_LIGATURES


@functools.lru_cache(maxsize=1)
def open_pdf(path: Path) -> pymupdf.Document:
    return pymupdf.open(path)


def _turn(box, width: float, height: float, turn: int) -> Box:
    """Turn a box so that text running up (turn=1) or down (turn=-1) the page becomes horizontal."""
    x0, y0, x1, y1 = box
    if turn == 1:
        x0, y0, x1, y1 = height - y1, x0, height - y0, x1
    elif turn == -1:
        x0, y0, x1, y1 = y0, width - x1, y1, width - x0
    return (round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2))


def _direction(line: dict) -> int:
    dy = line["dir"][1]
    return 1 if dy < -0.5 else -1 if dy > 0.5 else 0


def page_label(page: pymupdf.Page, profile: BookProfile) -> str:
    if profile.pages.labels == "pdf":
        return page.get_label() or str(page.number + 1)
    return str(page.number + 1 - profile.pages.labels.offset)


def _rise(span: dict, main: dict, turn: int) -> float:
    """How far the span's baseline stands above the main one."""
    (x, y), (main_x, main_y) = span["origin"], main["origin"]
    return main_y - y if not turn else (main_x - x) * turn


def _small_digits(spans: list[dict], main: dict, turn: int) -> dict[int, str]:
    """Spans whose digits would change a number if written on the line: exponents and fractions set as raised/lowered."""
    out: dict[int, str] = {}
    for i, span in enumerate(spans[1:], 1):
        text, before = span["text"], spans[i - 1]["text"]
        if i in out or span["size"] > 0.8 * main["size"] or not re.fullmatch(r"[-\u2212]?\d+", text.strip()):
            continue
        if _rise(span, main, turn) < 1:
            continue
        j = i + 1
        while j < len(spans) and spans[j]["size"] <= 0.8 * main["size"] and not spans[j]["text"].strip():
            j += 1
        after = spans[j] if j < len(spans) else None
        if after and after["size"] <= 0.8 * main["size"] and re.match(r"\s*\d", after["text"]):
            if _rise(after, main, turn) < _rise(span, main, turn) - 1:
                out[i] = (" " if before[-1:].isalnum() else "") + text.strip() + "/"
                out.update({k: "" for k in range(i + 1, j)})
                out[j] = after["text"].lstrip()
                continue
        if before[-1:].isdigit():
            out[i] = raised(text)
    return out


def _split_by_baseline(spans: list[dict]) -> list[dict]:
    """In sideways text MuPDF joins raised and lowered characters into one span; take them apart again."""
    out: list[dict] = []
    for span in spans:
        for char in span["chars"]:
            last = out[-1] if out else None
            if last and last["of"] is span and abs(last["origin"][0] - char["origin"][0]) < 0.5:
                last["text"] += char["c"]
                last["chars"].append(char)
            else:
                part = {"of": span, "text": char["c"], "origin": char["origin"], "chars": [char]}
                out.append({**span, **part})
    for part in out:
        boxes = [char["bbox"] for char in part["chars"]]
        part["bbox"] = tuple(f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max)))
    return out


def _words_of(spans: list[dict], small: dict[int, str]) -> list[tuple[Box, str]]:
    """Words rebuilt from single characters, with the small digits written out."""
    words: list[tuple[list[float], str]] = []
    open_word = False
    for i, span in enumerate(spans):
        chars = [(c["bbox"], c["c"]) for c in span["chars"]]
        if i in small:
            box = span["bbox"]
            chars = [(box, c) for c in small[i]]
        for box, char in chars:
            if char.isspace():
                open_word = False
            elif open_word:
                old, text = words[-1]
                joined = [min(old[0], box[0]), min(old[1], box[1]), max(old[2], box[2]), max(old[3], box[3])]
                words[-1] = (joined, text + char)
            else:
                words.append((list(box), char))
                open_word = True
    return [(tuple(box), text) for box, text in words]


def read_page(pdf: Path, number: int, profile: BookProfile) -> ParsedPage:
    """Everything except the tables."""
    page = open_pdf(pdf)[number - 1]
    width, height = page.rect.width, page.rect.height
    text_page = page.get_textpage(flags=_FLAGS)
    blocks = page.get_text("dict", textpage=text_page)["blocks"]
    votes = {0: 0, 1: 0, -1: 0}
    for block in blocks:
        for line in block["lines"]:
            votes[_direction(line)] += sum(len(span["text"].strip()) for span in line["spans"])
    turn = max(votes, key=votes.get)

    words: dict[tuple[int, int], list[Word]] = {}
    for x0, y0, x1, y1, text, block_no, line_no, _ in page.get_text("words", textpage=text_page):
        words.setdefault((block_no, line_no), []).append(Word(_turn((x0, y0, x1, y1), width, height, turn), text))

    @functools.cache
    def rawdict() -> dict[int, dict]:
        return {b["number"]: b for b in page.get_text("rawdict", textpage=text_page)["blocks"]}

    lines = []
    for block in blocks:
        for line_no, line in enumerate(block["lines"]):
            spans = [span for span in line["spans"] if span["text"].strip()]
            if not spans:
                continue
            main = max(spans, key=lambda span: len(span["text"].strip()))
            text = "".join(span["text"] for span in line["spans"]).strip()
            key = (block["number"], line_no)
            direction, pieces = _direction(line), line["spans"]
            if direction:
                pieces = _split_by_baseline(rawdict()[block["number"]]["lines"][line_no]["spans"])
            small = _small_digits(pieces, main, direction)
            if small:
                text = "".join(small.get(i, span["text"]) for i, span in enumerate(pieces)).strip()
                if not direction:
                    pieces = rawdict()[block["number"]]["lines"][line_no]["spans"]
                words[key] = [Word(_turn(box, width, height, turn), word) for box, word in _words_of(pieces, small)]
            lines.append(
                Line(
                    id=f"{number}:{block['number']}:{line_no}",
                    page=number,
                    bbox=_turn(line["bbox"], width, height, turn),
                    raw_bbox=_turn(line["bbox"], width, height, 0),
                    text=text,
                    font=main["font"].split("+")[-1],
                    size=round(main["size"], 1),
                    lead_font=spans[0]["font"].split("+")[-1],
                    lead_size=round(spans[0]["size"], 1),
                    rotated=_direction(line) != turn,
                    words=tuple(words.get(key, ())),
                )
            )

    fills, rules = [], []
    for drawing in page.get_drawings():
        color = drawing.get("fill")
        for item in drawing["items"]:
            if item[0] == "l":
                (ax, ay), (bx, by) = item[1], item[2]
                box = (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))
                straight = box[2] - box[0] < 0.6 or box[3] - box[1] < 0.6
                if straight and "s" in drawing["type"]:
                    rules.append(_turn(box, width, height, turn))
            elif item[0] in ("re", "qu") and color:
                rect = item[1] if item[0] == "re" else item[1].rect
                fills.append(Fill(_turn(tuple(rect), width, height, turn), tuple(round(c, 2) for c in color)))
        if color and not any(item[0] in ("re", "qu") for item in drawing["items"]):
            fills.append(Fill(_turn(tuple(drawing["rect"]), width, height, turn), tuple(round(c, 2) for c in color)))
    images = [_turn(info["bbox"], width, height, turn) for info in page.get_image_info()]
    if turn:
        width, height = height, width
    return ParsedPage(number, page_label(page, profile), width, height, lines, fills, rules, images)


def _found_tables(pdf: Path, page: ParsedPage) -> list[ParsedTable]:
    source = open_pdf(pdf)[page.number - 1]
    original = source.rect
    turn = 0 if abs(original.width - page.width) < 1 else 1
    with contextlib.redirect_stdout(io.StringIO()):  # it prints an advertisement
        found = source.find_tables().tables
    tables = []
    for table in found:
        cells = [[" ".join((cell or "").split()) for cell in row] for row in table.extract()]
        if turn:
            cells = [list(row) for row in zip(*reversed(cells), strict=False)]
        tables.append(ParsedTable(page.number, _turn(table.bbox, original.width, original.height, turn), cells))
    return tables


class PyMuPDFParser:
    def __init__(self, name: str = "rules"):
        self.name = name
        self.version = f"{name}-{pymupdf.VersionBind}-6"

    def parse_page(self, pdf: Path, page: int, profile: BookProfile) -> ParsedPage:
        parsed = read_page(pdf, page, profile)
        regions = table_regions(parsed, profile)
        if self.name == "pymupdf":
            tables = _found_tables(pdf, parsed) if regions else []
        else:
            tables = [t for region in regions if (t := grid_from_rules(parsed, region))]
            without = [r for r in regions if not any(contains(r.body, center(t.bbox)) for t in tables)]
            if without:  # no drawn lines to read: fall back to the general finder
                found = _found_tables(pdf, parsed)
                tables += [t for t in found if any(contains(r.body, center(t.bbox)) for r in without)]
        return ParsedPage(**{**vars(parsed), "tables": tables})
