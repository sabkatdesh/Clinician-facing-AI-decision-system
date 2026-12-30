"""What to ask the doctor when confidence is not high (M06b).

A question is a card claim of one of the top two conditions that no finding answers and that a sample named as
missing. Code writes it; no model does. An answer of "not available" or "awaiting" is never asked again and never
counts as absent.
"""

from __future__ import annotations

import re

MAX_ITEMS = 5
MAX_ROUNDS = 2
# what the doctor can check now comes first; a test result is asked only as "if already done"
ORDER = ("diagnostic_criteria", "clinical_features", "required_exams", "investigations")

# A claim is quoted, never turned into a question by guessing its grammar (R36). These are not about one child:
# instructions, rules and statistics. The cards they come from are M04b's to reword.
_NOT_ABOUT_THE_CHILD = re.compile(r"(?i)\bshould\b|\bmust be\b|^history\b|\bper ?cent\b|\d\s?% of\b|\bincidence\b")
_LIMIT = re.compile(
    r"(?i)([<>≥≤]|\b(more than|less than|above|below|over|under|at least)\b)\s*\d"
    r"|\d\s*(/min\b|per minute|g/dl|gm/dl|mmol|mg/dl|°\s?[CF]|%|mm\b|cm\b)"
)
_OTHER_FLUID = re.compile(r"(?i)\b(CSF|urine|urinary|stool|pleural|synovial|ascitic)\b")
# names a known test but means another one, or a sign to look for
_NOT_THAT_TEST = re.compile(r"(?i)glucose-6|\bG6PD\b|\bdirect|\bconjugated|electrophoresis|\bsigns of\b|rachitic")
_TESTS = {  # code in app/clinical/ranges.yaml -> how a claim names it
    "hb": r"(?i:h(a)?emoglobin\b)|\bHb\b",
    "hct": r"(?i)h(a)?ematocrit",
    "wbc": r"(?i)white (blood )?cell count|\bWBC\b|leu[ck]ocyte count",
    "platelets": r"(?i)platelet",
    "esr": r"\bESR\b",
    "crp": r"\bCRP\b|(?i:c-reactive)",
    "glucose": r"(?i)glucose|blood sugar",
    "sodium": r"(?i)sodium|natr(a)?emia",
    "potassium": r"(?i)potassium|kal(a)?emia",
    "calcium": r"(?i)calcium|calc(a)?emia",
    "creatinine": r"(?i)creatinine",
    "bilirubin": r"(?i)bilirubin",
    "dengue_ns1": r"\bNS1\b",
    "malaria_rdt": r"(?i)rapid[^.]*malaria|malaria[^.]*rapid",
}
# signs are asked as signs; only these fields speak of a result
_LAB_FIELDS = ("diagnostic_criteria", "investigations", "required_exams")


def observable(claim: str) -> bool:
    return not _NOT_ABOUT_THE_CHILD.search(claim)


def has_limit(claim: str) -> bool:
    """The claim states a number. No code adjusts it to the child's age, so the screen says so."""
    return bool(_LIMIT.search(claim))


def lab_code(field: str, claim: str) -> str | None:
    """The one known blood test the claim is about, else None and the result is typed as text."""
    if field not in _LAB_FIELDS or _OTHER_FLUID.search(claim) or _NOT_THAT_TEST.search(claim):
        return None
    found = [code for code, pattern in _TESTS.items() if re.search(pattern, claim)]
    return found[0] if len(found) == 1 else None


def _words(text: str) -> str:
    return " ".join(text.casefold().split())


def select(differential: dict, answer_log: list[dict]) -> list[dict]:
    asked_ids = {a["item_id"] for a in answer_log}
    asked_words = {_words(a["claim"]) for a in answer_log}
    top = (differential.get("ranked") or [])[:2]
    listed: dict[str, int] = {}
    for disease in top:
        for words in {_words(c["claim"]) for c in disease["missing"]}:
            listed[words] = listed.get(words, 0) + 1

    found = []
    for rank, disease in enumerate(top):
        own = []
        for claim in disease["missing"]:
            item_id, words = f"{disease['slug']}:{claim['claim_id']}", _words(claim["claim"])
            new = item_id not in asked_ids and words not in asked_words
            if claim["field"] in ORDER and new and observable(claim["claim"]):
                item = {"item_id": item_id, "slug": disease["slug"], "name": disease["name"], **claim,
                        "question": f"The card for {disease['name']} says: {claim['claim']}",
                        "has_limit": has_limit(claim["claim"])}  # fmt: skip
                own.append((ORDER.index(claim["field"]), words, item))
        # what both conditions share cannot separate them, so it goes last; otherwise they take turns
        turn = {False: 0, True: 0}
        for field, words, item in sorted(own, key=lambda x: x[0]):
            shared = listed[words] > 1
            found.append(((shared, turn[shared], field, rank), words, item))
            turn[shared] += 1

    out, seen, tests = [], set(), set()
    for _, words, item in sorted(found, key=lambda x: x[0]):
        if words not in seen:
            seen.add(words)
            code = lab_code(item["field"], item["claim"])
            out.append({**item, "lab": None if code in tests else code})  # a test is entered once
            tests.add(code)
    return out[:MAX_ITEMS]
