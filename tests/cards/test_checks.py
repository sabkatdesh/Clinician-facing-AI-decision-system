import pytest

from app.cards.checks import _values, longest_shared_run, run_all
from tests.cards.conftest import PAGES, claim


def kinds(card, library):
    return {p.kind for p in run_all(card, library).problems}


def test_good_card_has_no_problems(card, library):
    report = run_all(card, library)
    assert report.problems == [] and report.ok


def test_schema_problem_is_reported_not_raised(library):
    assert kinds({"disease": "x"}, library) == {"schema"}


def test_unknown_section_fails(card, library):
    card["definition"]["claims"][0]["cites"][0]["section_key"] = "zz"
    assert "citation" in kinds(card, library)


def test_page_outside_section_fails(card, library):
    card["definition"]["claims"][0]["cites"][0]["page"] = "99"
    assert "citation" in kinds(card, library)


@pytest.mark.parametrize("printed", ["100 mg/kg", "1 mg/kg", "0 mg/kg"])
def test_dose_not_on_cited_page_fails(card, library, printed):
    number = int(printed.split()[0])
    card["doses"][0] |= {"printed": printed, "amount_min": number, "amount_max": number}
    assert "dose" in kinds(card, library)


def test_changed_unit_fails(card, library):
    card["doses"][0] |= {"printed": "10 mcg/kg", "unit": "mcg/kg"}
    assert "dose" in kinds(card, library)


def test_unit_must_match_the_printed_text(card, library):
    card["doses"][0]["unit"] = "g/kg"
    assert "dose" in kinds(card, library)


def test_amount_must_be_in_the_printed_text(card, library):
    card["doses"][0]["amount_max"] = 12
    assert "dose" in kinds(card, library)


def test_wrong_duration_number_fails(card, library):
    card["doses"][0]["duration"] = "15 days"
    assert "dose" in kinds(card, library)


def test_claim_number_not_on_page_fails(card, library):
    card["definition"]["claims"][0]["text"] = "Seen from 1 to 19 years."
    assert "number" in kinds(card, library)


def words(n):
    return " ".join(PAGES["book-a", "12"].split()[-n:])


def test_ten_shared_words_fail(card, library):
    card["definition"]["claims"] = [claim("c1", words(10))]
    assert "copy" in kinds(card, library)


def test_nine_pass(card, library):
    card["definition"]["claims"] = [claim("c1", words(9))]
    assert "copy" not in kinds(card, library)


def test_shared_run_ignores_case_and_punctuation():
    assert longest_shared_run("Fever, AND a rash!", "with fever and a rash today") == 4


def test_preferred_follows_priority(card, library):
    card["conflicts"][0]["preferred"] = "p2"
    assert "conflict" in kinds(card, library)


def test_single_position_fails(card, library):
    del card["conflicts"][0]["positions"][1]
    assert "schema" in kinds(card, library)


def test_fraction_tablet_dose_is_accepted(card, library):
    library.page_text = lambda source, label: PAGES.get((source, label), "") + " Zinc tablet: 1/2 for 5 days."
    card["doses"][0] |= {"printed": "1/2", "amount_min": "1/2", "amount_max": "1/2", "unit": None, "per": None}
    assert "dose" not in kinds(card, library) and "schema" not in kinds(card, library)


def test_wrong_fraction_fails(card, library):
    library.page_text = lambda source, label: PAGES.get((source, label), "") + " Zinc tablet: 1/2 for 5 days."
    card["doses"][0] |= {"printed": "1/2", "amount_min": "1/4", "amount_max": "1/4", "unit": None, "per": None}
    assert "dose" in kinds(card, library)


def test_thousands_printed_with_a_space(card, library):
    library.page_text = lambda source, label: PAGES.get((source, label), "") + " Give 50 000 U/kg."
    card["doses"][0] |= {"printed": "50 000 U/kg", "amount_min": "50 000", "amount_max": "50 000", "unit": "U/kg"}
    assert "dose" not in kinds(card, library) and "schema" not in kinds(card, library)


def test_thousands_wrong_amount_fails(card, library):
    library.page_text = lambda source, label: PAGES.get((source, label), "") + " Give 50 000 U/kg."
    card["doses"][0] |= {"printed": "50 000 U/kg", "amount_min": 5000, "amount_max": 5000, "unit": "U/kg"}
    assert "dose" in kinds(card, library)


def test_trailing_zero_is_the_same_amount(card, library):
    library.page_text = lambda source, label: PAGES.get((source, label), "") + " Diazepam 1.0 ml."
    card["doses"][0] |= {"printed": "1.0 ml", "amount_min": 1.0, "amount_max": "1.0", "unit": "ml", "per": None}
    assert "dose" not in kinds(card, library)


def test_bullet_glyph_inside_a_dose_is_ignored(card, library):
    dose = card["doses"][0]
    number, unit = dose["printed"].split(" ", 1)
    card["doses"][0] |= {"printed": f"{number} X {unit}"}
    assert "dose" not in kinds(card, library)


def test_a_mixed_number_is_one_and_a_half_not_eleven_halves():
    values = _values("1\u00bd tablets")
    assert "1.5" in values and "11" not in values and "5.5" not in values
