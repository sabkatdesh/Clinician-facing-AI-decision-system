"""Parsed pages -> one book: reading order, sections with their text, tables and figures. Every line gets one role."""

from __future__ import annotations

import fnmatch
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from app.ingestion.geometry import by_rows, center, contains, dropped_boxes, table_regions
from app.ingestion.models import Box, Figure, Line, ParsedPage, Section, Table, content_hash
from app.ingestion.outline import Anchor, Node, anchor, fallback_headings
from app.ingestion.profile import BookProfile
from app.ingestion.tables import build_tables
from app.ingestion.text import join_lines, vocabulary


@dataclass(frozen=True)
class PageFlow:
    number: int
    lines: list[Line]  # running text, in reading order
    furniture: list[str]
    dropped: list[str]
    figures: list[tuple[str, str, tuple[str, ...]]]  # number, caption, line ids
    figure_labels: list[str]


@dataclass(frozen=True)
class Book:
    sections: list[Section]
    tables: list[Table]
    figures: list[Figure]
    roles: dict[str, str]  # line id -> section | title | table | figure | figure_label | furniture | dropped
    anchor_methods: dict[str, str]
    extra_headings: list[tuple[int, list[str], str]]
    orphan_captions: list[str]
    pages: list[int]


def wide_boxes(page: ParsedPage) -> list[Box]:
    """Coloured boxes across both columns: their text is read as one block. Whole-page backgrounds do not count."""
    boxes = {
        f.bbox
        for f in page.fills
        if f.bbox[2] - f.bbox[0] > 0.7 * page.width and 40 < f.bbox[3] - f.bbox[1] < 0.95 * page.height
    }
    outer = [b for b in boxes if not any(o != b and contains(o, b[:2]) and contains(o, b[2:]) for o in boxes)]
    return sorted(outer, key=lambda b: b[1])


def reading_order(lines: list[Line], width: float, columns: int, boxes: Sequence[Box] = ()) -> list[Line]:
    """Full-width lines and boxes cut the page into bands; in a band the left column comes before the right."""
    if columns == 1:
        return by_rows(lines)
    for box in boxes:
        inside = [x for x in lines if contains(box, center(x.bbox))]
        if inside:
            ids = {x.id for x in inside}
            rest = [x for x in lines if x.id not in ids]
            above = [x for x in rest if center(x.bbox)[1] < box[1]]
            below = [x for x in rest if center(x.bbox)[1] >= box[1]]
            parts = (reading_order(above, width, 2), reading_order(inside, width, 2))
            return [*parts[0], *parts[1], *reading_order(below, width, 2, boxes)]
    middle = width / 2
    wide = [x for x in lines if x.bbox[0] < middle - 12 and x.bbox[2] > middle + 12]
    wide_ids = {x.id for x in wide}
    cuts = sorted(center(x.bbox)[1] for x in wide)
    bands: dict[int, tuple[list, list, list]] = {}
    for line in lines:
        y = center(line.bbox)[1]
        band = sum(cut <= y for cut in cuts)
        groups = bands.setdefault(band, ([], [], []))
        side = 0 if line.id in wide_ids else 1 if center(line.bbox)[0] < middle else 2
        groups[side].append(line)
    return [line for _, groups in sorted(bands.items()) for group in groups for line in by_rows(group)]


def is_furniture(line: Line, page: ParsedPage, profile: BookProfile) -> bool:
    y = center(line.raw_bbox)[1]
    return y < profile.layout.margin_top or y > profile.layout.margin_bottom


def _figure_captions(page: ParsedPage, free: list[Line], profile: BookProfile):
    rules = profile.figures
    found = []
    for line in free:
        match = re.match(rules.caption_regex, line.text)
        if not match or not rules.caption_style.matches(line.lead_font, line.lead_size):
            continue
        block = line.id.rsplit(":", 1)[0]
        lines = [x for x in by_rows(free) if x.id.rsplit(":", 1)[0] == block and x.bbox[1] >= line.bbox[1] - 3]
        text = " ".join(x.text for x in lines)
        whole = re.match(rules.caption_regex, text) or match
        found.append((match[1], " ".join(whole[2].split()), tuple(x.id for x in lines)))
    return found


def split_page(page: ParsedPage, profile: BookProfile) -> PageFlow:
    furniture = {x.id for x in page.lines if is_furniture(x, page, profile)}
    taken = set(furniture)
    for region in table_regions(page, profile):
        taken |= {*region.caption_line_ids, *region.note_line_ids}
        if region.drawn:
            taken |= set(region.body_line_ids)
        else:
            taken |= {
                x.id
                for x in page.lines
                for t in page.tables
                if t.bbox[0] - 2 <= center(x.bbox)[0] <= t.bbox[2] + 2 and t.bbox[1] <= center(x.bbox)[1] <= t.bbox[3]
            }
    dropped = dropped_boxes(page, profile) - taken
    taken |= dropped
    free = [x for x in page.lines if x.id not in taken]
    figures = _figure_captions(page, free, profile)
    captions = {i for _, _, ids in figures for i in ids}
    labels = set()
    if figures:
        text_styles = profile.headings.styles
        for x in free:
            body = any(fnmatch.fnmatchcase(x.font, pattern) for pattern in profile.layout.body_fonts)
            heading = any(s.matches(x.lead_font, x.lead_size) for s in text_styles)
            if x.id not in captions and not body and not heading:
                labels.add(x.id)
    flow = [x for x in free if x.id not in captions and x.id not in labels]
    return PageFlow(
        page.number,
        reading_order(flow, page.width, profile.layout.columns, wide_boxes(page)),
        sorted(furniture),
        sorted(dropped),
        figures,
        sorted(labels),
    )


