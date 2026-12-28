"""Card -> database rows. Synthetic card only."""

from types import SimpleNamespace

from app.cards.load import card_rows, section_places
from app.cards.schema import FIELD_NAMES, Card

CITE = {"source": "synthetic", "section_key": "k1", "page": "7", "table": "1.1"}


def _card(text="Stripes."):
    empty = {"status": "not_in_sources"}
    fields = {name: empty for name in FIELD_NAMES}
    fields["definition"] = {"status": "covered", "claims": [{"id": "c1", "text": text, "cites": [CITE]}]}
    return Card.model_validate({"disease": "zebra fever", **fields, "doctor_questions": ["Why?"]})


def test_rows_name_sections_by_path_and_ordinal():
    source = SimpleNamespace(sections=[SimpleNamespace(key="k1", path="A > B", occurrence=1)])
    row, fields = card_rows(_card(), section_places({"synthetic": source}), {("synthetic", "table", "1.1")})
    by_name = {f["field"]: f for f in fields}
    assert set(by_name) == {*FIELD_NAMES, "doses", "conflicts", "doctor_questions"}
    cite = by_name["definition"]["citations"][0]
    assert (cite["path"], cite["ordinal"], cite["claim_id"], cite["page_label"], cite["table"]) == (
        "A > B", 1, "c1", "7", "1.1",
    )  # fmt: skip
    assert row["status"] == "ai_checked"
    assert (
        row["content_hash"] != card_rows(_card("Spots."), {("synthetic", "k1"): ("A > B", 1)}, set())[0]["content_hash"]
    )
    unparsed = card_rows(_card(), {("synthetic", "k1"): ("A > B", 1)}, set())[1]
    assert unparsed[0]["citations"][0]["table"] is None
