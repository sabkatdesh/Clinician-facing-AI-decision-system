"""Sections, tables and figures -> search chunks. A chunk never crosses a section and never exceeds the maximum.

The size counts the header too, because header and text are embedded together.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from dataclasses import dataclass

from app.ingestion.models import Section, Table
from app.ingestion.profile import Chunking

Count = Callable[[str], int]


@dataclass(frozen=True)
class ChunkDraft:
    section_key: str
    ordinal: int  # within the section, table or figure; the loader numbers them through
    header: str
    text: str
    table_number: str | None = None
    figure_number: str | None = None


@functools.lru_cache(maxsize=1)
def _encoding():
    import tiktoken

    return tiktoken.get_encoding("cl100k_base")


def token_count(text: str) -> int:
    """An approximation: Titan's own tokenizer is not public."""
    return len(_encoding().encode(text, disallowed_special=()))


def header(section: Section, book_title: str) -> str:
    return f"{book_title} › {section.path}"


def _words(text: str, limit: int, count: Count) -> list[str]:
    """The last resort for one endless sentence."""
    parts: list[str] = []
    current: list[str] = []
    for word in text.split():
        if current and count(" ".join([*current, word])) > limit:
            parts.append(" ".join(current))
            current = []
        current.append(word)
    return [*parts, " ".join(current)] if current else parts


def _pieces(text: str, limit: int, count: Count) -> list[tuple[str, str]]:
    """(separator before it, piece): paragraphs, split into sentences, split into words only when too long."""
    out: list[tuple[str, str]] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        separator = "\n\n"
        whole = [paragraph] if count(paragraph) <= limit else re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(])", paragraph)
        for sentence in whole:
            for part in [sentence] if count(sentence) <= limit else _words(sentence, limit, count):
                out.append((separator, part))
                separator = " "
    return out


def _pack(pieces: list[tuple[str, str]], target: int, limit: int, count: Count) -> list[str]:
    """Fill up to the target; go on to the limit only while a chunk is still less than half full."""
    chunks: list[str] = []
    for separator, piece in pieces:
        if chunks:
            joined = chunks[-1] + separator + piece
            size = count(joined)
            if size <= target or (size <= limit and count(chunks[-1]) < target / 2):
                chunks[-1] = joined
                continue
        chunks.append(piece)
    if len(chunks) > 1 and count(chunks[-1]) < target / 4 and count(chunks[-2] + "\n\n" + chunks[-1]) <= limit:
        chunks[-2:] = [chunks[-2] + "\n\n" + chunks[-1]]
    return chunks


def _room(head: str, sizes: Chunking, count: Count) -> tuple[int, int]:
    used = count(head) + 2  # joining two texts can cost a token or two
    limit = max(sizes.max - used, 16)
    return min(sizes.target, limit), limit


def chunk_section(section: Section, head: str, sizes: Chunking, count: Count = token_count) -> list[ChunkDraft]:
    target, limit = _room(head, sizes, count)
    texts = _pack(_pieces(section.text, limit, count), target, limit, count)
    return [ChunkDraft(section.key, i, head, text) for i, text in enumerate(texts)]


def _row(cells: list[str]) -> str:
    return " | ".join(" ".join(cell.split()) for cell in cells)


def _split_row(cells: list[str], names: list[str], limit: int, count: Count) -> list[str]:
    """A row that does not fit: every piece repeats the first cell and names its column."""
    first = " ".join(cells[0].split())
    if count(first) > limit / 2:
        first = _words(first, limit // 2, count)[0] + " …" if len(cells) > 1 else ""
        cells = ["", *cells[1:]] if len(cells) > 1 else ["", *cells]
        names = names if len(names) == len(cells) else ["", *names]
    lines = []
    for name, cell in zip(names[1:], cells[1:], strict=False):
        cell = " ".join(cell.split())
        if not cell:
            continue
        start = f"{first} | " if first else ""
        if name and count(name) <= limit / 4:
            start += f"{' '.join(name.split())}: "
        room = max(limit - count(start) - 2, 8)
        lines += [start + part for part in _pack(_pieces(cell, room, count), room, room, count)]
    return lines


def chunk_table(table: Table, head: str, sizes: Chunking, count: Count = token_count) -> list[ChunkDraft]:
    """Whole rows, with caption and column names repeated in every chunk. The full table is stored beside it."""
    _, limit = _room(head, sizes, count)
    columns = max((len(row) for row in table.rows), default=0)
    top, body = table.rows[: table.header_rows], table.rows[table.header_rows :]
    title = f"Table {table.number} {table.caption}".strip()
    if count(title) > limit / 4:
        title = _words(title, limit // 4, count)[0]
    start = "\n".join([title, *(_row(row) for row in top)])
    if count(start) > limit / 2:  # a header this long is content: it becomes a row
        start, body = title, table.rows
    names = [" ".join(row[i] for row in top if i < len(row) and row[i]) for i in range(columns)]
    room = limit - count(start) - 2
    lines = []
    for row in body:
        line = _row(row)
        lines += [line] if count(line) <= room else _split_row(row, names, room, count)
    if table.notes:
        notes = f"Note: {table.notes}"
        lines += [part for _, part in _pieces(notes, room, count)] if count(notes) > room else [notes]
    texts: list[str] = []
    for line in lines:
        if texts and count(texts[-1] + "\n" + line) <= limit:
            texts[-1] += "\n" + line
        else:
            texts.append(start + "\n" + line)
    return [ChunkDraft(table.section_key, i, head, text, table_number=table.number) for i, text in enumerate(texts)]


def chunk_figure(
    section_key: str, number: str, caption: str, text: str, head: str, sizes: Chunking, count: Count = token_count
) -> list[ChunkDraft]:
    target, limit = _room(head, sizes, count)
    whole = f"Figure {number} {caption}".strip() + ("" if text == caption else "\n" + text)
    pieces = [("\n", part) for line in whole.splitlines() for _, part in _pieces(line, limit, count)]
    texts = _pack(pieces, limit, limit, count)
    return [ChunkDraft(section_key, i, head, t, figure_number=number) for i, t in enumerate(texts)]
