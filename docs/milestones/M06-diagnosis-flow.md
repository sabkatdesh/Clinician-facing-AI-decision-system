# M06: Diagnosis flow redesign (retrieval before diagnosis)

- **Status:** verifying (split into [M06a](M06a-diagnosis-graph.md) and [M06b](M06b-confidence-eval.md), 2026-12-29)
- **Version / stage:** V1 · Stage 1
- **Branch:** `m06-diagnosis-flow`
- **Depends on:** M05 (M01 required)
- **Plan reference:** ADR 0004, 0006, 0007, 0010, 0016, 0018; plan V1 § Stage 1, § Safety & confidence; target-architecture § 2

## Goal
The provisional diagnosis is grounded in disease cards: every claim carries a citation checked by code, confidence does
not come from the LLM's self-report, and the doctor confirms the diagnosis at HITL 3.

This file holds what both parts share. The checklists and progress logs are in the two files.

## Context
Today the LLM writes the diagnosis from memory (`stage_1c_ii`), the doctor approves it, and only then are cards read.
The loop is driven by the LLM's own score. M06 puts retrieval first, ties every claim to a card claim, replaces the
self-reported score, and ends when the doctor confirms at HITL 3.

**Weak foundation, stated up front:** T1 is NOT reached (dose recall 0.779, fact recall 0.841, card fidelity 0.887).
The judge is uncalibrated; the eval set and the 42 cards are not doctor-approved. Every M06 number is provisional.

## Owner decisions (2026-12-29)
| Topic | Decision |
| --- | --- |
| Split | M06a (graph, differential, verifier, out-of-KB, UI) and M06b (confidence, 3b, eval, tuning) |
| Last step | HITL 3. HITL 4 is removed. Age in months joins the intake |
| Out of KB | coverage banner + cited names from cards + LLM names in a separate box marked "no source" (written exception to the citation rule, ADR 0019) |
| Differential | 8 cards; the LLM returns ids only; code prints the card text and source |
| Unsupported claim | dropped, count shown; the disease is never hidden |
| Samples | measure n=1, 3, 5 from one n=5 run; ship 3 if it is as good |
| 3b | at most 2 rounds, 5 questions each, enforced in code |
| Model | gpt-oss-120b only (no Sonnet comparison) |
| Budget | hard cap **4 USD** for M06a + M06b |
| Redis | local, WSL. Upstash is not tested |

## Graph
| # | Node | Kind | Replaces |
| --- | --- | --- | --- |
| 1 | `stage_1a` | LLM, slimmed | same name |
| 2 | `stage_1b` | LLM | unchanged |
| 3 | `hitl_approval_node` | HITL 1 | unchanged |
| 4 | `hitl_exam_input_node` | HITL 2 | same name, richer payload |
| 5 | `findings_node` | code | `stage_1c_i` |
| 6 | `candidate_node` | retrieval v2 | `rag_node` |
| 7 | `differential_node` | LLM, n samples | `stage_1c_ii` |
| 8 | `verify_node` | code | new |
| 9 | `confidence_node` (M06b) | code | `crag_node` |
| 10 | `hitl_missing_data_node` (M06b) | HITL 3b, then back to 5 | `hitl_crag_missing_node` + `increment_crag_attempt` |
| 11 | `hitl_diagnosis_node` | HITL 3, writes the report, then END | same name, moved last |

Removed: `stage_1c_i`, `stage_1c_ii`, `rag_node`, `crag_node`, `hitl_crag_missing_node`, `increment_crag_attempt`,
`hitl_crag_node`. In M06a, 8 goes straight to 11 and the screen says "confidence not measured yet".

**Resume types**
| Type | Payload | Change |
| --- | --- | --- |
| `hitl_1_recommendation_approval` | `{approved, modified_recommendation?}` | none |
| `hitl_2_exam_input` | `{exam_text, exam_findings?: [{system, label, status: present\|absent, value?}]}` | new optional field; text alone still works |
| `hitl_3_diagnosis_approval` | `{decision: confirm\|other\|undetermined, slug?, diagnosis_text?, note?}` | new payload |
| `hitl_3b_missing_data` | `{answers: [{item_id, status: present\|absent\|value\|not_available\|awaiting, value?}], note?}` | renamed from `hitl_3b_crag_missing_data` |
| `hitl_4_crag_confirmation` | - | removed (400) |
| `retry_failed` | `{}` | none |

