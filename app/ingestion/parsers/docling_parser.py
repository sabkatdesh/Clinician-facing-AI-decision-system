"""Docling table cells on top of the PyMuPDF text layer. Docling lives in its own venv (.venv-docling)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pymupdf

from app.ingestion.artifacts import DATA_ROOT, file_hash
from app.ingestion.models import ParsedPage, ParsedTable
from app.ingestion.parsers.pymupdf_parser import read_page
from app.ingestion.profile import BookProfile

ROOT = Path(__file__).resolve().parents[3]
WORKER = ROOT / "scripts" / "docling_worker.py"
PYTHON = ROOT / ".venv-docling" / "Scripts" / "python.exe"


class DoclingParser:
    name = "docling"
    version = "docling-2.159.2-1"

    def _folder(self, pdf: Path, profile: BookProfile) -> Path:
        return DATA_ROOT / profile.source.slug / file_hash(pdf)[:16] / self.version

    def prepare(self, pdf: Path, pages: list[int], profile: BookProfile) -> None:
        """Run the worker once for all pages that have no result yet. Pages printed sideways are turned first."""
        folder = self._folder(pdf, profile)
        folder.mkdir(parents=True, exist_ok=True)
        todo = [n for n in pages if not (folder / f"{n:04d}.json").exists()]
        if not todo:
            return
        turned = folder / "input.pdf"
        with pymupdf.open(pdf) as source, pymupdf.open() as target:
            for number in range(1, max(todo) + 1):
                upright = number not in todo or not self._sideways(pdf, number, profile)
                if number not in todo:
                    target.new_page(width=10, height=10)
                    continue
                page = source[number - 1]
                width, height = page.rect.width, page.rect.height
                size = (width, height) if upright else (height, width)
                target.new_page(width=size[0], height=size[1]).show_pdf_page(
                    pymupdf.Rect(0, 0, *size), source, number - 1, rotate=0 if upright else -90
                )
            target.save(turned)
        command = [str(PYTHON), str(WORKER), str(turned), str(folder), *map(str, todo)]
        subprocess.run(command, check=True, cwd=ROOT)

    @staticmethod
    def _sideways(pdf: Path, number: int, profile: BookProfile) -> bool:
        page = read_page(pdf, number, profile)
        return page.width > page.height

    def parse_page(self, pdf: Path, page: int, profile: BookProfile) -> ParsedPage:
        file = self._folder(pdf, profile) / f"{page:04d}.json"
        if not file.exists():
            self.prepare(pdf, [page], profile)
        parsed = read_page(pdf, page, profile)
        tables = [
            ParsedTable(page, tuple(t["bbox"]), t["cells"], t["header_rows"])
            for t in json.loads(file.read_text(encoding="utf-8"))
        ]
        return ParsedPage(**{**vars(parsed), "tables": tables})