def _paragraphs(lines: list[Line], vocab: Counter[str]) -> str:
    """A new paragraph starts at an indent or after a clear vertical gap in the same column."""
    groups: list[list[str]] = []
    before: Line | None = None
    for line in lines:
        new = before is None
        if before is not None and line.page == before.page:
            step, height = line.bbox[1] - before.bbox[1], before.bbox[3] - before.bbox[1]
            same_column = abs(line.bbox[0] - before.bbox[0]) < 40
            if same_column and step > 0.5 * height:
                new = line.bbox[0] - before.bbox[0] > 6 or step > 1.6 * height
        if new:
            groups.append([])
        groups[-1].append(line.text)
        before = line
    return "\n\n".join(join_lines(group, vocab) for group in groups)


def _mentions(text: str, pattern: str) -> set[str]:
    return {n for found in re.finditer(pattern, text) for n in re.findall(r"\d+(?:[.\-]\d+)*", found[1])}


def citations(sections: list[Section], pattern: str) -> dict[str, list[Section]]:
    """Table or figure number -> the sections that mention it."""
    found: dict[str, list[Section]] = {}
    for section in sections:
        for number in _mentions(section.text, pattern):
            found.setdefault(number, []).append(section)
    return found


def owner_of(number: str, page: int, citing: dict[str, list[Section]], active: dict[int, str]) -> str:
    """The nearest section that mentions the table or figure; otherwise the one running at the top of its page."""
    if number in citing:
        return min(citing[number], key=lambda s: (max(s.page_start - page, page - s.page_end, 0), s.seq)).key
    return active[page]


def assemble(pages: list[ParsedPage], nodes: list[Node], profile: BookProfile) -> Book:
    """`nodes` may start before the pages: the last earlier node owns the text up to the first heading."""
    pages = sorted(pages, key=lambda p: p.number)
    numbers = {p.number for p in pages}
    labels = {p.number: p.label for p in pages}
    vocab = vocabulary(x.text for p in pages for x in p.lines)
    split = {p.number: split_page(p, profile) for p in pages}
    flows = {number: flow.lines for number, flow in split.items()}

    earlier = [n for n in nodes if n.page < pages[0].number]
    here = [n for n in nodes if n.page in numbers]
    anchors = anchor(here, flows, profile)
    by_place: dict[tuple[int, int], list[Anchor]] = {}
    for a in anchors:
        by_place.setdefault((a.page, a.index), []).append(a)

    order = ([earlier[-1]] if earlier else []) + here
    if not order:
        raise ValueError("the outline has no entry for these pages")
    owned: dict[str, list[Line]] = {n.key: [] for n in order}
    roles: dict[str, str] = {}
    titles: dict[str, tuple[str, ...]] = {a.node.key: a.line_ids for a in anchors}
    title_ids = {i for ids in titles.values() for i in ids}
    current = order[0].key
    active: dict[int, str] = {}
    for number, flow in flows.items():
        active[number] = current
        for index in range(len(flow) + 1):
            for a in by_place.get((number, index), []):
                current = a.node.key
            if index == len(flow):
                break
            line = flow[index]
            if line.id in title_ids:
                roles[line.id] = "title"
            else:
                owned[current].append(line)
                roles[line.id] = "section"

    sections = []
    for seq, node in enumerate(order):
        lines = owned[node.key]
        first = max(node.page, pages[0].number)
        last = max([first, *(x.page for x in lines)])
        text = _paragraphs(lines, vocab)
        sections.append(
            Section(
                key=node.key,
                parent_key=node.parent_key,
                path=node.path,
                title=node.title,
                level=node.level,
                occurrence=node.occurrence,
                seq=seq,
                page_start=first,
                page_end=last,
                label_start=labels[first],
                label_end=labels[last],
                text=text,
                line_ids=[*titles.get(node.key, ()), *(x.id for x in lines)],
                content_hash=content_hash(node.title, text),
            )
        )

    cited = {p: citations(sections, p) for p in (profile.tables.reference_regex, profile.figures.reference_regex)}

    def owner(number: str, page: int, pattern: str) -> str:
        return owner_of(number, page, cited[pattern], active)

    tables, orphans = build_tables(pages, profile, vocab, owner)
    figures: dict[str, Figure] = {}
    for page in pages:
        flow = split[page.number]
        for number, caption, ids in flow.figures:
            big = [b for b in page.images if (b[2] - b[0]) * (b[3] - b[1]) > 0.03 * page.width * page.height]
            name = number if number not in figures else f"{number} ({page.label})"
            mine = flow.figure_labels if number == flow.figures[0][0] else []
            figures[name] = Figure(
                number=name,
                section_key=owner(number, page.number, profile.figures.reference_regex),
                caption=caption,
                page=page.number,
                label=page.label,
                kind="raster" if big else "vector",
                line_ids=list(ids),
                label_line_ids=list(mine),
                content_hash=content_hash(number, caption),
            )
            roles.update(dict.fromkeys(ids, "figure"))
        roles.update(dict.fromkeys(flow.figure_labels, "figure_label"))
        roles.update(dict.fromkeys(flow.furniture, "furniture"))
        roles.update(dict.fromkeys(flow.dropped, "dropped"))
    for table in tables:
        roles.update(dict.fromkeys(table.line_ids, "table"))

    extra = [(page, list(ids), text) for page, ids, text in fallback_headings(here, flows, anchors, profile)]
    methods = {a.node.key: a.method for a in anchors}
    return Book(sections, tables, list(figures.values()), roles, methods, extra, orphans, sorted(numbers))