Unchanged: API routes, `tasks.run_pipeline_task`, `tasks.resume_pipeline_task`, all tables and columns (**no migration**).

**Old checkpoints:** the main database has 0 paused sessions and 1 completed. New runs carry `flow_version: 2`. A thread
without it cannot be resumed or retried: 409 and typed error `legacy_session`, "started on an older version, please start
a new case". It is never closed automatically. The old completed case points to its saved report.

## State (`PipelineState`; new values are plain dicts, so a class change cannot break a checkpoint)
- **Kept:** `chief_complain`, `session_id`, `doctor_id`, `patient_id`, `patient_info`, `exam_recommendation`,
  `doctor_approved_recommendation`, `doctor_modified_recommendation`, `systemic_examination_text`.
- **Added:** `flow_version`, `exam_findings`, `findings`, `retrieval`, `cards`, `differential_samples`, `differential`,
  `confidence`, `missing_items`, `missing_round`, `pending_answers`, `answer_log`, `doctor_decision`.
- **Removed:** `structured_exam_findings`, `provisional_diagnosis`, `doctor_approved_diagnosis`, `doctor_diagnosis_note`,
  `rag_results`, `crag_*`, `doctor_additional_data`, `doctor_final_*`.
- `cards` and `differential_samples` are stripped from the API reply (`_state_for_api`).

## Nodes
New code goes in `app/pipeline/diagnosis/`; `graph.py` keeps thin nodes. Each node calls `update_session_stage` and
`log_stage`. DB access only through `app/knowledge/store.py`, retrieval only through `app/retrieval/v2`.

| Node | File, function | Reads | Writes | On failure |
| --- | --- | --- | --- | --- |
| `stage_1a` | `prompts.py`, new `IntakeSummary` | `chief_complain` | `patient_info` | one repair, then `LLMOutputError` |
| `findings_node` | `findings.py: build_findings` | `patient_info`, `exam_findings` or text, `pending_answers` | `findings`, `answer_log`, `missing_round`, clears `pending_answers` | no usable finding: `PipelineError("no_findings")` |
| `candidate_node` | `candidates.py: find` | `findings` | `retrieval`, `cards` | transient errors retry in Celery; no served card at all: `ConfigError`, never "not in KB" |
| `differential_node` | `differential.py: sample` | `findings`, `cards`, `retrieval` | `differential_samples` | needs a majority of samples, else `LLMOutputError` or the transient error |
| `verify_node` | `verifier.py: verify`, `merge` | samples, `cards`, `findings` | `differential` | pure code |
| `confidence_node` | `confidence.py: assess` | `differential`, samples, `retrieval` | `confidence`, `missing_items` | pure code |
| `hitl_missing_data_node` | `missing.py: select` | `missing_items` | interrupt | - |
| `hitl_diagnosis_node` | `report.py: to_report` | `differential`, `doctor_decision` | interrupt, `final_reports` row | upsert, safe to repeat |

**1A.** `IntakeSummary`: identity, `age_months`, sex, complaint, findings with present/absent, vitals, drugs, allergies,
history. No id or timestamp is asked for (E6). Age printed by the form is read by code and wins over the LLM.
`patients.age` stays whole years.

**Findings.** Stable ids (`f1`, `f2`...) with text, status and origin. "Not assessed" is left out, never read as absent.
Vitals are passed as numbers; nothing calls them normal or abnormal (ADR 0004). No name or contact reaches a prompt here.

**Candidates.** `Retriever.candidates_for(k=8)`. If the reranker abstains it is asked once more; only two abstentions
count (R29). Then status is `not_in_kb` and the first 3 hybrid candidates are read for cited names only. Embedding calls
get short waits on throttling that respect the deadline (R24).

