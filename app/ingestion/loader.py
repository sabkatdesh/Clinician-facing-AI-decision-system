"""Everything known about one book -> database rows, then one transaction into the knowledge schema."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.ingestion.assemble import Book
from app.ingestion.chunker import ChunkDraft
from app.ingestion.figures import FigureText
from app.ingestion.models import content_hash
from app.ingestion.profile import BookProfile
from app.ingestion.typing import SectionLabel
from app.knowledge.store import DocumentBundle


@dataclass(frozen=True)
class Enriched:
    book: Book
    labels: dict[str, SectionLabel]
    figures: dict[str, FigureText]
    chunks: list[ChunkDraft]


def make_bundle(
    data: Enriched,
    profile: BookProfile,
    file_name: str,
    file_hash: str,
    page_count: int,
    vectors: list[list[float]],
    embedding_model: str,
    pipeline_version: str,
) -> DocumentBundle:
    book = data.book
    if missing := {s.key for s in book.sections} - data.labels.keys():
        raise ValueError(f"{len(missing)} sections have no label")
    if missing := {f.number for f in book.figures} - data.figures.keys():
        raise ValueError(f"{len(missing)} figures have no description")
    if len(vectors) != len(data.chunks):
        raise ValueError(f"{len(data.chunks)} chunks but {len(vectors)} vectors")

    sections = []
    for s in book.sections:
        label = data.labels[s.key]
        sections.append(
            {
                "key": s.key, "parent_key": s.parent_key, "path": s.path, "title": s.title, "level": s.level,
                "ordinal": s.occurrence, "seq": s.seq, "page_start": s.page_start, "page_end": s.page_end,
                "page_label_start": s.label_start, "page_label_end": s.label_end, "section_type": label.type,
                "extra_types": label.extra_types, "section_type_source": label.source,
                "disease_candidate": label.disease_candidate, "text": s.text, "content_hash": s.content_hash,
            }
        )  # fmt: skip

    place: dict[tuple[str, str], int] = {}

    def nth(kind: str, section_key: str) -> int:
        place[kind, section_key] = place.get((kind, section_key), -1) + 1
        return place[kind, section_key]

    tables = [
        {
            "key": t.number, "section_key": t.section_key, "ordinal": nth("table", t.section_key),
            "number": t.number, "caption": t.caption, "page": t.pages[0], "page_label": t.labels[0],
            "content": {"header_rows": t.header_rows, "rows": t.rows, "notes": t.notes, "pages": t.pages},
            "is_dosing": t.is_dosing, "needs_review": t.needs_review, "content_hash": t.content_hash,
        }
        for t in book.tables
    ]  # fmt: skip
    figures = []
    for f in book.figures:
        told = data.figures[f.number]
        figures.append(
            {
                "key": f.number, "section_key": f.section_key, "ordinal": nth("figure", f.section_key),
                "number": f.number, "caption": f.caption, "description": told.text, "page": f.page,
                "page_label": f.label, "description_model": told.model, "needs_review": told.needs_review,
                "content_hash": content_hash(f.content_hash, told.text),
            }
        )  # fmt: skip
    chunks = [
        {
            "section_key": c.section_key, "ordinal": nth("chunk", c.section_key), "contextual_header": c.header,
            "text": c.text, "embedding": vector, "embedding_model": embedding_model,
            "table_key": c.table_number, "figure_key": c.figure_number,
            "content_hash": content_hash(embedding_model, c.header, c.text),
        }
        for c, vector in zip(data.chunks, vectors, strict=True)
    ]  # fmt: skip
    return DocumentBundle(
        source=profile.source.model_dump(),
        document={
            "file_name": file_name,
            "content_hash": file_hash,
            "page_count": page_count,
            "pipeline_version": pipeline_version,
        },
        sections=sections,
        tables=tables,
        figures=figures,
        chunks=chunks,
    )


def expected_stats(bundle: DocumentBundle) -> dict[str, Any]:
    """The same numbers as KnowledgeStore.document_stats, counted from the local data."""
    types: dict[str, int] = {}
    for s in bundle.sections:
        types[s["section_type"]] = types.get(s["section_type"], 0) + 1
    return {
        "sections": len(bundle.sections),
        "text_chars": sum(len(s["text"]) for s in bundle.sections),
        "with_candidate": sum(s["disease_candidate"] is not None for s in bundle.sections),
        "tables": len(bundle.tables),
        "dosing_tables": sum(t["is_dosing"] for t in bundle.tables),
        "tables_to_review": sum(t["needs_review"] for t in bundle.tables),
        "figures": len(bundle.figures),
        "figures_to_review": sum(f["needs_review"] for f in bundle.figures),
        "chunks": len(bundle.chunks),
        "table_chunks": sum(c["table_key"] is not None for c in bundle.chunks),
        "figure_chunks": sum(c["figure_key"] is not None for c in bundle.chunks),
        "section_types": dict(sorted(types.items())),
    }
