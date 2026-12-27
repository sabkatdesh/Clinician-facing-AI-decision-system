"""Loading a book. The `plan_sync` tests need no database; the others use the dev project and roll back."""

import copy
from uuid import uuid4

import psycopg
import pytest

from app.ingestion.chunker import ChunkDraft
from app.ingestion.figures import FigureText
from app.ingestion.loader import Enriched, expected_stats, make_bundle
from app.ingestion.typing import SectionLabel
from app.knowledge.store import TABLES, plan_sync
from tests.ingestion.conftest import book, parsed, pdf, profile  # noqa: F401  (the synthetic book)
from tests.knowledge.fake_embedder import FakeEmbedder

KEYS = {"key", "parent_key", "section_key", "table_key", "figure_key"}


def test_plan_keeps_ids_and_finds_changes():
    kept, changed, gone = uuid4(), uuid4(), uuid4()
    existing = [
        {"id": kept, "path": "a", "text": "1"}, {"id": changed, "path": "b", "text": "1"},
        {"id": gone, "path": "c", "text": "1"},
    ]  # fmt: skip
    wanted = [{"path": "b", "text": "2"}, {"path": "a", "text": "1"}, {"path": "d", "text": "1"}]
    plan = plan_sync(existing, wanted, ["path"])
    assert plan.ids[:2] == [changed, kept]
    assert (plan.insert, plan.update, plan.stale) == ([2], [0], [gone])


def test_plan_refuses_two_rows_with_one_key():
    with pytest.raises(ValueError):
        plan_sync([], [{"path": "a"}, {"path": "a"}], ["path"])


@pytest.fixture
def bundle(book, profile):  # noqa: F811
    labels = {s.key: SectionLabel("other", [], "none", None) for s in book.sections}
    figures = {f.number: FigureText(f"Shows {f.number}", f"Shows {f.number}", "m", False) for f in book.figures}
    chunks = [ChunkDraft(s.key, 0, s.path, s.text) for s in book.sections if s.text]
    chunks += [ChunkDraft(t.section_key, 0, "h", t.caption, table_number=t.number) for t in book.tables]
    chunks += [ChunkDraft(f.section_key, 0, "h", f.caption, figure_number=f.number) for f in book.figures]
    vectors = FakeEmbedder().embed_documents([c.text for c in chunks])
    data = Enriched(book, labels, figures, chunks)
    return make_bundle(data, profile, "synthetic.pdf", f"hash-{uuid4()}", 6, vectors, "fake-bow-1024", "v1")


def test_bundle_fits_the_schema(bundle):
    """Offline: only writable columns, unique places, parents first."""
    for table, rows in (
        ("sections", bundle.sections), ("kb_tables", bundle.tables), ("figures", bundle.figures),
        ("chunks", bundle.chunks), ("documents", [bundle.document]), ("sources", [bundle.source]),
    ):  # fmt: skip
        assert rows
        for row in rows:
            assert set(row) - KEYS <= TABLES[table]
    seen = set()
    for s in bundle.sections:
        assert s["parent_key"] is None or s["parent_key"] in seen
        seen.add(s["key"])
    for rows in (bundle.tables, bundle.figures, bundle.chunks):
        assert len({(r["section_key"], r["ordinal"]) for r in rows}) == len(rows)


def test_missing_description_is_refused(book, profile):  # noqa: F811
    labels = {s.key: SectionLabel("other", [], "none", None) for s in book.sections}
    with pytest.raises(ValueError, match="figures have no description"):
        make_bundle(Enriched(book, labels, {}, []), profile, "f", "h", 6, [], "m", "v1")


def _rows(store, bundle):
    """Every stored row of the document, without the embedding."""
    document = store.find_document(bundle.source["slug"], bundle.document["content_hash"])
    with store._pool.connection() as conn:
        out = {"documents": conn.execute("select * from knowledge.documents where id = %s", (document,)).fetchall()}
        out["sections"] = conn.execute(
            "select * from knowledge.sections where document_id = %s order by seq", (document,)
        ).fetchall()
        for table in ("kb_tables", "figures", "chunks"):
            rows = conn.execute(
                f"select * from knowledge.{table} where section_id in "
                "(select id from knowledge.sections where document_id = %s) order by section_id, ordinal",
                (document,),
            ).fetchall()
            out[table] = [{k: v for k, v in row.items() if k != "embedding"} for row in rows]
    return out