**Differential prompt.** Findings with ids and the 8 cards' diagnosis claims with ids. `render()` gets `doses=False`, so
no dose reaches the prompt. Reply, with no free text (this also fixes S15):
`{ranked: [{slug, links: [{finding_id, claim_id, relation: supports|against}], missing: [claim_id]}], outside_kb: [{name, finding_ids}], none_fits}`,
at most 5 ranked and 3 outside. Model pinned by new `DIFFERENTIAL_MODEL_ID` (default gpt-oss-120b), because thresholds only
hold for the model they were tuned on. Samples run in parallel; the deadline and trace context are copied to each thread.

**Verifier.** A link is dropped, with a counted reason, when: the disease was not a candidate; the finding id is unknown;
the claim is not on that disease's card or has no citation; the field is not a diagnosis field; an absent, awaiting or
unavailable finding is used as support; or it is a duplicate. A disease with no support left stays, marked "unsupported".
**Limit:** code proves that the claim and source exist and polarity is consistent. It cannot prove that the finding really
matches the claim. A 60-link sheet for the pediatrician measures that.

**Out of KB, always on screen:** (1) "This system covers 42 conditions", with the list; (2) differential claims from the
top cards, with source; (3) LLM names in a separate box: "Not from our sources. The AI suggested these names; check them
yourself." Names and the triggering findings only, no advice. These never enter the ranking or the confidence.
Danger-sign claims of the top cards are printed by code, not evaluated.

**Confidence (M06b).** Top-1 share of samples, top-2 margin, and criteria met (supported criteria and feature claims,
minus contradictions). Shown as High, Moderate or Low, never a percentage. High is impossible when retrieval is weak,
a sample says none fits, or the top disease is unsupported. Thresholds live in `app/pipeline/diagnosis/thresholds.yaml`
with model, dataset hash and `provisional: true`. Token probabilities (ADR 0007) are not used.

**Missing data (M06b).** Claims of the top two diseases that no finding answers and at least one sample named as missing;
those on only one of the two first; order criteria, features, exams, then results. Code writes the question around the card
claim. Results are asked only as "if already done" (P9). `not_available` and `awaiting` are never asked again and never
count as absent. To HITL 3 when: High, nothing left to ask, or 2 rounds done.

