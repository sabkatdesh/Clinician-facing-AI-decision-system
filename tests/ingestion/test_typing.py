import json

import pytest

from app.ingestion.models import Section
from app.ingestion.profile import SECTION_TYPES, Disease, load_profile
from app.ingestion.typing import SectionLabel, label_sections, type_by_llm, type_by_rule

NELSON = load_profile("nelson-essentials")


def section(key, title, level, parent=None, text="secret words", path=None):
    return Section(key, parent, path or title, title, level, 0, 0, 1, 1, "1", "1", text, [], "h")


@pytest.mark.parametrize(
    ("title", "types"),
    [
        ("Etiology and Epidemiology", ["etiology", "epidemiology"]),
        ("CLINICAL MANIFESTATIONS", ["clinical_features"]),
        ("Laboratory and Imaging Studies", ["investigation"]),
        ("Differential Diagnosis", ["differential"]),
        ("Diagnosis", ["diagnosis"]),
        ("Complications and Prognosis", ["complications", "prognosis"]),
        ("Prevention and Treatment", ["prevention", "treatment"]),
        ("Treatment of Shock", []),  # not a whole known term: the model decides
        ("Croup and Treatment", []),
    ],
)
def test_compound_heading(title, types):
    assert type_by_rule(title, NELSON.section_types) == types


def test_only_headings_sent():
    asked = []

    def converse(model, system, text, max_tokens=0):
        asked.append(text)
        return json.dumps({"1": "treatment"})

    labels = label_sections([section("a", "Tea Therapy", 3)], NELSON, "m", converse)
    assert labels["a"] == SectionLabel("treatment", [], "llm", None)
    assert "Tea Therapy" in asked[0] and "secret words" not in asked[0]


def test_invalid_label():
    paths = ["A", "B", "C"]
    replies = iter(['{"1": "cure", "2": "treatment"}'])
    assert type_by_llm(paths, "m", lambda *a, **k: next(replies)) == {"A": "other", "B": "treatment", "C": "other"}
    assert set(type_by_llm(paths, "m", lambda *a, **k: "no idea").values()) == {"other"}


def test_model_may_not_say_definition():
    assert type_by_llm(["Monosomies"], "m", lambda *a, **k: '{"1": "definition"}') == {"Monosomies": "other"}


def test_batches_are_saved(tmp_path):
    from app.ingestion.artifacts import ArtifactStore

    store, calls = ArtifactStore(tmp_path), []

    def converse(*args, **kwargs):
        calls.append(1)
        return '{"1": "treatment", "2": "treatment"}'

    paths = ["A", "B", "C"]
    first = type_by_llm(paths, "m", converse, store=store, size=2)
    assert type_by_llm(paths, "m", converse, store=store, size=2) == first
    assert len(calls) == 2


BOOK = [
    section("part", "Section 9 Beverages", 1),
    section("ch", "Chapter 97 Zebra Fever", 2, "part"),
    section("et", "Etiology", 3, "ch"),
    section("tx", "Treatment", 3, "ch"),
    section("sub", "Fluids", 4, "tx"),
    section("gen", "Overview of Tea", 2, "part"),
    section("tx2", "Treatment", 3, "gen"),
]


def test_candidate_inherited():
    labels = label_sections(BOOK, NELSON, "m", lambda *a, **k: "{}")
    assert labels["ch"].disease_candidate == labels["sub"].disease_candidate == "Zebra Fever"
    assert labels["part"].disease_candidate is None
    assert labels["gen"].disease_candidate is labels["tx2"].disease_candidate is None  # one typed child is not enough
    assert labels["sub"] == SectionLabel("treatment", [], "inherited", "Zebra Fever")
    assert (labels["ch"].type, labels["ch"].source) == ("other", "none")


def test_generic_title_is_no_disease():
    rules = NELSON.model_copy(update={"disease": Disease(generic_titles=["(?i)zebra fever"], strip=r"^Chapter \d+\s*")})
    labels = label_sections(BOOK, rules, "m", lambda *a, **k: "{}")
    assert labels["ch"].disease_candidate is None


def test_types_match_the_database():
    from pathlib import Path

    ddl = Path("db/migrations/0001_knowledge.up.sql").read_text(encoding="utf-8")
    listed = ddl[ddl.index("section_type in (") : ddl.index("'other')")] + "'other'"
    assert {x.strip(" '\n") for x in listed.split("(")[1].split(",")} == set(SECTION_TYPES)


def test_disease_listed_under_a_differential_is_its_own_candidate():
    """Its treatment must never be filed under the parent disease."""
    nested = [
        section("ch", "Chapter 9 Tea Disorders", 2),
        section("e", "Etiology", 3, "ch"),
        section("dd", "Differential Diagnosis", 3, "ch"),
        section("d", "Amber Fever", 4, "dd"),
        section("d1", "Etiology", 5, "d"),
        section("d2", "Treatment", 5, "d"),
        section("t", "Treatment", 3, "ch"),
    ]
    labels = label_sections(nested, NELSON, "m", lambda *a, **k: "{}")
    assert (labels["d"].type, labels["d"].source) == ("differential", "inherited")
    assert {k: labels[k].disease_candidate for k in ("d", "d2", "dd", "t")} == {
        "d": "Amber Fever", "d2": "Amber Fever", "dd": "Tea Disorders", "t": "Tea Disorders",
    }  # fmt: skip
