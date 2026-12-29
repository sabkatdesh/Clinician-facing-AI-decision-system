"""Which cards the differential reads (M06a). Synthetic cards, fake model."""

import pytest

from app.errors import ConfigError
from app.pipeline.diagnosis import candidates
from tests.pipeline.diagnosis.conftest import CARDS, card

FINDINGS = {
    "age_months": 20, "sex": "M", "complaint": "cough", "vitals": {},
    "items": [{"id": "f1", "text": "blue rash", "status": "present", "origin": "exam"}],
}  # fmt: skip
NONE_FIT = '{"order": []}'


def test_candidates_and_their_cards(make_retriever):
    retrieval, cards = candidates.find(FINDINGS, make_retriever())
    assert retrieval["status"] == "ok" and retrieval["abstentions"] == 0
    assert [c["slug"] for c in retrieval["candidates"]] == ["fooitis", "baritis", "bazosis"]
    assert set(cards) == {"fooitis", "baritis", "bazosis"}
    assert retrieval["coverage"] == ["Baritis", "Bazosis", "Fooitis"]


def test_one_abstention_is_retried(make_retriever):
    retriever = make_retriever(NONE_FIT, '{"order": ["baritis"]}')
    retrieval, _ = candidates.find(FINDINGS, retriever)
    assert retrieval["status"] == "ok" and retrieval["abstentions"] == 1
    assert retrieval["candidates"][0]["slug"] == "baritis" and len(retriever.asked) == 2


def test_abstain_twice(make_retriever):
    retriever = make_retriever(NONE_FIT)
    retrieval, cards = candidates.find(FINDINGS, retriever)
    assert retrieval["status"] == "not_in_kb" and retrieval["candidates"] == []
    assert len(retriever.asked) == 2 and 0 < len(cards) <= 3


def test_no_cards_is_config_error(make_retriever):
    with pytest.raises(ConfigError):
        candidates.find(FINDINGS, make_retriever(cards={}))


def test_claims_for_another_age_are_not_read(make_retriever):
    cards = {**CARDS, "fooitis": card("fooitis", {"clinical_features": [("c1", "Neonates: vague."), ("c2", "cough")]})}
    _, read = candidates.find(FINDINGS, make_retriever(cards=cards))
    assert [c["id"] for c in read["fooitis"]["fields"]["clinical_features"]["claims"]] == ["c2"]
