"""From the built book to a bundle: figure notes, heading labels, chunks and vectors. Paid results are saved."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.ingestion.assemble import Book
from app.ingestion.bedrock import converser, make_client
from app.ingestion.budget import CostMeter
from app.ingestion.chunker import ChunkDraft, chunk_figure, chunk_section, chunk_table, header
from app.ingestion.embed import embed_all
from app.ingestion.figures import FigureText, describe_all, figure_region, load_notes, render
from app.ingestion.loader import Enriched, make_bundle
from app.ingestion.models import from_json
from app.ingestion.typing import SectionLabel, label_sections
from app.knowledge.store import DocumentBundle

CAP_USD = 2.50  # owner's limit for M03a and M03b together
LABEL_MODEL = "openai.gpt-oss-120b-1:0"
NOTES_BY = "claude-opus-5-6, in session"
VERSION = "m03b-1"


class Enricher:
    def __init__(self, run: Any, meter: CostMeter | None = None, converse: Callable[..., str] | None = None):
        """`run` is an `Ingestion` whose book is built. `converse` is replaced in tests."""
        self.run, self.profile, self.store = run, run.profile, run.store
        self.meter = meter or CostMeter(run.store.root.parents[1] / "cost-ledger.jsonl", CAP_USD)
        self.notes_dir = run.store.root.parent / "notes"
        self._converse = converse
        saved = self.store.get("book", f"{run.parser}-all")
        if saved is None:
            raise FileNotFoundError("the whole book is not built yet; run `parse` and `qa` first")
        self.book: Book = from_json(Book, saved)

    def converse(self, *args, **kwargs) -> str:
        if self._converse is None:
            from app.config import embedding_settings

            self._converse = converser(make_client(embedding_settings()), self.meter)
        return self._converse(*args, **kwargs)

    def figures(self) -> dict[str, FigureText]:
        pages = {f.page: self.run.load_page(f.page) for f in self.book.figures}
        return describe_all(self.book, pages, self.profile, load_notes(self.notes_dir), NOTES_BY)

    def render_figures(self, folder: Path, only: set[str] | None = None) -> int:
        """Pictures to look at while writing notes. Figures marked caption_only are left out."""
        todo = [f for f in self.book.figures if f.number not in self.profile.describe.caption_only]
        todo = [f for f in todo if only is None or f.number in only]
        folder.mkdir(parents=True, exist_ok=True)
        for f in todo:
            page = self.run.load_page(f.page)
            picture = render(self.run.pdf, page, figure_region(f, page, self.book, self.profile))
            (folder / f"{f.number.replace(' ', '_')}.png").write_bytes(picture)
        return len(todo)

    def labels(self) -> dict[str, SectionLabel]:
        return label_sections(self.book.sections, self.profile, LABEL_MODEL, self.converse, self.store)

    def chunks(self, figures: dict[str, FigureText]) -> list[ChunkDraft]:
        sizes, title = self.profile.chunking, self.profile.source.title
        heads = {s.key: header(s, title) for s in self.book.sections}
        out = [c for s in self.book.sections for c in chunk_section(s, heads[s.key], sizes)]
        out += [c for t in self.book.tables for c in chunk_table(t, heads[t.section_key], sizes)]
        for f in self.book.figures:
            text = figures[f.number].search_text
            out += chunk_figure(f.section_key, f.number, f.caption, text, heads[f.section_key], sizes)
        return out

    def bundle(self, embedder: Any, progress: Callable[[str], None] = print) -> DocumentBundle:
        import pymupdf

        from app.ingestion.artifacts import file_hash

        figures = self.figures()
        data = Enriched(self.book, self.labels(), figures, self.chunks(figures))
        texts = [f"{c.header}\n{c.text}" for c in data.chunks]
        vectors = embed_all(texts, embedder, self.store.root / "vectors.db", self.meter, progress=progress)
        with pymupdf.open(self.run.pdf) as document:
            pages = document.page_count
        return make_bundle(
            data, self.profile, self.run.pdf.name, file_hash(self.run.pdf), pages, vectors, embedder.model_id, VERSION
        )