**HITL 3.** No choice is preselected. `confirm` needs a disease from the list, `other` needs text, `undetermined` is allowed.
`final_reports`: `verdict` = `confirmed` (the system's top), `incorrect` (another disease) or `uncertain` (undetermined);
`final_diagnosis` = the doctor's; `doctor_confirmed` = false when undetermined; `total_crag_attempts` = 3b rounds + 1.
The NOT NULL confidence column stores 0.0 in M06a and the band's tuned accuracy in M06b; the UI stops printing it as a percentage.

Payloads are checked in the API **before** the session is claimed (`app/pipeline/diagnosis/answers.py`): bad payload 422.

## Files
- **Backend, changed:** `pipeline/graph.py`, `worker/celery_app.py` (types only), `api/server.py`, `db/supabase_db.py`,
  `llm/{prompts,stage_rules,clients}.py`, `schemas/clinical.py`, `validation/validators.py`, `config.py`, `errors.py`,
  `retrieval/v2/{service,cards}.py`, `knowledge/embeddings.py`.
- **Backend, removed at the end of M06a:** `pipeline/crag.py`, `retrieval/{search,query_builder}.py`, `retrieval/v2/adapter.py`
  (`get_retriever` moves to `service.py`), flag `RETRIEVAL_V2`. The eval baseline keeps its own copy of `build_query`.
- **Frontend:** `types/intake.ts`, `Step1Who.tsx` (years or months), `lib/compose.ts`, new `lib/examFindings.ts`,
  `HITL2ExamFindings.tsx`, `HITL3DiagnosisReview.tsx` (rewritten), `HITL3bMissingData.tsx` (rewritten in M06b),
  `HITL4Confirmation.tsx` (removed; `VerdictBadge` moves out), `FinalReportView.tsx`, `ProcessingScreen.tsx`,
  `SessionPage.tsx`, `WorklistPage.tsx`, `PatientProfilePage.tsx`, `api/{pipeline,sessions}.ts`.
- **Test stack:** `tests/live/{fake_worker,stack}.py`, `tests/soak/`, `scripts/trace_smoke.py`.

**Consequence:** main has no cards. After M06a the pipeline needs `KNOWLEDGE_DB_URL` (dev) and `CARDS_BETA=true`; without
them it stops with a clear configuration error. Loading cards into main needs a separate yes.

## Diagnosis eval (M06b)
`python -m eval.run diagnosis --system cards|no-rag --samples 1|5 --split tune|test|all`, in `eval/diagnosis/`. Reuses
`CostMeter`, `split_of`, `wilson`, `bootstrap`, `report.write` and `dev_db_url`.
- **Data:** 141 vignettes: 52 tune + 74 test inside the KB, 7 + 8 outside. New draft file
  `eval/datasets/diagnosis/must_not_miss.yaml` (dangerous diseases; true names of the outside cases) until the pediatrician
  approves it.
- **Metrics:** top-1, top-3; must-not-miss recall; claims shown without a citation; dose text in output; dropped-link rate and
  reasons; abstention inside and outside; outside cases rated High; accuracy per band and ECE; latency p50/p95; cost per case.
- **Hard zeros (exit 1):** uncited claims, dose text in output.
- **Tuning:** tune split only. Test runs once, at the end.
- **No-RAG baseline:** same model and findings, no cards; names mapped by `resolve_disease`, unmatched names listed.
- **Bias to report:** vignettes and cards come from the same sources, which favours our system. Vignettes hold no answers to
  3b, so the eval measures the first round only.

| Paid run (estimate; prices from `ingestion/budget.py`) | USD |
| --- | --- |
| First real cases, 6 at n=5 | 0.15 |
| M06a check, tune, n=1 | 0.30 |
| M06b tune, 59 cases, n=5 | 1.20 |
| M06b test, 82 cases, n=5 | 1.70 |
| No-RAG baseline, 141 cases, n=1 | 0.15 |
| Rerank noise, 20 cases x 3 | 0.05 |
| Browser e2e | 0.10 |
| **Total of a 4.00 cap** | **3.65** |

The margin is thin. After the first 6 cases the estimate is redone from real token counts; if the total would pass 4 USD I
stop and ask (likely fix: test at n=3). The cap leaves no room for repeating the full test run, so noise is measured on 20 cases.
Ledger: `data/eval/cost-m06.jsonl`; pipeline calls outside the eval are added from `LLM_USAGE_LOG`.

## Steps
**M06a**
1. Docs: fill `M06-diagnosis-flow.md` (shared design), add M06a and M06b files, roadmap, CLAUDE.md current milestone.
2. Tests then code: findings, 1A schema, age. 3. Candidates, retry on abstain, throttling, `doses=False`.
4. Differential (fake model) and verifier. 5. Graph, state, resume types, API checks, old checkpoints, report.
6. Frontend. 7. Remove the old path. 8. Six real synthetic cases: **show the outputs and real cost, then stop for you.**
9. Tune run at n=1, browser e2e, docs, verify.

**M06b**
10. Eval harness and datasets, then the baseline. 11. Confidence and 3b with a fake model, graph loop, 3b screen.
12. n=5 on tune; set thresholds; choose 3 or 5. 13. Test once, report, e2e with 3b, docs, verify.

## Out of scope
Stage 2, dose and red-flag engines, wider input UX (M07), T2 gate (M08), more cards (M04b), loading cards into main,
changes to 1B (its advice still carries no source: log it in known-issues).

## Needed from others
- **Pediatrician:** 20 tune gold cases, approval of the must-not-miss file, 60 judge labels, 60 finding-to-claim links.
- **Owner:** accept ADR 0018; start WSL Redis for the e2e; approve each paid run above its line.

## Progress log
- 2026-12-22: milestone defined (high-level plan).
- 2026-12-29: detailed plan approved; split into M06a and M06b.
- 2026-12-29: M06b built and verified; both parts are `verifying`. See [M06b](M06b-confidence-eval.md).
