"""What to ask when confidence is not high: card claims no finding answers, written by code."""

import pytest

from app.pipeline.diagnosis.answers import check
from app.pipeline.diagnosis.missing import MAX_ITEMS, select


def claim(claim_id, text, field="clinical_features"):
    return {"claim_id": claim_id, "claim": text, "field": field, "sources": ["Synthetic Guide p.12"]}


def differential(first, second, third=()):
    ranked = [
        {"slug": slug, "name": slug.title(), "missing": list(missing)}
        for slug, missing in (("fooitis", first), ("baritis", second), ("bazosis", third))
    ]
    return {"status": "ok", "ranked": ranked}


def test_separates_top_two():
    out = select(
        differential(
            [
                claim("c5", "fever", "clinical_features"),
                claim("c6", "blue rash"),
                claim("c7", "a culture", "investigations"),
            ],
            [claim("c1", "Fever"), claim("c2", "green spots", "diagnostic_criteria")],
            [claim("c9", "purple nails")],
        ),
        [],
    )

    assert [x["item_id"] for x in out] == ["baritis:c2", "fooitis:c6", "fooitis:c7", "fooitis:c5"]
    assert out[0]["claim"] == "green spots" and out[0]["sources"]  # criteria first; what both share goes last
    assert out[2]["question"].startswith("If already done")
    assert not out[0]["question"].startswith("If already done")


def test_not_available():
    log = [{"item_id": "fooitis:c5", "claim": "fever", "status": "not_available"},
           {"item_id": "fooitis:c6", "claim": "blue rash", "status": "awaiting"}]  # fmt: skip
    first = [claim("c5", "fever"), claim("c6", "blue rash"), claim("c8", "cough")]

    out = select(differential(first, [claim("c1", "Fever")]), log)

    assert [x["item_id"] for x in out] == ["fooitis:c8"]  # nor the same words from the other card


def test_at_most_five_and_only_diagnosis_questions():
    first = [claim(f"c{n}", f"sign {n}") for n in range(9)]
    first.append(claim("r1", "a warning", "red_flags"))

    out = select(differential(first, []), [])

    assert len(out) == MAX_ITEMS == 5 and "fooitis:r1" not in [x["item_id"] for x in out]
    assert select({"status": "not_in_kb", "ranked": []}, []) == []


def test_both_of_the_top_two_get_questions():
    first = [claim("c5", "blue rash")]
    second = [claim(f"c{n}", f"sign {n}", "diagnostic_criteria") for n in range(6)]

    out = select(differential(first, second), [])

    assert [x["slug"] for x in out[:2]] == ["baritis", "fooitis"] and len(out) == 5
    assert out[0]["question"] == "Is this true for this child? sign 0"


@pytest.mark.parametrize("field", ["investigations", "required_exams"])
def test_a_result_cannot_be_answered_yes(field):
    values = {"missing_items": [{"item_id": "a:c1", "field": field}]}

    with pytest.raises(ValueError, match="result"):
        check("hitl_3b_missing_data", {"answers": [{"item_id": "a:c1", "status": "present"}]}, values)
