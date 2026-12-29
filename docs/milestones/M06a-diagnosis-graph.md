# M06a: Card-grounded diagnosis graph

- **Status:** verifying
- **Branch:** `m06-diagnosis-flow`
- **Plan reference:** [M06 shared design](M06-diagnosis-flow.md)

## Goal
A synthetic case runs on the new graph to HITL 3: cards are read before the differential, unsupported claims are dropped by code, an out-of-knowledge-base case says so, and the screens match.

## Steps
1. Docs: fill `M06-diagnosis-flow.md` (shared design), add M06a and M06b files, roadmap, CLAUDE.md current milestone.
2. Tests then code: findings, 1A schema, age. 3. Candidates, retry on abstain, throttling, `doses=False`.
4. Differential (fake model) and verifier. 5. Graph, state, resume types, API checks, old checkpoints, report.
6. Frontend. 7. Remove the old path. 8. Six real synthetic cases: **show the outputs and real cost, then stop for you.**
9. Tune run at n=1, browser e2e, docs, verify.

## Low-level checklist (how we prove it)
Offline tests use synthetic cases and a fake model.

| # | Check | Test or command | Evidence |
| --- | --- | --- | --- |
| A1 | Node names and order | `tests/pipeline/test_graph_structure.py::test_node_names`, `::test_order` | passed 2026-12-29 |
| A2 | Runs to HITL 3 and writes one report | `tests/pipeline/test_diagnosis_flow.py::test_reaches_hitl_3`, `::test_report_written_once` | passed 2026-12-29 |
| A3 | Findings: unassessed is not absent; no name in prompts; text-only fallback | `tests/pipeline/diagnosis/test_findings.py::test_unassessed_left_out`, `::test_no_identity`, `::test_text_only` | passed 2026-12-29 |
| A4 | Months survive; code wins over the LLM | `test_findings.py::test_age_months`; `frontend/tests/compose.test.ts` | passed 2026-12-29; `npm test` 6/6 |
| A5 | The LLM is asked for no id or timestamp (E6) | `tests/schemas/test_llm_schemas.py::test_no_ids_or_timestamps` | passed 2026-12-29 |
| A6 | One abstention is retried, two mean not in KB | `tests/pipeline/diagnosis/test_candidates.py::test_abstain_twice` | passed 2026-12-29 |
| A7 | No served cards is an error, not "not in KB" | `test_candidates.py::test_no_cards_is_config_error` | passed 2026-12-29 |
| A8 | No dose text in the prompt | `tests/pipeline/diagnosis/test_differential.py::test_prompt_has_no_doses` | passed 2026-12-29 |
| A9 | Unsupported claim dropped and counted | `tests/pipeline/diagnosis/test_verifier.py::test_unknown_claim_dropped`, `::test_claim_of_other_card_dropped`, `::test_absent_finding_cannot_support` | passed 2026-12-29 |
| A10 | A disease with no support left stays visible | `test_verifier.py::test_unsupported_disease_kept` | passed 2026-12-29 |
| A11 | Out-of-KB output is clear and complete | `test_diagnosis_flow.py::test_out_of_kb_output`, `::test_unsourced_names_stay_apart` | passed 2026-12-29 |
| A12 | Double resume and bad payload rejected | `tests/api/test_resume.py::test_second_resume_409`, `::test_hitl_3_payload_422`, `::test_hitl_4_removed` | passed 2026-12-29 |
| A13 | Redelivered answer not applied twice | `tests/pipeline/test_resume_idempotent.py` | passed 2026-12-29 |
| A14 | Old checkpoint: safe message, status untouched | `tests/pipeline/test_legacy_session.py::test_not_resumed`, `::test_not_closed` | passed 2026-12-29 |
| A15 | Routes and task names unchanged | `tests/api/test_routes_unchanged.py`, `tests/worker/test_task_names.py` (both unedited) | passed 2026-12-29 |
| A16 | Old path gone | `tests/test_import_hygiene.py::test_old_retrieval_removed` | passed 2026-12-29 |
| A17 | Six real cases shown to the owner | owner has seen outputs and cost | six cases reported; owner asked to continue |
| A18 | Browser e2e to HITL 3, one normal and one out-of-KB case | screenshots; one report row each | partly: both cases done with login and tables faked in memory; screenshots in the session only; before the R34 change |

