"""Card rendering and the name of a diagnosis (M05b)."""

from app.cards.registry import Disease
from app.retrieval.v2.cards import render, resolve_disease

CARD = {
    "disease": "Fooitis",
    "label": "For testing.",
    "fields": {
        "definition": {"claims": [{"id": "c1", "text": "a fever with a blue rash"}]},
        "first_line_management": {"claims": [{"id": "c2", "text": "give foomycin"}]},
        "doses": {"items": [{"id": "d1", "drug": "foomycin", "indication": "fooitis", "printed": "5 mg/kg",
                             "frequency": "8 hourly", "limits": "not under 2 months"}]},
        "conflicts": {"items": [{"topic": "days", "preferred": "c3",
                                 "positions": [{"id": "c3", "text": "5 days"}, {"id": "c4", "text": "7 days"}]}]},
    },
    "citations": [{"claim_id": "c1", "source": "Book A", "page": "4"}],
}  # fmt: skip


def test_render_cites_pages_and_keeps_every_dose_part():
    item = render("fooitis", CARD, "diagnosis")
    assert set(item.units) == {"c1", "d1", "c3", "c4"}
    assert "(source: Book A p.4)" in item.units["c1"]
    for part in ("5 mg/kg", "8 hourly", "not under 2 months"):
        assert part in item.units["d1"]
    assert "(preferred)" in item.units["c3"] and "For testing." in item.text
    assert "c2" in render("fooitis", CARD, "all").units


def disease(slug, name, synonyms=()):
    return Disease(slug=slug, name=name, synonyms=list(synonyms), group="g", batch=1)


def test_resolve_disease_takes_the_longest_name():
    registry = [disease("sepsis", "Sepsis"), disease("neonatal-sepsis", "Neonatal sepsis"), disease("m", "Measles")]
    assert resolve_disease("Neonatal Sepsis (early onset)", registry) == "neonatal-sepsis"
    assert resolve_disease("measles", registry) == "m"
    assert resolve_disease("Lupus", registry) is None
    assert resolve_disease("croup and mumps", [disease("a", "Croup"), disease("b", "Mumps")]) is None
