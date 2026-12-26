"""The Docling adapter without Docling: a fake worker answers in place of the separate venv."""

import json
from pathlib import Path

import pymupdf
import pytest

from app.ingestion.parsers import docling_parser
from app.ingestion.parsers.pymupdf_parser import read_page

ANSWER = [{"bbox": [10, 20, 110, 220], "header_rows": 1, "cells": [["Drug", "Dose"], ["A", "1 mg"]]}]


@pytest.fixture
def worker(monkeypatch, tmp_path):
    calls = []

    def run(command, check, cwd):
        _, _, pdf, out, *pages = command
        with pymupdf.open(pdf) as document:
            shapes = {int(n): document[int(n) - 1] for n in pages}
            calls.append(
                {
                    n: (p.rect.width, p.rect.height, {(w[4], round(w[0]), round(w[1])) for w in p.get_text("words")})
                    for n, p in shapes.items()
                }
            )
        for n in pages:
            (Path(out) / f"{int(n):04d}.json").write_text(json.dumps(ANSWER), encoding="utf-8")

    monkeypatch.setattr(docling_parser, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(docling_parser.subprocess, "run", run)
    return calls


def test_worker_runs_once_per_page(pdf, profile, worker):
    parser = docling_parser.DoclingParser()
    parser.prepare(pdf, [2, 3], profile)
    parser.prepare(pdf, [2, 3], profile)
    page = parser.parse_page(pdf, 3, profile)
    assert [sorted(call) for call in worker] == [[2, 3]]
    assert page.tables[0].cells == ANSWER[0]["cells"] and page.tables[0].header_rows == 1
    assert page.lines == read_page(pdf, 3, profile).lines


def test_sideways_page_is_turned_like_the_text_layer(pdf, profile, worker):
    """Docling's boxes are only usable if its page has the same coordinates as our upright lines."""
    pages = {n: read_page(pdf, n, profile) for n in range(1, 7)}
    (number,) = [n for n, page in pages.items() if page.width > page.height]
    docling_parser.DoclingParser().prepare(pdf, [number], profile)
    width, height, words = worker[0][number]
    assert (round(width), round(height)) == (round(pages[number].width), round(pages[number].height))
    ours = {(w.text, round(w.bbox[0]), round(w.bbox[1])) for x in pages[number].lines if not x.rotated for w in x.words}
    near = {(t, x + dx, y + dy) for t, x, y in words for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    assert ours and ours <= near
