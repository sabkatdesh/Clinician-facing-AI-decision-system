"""Knowledge search used by `rag_node`: embed the query, run the hybrid search (M02). Retrieval v2 is M05."""

from __future__ import annotations

from app.knowledge.embeddings import get_embedder
from app.knowledge.store import get_store


def search(query: str) -> list[dict]:
    query = " ".join(query.split())
    if not query:
        return []
    embedder = get_embedder()
    hits = get_store().hybrid_search(query, embedder.embed_query(query), embedding_model=embedder.model_id)
    return [
        {
            "content": hit.text,
            "chapter_title": hit.contextual_header,
            "subsection_title": hit.section_title,
            "page_start": hit.page_start,
            "page_end": hit.page_end,
            "source_title": hit.source_title,
        }
        for hit in hits
    ]
