"""All reads and writes of the `knowledge` schema (M02). No other module holds knowledge SQL.

psycopg errors are not wrapped, so app.errors.is_transient keeps working.
"""

from __future__ import annotations

import functools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

from psycopg import sql
from psycopg.types.json import Jsonb

from app.config import knowledge_db_url
from app.errors import ConfigError, EmbeddingError
from app.knowledge.fusion import rrf

DIMENSION = 1024  # knowledge.chunks.embedding
SCHEMA = "knowledge"
CARD_LABEL = "Made with AI, taken from the cited books."
CARD_STATUS_LABELS = {
    "ai_checked": "Checked by AI only, not read by a doctor. For testing, not for patient care.",
    "signed": "Signed by a doctor.",
}
LOCK_WAIT = "90s"  # longer than the time after which the server drops a lost client

# Writable columns per table. Names outside this list never reach SQL.
TABLES: dict[str, frozenset[str]] = {
    name: frozenset(columns.split())
    for name, columns in {
        "sources": "slug title edition publisher license commercial_use priority",
        "documents": "source_id file_name content_hash page_count pipeline_version ingested_at",
        "diseases": "icd11_code name synonyms slug name_bn disease_group batch",
        "sections": "document_id parent_id path title level ordinal page_start page_end section_type disease_id "
        "text content_hash seq page_label_start page_label_end extra_types section_type_source disease_candidate",
        "chunks": "section_id ordinal contextual_header text embedding embedding_model kb_table_id figure_id "
        "content_hash",
        "kb_tables": "section_id ordinal caption content page number page_label is_dosing needs_review content_hash",
        "figures": "section_id ordinal caption description page number page_label description_model needs_review "
        "content_hash",
        "cards": "disease_id version status format_version content_hash",
        "card_fields": "card_id field value conflict_flag",
        "card_citations": "card_field_id section_id page quote_hash claim_id kb_table_id figure_id page_label",
        "card_reviews": "card_id version reviewer decision notes signed_at reviewer_kind report",
        "card_index": "card_id disease_id field item_id text embedding embedding_model content_hash",
        "disease_sections": "disease_id section_id via",
    }.items()
}
JSON_COLUMNS = {("kb_tables", "content"), ("card_fields", "value"), ("card_reviews", "report")}


@dataclass(frozen=True)
class NewChunk:
    section_id: UUID
    ordinal: int
    text: str
    embedding: Sequence[float]
    embedding_model: str
    contextual_header: str = ""


@dataclass(frozen=True)
class DocumentBundle:
    """One book, ready to load. `key`, `*_key` link the rows to each other and are not stored."""

    source: dict
    document: dict
    sections: list[dict]  # parents before their children
    tables: list[dict]
    figures: list[dict]
    chunks: list[dict]


@dataclass(frozen=True)
class SyncPlan:
    ids: list[UUID]  # one per wanted row, in order
    insert: list[int]  # positions in the wanted rows
    update: list[int]
    stale: list[UUID]


def plan_sync(existing: Sequence[Mapping], wanted: Sequence[Mapping], natural_key: Sequence[str]) -> SyncPlan:
    """Which rows to insert, change and delete. A row with the same natural key keeps its id."""
    known = {tuple(row[k] for k in natural_key): row for row in existing}
    ids, insert, update = [], [], []
    seen = set()
    for position, row in enumerate(wanted):
        key = tuple(row[k] for k in natural_key)
        if key in seen:
            raise ValueError(f"two rows share the key {natural_key}")
        seen.add(key)
        old = known.get(key)
        ids.append(old["id"] if old else uuid4())
        if old is None:
            insert.append(position)
        elif any(old[column] != value for column, value in row.items() if column != "embedding"):
            update.append(position)  # a changed vector always comes with a changed content_hash
    return SyncPlan(ids, insert, update, [row["id"] for key, row in known.items() if key not in seen])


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

_INDEX_VECTOR_SQL = """
select i.id, d.slug, i.field, i.item_id, i.text from knowledge.card_index i
join knowledge.cards c on c.id = i.card_id and c.status = any(%(statuses)s)
join knowledge.diseases d on d.id = i.disease_id
where i.embedding_model = %(model)s
order by i.embedding OPERATOR(extensions.<=>) %(vec)s::extensions.vector, i.id limit %(n)s
"""

