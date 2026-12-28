"""The per-book profile: everything that differs between books lives in one YAML file."""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

PROFILES_DIR = Path(__file__).with_name("book_profiles")


def _compiles(pattern: str) -> str:
    re.compile(pattern)
    return pattern


Regex = Annotated[str, AfterValidator(_compiles)]


SECTION_TYPES = (
    "definition", "epidemiology", "etiology", "pathophysiology", "clinical_features", "physical_examination",
    "diagnosis", "differential", "investigation", "treatment", "complications", "prognosis", "prevention", "other",
)  # fmt: skip
SectionType = Literal[SECTION_TYPES]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Style(_Strict):
    font: str  # base font name, `*` allowed
    size: float

    def matches(self, font: str, size: float) -> bool:
        return abs(size - self.size) <= 0.3 and fnmatch.fnmatchcase(font, self.font)


class Source(_Strict):
    slug: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str
    edition: str | None = None
    publisher: str | None = None
    license: str
    commercial_use: bool = False
    priority: int = Field(ge=1, le=100)


class LabelOffset(_Strict):
    offset: int  # printed page = PDF page - offset


class Pages(_Strict):
    skip: list[tuple[int, int]] = []
    labels: Literal["pdf"] | LabelOffset = "pdf"

    @model_validator(mode="after")
    def _ordered(self):
        if any(first < 1 or last < first for first, last in self.skip):
            raise ValueError("a skip range must be [first, last] with 1 <= first <= last")
        return self


class HeadingLevel(Style):
    level: int = Field(ge=1)
    match: Regex | None = None  # only titles this pattern finds, e.g. "^Chart"; the first fitting rule wins


class Outline(_Strict):
    source: Literal["pdf", "headings"] = "pdf"  # "headings": the book has no usable bookmarks
    heading_levels: list[HeadingLevel] = []
    levels: dict[int, str]  # names for the top levels; deeper ones are "subsection"
    optional_prefix: Regex | None = None  # part of an outline title that may be printed apart from it


class Headings(_Strict):
    styles: list[Style]


class Layout(_Strict):
    columns: Literal[1, 2]
    margin_top: float  # running headers live above this y
    margin_bottom: float  # and page footers below this one
    body_fonts: list[str]
    drop_boxes: list[Regex] = []  # a coloured box holding a matching line is advertising, not content


class Tables(_Strict):
    caption_regex: Regex  # group 1 = number, group 2 = caption text
    caption_style: Style
    continued_regex: Regex
    reference_regex: Regex  # group 1 = number, in running text
    note_max_size: float
    dosing_patterns: list[Regex]


class Figures(_Strict):
    caption_regex: Regex
    caption_style: Style
    reference_regex: Regex


class Describe(_Strict):
    caption_only: list[str] = []  # figures whose picture is never sent to a model


class TypeRule(_Strict):
    type: SectionType
    match: Regex  # one whole term of a heading, e.g. "imaging studies"


class Disease(_Strict):
    generic_titles: list[Regex] = []  # headings that are never a disease
    strip: Regex | None = None  # removed from the title: "Chapter 97 "
    min_typed_children: int = 2


class Chunking(_Strict):
    target: int = 350  # tokens
    max: int = 512

    @model_validator(mode="after")
    def _ordered(self):
        if not 0 < self.target <= self.max:
            raise ValueError("chunking needs 0 < target <= max")
        return self


class BookProfile(_Strict):
    source: Source
    file: str
    parser: str
    pages: Pages
    outline: Outline
    headings: Headings
    layout: Layout
    tables: Tables
    figures: Figures
    describe: Describe = Describe()
    section_types: list[TypeRule] = []
    disease: Disease = Disease()
    chunking: Chunking = Chunking()

    def parse_hash(self) -> str:
        """Changes when a key that affects parsing changes, and only then."""
        used = self.model_dump(mode="json", include={"pages", "headings", "layout", "tables", "figures"})
        return hashlib.sha256(json.dumps(used, sort_keys=True).encode()).hexdigest()[:12]


def load_profile(name_or_path: str | Path) -> BookProfile:
    path = Path(name_or_path)
    if path.suffix != ".yaml":
        path = PROFILES_DIR / f"{name_or_path}.yaml"
    return BookProfile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def page_role(profile: BookProfile, page: int) -> Literal["skip", "body"]:
    return "skip" if any(first <= page <= last for first, last in profile.pages.skip) else "body"
