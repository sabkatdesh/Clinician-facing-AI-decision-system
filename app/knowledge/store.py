"""All reads and writes of the `knowledge` schema (M02). No other module holds knowledge SQL.

psycopg errors are not wrapped, so app.errors.is_transient keeps working.
"""

from __future__ import annotations

import functools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from psycopg import sql
from psycopg.types.json import Jsonb

from app.config import knowledge_db_url
from app.errors import ConfigError, EmbeddingError
from app.knowledge.fusion import rrf

DIMENSION = 1024  # knowledge.chunks.embedding
SCHEMA = "knowledge"

# Writable columns per table. Names outside this list never reach SQL.
TABLES: dict[str, frozenset[str]] = {
    name: frozenset(columns.split())
    for name, columns in {
        "sources": "slug title edition publisher license commercial_use priority",
        "documents": "source_id file_name content_hash page_count",
        "diseases": "icd11_code name synonyms",
        "sections": "document_id parent_id path title level ordinal page_start page_end section_type disease_id "
        "text content_hash",
        "chunks": "section_id ordinal contextual_header text embedding embedding_model",
        "kb_tables": "section_id ordinal caption content page",
        "figures": "section_id ordinal caption description page",
        "cards": "disease_id version status",
        "card_fields": "card_id field value conflict_flag",
        "card_citations": "card_field_id section_id page quote_hash",
        "card_reviews": "card_id version reviewer decision notes signed_at",
    }.items()
}
JSON_COLUMNS = {("kb_tables", "content"), ("card_fields", "value")}


@dataclass(frozen=True)
class NewChunk:
    section_id: UUID
    ordinal: int
    text: str
    embedding: Sequence[float]
    embedding_model: str
    contextual_header: str = ""


@dataclass(frozen=True)
class SearchHit:
    chunk_id: UUID
    score: float
    text: str
    contextual_header: str
    section_id: UUID
    section_title: str
    section_path: str
    section_type: str
    disease_id: UUID | None
    page_start: int | None
    page_end: int | None
    source_title: str


def _vector(values: Sequence[float]) -> str:
    """pgvector's text form, so no extra driver package is needed."""
    if len(values) != DIMENSION:
        raise EmbeddingError(f"expected {DIMENSION} dimensions, got {len(values)}")
    return "[" + ",".join(repr(float(v)) for v in values) + "]"


def _table(name: str) -> sql.Identifier:
    if name not in TABLES:
        raise ValueError(f"unknown knowledge table: {name!r}")
    return sql.Identifier(SCHEMA, name)


def _columns(table: str, values: Mapping[str, Any]) -> tuple[list[sql.Identifier], list[sql.Composable], list[Any]]:
    """Identifiers, placeholders and parameters for the given values, all checked against the allowlist."""
    _table(table)
    unknown = set(values) - TABLES[table]
    if unknown or not values:
        raise ValueError(f"unknown or missing columns for {table}: {sorted(unknown)}")
    names, holders, params = [], [], []
    for column, value in values.items():
        holder: sql.Composable = sql.Placeholder()
        if column == "embedding":
            value, holder = _vector(value), sql.SQL("%s::extensions.vector")
        elif (table, column) in JSON_COLUMNS:
            value = Jsonb(value)
        names.append(sql.Identifier(column))
        holders.append(holder)
        params.append(value)
    return names, holders, params


_FILTERS = """
    and (%(disease_id)s::uuid is null or s.disease_id = %(disease_id)s::uuid)
    and (%(section_type)s::text is null or s.section_type = %(section_type)s::text)
"""

_VECTOR_SQL = f"""
with c as materialized (
    select ch.id, ch.embedding <=> %(vec)s::vector as distance
    from chunks ch join sections s on s.id = ch.section_id
    where ch.embedding_model = %(model)s {_FILTERS}
    order by distance limit %(n)s
)
select id from c order by distance, id
"""

