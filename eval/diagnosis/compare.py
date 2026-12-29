"""n = 1, 3, 5 from one n = 5 tune run, each with its own tuned thresholds. Costs nothing.

`python -m eval.diagnosis.compare`
"""

from __future__ import annotations

import json

from eval.diagnosis import run
from eval.diagnosis.metrics import metrics
from eval.diagnosis.tuning import tune


def main() -> None:
    from app.pipeline.diagnosis.confidence import load_thresholds

    run.setup(run.DATA / "usage-compare.jsonl")
    records = run.read(run.path_for("cards", 5, "tune"))
    table = {}
    for n in (1, 3, 5):
        first = run.score(records, n, load_thresholds())
        chosen = tune(first)
        result = metrics(run.score(records, n, chosen | {"provisional": True}), run.must_not_miss())
        table[n] = {"thresholds": chosen} | {
            k: result[k]
            for k in ("top1", "top3", "must_not_miss", "abstain_outside", "outside_rated_high", "bands", "dose_text")
        }
    out = run.ROOT / "eval" / "results" / "diagnosis-tune-samples.json"
    out.write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
    for n, row in table.items():
        print(n, json.dumps(row))


if __name__ == "__main__":
    main()
