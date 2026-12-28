"""A booklet that is only page images: its pages are typed into YAML files by hand, one entry per page.

`data/ingestion/<slug>/transcript/en-*.yaml` holds `{page, group, title, text}`; the other language's
`bn-*.yaml` holds `{page, text}` with the English page number, and only the numbers are compared.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

from app.ingestion.assemble import Book
from app.ingestion.models import Section, content_hash
from app.ingestion.outline import SEPARATOR
from app.ingestion.profile import BookProfile


def load_pages(folder: Path, language: str = "en") -> dict[int, dict]:
    pages: dict[int, dict] = {}
    for path in sorted(folder.glob(f"{language}-*.yaml")):
        for entry in yaml.safe_load(path.read_text(encoding="utf-8")):
            if entry["page"] in pages:
                raise ValueError(f"page {entry['page']} is typed twice")
            pages[entry["page"]] = entry
    return pages


def read_transcript(folder: Path, profile: BookProfile) -> Book:
    offset = 0 if profile.pages.labels == "pdf" else profile.pages.labels.offset
    sections = []
    for seq, (number, entry) in enumerate(sorted(load_pages(folder).items())):
        path = f"{entry['group']}{SEPARATOR}{entry['title']}"
        label, text = str(number - offset), str(entry["text"]).strip()
        sections.append(
            Section(
                key=content_hash(path, label)[:16],
                parent_key=None,
                path=path,
                title=entry["title"],
                level=2,
                occurrence=0,
                seq=seq,
                page_start=number,
                page_end=number,
                label_start=label,
                label_end=label,
                text=text,
                line_ids=[],
                content_hash=content_hash(entry["title"], text),
            )  # fmt: skip
        )
    return Book(sections, [], [], {}, {}, [], [], [s.page_start for s in sections])


@dataclass(frozen=True)
class Mismatch:
    page: int
    only_english: list[str]
    only_bangla: list[str]


def _numbers(text: str) -> Counter[str]:
    plain = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in unicodedata.normalize("NFKC", text))
    return Counter(set(re.findall(r"\d+(?:\.\d+)?", plain)))


def compare_numbers(english: dict[int, str], bangla: dict[int, str]) -> list[Mismatch]:
    """Numbers that one language's page has and the other's does not, for the pages both have."""
    found = []
    for page in sorted(set(english) & set(bangla)):
        en, bn = _numbers(english[page]), _numbers(bangla[page])
        if en != bn:
            found.append(Mismatch(page, sorted(en - bn), sorted(bn - en)))
    return found
