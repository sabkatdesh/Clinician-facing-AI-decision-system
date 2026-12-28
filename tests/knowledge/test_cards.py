"""Serving rules of the cards (ADR 0016), on the dev database. Synthetic text only."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.integration


def _card(store, text="The striped rash starts on the knees.", status="ai_checked"):
    section = {"source": "synthetic-cards", "path": "1", "ordinal": 0}
    store.upsert_diseases([{"slug": "zebra-fever", "name": "zebra fever (card test)", "group": "test", "batch": 0}])
    return store.save_card(
        "zebra-fever",
        {"format_version": "1", "content_hash": text, "status": status},
        [{"field": "definition", "value": {"claims": [{"id": "c1", "text": text}]}, "conflict_flag": False,
          "citations": [{**section, "claim_id": "c1", "page_label": "1", "table": None, "figure": None}]}],
        report={"problems": []},
    )  # fmt: skip


@pytest.fixture(autouse=True)
def section(store):
    source = store.insert("sources", {"slug": "synthetic-cards", "title": "Synthetic", "license": "own", "priority": 1})
    document = store.insert("documents", {"source_id": source, "file_name": "c.pdf", "content_hash": "cards"})
    store.insert(
        "sections",
        {"document_id": document, "path": "1", "title": "Synthetic", "level": 0, "ordinal": 0, "content_hash": "h"},
    )


def test_ai_checked_hidden_by_default(store):
    _card(store)
    assert store.served_card("zebra-fever") is None


def test_beta_has_label(store):
    _card(store)
    served = store.served_card("zebra-fever", beta=True)
    assert served["status"] == "ai_checked"
    assert "Made with AI" in served["label"] and "not read by a doctor" in served["label"]
    assert served["fields"]["definition"]["claims"][0]["id"] == "c1"
    assert served["citations"][0]["source"] == "Synthetic"


def test_ai_cannot_sign(store, dev_conn):
    import psycopg

    card = _card(store)
    with pytest.raises(psycopg.errors.CheckViolation), dev_conn.transaction():
        store.insert(
            "card_reviews",
            {"card_id": card, "version": 1, "reviewer": "ai", "reviewer_kind": "ai", "decision": "approved",
             "signed_at": "2026-12-28"},
        )  # fmt: skip
    with pytest.raises(psycopg.errors.CheckViolation), dev_conn.transaction():
        store.update("cards", card, {"status": "signed"})


def test_only_current_version(store):
    first = _card(store, "Old synthetic claim.")
    assert _card(store, "Old synthetic claim.") == first
    second = _card(store, "New synthetic claim.")
    assert store.served_card("zebra-fever", beta=True)["version"] == 2
    store.sign_card(second, "Dr Synthetic", "read")
    served = store.served_card("zebra-fever")
    assert (served["status"], served["version"]) == ("signed", 2)
    with pytest.raises(ValueError):
        store.sign_card(first, "Dr Synthetic", "old version")


def test_only_checked_cards_are_saved(store):
    with pytest.raises(ValueError):
        _card(store, status="signed")
