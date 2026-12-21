# Known issues

The single list of known bugs, risks and gaps in the code **as it is today**. These were found by reading the code on 2026-12-22 and are not yet fixed.

- When you fix an issue, delete its line here and mention its ID in the commit or milestone.
- When you find a new issue, add it here. Do not fix it on the side in an unrelated change.

The **Milestone** column says where each item gets fixed (see `docs/milestones/README.md`).

IDs: `S` = stability, `R` = RAG / knowledge, `P` = product and safety, `E` = engineering hygiene, `Q` = open question from the 2026 refactor.

## S: stability (crashes, hangs, timeouts)

| ID | Issue | Where | Effect | Milestone |
| --- | --- | --- | --- | --- |
| S1 | One Postgres connection is opened at import time and shared by the whole worker. It is never re-opened. | `app/pipeline/graph.py:54` | When Supabase drops an idle connection, every later run fails. This is the most likely cause of crashes after 2–3 runs. | M01 |
| S2 | Celery retries on **any** exception and re-runs the whole pipeline with fresh state. | `app/worker/celery_app.py:113`, `:224` | Parse errors are retried 3× (wasted LLM calls). The pipeline restarts from the beginning, and there may be duplicate rows. | M01 |
| S3 | `fail_session` runs *before* a retry that may still succeed. | same | The UI shows "failed", then it keeps running, and the screen looks stuck. | M01 |
| S4 | No timeouts anywhere: not on the LLM client, not as a Celery `time_limit`, not on the frontend polling. | `app/llm/clients.py`, `celery_app.py`, `frontend/src/hooks/usePipelineState.ts` | One stuck Azure call hangs the session forever. | M01 |
| S5 | A malformed LLM JSON crashes the stage. There is no output repair or fallback. | `app/llm/prompts.py` parsers | See Q4. LangChain's parser repairs truncated JSON by itself, but plain text raises. Every field of the LLM output models is `Optional`, so `{}` parses to all-`None` and only the validators catch it (`tests/schemas/test_clinical.py`). | M01 |
| S7 | The resume endpoint does not check that the graph is really paused at the `resume_type` it was given. | `app/api/server.py` | A double click or a stale tab can resume the wrong step. | M01 |
| S8 | Import-time side effects in 8 modules: graph, crag, supabase_db, server, celery_app, plus `llm/clients`, `llm/prompts` and `retrieval/chapters`, which import the Azure client. | — | Hard to test; any missing env var or network problem crashes on import. M00 works around it: `tests/conftest.py` fails any test that imports one. | M01 |

## R: RAG and knowledge base

| ID | Issue | Effect | Milestone |
| --- | --- | --- | --- |
| R1 | Only Cecil (an adult internal-medicine book) is indexed. No pediatric source. | Wrong knowledge for the target niche (pediatrics). | M03, M04 |
| R2 | The query is just the disease name + `"diagnosis"`. Patient findings are not used, and there is no management intent. | Retrieval ignores the patient; management content is never fetched. | M05 |
| R3 | The PDF is loaded as plain text (PyMuPDF/PyPDF loader). Tables and figures are lost. | Dosing tables and algorithms are missing or garbled. | M03 |
| R4 | Small chunks with top-15 after rerank. | "Half retrieval": a section arrives cut off. | M03, M05 |
| R5 | The chapter/disease filter is an OR, which widens the scope. The chapter list is hard-coded. | Noisy results; doesn't scale to more books. | M05 |
| R6 | The confidence loop trusts the LLM's self-reported score (0.90) and its `retry_recommended`. | The loop is driven by an uncalibrated number. | M06 |
| R7 | The Cohere client is rebuilt on every call. | Slower; possible rate-limit problems. | M05 |
| R8 | Book text is copyrighted (Elsevier). | It cannot ship verbatim in a commercial product (rule: ADR 0008). | M04 |

## P: product and safety gaps vs. the V1 plan

