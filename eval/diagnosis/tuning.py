"""Choose the band thresholds from tune-split rows. The test split is never looked at here."""

from __future__ import annotations

import itertools

from eval.diagnosis.metrics import correct

SHARES, MARGINS, CRITERIA = (0.6, 0.8, 1.0), (0.2, 0.4, 0.6, 0.8), (1, 2, 3, 4, 5)
TARGET = 0.9  # accuracy a High band must reach
MODERATE_SHARE = 0.6


def _is_high(row: dict, share: float, margin: float, criteria: int) -> bool:
    return not row["vetoes"] and row["share"] >= share and row["margin"] >= margin and row["criteria"] >= criteria


def tune(rows: list[dict]) -> dict:
    """The widest High band that is right at least TARGET of the time and holds no child outside the cards."""
    if any(r["split"] != "tune" for r in rows):
        raise ValueError("thresholds are tuned on the tune split only")
    options = []
    for cut in itertools.product(SHARES, MARGINS, CRITERIA):
        high = [r for r in rows if _is_high(r, *cut)]
        if not high:
            continue
        right = sum(map(correct, high)) / len(high)
        clean = right >= TARGET and all(r["expected"] for r in high)
        # clean cuts first, the widest of them; among equals the strictest
        options.append(((clean, len(high) if clean else right, cut), cut))
    share, margin, criteria = max(options)[1] if options else (1.0, 0.8, 5)

    bands: dict[str, list[dict]] = {"high": [], "moderate": [], "low": []}
    for r in rows:
        if _is_high(r, share, margin, criteria):
            bands["high"].append(r)
        else:
            moderate = r["status"] == "ok" and r["supported"] and r["none_fits"] <= 0.5 and r["share"] >= MODERATE_SHARE
            bands["moderate" if moderate else "low"].append(r)
    return {
        "high": {"share": share, "margin": margin, "criteria": criteria},
        "moderate": {"share": MODERATE_SHARE},
        "accuracy": {b: round(sum(map(correct, g)) / len(g), 3) if g else None for b, g in bands.items()},
        "counts": {b: len(g) for b, g in bands.items()},
    }
