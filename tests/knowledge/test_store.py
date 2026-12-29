import uuid

import psycopg
import pytest

from app.errors import EmbeddingError
from app.knowledge.store import TABLES, KnowledgeStore, NewChunk
from tests.knowledge.seed import parents

# Tests marked `unit` here need no database.

UPDATES = {
    "sources": {"priority": 2}, "documents": {"page_count": 3}, "diseases": {"icd11_code": "SYN-1"},
    "sections": {"title": "changed"}, "chunks": {"text": "changed"}, "kb_tables": {"caption": "changed"},
    "figures": {"caption": "changed"}, "cards": {"status": "in_review"}, "card_fields": {"conflict_flag": True},
    "card_citations": {"page": 2}, "card_reviews": {"notes": "changed"}, "card_index": {"text": "changed"},
}  # fmt: skip


def _row(table: str, ids: dict) -> dict:
    """A new row for `table`, different from the one `parents` already made."""
    return {
        "sources": {"slug": "other", "title": "Other", "license": "own", "priority": 1},
        "documents": {"source_id": ids["sources"], "file_name": "b.pdf", "content_hash": "b"},
        "diseases": {"name": "harbor cough"},
        "sections": {"document_id": ids["documents"], "path": "2", "title": "t", "level": 0, "ordinal": 1,
                     "content_hash": "b"},
        "chunks": {"section_id": ids["sections"], "ordinal": 0, "text": "synthetic", "embedding": [0.1] * 1024,
                   "embedding_model": "m"},
        "kb_tables": {"section_id": ids["sections"], "ordinal": 0, "content": {"rows": [["a"]]}},
        "figures": {"section_id": ids["sections"], "ordinal": 0, "description": "synthetic"},
        "cards": {"disease_id": ids["diseases"], "version": 2},
        "card_fields": {"card_id": ids["cards"], "field": "red_flags", "value": ["synthetic"]},
        "card_citations": {"card_field_id": ids["card_fields"], "section_id": ids["sections"], "page": 1},
        "card_reviews": {"card_id": ids["cards"], "version": 1, "reviewer": "synthetic", "decision": "rejected"},
        "card_index": {"card_id": ids["cards"], "disease_id": ids["diseases"], "field": "f", "item_id": "c2",
                       "text": "synthetic", "embedding": [0.1] * 1024, "embedding_model": "m", "content_hash": "c"},
    }[table]  # fmt: skip


@pytest.mark.integration
@pytest.mark.parametrize("table", sorted(set(TABLES) - {"disease_sections"}))  # no id column
def test_crud_roundtrip(store, table):
    ids = parents(store)
    row_id = store.insert(table, _row(table, ids))
    assert store.get(table, row_id)["id"] == row_id
    ((column, value),) = UPDATES[table].items()
    assert store.update(table, row_id, UPDATES[table])
    assert store.get(table, row_id)[column] == value
    assert store.delete(table, row_id)
    assert store.get(table, row_id) is None
    assert not store.delete(table, row_id)
    assert not store.update(table, uuid.uuid4(), UPDATES[table])


@pytest.mark.integration
def test_parent_must_share_document(store):
    ids = parents(store)
    other = store.insert("documents", _row("documents", ids))
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        store.insert("sections", _row("sections", ids) | {"document_id": other, "parent_id": ids["sections"]})


@pytest.mark.integration
def test_one_signed_card(store):
    ids = parents(store)
    approval = {"reviewer": "Dr Synthetic", "decision": "approved", "signed_at": "2026-12-28"}
    store.insert("card_reviews", {**approval, "card_id": ids["cards"], "version": 1})
    store.update("cards", ids["cards"], {"status": "signed"})
    second = store.insert("cards", {"disease_id": ids["diseases"], "version": 2})
    store.insert("card_reviews", {**approval, "card_id": second, "version": 2})
    with pytest.raises(psycopg.errors.UniqueViolation):
        store.update("cards", second, {"status": "signed"})


@pytest.mark.integration
def test_approval_needs_signed_at(store):
    ids = parents(store)
    with pytest.raises(psycopg.errors.CheckViolation):
        store.insert("card_reviews", _row("card_reviews", ids) | {"decision": "approved"})


@pytest.mark.integration
def test_cited_section_not_deletable(store):
    ids = parents(store)
    store.insert("card_citations", _row("card_citations", ids))
    with pytest.raises((psycopg.errors.ForeignKeyViolation, psycopg.errors.RestrictViolation)):
        store.delete("sections", ids["sections"])


@pytest.mark.integration
def test_add_chunks_atomic(store, dev_conn):
    ids = parents(store)
    good = NewChunk(ids["sections"], 0, "synthetic", [0.1] * 1024, "m")
    with pytest.raises(psycopg.errors.UniqueViolation):
        store.add_chunks([good, good])
    assert (
        dev_conn.execute("select count(*) as n from knowledge.chunks where embedding_model = 'm'").fetchone()["n"] == 0
    )


@pytest.mark.unit
@pytest.mark.parametrize("call", [
    lambda s: s.insert("patients", {"name": "x"}),
    lambda s: s.insert("sources", {"slug; drop table x": "x"}),
    lambda s: s.get("pg_class", uuid.uuid4()),
])  # fmt: skip
def test_unknown_column(call):
    with pytest.raises(ValueError):
        call(KnowledgeStore(pool=None))


@pytest.mark.unit
def test_wrong_dimension():
    store = KnowledgeStore(pool=None)
    with pytest.raises(EmbeddingError):
        store.add_chunks([NewChunk(uuid.uuid4(), 0, "synthetic", [0.1] * 3, "m")])
    with pytest.raises(EmbeddingError):
        store.hybrid_search("fever", [0.1] * 3, embedding_model="m")
