"""The judge (M05b). No network: the model is a function."""

from __future__ import annotations

import json

import yaml

from eval.judge import calibrate, judge


def test_judged_query_scores():
    replies = iter(
        [
            "Give fluid. Refer if drowsy.",
            json.dumps(
                {
                    "statements": [{"text": "Give fluid.", "supported": True}, {"text": "x", "supported": False}],
                    "answers_question": True,
                }
            ),
            json.dumps({"relevant_items": [True, False], "facts_in_context": [True, True, False]}),
        ]
    )
    row = judge.judge_query("what now?", ["card a", "card b"], ["f1", "f2", "f3"], lambda s, t: next(replies))
    assert row["faithfulness"] == (1, 2)
    assert row["context_recall"] == (2, 3)
    assert row["context_precision"] == 1.0
    assert row["answer_relevancy"] is True


def test_unreadable_judgement_is_not_counted():
    replies = iter(["answer", "not json", "not json"])
    row = judge.judge_query("q", ["a"], ["f"], lambda s, t: next(replies))
    assert row["faithfulness"] is None and row["context_precision"] is None


def test_calibration_disagreement(tmp_path):
    claims = tmp_path / "claims.jsonl"
    claims.write_text(
        "".join(
            json.dumps({"id": i, "text": "t", "source": "s", "judge": v}) + "\n" for i, v in (("a", True), ("b", True))
        ),
        encoding="utf-8",
    )
    labels = tmp_path / "labels.yaml"
    assert calibrate.disagreement(claims, labels) is None  # nobody has labelled yet
    labels.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "approved_by": "Dr Synthetic",
                "labels": [{"claim_id": "a", "label": "supported"}, {"claim_id": "b", "label": "unsupported"}],
            }
        ),
        encoding="utf-8",
    )
    assert calibrate.disagreement(claims, labels) == (1, 2)
