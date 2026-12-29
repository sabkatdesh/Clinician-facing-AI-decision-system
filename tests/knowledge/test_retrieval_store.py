"""Retrieval v2 store calls on synthetic rows in the dev project; everything is rolled back (M05b)."""

import pytest

from app.knowledge.store import NewChunk
from tests.knowledge.fake_embedder import FakeEmbedder

pytestmark = pytest.mark.integration
FAKE = FakeEmbedder()


def add_source(store, slug, *, licensed):
    source = store.insert(
        "sources", {"slug": slug, "title": slug, "license": "own", "priority": 1, "commercial_use": licensed}
    )
    return store.insert("documents", {"source_id": source, "file_name": slug, "content_hash": slug})


def add_section(store, document, path, text, *, ordinal=0, parent=None, seq=0):
    row = {"document_id": document, "path": path, "title": path, "level": 1, "ordinal": ordinal, "text": text,
           "content_hash": "h", "parent_id": parent, "seq": seq}  # fmt: skip
    section = store.insert("sections", row)
    store.add_chunks([NewChunk(section, 0, text, FAKE.embed_query(text), FAKE.model_id)])
    return section


@pytest.fixture
def world(store):
    disease = store.insert("diseases", {"name": "Synthetic zfooitis", "slug": "zz-fooitis"})
    other = store.insert("diseases", {"name": "Synthetic zbaritis", "slug": "zz-baritis"})
    open_book = add_source(store, "zz-open", licensed=True)
    closed = add_source(store, "zz-closed", licensed=False)
    parent = add_section(store, open_book, "P", "quixotic zebra overview", seq=1)
    child = add_section(store, open_book, "P > a", "quixotic zebra striped rash", ordinal=1, parent=parent, seq=2)
    private = add_section(store, closed, "Q", "quixotic zebra striped rash private", seq=1)
    add_section(store, open_book, "R", "quixotic zebra striped rash elsewhere", ordinal=2, seq=3)
    store.replace_disease_sections(
        "zz-fooitis",
        [("zz-open", "P", 0, "citation"), ("zz-open", "P > a", 1, "heading"), ("zz-closed", "Q", 0, "mention")],
    )
    card = store.insert("cards", {"disease_id": disease, "version": 1, "status": "ai_checked"})
    return {"disease": disease, "other": other, "card": card, "parent": parent, "child": child, "private": private}


def search(store, slug="zz-fooitis", licensed_only=False):
    text = "quixotic zebra striped rash"
    return store.section_search(
        text, FAKE.embed_query(text), embedding_model=FAKE.model_id, slug=slug, licensed_only=licensed_only
    )


def test_section_search_stays_in_disease(store, world):
    assert set(search(store)) == {world["parent"], world["child"], world["private"]}
    assert search(store, "zz-baritis") == []


def test_licensed_only(store, world):
    assert set(search(store, licensed_only=True)) == {world["parent"], world["child"]}


def test_subtree_order(store, world):
    rows = store.section_subtree(world["child"])
    assert [r["id"] for r in rows] == [world["parent"], world["child"]]
    assert [r["licensed"] for r in store.section_subtree(world["private"])] == [False]


def test_index_search(store, world):
    text = "Synthetic zfooitis: quixotic zebra stripes"
    row = {"field": "definition", "item_id": "c1", "text": text, "content_hash": "h",
           "embedding": FAKE.embed_query(text), "embedding_model": FAKE.model_id}  # fmt: skip
    store.replace_card_index(world["card"], world["disease"], [row])
    store.replace_card_index(world["card"], world["disease"], [row])  # replaces, never doubles
    assert store.index_keys(world["card"]) == {("definition", "c1", "h", FAKE.model_id)}

    def find(beta):
        return store.card_index_search(
            "quixotic stripes", FAKE.embed_query(text), embedding_model=FAKE.model_id, beta=beta
        )

    by_vector, by_words = find(True)
    assert [r["slug"] for r in by_vector] == ["zz-fooitis"] == [r["slug"] for r in by_words]
    assert find(False) == ([], [])  # an AI-checked card is served only in beta
