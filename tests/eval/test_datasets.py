"""The eval set format (M05a). Synthetic diseases only."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from eval.retrieval import datasets as ds


def fact(**changes) -> dict:
    base = {
        "id": "fooitis-F01",
        "category": "feature",
        "text": "Fooitis starts with a blue rash.",
        "source": [{"source": "book-a", "section_key": "s1", "page": "12"}],
    }
    return base | changes


def fact_file(**changes) -> dict:
    base = {"version": 1, "disease": "fooitis", "status": "draft", "card_hash": "abc", "facts": [fact()]}
    return base | changes


def context(**changes) -> ds.Truth:
    base = dict(
        card_hash="abc",
        card_ids={"c1", "d1"},
        sections={("book-a", "s1"): ("Book A > Fooitis", 1)},
        page_text={("book-a", "12"): "In fooitis a blue rash appears first. Give foomycin 5 mg/kg every 8 hours."},
    )
    return ds.Truth(**(base | changes))


def problems(data: dict, truth: ds.Truth | None = None) -> str:
    return "\n".join(ds.check_facts(ds.FactFile.model_validate(data), truth or context()))


def test_a_good_file_has_no_problems():
    assert problems(fact_file()) == ""


def test_dose_fact_needs_values():
    with pytest.raises(ValidationError, match="values"):
        ds.Fact.model_validate(fact(category="dose"))
    with pytest.raises(ValidationError, match="values"):
        ds.Fact.model_validate(fact(table=True))


def test_stale_card_hash_stops():
    assert "card changed" in problems(fact_file(card_hash="old"))


def test_unknown_anchor_fails():
    assert "unknown card id c9" in problems(fact_file(facts=[fact(anchors={"card": ["c9"]})]))


def test_unknown_section_fails():
    source = [{"source": "book-a", "section_key": "nope", "page": "12"}]
    assert "unknown section" in problems(fact_file(facts=[fact(source=source)]))


def test_approved_needs_name():
    with pytest.raises(ValidationError, match="approved_by"):
        ds.FactFile.model_validate(fact_file(status="approved"))


def test_value_must_be_on_the_cited_page():
    wrong = fact(category="dose", values=["15 mg/kg"])
    assert "not on the cited page" in problems(fact_file(facts=[wrong]))
    right = fact(category="dose", values=["5mg/kg", "8 hours"])
    assert problems(fact_file(facts=[right])) == ""


def test_copied_sentence_fails():
    page = "one two three four five six seven eight nine ten eleven"
    truth = context(page_text={("book-a", "12"): page})
    assert "copied" in problems(fact_file(facts=[fact(text=page)]), truth)


def test_repeated_fact_id_fails():
    with pytest.raises(ValidationError, match="unique"):
        ds.FactFile.model_validate(fact_file(facts=[fact(), fact()]))


def test_split_is_stable_and_both_appear():
    splits = [ds.split_of(f"v{i}") for i in range(200)]
    assert splits == [ds.split_of(f"v{i}") for i in range(200)]
    assert 0.3 < splits.count("tune") / 200 < 0.5


def test_query_fact_ids_must_exist():
    queries = ds.QueryFile.model_validate(
        {"version": 1, "status": "draft", "queries": [
            {"id": "q1", "disease": "fooitis", "text": "rash?", "lang": "en", "fact_ids": ["fooitis-F99"]}]}
    )  # fmt: skip
    assert "fooitis-F99" in "\n".join(ds.check_queries(queries, {"fooitis": {"fooitis-F01"}}))


def test_vignette_disease_must_be_known():
    vignettes = ds.VignetteFile.model_validate(
        {"version": 1, "status": "draft", "vignettes": [
            {"id": "v1", "expected": "baritis", "lang": "en", "findings": {"complaint": "rash", "positives": []}}]}
    )  # fmt: skip
    assert "baritis" in "\n".join(ds.check_vignettes(vignettes, {"fooitis"}))
