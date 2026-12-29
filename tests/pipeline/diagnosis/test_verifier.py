"""Code decides which claims are shown (M06a). Synthetic."""

from app.pipeline.diagnosis import verifier
from tests.pipeline.diagnosis.conftest import CARDS

FINDINGS = {
    "items": [
        {"id": "f1", "text": "blue rash", "status": "present", "origin": "exam"},
        {"id": "f2", "text": "cough", "status": "absent", "origin": "exam"},
        {"id": "f3", "text": "Temperature 39 C", "status": "value", "origin": "vital"},
    ]
}
RETRIEVAL = {
    "status": "ok", "closest": [], "coverage": ["Baritis", "Fooitis"],
    "candidates": [{"slug": "fooitis", "name": "Fooitis"}, {"slug": "baritis", "name": "Baritis"}],
}  # fmt: skip


def link(finding, claim, relation="supports"):
    return {"finding_id": finding, "claim_id": claim, "relation": relation}


def run(*ranked, replies=None, retrieval=RETRIEVAL, cards=CARDS):
    replies = replies or [{"ranked": list(ranked), "outside_kb": [], "none_fits": False}]
    checked = [verifier.verify(r, cards, FINDINGS) for r in replies]
    return verifier.merge(checked, replies, FINDINGS, cards, retrieval)


def disease(slug, *links, missing=()):
    return {"slug": slug, "links": list(links), "missing": list(missing)}


def test_supported_claim_carries_text_and_source():
    out = run(disease("fooitis", link("f1", "c1")))
    support = out["ranked"][0]["supports"][0]
    assert (support["finding"], support["claim"]) == ("blue rash", "blue rash")
    assert support["sources"] == ["Synthetic Guide p.12"]
    assert out["ranked"][0]["supported"] and out["dropped"] == {}


def test_unknown_claim_dropped():
    out = run(disease("fooitis", link("f1", "c99"), link("f9", "c1"), link("f1", "c1"), link("f1", "c1")))
    assert len(out["ranked"][0]["supports"]) == 1
    assert out["dropped"] == {"unknown_claim": 1, "unknown_finding": 1}


def test_claim_of_other_card_dropped():
    out = run(disease("bazosis", link("f1", "c2")), disease("nope", link("f1", "c1")))
    assert out["dropped"] == {"unknown_claim": 1, "not_a_candidate": 1}
    assert [d["slug"] for d in out["ranked"]] == ["bazosis"]


def test_differential_claims_are_not_evidence():
    assert run(disease("fooitis", link("f1", "c4")))["dropped"] == {"wrong_field": 1}


def test_uncited_claim_dropped():
    cards = {**CARDS, "fooitis": {**CARDS["fooitis"], "citations": []}}
    assert run(disease("fooitis", link("f1", "c1")), cards=cards)["dropped"] == {"uncited_claim": 1}


def test_absent_finding_cannot_support():
    out = run(disease("fooitis", link("f2", "c2"), link("f2", "c2", "against"), link("f3", "c1")))
    assert out["dropped"] == {"finding_not_usable": 1}
    assert [x["finding_id"] for x in out["ranked"][0]["against"]] == ["f2"]
    assert [x["finding_id"] for x in out["ranked"][0]["supports"]] == ["f3"]


def test_unsupported_disease_kept():
    out = run(disease("fooitis", link("f1", "c99")), disease("baritis", link("f3", "c2")))
    assert [(d["slug"], d["supported"]) for d in out["ranked"]] == [("fooitis", False), ("baritis", True)]


def test_merge_across_samples():
    replies = [
        {"ranked": [disease("baritis", link("f1", "c2")), disease("fooitis", link("f1", "c1"))], "none_fits": False},
        {"ranked": [disease("fooitis", link("f1", "c1", "against"), missing=["c2", "c99"])], "none_fits": False},
        {"ranked": [disease("fooitis", link("f1", "c1"))], "none_fits": True},
    ]
    out = run(replies=replies)
    fooitis = out["ranked"][0]
    assert fooitis["slug"] == "fooitis" and fooitis["top_votes"] == 2 and fooitis["appearances"] == 3
    assert fooitis["supports"][0]["samples"] == 2 and fooitis["against"] == []
    assert [m["claim_id"] for m in fooitis["missing"]] == ["c2"]
    assert out["none_fits_share"] == 1 / 3 and out["samples"] == 3


def test_cited_names_danger_signs_and_unsourced_names():
    replies = [
        {
            "ranked": [disease("fooitis", link("f1", "c1"))],
            "outside_kb": [
                {"name": "Quux fever", "finding_ids": ["f1", "f9"]},
                {"name": "fooitis", "finding_ids": []},
                {"name": "Give 5 mg of something", "finding_ids": []},
            ],
            "none_fits": False,
        }
    ]
    out = run(replies=replies)
    assert out["outside_kb"] == [{"name": "Quux fever", "findings": ["blue rash"], "samples": 1}]
    assert out["other_possibilities"][0]["claims"][0]["claim"] == "Barrel fever is a mimic"
    assert out["danger_signs"][0]["claim"] == "not able to drink"


def test_not_in_kb_ranks_nothing():
    retrieval = {
        **RETRIEVAL,
        "status": "not_in_kb",
        "candidates": [],
        "closest": [{"slug": "fooitis", "name": "Fooitis"}],
    }
    out = run(disease("fooitis", link("f1", "c1")), retrieval=retrieval)
    assert out["status"] == "not_in_kb" and out["ranked"] == []
    assert out["closest"] == [{"slug": "fooitis", "name": "Fooitis"}] and out["other_possibilities"]


def test_a_covered_condition_the_search_missed_stays_visible():
    retrieval = {**RETRIEVAL, "coverage": ["Baritis", "Fooitis", "Quuxitis"]}
    reply = {
        "ranked": [disease("fooitis", link("f1", "c1"))],
        "outside_kb": [{"name": "Quuxitis", "finding_ids": ["f1"]}],
        "none_fits": False,
    }

    assert [x["name"] for x in run(replies=[reply], retrieval=retrieval)["outside_kb"]] == ["Quuxitis"]
