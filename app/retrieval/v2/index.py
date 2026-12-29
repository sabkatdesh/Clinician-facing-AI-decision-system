"""The card-claim index: one row per name and per claim that helps recognise a disease."""

from __future__ import annotations

import hashlib
from typing import Any

from app.cards.registry import Disease

FIELDS = ("definition", "diagnostic_criteria", "clinical_features", "required_exams", "red_flags")


def index_rows(card: dict, disease: Disease) -> list[dict]:
    """`card` as `served_card` returns it. Each text starts with the disease name, so a short claim keeps context."""
    names = [disease.name, *disease.synonyms] + ([disease.name_bn] if disease.name_bn else [])
    rows = [("names", "names", "; ".join(names))]
    for field in FIELDS:
        for claim in card["fields"].get(field, {}).get("claims", []):
            rows.append((field, claim["id"], f"{disease.name}: {claim['text']}"))
    return [
        {"field": f, "item_id": i, "text": t, "content_hash": hashlib.sha256(t.encode()).hexdigest()}
        for f, i, t in rows
    ]


def build_index(store: Any, embedder: Any, registry: list[Disease], *, beta: bool) -> dict[str, int]:
    """Index every served card; a card whose rows are unchanged is not embedded again."""
    diseases = {d.slug: d for d in registry}
    done = {"cards": 0, "unchanged": 0, "rows": 0}
    for ref in store.current_cards(beta):
        card = store.served_card(ref["slug"], beta=beta)
        rows = index_rows(card, diseases[ref["slug"]])
        wanted = {(r["field"], r["item_id"], r["content_hash"], embedder.model_id) for r in rows}
        if store.index_keys(ref["card_id"]) == wanted:
            done["unchanged"] += 1
            continue
        vectors = embedder.embed_documents([r["text"] for r in rows])
        full = [{**r, "embedding": v, "embedding_model": embedder.model_id} for r, v in zip(rows, vectors, strict=True)]
        store.replace_card_index(ref["card_id"], ref["disease_id"], full)
        done["cards"] += 1
        done["rows"] += len(rows)
    return done


def disease_section_rows(cited: list[dict], picks: list[tuple[str, str, int, str]]) -> list[tuple[str, str, int, str]]:
    """(source, path, ordinal, via): sections the card cites first, then those the source pack picked.

    `picks` hold the pack's reason; a section picked only for its mentions is marked so.
    """
    rows = [(c["source"], c["path"], c["ordinal"], "citation") for c in cited]
    rows += [(s, p, o, "mention" if why == "text" else "heading") for s, p, o, why in picks]
    first: dict[tuple, str] = {}
    for source, path, ordinal, via in rows:
        first.setdefault((source, path, ordinal), via)
    return [(*key, via) for key, via in first.items()]
