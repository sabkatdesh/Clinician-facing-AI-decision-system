# M06b: Confidence, targeted HITL 3b and the diagnosis eval

- **Status:** verifying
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
| B1 | Majority of samples needed | `test_differential.py::test_majority_needed` | passed 2026-12-29 |
| B2 | Bands and their vetoes | `tests/pipeline/diagnosis/test_confidence.py::test_bands`, `::test_never_high_when_weak` | passed 2026-12-29 |
| B3 | Low confidence asks a targeted question | `test_diagnosis_flow.py::test_low_confidence_asks`; `test_missing.py::test_separates_top_two` | passed 2026-12-29 |
| B4 | Loop stops after 2 rounds whatever the model says | `test_diagnosis_flow.py::test_two_rounds_at_most` | passed 2026-12-29 |
| B5 | "Not available" is not absent and not asked again | `test_missing.py::test_not_available` | passed 2026-12-29 |
| B6 | Answer ids must match the open question | `tests/api/test_resume.py::test_3b_unknown_item_422` | passed 2026-12-29 (5 bad payloads) |
| B7 | Metrics correct; test split refuses tuning | `tests/eval/test_diagnosis.py::test_metrics`, `::test_ece`, `::test_tuning_refuses_test_split` | passed 2026-12-29 |
| B8 | Diagnosis eval, system and baseline | `python -m eval.run diagnosis ...`; report committed; 0 uncited, 0 dose text | [report](../evaluation/reports/M06-diagnosis.md) written, not committed yet; test split 82 cases: 0 uncited, 0 dose text |
| B9 | n chosen from data | n=1, 3, 5 table in the report | table in the report; n=3 |
| B10 | Latency and cost per case; total at most 4 USD | report and ledger | report: p50 43 s, p95 57 s, about 0.011 USD a case a round; 2.49 USD in the ledger |
| B11 | Browser e2e through 3b and HITL 3 | screenshots | partly: meningitis-like case in the browser pane through 3b (answered by clicks) and HITL 3 (signed), one `confirmed` report row; started through the API; login and tables faked in memory; screenshots in the session only |

**Every verification:** offline suite, `ruff check`, `ruff format --check`, `tsc`, `npm test`, `doctor.py` (Upstash FAIL is
expected), `-m integration tests/knowledge` on dev, live soak with the fake model on local Redis. E2e writes synthetic rows to the main clinical tables
through the existing test stack, which deletes them afterwards.

## Definition of done
- [x] Every low-level check has evidence (B11 with the limits noted)
- [x] Tests added and passing
- [x] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-29: plan approved. Not started.
- 2026-12-29: eval harness, no-RAG baseline, confidence bands, 3b loop and screen built. Two changes not in the plan:
  `doses.py` (the first tune run showed 23 texts with a treatment amount) and questions that take turns between the top
  two (in the browser all five came from one disease). The second came after the test split run; it changes only the
  questions, which the eval does not score. n=3 chosen on tune; test run once ([report](../evaluation/reports/M06-diagnosis.md)).
  Found on the way and fixed: `stage_1b` printed an emoji and failed with redirected output on Windows (E17).
- 2026-12-29: `/milestone-verify`. Offline 559 passed, 68 skipped; ruff and format clean; `tsc`, `npm test` 6/6;
  `-m integration tests/knowledge` on dev 67 passed, 1 skipped; `-m live` on local Redis with the fake model 3 passed
  (a first try failed: the machine had no network); `doctor.py` all PASS except Upstash (expected). One `ValidationError`
  in `stage_1a` during the browser run was not reproduced (E19). Not marked done: owner review is open, and no doctor has
  approved the cards, vignettes, must-not-miss list or thresholds. Spend 2.49 of 4 USD.
- 2026-12-29: AI code review of the M06 diff (not the owner's review). Fixed, each with a failing test first: the HITL 1
  and 2 nodes still printed emoji and model text; a covered condition named outside the list was hidden even when not
  ranked; test questions accepted "yes", which recorded the card claim as true; per-hour treatment rates passed the dose
  filter. Offline 568 passed. The stored test-split replies re-score to the same numbers.
- 2026-12-29: browser check after the fixes: a burn case (no card) reached HITL 3 with "no condition in our sources",
  unsourced names apart, and no confidence line; not signed. Port 8000 was reserved by Windows, so the local test server
  ran on 8100 with a temporary proxy change. Login, tables and queue faked as before.
