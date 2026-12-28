# 0017: Card format and copy rule

- **Status:** accepted
- **Date:** 2026-12-28
- **Deciders:** Sabkat Desh

## Context
Cards must be cited, checkable by code and free of copied wording (ADR 0008).

## Decision
- A card is a strict Pydantic model (`app/cards/schema.py`): short claims, each with at least one citation; structured
  doses and conflicts; `not_in_sources` instead of an empty guess.
- Source priority is BD guideline, then WHO, then Step on to Paediatrics, then Nelson. Both positions stay on the card.
- A claim that shares 10 or more consecutive words with a cited page is redrafted.
- A dose is copied as printed and is never calculated or converted.

## Alternatives considered
- Free-text fields: cannot be checked claim by claim.
- A semantic similarity test for copying: harder to explain and tune than a word run.

## Consequences
- The 10-word limit is checked on the two pilot cards before it is fixed.
