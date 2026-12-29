"""The systems under test. `Baseline` is the M02 search; `V2` is retrieval v2 (M05b).

Each answers three questions: which diseases fit a child's findings, what is retrieved for a question about one
disease, and what the pipeline would be given for a diagnosis.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

from app.retrieval.v2.cards import resolve_disease
from app.retrieval.v2.models import Findings
from eval.retrieval.metrics import Item

MAIN_PROJECT_REF = "futzvzrxmupbnpkymfbf"


class UnsafeDatabase(Exception):
    pass


def dev_db_url(values: Mapping[str, str | None]) -> str:
    """The eval only ever reads the dev project."""
    url = (values.get("DEV_SUPABASE_DB_URL") or "").strip()
    if not url:
        raise UnsafeDatabase("DEV_SUPABASE_DB_URL is not set")
    parts = urlparse(url)
    if url == (values.get("SUPABASE_DB_URL") or "").strip() or MAIN_PROJECT_REF in f"{parts.username}@{parts.hostname}":
        raise UnsafeDatabase("DEV_SUPABASE_DB_URL points at the main project")
    return url


def tokens(text: str) -> int:
    return len(text) // 4


@dataclass
class Found:
    ranked: list[str] = field(default_factory=list)  # disease slugs, best first
    items: list[Item] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)
    abstained: bool = False
    before_rerank: list[str] = field(default_factory=list)


def build_query(disease: str) -> str:
    """The query text the pipeline built from a diagnosis before M06. Kept so the baseline stays comparable."""
    return f"""
        {disease} symptoms signs clinical features diagnosis criteria,
        {disease} diagnostic approach history examination evaluation,
        {disease} differential diagnosis and clinical findings
        """


def vignette_query(findings: Any) -> str:
    return ". ".join([findings.complaint, *findings.positives])


class TextSystem:
    """A system with one search box: everything it is asked becomes a query text."""

    def run(self, query: str) -> Found:
        raise NotImplementedError

    def candidates(self, findings: Any) -> Found:
        found = self.run(vignette_query(findings))
        found.abstained = not found.items
        return found

    def context(self, slug: str, query: str) -> Found:
        return self.run(query)

    def shipped(self, name: str) -> Found:
        return self.run(build_query(name))


class Baseline(TextSystem):
    """The pipeline's search has no notion of a disease: one is ranked by the first hit from a section its card cites."""

    name = "baseline"

    def __init__(self, store: Any, embedder: Any):
        self.store, self.embedder = store, embedder
        self._diseases: dict | None = None

    def run(self, query: str) -> Found:
        query = " ".join(query.split())
        start = time.perf_counter()
        vector = self.embedder.embed_query(query)
        embedded = time.perf_counter()
        hits = self.store.hybrid_search(query, vector, embedding_model=self.embedder.model_id)
        end = time.perf_counter()
        if self._diseases is None:
            self._diseases = self.store.cited_section_diseases()
        refs = self.store.section_refs([hit.section_id for hit in hits])
        found = Found(timings_ms={"embed": (embedded - start) * 1000, "search": (end - embedded) * 1000})
        for hit in hits:
            ref = refs[hit.section_id]
            found.items.append(
                Item(
                    kind="section",
                    slug=None,
                    tokens=tokens(hit.contextual_header + hit.text),
                    text=hit.text,
                    sections={(ref["source"], ref["path"], ref["ordinal"])},
                    licensed=ref["licensed"],
                )
            )
            found.ranked += [s for s in sorted(self._diseases.get(hit.section_id, [])) if s not in found.ranked]
        return found


def _item(piece: Any) -> Item:
    return Item(
        kind=piece.kind,
        slug=piece.slug,
        tokens=piece.tokens,
        text=piece.text,
        units=piece.units,
        sections=piece.sections,
        licensed=piece.licensed,
    )


class V2:
    """Retrieval v2. A question about a disease assumes the disease is known; `candidates` measures finding it."""

    def __init__(self, retriever: Any, audience: str = "product"):
        self.retriever, self.audience = retriever, audience
        self.name = f"v2-{audience}"

    def candidates(self, findings: Any) -> Found:
        given = Findings(
            complaint=findings.complaint,
            age_months=findings.age_months,
            sex=findings.sex,
            positives=findings.positives,
            negatives=findings.negatives,
            vitals=findings.vitals,
        )
        found = self.retriever.candidates_for(given, k=8)
        return Found(
            ranked=[c.slug for c in found.candidates],
            timings_ms=found.timings_ms,
            abstained=found.abstain is not None,
            before_rerank=found.hybrid_order[:8],
        )

    def context(self, slug: str, query: str) -> Found:
        found = self.retriever.context_for(slug, query, audience=self.audience)
        return Found(
            items=[_item(i) for i in found.items],
            timings_ms=found.timings_ms,
            abstained=found.abstain is not None,
        )

    def shipped(self, name: str) -> Found:
        """What retrieval gives for a diagnosis, with the diagnosis name as the complaint."""
        slug = resolve_disease(name, self.retriever.registry)
        return self.context(slug, name) if slug else Found(abstained=True)
