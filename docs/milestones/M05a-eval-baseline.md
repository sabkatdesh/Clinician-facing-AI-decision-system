# M05a: Eval harness, datasets, baseline

- **Status:** verifying (owner review open)
- **Version / stage:** V1 · knowledge
- **Branch:** `m05-retrieval-eval`
- **Depends on:** M04a
- **Plan reference:** [M05 shared design](M05-retrieval-eval.md)

## Goal
An eval harness measures today's search on a provisional, unapproved eval set of 42 diseases.

## Steps
**M05a**
1. Docs: split M05 into M05a/M05b files with this design and checklist; roadmap; CLAUDE.md current milestone.
2. Tests, then `datasets.py`, `metrics.py`, `report.py`, `validate-datasets`; `test_no_book_content` covers `eval/datasets/judge`.
3. `fact-drafter` agent; batch of 10; stop with token use; then the other 32; anchoring pass; validation.
4. Tests, then the baseline system; run it; **show the numbers**.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| A1 | Dataset format strict | `tests/eval/test_datasets.py::test_dose_fact_needs_values`, `::test_stale_card_hash_stops`, `::test_unknown_anchor_fails`, `::test_approved_needs_name` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| A2 | No copied text in datasets | `tests/eval/test_datasets.py::test_copied_sentence_fails`; `python -m eval.run validate-datasets` | 0 problems on real files | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected); `validate-datasets`: no problems (42 diseases) |
| A3 | Metrics correct | `tests/eval/test_metrics.py::test_recall_at_k`, `::test_fidelity`, `::test_dose_value_missing_is_miss`, `::test_noise_ratio`, `::test_wilson_ci`, `::test_unlicensed_counted` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| A4 | Results and diff | `tests/eval/test_report.py::test_diff_same_dataset_only`, `::test_hard_zero_exit_code`, `::test_no_text_in_result` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| A5 | Refuses main | `tests/eval/test_systems.py::test_main_url_refused` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| A6 | Baseline recorded | `python -m eval.run retrieval --system baseline` | result file committed, numbers shown before any v2 code | run on all 42: `eval/results/2026-12-29-24051ce-retrieval-baseline.md`; candidate recall@8 0.397, fact 0.668, dose 0.662, noise 0.800, unlicensed 5,895. Commit waits for the owner |

## Definition of done
- [ ] Every low-level check has evidence
- [ ] Tests added and passing: `python -m pytest`
- [ ] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-29: plan approved. Started.
- 2026-12-29: harness, tests and `fact-drafter` / `fact-anchorer` agents done. First batch of 10 diseases drafted and
  anchored: 327 facts, 50 queries, 30 findings vignettes, plus 15 outside-knowledge-base vignettes. All `draft`.
  Baseline (10 diseases): candidate recall@8 0.433, fact recall 0.599, dose recall 0.533 (as the pipeline queries
  today: 0.208 / 0.013), noise 0.781, abstention 0.000, unlicensed items served 1575. Hard zeros fail, as expected
  for today's search. Claude usage about 2.1M subagent tokens for 10, so about 6.8M for the other 32 (above the plan's
  5-8M total). Bedrock: Titan embeddings only, under 0.01 USD.
  Deviations from the plan: section anchors are derived from each fact's `source` at run time, not stored; the
  tune/test split is computed from the id, not stored; queries and vignettes are one file per disease.
  Ruff and ruff format pass; `tsc` and dev integration tests not run yet.
  Stopped here to ask about the other 32.
- 2026-12-29: all 42 diseases drafted and anchored (1,339 facts, 308 dose; 210 queries; 141 vignettes). Baseline rerun.
  A1-A6 have evidence. Open: owner review, commit.