@pytest.mark.integration
def test_twice_same_ids_and_hashes(store, bundle):
    first = store.load_document(bundle)
    before = _rows(store, bundle)
    assert first["sections"]["inserted"] == len(bundle.sections) == len(before["sections"])
    second = store.load_document(copy.deepcopy(bundle))
    assert all(set(counts.values()) == {0} for counts in second.values())
    assert _rows(store, bundle) == before
    document = store.find_document(bundle.source["slug"], bundle.document["content_hash"])
    assert store.document_stats(document) == expected_stats(bundle)
    by_id = {s["id"]: s for s in before["sections"]}
    child = next(s for s in before["sections"] if s["parent_id"])
    assert child["path"].startswith(by_id[child["parent_id"]]["path"])


@pytest.mark.integration
def test_crash_rolls_back(store, bundle):
    broken = copy.deepcopy(bundle)
    broken.chunks[-1]["text"] = ""  # refused by the database, after everything else was written
    with pytest.raises(psycopg.errors.CheckViolation):
        store.load_document(broken)
    assert store.find_document(bundle.source["slug"], bundle.document["content_hash"]) is None
    store.load_document(bundle)
    before = _rows(store, bundle)
    with pytest.raises(psycopg.errors.CheckViolation):
        store.load_document(broken)
    assert _rows(store, bundle) == before


def _without_last_section(bundle):
    smaller = copy.deepcopy(bundle)
    parents = {s["parent_key"] for s in smaller.sections}
    used = {r["section_key"] for r in [*smaller.tables, *smaller.figures]}
    last = next(s for s in reversed(smaller.sections) if s["key"] not in parents | used)
    smaller.sections.remove(last)
    smaller.chunks[:] = [c for c in smaller.chunks if c["section_key"] != last["key"]]
    return smaller, last


@pytest.mark.integration
def test_stale_removed(store, bundle):
    store.load_document(bundle)
    before = {s["path"]: s["id"] for s in _rows(store, bundle)["sections"]}
    smaller, last = _without_last_section(bundle)
    smaller.sections[1]["text"] = "changed"
    smaller.sections[1]["content_hash"] = "changed"
    report = store.load_document(smaller)
    assert report["sections"] == {"inserted": 0, "changed": 1, "deleted": 1}
    after = {s["path"]: s["id"] for s in _rows(store, bundle)["sections"]}
    del before[last["path"]]
    assert after == before


@pytest.mark.integration
def test_cited_section_blocks(store, bundle):
    store.load_document(bundle)
    smaller, last = _without_last_section(bundle)
    before = _rows(store, bundle)
    cited = next(s["id"] for s in before["sections"] if s["path"] == last["path"])
    disease = store.insert("diseases", {"name": f"synthetic {uuid4()}"})
    card = store.insert("cards", {"disease_id": disease, "version": 1})
    field = store.insert("card_fields", {"card_id": card, "field": "definition", "value": {"text": "synthetic"}})
    store.insert("card_citations", {"card_field_id": field, "section_id": cited})
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        store.load_document(smaller)
    assert _rows(store, bundle) == before


@pytest.mark.integration
def test_lost_client_frees_the_lock(store, bundle):
    """A client that disappears must not hold the load lock for ever: the server ends its transaction."""
    store.load_document(bundle)
    with store._pool.connection() as conn:
        row = conn.execute("select current_setting('idle_in_transaction_session_timeout') as t").fetchone()
    assert row["t"] == "1min"


@pytest.mark.integration
def test_second_load_does_not_wait_for_ever(store, bundle, dev_env, monkeypatch):
    monkeypatch.setattr("app.knowledge.store.LOCK_WAIT", "1s", raising=False)
    with psycopg.connect(dev_env["DEV_SUPABASE_DB_URL"], prepare_threshold=None, connect_timeout=10) as other:
        other.execute("set local idle_in_transaction_session_timeout = '30s'")
        other.execute("select pg_advisory_xact_lock(hashtext('knowledge.load_document'))")
        with store._pool.connection() as conn:
            conn.execute("set local statement_timeout = '8s'")
        with pytest.raises(psycopg.errors.LockNotAvailable):
            store.load_document(bundle)
        other.rollback()
