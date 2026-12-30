"""What to ask when confidence is not high: card claims no finding answers, written by code."""

import pytest

from app.pipeline.diagnosis.answers import check
from app.pipeline.diagnosis.findings import build_findings
from app.pipeline.diagnosis.missing import MAX_ITEMS, has_limit, lab_code, observable, select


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
    assert out[0]["question"] == "The card for Baritis says: green spots"  # quoted, not turned into a question (R36)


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
    assert out[0]["question"] == "The card for Baritis says: sign 0"


@pytest.mark.parametrize("field", ["investigations", "required_exams"])
def test_a_result_cannot_be_answered_yes(field):
    values = {"missing_items": [{"item_id": "a:c1", "field": field}]}

    with pytest.raises(ValueError, match="result"):
        check("hitl_3b_missing_data", {"answers": [{"item_id": "a:c1", "status": "present"}]}, values)


@pytest.mark.parametrize(
    ("field", "text", "code"),
    [
        ("investigations", "Haemoglobin is mildly reduced.", "hb"),
        ("investigations", "A rising Hb after treatment.", "hb"),
        ("investigations", "Serum creatinine may be raised.", "creatinine"),
        ("diagnostic_criteria", "Platelet count is low.", "platelets"),
        ("investigations", "A positive NS1 antigen test.", "dengue_ns1"),
        ("investigations", "Total leukocyte count is high.", "wbc"),
        ("investigations", "Blood count and CRP are usually unremarkable.", "crp"),
        ("investigations", "Haemoglobin, platelet count and CRP are checked.", None),  # which one? text
        ("investigations", "CSF shows low glucose.", None),  # not a blood test
        ("investigations", "Test HBsAg and measure HbA1c.", None),
        ("clinical_features", "Pallor suggests a low haemoglobin.", None),  # a sign is asked as a sign
    ],
)
def test_lab_mapping(field, text, code):
    assert lab_code(field, text) == code


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Fast breathing over 50 per minute.", True),
        ("Capillary refill of more than 3 seconds.", True),
        ("Temperature 38.5 °C.", True),
        ("Repeat smears on 3 successive days.", False),
        ("Blue rash on the trunk.", False),
    ],
)
def test_limits_are_marked(text, expected):
    assert has_limit(text) is expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("History should cover stool frequency.", False),
        ("Jaundice from the first day must be treated as pathological.", False),
        ("Seen in 40% of children.", False),
        ("The child lives in an endemic area.", True),
        ("Lymph nodes are usually not enlarged.", True),
    ],
)
def test_only_observable_claims_are_asked(text, expected):
    assert observable(text) is expected


def test_phrasing():
    first = [
        claim("c1", "History should cover travel.", "required_exams"),
        claim("c2", "Haemoglobin is low.", "investigations"),
        claim("c3", "Haemoglobin falls below 7 g/dl.", "investigations"),
    ]

    out = select(differential(first, []), [])

    assert [(x["item_id"], x["lab"], x["has_limit"]) for x in out] == [
        ("fooitis:c2", "hb", False),
        ("fooitis:c3", None, True),  # one lab field per test
    ]


@pytest.mark.parametrize(
    ("field", "claim"),
    [
        ("investigations", "Do glucose-6-phosphate dehydrogenase screening"),
        ("investigations", "Direct bilirubin above 1.5 mg/dL suggests cholestasis"),
        ("investigations", "Direct-reacting hyperbilirubinemia needs a search for the cause"),
        ("required_exams", "Check for signs of low calcium: tetany, seizure or stridor"),
        ("investigations", "Haemoglobin electrophoresis shows the pattern"),
    ],
)
def test_another_test_opens_no_lab_field(field, claim):
    assert lab_code(field, claim) is None


def test_a_normal_result_is_not_a_positive_finding():
    answers = [
        {"claim": "CSF shows raised protein", "status": "value", "value": "Normal"},
        {"claim": "Chest film is normal in early disease", "status": "value", "value": "normal"},
        {"claim": "Neck stiffness on examination", "status": "value", "value": "mild"},
    ]
    exam = [{"code": "nutrition.muac", "system": "Nutrition", "label": "MUAC", "status": "present", "value": "14 cm"}]
    items = build_findings({}, exam, "", "", answers)["items"]
    assert [(i["origin"], i["status"]) for i in items] == [
        ("exam", "value"),
        ("answer", "absent"),
        ("answer", "value"),  # the claim itself speaks of normal
        ("answer", "value"),
    ]
