"""The diagnosis eval's own arithmetic, on made-up rows."""

import pytest

from eval.diagnosis.metrics import ece, metrics
from eval.diagnosis.tuning import tune

MUST = {"in_kb": ["fooitis"], "outside": {"o1": {"dangerous": True, "words": ["quux"]}}}


def row(case, expected, ranked, **more):
    base = {"id": case, "split": "tune", "expected": expected, "acceptable": [], "ranked": ranked,
            "candidates": ranked, "outside": [], "status": "ok", "band": "low", "share": 0.4, "margin": 0.0,
            "criteria": 0, "vetoes": [], "supported": True, "none_fits": 0.0, "uncited": 0, "dose_text": 0, "dropped": {}, "seconds": 1.0}  # fmt: skip
    return base | more


ROWS = [
    row("a", "fooitis", ["fooitis", "baritis"], band="high"),
    row("b", "fooitis", ["baritis"], band="high", seconds=3.0),
    row("c", "baritis", ["fooitis", "bazosis", "baritis"], dropped={"unknown_claim": 2}),
    row("o1", None, ["baritis"], outside=["Quux fever"], band="high"),
]


def test_metrics():
    m = metrics(ROWS, MUST)

    assert (m["top1"], m["top3"]) == ([1, 3], [2, 3])
    assert m["must_not_miss"] == [1, 2] and m["dangerous_outside_named"] == [1, 1]
    assert m["abstain_outside"] == [0, 1] and m["outside_rated_high"] == 1
    assert m["bands"]["high"] == [1, 3] and m["bands"]["low"] == [0, 1]
    assert m["uncited"] == 0 and m["dropped"] == {"unknown_claim": 2}


def test_ece():
    predicted = {"high": 1.0, "moderate": None, "low": 0.0}

    assert ece(ROWS, predicted) == pytest.approx(0.75 * (2 / 3))  # high: 1 of 3 right, told 1.0
    assert ece([], predicted) is None


def test_tuning_refuses_test_split():
    with pytest.raises(ValueError, match="tune split"):
        tune([*ROWS, row("t", "fooitis", ["fooitis"], split="test")])


def test_tuning_keeps_outside_cases_out_of_high():
    good = [row(f"g{n}", "fooitis", ["fooitis"], share=1.0, margin=1.0, criteria=3) for n in range(10)]
    bad = row("o1", None, ["fooitis"], share=1.0, margin=1.0, criteria=1)

    out = tune([*good, bad])

    assert out["high"]["criteria"] >= 2 and out["accuracy"]["high"] == 1.0
