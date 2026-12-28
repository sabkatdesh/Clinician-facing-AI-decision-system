"""A card as text for people. Nothing is hidden; the label always says how it was made (ADR 0016)."""

from __future__ import annotations

from app.cards.schema import FIELD_NAMES, Card, Cite

LABEL = "Made with AI from the cited books. Not checked by a doctor."
STATUS = {"draft": "Draft, not checked yet", "ai_checked": "Checked by AI only"}


def _where(cites: list[Cite]) -> str:
    def one(c: Cite) -> str:
        extra = f", table {c.table}" if c.table else f", figure {c.figure}" if c.figure else ""
        return f"{c.source} p.{c.page}{extra}"

    return "; ".join(one(c) for c in cites)


def to_markdown(card: Card) -> str:
    out = [f"# {card.disease}", "", f"> {LABEL} Status: {STATUS[card.status]}.", ""]
    for name in FIELD_NAMES:
        out.append(f"## {name.replace('_', ' ').capitalize()}")
        claims = getattr(card, name).claims
        out += [f"- {c.text} [{_where(c.cites)}]" for c in claims] or ["not in sources"]
        out.append("")
    out.append("## Doses")
    for d in card.doses:
        more = [f"{k}: {v}" for k in ("route", "frequency", "duration", "max_dose", "limits") if (v := getattr(d, k))]
        out.append(f"- {d.drug} ({d.indication}): {d.printed}; {'; '.join(more)} [{_where(d.cites)}]")
    out += [] if card.doses else ["not in sources"]
    if card.conflicts:
        out += ["", "## Sources disagree"]
        for conflict in card.conflicts:
            out.append(f"- {conflict.topic}")
            for p in conflict.positions:
                mark = " (preferred)" if p.id == conflict.preferred else ""
                out.append(f"  - {p.text} [{_where(p.cites)}]{mark}")
    if card.doctor_questions:
        out += ["", "## Questions for a doctor", *[f"- {q}" for q in card.doctor_questions]]
    return "\n".join(out) + "\n"
