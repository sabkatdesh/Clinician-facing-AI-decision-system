"""How often the judge disagrees with the pediatrician. Until it is <= 10% every judged number is `uncalibrated`."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

MAX_DISAGREEMENT = 0.10


def disagreement(claims: Path, labels: Path) -> tuple[int, int] | None:
    """(claims where the judge differs from the doctor, claims labelled). None while nobody has labelled."""
    if not claims.exists() or not labels.exists():
        return None
    data = yaml.safe_load(labels.read_text(encoding="utf-8")) or {}
    if not data.get("approved_by"):
        return None
    judged = {}
    for line in claims.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        judged[row["id"]] = row["judge"]
    pairs = [
        (judged[x["claim_id"]], x["label"] == "supported") for x in data.get("labels", []) if x["claim_id"] in judged
    ]
    return (sum(a != b for a, b in pairs), len(pairs)) if pairs else None
