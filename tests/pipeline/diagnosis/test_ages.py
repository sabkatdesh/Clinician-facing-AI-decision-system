"""Claims that say which age they are for are kept from children of another age (R34). Synthetic text only."""

import pytest

from app.pipeline.diagnosis.ages import applies, for_age


@pytest.mark.parametrize(
    ("claim", "fits", "does_not"),
    [
        ("Neonates: signs are vague.", [0], [1, 5]),
        ("Neonatal meningitis: signs are vague.", [0], [5]),
        ("Young infant under 2 months: blue rash.", [1], [2, 5]),
        ("Young infants may present atypically: blue rash.", [1], [5]),
        ("Up to 2 months: blue rash.", [1], [2]),
        ("Under 2 months, severe infection: blue rash.", [1], [5]),
        ("Over 2 months, signs: blue rash.", [2, 40], [1]),
        ("Infants over 2 months: blue rash.", [5], [1]),
        ("From 2 months: blue rash.", [2], [1]),
        ("Older children: blue rash.", [36], [5]),
        ("Ages 2 months to 5 years: blue rash.", [2, 59], [1, 72]),
        ("IMCI sick child (2 months to 5 years): blue rash.", [30], [96]),
        ("Danger signs, age 2 months up to 5 years: blue rash.", [30], [96]),
        ("[2 months-5 years] Blue rash is typical.", [30], [1, 96]),
        ("[Under 3 months] Blue rash is uncommon.", [2], [5]),
        ("[Infants] Blue rash is rare.", [5], [30]),
        ("For a sick child aged 2 months to 5 years, ask about the rash.", [30], [96]),
        ("In a child under 2 months, consider a blue rash.", [1], [5]),
        ("From 12 months up to 5 years, a rate of 40 is fast.", [14], [5, 72]),
        ("In infants under 2 months, a rate of 60 is fast.", [1], [5]),
    ],
)
def test_stated_age_group(claim, fits, does_not):
    assert all(applies(claim, age) for age in fits)
    assert not any(applies(claim, age) for age in does_not)


@pytest.mark.parametrize(
    "claim",
    [
        "Typical age is 5-12 years; rare before 3 years.",
        "Most affected children are 6 months to 3 years old.",
        "Risk is highest below 1 year of age.",
        "Infants and older children: blue rash.",
        "Young infants may show only irritability.",
        "[Vaccinated before 12 months] A milder illness can occur.",
        "Blue rash: seen in most children.",
    ],
)
def test_anything_else_stays(claim):
    assert all(applies(claim, age) for age in (0, 5, 30, 120))


def test_unknown_age_keeps_everything():
    assert applies("Neonates: signs are vague.", None)


def test_card_loses_only_the_other_ages_claims():
    card = {
        "disease": "Fooitis",
        "fields": {
            "clinical_features": {"claims": [{"id": "c1", "text": "Neonates: vague."}, {"id": "c2", "text": "Rash."}]}
        },
        "citations": [],
    }
    out = for_age(card, 5)
    assert [c["id"] for c in out["fields"]["clinical_features"]["claims"]] == ["c2"]
    assert len(card["fields"]["clinical_features"]["claims"]) == 2  # the cached card is not changed


def test_an_older_child_keeps_the_under_fives_danger_signs():
    """Hiding "cannot drink" from an 8-year-old would be worse than showing a claim written for under-fives."""
    rows = [{"id": "c1", "text": "Ages 2 months to 5 years: cannot drink."}, {"id": "c2", "text": "Neonates: blue."}]
    card = {"fields": {"red_flags": {"claims": rows}, "clinical_features": {"claims": rows}}}
    out = for_age(card, 96)
    assert [c["id"] for c in out["fields"]["red_flags"]["claims"]] == ["c1"]
    assert out["fields"]["clinical_features"]["claims"] == []
