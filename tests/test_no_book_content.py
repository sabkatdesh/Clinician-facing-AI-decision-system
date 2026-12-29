"""ADR 0008: no book, parsed text, page image or gold table is ever tracked by git."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = re.compile(
    r"^data/|^books/|\.pdf$|^eval/datasets/tables/(?!README\.md$|manifest\.yaml$)|^eval/.*\.(png|jpe?g)$"
    r"|^eval/datasets/judge/(?!README\.md$|labels\.yaml$)"  # claims with source text stay in data/ (M05)
)


def _git(*args: str) -> list[str]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()


def test_no_book_content_tracked():
    assert [path for path in _git("ls-files") if FORBIDDEN.search(path)] == []


def test_ignore_rules_cover_the_folders():
    paths = [
        "data/ingestion/x/book/all.json",
        "eval/datasets/tables/t1.json",
        "eval/datasets/tables/p1.png",
        "data/cards/x/card.json",
        "a.pdf",
    ]
    ignored = subprocess.run(["git", "check-ignore", *paths], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert ignored == paths
