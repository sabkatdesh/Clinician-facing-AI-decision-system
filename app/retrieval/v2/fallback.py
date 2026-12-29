"""Book sections of one disease, for what its card does not hold. Product audiences get licensed text only."""

from __future__ import annotations

from typing import Any

from app.retrieval.v2.models import ContextItem, tokens

AUDIENCES = ("product", "internal")


def _item(slug: str, rows: list[dict]) -> ContextItem:
    text = "\n\n".join(f"{r['title']}\n{r['text']}" for r in rows if r["text"])
    head = rows[0]
    pages = f"p.{head['page_start']}" if head["page_start"] else ""
    return ContextItem(
        "section",
        slug,
        head["path"],
        text,
        tokens(text),
        [f"{head['source_title']} {pages}".strip()],
        licensed=all(r["licensed"] for r in rows),
        sections={(r["source"], r["path"], r["ordinal"]) for r in rows},
    )


def section_fallback(
    query: str,
    slug: str,
    store: Any,
    embedder: Any,
    *,
    audience: str = "product",
    budget: int = 6000,
    top: int = 3,
) -> list[ContextItem]:
    """The whole parent subtree when it fits, else the section alone. A section is never cut."""
    if audience not in AUDIENCES:
        raise ValueError(f"unknown audience: {audience}")
    licensed_only = audience == "product"
    ids = store.section_search(
        query,
        embedder.embed_query(query),
        embedding_model=embedder.model_id,
        slug=slug,
        licensed_only=licensed_only,
    )
    items, taken, left = [], set(), budget
    for section_id in ids:
        if len(items) == top:
            break
        rows = store.section_subtree(section_id)
        if licensed_only:
            rows = [r for r in rows if r["licensed"]]
        own = [r for r in rows if r["id"] == section_id]
        if not own or section_id in taken:
            continue
        for chosen in (rows, own):
            fresh = [r for r in chosen if r["id"] not in taken and r["text"]]
            if fresh and sum(tokens(r["title"] + r["text"]) for r in fresh) <= left:
                item = _item(slug, fresh)
                items.append(item)
                taken |= {r["id"] for r in fresh}
                left -= item.tokens
                break
    return items
