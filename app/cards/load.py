"""AI-checked cards from data/cards/ -> the knowledge schema. Only the store holds SQL."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from app.cards.schema import FIELD_NAMES, Card


def section_places(sources: Mapping[str, Any]) -> dict[tuple[str, str], tuple[str, int]]:
    """(source slug, section key) -> how the database names that section: (path, ordinal)."""
    return {(slug, s.key): (s.path, s.occurrence) for slug, source in sources.items() for s in source.sections}


def parsed_numbers(sources: Mapping[str, Any]) -> set[tuple[str, str, str]]:
    """The tables and figures the database will have. Books without readable captions have none."""
    return {(slug, "table", t.number) for slug, s in sources.items() for t in s.tables} | {
        (slug, "figure", f.number) for slug, s in sources.items() for f in s.figures
    }


def _citations(items, places, numbers) -> list[dict]:
    rows = []
    for item in items:
        for cite in item.cites:
            path, ordinal = places[cite.source, cite.section_key]
            rows.append(
                {"source": cite.source, "path": path, "ordinal": ordinal, "claim_id": item.id,
                 "page_label": cite.page,
                 "table": cite.table if (cite.source, "table", cite.table) in numbers else None,
                 "figure": cite.figure if (cite.source, "figure", cite.figure) in numbers else None}
            )  # fmt: skip
    return rows


def card_rows(
    card: Card, places: Mapping[tuple[str, str], tuple[str, int]], numbers: set[tuple[str, str, str]]
) -> tuple[dict, list[dict]]:
    """The card row and one row per field, each with its citations.

    A table or figure that was not parsed is cited by its page only; its number stays in the field's value.
    """
    data = card.model_dump(mode="json")
    content = json.dumps(data, sort_keys=True, ensure_ascii=False)
    row = {
        "format_version": card.format_version,
        "content_hash": hashlib.sha256(content.encode()).hexdigest(),
        "status": "ai_checked",
    }
    fields = [
        {"field": name, "value": data[name], "conflict_flag": False,
         "citations": _citations(getattr(card, name).claims, places, numbers)}
        for name in FIELD_NAMES
    ]  # fmt: skip
    positions = [claim for conflict in card.conflicts for claim in conflict.positions]
    fields += [
        {"field": "doses", "value": {"items": data["doses"]}, "conflict_flag": False,
         "citations": _citations(card.doses, places, numbers)},
        {"field": "conflicts", "value": {"items": data["conflicts"]}, "conflict_flag": bool(card.conflicts),
         "citations": _citations(positions, places, numbers)},
        {"field": "doctor_questions", "value": {"items": data["doctor_questions"]}, "conflict_flag": False,
         "citations": []},
    ]  # fmt: skip
    return row, fields
