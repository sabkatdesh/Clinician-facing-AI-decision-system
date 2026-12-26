"""Parsers. Text always comes from the PDF text layer; parsers differ in how they find table cells."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.ingestion.models import ParsedPage
from app.ingestion.profile import BookProfile


class Parser(Protocol):
    name: str
    version: str

    def parse_page(self, pdf: Path, page: int, profile: BookProfile) -> ParsedPage: ...


def get_parser(name: str) -> Parser:
    if name in ("rules", "pymupdf"):
        from app.ingestion.parsers.pymupdf_parser import PyMuPDFParser

        return PyMuPDFParser(name)
    if name == "docling":
        from app.ingestion.parsers.docling_parser import DoclingParser

        return DoclingParser()
    raise ValueError(f"unknown parser: {name!r}")
