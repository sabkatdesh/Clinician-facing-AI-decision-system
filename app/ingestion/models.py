"""Data passed between the ingestion steps. All coordinates are upright points, origin top left."""

from __future__ import annotations

import functools
import hashlib
import re
import unicodedata
from dataclasses import dataclass, field, fields, is_dataclass
from types import UnionType
from typing import Any, Union, get_args, get_origin, get_type_hints

Box = tuple[float, float, float, float]


@dataclass(frozen=True)
class Word:
    bbox: Box
    text: str


@dataclass(frozen=True)
class Line:
    id: str  # "page:block:line", stable for one PDF and parser version
    page: int
    bbox: Box
    raw_bbox: Box  # as printed, before a rotated page is turned upright
    text: str
    font: str  # of the longest run
    size: float
    lead_font: str  # of the first run: captions and headings are recognised by it
    lead_size: float
    rotated: bool  # not in the page's main text direction
    words: tuple[Word, ...] = ()


@dataclass(frozen=True)
class Fill:
    bbox: Box
    color: tuple[float, ...]


@dataclass(frozen=True)
class ParsedTable:
    page: int
    bbox: Box
    cells: list[list[str]]
    header_rows: int = 0
    unsure_rows: bool = False  # rows were split where neither a line nor spare space proves it


@dataclass(frozen=True)
class ParsedPage:
    number: int  # PDF page, from 1
    label: str  # printed page
    width: float
    height: float
    lines: list[Line]
    fills: list[Fill]
    rules: list[Box]  # straight lines
    images: list[Box]
    tables: list[ParsedTable] = field(default_factory=list)


@dataclass(frozen=True)
class Section:
    key: str
    parent_key: str | None
    path: str
    title: str
    level: int
    occurrence: int  # 0, 1, ... for sections with the same path
    seq: int
    page_start: int
    page_end: int
    label_start: str
    label_end: str
    text: str
    line_ids: list[str]
    content_hash: str


@dataclass(frozen=True)
class Table:
    number: str
    section_key: str
    caption: str
    header_rows: int
    rows: list[list[str]]
    notes: str
    pages: list[int]
    labels: list[str]
    is_dosing: bool
    needs_review: bool
    line_ids: list[str]
    content_hash: str


@dataclass(frozen=True)
class Figure:
    number: str
    section_key: str
    caption: str
    page: int
    label: str
    kind: str  # "raster" or "vector"
    line_ids: list[str]  # caption lines
    label_line_ids: list[str]  # text drawn inside the figure
    content_hash: str


def content_hash(*parts: str) -> str:
    text = "\x1f".join(" ".join(unicodedata.normalize("NFKC", part).split()) for part in parts)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def squash(text: str) -> str:
    """Letters and digits only, lower case: for matching titles, never for stored text."""
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", text).lower())


_hints = functools.cache(get_type_hints)  # resolving them for every line took most of the QA run


def from_json(cls: Any, value: Any) -> Any:
    """Rebuild a dataclass tree from `dataclasses.asdict` output that went through JSON."""
    if is_dataclass(cls):
        hints = _hints(cls)
        return cls(**{f.name: from_json(hints[f.name], value[f.name]) for f in fields(cls)})
    origin, args = get_origin(cls), get_args(cls)
    if origin in (Union, UnionType):
        return None if value is None else from_json(next(a for a in args if a is not type(None)), value)
    if origin is list:
        return [from_json(args[0], item) for item in value]
    if origin is tuple:
        inner = args[0] if len(args) == 2 and args[1] is Ellipsis else None
        return tuple(from_json(inner or args[i], item) for i, item in enumerate(value))
    if origin is dict:
        return {key: from_json(args[1], item) for key, item in value.items()}
    return value
