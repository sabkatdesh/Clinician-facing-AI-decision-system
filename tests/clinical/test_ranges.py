import pytest

from app.clinical import ranges

M = 1  # ages below are completed months, plus days


def flag(test, value, months, unit=None, days=0, sex="F"):
    return ranges.assess(test, value, unit, ranges.for_child(days, months, sex))["flag"]


@pytest.mark.parametrize(
    ("test", "value", "months", "expected"),
    [
        # haemoglobin, 6 months to 6 years: 10.5 to 14
        ("hb", 10.4, 6, "low"),
        ("hb", 10.5, 6, "in_range"),
        ("hb", 14.0, 83, "in_range"),
        ("hb", 14.1, 83, "high"),
        # 7 to 12 years: 11 to 16
        ("hb", 10.9, 84, "low"),
        ("hb", 11.0, 155, "in_range"),
        # the table has no row for 4 to 5 months or for 13 years
        ("hb", 8.0, 156, "no_range"),
        # the 3 month row
        ("hb", 9.4, 3, "low"),
        ("hb", 9.5, 3, "in_range"),
        ("wbc", 15001, 24, "high"),
        ("wbc", 4500, 96, "in_range"),
        ("hct", 32, 24, "low"),
        # pulse: 100-160, 90-150, 80-140, nothing from 6 years
        ("heart_rate", 99, 11, "low"),
        ("heart_rate", 161, 11, "high"),
        ("heart_rate", 150, 12, "in_range"),
        ("heart_rate", 151, 12, "high"),
        ("heart_rate", 140, 71, "in_range"),
        ("heart_rate", 141, 71, "high"),
        ("heart_rate", 180, 72, "no_range"),
        # systolic: the triage table (WHO p.18)
        ("bp_systolic", 79, 6, "low"),
        ("bp_systolic", 80, 6, "in_range"),
        ("bp_systolic", 94, 48, "low"),
        # added after the AI review (ADR 0023)
        ("platelets", 149999, 96, "low"),
        ("platelets", 150000, 96, "in_range"),
        ("sodium", 134, 24, "low"),
        ("potassium", 5.6, 24, "high"),
        ("calcium", 6.9, 0, "low"),
        ("calcium", 8.3, 24, "low"),
        ("glucose", 2.1, 1, "low"),
        ("glucose", 2.4, 24, "low"),
        ("hb", 9.2, 2, "low"),
        ("hb", 9.3, 5, "in_range"),
        ("spo2", 94, 24, "low"),
        ("spo2", 95, 24, "in_range"),
        ("temperature", 37.5, 24, "high"),
        ("temperature", 35.4, 1, "low"),
        ("temperature", 37.4, 24, "in_range"),
    ],
)
def test_bands(test, value, months, expected):
    assert flag(test, value, months) == expected


def test_two_week_row_covers_only_the_third_week():
    assert flag("hb", 12.0, 0, days=14) == "low"
    assert flag("hb", 12.0, 0, days=13) == "no_range"
    assert flag("hb", 12.0, 0, days=21) == "no_range"


@pytest.mark.parametrize(
    ("months", "rate", "expected"),
    [
        (1, 59, "in_range"),
        (1, 60, "high"),
        (2, 50, "high"),
        (5, 55, "high"),  # Nelson's 30-60 would pass it
        (11, 49, "in_range"),
        (12, 40, "high"),
        (59, 39, "in_range"),
        (60, 27, "high"),  # from 5 years: Nelson 14-26
        (60, 26, "in_range"),
        (144, 21, "high"),
        (144, 11, "low"),
    ],
)
def test_rr_imci(months, rate, expected):
    assert flag("respiratory_rate", rate, months) == expected


def test_units():
    child = ranges.for_child(0, 24, "M")
    hb = ranges.assess("hb", 100, "g/L", child)
    assert (hb["value"], hb["unit"], hb["flag"]) == (10.0, "g/dL", "low")
    assert ranges.assess("wbc", 16, "x10^9/L", child)["value"] == 16000
    assert ranges.assess("glucose", 90, "mg/dL", child)["value"] == 5.0
    with pytest.raises(ranges.LabError):
        ranges.assess("hb", 10, "mmol/L", child)
    with pytest.raises(ranges.LabError):
        ranges.assess("no_such_test", 1, None, child)
    for impossible in (0, -1, 60, float("nan"), float("inf")):
        with pytest.raises(ranges.LabError):
            ranges.assess("hb", impossible, "g/dL", child)


def test_qualitative():
    result = ranges.assess("malaria_rdt", "positive", None, None)
    assert (result["value"], result["flag"], result["source"]) == ("positive", "no_range", None)
    with pytest.raises(ranges.LabError):
        ranges.assess("malaria_rdt", "maybe", None, None)
    with pytest.raises(ranges.LabError):
        ranges.assess("hb", "positive", None, None)


def test_no_range():
    """No source, no flag: these wait for the pediatrician."""
    child = ranges.for_child(0, 24, "M")
    for test in ("neutrophils", "creatinine", "bilirubin", "crp", "esr"):
        result = ranges.assess(test, ranges.catalog()[test]["possible"][0] + 1, None, child)
        assert (result["flag"], result["range"], result["source"]) == ("no_range", None, None), test
    assert ranges.assess("hb", 8, None, None)["flag"] == "no_range"
    assert ranges.for_child(0, None, "M") is None


def test_cited():
    cited = [(name, band) for name, test in ranges.catalog().items() for band in test.get("bands", [])]
    assert len(cited) > 10
    for name, band in cited:
        assert band["source"] and band["page"] > 0 and band["provisional"] is True, name


def test_reference_for_a_child():
    listed = {row["test"]: row for row in ranges.reference(ranges.for_child(0, 14, "F"))}
    assert listed["hb"]["range"] == {"low": 10.5, "high": 14}
    assert listed["respiratory_rate"]["range"] == {"high_from": 40}
    assert listed["crp"]["range"] is None
    assert listed["hb"]["units"] == ["g/dL", "g/L"]
    assert all(row["range"] is None for row in ranges.reference(None))
