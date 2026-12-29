"""Confidence comes from how often samples agree and from card claims, never from the model's own score."""

from app.pipeline.diagnosis.confidence import assess

THRESHOLDS = {
    "high": {"share": 0.8, "margin": 0.4, "criteria": 2},
    "moderate": {"share": 0.6},
    "accuracy": {"high": 0.9, "moderate": 0.6, "low": 0.3},
    "provisional": True,
}
RETRIEVAL = {"status": "ok", "abstentions": 0, "candidates": [{"slug": "fooitis"}, {"slug": "baritis"}]}


def link(claim_id, samples=5, field="clinical_features"):
    return {"claim_id": claim_id, "field": field, "samples": samples}


TWO = (link("c1"), link("c2"))


def disease(slug="fooitis", top=5, supports=TWO, against=(), supported=True):
    return {"slug": slug, "top_votes": top, "supports": list(supports), "against": list(against),
            "supported": supported}  # fmt: skip


def differential(*ranked, none_fits=0.0, status="ok"):
    return {"status": status, "samples": 5, "ranked": list(ranked), "none_fits_share": none_fits}


def band(diff, retrieval=RETRIEVAL):
    return assess(diff, retrieval, THRESHOLDS)["band"]


def test_bands():
    high = assess(differential(disease(), disease("baritis", top=0)), RETRIEVAL, THRESHOLDS)

    assert (high["band"], high["share"], high["margin"], high["criteria_met"]) == ("high", 1.0, 1.0, 2)
    assert high["accuracy"] == 0.9 and high["provisional"]
    assert band(differential(disease(top=3), disease("baritis", top=2))) == "moderate"
    assert band(differential(disease(supports=[link("c1")]))) == "moderate"  # one criterion is not enough
    assert band(differential(disease(top=2), disease("baritis", top=2))) == "low"


def test_links_against_and_one_off_links_do_not_add_up():
    one_off = disease(supports=[link("c1"), link("c2", samples=1)])
    contradicted = disease(against=[link("c9")])
    elsewhere = disease(supports=[link("c1"), link("c3", field="red_flags")])

    for top in (one_off, contradicted, elsewhere):
        assert assess(differential(top), RETRIEVAL, THRESHOLDS)["criteria_met"] == 1


def test_never_high_when_weak():
    weak = [
        (differential(disease()), {**RETRIEVAL, "abstentions": 1}),
        (differential(disease("bazosis")), RETRIEVAL),  # the search had not put it near the top
        (differential(disease(), none_fits=0.2), RETRIEVAL),
        (differential(disease(supported=False)), RETRIEVAL),
    ]
    for diff, retrieval in weak:
        out = assess(diff, retrieval, THRESHOLDS)
        assert out["band"] != "high" and out["vetoes"]


def test_nothing_ranked_is_low():
    out = assess(differential(status="not_in_kb"), {**RETRIEVAL, "status": "not_in_kb"}, THRESHOLDS)

    assert (out["band"], out["share"], out["criteria_met"]) == ("low", 0.0, 0)
    assert band(differential(disease(), none_fits=0.8)) == "low"
