# M05: Retrieval v2 + evaluation harness

- **Status:** planned
- **Version / stage:** V1 · knowledge
- **Branch:** `m05-retrieval-eval`
- **Depends on:** M04
- **Plan reference:** ADR 0010, 0011; `docs/evaluation/framework.md`; known-issues R2, R4–R7

## Goal
Retrieval is measurably "full and clean". Tier **T1 (retrieval-ready)** is reached on the 10-disease set, and an eval harness re-runs the numbers on every change.

## Out of scope
- Changing the diagnosis graph (M06).

## High-level checklist (what must be true)
- [ ] `app/retrieval/v2/`:
  - candidate-disease retrieval from structured findings (hybrid search over card clinical-feature fields + rerank, listwise in one call where needed);
  - card fetch **by ID**;
  - section fallback that returns full parent sections, metadata-filtered by `disease_id` / `section_type`.
- [ ] The old path (`chapters.py` hard-coded list, the old `search.py`) is retired or behind a flag with a removal date.
- [ ] `eval/` harness with:
  - datasets in `eval/datasets/`;
  - `python -m eval.run retrieval`;
  - results stored per commit, with a diff against the last baseline.
- [ ] Retrieval eval set: the pediatrician's "must-have facts" per disease + 5–10 queries per disease (see `docs/evaluation/gold-set-guide.md`).
- [ ] Deterministic metrics and RAGAS metrics are implemented (see the framework). The RAGAS judge is checked against pediatrician labels.
- [ ] Embedding model choice is benchmarked; the decision is recorded.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks: an LLM-judged metric can drift. Pin the judge model and prompt version.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Candidate-disease recall@8 ≥ 95% | `python -m eval.run retrieval` | |
| 2 | Must-have-fact recall ≥ 95% (card path 100%) | same | |
| 3 | Dose / table fact recall 100% | same | |
| 4 | Noise ratio ≤ 10% | same | |
| 5 | RAGAS faithfulness ≥ 0.95; judge–pediatrician disagreement ≤ 10% | same + judge calibration report | |
| 6 | p95 retrieval latency recorded | same | |
| 7 | Unit tests for fusion, filtering, parent expansion | `pytest tests/retrieval/` | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] Baseline eval results committed under `eval/results/`
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
