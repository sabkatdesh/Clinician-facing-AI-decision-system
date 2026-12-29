"""Section fallback: whole or nothing, and no unlicensed text for a product (M05b)."""

from app.retrieval.v2.fallback import section_fallback
from tests.knowledge.fake_embedder import FakeEmbedder


def row(i, text, licensed=True, parent=None):
    return {
        "id": i, "parent_id": parent, "title": f"t{i}", "path": f"P > t{i}", "ordinal": i, "text": text,
        "page_start": 1, "page_end": 1, "source": "a", "source_title": "Book A", "licensed": licensed,
    }  # fmt: skip


class Store:
    def __init__(self, rows):
        self.rows, self.asked = rows, None

    def section_search(self, text, vector, *, embedding_model, slug, licensed_only):
        self.asked = licensed_only
        return [2]

    def section_subtree(self, section_id):
        return self.rows


def find(store, **kwargs):
    return section_fallback("q", "fooitis", store, FakeEmbedder(), **kwargs)


def test_parent_whole_or_section():
    store = Store([row(1, "a" * 400), row(2, "b" * 40, parent=1)])
    (whole,) = find(store, budget=1000)
    assert {r[2] for r in whole.sections} == {1, 2}
    (alone,) = find(store, budget=50)
    assert {r[2] for r in alone.sections} == {2}


def test_never_cut():
    assert find(Store([row(2, "b" * 4000)]), budget=100) == []


def test_product_audience_empty_without_licence():
    store = Store([row(2, "text", licensed=False)])
    assert find(store) == [] and store.asked is True
    (item,) = find(store, audience="internal")
    assert store.asked is False and not item.licensed
