"""Captioned tables as whole units: cells, notes, continuation pages, and a number check against the page text."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable

from app.ingestion.geometry import center, contains, table_regions
from app.ingestion.models import ParsedPage, Table, content_hash, squash
from app.ingestion.profile import BookProfile
from app.ingestion.text import join_lines, join_pair, numbers


def clean_cell(text: str, vocab: Counter[str]) -> str:
    """Keep the printed line breaks except where a word was hyphenated."""
    out = ""
    for line in text.split("\n"):
        joined = join_pair(out, line, vocab)
        out = joined if not out or " " not in joined[len(out) - 1 : len(out) + 1] else f"{out}\n{line.strip()}"
    return out.strip()


def is_dosing(texts: list[str], profile: BookProfile) -> bool:
    return any(re.search(pattern, text) for pattern in profile.tables.dosing_patterns for text in texts)


def number_check(printed: str, cells: list[list[str]]) -> dict[str, int]:
    """Numbers whose count differs between the printed area and the cells. Empty means they agree."""
    want, got = numbers(printed), numbers(" ".join(cell for row in cells for cell in row))
    return {n: got[n] - want[n] for n in sorted(want | got) if got[n] != want[n]}


def merge_rows(first: list[list[str]], header: int, more: list[list[str]]) -> tuple[list[list[str]], bool]:
    """Append a continuation without its repeated header. False when the column counts differ."""
    head = [[squash(cell) for cell in row] for row in first[:header]]
    skip = 0
    while skip < min(header, len(more)) and [squash(cell) for cell in more[skip]] == head[skip]:
        skip += 1
    width = max(len(row) for row in [*first, *more])
    same = len(first[0]) == len(more[0]) if first and more else True
    return [row + [""] * (width - len(row)) for row in [*first, *more[skip:]]], same


def build_tables(
    pages: list[ParsedPage], profile: BookProfile, vocab: Counter[str], owner: Callable[[str, int, str], str]
) -> tuple[list[Table], list[str]]:
    """Tables by number, in book order, and the captions for which no cells were found."""
    parts: dict[str, list[dict]] = {}
    for page in pages:
        lines = {x.id: x for x in page.lines}
        for region in table_regions(page, profile):
            mine = [t for t in page.tables if contains(region.body, center(t.bbox))]
            if not region.drawn:  # the body is only "below the caption": take the nearest table
                mine = sorted(mine, key=lambda t: t.bbox[1])[:1]
            header = mine[0].header_rows if mine else 0
            title = squash(" ".join(lines[i].text for i in region.caption_line_ids))
            rows = []
            for table in sorted(mine, key=lambda t: t.bbox[1]):
                for index, row in enumerate(table.cells):
                    if title and squash("".join(row)) == title:  # the caption strip read as a row
                        header = max(header - 1, 0) if index < header else header
                        continue
                    rows.append([clean_cell(cell, vocab) for cell in row])
            if region.drawn or not mine:
                body_ids = region.body_line_ids if region.drawn else ()
            else:
                body_ids = [i for i in region.body_line_ids if contains(mine[0].bbox, center(lines[i].bbox), 2)]
            printed = " ".join(lines[i].text for i in body_ids)
            parts.setdefault(region.number, []).append(
                {
                    "page": page,
                    "caption": re.sub(r"\W*" + profile.tables.continued_regex.replace("(?i)", ""), "", region.caption),
                    "rows": rows,
                    "header": header,
                    "wrong": number_check(printed, rows),
                    "unsure": any(t.unsure_rows for t in mine),
                    "ids": [*region.caption_line_ids, *body_ids, *region.note_line_ids],
                    "notes": join_lines((lines[i].text for i in region.note_line_ids), vocab),
                }
            )
    tables, orphans = [], []
    for number, pieces in parts.items():
        filled = [p for p in pieces if p["rows"]]
        if len(filled) < len(pieces):
            orphans.append(number)
        rows, header, clean = [], 0, len(filled) == len(pieces) and not any(p["wrong"] or p["unsure"] for p in pieces)
        for piece in filled:
            if not rows:
                rows, header = piece["rows"], piece["header"]
            else:
                rows, same = merge_rows(rows, header, piece["rows"])
                clean = clean and same
        width = max((len(row) for row in rows), default=0)
        rows = [row + [""] * (width - len(row)) for row in rows]
        notes = "\n".join(dict.fromkeys(p["notes"] for p in pieces if p["notes"]))
        caption = pieces[0]["caption"]
        texts = [cell for row in rows for cell in row] + [notes, caption]
        first = pieces[0]["page"].number
        tables.append(
            Table(
                number=number,
                section_key=owner(number, first, profile.tables.reference_regex),
                caption=caption,
                header_rows=header,
                rows=rows,
                notes=notes,
                pages=[p["page"].number for p in pieces],
                labels=[p["page"].label for p in pieces],
                is_dosing=is_dosing(texts, profile),
                needs_review=not clean,
                line_ids=[i for p in pieces for i in p["ids"]],
                content_hash=content_hash(number, caption, notes, *("\x1e".join(row) for row in rows)),
            )
        )
    return tables, orphans
