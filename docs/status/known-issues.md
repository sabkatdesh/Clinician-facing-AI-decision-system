# Known issues

The single list of known bugs, risks and gaps in the code **as it is today**. Most were found by reading the code on 2026-12-22. Only open items are listed.

- When you fix an issue, delete its line here and mention its ID in the commit or milestone.
- When you find a new issue, add it here. Do not fix it on the side in an unrelated change.

The **Milestone** column says where each item gets fixed (see `docs/milestones/README.md`).

IDs: `S` = stability, `R` = RAG / knowledge, `P` = product and safety, `E` = engineering hygiene, `Q` = open question from the 2026 refactor.

## S: stability (crashes, hangs, timeouts)

| ID | Issue | Where | Effect | Milestone |
| --- | --- | --- | --- | --- |
| S13 | If `/pipeline/start` cannot queue the task, the patient and session rows stay with status `starting`. | `app/api/server.py` `start_pipeline` | The screen shows "running", then "taking longer than expected"; there is no Retry. | later |
| S14 | A task lost with its worker is only redelivered after the 30-minute visibility timeout. | `app/worker/celery_app.py` | The case looks stuck for up to 30 minutes, then continues. | later |
| S15 | The diagnosis step (1C-ii) writes 13.5k to 14k output tokens, close to the 16,000 limit, and takes about 2 minutes. | `app/llm/prompts.py`, `app/config.py` | A longer case is cut off and fails with `llm_output_invalid`. It is also the largest part of the cost. | M06 |

## R: RAG and knowledge base

| ID | Issue | Effect | Milestone |
| --- | --- | --- | --- |
| R1 | Only Cecil (an adult internal-medicine book) is indexed. No pediatric source. | Wrong knowledge for the target niche (pediatrics). | M03, M04 |
| R2 | The query is just the disease name + `"diagnosis"`. Patient findings are not used, and there is no management intent. | Retrieval ignores the patient; management content is never fetched. | M05 |
| R3 | The PDF is loaded as plain text (PyMuPDF/PyPDF loader). Tables and figures are lost. | Dosing tables and algorithms are missing or garbled. | M03 |
| R4 | Small chunks with top-15 after rerank. | "Half retrieval": a section arrives cut off. | M03, M05 |
| R5 | The chapter/disease filter is an OR, which widens the scope. The chapter list is hard-coded. | Noisy results; doesn't scale to more books. | M05 |
| R6 | The confidence loop trusts the LLM's self-reported score (0.90) and its `retry_recommended`. Nothing in code enforces `MAX_CRAG_ATTEMPTS`. | The loop is driven by an uncalibrated number. | M06 |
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

## Security

| ID | Issue | Effect | Milestone |
| --- | --- | --- | --- |
| P12 | The RLS policies on the 7 clinical tables are `FOR ALL` to the signed-in doctor. With their own token and the anon key, a doctor can insert, change or delete their rows through the Supabase REST API, including `hitl_logs` and `final_reports` (read from the policies and grants on 2026-12-24, not exercised). | The API and its HITL checks can be bypassed, and the decision trail is not tamper-proof. | before pilot (with P4) |

## E: engineering hygiene

| ID | Issue | Milestone |
| --- | --- | --- |
| E2 | No eslint/prettier config and no pre-commit. (ruff, pytest and CI exist since M00.) | later |
| E6 | `SystemicExaminationCoT` requires fields the LLM must invent (`integration_id`, `session_id`, `ai_model`, `created_at`). | M06 |
| E8 | The git remote URL had a GitHub token embedded in it. On 2026-12-22 the URL no longer contains one, but nobody has confirmed the old token was **revoked**. Do that on GitHub. | owner, now |
| E10 | The code from before M00 has 78 ruff violations (unsorted imports, unused imports, module-level imports not at top, bare `raise` in `except`, `B008` in FastAPI defaults, one-line `if`/`for` bodies). They are listed per file in `pyproject.toml` (`per-file-ignores`). New code is strict. When you touch a legacy file, fix its violations and shrink its entry; nothing there may grow. | as files are touched |
| E16 | `app/config.py` calls `load_dotenv(override=True)`, so a `.env` file overrides real environment variables. | A variable set by a platform or a test runner is silently replaced. | later |
| E14 | Pipeline nodes `print()` patient text and raw LLM output to the worker log. | later |
| E15 | The processing screen gets no stage updates for 1A–1C (`sessions.current_stage` is written only from `rag_node` on). | later |
| E12 | The embedding endpoint is inconsistent: `app/retrieval/search.py` embeds queries with `AZURE_FOUNDRY_ENDPOINT`, while `app/indexing/build_index.py` embeds chunks with `AZURE_EMBEDDING_ENDPOINT`. If they are different resources, query and chunk vectors could come from different models. `scripts/doctor.py` checks both. | M02 |
| E13 | Still missing (2026-12-24): the Upstash database is gone, `AWS_PROFILE`/`AWS_REGION` are not in `.env` (Bedrock works with the `default` profile when they are set in the shell), and the Azure embedding resource is gone (M02). Supabase works. | owner, now |
| E9 | `docs/` used to be git-ignored, so worktree sessions could not see the docs. Fixed in `.gitignore` on 2026-12-22 (commit 5726c59); remove this row once pushed. | done, pending push |

## Q: open questions carried over from the 2026 refactor

The full text is in [`../archive/2026-refactor-questions.md`](../archive/2026-refactor-questions.md). Status was not re-verified on 2026-12-22.

| ID | Question | Likely status | Milestone |
| --- | --- | --- | --- |
| Q2 | `cohere` pip backtracking | Probably resolved by the `requirements.txt` freeze (commit ee44f96) | M00 |
| Q3 | Azure embedding 401 | Re-verified 2026-12-22 with `scripts/doctor.py`: no longer a 401. Both embedding hosts fail DNS (NXDOMAIN on 1.1.1.1 and 8.8.8.8), so the Azure resource was deleted or expired. Kept open until a new deployment exists | M02 |
