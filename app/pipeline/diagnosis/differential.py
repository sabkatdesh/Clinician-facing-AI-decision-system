"""Ask the model which cards explain the findings, `n` times. It answers with ids only (M06a).

The prompt holds findings and card claims: no name, no dose, no source text.
"""

from __future__ import annotations

import contextvars
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from langchain_core.prompts import PromptTemplate

from app.config import differential_model_id
from app.errors import is_transient
from app.llm.clients import llm_for
from app.llm.structured import structured_chain
from app.schemas.diagnosis import DifferentialReply

PROMPT_VERSION = "differential-2"
TEMPERATURE = 0.7  # samples must be able to differ, or agreement says nothing
MAX_TOKENS = 8000  # gpt-oss spends part of this on reasoning
MAX_RANKED = 5
MAX_OUTSIDE = 3
LINK_FIELDS = (
    "definition", "diagnostic_criteria", "clinical_features", "required_exams", "investigations", "red_flags",
    "complications",
)  # fmt: skip

PROMPT = PromptTemplate.from_template(
    """You help a pediatric doctor in a district hospital. Decide which of the conditions below explain this child's
findings. Each condition has claims taken from its disease card.

CHILD
Age in months: {age}
Sex: {sex}
Findings (id [status] text). [absent] means the child does not have it, even if the text is worded as a negative:
{findings}

CONDITIONS
{cards}

RULES
- Rank at most {max_ranked} conditions, the most likely first. Use the condition ids exactly.
- For each, link findings to claims of that same condition. "supports": the finding is what the claim describes.
  "against": the finding contradicts the claim. Link only what really matches. An absent finding never supports.
- A measured value supports or contradicts a claim only when that claim states the limit; use no limit of your own.
- "missing": claim ids of that condition that would help decide and that no finding answers yet.
- "outside_kb": at most {max_outside} dangerous conditions NOT listed above that could explain these findings, as a
  name of a few words, with the finding ids that made you think of them. No treatment, no doses.
- "none_fits": true if none of the listed conditions explains the findings.
- Write no other text.

Reply with JSON only:
{{"ranked": [{{"slug": "...", "links": [{{"finding_id": "f1", "claim_id": "c1", "relation": "supports"}}],
"missing": ["c2"]}}], "outside_kb": [{{"name": "...", "finding_ids": ["f1"]}}], "none_fits": false}}"""
)


def _claims(card: dict) -> list[tuple[str, str]]:
    return [(c["id"], c["text"]) for f in LINK_FIELDS for c in card["fields"].get(f, {}).get("claims", [])]


def _inputs(findings: dict, cards: dict, retrieval: dict) -> dict:
    listed = retrieval["candidates"] or retrieval.get("closest") or []
    blocks = []
    for slug in [c["slug"] for c in listed if c["slug"] in cards]:
        lines = [f"### id: {slug} | {cards[slug]['disease']}"]
        lines += [f"[{claim_id}] {text}" for claim_id, text in _claims(cards[slug])]
        blocks.append("\n".join(lines))
    return {
        "age": findings.get("age_months") if findings.get("age_months") is not None else "unknown",
        "sex": findings.get("sex") or "unknown",
        "findings": "\n".join(f"{i['id']} [{i['status']}] {i['text']}" for i in findings["items"]),
        "cards": "\n\n".join(blocks),
        "max_ranked": MAX_RANKED,
        "max_outside": MAX_OUTSIDE,
    }


def _normalize(data: dict, inputs: dict) -> dict:
    ranked = []
    for row in (data.get("ranked") or [])[:MAX_RANKED]:
        if not isinstance(row, dict) or not row.get("slug"):
            continue
        links = [
            x
            for x in row.get("links") or []
            if isinstance(x, dict)
            and x.get("relation") in ("supports", "against")
            and isinstance(x.get("finding_id"), str)
            and isinstance(x.get("claim_id"), str)
        ]
        missing = [m for m in row.get("missing") or [] if isinstance(m, str)]
        ranked.append({"slug": re.sub(r"\s+", "", str(row["slug"])), "links": links, "missing": missing})
    outside = [x for x in data.get("outside_kb") or [] if isinstance(x, dict) and x.get("name")]
    return {"ranked": ranked, "outside_kb": outside[:MAX_OUTSIDE], "none_fits": bool(data.get("none_fits"))}


def _require(reply: DifferentialReply) -> list[str]:
    return [] if reply.ranked or reply.outside_kb or reply.none_fits else ["ranked"]


def sample(findings: dict, cards: dict, retrieval: dict, *, n: int, llm: Any = None) -> list[dict]:
    """`n` independent replies, in parallel. Fewer than a majority of usable ones fails the step."""
    llm = llm or llm_for(differential_model_id(), temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    chain = structured_chain(
        PROMPT, llm, DifferentialReply, stage="differential_node", normalize=_normalize, require=_require
    )
    inputs = _inputs(findings, cards, retrieval)
    with ThreadPoolExecutor(max_workers=n) as pool:
        # each thread gets the task's context: the deadline and the trace callbacks live there
        futures = [pool.submit(contextvars.copy_context().run, chain.invoke, inputs) for _ in range(n)]
    errors = [f.exception() for f in futures if f.exception() is not None]
    replies = [f.result().model_dump() for f in futures if f.exception() is None]
    if len(replies) * 2 <= n:
        # a transient one first, so the worker retries the task
        raise next((e for e in errors if is_transient(e)), errors[0])
    return replies
