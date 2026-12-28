"""An invented disease and two invented books. Nothing here comes from a real source (ADR 0008)."""

import copy

import pytest

from app.cards.checks import SectionRef

PAGES = {
    ("book-a", "12"): "Zorblax fever is an invented infection of children aged 1 to 9 years. It begins with fever "
    "and a blue rash on the palms of both hands in nearly every affected child.",
    ("book-a", "13"): "Give testocillin 10 mg/kg by mouth every 12 hours for 5 days. Do not give it below 2 years.",
    ("guide-b", "4"): "Give testocillin by mouth every 12 hours for 7 days.",
}


class FakeLibrary:
    priorities = {"guide-b": 10, "book-a": 50}
    sections = {
        ("book-a", "a1"): SectionRef(labels=frozenset({"12", "13"})),
        ("guide-b", "b1"): SectionRef(labels=frozenset({"4"})),
    }

    def priority(self, source):
        return self.priorities.get(source)

    def section(self, source, key):
        return self.sections.get((source, key))

    def page_text(self, source, label):
        return PAGES.get((source, label), "")


def cite(source="book-a", page="12", key=None):
    return {"source": source, "section_key": key or ("a1" if source == "book-a" else "b1"), "page": page}


def claim(id, text, *cites):
    return {"id": id, "text": text, "cites": list(cites) or [cite()]}


FIELDS = (
    "definition diagnostic_criteria clinical_features required_exams investigations differentials "
    "first_line_management escalation red_flags contraindications complications follow_up"
).split()


def make_card():
    card = {name: {"status": "not_in_sources", "claims": []} for name in FIELDS}
    card |= {
        "disease": "zorblax-fever",
        "format_version": "1",
        "status": "draft",
        "conflicts": [],
        "doses": [],
        "doctor_questions": [],
    }
    card["definition"] = {"status": "covered", "claims": [claim("c1", "An infection seen from 1 to 9 years of age.")]}
    card["doses"] = [
        {
            "id": "d1",
            "drug": "testocillin",
            "indication": "zorblax fever",
            "route": "oral",
            "printed": "10 mg/kg",
            "amount_min": 10,
            "amount_max": 10,
            "unit": "mg/kg",
            "per": "kg/dose",
            "frequency": "every 12 hours",
            "duration": "5 days",
            "max_dose": None,
            "limits": "not below 2 years",
            "cites": [cite(page="13")],
        }
    ]
    card["conflicts"] = [
        {
            "topic": "duration",
            "preferred": "p1",
            "positions": [
                claim("p1", "Treat for 7 days.", cite("guide-b", "4")),
                claim("p2", "Treat for 5 days.", cite(page="13")),
            ],
        }
    ]
    return card


@pytest.fixture
def library():
    return FakeLibrary()


@pytest.fixture
def card():
    return copy.deepcopy(make_card())