**Every verification:** offline suite, `ruff check`, `ruff format --check`, `tsc`, `npm test`, `doctor.py` (Upstash FAIL is
expected), `-m integration tests/knowledge` on dev, live soak with the fake model on local Redis. E2e writes synthetic rows to the main clinical tables
through the existing test stack, which deletes them afterwards.

## Definition of done
- [x] Every low-level check has evidence (A18 with the limits noted)
- [x] Tests added and passing
- [x] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-29: plan approved. Started.
- 2026-12-29: graph, findings, candidates, differential, verifier, report, resume checks, legacy guard and screens built;
  old retrieval, CRAG and 1C-i/1C-ii removed. Offline: 490 passed, 68 skipped; ruff clean; `tsc` and 6 frontend tests pass.
  Deviations from the plan: the differential builds its own prompt (no doses, no conflicts) instead of
  `render(doses=False)`; a case with no supporting link is labelled, not removed.
  Six synthetic tune-split cases on the real models (n=5, $0.12 in total, about $0.02 and 70 s a case; report in the
  git-ignored `data/eval/m06-first-cases.md`). Top-1 right on 4 of 4 cases with a card. One of 2 outside cases was
  `not_in_kb`; the other ranked thalassemia 5 of 5 while only the unsourced box named leukaemia. Many links are weak or
  wrong although the claim exists, and the screen is too long (up to 50 danger-sign claims, 10 near-duplicate outside
  names). Waiting for the owner before the tune run. Not yet checked: browser e2e, live soak, dev-database tests.
- 2026-12-29: screen folded (one-sample links, danger signs, extra names). Fixed: an absent finding could read as two
  negatives (1A now names the sign alone; the differential prompt defines `[absent]`, `differential-2`). Tune split,
  n=1, findings taken straight from the vignettes (1A and 1B skipped), 59 cases, $0.25: 52 in the cards: expected
  disease in the 8 candidates 50, top-1 47, top-3 48, none refused; 7 outside: 4 `not_in_kb`, 2 ranked nothing, 1
  ranked a wrong disease (the leukaemia-like one). Diagnosis step p50 38 s, p95 60 s. Vignettes and cards share
  sources, so this favours the system. M06 spend so far $0.37.
- 2026-12-29: browser e2e on a local-only server (real API, graph, cards and models; login, clinical tables, checkpoints
  and queue faked in memory, so nothing was written to the main project). Meningitis-like case: intake form, HITL 1-3,
  `confirmed` report, expected disease first. Appendicitis-like case: banner "none of these may explain the findings",
  appendicitis in the unsourced box, `incorrect` report. Both cases were started and, for the second, answered up to
  HITL 3 through the API, not only by clicks. Screenshots are in the session only. Live tests on the real database with
  the fake model and local Redis: soak and worker-kill passed; `test_db_drop` failed because it still returned no 1A
  object, was updated, and passed. Not run: dev-database integration tests, `doctor.py`, `/milestone-verify`.
- 2026-12-29: R34: claims that state another age group are removed in `candidate_node` (`ages.py`); on the 42 cards, 55
  of 2577 claims for a 5-month-old. Verification: offline 522 passed, 68 skipped; ruff and format clean; `tsc`, `npm
  test` 6/6; `-m integration tests/knowledge` on dev 67 passed, 1 skipped; `doctor.py` all PASS except Upstash (expected);
  A1-A16 named tests pass. Docs: overview, env, app/CLAUDE.md, ADR 0019 (proposed). The model was not re-run after the
  age filter. Next: owner review, then M06b.
- 2026-12-29: the M06b verification re-ran the offline, dev-database and live tests; A1-A16 are in the offline suite (pass).
