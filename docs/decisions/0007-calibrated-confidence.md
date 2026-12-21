# 0007: Calibrated confidence

- **Status:** accepted
- **Date:** 2026-12-21
- **Deciders:** Sabkat Desh

## Context
The current CRAG loop trusts the LLM's self-reported confidence against a 0.90 threshold. Self-reported LLM confidence correlates poorly with accuracy: one JMIR 2025 study found r = −0.40.

## Decision
Confidence will come from:
- **self-consistency:** run the same question several times and measure agreement;
- **token probabilities**;
- **rules:** the top-2 diagnoses are close, or the card's criteria are not met.

The threshold is tuned on the gold set, not guessed. When confidence is low, the system asks for specific missing data, or hands the decision to the doctor.

## Consequences
- More LLM calls per case, so cost and latency must be watched.
- The gold set must exist before tuning.
