# 0022: Lab and vital reference ranges are a cited data file applied by code

- **Status:** proposed
- **Date:** 2026-12-30
- **Deciders:** owner

## Context
The vital-sign hints used one adult range for every age (SpO2 85% got no warning), and lab results were free text.
ADR 0004 forbids the model from computing limits. Our books cover only part of what is needed.

## Decision
- `app/clinical/ranges.yaml` holds each test: units with factors, a possible span, and age bands with source and page.
  `app/clinical/ranges.py` converts and flags. No model, no interpolation; a test or age with no band gets no flag.
- Every band is `provisional` until the pediatrician signs it.
- Respiratory rate under 5 years uses the IMCI fast-breathing limits, not the textbook normal range.
- The screens read the ranges from `GET /reference-ranges`; the server works out every flag again.
- A result reaches the diagnosis as one finding, "Haemoglobin 8 g/dL (below the range for age)". "Not available"
  and "awaiting" never become findings.

## Alternatives considered
- Ranges in the frontend: two places would compute flags.
- A database table: needs a migration and an editor for about 20 rows that change with a release.
- Fill gaps from general knowledge: an uncited number is a hard-zero failure.

## Consequences
- Most chemistry tests show "No sourced range" until the pediatrician gives ranges with sources.
- Neutrophil % has no child range: the book table used gives cord blood and adults only.
- A new range is a data change with a source and page; `tests/clinical/test_ranges.py` checks the citation.
