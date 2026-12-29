"""Result files and the diff against the last run (M05a)."""

from __future__ import annotations

import pytest

from eval.retrieval import report as r


def result(recall: float, hash_: str = "h1", dose: float = 1.0) -> dict:
    return {
        "system": "baseline",
        "commit": "abc",
        "datasets": {"facts": {"version": 1, "hash": hash_}},
        "metrics": {
            "fact_recall": {"value": recall, "n": 10},
            "dose_recall": {"value": dose, "n": 4},
            "unlicensed_served": {"value": 0, "n": 3},
        },
        "misses": {"fact_recall": ["fooitis-F01"]},
    }


def test_diff_same_dataset_only(tmp_path):
    r.write(result(0.5), tmp_path, date="2026-01-01")
    assert r.previous(tmp_path, result(0.7)) is not None
    assert r.previous(tmp_path, result(0.7, hash_="h2")) is None
    assert "+0.200" in r.to_markdown(result(0.7), r.previous(tmp_path, result(0.7)))


def test_a_run_does_not_compare_with_itself(tmp_path):
    path = r.write(result(0.5), tmp_path, date="2026-01-01")
    assert r.previous(tmp_path, result(0.5), ignore=path) is None


def test_hard_zero_exit_code():
    assert r.hard_zero_failures(result(0.5)) == []
    assert r.hard_zero_failures(result(0.5, dose=0.75))
    served = result(0.5)
    served["metrics"]["unlicensed_served"]["value"] = 2
    assert r.hard_zero_failures(served)


def test_no_text_in_result(tmp_path):
    leaking = result(0.5)
    leaking["misses"]["fact_recall"] = ["Fooitis starts with a blue rash."]
    with pytest.raises(ValueError, match="IDs only"):
        r.write(leaking, tmp_path, date="2026-01-01")


def test_internal_audience_may_read_unlicensed_text():
    metrics = {"unlicensed_served": {"value": 3}}
    assert not r.hard_zero_failures({"system": "v2-internal", "metrics": metrics})
    assert r.hard_zero_failures({"system": "v2-product", "metrics": metrics})