| ID | Missing | Milestone |
| --- | --- | --- |
| P1 | Stage 2 (investigation plan, supportive management) does not exist. | after M08 |
| P2 | No deterministic dosing, interaction, red-flag or vitals engine. | after M08 |
| P3 | Only doctor login. No 4-role RBAC, care-team rules or break-the-glass. | after M08 |
| P4 | No FHIR resources, no Provenance/AuditEvent, no immutable audit log. | after M08 |
| P5 | No case lifecycle (EpisodeOfCare: active / follow-up due / lost to follow-up / closed). | after M08 |
| P6 | HITL 3b takes only free text. There are no structured lab fields, no report photo/PDF upload, and no "test not available" or "awaiting report" state. | M07 |
| P7 | Exam-findings form is adult-oriented (JVP, adult GCS). It lacks pediatric/IMCI items (chest indrawing, capillary refill, fontanelle, dehydration signs, skin, ENT) and has no "all normal" shortcut. | M07 |
| P8 | Exam findings are collected as structured data, flattened to text, then re-structured by an LLM (Stage 1C-i). That is a slow, error-prone round trip. | M06, M07 |
| P9 | The missing-data step (3b) asks for tests *during* diagnosis verification. Ordering tests belongs to the Stage 2 investigation plan. | M06 |
| P10 | Patient data goes to cloud LLMs without de-identification (PDPO 2025 residency not addressed). | after M08 |

## E: engineering hygiene

| ID | Issue | Milestone |
| --- | --- | --- |
| E2 | No eslint/prettier config and no pre-commit. (ruff, pytest and CI exist since M00.) | later |
| E3 | `CORS *` with credentials in `app/api/server.py`. | M01 |
| E4 | Celery/Redis SSL uses `CERT_NONE` (no certificate verification). | M01 |
| E5 | `log_hitl_pause` logs the response, not the pause payload. | M01 |
| E6 | `SystemicExaminationCoT` requires fields the LLM must invent (`integration_id`, `session_id`, `ai_model`, `created_at`). | M06 |
| E8 | The git remote URL had a GitHub token embedded in it. On 2026-12-22 the URL no longer contains one, but nobody has confirmed the old token was **revoked**. Do that on GitHub. | owner, now |
| E10 | The code from before M00 has 78 ruff violations (unsorted imports, unused imports, module-level imports not at top, bare `raise` in `except`, `B008` in FastAPI defaults, one-line `if`/`for` bodies). They are listed per file in `pyproject.toml` (`per-file-ignores`). New code is strict. When you touch a legacy file, fix its violations and shrink its entry; nothing there may grow. | as files are touched |
| E11 | `pip check` reports `langchain-google-genai 4.4.2 requires langchain-core>=1.6.10, but 1.6.6 is installed`. Gemini was removed from the pipeline, but its packages (`google-genai`, `langchain-google-genai`, also `groq`/`langchain-groq`) are still in `requirements.txt`. Remove the unused ones. | M01 |
| E12 | The embedding endpoint is inconsistent: `app/retrieval/search.py` embeds queries with `AZURE_FOUNDRY_ENDPOINT`, while `app/indexing/build_index.py` embeds chunks with `AZURE_EMBEDDING_ENDPOINT`. If they are different resources, query and chunk vectors could come from different models. `scripts/doctor.py` checks both. | M02 |
| E13 | Three of the services the pipeline needs are gone or paused (see `infrastructure.md`): Supabase project paused, Upstash database gone, Azure resource gone. The graph cannot run end to end until the owner restores or recreates them. Free-tier projects pause or expire when idle, so expect this again; `scripts/doctor.py` is how we notice. **Decision 2026-12-22:** the Azure credits are used up, so the LLM moves to AWS Bedrock (Claude Sonnet 4.6, `us-east-1`, about $22 of free credit as the budget cap). This is a separate step after M00 is verified (ADR 0013 + `app/llm/clients.py`), synthetic data only until the data-residency work (P10). | owner, now |
| E9 | `docs/` used to be git-ignored, so worktree sessions could not see the docs. Fixed in `.gitignore` on 2026-12-22 (commit 5726c59); remove this row once pushed. | done, pending push |

## Q: open questions carried over from the 2026 refactor

The full text is in [`../archive/2026-refactor-questions.md`](../archive/2026-refactor-questions.md). Status was not re-verified on 2026-12-22.

| ID | Question | Likely status | Milestone |
| --- | --- | --- | --- |
| Q2 | `cohere` pip backtracking | Probably resolved by the `requirements.txt` freeze (commit ee44f96) | M00 |
| Q3 | Azure embedding 401 | Re-verified 2026-12-22 with `scripts/doctor.py`: no longer a 401. Both embedding hosts fail DNS (NXDOMAIN on 1.1.1.1 and 8.8.8.8), so the Azure resource was deleted or expired. Kept open until a new deployment exists | M02 |
| Q4 | `SystemicExaminationCoT.step_5...conclusion` gets a list, not a string | Resolved at schema level: `CoTStep.conclusion` accepts `str`, `list[str]` or `dict` (`tests/schemas/test_clinical.py::test_q4_list_conclusion_now_parses`). The wider parse-failure problem stays open as S5. | M01 |
