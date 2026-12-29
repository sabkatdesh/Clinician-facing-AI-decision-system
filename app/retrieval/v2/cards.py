"""Read the served cards and turn one into context text."""

from __future__ import annotations

import re
from typing import Any

from app.cards.registry import Disease
from app.cards.schema import FIELD_NAMES
from app.retrieval.v2.models import ContextItem, tokens

PURPOSES = {
    "diagnosis": (
        "definition", "diagnostic_criteria", "clinical_features", "required_exams", "investigations",
        "differentials", "red_flags", "complications",
    ),
    "management": ("first_line_management", "escalation", "contraindications", "follow_up", "red_flags"),
    "all": FIELD_NAMES,
}  # fmt: skip
DOSE_PARTS = ("route", "printed", "frequency", "duration", "max_dose", "limits")


def fetch_cards(slugs: list[str], store: Any, *, beta: bool) -> list[tuple[str, dict]]:
    found = [(slug, store.served_card(slug, beta=beta)) for slug in slugs]
    return [(slug, card) for slug, card in found if card]


def _dose_line(dose: dict) -> str:
    parts = [f"{name}: {dose[name]}" for name in DOSE_PARTS if dose.get(name)]
    return f"[{dose['id']}] {dose['drug']} ({dose.get('indication', '')}). " + "; ".join(parts)


def _pages(card: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for c in card.get("citations", []):
        out.setdefault(c["claim_id"], []).append(f"{c['source']} p.{c['page']}")
    return out


def render(slug: str, card: dict, purpose: str = "all") -> ContextItem:
    """Claim text with its id and source pages. Every dose line is complete, whatever the purpose."""
    pages = _pages(card)

    def cited(item_id: str, line: str) -> str:
        where = sorted(set(pages.get(item_id, [])))
        return f"{line} (source: {'; '.join(where)})" if where else line

    out = [f"DISEASE CARD: {card['disease']}. {card['label']}"]
    units: dict[str, str] = {}
    for field in PURPOSES[purpose]:
        claims = card["fields"].get(field, {}).get("claims", [])
        if claims:
            out.append(f"## {field.replace('_', ' ')}")
        for claim in claims:
            units[claim["id"]] = cited(claim["id"], f"[{claim['id']}] {claim['text']}")
            out.append(units[claim["id"]])
    doses = card["fields"].get("doses", {}).get("items", [])
    if doses:
        out.append("## doses")
    for dose in doses:
        units[dose["id"]] = cited(dose["id"], _dose_line(dose))
        out.append(units[dose["id"]])
    conflicts = card["fields"].get("conflicts", {}).get("items", [])
    if conflicts:
        out.append("## sources disagree")
    for conflict in conflicts:
        out.append(f"Topic: {conflict['topic']}")
        for position in conflict["positions"]:
            mark = " (preferred)" if position["id"] == conflict["preferred"] else ""
            units[position["id"]] = cited(position["id"], f"[{position['id']}]{mark} {position['text']}")
            out.append(units[position["id"]])
    text = "\n".join(out)
    citations = sorted({p for where in pages.values() for p in where})
    return ContextItem("card", slug, card["disease"], text, tokens(text), citations, licensed=True, units=units)


def _words(name: str) -> str:
    return " ".join(re.sub(r"[^\w\u0980-\u09ff]+", " ", name.casefold()).split())


def resolve_disease(name: str, registry: list[Disease]) -> str | None:
    """A free-text diagnosis to a card slug: an exact name, else the longest card name inside it."""
    wanted = f" {_words(name)} "
    best: dict[int, set[str]] = {}
    for disease in registry:
        for known in [disease.name, *disease.synonyms, *([disease.name_bn] if disease.name_bn else [])]:
            key = _words(known)
            if key == wanted.strip():
                return disease.slug
            if key and f" {key} " in wanted:
                best.setdefault(len(key), set()).add(disease.slug)
    slugs = best[max(best)] if best else set()
    return slugs.pop() if len(slugs) == 1 else None
