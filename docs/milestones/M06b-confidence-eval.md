# M06b: Confidence, targeted HITL 3b and the diagnosis eval

- **Status:** planned
- **Branch:** `m06-diagnosis-flow`
- **Plan reference:** [M06 shared design](M06-diagnosis-flow.md)

## Goal
Confidence comes from samples and card rules, low confidence asks targeted questions, and the diagnosis eval measures it against a no-RAG baseline.

## Steps
10. Eval harness and datasets, then the baseline. 11. Confidence and 3b with a fake model, graph loop, 3b screen.
12. n=5 on tune; set thresholds; choose 3 or 5. 13. Test once, report, e2e with 3b, docs, verify.

## Low-level checklist (how we prove it)
Offline tests use synthetic cases and a fake model.

| # | Check | Test or command | Evidence |
| --- | --- | --- | --- |
| B1 | Majority of samples needed | `test_differential.py::test_majority_needed` | |
| B2 | Bands and their vetoes | `tests/pipeline/diagnosis/test_confidence.py::test_bands`, `::test_never_high_when_weak` | |
| B3 | Low confidence asks a targeted question | `test_diagnosis_flow.py::test_low_confidence_asks`; `test_missing.py::test_separates_top_two` | |
| B4 | Loop stops after 2 rounds whatever the model says | `test_diagnosis_flow.py::test_two_rounds_at_most` | |
| B5 | "Not available" is not absent and not asked again | `test_missing.py::test_not_available` | |
| B6 | Answer ids must match the open question | `tests/api/test_resume.py::test_3b_unknown_item_422` | |
| B7 | Metrics correct; test split refuses tuning | `tests/eval/test_diagnosis.py::test_metrics`, `::test_ece`, `::test_tuning_refuses_test_split` | |
| B8 | Diagnosis eval, system and baseline | `python -m eval.run diagnosis ...`; report committed; 0 uncited, 0 dose text | |
| B9 | n chosen from data | n=1, 3, 5 table in the report | |
| B10 | Latency and cost per case; total at most 4 USD | report and ledger | |
| B11 | Browser e2e through 3b and HITL 3 | screenshots | |

**Every verification:** offline suite, `ruff check`, `ruff format --check`, `tsc`, `npm test`, `doctor.py` (Upstash FAIL is
expected), `-m integration tests/knowledge` on dev, live soak with the fake model on local Redis. E2e writes synthetic rows to the main clinical tables
through the existing test stack, which deletes them afterwards.

## Definition of done
- [ ] Every low-level check has evidence
- [ ] Tests added and passing
- [ ] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-29: plan approved. Not started.
