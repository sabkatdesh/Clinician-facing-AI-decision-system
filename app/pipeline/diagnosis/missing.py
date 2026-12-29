"""What to ask the doctor when confidence is not high (M06b).

A question is a card claim of one of the top two conditions that no finding answers and that a sample named as
missing. Code writes it; no model does. An answer of "not available" or "awaiting" is never asked again and never
counts as absent.
"""

from __future__ import annotations

MAX_ITEMS = 5
MAX_ROUNDS = 2
# what the doctor can check now comes first; a test result is asked only as "if already done"
ORDER = ("diagnostic_criteria", "clinical_features", "required_exams", "investigations")


def _question(field: str, claim: str) -> str:
    if field == "investigations":
        return f"If already done, what did it show? {claim}"
    if field == "required_exams":
        return f"Please examine, if you can: {claim}"
    return f"Is this true for this child? {claim}"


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
            if claim["field"] in ORDER and item_id not in asked_ids and words not in asked_words:
                item = {"item_id": item_id, "slug": disease["slug"], "name": disease["name"], **claim,
                        "question": _question(claim["field"], claim["claim"])}  # fmt: skip
                own.append((ORDER.index(claim["field"]), words, item))
        # what both conditions share cannot separate them, so it goes last; otherwise they take turns
        turn = {False: 0, True: 0}
        for field, words, item in sorted(own, key=lambda x: x[0]):
            shared = listed[words] > 1
            found.append(((shared, turn[shared], field, rank), words, item))
            turn[shared] += 1

    out, seen = [], set()
    for _, words, item in sorted(found, key=lambda x: x[0]):
        if words not in seen:
            seen.add(words)
            out.append(item)
    return out[:MAX_ITEMS]
