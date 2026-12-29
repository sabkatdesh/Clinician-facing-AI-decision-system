"""The budget drops whole items, lowest rank first, and the first card stays (M05b)."""

from app.retrieval.v2.context import assemble
from app.retrieval.v2.models import ContextItem


def item(name, tokens, kind="card"):
    return ContextItem(kind, name, name, "dose 5 mg/kg " * 3, tokens)


def test_dose_lines_never_cut():
    cards, sections = [item("a", 80), item("b", 80)], [item("s", 30, "section")]
    kept, dropped = assemble(cards, sections, budget_tokens=100)
    assert [i.slug for i in kept] == ["a"] and {i.slug for i in dropped} == {"b", "s"}
    assert kept[0].text == cards[0].text
    assert [i.slug for i in assemble(cards, [], budget_tokens=10)[0]] == ["a"]
