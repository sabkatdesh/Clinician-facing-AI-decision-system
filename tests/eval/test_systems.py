"""The systems under test (M05a). No network: a fake store and embedder."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from eval.retrieval import systems as s

MAIN = "postgresql://postgres.futzvzrxmupbnpkymfbf:pw@pooler.example:6543/postgres"
DEV = "postgresql://postgres.devref:pw@pooler.example:6543/postgres"


def test_main_url_refused():
    assert s.dev_db_url({"DEV_SUPABASE_DB_URL": DEV, "SUPABASE_DB_URL": MAIN}) == DEV
    for values in (
        {"DEV_SUPABASE_DB_URL": MAIN},
        {"DEV_SUPABASE_DB_URL": DEV, "SUPABASE_DB_URL": DEV},
        {},
    ):
        with pytest.raises(s.UnsafeDatabase):
            s.dev_db_url(values)


class FakeStore:
    def hybrid_search(self, query, embedding, *, embedding_model, limit=15, candidates=50):
        return [SimpleNamespace(section_id=i, text=f"text {i}", contextual_header="h") for i in ("s2", "s1", "s9")]

    def section_refs(self, ids):
        return {
            "s1": {"source": "book-a", "path": "A", "ordinal": 1, "licensed": False},
            "s2": {"source": "book-a", "path": "B", "ordinal": 1, "licensed": True},
            "s9": {"source": "book-a", "path": "C", "ordinal": 1, "licensed": False},
        }

    def cited_section_diseases(self):
        return {"s1": ["fooitis"], "s2": ["baritis"]}


class FakeEmbedder:
    model_id = "fake"

    def embed_query(self, text):
        return [0.0]


def test_baseline_ranks_diseases_by_first_hit_and_marks_licence():
    system = s.Baseline(FakeStore(), FakeEmbedder())
    found = system.run("rash and fever")
    assert found.ranked == ["baritis", "fooitis"]
    assert [item.licensed for item in found.items] == [True, False, False]
    assert found.items[0].sections == {("book-a", "B", 1)}
    assert found.items[0].tokens > 0


class FakeRetriever:
    registry = []

    def candidates_for(self, findings, k=8):
        return SimpleNamespace(
            candidates=[SimpleNamespace(slug="fooitis")],
            hybrid_order=["baritis", "fooitis"],
            abstain=None,
            timings_ms={"rerank": 3.0},
        )

    def context_for(self, slug, query, *, purpose="all", audience="product"):
        piece = SimpleNamespace(
            kind="card", slug=slug, tokens=5, text="card", units=["a"], sections=set(), licensed=True
        )
        return SimpleNamespace(items=[piece], abstain=None, timings_ms={"cards": 1.0})


def test_v2_maps_retriever_answers():
    system = s.V2(FakeRetriever(), "internal")
    findings = SimpleNamespace(complaint="fever", age_months=12, sex=None, positives=[], negatives=[], vitals={})
    found = system.candidates(findings)
    assert system.name == "v2-internal"
    assert (found.ranked, found.before_rerank, found.abstained) == (["fooitis"], ["baritis", "fooitis"], False)
    context = system.context("fooitis", "what dose?")
    assert [(i.kind, i.slug, i.units) for i in context.items] == [("card", "fooitis", ["a"])]
    assert system.shipped("unknown disease").abstained


def test_disease_sections_cited_first_then_pack_reason():
    from app.retrieval.v2.index import disease_section_rows

    cited = [{"source": "book-a", "path": "A", "ordinal": 1}]
    picks = [("book-a", "A", 1, "heading"), ("book-a", "B", 1, "text"), ("book-a", "C", 1, "heading")]
    assert disease_section_rows(cited, picks) == [
        ("book-a", "A", 1, "citation"),
        ("book-a", "B", 1, "mention"),
        ("book-a", "C", 1, "heading"),
    ]
