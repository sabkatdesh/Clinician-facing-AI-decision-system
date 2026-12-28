"""Parse a book, check the result, and load it into the knowledge schema.

    .venv\\Scripts\\python.exe -m app.ingestion.run parse --profile nelson-essentials --pages 377-400
    .venv\\Scripts\\python.exe -m app.ingestion.run qa --profile nelson-essentials
    .venv\\Scripts\\python.exe -m app.ingestion.run figures --profile nelson-essentials --render DIR --only 11.2
    .venv\\Scripts\\python.exe -m app.ingestion.run load --profile nelson-essentials --target dev          # paid once
    .venv\\Scripts\\python.exe -m app.ingestion.run qa --profile nelson-essentials --from-db dev
    .venv\\Scripts\\python.exe -m app.ingestion.run cost --profile nelson-essentials

Every parsed page is saved at once under data/ingestion/ (git-ignored), so the same command continues after a crash.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

from app.ingestion.artifacts import DATA_ROOT, ArtifactStore, file_hash
from app.ingestion.assemble import Book, assemble, split_page
from app.ingestion.models import ParsedPage, from_json
from app.ingestion.outline import Node, read_outline
from app.ingestion.parsers import get_parser
from app.ingestion.profile import BookProfile, load_profile, page_role
from app.ingestion.qa import failures, report, to_markdown
from app.ingestion.text import vocabulary

ROOT = Path(__file__).resolve().parents[2]


def page_range(text: str | None, count: int) -> list[int]:
    first, _, last = (text or f"1-{count}").partition("-")
    pages = range(int(first), int(last or first) + 1)
    if pages.start < 1 or pages.stop - 1 > count or not pages:
        raise ValueError(f"pages must be inside 1-{count}")
    return list(pages)


def _stage(profile: BookProfile, parser: str) -> str:
    return f"pages/{get_parser(parser).version}-{profile.parse_hash()}"


def _parse_and_save(pdf: Path, numbers: list[int], profile: BookProfile, parser: str, root: Path) -> int:
    store, tool = ArtifactStore(root), get_parser(parser)
    for number in numbers:
        page = tool.parse_page(pdf, number, profile)
        store.put(_stage(profile, parser), f"{number:04d}", asdict(page))
    return len(numbers)


class Ingestion:
    def __init__(self, profile: BookProfile, pdf: Path, data_root: Path = DATA_ROOT, parser: str | None = None):
        self.profile, self.pdf, self.parser = profile, pdf, parser or profile.parser
        self.store = ArtifactStore(data_root / profile.source.slug / file_hash(pdf)[:16])

    def body_pages(self, pages: str | None) -> list[int]:
        import pymupdf

        with pymupdf.open(self.pdf) as document:
            count = document.page_count
        return [n for n in page_range(pages, count) if page_role(self.profile, n) == "body"]

    def parse(self, pages: str | None = None, workers: int = 4, progress: Callable[[str], None] = print) -> int:
        return self.parse_pages(self.body_pages(pages), workers, progress)

    def parse_pages(self, numbers: list[int], workers: int = 4, progress: Callable[[str], None] = print) -> int:
        """Parse the pages that are not saved yet. Returns how many were parsed."""
        stage = _stage(self.profile, self.parser)
        todo = [n for n in numbers if not self.store.path(stage, f"{n:04d}").exists()]
        if workers <= 1 or len(todo) < 16:
            return _parse_and_save(self.pdf, todo, self.profile, self.parser, self.store.root)
        size = max(4, len(todo) // (workers * 6))
        groups = [todo[i : i + size] for i in range(0, len(todo), size)]
        done = 0
        with ProcessPoolExecutor(workers) as pool:
            jobs = [
                pool.submit(_parse_and_save, self.pdf, group, self.profile, self.parser, self.store.root)
                for group in groups
            ]
            for job in as_completed(jobs):
                done += job.result()
                progress(f"parsed {done}/{len(todo)} pages")
        return done

    def load_page(self, number: int) -> ParsedPage:
        value = self.store.get(_stage(self.profile, self.parser), f"{number:04d}")
        if value is None:
            raise FileNotFoundError(f"page {number} is not parsed yet; run `parse` first")
        return from_json(ParsedPage, value)

    def load_pages(self, pages: str | None = None) -> list[ParsedPage]:
        return [self.load_page(number) for number in self.body_pages(pages)]

    def vocabulary(self) -> Counter[str]:
        """Word counts of the whole book, read once and saved."""
        saved = self.store.get("vocabulary", "all")
        if saved is None:
            saved = vocabulary(x for page in self.raw_lines(self.body_pages(None)).values() for x in page)
            self.store.put("vocabulary", "all", saved)
        return Counter(saved)

    def outline(self, parsed: list[ParsedPage]) -> list[Node]:
        flows = None
        if self.profile.outline.source == "headings":
            flows = {p.number: split_page(p, self.profile).lines for p in parsed}
        return read_outline(self.pdf, self.profile, flows)

    def build(self, pages: str | None = None) -> tuple[Book, list[ParsedPage]]:
        parsed = self.load_pages(pages)
        book = assemble(parsed, self.outline(parsed), self.profile)
        self.store.put("book", f"{self.parser}-{pages or 'all'}", asdict(book))
        return book, parsed

    def raw_lines(self, numbers: list[int]) -> dict[int, list[str]]:
        """The text layer read without our parser, for the independent check."""
        import pymupdf

        flags = pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_PRESERVE_LIGATURES
        with pymupdf.open(self.pdf) as document:
            return {n: document[n - 1].get_text("text", flags=flags).splitlines() for n in numbers}

    def qa(self, pages: str | None = None) -> dict:
        book, parsed = self.build(pages)
        nodes = self.outline(parsed)
        result = report(book, parsed, nodes, self.raw_lines([p.number for p in parsed]))
        self.store.put("qa", f"{self.parser}-{pages or 'all'}", result)
        return result


MAIN_PROJECT_REF = "futzvzrxmupbnpkymfbf"
URL_NAMES = {"dev": "DEV_SUPABASE_DB_URL", "main": "SUPABASE_DB_URL"}


class TargetRefused(Exception):
    pass


def database_url(target: str, environ: Mapping[str, str], *, yes_main: bool = False) -> str:
    """The connection string of the target. `dev` must not be the main project, and main needs a second yes."""
    url = (environ.get(URL_NAMES[target]) or "").strip()
    if not url:
        raise TargetRefused(f"{URL_NAMES[target]} is not set")
    if target == "main" and not yes_main:
        raise TargetRefused("the main project needs --yes-main")
    if target == "dev" and (MAIN_PROJECT_REF in url or url == (environ.get("SUPABASE_DB_URL") or "").strip()):
        raise TargetRefused("DEV_SUPABASE_DB_URL points at the main project")
    return url


@contextlib.contextmanager
def open_store(url: str):
    import psycopg
    from psycopg.rows import dict_row

    from app.knowledge.store import KnowledgeStore

    with psycopg.connect(
        url, autocommit=True, prepare_threshold=None, connect_timeout=10, row_factory=dict_row
    ) as conn:

        class OnePool:
            @contextlib.contextmanager
            def connection(self):
                yield conn

        yield KnowledgeStore(OnePool())


def _load(run: Ingestion, url: str, model_labels: bool = True) -> int:
    from app.ingestion.enrich import Enricher
    from app.knowledge.embeddings import get_embedder

    with open_store(url):
        pass  # fail before paying for anything
    enricher = Enricher(run, model_labels=model_labels)
    bundle = enricher.bundle(get_embedder())
    with open_store(url) as store:
        report = store.load_document(bundle)
    for table, counts in report.items():
        print(f"{table}: " + ", ".join(f"{n} {what}" for what, n in counts.items()))
    print(f"spent so far: {enricher.meter.spent():.4f} of {enricher.meter.cap:.2f} USD")
    return 0


def _qa_from_db(run: Ingestion, url: str) -> int:
    from app.ingestion.enrich import Enricher
    from app.ingestion.loader import expected_stats
    from app.knowledge.embeddings import get_embedder

    expected = expected_stats(Enricher(run).bundle(get_embedder()))
    with open_store(url) as store:
        document = store.find_document(run.profile.source.slug, file_hash(run.pdf))
        if document is None:
            print("the book is not in this database")
            return 1
        stored = store.document_stats(document)
    for name, value in expected.items():
        print(f"{'ok  ' if stored[name] == value else 'DIFF'} {name}: local {value}, database {stored[name]}")
    return 0 if stored == expected else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("parse", "qa", "figures", "load", "cost"))
    parser.add_argument("--profile", required=True, help="name in book_profiles/, or a path to a YAML file")
    parser.add_argument("--pages", help="PDF pages, e.g. 377-400; default: the whole book")
    parser.add_argument("--parser", help="overrides the profile: rules, pymupdf or docling")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--only", help="figures --render: numbers separated by commas; default: all")
    parser.add_argument(
        "--render", type=Path, metavar="DIR", help="figures: write pictures to describe; keep DIR outside git"
    )
    parser.add_argument("--target", choices=tuple(URL_NAMES), default="dev", help="load: which database")
    parser.add_argument("--yes-main", action="store_true", help="load: needed for the main project")
    parser.add_argument("--rules-only-labels", action="store_true", help="load: no model labels headings")
    parser.add_argument("--from-db", choices=tuple(URL_NAMES), help="qa: compare this database with the local data")
    args = parser.parse_args(argv)
    profile = load_profile(args.profile)
    run = Ingestion(profile, ROOT / profile.file, parser=args.parser)
    started = time.monotonic()
    if args.command == "parse":
        count = run.parse(args.pages, args.workers)
        print(f"{count} pages parsed in {time.monotonic() - started:.0f} s; saved under {run.store.root}")
        return 0
    if args.command == "qa" and not args.from_db:
        result = run.qa(args.pages)
        print(to_markdown(result))
        return 1 if failures(result) else 0

    import psycopg

    import app.config  # noqa: F401  (loads .env)
    from app.ingestion.budget import BudgetExceeded
    from app.ingestion.enrich import Enricher
    from app.ingestion.figures import NotesError

    try:
        if args.command == "load":
            url = database_url(args.target, os.environ, yes_main=args.yes_main)
            return _load(run, url, not args.rules_only_labels)
        if args.command == "qa":
            return _qa_from_db(run, database_url(args.from_db, os.environ, yes_main=True))  # reads only
        enricher = Enricher(run)
        if args.command == "figures":
            if args.render:
                only = {x.strip() for x in args.only.split(",")} if args.only else None
                print(f"{enricher.render_figures(args.render, only)} pictures written")
                return 0
            results = enricher.figures()
            why = Counter(r.split(":")[0] for x in results.values() for r in x.reasons)
            print(f"{len(results)} figures, {sum(r.needs_review for r in results.values())} to review: {dict(why)}")
        for model, total in enricher.meter.by_model().items():
            print(f"{model}: {total['calls']} calls, {total['in']} in, {total['out']} out, {total['usd']:.4f} USD")
        print(f"spent {enricher.meter.spent():.4f} of {enricher.meter.cap:.2f} USD")
        return 0
    except (TargetRefused, BudgetExceeded, NotesError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
    except psycopg.Error as exc:  # never print the URL
        print(f"database error: {type(exc).__name__} {exc.sqlstate or ''}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
