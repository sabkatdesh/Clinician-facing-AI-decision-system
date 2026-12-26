"""Where things are on a page: boxes, and the area each captioned table covers."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from app.ingestion.models import Box, Line, ParsedPage
from app.ingestion.profile import BookProfile

NEAR = 3.0  # points


def center(box: Box) -> tuple[float, float]:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def contains(box: Box, point: tuple[float, float], slack: float = 0.0) -> bool:
    x, y = point
    return box[0] - slack <= x <= box[2] + slack and box[1] - slack <= y <= box[3] + slack


def union(boxes: Iterable[Box]) -> Box:
    boxes = list(boxes)
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def by_rows(lines: Iterable[Line]) -> list[Line]:
    """Top to bottom; pieces printed on one baseline stay together, left to right."""
    ordered: list[list[Line]] = []
    for line in sorted(lines, key=lambda item: (center(item.bbox)[1], item.bbox[0])):
        height = line.bbox[3] - line.bbox[1]
        if ordered:
            first = ordered[-1][0]
            smaller = min(height, first.bbox[3] - first.bbox[1])
            if abs(center(line.bbox)[1] - center(first.bbox)[1]) < 0.4 * smaller:
                ordered[-1].append(line)
                continue
        ordered.append([line])
    return [line for row in ordered for line in sorted(row, key=lambda item: item.bbox[0])]


@dataclass(frozen=True)
class TableRegion:
    number: str
    caption: str
    continued: bool
    band: Box
    body: Box
    drawn: bool  # the body was found from fills and lines, not guessed
    caption_line_ids: tuple[str, ...]
    body_line_ids: tuple[str, ...]
    note_line_ids: tuple[str, ...]


def _band(page: ParsedPage, caption: Line) -> Box | None:
    """The coloured strip a caption is printed on, including side-by-side pieces of it."""
    around = [f for f in page.fills if contains(f.bbox, center(caption.bbox)) and f.bbox[3] - f.bbox[1] < 90]
    if not around:
        return None
    strip = min(around, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    box, color = strip.bbox, strip.color
    for fill in sorted(page.fills, key=lambda f: f.bbox[0]):
        level = abs(fill.bbox[1] - box[1]) < NEAR and abs(fill.bbox[3] - box[3]) < NEAR
        if fill.color == color and level and fill.bbox[0] <= box[2] + NEAR and fill.bbox[2] >= box[0] - NEAR:
            box = union([box, fill.bbox])
    return box


def _drawn_bottom(page: ParsedPage, band: Box) -> float:
    inside = sorted(
        (
            box
            for box in [f.bbox for f in page.fills] + page.rules
            if box[0] >= band[0] - NEAR and box[2] <= band[2] + NEAR and box[3] > band[3] and box[1] >= band[1]
        ),
        key=lambda box: box[1],
    )
    bottom = band[3]
    for box in inside:
        if box[1] > bottom + 6:
            break
        bottom = max(bottom, box[3])
    return bottom


def table_regions(page: ParsedPage, profile: BookProfile) -> list[TableRegion]:
    rules = profile.tables
    captions = [
        (line, match)
        for line in page.lines
        if rules.caption_style.matches(line.lead_font, line.lead_size)
        and (match := re.match(rules.caption_regex, line.text))
    ]
    regions = []
    for line, match in captions:
        band = _band(page, line)
        bottom = _drawn_bottom(page, band) if band else 0
        drawn = bool(band) and bottom > band[3] + NEAR
        if drawn:
            body = (band[0], band[3], band[2], bottom)
        else:
            band = band or line.bbox
            below = [c.bbox[1] for c, _ in captions if c.bbox[1] > line.bbox[3]]
            body = (0.0, band[3], page.width, min(below, default=page.height))
        in_band = by_rows(x for x in page.lines if not x.rotated and contains(band, center(x.bbox)))
        caption = " ".join(x.text for x in in_band)
        found = re.match(rules.caption_regex, caption) or match
        strip = {x.id for x in in_band}
        in_body = [x for x in page.lines if not x.rotated and x.id not in strip and contains(body, center(x.bbox))]
        notes, edge = [], body[3]
        if drawn:
            below_body = [x for x in page.lines if not x.rotated and center(x.bbox)[1] > body[3]]
            for x in by_rows(below_body):
                wide_enough = x.bbox[0] >= body[0] - NEAR and x.bbox[2] <= body[2] + 2 * NEAR
                if not wide_enough:
                    continue
                if max(w for w in (x.size, x.lead_size)) > rules.note_max_size or x.bbox[1] > edge + 9:
                    break
                notes.append(x)
                edge = max(edge, x.bbox[3])
        regions.append(
            TableRegion(
                number=match[1],
                caption=" ".join(found[2].split()),
                continued=bool(re.search(rules.continued_regex, caption)),
                band=band,
                body=body,
                drawn=drawn,
                caption_line_ids=tuple(x.id for x in in_band),
                body_line_ids=tuple(x.id for x in by_rows(in_body)),
                note_line_ids=tuple(x.id for x in notes),
            )
        )
    return regions


def dropped_boxes(page: ParsedPage, profile: BookProfile) -> set[str]:
    """Lines inside coloured advertising boxes named by the profile."""
    dropped: set[str] = set()
    for line in page.lines:
        if not any(re.search(pattern, line.text) for pattern in profile.layout.drop_boxes):
            continue
        dropped.add(line.id)
        boxes = [f.bbox for f in page.fills if contains(f.bbox, center(line.bbox)) and f.bbox[3] - f.bbox[1] < 200]
        if boxes:
            area = union(boxes)
            dropped |= {x.id for x in page.lines if contains(area, center(x.bbox))}
    return dropped