_INDEX_TEXT_SQL = """
with q as (select (
    replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery
    || replace(plainto_tsquery('simple', %(q)s)::text, '&', '|')::tsquery) as tsq)
select i.id, d.slug, i.field, i.item_id, i.text from q, knowledge.card_index i
join knowledge.cards c on c.id = i.card_id and c.status = any(%(statuses)s)
join knowledge.diseases d on d.id = i.disease_id
where i.tsv @@ q.tsq and i.embedding_model = %(model)s
order by ts_rank_cd(i.tsv, q.tsq) desc, i.id limit %(n)s
"""

_OF_DISEASE = """
    join knowledge.sections s on s.id = ch.section_id
    join knowledge.disease_sections ds on ds.section_id = s.id
    join knowledge.diseases dis on dis.id = ds.disease_id and dis.slug = %(slug)s
    join knowledge.documents d on d.id = s.document_id
    join knowledge.sources src on src.id = d.source_id and (src.commercial_use or not %(licensed_only)s)
"""

# The disease's chunks are few, so they are ranked exactly: the HNSW index is not used.
_SECTION_VECTOR_SQL = f"""
with c as materialized (
    select ch.id, ch.section_id, ch.embedding OPERATOR(extensions.<=>) %(vec)s::extensions.vector as distance
    from knowledge.chunks ch {_OF_DISEASE}
    where ch.embedding_model = %(model)s
)
select id, section_id from c order by distance, id limit %(n)s
"""

_SECTION_TEXT_SQL = f"""
with q as (select replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery as tsq)
select ch.id, ch.section_id from q, knowledge.chunks ch {_OF_DISEASE}
where ch.tsv @@ q.tsq and ch.embedding_model = %(model)s
order by ts_rank_cd(ch.tsv, q.tsq) desc, ch.id limit %(n)s
"""

_SUBTREE_SQL = """
with recursive top as (
    select coalesce(parent_id, id) as id from knowledge.sections where id = %(id)s
), tree as (
    select s.id from knowledge.sections s join top on s.id = top.id
    union all
    select s.id from knowledge.sections s join tree on s.parent_id = tree.id
)
select s.id, s.parent_id, s.title, s.path, s.ordinal, s.text, s.page_start, s.page_end,
       src.slug as source, src.title as source_title, src.commercial_use as licensed
from tree join knowledge.sections s on s.id = tree.id
join knowledge.documents d on d.id = s.document_id
join knowledge.sources src on src.id = d.source_id
order by s.seq nulls last, s.path, s.ordinal
"""

_STATS_SQL = """
with s as (select * from knowledge.sections where document_id = %(d)s),
     t as (select * from knowledge.kb_tables where section_id in (select id from s)),
     f as (select * from knowledge.figures where section_id in (select id from s)),
     c as (select kb_table_id, figure_id from knowledge.chunks where section_id in (select id from s))
select (select count(*) from s) as sections,
       (select coalesce(sum(length(text)), 0)::bigint from s) as text_chars,
       (select count(*) from s where disease_candidate is not null) as with_candidate,
       (select count(*) from t) as tables,
       (select count(*) from t where is_dosing) as dosing_tables,
       (select count(*) from t where needs_review) as tables_to_review,
       (select count(*) from f) as figures,
       (select count(*) from f where needs_review) as figures_to_review,
       (select count(*) from c) as chunks,
       (select count(*) from c where kb_table_id is not null) as table_chunks,
       (select count(*) from c where figure_id is not null) as figure_chunks
"""


def _counts(plan: SyncPlan) -> dict[str, int]:
    return {"inserted": len(plan.insert), "changed": len(plan.update), "deleted": len(plan.stale)}


def _with_ids(plan: SyncPlan, ids: list[UUID]) -> SyncPlan:
    """The same plan with ids that were already handed out to children."""
    return SyncPlan(ids, plan.insert, plan.update, plan.stale)


