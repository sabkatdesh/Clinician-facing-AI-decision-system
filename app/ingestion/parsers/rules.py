"""Table cells from the lines and fills the publisher drew.

Every column has its own horizontal rules. A rule missing in one column means that cell spans the rows. The text of a
spanning cell goes to its first row and first column; the other positions stay empty.
"""

from __future__ import annotations

from collections import Counter

from app.ingestion.geometry import NEAR, TableRegion, by_rows, center, contains
from app.ingestion.models import Box, Line, ParsedPage, ParsedTable, Word


def _cluster(values: list[float], gap: float) -> list[float]:
    groups: list[list[float]] = []
    for value in sorted(values):
        if groups and value - groups[-1][-1] <= gap:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [sum(group) / len(group) for group in groups]


def _nearest(values: list[float], value: float) -> int:
    return min(range(len(values)), key=lambda i: abs(values[i] - value))


def _pieces(line: Line, edges: list[float]) -> list[tuple[Box, str]]:
    """Split a line where a clear gap between words lies on a column edge; otherwise it is one spanning cell."""
    words = sorted(line.words, key=lambda w: w.bbox[0]) or [Word(line.bbox, line.text)]
    pieces, current = [], [words[0]]
    for before, after in zip(words, words[1:], strict=False):
        gap = after.bbox[0] - before.bbox[2]
        if gap >= 4 and any(before.bbox[2] - 1 <= edge <= after.bbox[0] + 1 for edge in edges):
            pieces.append(current)
            current = []
        current.append(after)
    pieces.append(current)
    out = []
    for piece in pieces:
        middle = sorted(center(w.bbox)[1] for w in piece)[len(piece) // 2]  # one raised word does not move the line
        out.append(((piece[0].bbox[0], middle, piece[-1].bbox[2], middle), " ".join(w.text for w in piece)))
    return out


Piece = tuple[float, str, str]  # vertical centre, text, font
Cells = dict[int, list[Piece]]  # column -> its pieces, top to bottom


def _paragraphs(pieces: list[Piece], pitch: float) -> list[tuple[float, float]]:
    """(top, space above it) for every paragraph of a cell; the first one has no space above."""
    ys: list[float] = []
    for y, _, _ in pieces:
        if not ys or y - ys[-1] > 0.35 * pitch:  # a raised or lowered sign is not a new line
            ys.append(y)
    gaps = [b - a for a, b in zip(ys, ys[1:], strict=False)]
    return [(ys[0], 0.0)] + [(y, gap) for y, gap in zip(ys[1:], gaps, strict=True) if gap > 1.17 * pitch]


def _pitch(rows: list[Cells], size: float) -> float:
    """Distance between two lines of one paragraph: the smallest common step, unless no paragraph has two lines."""
    steps = [b[0] - a[0] for row in rows for cell in row.values() for a, b in zip(cell, cell[1:], strict=False)]
    counts = Counter(round(step, 1) for step in steps if step > 0.7 * size)
    smallest = min((step for step in counts if sum(n for s, n in counts.items() if abs(s - step) < 0.5) > 1), default=0)
    return smallest if 0 < smallest <= 1.3 * size else 1.15 * size


def split_unruled(rows: list[Cells], pitch: float) -> tuple[list[Cells], bool]:
    """Split ruled rows that hold several entries set apart by space only.

    A new entry starts where every column that still has text starts a paragraph at one height, in two or more columns.
    It is proven when one of them left more space than a paragraph needs: it waited for its neighbour. Without that, two
    lists that line up in every row of the table are taken as rows too, but the caller is told (second value).
    """
    layouts = [{c: _paragraphs(pieces, pitch) for c, pieces in row.items()} for row in rows]
    usual = min((gap for row in layouts for cell in row.values() for _, gap in cell[1:]), default=0.0)
    near = 0.35 * pitch

    def same_height(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> bool:
        return len(a) == len(b) and all(abs(p[0] - q[0]) < near for p, q in zip(a, b, strict=True))

    def always_level(columns: list[int]) -> bool:
        filled = [[row[c] for c in columns if c in row] for row in layouts]
        return all(same_height(cells[0], cell) for cells in filled if len(cells) > 1 for cell in cells[1:])

    out, unsure = [], False
    for row, layout in zip(rows, layouts, strict=True):
        cuts, proven = [], False
        for y in sorted({top for cell in layout.values() for top, _ in cell[1:]}):
            if cuts and y - cuts[-1][0] < near:
                continue
            following = {c: [y0 for y0, _, _ in row[c] if y0 > y - near] for c in row}
            active = [c for c, below in following.items() if below]
            gaps = [gap for c in active for top, gap in layout[c][1:] if abs(top - y) < near]
            first = [c for c in active if abs(layout[c][0][0] - y) < near]  # a column that only begins here
            if len(active) > 1 and len(gaps) + len(first) == len(active):
                cuts.append((y, active))
                proven = proven or max(gaps) > usual + 0.25 * pitch
        if cuts and not proven:
            if all(always_level(active) for _, active in cuts):
                unsure = True
            else:  # not rows, as other rows show; but where this row is level all through, a person should look
                cells = list(layout.values())
                unsure = unsure or all(same_height(cells[0], cell) for cell in cells[1:])
                cuts = []
        edges = [float("-inf"), *(y - near for y, _ in cuts), float("inf")]
        for top, bottom in zip(edges, edges[1:], strict=False):
            part = {c: [p for p in pieces if top < p[0] <= bottom] for c, pieces in row.items()}
            out.append({c: pieces for c, pieces in part.items() if pieces})
    return out, unsure


def grid_from_rules(page: ParsedPage, region: TableRegion) -> ParsedTable | None:
    x0, y0, x1, y1 = region.body
    if not region.drawn:
        return None
    inside = [r for r in page.rules if r[0] >= x0 - NEAR and r[2] <= x1 + NEAR and y0 - NEAR <= r[1] and r[3] <= y1 + 3]
    flat = [r for r in inside if r[3] - r[1] < 0.6 and r[2] - r[0] > 8]
    upright = [r for r in inside if r[2] - r[0] < 0.6 and r[3] - r[1] > 8]
    if not flat:
        return None
    fills = [f for f in page.fills if f.bbox[2] > x0 and f.bbox[0] < x1 and f.bbox[3] > y0 and f.bbox[1] < y1]

    def color_at(x: float, y: float) -> tuple[float, ...] | None:
        return next((f.color for f in reversed(fills) if contains(f.bbox, (x, y))), None)

    xs = _cluster([x0, x1] + [r[0] for r in flat] + [r[2] for r in flat] + [r[0] for r in upright], NEAR)
    columns = [(a, b) for a, b in zip(xs, xs[1:], strict=False) if b - a > 5]
    tops = [(r[0], r[2], r[1]) for r in flat]
    for left, right in columns:  # a fill edge is a cell edge only where the colour changes
        middle = (left + right) / 2
        for y in {y for f in fills if f.bbox[0] <= middle <= f.bbox[2] for y in (f.bbox[1], f.bbox[3])}:
            if y0 + NEAR < y < y1 - NEAR and color_at(middle, y - 2) != color_at(middle, y + 2):
                tops.append((left, right, y))
    rows = _cluster([y0, y1] + [y for _, _, y in tops], NEAR)

    # For each column, the rows where a new cell starts.
    starts = []
    for left, right in columns:
        middle = (left + right) / 2
        own = {_nearest(rows, y) for a, b, y in tops if a - 1 <= middle <= b + 1}
        starts.append(sorted(own | {0}))

    lines = {line.id: line for line in page.lines}
    cells: list[Cells] = [{} for _ in rows]
    edges = [edge for column in columns for edge in column]
    for line in by_rows(lines[i] for i in region.body_line_ids):
        for (left, y, _, _), text in _pieces(line, edges):
            column = max((c for c, (a, _) in enumerate(columns) if a <= left + NEAR), default=0)
            if left + NEAR >= columns[column][1] and column + 1 < len(columns):
                column += 1
            row = max((r for r in starts[column] if rows[r] <= y), default=0)
            cells[row].setdefault(column, []).append((y, text, line.font))

    filled = [row for row in cells if row]
    if not filled:
        return None
    usual = Counter(font for row in filled for cell in row.values() for _, _, font in cell).most_common(1)[0][0]
    header = 0
    for row in filled[:3]:
        if len(row) < 2 or any(font == usual for cell in row.values() for _, _, font in cell):
            break
        header += 1
    used = {c for row in filled for c in row}
    for row in filled[:header]:  # a heading centred over one long rule belongs to all the columns above that rule
        for column in sorted(row):
            y, middle = row[column][-1][0], sum(columns[column]) / 2
            for a, b, _ in (t for t in tops if t[0] <= middle <= t[1] and 0 < t[2] - y < 12):
                under = [c for c in sorted(used) if a <= sum(columns[c]) / 2 <= b]
                if under and under[0] < column and not any(c in row for c in under if c != column):
                    row[under[0]] = row.pop(column)
                    break
    size = Counter(lines[i].size for i in region.body_line_ids).most_common(1)[0][0]
    body, unsure = split_unruled(filled[header:], _pitch(filled, size))
    kept = filled[:header] + body
    used = sorted({c for row in kept for c in row})
    grid = [["\n".join(text for _, text, _ in row.get(c, [])) for c in used] for row in kept]
    return ParsedTable(page.number, region.body, grid, header, unsure)
