"""How much to trust the ranking (M06b): agreement between samples and card claims. No model scores itself.

The band is High, Moderate or Low, never a percentage. `accuracy` is how often that band was right when the
thresholds were tuned; it is stored with the report and not shown.
"""

from __future__ import annotations

import functools
from pathlib import Path

import yaml

THRESHOLDS = Path(__file__).with_name("thresholds.yaml")
CRITERIA_FIELDS = ("diagnostic_criteria", "clinical_features")
NEAR_TOP = 3  # a ranked disease the search did not put this high means retrieval was unsure


@functools.lru_cache(maxsize=1)
def load_thresholds() -> dict:
    return yaml.safe_load(THRESHOLDS.read_text(encoding="utf-8"))


def _criteria_met(disease: dict, samples: int) -> int:
    """Claims the child's findings support, minus those they contradict. A link only one sample made is left out."""
    often = min(2, samples)

    def claims(side: str) -> set[str]:
        return {x["claim_id"] for x in disease[side] if x["field"] in CRITERIA_FIELDS and x["samples"] >= often}

    return len(claims("supports")) - len(claims("against"))


def assess(differential: dict, retrieval: dict, thresholds: dict) -> dict:
    ranked, samples = differential.get("ranked") or [], differential.get("samples") or 1
    top = ranked[0] if ranked else None
    share = top["top_votes"] / samples if top else 0.0
    margin = share - max((d["top_votes"] for d in ranked[1:]), default=0) / samples if top else 0.0
    met = _criteria_met(top, samples) if top else 0

    vetoes = []
    if differential.get("status") != "ok" or not top:
        vetoes.append("not_in_sources")
    else:
        near = [c["slug"] for c in retrieval["candidates"][:NEAR_TOP]]
        if retrieval.get("abstentions") or top["slug"] not in near:
            vetoes.append("weak_search")
        if differential.get("none_fits_share"):
            vetoes.append("none_may_fit")
        if not top["supported"]:
            vetoes.append("no_supporting_finding")

    high, moderate = thresholds["high"], thresholds["moderate"]
    if not vetoes and share >= high["share"] and margin >= high["margin"] and met >= high["criteria"]:
        band = "high"
    elif (
        top
        and top["supported"]
        and differential.get("status") == "ok"
        and differential.get("none_fits_share", 0) <= 0.5
        and share >= moderate["share"]
    ):
        band = "moderate"
    else:
        band = "low"
    return {
        "band": band,
        "share": round(share, 2),
        "margin": round(margin, 2),
        "criteria_met": met,
        "vetoes": vetoes,
        "accuracy": thresholds["accuracy"].get(band),
        "provisional": bool(thresholds.get("provisional", True)),
    }