class KnowledgeStore:
    """`pool.connection()` must yield an autocommit psycopg connection with dict rows."""

    def __init__(self, pool: Any):
        self._pool = pool

    def insert(self, table: str, values: Mapping[str, Any]) -> UUID:
        _columns(table, values)  # a bad name is refused before a connection is taken
        with self._pool.connection() as conn, conn.transaction():
            return self._insert(conn, table, values)

    def _insert(self, conn: Any, table: str, values: Mapping[str, Any]) -> UUID:
        names, holders, params = _columns(table, values)
        query = sql.SQL("insert into {} ({}) values ({}) returning id").format(
            _table(table), sql.SQL(", ").join(names), sql.SQL(", ").join(holders)
        )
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

    def upsert_diseases(self, diseases: Sequence[Mapping[str, Any]]) -> None:
        """Rows of the card registry, matched by name; other columns of an existing disease are kept."""
        query = """insert into knowledge.diseases (slug, name, name_bn, synonyms, disease_group, batch, icd11_code)
                   values (%(slug)s, %(name)s, %(name_bn)s, %(synonyms)s, %(group)s, %(batch)s, %(icd11_code)s)
                   on conflict (name) do update set slug = excluded.slug, name_bn = excluded.name_bn,
                   synonyms = excluded.synonyms, disease_group = excluded.disease_group, batch = excluded.batch,
                   icd11_code = excluded.icd11_code"""
        empty = {"name_bn": None, "synonyms": [], "icd11_code": None}
        with self._pool.connection() as conn, conn.transaction():
            for row in diseases:
                conn.execute(query, {**empty, **row})

    def save_card(
        self, slug: str, card: Mapping[str, Any], fields: Sequence[Mapping[str, Any]], *, report: Mapping[str, Any]
    ) -> UUID:
        """A new version of an AI-checked card; the same content again returns the version that is there.

        Each citation names its section by (source slug, path, ordinal). One that is not loaded stops the save.
        Nothing here can sign: that is `sign_card`, for a doctor.
        """
        if card["status"] != "ai_checked":
            raise ValueError("only an AI-checked card is saved")
        if report.get("problems"):
            raise ValueError("a card with code-check problems is not saved")
        with self._pool.connection() as conn, conn.transaction():
            disease = conn.execute("select id from knowledge.diseases where slug = %s for update", (slug,)).fetchone()
            if disease is None:
                raise ValueError(f"unknown disease: {slug}")
            latest = conn.execute(
                "select id, version, content_hash from knowledge.cards where disease_id = %s "
                "order by version desc limit 1",
                (disease["id"],),
            ).fetchone()
            if latest and latest["content_hash"] == card["content_hash"]:
                return latest["id"]
            conn.execute(
                "update knowledge.cards set status = 'retired', updated_at = now() "
                "where disease_id = %s and status = 'ai_checked'",
                (disease["id"],),
            )
            version = latest["version"] + 1 if latest else 1
            card_id = self._insert(conn, "cards", {**card, "disease_id": disease["id"], "version": version})
            found: dict[tuple, tuple] = {}
            for item in fields:
                field_id = self._insert(
                    conn,
                    "card_fields",
                    {"card_id": card_id, **{k: item[k] for k in ("field", "value", "conflict_flag")}},
                )
                rows = []
                for cite in item["citations"]:
                    key = tuple(cite[k] for k in ("source", "path", "ordinal", "table", "figure"))
                    if key not in found:
                        found[key] = self._find_cited(conn, *key)
                    section_id, table_id, figure_id = found[key]
                    rows.append((field_id, section_id, cite["claim_id"], cite["page_label"], table_id, figure_id))
                with conn.cursor() as cursor:
                    cursor.executemany(
                        "insert into knowledge.card_citations "
                        "(card_field_id, section_id, claim_id, page_label, kb_table_id, figure_id) "
                        "values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
                        rows,
                    )
            self._insert(
                conn,
                "card_reviews",
                {
                    "card_id": card_id, "version": version, "reviewer": "card-validator", "reviewer_kind": "ai",
                    "decision": "checked", "report": dict(report),
                },
            )  # fmt: skip
        return card_id

    def _find_cited(self, conn: Any, source: str, path: str, ordinal: int, table: str | None, figure: str | None):
        row = conn.execute(
            "select s.id from knowledge.sections s join knowledge.documents d on d.id = s.document_id "
            "join knowledge.sources src on src.id = d.source_id where src.slug = %s and s.path = %s and s.ordinal = %s "
            "order by d.ingested_at desc nulls last limit 1",
            (source, path, ordinal),
        ).fetchone()
        if row is None:
            raise ValueError(f"a cited section is not loaded: {source} {path} #{ordinal}")
        ids = [row["id"]]
        for name, number in (("kb_tables", table), ("figures", figure)):
            linked = None
            if number is not None:
                linked = conn.execute(
                    sql.SQL(
                        "select t.id from {} t join knowledge.sections s on s.id = t.section_id "
                        "where t.number = %s and s.document_id = "
                        "(select document_id from knowledge.sections where id = %s)"
                    ).format(_table(name)),
                    (number, row["id"]),
                ).fetchone()
                if linked is None:
                    raise ValueError(f"a cited table or figure is not loaded: {source} {name} {number}")
            ids.append(linked["id"] if linked else None)
        return tuple(ids)

    def sign_card(self, card_id: UUID, reviewer: str, notes: str = "") -> None:
        """A doctor's approval of exactly this version. Only the newest AI-checked or in-review one can be signed."""
        with self._pool.connection() as conn, conn.transaction():
            card = conn.execute(
                "select disease_id, version, status from knowledge.cards where id = %s for update", (card_id,)
            ).fetchone()
            if card is None or card["status"] not in ("ai_checked", "in_review"):
                raise ValueError("only an AI-checked or in-review card can be signed")
            conn.execute(
                "insert into knowledge.card_reviews (card_id, version, reviewer, reviewer_kind, decision, notes, "
                "signed_at) values (%s, %s, %s, 'doctor', 'approved', %s, now())",
                (card_id, card["version"], reviewer, notes),
            )
            conn.execute(
                "update knowledge.cards set status = 'retired', updated_at = now() "
                "where disease_id = %s and status = 'signed'",
                (card["disease_id"],),
            )
            conn.execute("update knowledge.cards set status = 'signed', updated_at = now() where id = %s", (card_id,))

    def served_card(self, disease_slug: str, beta: bool = False) -> dict | None:
        """The signed card. With `beta`, an AI-checked one if there is no signed one. Always with its label."""
        statuses = ["signed", "ai_checked"] if beta else ["signed"]
        with self._pool.connection() as conn, conn.transaction():
            card = conn.execute(
                "select c.id, c.version, c.status, d.name from knowledge.cards c "
                "join knowledge.diseases d on d.id = c.disease_id where d.slug = %s and c.status = any(%s) "
                "order by (c.status = 'signed') desc, c.version desc limit 1",
                (disease_slug, statuses),
            ).fetchone()
            if card is None:
                return None
            fields = conn.execute(
                "select field, value from knowledge.card_fields where card_id = %s", (card["id"],)
            ).fetchall()
            citations = conn.execute(
                "select f.field, c.claim_id, src.title as source, s.path as section, c.page_label as page, "
                "t.number as table_number, g.number as figure_number from knowledge.card_citations c "
                "join knowledge.card_fields f on f.id = c.card_field_id "
                "join knowledge.sections s on s.id = c.section_id "
                "join knowledge.documents d on d.id = s.document_id "
                "join knowledge.sources src on src.id = d.source_id "
                "left join knowledge.kb_tables t on t.id = c.kb_table_id "
                "left join knowledge.figures g on g.id = c.figure_id "
                "where f.card_id = %s order by f.field, c.claim_id, src.priority, c.page_label",
                (card["id"],),
            ).fetchall()
        return {
            "disease": card["name"],
            "version": card["version"],
            "status": card["status"],
            "label": f"{CARD_LABEL} {CARD_STATUS_LABELS[card['status']]}",
            "fields": {row["field"]: row["value"] for row in fields},
            "citations": citations,
        }

    def load_document(self, bundle: DocumentBundle) -> dict[str, dict[str, int]]:
        """Make the database equal to the bundle, all or nothing. Returns inserted, changed and deleted rows per table.

        Unchanged rows are not touched and changed ones keep their id, so citations survive a new run. A section that
        a card cites cannot disappear: the foreign key stops the whole load.
        """
        with self._pool.connection() as conn, conn.transaction():
            conn.execute("set local statement_timeout = '10min'")
            conn.execute("set local idle_in_transaction_session_timeout = '60s'")  # a lost client frees the lock
            conn.execute("select set_config('lock_timeout', %s, true)", (LOCK_WAIT,))
            conn.execute("select pg_advisory_xact_lock(hashtext('knowledge.load_document'))")
            report: dict[str, dict[str, int]] = {}
            source_id = self._sync(conn, "sources", "slug = %s", bundle.source["slug"], [bundle.source], ["slug"])[0][0]
            document = {**bundle.document, "source_id": source_id}
            document_id, changes = self._sync_one_document(conn, document)

            rows = [{k: v for k, v in s.items() if k not in ("key", "parent_key")} for s in bundle.sections]
            rows = [{**row, "document_id": document_id} for row in rows]
            old = self._existing(conn, "sections", rows, "document_id = %s", document_id, extra=["parent_id"])
            plan = plan_sync(old, rows, ["path", "ordinal"])
            section_ids = {s["key"]: i for s, i in zip(bundle.sections, plan.ids, strict=True)}
            for row, s in zip(rows, bundle.sections, strict=True):
                row["parent_id"] = section_ids.get(s["parent_key"]) if s["parent_key"] else None
            plan = _with_ids(plan_sync(old, rows, ["path", "ordinal"]), plan.ids)
            self._write(conn, "sections", rows, plan)
            report["sections"] = _counts(plan)

            inside = "section_id in (select id from knowledge.sections where document_id = %s)"
            linked: dict[str, dict[str, UUID]] = {}
            pending = [("sections", plan.stale)]
            for table, items in (("kb_tables", bundle.tables), ("figures", bundle.figures)):
                rows = [
                    {k: v for k, v in item.items() if k not in ("key", "section_key")}
                    | {"section_id": section_ids[item["section_key"]]}
                    for item in items
                ]
                plan = plan_sync(
                    self._existing(conn, table, rows, inside, document_id), rows, ["section_id", "ordinal"]
                )
                self._write(conn, table, rows, plan)
                linked[table] = {item["key"]: i for item, i in zip(items, plan.ids, strict=True)}
                report[table] = _counts(plan)
                pending.append((table, plan.stale))

            rows = [
                {k: v for k, v in c.items() if not k.endswith("_key")}
                | {
                    "section_id": section_ids[c["section_key"]],
                    "kb_table_id": linked["kb_tables"][c["table_key"]] if c["table_key"] else None,
                    "figure_id": linked["figures"][c["figure_key"]] if c["figure_key"] else None,
                }
                for c in bundle.chunks
            ]
            plan = plan_sync(self._existing(conn, "chunks", rows, inside, document_id), rows, ["section_id", "ordinal"])
            self._write(conn, "chunks", rows, plan)
            report["chunks"] = _counts(plan)
            for table, stale in [("chunks", plan.stale), *reversed(pending)]:
                if stale:
                    conn.execute(sql.SQL("delete from {} where id = any(%s)").format(_table(table)), (stale,))
            if changes or any(sum(counts.values()) for counts in report.values()):
                conn.execute("update knowledge.documents set ingested_at = now() where id = %s", (document_id,))
        return report

    def _existing(
        self, conn: Any, table: str, rows: Sequence[Mapping], where: str, value: Any, extra: Sequence[str] = ()
    ) -> list[dict]:
        columns = {c for row in rows[:1] for c in row} | set(extra)
        names = [sql.Identifier(c) for c in sorted(columns - {"embedding"})]
        query = sql.SQL("select {} from {} where " + where).format(
            sql.SQL(", ").join([sql.Identifier("id"), *names]), _table(table)
        )
        return conn.execute(query, (value,)).fetchall()

    def _write(self, conn: Any, table: str, rows: Sequence[Mapping], plan: SyncPlan) -> None:
        with conn.cursor() as cursor:
            for positions, new in ((plan.insert, True), (plan.update, False)):
                if not positions:
                    continue
                names, holders, _ = _columns(table, rows[positions[0]])
                if new:
                    query = sql.SQL("insert into {} ({}, id) values ({}, %s)").format(
                        _table(table), sql.SQL(", ").join(names), sql.SQL(", ").join(holders)
                    )
                else:
                    pairs = [sql.SQL("{} = {}").format(n, h) for n, h in zip(names, holders, strict=True)]
                    query = sql.SQL("update {} set {} where id = %s").format(_table(table), sql.SQL(", ").join(pairs))
                cursor.executemany(query, [[*_columns(table, rows[i])[2], plan.ids[i]] for i in positions])

    def _sync(self, conn, table, where, value, rows, key) -> tuple[list[UUID], bool]:
        plan = plan_sync(self._existing(conn, table, rows, where, value), rows, key)
        self._write(conn, table, rows, plan)
        return plan.ids, bool(plan.insert or plan.update)

    def _sync_one_document(self, conn, document) -> tuple[UUID, bool]:
        """Other files of the same source stay as they are."""
        ids, changed = self._sync(
            conn,
            "documents",
            "source_id = %s",
            document["source_id"],
            [document],
            ["source_id", "content_hash"],
        )
        return ids[0], changed

    def find_document(self, slug: str, content_hash: str) -> UUID | None:
        query = """select d.id from knowledge.documents d join knowledge.sources s on s.id = d.source_id
                   where s.slug = %s and d.content_hash = %s and d.ingested_at is not null"""
        with self._pool.connection() as conn, conn.transaction():
            row = conn.execute(query, (slug, content_hash)).fetchone()
        return row["id"] if row else None

    def document_stats(self, document_id: UUID) -> dict[str, Any]:
        params = {"d": document_id}
        with self._pool.connection() as conn, conn.transaction():
            stats = conn.execute(_STATS_SQL, params).fetchone()
            types = conn.execute(
                "select section_type, count(*) as n from knowledge.sections where document_id = %(d)s group by 1",
                params,
            ).fetchall()
        return {**stats, "section_types": dict(sorted((row["section_type"], row["n"]) for row in types))}

    def section_refs(self, ids: Sequence[UUID]) -> dict[UUID, dict]:
        """How each section is named across loads, and whether its source may be shown in a product."""
        query = """select s.id, src.slug as source, s.path, s.ordinal, src.commercial_use as licensed
                   from knowledge.sections s join knowledge.documents d on d.id = s.document_id
                   join knowledge.sources src on src.id = d.source_id where s.id = any(%s)"""
        with self._pool.connection() as conn, conn.transaction():
            return {row.pop("id"): row for row in conn.execute(query, (list(ids),)).fetchall()}

    def cited_section_diseases(self) -> dict[UUID, list[str]]:
        """section id -> slugs of the diseases whose AI-checked or signed card cites it."""
        query = """select c.section_id, array_agg(distinct d.slug) as slugs from knowledge.card_citations c
                   join knowledge.card_fields f on f.id = c.card_field_id
                   join knowledge.cards k on k.id = f.card_id and k.status in ('ai_checked', 'signed')
                   join knowledge.diseases d on d.id = k.disease_id group by c.section_id"""
        with self._pool.connection() as conn, conn.transaction():
            return {row["section_id"]: row["slugs"] for row in conn.execute(query).fetchall()}

    def card_hashes(self) -> dict[str, str]:
        """disease slug -> content hash of its AI-checked card."""
        query = """select d.slug, k.content_hash from knowledge.cards k
                   join knowledge.diseases d on d.id = k.disease_id where k.status = 'ai_checked'"""
        with self._pool.connection() as conn, conn.transaction():
            return {row["slug"]: row["content_hash"] for row in conn.execute(query).fetchall()}

    def current_cards(self, beta: bool = False) -> list[dict]:
        """The served card of every disease: signed, or with `beta` the AI-checked one."""
        statuses = ["signed", "ai_checked"] if beta else ["signed"]
        query = """select distinct on (d.slug) c.id as card_id, c.disease_id, d.slug, c.status
                   from knowledge.cards c join knowledge.diseases d on d.id = c.disease_id
                   where c.status = any(%s) order by d.slug, (c.status = 'signed') desc, c.version desc"""
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(query, (statuses,)).fetchall()

    def index_keys(self, card_id: UUID) -> set[tuple[str, str, str, str]]:
        """(field, item_id, content_hash, embedding_model) of every indexed row of a card."""
        query = "select field, item_id, content_hash, embedding_model from knowledge.card_index where card_id = %s"
        with self._pool.connection() as conn, conn.transaction():
            rows = conn.execute(query, (card_id,)).fetchall()
        return {(r["field"], r["item_id"], r["content_hash"], r["embedding_model"]) for r in rows}

    def card_index_all(self, embedding_model: str) -> list[dict]:
        """Every indexed claim with its vector, for the offline embedding benchmark."""
        query = (
            "select i.id, d.slug, i.field, i.item_id, i.text, i.embedding::real[] as embedding "
            "from knowledge.card_index i join knowledge.diseases d on d.id = i.disease_id "
            "where i.embedding_model = %s order by d.slug, i.field, i.item_id"
        )
        with self._pool.connection() as conn:
            return conn.execute(query, (embedding_model,)).fetchall()

    def replace_card_index(self, card_id: UUID, disease_id: UUID, rows: Sequence[Mapping[str, Any]]) -> None:
        """All index rows of a disease become these. Rows of an older card version go too."""
        with self._pool.connection() as conn, conn.transaction():
            conn.execute("delete from knowledge.card_index where disease_id = %s", (disease_id,))
            for row in rows:
                self._insert(conn, "card_index", {**row, "card_id": card_id, "disease_id": disease_id})

    def card_index_search(
        self,
        query_text: str,
        query_embedding: Sequence[float],
        *,
        embedding_model: str,
        beta: bool = False,
        limit: int = 50,
    ) -> tuple[list[dict], list[dict]]:
        """(by vector, by words): rows of the served cards' index, best first."""
        params = {
            "vec": _vector(query_embedding),
            "q": query_text,
            "model": embedding_model,
            "statuses": ["signed", "ai_checked"] if beta else ["signed"],
            "n": limit,
        }
        with self._pool.connection() as conn, conn.transaction():
            conn.execute("set local statement_timeout = '10s'")
            conn.execute("set local hnsw.ef_search = 200")
            conn.execute("set local hnsw.iterative_scan = relaxed_order")
            return tuple(conn.execute(q, params).fetchall() for q in (_INDEX_VECTOR_SQL, _INDEX_TEXT_SQL))

    def replace_disease_sections(self, slug: str, rows: Sequence[tuple[str, str, int, str]]) -> int:
        """rows: (source slug, section path, ordinal, via). The first `via` of a section wins."""
        with self._pool.connection() as conn, conn.transaction():
            disease = conn.execute("select id from knowledge.diseases where slug = %s", (slug,)).fetchone()
            if disease is None:
                raise ValueError(f"unknown disease: {slug}")
            conn.execute("delete from knowledge.disease_sections where disease_id = %s", (disease["id"],))
            written = 0
            for source, path, ordinal, via in rows:
                written += conn.execute(
                    "insert into knowledge.disease_sections (disease_id, section_id, via) "
                    "select %s, s.id, %s from knowledge.sections s "
                    "join knowledge.documents d on d.id = s.document_id "
                    "join knowledge.sources src on src.id = d.source_id "
                    "where src.slug = %s and s.path = %s and s.ordinal = %s on conflict do nothing",
                    (disease["id"], via, source, path, ordinal),
                ).rowcount
        return written

    def section_search(
        self,
        query_text: str,
        query_embedding: Sequence[float],
        *,
        embedding_model: str,
        slug: str,
        licensed_only: bool = True,
        limit: int = 20,
    ) -> list[UUID]:
        """Sections of one disease that match, best first."""
        params = {
            "vec": _vector(query_embedding),
            "q": query_text,
            "model": embedding_model,
            "slug": slug,
            "licensed_only": licensed_only,
            "n": limit,
        }
        with self._pool.connection() as conn, conn.transaction():
            conn.execute("set local statement_timeout = '10s'")
            rankings, section_of = [], {}
            for q in (_SECTION_VECTOR_SQL, _SECTION_TEXT_SQL):
                rows = conn.execute(q, params).fetchall()
                section_of.update({r["id"]: r["section_id"] for r in rows})
                rankings.append([r["id"] for r in rows])
        return list(dict.fromkeys(section_of[chunk] for chunk, _ in rrf(rankings)))

    def section_subtree(self, section_id: UUID) -> list[dict]:
        """The section's parent with everything under it (or the section itself when it has no parent), in order."""
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(_SUBTREE_SQL, {"id": section_id}).fetchall()

    def citation_rows(self, slug: str, beta: bool = False) -> list[dict]:
        """Where each citation of the served card points: (source slug, path, ordinal, printed page)."""
        query = """select src.slug as source, s.path, s.ordinal, c.page_label as page
                   from knowledge.card_citations c
                   join knowledge.card_fields f on f.id = c.card_field_id
                   join knowledge.cards k on k.id = f.card_id and k.status = any(%s)
                   join knowledge.diseases dis on dis.id = k.disease_id and dis.slug = %s
                   join knowledge.sections s on s.id = c.section_id
                   join knowledge.documents d on d.id = s.document_id
                   join knowledge.sources src on src.id = d.source_id"""
        statuses = ["signed", "ai_checked"] if beta else ["signed"]
        with self._pool.connection() as conn, conn.transaction():
            return conn.execute(query, (statuses, slug)).fetchall()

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
