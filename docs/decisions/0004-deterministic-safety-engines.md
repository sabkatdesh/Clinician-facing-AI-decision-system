# 0004: Deterministic safety engines

- **Status:** accepted
- **Date:** 2026-12-21
- **Deciders:** Sabkat Desh

## Context
LLMs make arithmetic and recall errors. In pediatric dosing such an error can kill.

## Decision
Four rule-based engines, with no LLM inside them:
- **Dosing:** weight and age based, max-dose caps, fluids.
- **Interactions:** drug–drug and drug–allergy, against a local formulary.
- **Red flags:** IMCI danger signs. These always alert, whatever the AI says.
- **Vitals:** age-specific normal ranges.

The LLM may *propose* a drug. The engine computes the dose and can block the proposal.

## Consequences
- The engines need their own unit tests with clinician-checked cases.
- Their tables need versioning and an owner.
