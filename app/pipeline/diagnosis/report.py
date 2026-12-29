"""The final_reports row, from the doctor's decision and the verified differential. No model writes any of it."""

from __future__ import annotations


def _evidence(links: list[dict]) -> list[str]:
    return [f"{x['finding']} — {x['claim']} ({'; '.join(x['sources'])})" for x in links]


def to_report(differential: dict, decision: dict, *, rounds: int = 0, confidence: dict | None = None) -> dict:
    ranked = differential.get("ranked") or []
    kind = decision["decision"]
    chosen = next((d for d in ranked if d["slug"] == decision.get("slug")), None) if kind == "confirm" else None
    if chosen:
        name, verdict = chosen["name"], "confirmed" if chosen is ranked[0] else "incorrect"
    elif kind == "other":
        name, verdict = decision["diagnosis_text"], "incorrect"
    else:
        name, verdict = "Undetermined", "uncertain"
    danger = [
        f"{x['name']}: {x['claim']} ({'; '.join(x['sources'])})"
        for x in differential.get("danger_signs") or []
        if chosen and x["slug"] == chosen["slug"]
    ]
    return {
        "verdict": verdict,
        "final_diagnosis": name,
        # how often this band was right in tuning, for the system's top; the column is NOT NULL
        "final_diagnosis_confidence": (confidence or {}).get("accuracy") or 0.0,
        "validated_primary_diagnosis": ranked[0]["name"] if ranked else None,
        "corrected_diagnosis": name if verdict == "incorrect" else None,
        "clinical_reasoning_summary": None,
        "supporting_evidence": _evidence(chosen["supports"]) if chosen else [],
        "against_evidence": _evidence(chosen["against"]) if chosen else [],
        "required_tests": None,
        "red_flags": danger or None,
        "doctor_confirmed": kind != "undetermined",
        "doctor_final_note": decision.get("note") or None,
        "total_crag_attempts": rounds + 1,
    }
