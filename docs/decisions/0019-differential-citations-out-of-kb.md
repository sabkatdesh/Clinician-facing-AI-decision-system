# 0019: The differential: ids only, checked by code; unsourced names kept apart

- **Status:** proposed
- **Date:** 2026-12-29
- **Deciders:** Sabkat Desh (owner)

## Context
Until M06 the model wrote the diagnosis from memory and cards were read afterwards. Every recommendation must carry its
source, and the system covers only some conditions, so it must also say what it cannot.

## Decision
- Retrieval picks candidate cards first. The model gets finding ids and claim ids and returns ids only; code prints the
  card's claim and source. No dose text goes into the prompt.
- Code drops a link it cannot stand behind (unknown id, claim of another card, no citation, absent finding used as
  support) and counts why. A disease with no support stays visible, marked.
- Code removes claims that state another age group before the model or the doctor sees them. Danger signs written for
  under-fives stay for older children.
- **Exception to the citation rule:** up to 3 dangerous condition names per sample that are not among the cards are
  shown in a separate box marked "not from our sources", with the findings that led to them, without advice or doses.
  They never enter the ranking.
- Measured vitals are passed to the model as numbers. The model is told to use only limits a claim states; no code or
  model decides that a value is abnormal as a safety rule (ADR 0004).

## Alternatives considered
- Model writes text with citations: citations cannot be checked and doses can leak in.
- No unsourced names: an out-of-scope child would get only wrong in-scope names.
- Hiding a disease with no supported link: hides a possibility from the doctor.

## Consequences
- A shown claim is real and sourced. It is **not** proven that the finding matches it (R33).
- Out-of-scope cases are not always detected (R32).
- The age filter reads claim wording, so an age mentioned mid-sentence is not applied (R34).
