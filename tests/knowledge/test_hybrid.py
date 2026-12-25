import pytest

from tests.knowledge.fake_embedder import FakeEmbedder
from tests.knowledge.seed import twenty_chunks

pytestmark = pytest.mark.integration
FAKE = FakeEmbedder()


def _search(store, query, **filters):
    return store.hybrid_search(query, FAKE.embed_query(query), embedding_model=FAKE.model_id, **filters)


def test_expected_rows(store):
    chunks = twenty_chunks(store)["chunks"]
    hits = _search(store, "zebra fever striped rash", limit=5)
    assert hits[0].chunk_id == chunks["zebra fever", 0]
    assert {hit.chunk_id for hit in hits} == {chunks["zebra fever", i] for i in range(5)}
    assert hits[0].source_title == "Synthetic" and hits[0].page_start == 1


def test_filter_disease(store):
    seeded = twenty_chunks(store)
    hits = _search(store, "zebra fever striped rash", disease_id=seeded["diseases"]["harbor cough"])
    assert {hit.chunk_id for hit in hits} == {seeded["chunks"]["harbor cough", i] for i in range(5)}


def test_filter_section_type(store):
    chunks = twenty_chunks(store)["chunks"]
    hits = _search(store, "zebra fever", section_type="treatment", limit=20)
    assert {hit.chunk_id for hit in hits} == {chunks[name, i] for name, i in chunks if i >= 3}


def test_other_model_excluded(store):
    twenty_chunks(store)
    hits = store.hybrid_search("qqq", FAKE.embed_query("zebra fever"), embedding_model="another-model")
    assert hits == []


def test_explain_uses_hnsw_and_gin(store, dev_conn):
    twenty_chunks(store)
    dev_conn.execute("set local search_path = knowledge, extensions, public")
    dev_conn.execute("set local enable_seqscan = off")  # 20 rows would be scanned sequentially otherwise
    vector = str(FAKE.embed_query("fever"))
    plans = [
        dev_conn.execute("explain select id from chunks order by embedding <=> %s::vector limit 5", (vector,)),
        dev_conn.execute("explain select id from chunks where tsv @@ to_tsquery('english', 'fever')"),
    ]
    text = " ".join(row["QUERY PLAN"] for plan in plans for row in plan.fetchall())
    assert "chunks_embedding_hnsw" in text and "chunks_tsv_gin" in text
