"""Parser bake-off (M03a): `pick` chooses the pages, `score` compares the parsers on the checked gold tables.

    .venv\\Scripts\\python.exe scripts\\bakeoff.py pick
    .venv\\Scripts\\python.exe scripts\\bakeoff.py docling
    .venv\\Scripts\\python.exe scripts\\bakeoff.py score [--unchecked]

`pick` writes page numbers and table numbers to eval/datasets/tables/manifest.yaml. No book text is written or printed.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ingestion.parsers import get_parser  # noqa: E402
from app.ingestion.profile import load_profile  # noqa: E402
from app.ingestion.run import Ingestion  # noqa: E402
from eval.ingestion_tables import GOLD_DIR, evaluate, load_gold  # noqa: E402
from eval.run import predicted_tables  # noqa: E402

SEED = 20261227
PARSERS = ("rules", "pymupdf", "docling")
QUOTAS = (("spans_pages", 6), ("dosing", 7), ("wide", 5), ("rotated", 4), ("mixed_columns", 4), ("figure_only", 4))
MIN_TABLES = 30
TUNE = 10


def pick(run: Ingestion) -> dict:
    book = run.store.get("book", "rules-all")
    if book is None:
        raise SystemExit("run `python -m app.ingestion.run parse` and `qa` on the whole book first")
    pages = {n: run.load_page(n) for n in book["pages"]}
    tables = {t["number"]: t for t in book["tables"]}
    on_page: dict[int, list[str]] = {}
    for table in tables.values():
        for page in table["pages"]:
            on_page.setdefault(page, []).append(table["number"])
    sideways = {n for n, p in pages.items() if p.width > p.height}
    figures = {f["page"] for f in book["figures"] if f["kind"] == "vector"}

    def groups_for(kind: str) -> list[list[int]]:
        """Pages come in groups: a table over several pages is taken whole."""
        found = []
        for table in tables.values():
            own = sorted(set(table["pages"]))
            width = len(table["rows"][0]) if table["rows"] else 0
            boxed = [t for n in own for t in pages[n].tables]
            narrow = any(t.bbox[2] - t.bbox[0] < 0.5 * pages[own[0]].width for t in boxed)
            fits = {
                "spans_pages": len(own) == 2,
                "dosing": table["is_dosing"],
                "wide": width >= 5,
                "rotated": bool(sideways & set(own)),
                "mixed_columns": narrow and width >= 2 and len(table["rows"]) >= 6,
            }
            if fits.get(kind):
                found.append(own)
        if kind == "figure_only":
            found = [[n] for n in sorted(figures - set(on_page) - sideways)]
        return found

    rng, chosen = random.Random(SEED), {}
    for kind, quota in QUOTAS:
        groups = groups_for(kind)
        rng.shuffle(groups)
        room = quota
        for group in groups:
            fresh = [n for n in group if n not in chosen]
            if fresh and len(fresh) == len(group) and len(fresh) <= room:
                chosen.update(dict.fromkeys(fresh, kind))
                room -= len(fresh)
    names = [t for t in tables.values() if set(t["pages"]) <= set(chosen)]
    extra = groups_for("mixed_columns")
    rng.shuffle(extra)
    while len(names) < MIN_TABLES and extra:
        group = extra.pop()
        if not set(group) & set(chosen):
            chosen.update(dict.fromkeys(group, "added"))
            names = [t for t in tables.values() if set(t["pages"]) <= set(chosen)]
    order = [t["number"] for t in names]
    rng.shuffle(order)
    dosing = [n for n in order if tables[n]["is_dosing"]]
    plain = [n for n in order if not tables[n]["is_dosing"]]
    tune = set(dosing[: len(dosing) // 3] + plain[: TUNE - len(dosing) // 3])
    return {
        "source": run.profile.source.slug,
        "seed": SEED,
        "pages": {kind: sorted(n for n, k in chosen.items() if k == kind) for kind in [*dict(QUOTAS), "added"]},
        "tables": [
            {
                "number": t["number"],
                "pages": sorted(set(t["pages"])),
                "split": "tune" if t["number"] in tune else "test",
            }
            for t in names
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("pick", "docling", "score"))
    parser.add_argument("--unchecked", action="store_true", help="also use gold tables nobody checked yet")
    args = parser.parse_args(argv)
    profile = load_profile("nelson-essentials")
    pdf = ROOT / profile.file
    manifest_file = GOLD_DIR / "manifest.yaml"
    if args.command == "pick":
        manifest = pick(Ingestion(profile, pdf, parser="rules"))
        manifest_file.write_text(yaml.safe_dump(manifest, sort_keys=False, width=110), encoding="utf-8")
        print({kind: len(pages) for kind, pages in manifest["pages"].items()}, "tables:", len(manifest["tables"]))
        return 0
    manifest = yaml.safe_load(manifest_file.read_text(encoding="utf-8"))
    pages = {n for table in manifest["tables"] for n in table["pages"]}
    if args.command == "docling":
        get_parser("docling").prepare(pdf, sorted(pages), profile)
        return 0
    gold = load_gold(checked_only=not args.unchecked)
    print("| Parser | Cells right | Held out | Wrong numbers | Dosing errors | Missing | s/page |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for name in PARSERS:
        run = Ingestion(profile, pdf, parser=name)
        started = time.monotonic()
        for page in sorted(pages)[:10]:
            get_parser(name).parse_page(pdf, page, profile)
        speed = (time.monotonic() - started) / min(10, len(pages))
        s = evaluate(gold, predicted_tables(run, pages))["summary"]
        note = "+ worker" if name == "docling" else ""
        print(
            f"| {name} | {s['accuracy']} | {s['accuracy_held_out']} | {s['wrong_numbers']} "
            f"| {s['dosing_errors']} | {s['missing_tables']} | {speed:.2f} {note} |"
        )
    print(f"{len(gold)} gold tables, unchecked included: {args.unchecked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
