# M08: Offline clinical evaluation of diagnosis (gate)

- **Status:** planned
- **Version / stage:** V1 · Stage 1 gate
- **Branch:** `m08-clinical-eval`
- **Depends on:** M06, M07; the 50 gold cases from the pediatrician
- **Plan reference:** ADR 0011; `docs/evaluation/framework.md`; plan V1 § Evaluation and launch criteria

## Goal
An evidence report that answers one question: is diagnosis support at **T2 (offline clinical-grade)** on the 50-case Bangladeshi pediatric gold set, and is it better than the same LLM without RAG?

## Out of scope
- Silent mode and the live pilot (they need RBAC, audit and ethics approval, which come after M08).

## High-level checklist (what must be true)
- [ ] 50 gold cases (10 diseases × 5) are written and locked by the pediatrician. No tuning on the test split.
- [ ] The system and the no-RAG baseline both run on all 50 cases.
- [ ] All T2 metrics are computed with confidence intervals.
- [ ] The pediatrician reviews every miss, classified as knowledge gap / retrieval / reasoning / input.
- [ ] A report is written in `docs/evaluation/reports/M08-diagnosis-eval.md`.
- [ ] The owner confirms or adjusts the T2 thresholds (ADR 0011 becomes accepted).

## Design (filled in during plan mode, before coding)
- Approach: split the gold set into a tuning split and a locked test split before any tuning.
- Files to change:
- Decisions taken (link ADRs): 0011
- Risks: 50 cases give wide confidence intervals. State them; don't over-claim.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Must-not-miss recall 100% | `python -m eval.run diagnosis --split test` | |
| 2 | Top-3 accuracy ≥ 90% | same | |
| 3 | Zero uncited claims | same | |
| 4 | ECE ≤ 0.10 | same | |
| 5 | Beats the no-RAG baseline | `--baseline` run | |
| 6 | Error review complete | report section | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Report written; the gate passes, or a fix list feeds back into M04–M06
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] Owner and pediatrician reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
