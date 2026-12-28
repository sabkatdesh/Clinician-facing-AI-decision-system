"""Work on the cards. Everything is kept under data/cards/ (git-ignored).

.venv\\Scripts\\python.exe -m app.cards.run pack pneumonia acute-gastroenteritis
.venv\\Scripts\\python.exe -m app.cards.run check pneumonia
.venv\\Scripts\\python.exe -m app.cards.run event pneumonia drafted
.venv\\Scripts\\python.exe -m app.cards.run status
.venv\\Scripts\\python.exe -m app.cards.run show pneumonia
.venv\\Scripts\\python.exe -m app.cards.run report
.venv\\Scripts\\python.exe -m app.cards.run load                 # AI-checked cards -> the dev database
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from app.cards.checks import run_all
from app.cards.progress import EVENTS, Progress
from app.cards.registry import Disease, load_registry
from app.cards.render import to_markdown
from app.cards.schema import Card
from app.ingestion.artifacts import DATA_ROOT

CARDS = DATA_ROOT.parent / "cards"


def _order(diseases: list[Disease]) -> list[str]:
    return [d.slug for d in sorted(diseases, key=lambda d: d.batch)]


def _read(slug: str) -> dict:
    return json.loads((CARDS / slug / "card.json").read_text(encoding="utf-8"))


def _load(slugs, diseases, progress, library, target: str, yes_main: bool) -> int:
    import os

    import app.config  # noqa: F401  (loads .env)
    from app.cards.load import card_rows, parsed_numbers, section_places
    from app.ingestion.run import database_url, open_store

    url = database_url(target, os.environ, yes_main=yes_main)
    places = section_places(library.sources)
    numbers = parsed_numbers(library.sources)
    saved, failed = 0, []
    with open_store(url) as store:
        store.upsert_diseases([d.model_dump(exclude={"extra_pages"}) for d in diseases])
        for slug in slugs:
            if progress.state(slug).status != "ai_checked":
                continue
            raw = _read(slug)
            result = run_all(raw, library)
            try:
                if not result.ok:
                    raise ValueError(f"{len(result.problems)} code-check problems")
                row, fields = card_rows(Card.model_validate(raw), places, numbers)
                store.save_card(slug, row, fields, report={"claims": result.claims, "doses": result.doses})
                saved += 1
            except ValueError as error:
                failed.append(f"{slug}: {error}")
    print(f"{saved} cards in the {target} database, {len(failed)} not loaded")
    for line in failed:
        print(" ", line)
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("pack", "check", "event", "status", "show", "report", "schema", "load"))
    parser.add_argument("args", nargs="*", help=f"disease slugs; for event: slug and one of {', '.join(EVENTS)}")
    parser.add_argument("--target", choices=("dev", "main"), default="dev", help="load: which database")
    parser.add_argument("--yes-main", action="store_true", help="load: needed for the main project")
    args = parser.parse_args(argv)
    diseases = load_registry()
    known = {d.slug: d for d in diseases}
    progress = Progress(CARDS / "progress.json")

    if args.command == "schema":
        print(json.dumps(Card.model_json_schema(), indent=1))
        return 0
    if args.command == "event":
        slug, event = args.args
        progress.record(known[slug].slug, event)
        print(slug, progress.state(slug).status)
        return 0
    if args.command == "status":
        order = _order(diseases)
        print(dict(Counter(progress.state(s).status for s in order)))
        for job in progress.next_step(order):
            print(f"next: {job.kind} {job.slug}")
        return 0

    slugs = [known[s].slug for s in args.args] or [s for s in _order(diseases) if (CARDS / s / "card.json").exists()]
    if args.command == "show":
        for slug in slugs:
            text = to_markdown(Card.model_validate(_read(slug)))
            (CARDS / slug / "card.md").write_text(text, encoding="utf-8")
            print(CARDS / slug / "card.md")
        return 0

    from app.cards.pack import PackLibrary, all_sources, write_pack

    if args.command == "pack":
        for slug in (known[s].slug for s in args.args):
            folder = write_pack(known[slug], list(all_sources()), CARDS / slug / "pack")
            print((folder / "index.md").read_text(encoding="utf-8").split("Mention")[0])
        return 0
    library = PackLibrary(list(all_sources()))
    if args.command == "load":
        return _load(slugs, diseases, progress, library, args.target, args.yes_main)
    bad = 0
    for slug in slugs:
        result = run_all(_read(slug), library)
        bad += not result.ok
        print(f"{slug}: {result.claims} claims, {result.doses} doses, {len(result.problems)} problems")
        if args.command == "check":
            for p in result.problems:
                print(f"  {p.kind} {p.where}: {p.detail}")
    if args.command == "report":
        states = Counter(progress.state(s).status for s in slugs)
        print(f"{len(slugs)} cards, {bad} with problems, {dict(states)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