# OR of the query words: requiring all of them would match nothing for a long query.
_TEXT_SQL = f"""
with q as (select replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery as tsq)
select ch.id from chunks ch join sections s on s.id = ch.section_id, q
where ch.tsv @@ q.tsq and ch.embedding_model = %(model)s {_FILTERS}
order by ts_rank_cd(ch.tsv, q.tsq) desc, ch.id limit %(n)s
"""

_HITS_SQL = """
select ch.id as chunk_id, ch.text, ch.contextual_header, s.id as section_id, s.title as section_title,
       s.path as section_path, s.section_type, s.disease_id, s.page_start, s.page_end, src.title as source_title
from chunks ch
join sections s on s.id = ch.section_id
join documents d on d.id = s.document_id
join sources src on src.id = d.source_id
where ch.id = any(%(ids)s)
"""


class KnowledgeStore:
    """`pool.connection()` must yield an autocommit psycopg connection with dict rows."""

    def __init__(self, pool: Any):
        self._pool = pool

    def insert(self, table: str, values: Mapping[str, Any]) -> UUID:
        names, holders, params = _columns(table, values)
        query = sql.SQL("insert into {} ({}) values ({}) returning id").format(
            _table(table), sql.SQL(", ").join(names), sql.SQL(", ").join(holders)
        )
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(query, params).fetchone()["id"]

    def get(self, table: str, row_id: UUID) -> dict | None:
        query = sql.SQL("select * from {} where id = %s").format(_table(table))
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(query, (row_id,)).fetchone()

    def update(self, table: str, row_id: UUID, values: Mapping[str, Any]) -> bool:
        names, holders, params = _columns(table, values)
        assignments = sql.SQL(", ").join(sql.SQL("{} = {}").format(n, h) for n, h in zip(names, holders, strict=True))
        query = sql.SQL("update {} set {} where id = %s").format(_table(table), assignments)
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(query, [*params, row_id]).rowcount == 1

    def delete(self, table: str, row_id: UUID) -> bool:
        query = sql.SQL("delete from {} where id = %s").format(_table(table))
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(query, (row_id,)).rowcount == 1

    def add_chunks(self, chunks: Sequence[NewChunk]) -> list[UUID]:
        """All or nothing."""
        statements = []
        for chunk in chunks:
            names, holders, params = _columns("chunks", vars(chunk))
            query = sql.SQL("insert into {} ({}) values ({}) returning id").format(
                _table("chunks"), sql.SQL(", ").join(names), sql.SQL(", ").join(holders)
            )
            statements.append((query, params))
        with self._pool.connection() as conn, conn.transaction():
            return [conn.execute(query, params).fetchone()["id"] for query, params in statements]

    def hybrid_search(
        self,
        query_text: str,
        query_embedding: Sequence[float],
        *,
        embedding_model: str,
        disease_id: UUID | None = None,
        section_type: str | None = None,
        limit: int = 15,
        candidates: int = 50,
    ) -> list[SearchHit]:
        params = {
            "vec": _vector(query_embedding),
            "q": query_text,
            "model": embedding_model,
            "disease_id": disease_id,
            "section_type": section_type,
            "n": candidates,
        }
        with self._pool.connection() as conn, conn.transaction():
            conn.execute("set local search_path = knowledge, extensions, public")
            conn.execute("set local statement_timeout = '10s'")
            conn.execute("set local hnsw.ef_search = 100")
            conn.execute("set local hnsw.iterative_scan = relaxed_order")  # filtered search still fills the list
            rankings = [[row["id"] for row in conn.execute(q, params)] for q in (_VECTOR_SQL, _TEXT_SQL)]
            best = rrf(rankings)[:limit]
            if not best:
                return []
            rows = conn.execute(_HITS_SQL, {"ids": [chunk_id for chunk_id, _ in best]})
            by_id = {row["chunk_id"]: row for row in rows}
        return [SearchHit(score=score, **by_id[chunk_id]) for chunk_id, score in best]


@functools.lru_cache(maxsize=1)
def get_store() -> KnowledgeStore:
    from app.pipeline.checkpoint import build_pool

    url = knowledge_db_url()
    if not url:
        raise ConfigError("SUPABASE_DB_URL is not set")
    return KnowledgeStore(build_pool(url))
