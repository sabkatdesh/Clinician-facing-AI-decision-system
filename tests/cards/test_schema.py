import pytest
from pydantic import ValidationError

from app.cards.schema import Card
from tests.cards.conftest import claim


def test_valid_card_passes(card):
    assert Card.model_validate(card).disease == "zorblax-fever"


def test_claim_needs_cite(card):
    card["definition"]["claims"][0]["cites"] = []
    with pytest.raises(ValidationError):
        Card.model_validate(card)


def test_covered_needs_claims(card):
    card["red_flags"] = {"status": "covered", "claims": []}
    with pytest.raises(ValidationError):
        Card.model_validate(card)


def test_not_in_sources_has_no_claims(card):
    card["red_flags"] = {"status": "not_in_sources", "claims": [claim("c9", "Something.")]}
    with pytest.raises(ValidationError):
        Card.model_validate(card)


def test_signed_not_allowed_in_file(card):
    card["status"] = "signed"
    with pytest.raises(ValidationError):
        Card.model_validate(card)


def test_claim_ids_are_unique(card):
    card["conflicts"][0]["positions"][0]["id"] = "c1"
    with pytest.raises(ValidationError):
        Card.model_validate(card)


def test_unknown_key_refused(card):
    card["extra"] = 1
    with pytest.raises(ValidationError):
        Card.model_validate(card)
