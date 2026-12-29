"""What the eval set is checked against: the local cards and parsed sources (git-ignored under data/)."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from app.cards.load import card_rows, parsed_numbers, section_places
from app.cards.pack import PackLibrary, all_sources
from app.cards.registry import load_registry
from app.cards.schema import Card
from app.ingestion.run import DATA_ROOT
from eval.retrieval import datasets as ds

CARDS = DATA_ROOT.parent / "cards"
ANCHORS = DATA_ROOT.parent / "eval" / "anchors"


class Library:
    def __init__(self):
        self.library = PackLibrary(list(all_sources()))
        self.places = section_places(self.library.sources)
        self.numbers = parsed_numbers(self.library.sources)
        self.pages = {
            (slug, label): text for slug, s in self.library.sources.items() for label, text in s.pages.items()
        }

    def truth(self, slug: str) -> ds.Truth:
        card = Card.model_validate(json.loads((CARDS / slug / "card.json").read_text(encoding="utf-8")))
        ids = {claim.id for _, claim in card.claims()} | {dose.id for dose in card.doses}
        row, _ = card_rows(card, self.places, self.numbers)
        return ds.Truth(card_hash=row["content_hash"], card_ids=ids, sections=self.places, page_text=self.pages)


def apply_anchors(slug: str, library: Library, folder: Path = ds.DATASETS / "facts") -> list[str]:
    """Merge data/eval/anchors/<slug>.yaml into the facts file and pin the card it was made against."""
    path = folder / f"{slug}.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    anchors = yaml.safe_load((ANCHORS / f"{slug}.yaml").read_text(encoding="utf-8"))
    ids = {fact["id"] for fact in data["facts"]}
    if problems := [f"{slug}: not anchored {i}" for i in sorted(ids - set(anchors))]:
        return problems
    for fact in data["facts"]:
        fact["anchors"] = {"card": anchors[fact["id"]]}
    data["card_hash"] = library.truth(slug).card_hash
    ds.FactFile.model_validate(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    return []


def validate(library: Library) -> list[str]:
    """Every problem in the committed eval set."""
    known = {d.slug for d in load_registry()}
    facts = ds.load_facts()
    problems = []
    for slug, file in facts.items():
        if slug not in known:
            problems.append(f"unknown disease: {slug}")
            continue
        problems += ds.check_facts(file, library.truth(slug))
    fact_ids = {slug: {f.id for f in file.facts} for slug, file in facts.items()}
    problems += ds.check_queries(ds.QueryFile(version=1, queries=ds.load_queries()), fact_ids)
    problems += ds.check_vignettes(ds.VignetteFile(version=1, vignettes=ds.load_vignettes()), known)
    return problems
