"""Fusion across search texts and the per-disease score (M05b)."""

from app.cards.registry import Disease
from app.knowledge.fusion import rrf
from app.retrieval.v2 import candidates as c
from app.retrieval.v2.findings import query_texts
from app.retrieval.v2.index import index_rows
from app.retrieval.v2.models import Findings
from tests.knowledge.fake_embedder import FakeEmbedder


def test_weighted_rrf():
    assert [i for i, _ in rrf([["a", "b"], ["b", "a"]], weights=[1, 3])] == ["b", "a"]
    assert [i for i, _ in rrf([["a"], ["b"]])] == ["a", "b"]


def test_query_texts_leave_out_negatives():
    f = Findings(complaint="cough", age_months=8, positives=["fast breathing"], negatives=["no rash"])
    texts = query_texts(f)
    assert texts == ["infant. cough. fast breathing", "infant: fast breathing"]


def test_disease_takes_one_rank_per_search():
    rows = {n: {"slug": "long" if n < 6 else "short", "text": str(n)} for n in range(8)}
    rankings = [([6, 0, 1, 2, 3, 4, 5], 1.0), ([7, 0], 1.0)]
    found = c.score_diseases(rows, rankings, k=2)
    assert [x.slug for x in found] == ["short", "long"]  # six matching rows count once per search
    assert len(found[1].matched) == 3


def test_search_fuses_vector_and_word_rankings():
    class Store:
        def card_index_search(self, text, vector, *, embedding_model, beta):
            return [{"id": 1, "slug": "fooitis", "text": "a"}], [{"id": 2, "slug": "baritis", "text": "b"}]

    found = c.search_candidates(Findings(complaint="x"), Store(), FakeEmbedder(), weights=(1, 2))
    assert [x.slug for x in found] == ["baritis", "fooitis"]
    assert c.search_candidates(Findings(), Store(), FakeEmbedder()) == []


def test_index_rows_hold_names_and_diagnostic_claims_only():
    card = {"fields": {
        "definition": {"claims": [{"id": "c1", "text": "a fever"}]},
        "first_line_management": {"claims": [{"id": "c2", "text": "give x"}]},
    }}  # fmt: skip
    disease = Disease(slug="fooitis", name="Fooitis", synonyms=["foo"], group="g", batch=1)
    rows = index_rows(card, disease)
    assert [(r["field"], r["item_id"]) for r in rows] == [("names", "names"), ("definition", "c1")]
    assert rows[1]["text"] == "Fooitis: a fever"
