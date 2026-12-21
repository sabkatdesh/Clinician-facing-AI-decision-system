# Known issues

The single list of known bugs, risks and gaps in the code **as it is today**. These were found by reading the code on 2026-12-22 and are not yet fixed.

- When you fix an issue, delete its line here and mention its ID in the commit or milestone.
- When you find a new issue, add it here. Do not fix it on the side in an unrelated change.

IDs: `S` = stability, `R` = RAG / knowledge, `P` = product and safety, `E` = engineering hygiene, `Q` = open question from the 2026 refactor.

## S: stability (crashes, hangs, timeouts)

| ID | Issue | Where | Effect |
| --- | --- | --- | --- |
| S1 | One Postgres connection is opened at import time and shared by the whole worker. It is never re-opened. | `app/pipeline/graph.py:54` | When Supabase drops an idle connection, every later run fails. This is the most likely cause of crashes after 2–3 runs. |
| S2 | Celery retries on **any** exception and re-runs the whole pipeline with fresh state. | `app/worker/celery_app.py:113`, `:224` | Parse errors are retried 3× (wasted LLM calls). The pipeline restarts from the beginning, and there may be duplicate rows. |
| S3 | `fail_session` runs *before* a retry that may still succeed. | same | The UI shows "failed", then it keeps running, and the screen looks stuck. |
| S4 | No timeouts anywhere: not on the LLM client, not as a Celery `time_limit`, not on the frontend polling. | `app/llm/clients.py`, `celery_app.py`, `frontend/src/hooks/usePipelineState.ts` | One stuck Azure call hangs the session forever. |
| S5 | A malformed LLM JSON crashes the stage. There is no output repair or fallback. | `app/llm/prompts.py` parsers | See Q4. |
| S7 | The resume endpoint does not check that the graph is really paused at the `resume_type` it was given. | `app/api/server.py` | A double click or a stale tab can resume the wrong step. |
| S8 | Import-time side effects in 5 modules (graph, crag, supabase_db, server, celery_app). | — | Hard to test; any missing env var or network problem crashes on import. |

## R: RAG and knowledge base

| ID | Issue | Effect |
| --- | --- | --- |
| R1 | Only Cecil (an adult internal-medicine book) is indexed. No pediatric source. | Wrong knowledge for the target niche (pediatrics). |
| R2 | The query is just the disease name + `"diagnosis"`. Patient findings are not used, and there is no management intent. | Retrieval ignores the patient; management content is never fetched. |
| R3 | The PDF is loaded as plain text (PyMuPDF/PyPDF loader). Tables and figures are lost. | Dosing tables and algorithms are missing or garbled. |
| R4 | Small chunks with top-15 after rerank. | "Half retrieval": a section arrives cut off. |
| R5 | The chapter/disease filter is an OR, which widens the scope. The chapter list is hard-coded. | Noisy results; doesn't scale to more books. |
| R6 | The confidence loop trusts the LLM's self-reported score (0.90) and its `retry_recommended`. | The loop is driven by an uncalibrated number. |
| R7 | The Cohere client is rebuilt on every call. | Slower; possible rate-limit problems. |
| R8 | Book text is copyrighted (Elsevier). | It cannot ship verbatim in a commercial product (see plan: disease cards). |

## P: product and safety gaps vs. the V1 plan

| ID | Missing |
| --- | --- |
| P1 | Stage 2 (investigation plan, supportive management) does not exist. |
| P2 | No deterministic dosing, interaction, red-flag or vitals engine. |
| P3 | Only doctor login. No 4-role RBAC, care-team rules or break-the-glass. |
| P4 | No FHIR resources, no Provenance/AuditEvent, no immutable audit log. |
| P5 | No case lifecycle (EpisodeOfCare: active / follow-up due / lost to follow-up / closed). |
| P6 | HITL 3b takes only free text. There are no structured lab fields, no report photo/PDF upload, and no "test not available" or "awaiting report" state. |
| P7 | Exam-findings form is adult-oriented (JVP, adult GCS). It lacks pediatric/IMCI items (chest indrawing, capillary refill, fontanelle, dehydration signs, skin, ENT) and has no "all normal" shortcut. |
| P8 | Exam findings are collected as structured data, flattened to text, then re-structured by an LLM (Stage 1C-i). That is a slow, error-prone round trip. |
| P9 | The missing-data step (3b) asks for tests *during* diagnosis verification. Ordering tests belongs to the Stage 2 investigation plan. |
| P10 | Patient data goes to cloud LLMs without de-identification (PDPO 2025 residency not addressed). |

## E: engineering hygiene

| ID | Issue |
| --- | --- |
| E1 | There are almost no tests: `scripts/test_embed.py` only, no `tests/` and no pytest config. |
| E2 | No CI, no linter or formatter config (ruff/black, eslint), no pre-commit. |
| E3 | `CORS *` with credentials in `app/api/server.py`. |
| E4 | Celery/Redis SSL uses `CERT_NONE` (no certificate verification). |
| E5 | `log_hitl_pause` logs the response, not the pause payload. |
| E6 | `SystemicExaminationCoT` requires fields the LLM must invent (`integration_id`, `session_id`, `ai_model`, `created_at`). |
| E7 | Built frontend assets (`frontend/assets/*`, `tsconfig.tsbuildinfo`) are committed to git. |
| E8 | The git remote URL has a GitHub token embedded in it (`.git/config`). Revoke it and use a credential manager. |
| E9 | `docs/` used to be git-ignored, so worktree sessions could not see the docs. Fixed in `.gitignore` on 2026-12-22, but not committed yet. |

## Q: open questions carried over from the 2026 refactor

The full text is in [`../archive/2026-refactor-questions.md`](../archive/2026-refactor-questions.md). Status was not re-verified on 2026-12-22.

| ID | Question | Likely status |
| --- | --- | --- |
| Q1 | `chapter_findings.py` missing | Probably resolved: `app/retrieval/chapters.py` exists now |
| Q2 | `cohere` pip backtracking | Probably resolved by the `requirements.txt` freeze (commit ee44f96) |
| Q3 | Azure embedding 401 | Unknown; verify with `scripts/test_embed.py` |
| Q4 | `SystemicExaminationCoT.step_5...conclusion` gets a list, not a string | Open, see S5 |
