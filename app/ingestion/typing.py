"""What a section is about (`section_type`) and which disease it may belong to. Only headings reach a model."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from app.ingestion.artifacts import ArtifactStore
from app.ingestion.models import Section
from app.ingestion.profile import SECTION_TYPES, BookProfile, TypeRule

# Headings that hold a definition say so and are caught by a rule. The model used this label only for group names.
FROM_MODEL = frozenset(SECTION_TYPES) - {"definition"}
TOPIC_LEVELS = 2  # parts and chapters are topics, never an aspect of one

SYSTEM = f"""You label headings of a pediatrics textbook. For each numbered heading path, say which aspect of a \
disease the LAST heading is about. Allowed labels: {", ".join(SECTION_TYPES)}.
Use "other" when the last heading names a disease, an organ, a patient group, a drug or a topic instead of an aspect, \
or when you are not sure. clinical_features = symptoms and signs; investigation = laboratory, imaging and other tests; \
diagnosis = how the diagnosis is made; treatment includes management, therapy and supportive care.
Reply with one JSON object only, for example {{"1": "treatment", "2": "other"}}."""


@dataclass(frozen=True)
class SectionLabel:
    type: str
    extra_types: list[str]
    source: str  # rule | llm | inherited | none
    disease_candidate: str | None


def type_by_rule(title: str, rules: list[TypeRule]) -> list[str]:
    """Types in the order of the heading. Empty unless every part of the heading is a known term."""
    types: list[str] = []
    for term in re.split(r"\s*(?:,|/|&|\band\b)\s*", " ".join(title.lower().split())):
        if not term:
            continue
        found = next((r.type for r in rules if re.fullmatch(r.match, term)), None)
        if found is None:
            return []
        if found not in types:
            types.append(found)
    return types


def type_by_llm(
    paths: list[str], model: str, converse: Callable[..., str], store: ArtifactStore | None = None, size: int = 60
) -> dict[str, str]:
    """Heading path -> type. A label outside the list, or none at all, becomes 'other'."""
    labels: dict[str, str] = {}
    for start in range(0, len(paths), size):
        batch = paths[start : start + size]
        ask = "\n".join(f"{i}. {path}" for i, path in enumerate(batch, start=1))
        key = hashlib.sha256("\x1f".join([model, SYSTEM, ask]).encode()).hexdigest()
        reply = store.get("labels", key) if store else None
        if reply is None:
            reply = converse(model, SYSTEM, ask, max_tokens=4000)
            if store:
                store.put("labels", key, reply)
        try:
            found = json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
        except ValueError:
            found = {}
        for i, path in enumerate(batch, start=1):
            label = found.get(str(i))
            labels[path] = label if label in FROM_MODEL else "other"
    return labels


def label_sections(
    sections: list[Section],
    profile: BookProfile,
    model: str,
    converse: Callable[..., str],
    store: ArtifactStore | None = None,
) -> dict[str, SectionLabel]:
    """Section key -> label. Sections come in book order, so a parent is always before its children."""
    types: dict[str, tuple[list[str], str]] = {}

    def inherit() -> None:
        for s in sections:
            above = types.get(s.parent_key)
            if s.key not in types and above and above[0][0] != "other":
                types[s.key] = (above[0], "inherited")

    for s in sections:
        if s.level > TOPIC_LEVELS and (found := type_by_rule(s.title, profile.section_types)):
            types[s.key] = (found, "rule")
    inherit()
    open_ones = [s for s in sections if s.level > TOPIC_LEVELS and s.key not in types]
    if open_ones:
        answers = type_by_llm(list(dict.fromkeys(s.path for s in open_ones)), model, converse, store)
        for s in open_ones:
            if answers[s.path] != "other":
                types[s.key] = ([answers[s.path]], "llm")
        inherit()
        for s in open_ones:
            types.setdefault(s.key, (["other"], "llm"))

    aspects: dict[str, set[str]] = {}
    for s in sections:
        found, source = types.get(s.key, (["other"], "none"))
        if s.parent_key and source in ("rule", "llm") and found[0] != "other":
            aspects.setdefault(s.parent_key, set()).update(found)

    rules = profile.disease
    candidates: dict[str, str | None] = {}
    labels = {}
    for s in sections:
        title = re.sub(rules.strip, "", s.title).strip() if rules.strip else s.title
        enough = len(aspects.get(s.key, ())) >= rules.min_typed_children
        found, source = types.get(s.key, (["other"], "none"))
        typed = found[0] != "other" and source != "inherited"  # the heading itself names an aspect
        generic = not title or any(re.fullmatch(p, title) for p in rules.generic_titles)
        own = title if enough and not typed and not generic else None
        candidates[s.key] = own or candidates.get(s.parent_key)
        labels[s.key] = SectionLabel(found[0], found[1:], source, candidates[s.key])
    return labels
