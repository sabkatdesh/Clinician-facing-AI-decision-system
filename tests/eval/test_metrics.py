"""Retrieval metrics (M05a). Synthetic items only."""

from __future__ import annotations

import pytest

from eval.retrieval import metrics as m
from eval.retrieval.datasets import Fact


def fact(**changes) -> Fact:
    base = {
        "id": "fooitis-F01",
        "category": "management",
        "text": "Treat fooitis with foomycin.",
        "source": [{"source": "book-a", "section_key": "s1", "page": "12"}],
    }
    return Fact.model_validate(base | changes)


def card(units: dict[str, str], slug: str = "fooitis", tokens: int = 100) -> m.Item:
    return m.Item(kind="card", slug=slug, tokens=tokens, units=units, text="\n".join(units.values()))


def section(ref: tuple, text: str = "", tokens: int = 100, licensed: bool = False) -> m.Item:
    return m.Item(kind="section", slug=None, tokens=tokens, sections={ref}, text=text, licensed=licensed)


REF = ("book-a", "Book A > Fooitis", 1)


def test_recall_at_k():
    cases = [({"a"}, ["a", "b"]), ({"b"}, ["a", "c", "b"]), ({"z"}, ["a"])]
    assert m.recall_at_k(cases, 1) == (1, 3)
    assert m.recall_at_k(cases, 3) == (2, 3)
    assert m.mrr(cases) == pytest.approx((1 + 1 / 3 + 0) / 3)


def test_fidelity():
    facts = [fact(anchors={"card": ["c1"]}), fact(id="fooitis-F02", anchors={"card": ["c2"]}), fact(id="fooitis-F03")]
    items = [card({"c1": "give foomycin"})]
    found, total = m.card_fidelity(facts, {}, items, "fooitis")
    assert (found, total) == (1, 2)


def test_card_anchor_of_another_disease_does_not_count():
    one = fact(anchors={"card": ["c1"]})
    assert not m.present(one, (), [card({"c1": "give foomycin"}, slug="baritis")], "fooitis")


def test_section_anchor_counts():
    assert m.present(fact(), (REF,), [section(REF, "any words")], "fooitis")


def test_dose_value_missing_is_miss():
    dose = fact(category="dose", values=["5 mg/kg"], anchors={"card": ["d1"]})
    assert m.present(dose, (), [card({"d1": "foomycin 5mg/kg 8 hourly"})], "fooitis")
    assert not m.present(dose, (), [card({"d1": "foomycin 15 mg/kg", "c1": "5 mg/kg elsewhere"})], "fooitis")
    assert not m.present(dose, (REF,), [section(REF, "foomycin 2.5 mg/kg")], "fooitis")


@pytest.mark.parametrize(
    "text,value,expected",
    [
        ("give 50,000 units", "50000 units", True),
        ("give 1.5 mg", "5 mg", False),
        ("7.5–10 mg/kg", "7.5-10 mg/kg", True),
        ("for 10 days", "1", False),
    ],
)
def test_contains_value(text, value, expected):
    assert m.contains_value(text, value) is expected


def test_noise_ratio():
    other = ("book-a", "Book A > Baritis", 1)
    items = [card({"c1": "x"}, tokens=300), section(REF, tokens=100), section(other, tokens=100)]
    assert m.noise(items, "fooitis", {REF}) == (100, 500)
    assert m.noise([i for i in items if i.kind == "section"], "fooitis", {REF}) == (100, 200)


def test_unlicensed_counted():
    items = [section(REF), section(REF, licensed=True), card({"c1": "x"})]
    assert m.unlicensed(items) == 1


def test_wilson_ci():
    low, high = m.wilson(95, 100)
    assert 0.88 < low < 0.95 < high < 0.99
    assert m.wilson(0, 0) == (0.0, 1.0)
    assert m.wilson(10, 10)[1] == 1.0


def test_percentile():
    assert m.percentile([1, 2, 3, 4], 50) == 2.5
    assert m.percentile([], 95) is None


def test_numbers_present_ignores_wording_but_not_numbers():
    assert m.contains_numbers("fever of 39 °C or higher", "≥ 39 °C")
    assert m.contains_numbers("weight 5 to under 10 kg", "5 - <10 kg")
    assert not m.contains_numbers("fever of 38 °C or higher", "≥ 39 °C")
    assert not m.contains_numbers("139 mg", "39 mg")
    assert not m.contains_numbers("one year", "one year")  # nothing numeric to go by
