# M05b: Retrieval v2, benchmark, judge, T1

- **Status:** verifying (built and measured; T1 not reached)
- **Version / stage:** V1 · knowledge
- **Branch:** `m05-retrieval-eval`
- **Depends on:** M05a
- **Plan reference:** [M05 shared design](M05-retrieval-eval.md)

## Goal
Retrieval v2 is measured against the M05a baseline and T1 is stated as reached, provisionally reached or not reached.

## Steps
**M05b**
5. Migration 0004, store functions (integration tests), index + disease_sections build on dev.
6. Candidates, rerank, cards, fallback, context, service (tests first).
7. Adapter + `RETRIEVAL_V2`; delete `chapters.py`.
8. v2 run; diff against baseline; tune weights and abstain thresholds on tune only.
9. Embedding benchmark; re-embed only if Cohere v4 gains >= 3 points of recall on test with no dose-recall loss.
10. Generator + judge; calibration sheet for the pediatrician; report; docs.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| B1 | Migration reversible, locked | `tests/knowledge/test_migrate.py::test_retrieval_down_and_up`, `test_security.py::test_retrieval_tables_no_anon` (`-m integration`) | pass on dev; 0001-0003 checksums same | pass on dev, `-m integration tests/knowledge` 2026-12-29 (67 passed, 1 skipped: the drop-every-table test refuses a loaded database). The plan's `test_retrieval_tables_no_anon` is `test_migrate.py::test_retrieval_tables_are_locked_and_dropped` |
| B2 | Store | `tests/knowledge/test_retrieval_store.py::test_index_search`, `::test_section_search_stays_in_disease`, `::test_licensed_only`, `::test_subtree_order` (`-m integration`, synthetic) | pass | pass on dev, `-m integration tests/knowledge` 2026-12-29 (67 passed, 1 skipped: the drop-every-table test refuses a loaded database) |
| B3 | Fusion, filtering, parent expansion | `tests/retrieval/v2/test_candidates.py::test_weighted_rrf`, `test_fallback.py::test_parent_whole_or_section`, `::test_never_cut`, `::test_product_audience_empty_without_licence`, `test_context.py::test_dose_lines_never_cut` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| B4 | Rerank safe | `tests/retrieval/v2/test_rerank.py::test_invented_name_dropped`, `::test_bad_reply_keeps_order`, `::test_none_abstains` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| B5 | Flag off = old behaviour | `tests/pipeline/test_rag_node.py::test_flag_off_uses_old_search`, `::test_flag_on_uses_cards`, `test_graph_structure.py` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| B6 | Old list gone | `tests/test_import_hygiene.py::test_chapters_removed` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| 1 | Candidate recall@8 | `python -m eval.run retrieval --system v2` | >= 95% | **pass, not secure**: 0.952 (0.900-0.978) on the final run, test split 0.932; four runs 0.952-0.968 |
| 2 | Fact recall; card fidelity | same | >= 95%; 100% | **fail**: fact recall 0.841, card fidelity 0.887 (strict match) |
| 3 | Dose/table recall | same | 100% | **fail**: 0.779 product, 0.916 internal |
| 4 | Noise ratio | same | <= 10% | **pass**: 0.000 product, 0.055 internal |
| 5 | Faithfulness; judge disagreement | `--judge 60`; `python -m eval.run judge-calibration` | >= 0.95; <= 10% (else "untrusted") | faithfulness 0.905, uncalibrated; calibration waits for the pediatrician's 60 labels |
| 6 | Latency | same run | p50/p95 recorded | find p50 5.5 s / p95 8.6 s; read p50 2.8 s / p95 5.1 s |
| 7 | Unit tests | `pytest tests/retrieval/ tests/eval/` | pass | pass, offline suite 2026-12-29 (472 passed, 68 skipped, 5 deselected) |
| 8 | Embedding decision | `python -m eval.run embedding-benchmark`; ADR | recorded | Titan kept: Cohere won vector search (test recall@8 0.635 vs 0.486) but not the whole system (report, ADR 0018) |
| 9 | Cost | ledger total | <= 3 USD | 1.67 USD |

## Definition of done
- [ ] Every low-level check has evidence
- [ ] Tests added and passing: `python -m pytest`
- [ ] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-29: defined. Not started.
- 2026-12-29: built and measured. T1 **not reached** (report `docs/evaluation/reports/M05-retrieval-T1.md`).
  Changes from the plan are listed in the report. Found on the way: Titan throttling needs a patient embedder for
  offline jobs (R24); the rerank needed all candidate diseases, not 15; a redirected pipeline run needs `PYTHONUTF8=1`
  (E17, known). `tsc`, ruff, offline and dev integration tests pass; `doctor.py` 6/7 (Upstash, E13); one synthetic
  end-to-end run with `RETRIEVAL_V2=true` passed 4/4 on dev (checkpoints in memory, main untouched).
- 2026-12-29: tried Cohere embed-v4 for the card index after it won the vector-only benchmark; the whole system did not
  improve (the reranker reads all 42 diseases), so the index is back on Titan and was re-measured. Offline suite: 472
  passed. Bedrock spend 1.67 USD.
