"""Synthetic cards and a fake retrieval store for the diagnosis tests. No real disease, no real patient."""

import pytest

from app.cards.registry import Disease
from app.retrieval.v2.service import Retriever
from tests.knowledge.fake_embedder import FakeEmbedder

NAMES = {"fooitis": "Fooitis", "baritis": "Baritis", "bazosis": "Bazosis"}
REGISTRY = [Disease(slug=s, name=n, group="g", batch=1) for s, n in NAMES.items()]


def card(slug, claims, *, doses=()):
    fields = {}
    citations = []
    for field, rows in claims.items():
        fields[field] = {"status": "covered", "claims": [{"id": i, "text": t} for i, t in rows]}
        citations += [
            {"field": field, "claim_id": i, "source": "Synthetic Guide", "section": "S", "page": "12",
             "table_number": None, "figure_number": None}
            for i, _ in rows
        ]  # fmt: skip
    fields["doses"] = {"items": list(doses)}
    return {"disease": NAMES[slug], "version": 1, "status": "ai_checked", "label": "For testing.",
            "fields": fields, "citations": citations}  # fmt: skip


DOSE = {"id": "d1", "drug": "synthomycin", "indication": "Fooitis", "printed": "7 mg/kg"}
CARDS = {
    "fooitis": card(
        "fooitis",
        {
            "clinical_features": [("c1", "blue rash"), ("c2", "cough")],
            "red_flags": [("c3", "not able to drink")],
            "differentials": [("c4", "Barrel fever is a mimic")],
        },
        doses=[DOSE],
    ),
    "baritis": card(
        "baritis", {"diagnostic_criteria": [("c1", "green spots")], "clinical_features": [("c2", "cough")]}
    ),
    "bazosis": card("bazosis", {"clinical_features": [("c1", "purple nails")]}),
}


class Store:
    """The card index returns every served card, best first as given."""

    def __init__(self, cards=CARDS):
        self.cards = dict(cards)

    def served_card(self, slug, beta=False):
        return self.cards.get(slug) if beta else None

    def current_cards(self, beta=False):
        return [{"slug": s} for s in self.cards] if beta else []

    def card_index_search(self, text, vector, *, embedding_model, beta):
        rows = [{"id": n, "slug": s, "text": f"{NAMES[s]}: claim"} for n, s in enumerate(self.cards, 1)]
        return rows if beta else [], []


@pytest.fixture
def make_retriever():
    def make(*replies, cards=CARDS):
        answers = list(replies) or ['{"order": ["fooitis", "baritis", "bazosis"]}']
        asked = []

        def complete(system, text):
            asked.append(text)
            return answers[min(len(asked), len(answers)) - 1]

        retriever = Retriever(Store(cards), FakeEmbedder(), complete, REGISTRY, beta=True)
        retriever.asked = asked
        return retriever

    return make
