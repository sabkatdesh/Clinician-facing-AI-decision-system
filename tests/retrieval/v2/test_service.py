"""The two retrieval answers and the shape rag_node gets (M05b)."""

from app.cards.registry import Disease
from app.retrieval.v2.adapter import rag_results_for
from app.retrieval.v2.index import build_index
from app.retrieval.v2.models import Findings
from app.retrieval.v2.service import NOT_IN_KB, Retriever
from tests.knowledge.fake_embedder import FakeEmbedder

CARD = {"disease": "Fooitis", "label": "For testing.",
        "fields": {"definition": {"claims": [{"id": "c1", "text": "blue rash"}]}}, "citations": []}  # fmt: skip
REGISTRY = [Disease(slug="fooitis", name="Fooitis", group="g", batch=1)]


class Store:
    def __init__(self):
        self.indexed = {}

    def served_card(self, slug, beta=False):
        return CARD if slug == "fooitis" else None

    def card_index_search(self, text, vector, *, embedding_model, beta):
        return [{"id": 1, "slug": "fooitis", "text": "Fooitis: blue rash"}], []

    def section_search(self, *args, **kwargs):
        return []

    def current_cards(self, beta):
        return [{"card_id": 1, "disease_id": 2, "slug": "fooitis"}]

    def index_keys(self, card_id):
        return self.indexed.get(card_id, set())

    def replace_card_index(self, card_id, disease_id, rows):
        self.indexed[card_id] = {(r["field"], r["item_id"], r["content_hash"], r["embedding_model"]) for r in rows}


def retriever(reply='{"order": ["fooitis"]}'):
    return Retriever(Store(), FakeEmbedder(), lambda s, p: reply, REGISTRY)


def test_candidates_and_abstention():
    found = retriever().candidates_for(Findings(complaint="rash"))
    assert [c.name for c in found.candidates] == ["Fooitis"] and found.abstain is None
    assert found.hybrid_order == ["fooitis"]
    assert retriever('{"order": []}').candidates_for(Findings(complaint="rash")).abstain == NOT_IN_KB


def test_context_abstains_without_card_or_licensed_section():
    assert retriever().context_for("baritis", "q").abstain == NOT_IN_KB
    assert retriever().context_for("fooitis", "q").items[0].kind == "card"


def test_adapter_keeps_todays_keys():
    out = rag_results_for(["Fooitis", "Unknown", "Fooitis"], "rash", retriever())
    assert set(out) == {"primary_results", "alt1_results", "alt2_results"}
    assert out["alt1_results"] == [] and "blue rash" in out["primary_results"][0]["content"]


def test_index_is_not_embedded_twice():
    store, embedder = Store(), FakeEmbedder()
    assert build_index(store, embedder, REGISTRY, beta=True)["rows"] == 2
    assert build_index(store, embedder, REGISTRY, beta=True)["unchanged"] == 1


def test_card_index_uses_its_own_embedder():
    store, seen = Store(), []
    store.card_index_search = lambda text, vector, *, embedding_model, beta: (seen.append(embedding_model), ([], []))[1]
    cards, sections = FakeEmbedder(), FakeEmbedder()
    cards.model_id = "card-model"
    Retriever(store, sections, lambda s, p: "", REGISTRY, index_embedder=cards).candidates_for(Findings(complaint="x"))
    assert seen and set(seen) == {"card-model"}


def test_index_rows_are_embedded_as_documents():
    embedder = FakeEmbedder()
    embedder.embed_query = lambda text: (_ for _ in ()).throw(AssertionError("a claim is not a query"))
    embedder.embed_documents = lambda texts: [[1.0, 0.0] for _ in texts]
    assert build_index(Store(), embedder, REGISTRY, beta=True)["rows"] == 2
