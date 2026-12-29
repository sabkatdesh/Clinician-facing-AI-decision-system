"""Code decides what the doctor sees (M06a).

It proves that a shown claim is on that disease's card, has a source, and is not supported by a finding the child
does not have. It cannot prove that the finding really matches the claim: that is measured, not checked here.
"""

from __future__ import annotations

import re
from collections import Counter

from app.pipeline.diagnosis.differential import LINK_FIELDS, MAX_RANKED

USABLE_FOR_SUPPORT = ("present", "value")
USABLE_AGAINST = ("present", "value", "absent")
TOP_CARDS = 3  # cards whose differential names and, without a ranking, danger signs are shown
_DOSE = re.compile(r"\d\s*(mg|mcg|microgram|ml|g/kg|unit|iu)\b", re.IGNORECASE)


def _sources(card: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for c in card.get("citations", []):
        where = f"{c['source']} p.{c['page']}"
        if c.get("table_number"):
            where += f", table {c['table_number']}"
        if c.get("figure_number"):
            where += f", figure {c['figure_number']}"
        if where not in out.setdefault(c["claim_id"], []):
            out[c["claim_id"]].append(where)
    return out


def _claims(card: dict) -> dict[str, tuple[str, str]]:
    """claim id -> (field, text), conflicts apart."""
    return {
        claim["id"]: (field, claim["text"])
        for field, value in card["fields"].items()
        for claim in value.get("claims", [])
    }


def _claim(card: dict, claim_id: str) -> dict:
    field, text = _claims(card)[claim_id]
    return {"claim_id": claim_id, "claim": text, "field": field, "sources": _sources(card)[claim_id]}


def _field_claims(card: dict, field: str) -> list[dict]:
    cited = _sources(card)
    return [_claim(card, c["id"]) for c in card["fields"].get(field, {}).get("claims", []) if c["id"] in cited]


def verify(reply: dict, cards: dict, findings: dict) -> dict:
    """One sample with only the links code can stand behind, and why the others were dropped."""
    status = {i["id"]: i["status"] for i in findings["items"]}
    ranked, dropped = [], set()
    for row in reply.get("ranked", []):
        slug = row["slug"]
        if slug not in cards:
            dropped.add((slug, "", "", "not_a_candidate"))
            continue
        if any(r["slug"] == slug for r in ranked):
            continue
        claims, cited, links = _claims(cards[slug]), _sources(cards[slug]), {}
        for x in row.get("links", []):
            key = (x["finding_id"], x["claim_id"])
            usable = USABLE_FOR_SUPPORT if x["relation"] == "supports" else USABLE_AGAINST
            if x["finding_id"] not in status:
                reason = "unknown_finding"
            elif x["claim_id"] not in claims:
                reason = "unknown_claim"
            elif claims[x["claim_id"]][0] not in LINK_FIELDS:
                reason = "wrong_field"
            elif x["claim_id"] not in cited:
                reason = "uncited_claim"
            elif status[x["finding_id"]] not in usable:
                reason = "finding_not_usable"
            else:
                links.setdefault(key, x["relation"])
                continue
            dropped.add((slug, *key, reason))
        missing = [m for m in row.get("missing", []) if m in claims and claims[m][0] in LINK_FIELDS and m in cited]
        ranked.append({"slug": slug, "links": links, "missing": missing})
    return {"ranked": ranked, "dropped": dropped}


def _merged_disease(slug: str, rows: list[dict], card: dict, items: dict, top_votes: int) -> dict:
    votes: dict[tuple[str, str], Counter] = {}
    for row in rows:
        for key, relation in row["links"].items():
            votes.setdefault(key, Counter())[relation] += 1
    sides: dict[str, list[dict]] = {"supports": [], "against": []}
    for (finding_id, claim_id), count in votes.items():
        relation = "supports" if count["supports"] > count["against"] else "against"  # a tie counts against
        sides[relation].append(
            {
                "finding_id": finding_id,
                "finding": items[finding_id],
                **_claim(card, claim_id),
                "samples": count[relation],
            }
        )
    linked = {claim_id for _, claim_id in votes}
    missing = dict.fromkeys(m for row in rows for m in row["missing"] if m not in linked)
    return {
        "slug": slug,
        "name": card["disease"],
        "supported": bool(sides["supports"]),
        "top_votes": top_votes,
        "appearances": len(rows),
        **sides,
        "missing": [_claim(card, m) for m in missing],
    }


def merge(checked: list[dict], replies: list[dict], findings: dict, cards: dict, retrieval: dict) -> dict:
    """The differential the doctor sees, from all samples."""
    items = {i["id"]: i["text"] for i in findings["items"]}
    order = [c["slug"] for c in retrieval["candidates"]]
    score: dict[str, int] = {}
    rows: dict[str, list[dict]] = {}
    for one in checked:
        for rank, row in enumerate(one["ranked"]):
            score[row["slug"]] = score.get(row["slug"], 0) + MAX_RANKED - rank
            rows.setdefault(row["slug"], []).append(row)
    top = Counter(one["ranked"][0]["slug"] for one in checked if one["ranked"])
    in_kb = retrieval["status"] == "ok"
    best = sorted(score, key=lambda s: (-score[s], order.index(s) if s in order else len(order)))
    ranked = [_merged_disease(s, rows[s], cards[s], items, top[s]) for s in best[:MAX_RANKED]] if in_kb else []
    shown = [d["slug"] for d in ranked] or [c["slug"] for c in (retrieval["candidates"] or retrieval["closest"])]
    shown = [s for s in shown if s in cards]

    listed = {d["name"].casefold() for d in ranked}  # a covered condition the search missed must still show
    outside: dict[str, dict] = {}
    for reply in replies:
        for x in reply.get("outside_kb", []):
            name = " ".join(str(x["name"]).split())
            if len(name) > 80 or _DOSE.search(name) or name.casefold() in listed:
                continue
            entry = outside.setdefault(name.casefold(), {"name": name, "findings": [], "samples": 0})
            entry["samples"] += 1
            entry["findings"] += [
                items[f] for f in x.get("finding_ids", []) if f in items and items[f] not in entry["findings"]
            ]

    dropped = set().union(*(one["dropped"] for one in checked)) if checked else set()
    return {
        "status": retrieval["status"],
        "samples": len(replies),
        "ranked": ranked,
        "closest": retrieval.get("closest", []),
        "other_possibilities": [
            {"slug": s, "name": cards[s]["disease"], "claims": claims}
            for s in shown[:TOP_CARDS]
            if (claims := _field_claims(cards[s], "differentials"))
        ],
        "outside_kb": sorted(outside.values(), key=lambda x: -x["samples"]),
        "danger_signs": [
            {"slug": s, "name": cards[s]["disease"], **claim}
            for s in (shown if ranked else shown[:TOP_CARDS])
            for claim in _field_claims(cards[s], "red_flags")
        ],
        "none_fits_share": sum(bool(r.get("none_fits")) for r in replies) / len(replies),
        "dropped": dict(Counter(reason for *_, reason in dropped)),
        "coverage": retrieval["coverage"],
        "label": next((c["label"] for c in cards.values()), ""),
    }
