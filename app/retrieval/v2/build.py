"""Build what retrieval v2 searches: the card index and the disease-section map.

Run it with `scripts/build_retrieval_index.py` (dev project only). It needs the parsed sources under data/.
"""

from __future__ import annotations

import logging

from app.cards.pack import all_sources, select_sections
from app.cards.registry import load_registry
from app.retrieval.v2.index import build_index, disease_section_rows

logger = logging.getLogger(__name__)


def build(store, embedder) -> dict[str, int]:
    registry = load_registry()
    done = build_index(store, embedder, registry, beta=True)
    slugs = {ref["slug"] for ref in store.current_cards(True)}
    sources = all_sources()
    done["sections"] = 0
    for disease in (d for d in registry if d.slug in slugs):
        picks = [
            (source.slug, pick.section.path, pick.section.occurrence, pick.why)
            for source in sources
            for pick in select_sections(disease, source)[0]
        ]
        rows = disease_section_rows(store.citation_rows(disease.slug, beta=True), picks)
        done["sections"] += store.replace_disease_sections(disease.slug, rows)
    return done
