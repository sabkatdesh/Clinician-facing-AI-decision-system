"""One list of findings with ids, built by code. "Not assessed" is left out, never read as absent.

No name, contact or hospital number goes in: this is what the retrieval and differential prompts are made from.
"""

from __future__ import annotations

import re

from app.errors import NoFindings
from app.retrieval.v2.models import Findings

VITALS = {
    "temperature_c": "Temperature {} C",
    "heart_rate": "Heart rate {}/min",
    "respiratory_rate": "Respiratory rate {}/min",
    "spo2": "SpO2 {}%",
    "bp_systolic": "Systolic blood pressure {} mmHg",
    "bp_diastolic": "Diastolic blood pressure {} mmHg",
    "weight_kg": "Weight {} kg",
    "height_cm": "Height {} cm",
    "muac_cm": "Mid-upper arm circumference {} cm",
}
_AGE = re.compile(r"^(?:(\d+)\s*y)?\s*(?:(\d+)\s*mo)?$", re.IGNORECASE)


def age_in_months(intake_text: str) -> int | None:
    """The age the intake form printed: `PATIENT: name, 1y 6mo, female`."""
    line = next((x for x in intake_text.splitlines() if x.startswith("PATIENT:")), "")
    for part in line.removeprefix("PATIENT:").split("|")[0].split(","):
        match = _AGE.match(part.strip())
        if match and any(match.groups()):
            return int(match[1] or 0) * 12 + int(match[2] or 0)
    return None


def _from_text(exam_text: str) -> list[tuple[str, str]]:
    """A free-text examination: one finding per line. The form's own "Absent" and "Not assessed" are read."""
    out = []
    for line in exam_text.splitlines():
        line = line.strip().removeprefix("- ").strip()
        if not line or (line.endswith(":") and line.isupper()):
            continue
        label, _, value = line.partition(": ")
        if value.lower() == "not assessed":
            continue
        out.append((label, "absent") if value.lower() == "absent" else (line, "present"))
    return out


_NOT_FOUND = ("normal", "negative", "nil")
_SPEAKS_OF_NORMAL = re.compile(r"(?i)\b(normal|negative)\b")
_MEASUREMENTS = ("nutrition.muac",)  # a number, not a sign that is there


def _from_answers(answers: list[dict]) -> list[tuple[str, str, str]]:
    """Answers to the targeted questions. "Not available" and "awaiting" say nothing about the child."""
    rows = []
    for a in answers:
        if a["status"] in ("present", "absent"):
            rows.append((a["claim"], a["status"], "answer"))
        elif a["status"] == "value" and not a.get("result"):  # a known test's result is a lab row
            # "normal" typed for a test means the claim was not found; unless the claim is about being normal
            if a["value"].strip().lower() in _NOT_FOUND and not _SPEAKS_OF_NORMAL.search(a["claim"]):
                rows.append((a["claim"], "absent", "answer"))
            else:
                rows.append((f"{a['claim']}: {a['value']}", "value", "answer"))
    return rows


def build_findings(
    intake: dict,
    exam_findings: list[dict] | None,
    exam_text: str,
    intake_text: str,
    answers: list[dict] | None = None,
    labs: list[str] | None = None,
) -> dict:
    rows: list[tuple[str, str, str]] = []  # text, status, origin
    complaints = [c.strip() for c in intake.get("complaints") or [] if c.strip()]
    rows += [(c, "present", "complaint") for c in complaints]
    rows += [(f["text"].strip(), f["status"], "intake") for f in intake.get("findings") or [] if f["text"].strip()]
    vitals = {k: v for k, v in (intake.get("vitals") or {}).items() if k in VITALS and v is not None}
    rows += [(VITALS[k].format(f"{v:g}"), "value", "vital") for k, v in vitals.items()]
    if exam_findings:
        for f in exam_findings:
            value = f" ({f['value']})" if f.get("value") else ""
            status = "value" if f.get("code") in _MEASUREMENTS else f["status"]
            rows.append((f"{f['system']}: {f['label']}{value}", status, "exam"))
    else:
        rows += [(text, status, "exam") for text, status in _from_text(exam_text or "")]
    rows += _from_answers(answers or [])  # after the rest, so earlier ids stay the same from round to round
    rows += [(text, "value", "lab") for text in labs or []]
    if not rows:
        raise NoFindings("no finding to work from")
    seen: set[tuple[str, str]] = set()
    items = []
    for text, status, origin in rows:
        if (text.lower(), status) not in seen:
            seen.add((text.lower(), status))
            items.append({"id": f"f{len(items) + 1}", "text": text, "status": status, "origin": origin})
    printed = age_in_months(intake_text or "")
    return {
        "age_months": intake.get("age_months") if printed is None else printed,
        "sex": intake.get("sex"),
        "complaint": "; ".join(complaints),
        "vitals": vitals,
        "items": items,
    }


def retrieval_findings(findings: dict) -> Findings:
    """The shape retrieval v2 takes, as the M05 vignettes had it: complaint, positives, negatives, vitals apart."""
    rest = [i for i in findings["items"] if i["origin"] not in ("complaint", "vital")]
    return Findings(
        complaint=findings["complaint"],
        age_months=findings["age_months"],
        sex=findings["sex"],
        positives=[i["text"] for i in rest if i["status"] in ("present", "value")],
        negatives=[i["text"] for i in rest if i["status"] == "absent"],
        vitals=findings["vitals"],
    )
