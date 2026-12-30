"""Evaluation runs.

`python -m eval.run ingestion-tables [--parser rules] [--split all]` (M03a)
`python -m eval.run validate-datasets | apply-anchors [slug ...] | retrieval --system baseline|v2 [--audience product|internal]` (M05)
`python -m eval.run lab-photo` (M07b, paid)
`python -m eval.run diagnosis --system cards|no-rag --samples 5 --split tune|test|all` (M06b, paid)
"""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
from collections import Counter
from pathlib import Path

from app.ingestion.profile import load_profile
from app.ingestion.run import Ingestion
from app.ingestion.tables import build_tables
from app.ingestion.text import vocabulary
from eval.ingestion_tables import evaluate, load_gold, to_markdown

ROOT = Path(__file__).resolve().parents[1]
RESULTS = Path(__file__).with_name("results")


def _commit() -> str:
    done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return done.stdout.strip() or "none"


def predicted_tables(run: Ingestion, pages: set[int]) -> dict[str, list[list[str]]]:
    run.parse_pages(sorted(pages))
    parsed = [run.load_page(n) for n in sorted(pages)]
    vocab = vocabulary(x.text for p in parsed for x in p.lines) if len(pages) > 100 else run.vocabulary()
    tables, _ = build_tables(parsed, run.profile, vocab, lambda *_: "")
    return {t.number: t.rows for t in tables}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "suite",
        choices=(
            "ingestion-tables",
            "validate-datasets",
            "apply-anchors",
            "retrieval",
            "diagnosis",
            "judge-calibration",
            "embedding-benchmark",
            "lab-photo",
        ),
    )
    parser.add_argument("slugs", nargs="*", help="apply-anchors: which diseases (default: all)")
    parser.add_argument(
        "--system", choices=("baseline", "v2", "cards", "no-rag"), default="baseline", help="what is measured"
    )
    parser.add_argument("--samples", type=int, default=5, help="diagnosis: model samples per case")
    parser.add_argument("--audience", choices=("product", "internal"), default="product", help="retrieval v2")
    parser.add_argument("--weights", nargs=2, type=float, default=(1.0, 0.5), help="retrieval v2: vector and words")
    parser.add_argument("--judge", type=int, default=0, help="retrieval: also judge this many queries")
    parser.add_argument("--profile", default="nelson-essentials")
    parser.add_argument("--parser", help="default: the parser in the profile")
    parser.add_argument("--split", choices=("tune", "test", "all"), default="all")
    parser.add_argument("--unchecked", action="store_true", help="also score drafts nobody checked; never a gate")
    args = parser.parse_args(argv)
    if args.suite == "diagnosis":
        from eval.diagnosis import run as diagnosis

        return diagnosis.main(args.system, args.samples, args.split)
    if args.suite == "lab-photo":
        from eval import lab_photo

        return lab_photo.main()
    if args.suite != "ingestion-tables":
        from eval.retrieval import cli

        if args.suite == "retrieval":
            return cli.retrieval(args.system, args.audience, tuple(args.weights), args.judge)
        if args.suite == "judge-calibration":
            return cli.judge_calibration()
        if args.suite == "embedding-benchmark":
            from eval import embedders

            return embedders.benchmark()
        return cli.validate_datasets() if args.suite == "validate-datasets" else cli.anchor(args.slugs)
    profile = load_profile(args.profile)
    run = Ingestion(profile, ROOT / profile.file, parser=args.parser)
    gold = load_gold(split=args.split, checked_only=not args.unchecked)
    found = predicted_tables(run, {page for table in gold for page in table["pages"]}) if gold else {}
    result = evaluate(gold, found)
    if args.unchecked:
        result["failures"].append("unchecked drafts were included")
    result |= {"parser": run.parser, "commit": _commit(), "gold": dict(Counter(t["split"] for t in gold))}
    name = f"{datetime.date.today()}-{result['commit']}-ingestion-tables-{run.parser}"
    if args.unchecked:
        name += "-draft"
    RESULTS.mkdir(exist_ok=True)
    text = to_markdown(result, f"ingestion-tables, parser {run.parser}, commit {result['commit']}")
    if gold:
        (RESULTS / f"{name}.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
        (RESULTS / f"{name}.md").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 1 if result["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
