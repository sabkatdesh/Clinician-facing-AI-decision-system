# 0002: Two versions — V1 (Stage 1+2), V2 (Stage 3+4)

- **Status:** accepted
- **Date:** 2026-12-21
- **Deciders:** Sabkat Desh

## Context
Follow-up prediction (Stage 3) is the hardest and most novel part. It needs longitudinal data that does not exist yet, and it carries the highest regulatory risk.

## Decision
- **V1** = intake → exam → provisional diagnosis → investigation + supportive management, plus the case lifecycle with follow-up SOAP notes. It makes no predictions.
- **V2** = follow-up prediction and final diagnosis/management. It starts as a research track, and enters the product only after the entry criteria in `docs/plan/version-2-...md` are met.

## Consequences
- V1 must store every SOAP note and override in structured form. That is V2's data.
- No prediction features ship in V1.
