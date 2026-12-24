# M01: Stability

- **Status:** done (owner approved, 2026-12-25)
- **Version / stage:** V1 · cross-cutting
- **Branch:** `m01-stability`
- **Depends on:** M00
- **Plan reference:** `docs/status/known-issues.md` S1–S5, S7, S8

## Goal
Sessions don't crash, hang or spin. After 20 consecutive synthetic sessions there are zero failures, and every failure that does happen shows a clear error in the UI.

## Out of scope
- Changing prompts or clinical logic. (The model changes: Azure is gone, see ADR 0013.)
- The flow redesign (M06).

## High-level checklist (what must be true)
- [x] S1: the checkpointer uses a `psycopg_pool.ConnectionPool` with health checks and reconnect (`app/pipeline/graph.py`). *Lives in `app/pipeline/checkpoint.py`.*
- [x] S8: expensive clients are lazily initialised, not created at import.
- [x] S2/S3: Celery retries only transient errors (network, 429, 5xx); `fail_session` runs only after the final attempt (`app/worker/celery_app.py`).
- [x] S4: timeouts everywhere:
  - LLM `timeout` + `max_retries` (`app/llm/clients.py`)
  - Celery `soft_time_limit` / `time_limit`
  - the frontend polling cap shows an error and retry UI
- [x] S5: LLM output parsing uses structured output / JSON schema, a repair step, and a typed `LLMOutputError`. Q4 is closed. *Parse and repair, not native structured output (owner decision, see Design).*
- [x] S7: the resume endpoint rejects a `resume_type` that doesn't match the graph's current pause.

## Design (approved by the owner, 2026-12-24)

**Your decisions (2026-12-24)**
- Fake only `rag_search` in the soak.
- S5 is parse + repair, not native structured output.
- Fix the 4 newly found bugs (S9–S12) here.
- Failed sessions retry through the existing resume route.
- Bedrock profile `us.`; M01 cap $12.
- Branch from `m00-foundation`; include E11.

**Out of scope**
- Prompts, clinical logic, schemas, graph shape (M06); retrieval and embeddings (M02/M05).
- De-identification (P10). Synthetic data only.
- Logged, not fixed:
  - nodes `print()` patient text and LLM output (`graph.py:210`, `:362`, `:374`);
  - nothing in code enforces `MAX_CRAG_ATTEMPTS`; `graph.py:821` trusts the LLM's flag (add to R6);
  - `ProcessingScreen` gets no stage updates for 1A–1C.

### Needed from you before live tests

Offline work can start without these.

1. A new Upstash Redis database → `UPSTASH_REDIS_URL`.
2. `AWS_PROFILE` and `AWS_REGION` in `.env`. The profile needs `bedrock:InvokeModel` on the `us.anthropic.claude-sonnet-4-6` inference profile **and** on `foundation-model/anthropic.claude-sonnet-4-6` in any region.
3. The Anthropic use-case form in the Bedrock console.
4. Billing → Credits → **Applicable Products**: confirm the credit covers Claude on Bedrock. AWS bills this model through Marketplace, and not every credit applies there. An AWS Budget alert at $12 is a good backstop.
5. Reconnect the AWS connector, so I can confirm the profile id with `ListInferenceProfiles`.
6. Fix the GitHub 403, for CI and Q2.

### Part A: Bedrock (ADR 0013)

**Model:** `us.anthropic.claude-sonnet-4-6`, from the AWS model card. In-region calls are not offered in us-east-1. List price is $3 / $15 per million tokens; I budget $3.30 / $16.50 for `us.` (assumed 10% premium, to be checked on the pricing page). AWS says end of life is no sooner than 2027-02-17, so the id is configurable.

| File | Change |
| --- | --- |
| `requirements.txt` | Add `langchain-aws==1.8.0` (newest that accepts our `langchain-core 1.6.6`) and `boto3`. Remove the google/groq packages after an import check (E11). |
| `app/config.py` | `llm_settings()`, read at call time: `AWS_PROFILE`, `AWS_REGION`, `BEDROCK_MODEL_ID` (default above), timeouts, max tokens. |
| `app/llm/clients.py` | `get_llm()` builds one cached `ChatBedrockConverse`. `GPT_OSS_120B`, `GPT_OSS_20B`, `LLAMA_3_70B`, `LLAMA_4_SCOUT` become lazy `RunnableLambda`s over it, so every `prompt \| ALIAS` still works. Logs token counts only; appends them to a JSONL file when `LLM_USAGE_LOG` is set. |
| `scripts/doctor.py` | `bedrock_llm` replaces `azure_llm`. The embedding checks stay (M02). |

`CRAG_LLM` in `crag.py` keeps working because it is an import alias. **What could break:** output style differs from the old model (S5 covers this), and a new AWS account may have low quotas (429 → retry).

### Part B: root cause, fix, risk

| ID | Root cause | Fix | What could break |
| --- | --- | --- | --- |
| **S1** | `graph.py:55-60` opens one connection at import and never reopens it | `get_checkpointer()`: `ConnectionPool` (1–5 connections, `check=check_connection`, `max_idle` 300 s, autocommit, `prepare_threshold=None`, `dict_row`) | `trace_smoke.py` uses `graph.checkpointer`; update it |
| **S8** | Work at import: `graph.py:55`, `clients.py:4-19`, `supabase_db.py:23-24`, `celery_app.py:23` | Lazy getters. Functions in `graph.py` do `app = get_app()`, so `app.stream` stays | The M00 harness forbids these imports; its tests change |
| **S2** | `celery_app.py:113`, `:224` retry every exception; `run_pipeline` always sends a fresh initial state (`graph.py:916`) | `is_transient()` decides. A retry continues from the checkpoint. Row ids are deterministic (`uuid5`) and written with upsert | A wrong classification hides a bug, so unknown errors are **not** retried |
| **S3** | `fail_session` runs before `self.retry` (`:112`, `:223`) | Call it only when the error is permanent or retries are used up | – |
| **S4** | No timeouts. Also, **Celery time limits do nothing under `-P solo`** (`celery/concurrency/solo.py`), which Windows requires | Limits below, plus our own deadline check before each node and LLM call | Too short a limit kills valid runs |
| **S5** | Plain text raises. `{}` parses to all-`None`, then `graph.py:280` crashes. The CRAG fallback (`graph.py:594`) is itself invalid (30 validation errors) | New `app/llm/structured.py`, below | One extra paid call per bad output |
| **S7** | `server.py:287` checks only that the name is known | Compare with the graph's real pause, then claim the session atomically | See "Resume" |
| **S9** new | LangGraph returns an empty snapshot for a new thread, so `graph.py:943` reports `complete` and polling stops. After a resume it still reports the old pause | Derive API status from `sessions.status` first, then the graph | Frontend must handle `failed` |
| **S10** new | Redelivery applies the answer again. Reproduced in memory: the first 3b answer was also used for the next 3b question | The task carries the checkpoint id it answers and applies the answer only if that is still current | – |
| **S11** new | `login_doctor` signs in on the shared service-role client (`supabase_db.py:87`), and supabase-py then swaps that client's auth header to the doctor's token | Use a separate anon client for login and signup | – |
| **S12** new | `CRAGCoTStep.conclusion` is `str` only (`crag.py:25`): the Q4 bug again | Turn list/dict into text before validation | – |
| **E3** | `server.py:75` allows `*` with credentials | Read `ALLOWED_ORIGINS` (default: localhost 5173 and 8000); credentials off, since we use Bearer tokens | Another origin must be listed |
| **E4** | `celery_app.py:53-54` uses `CERT_NONE` | `CERT_REQUIRED` + certifi, only for `rediss://` | A bad certificate now fails, as it should |
| **E5** | `server.py:297` logs the response as `displayed_data` | Log the graph's interrupt payload | – |
| **Q4** | Fixed in `CoTStep`; S12 is the remaining half | S12 | – |

#### Limits (S4)

| Limit | Value |
| --- | --- |
| Bedrock connect / read timeout | 10 s / 180 s |
| Bedrock attempts per call | 2 |
| Max output tokens | 16,000 |
| Pipeline deadline per task | 900 s |
| Celery soft / hard limit (Linux prefork only) | 1300 s / 1360 s |
| Redis visibility timeout | 1800 s; must stay longer than any task |
| Supabase HTTP timeout | 15 s |
| Frontend: no change in session status | 8 min → "taking longer than expected" + Check again |

An LLM timeout that survives both attempts fails the session. There is no Celery retry for it, which avoids paying repeatedly; the doctor can press Retry.

#### Parsing (S5): `app/llm/structured.py`
1. Fix in code: strip fences, extract the JSON, normalize, and fill the four metadata fields the LLM must otherwise invent (E6).
2. Validate the schema plus the fields the next node needs (for example, three recommendations with exam types and confidence).
3. If still bad, make **one** LLM repair call.
4. If still bad, raise `LLMOutputError` with the stage and reason, never the raw text. No Celery retry.

Output cut off at the token limit counts as an error. Today LangChain silently closes truncated JSON, which could drop red flags.

#### Resume (S7, S10)
1. API reads the graph. If its pause ≠ `resume_type` → **409**.
2. API runs `UPDATE sessions SET status='running' WHERE id=… AND status='paused_hitl' AND paused_at=<resume_type>`. No row updated → **409**. This stops a double click without a lock.
3. API logs the HITL row and enqueues the task with `expected_checkpoint_id`. If enqueueing fails, the claim is undone → **503**.
4. Only the task marks a session as paused, after the graph stops. The same write inside the five HITL nodes is removed, because it opens a race with step 2.

`retry_failed` works the same way, but claims `status='failed'` and continues from the last checkpoint. If there is no checkpoint, it starts again from the saved complaint text.

#### Errors shown to doctors
New `app/errors.py` holds typed errors with a code and a safe message. `fail_session` stores the code in the existing `current_stage` column instead of raw exception text, which can contain patient data.

#### Frontend
- `src/lib/polling.ts` (new): pure polling rules, including the cap.
- `usePipelineState.ts`, `SessionPage.tsx`, `api/pipeline.ts`: failed screen with Retry, slow screen with Check again, and a clear message on 409.

### Contract check

| Surface | Result |
| --- | --- |
| API routes | Unchanged |
| Celery task names, LangGraph node names | Unchanged |
| Supabase tables and columns | Unchanged; no migration |
| **Explicit additions** | Response `status` can be `failed` (and really returns `running`); new `resume_type` value `retry_failed`; new 409 and 503 responses; new optional task argument `expected_checkpoint_id` |

### Live runs: data and cost

- **Data:** the soak creates one synthetic doctor account in your Supabase project and deletes it, with its rows and checkpoints, at the end. It touches only ids it created. Your existing 2 patients and 1 session stay as they are.
- **How it runs:** a test-only worker script replaces `rag_search`, then starts the normal worker. Nothing test-specific goes into `app/`.

| Item | Estimate |
| --- | --- |
| One session (about 54k input + 18k output tokens, 7 calls) | about $0.50 (range $0.38–0.77) |
| Smoke, trace, DB-drop and kill tests | about $1–2 |
| 20-session soak | about $10 (range $8–15) |
| **Cap for M01** | **$12** |

These are estimates from prompt sizes, not measurements, and $12 is tight. So:
1. Run the free soak (#20) first, to find bugs without paying.
2. Measure **one** real session. If spend so far + 20 × that cost is over $12, I stop and ask before the soak.
3. The harness checks the usage log between sessions and stops before the cap. A failed soak is not rerun without your yes.

## Low-level checklist

"Pass" means the named tests are green, unless stated otherwise.

| # | Check | Proof | Pass looks like | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Aliases work and are lazy | `tests/llm/test_clients.py::test_aliases_resolve_to_one_lazy_client`, `::test_timeouts_and_max_tokens_are_set` | All names reach one client; none is built at import || Passed offline 2026-12-24 (full suite). |
| 2 | Bedrock is reachable | `doctor.py --only bedrock_llm` | PASS || `doctor.py --only bedrock_llm` PASS on 2026-12-24 (`default` profile, `us-east-1`, set in the shell). |
| 3 | S8 | `tests/test_import_hygiene.py::test_app_modules_import_without_env_or_network` | All 8 modules import in a clean process || Passed offline 2026-12-24 (full suite). |
| 4 | S1: dropped DB connection | Offline `tests/pipeline/test_checkpointer.py::test_dead_connection_is_replaced`; live `tests/live/test_db_drop.py::test_run_recovers_after_connection_killed` | The run reaches its next pause || Offline passed; live passed 2026-12-24 against the real Supabase (backends terminated, run reached HITL 2). |
| 5 | S2: retry rules | `tests/worker/test_retry_policy.py::test_transient_errors_retry`, `::test_permanent_errors_do_not_retry`, `::test_retry_continues_from_checkpoint` | Finished nodes are not run again || Passed offline 2026-12-24 (full suite). |
| 6 | S3 | `test_retry_policy.py::test_fail_session_only_after_final_attempt` | Called exactly once || Passed offline 2026-12-24 (full suite). |
| 7 | S4: LLM timeout | `tests/worker/test_timeouts.py::test_slow_llm_marks_failed_once`, `::test_deadline_stops_run_under_solo` | Typed error; one failed write || Passed offline 2026-12-24 (full suite). |
| 8 | S5: malformed output | `tests/llm/test_structured.py`: fenced, prose, `{}`, truncated, Q4 list, repair succeeds, repair fails | At most 1 repair call; no raw text in the error || Passed offline 2026-12-24 (full suite). |
| 9 | S12 / Q4 in CRAG | `tests/pipeline/test_crag_parsing.py::test_list_conclusion_parses` | Parses || Passed offline 2026-12-24 (full suite). |
| 10 | S7: double resume | `tests/api/test_resume.py::test_wrong_type_409`, `::test_second_resume_409`, `::test_parallel_resumes_enqueue_once` | One task enqueued || Passed offline 2026-12-24 (full suite). |
| 11 | S10: redelivery | `tests/pipeline/test_resume_idempotent.py::test_redelivered_3b_answer_is_not_reused` | The second 3b question stays open || Passed offline 2026-12-24 (full suite). |
| 12 | Worker killed mid-task | Offline `tests/worker/test_worker_killed.py::test_rerun_writes_no_duplicates`; live `tests/live/test_worker_kill.py` (real kill, short visibility timeout) | 0 duplicate rows in 4 log tables; session continues || Offline passed; live passed 2026-12-24 after a fix (see log). Local Redis (WSL), not Upstash. |
| 13 | S9 | `tests/api/test_state.py::test_new_session_is_running`, `::test_after_resume_is_running`, `::test_failed_has_safe_message` | Correct status || Passed offline 2026-12-24 (full suite). |
| 14 | Retry a failed session | `test_resume.py::test_retry_failed_continues`, `::test_enqueue_failure_503_releases_claim` | Doctor's input is kept || Passed offline 2026-12-24 (full suite). |
| 15 | S11 | `tests/db/test_auth_client.py::test_login_does_not_change_service_client` | Header unchanged || Passed offline 2026-12-24 (full suite). |
| 16 | E3, E4, E5 | `tests/api/test_cors.py`, `tests/worker/test_tls.py`, `test_resume.py::test_pause_payload_is_logged` | Unknown origin refused; certificate required || Passed offline 2026-12-24 (full suite). |
| 17 | Frontend polling cap | `node --test` on `polling.ts`; browser check against a stub API with a short cap | Requests stop; Retry and Check again work; screenshot || `npm test` 4/4; browser check with a stub API and a 15 s cap: failed screen, Retry, slow screen, polling stopped, Check again resumed it. |
| 18 | Contracts unchanged | `test_graph_structure.py`, `test_task_names.py`, new `tests/api/test_routes_unchanged.py` | Same names and routes || Passed offline 2026-12-24 (full suite). |
| 19 | Real-graph trace (moved from M00) | `trace_smoke.py`, then `trace_check.py` | Spans visible; 0 secrets; 0 unmasked content || 2026-12-24, session `m00-smoke-191ae6ee-837c-4ca8-8ec0-6a32bdb89c28`: 35 spans, 0 secret hits, 0 unredacted fields. The run stops at `rag_node` as expected (no retrieval until M02). |
| 20 | Fake-LLM soak | `tests/live/test_soak.py` with recorded answers, real Redis and Supabase | 20/20, $0 || 20/20 completed on 2026-12-24 (15.5 min, 5 of them through the missing-data loop), 0 duplicate rows, 0 errors in API or worker logs, $0. Real API, worker and Supabase; local Redis in WSL, not Upstash. |
| 21 | **Live soak** | `pytest -m live tests/soak/` | 20/20 reach the final report; 0 crashes; 0 duplicate rows || 2026-12-24: **20/20** consecutive on `openai.gpt-oss-120b-1:0` (set with `BEDROCK_MODEL_ID`; owner asked for a cheaper model), 18 through the missing-data loop, 0 duplicate rows, 142 calls, about $0.32, one repair call that succeeded. Retrieval faked; local Redis, not Upstash. On Claude Sonnet 4.6: 3 completed, 1 failed (the 401 bug, since fixed), no 20-run. |

`tests/conftest.py` must change: live tests need the real `.env`, and the forbidden-import list goes away once #3 passes.

## Definition of done
- [x] Every low-level check has evidence (test output, screenshot, log)
- [x] Tests added and passing: `python -m pytest`
- [x] No new item left undocumented: known-issues, architecture and ADRs updated
- [x] S1–S5, S7–S12, E3–E5, E11, Q4 removed from `known-issues.md`, each with its test named in the commit
- [x] `docs/architecture/overview.md` matches the code
- [x] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
- 2026-12-24 (session 2): plan approved (Bedrock switch added to scope; S9–S12 found while reading the code; E3–E5, E11 included). Branch `m01-stability` cut from `m00-foundation`.
- 2026-12-24 (session 2, execute): items 1–18 done. Found by the live tests and fixed: on Windows, Celery has no event loop, so a task killed with its worker was never redelivered and the case stayed "running" (`app/worker/celery_app.py`, `tests/worker/test_redelivery.py`, live `test_worker_kill.py`). Also fixed: a completed first run was written as `running`. Test-only deviations: the live tests use a local Redis in WSL (Upstash is gone) and run the API and worker with `load_dotenv` disabled. Logged: P11 (checkpoint tables readable by `anon`), S13, S14, E16. No Bedrock call was made: cost $0.
- 2026-12-24 (verify): 18 of 21 checks have evidence. Open: #2 (Bedrock reachable), #19 (real-graph trace), #21 (live soak), all waiting on `AWS_PROFILE`/`AWS_REGION` and, for #21, a new Upstash database. 164 offline tests, ruff, `npm test` 4/4 and `tsc` pass; `doctor.py` 3/7. The 20-session soak ran before the Windows redelivery thread was added; the worker-kill test ran after it. Not marked `done`.
- 2026-12-24 (P11, owner approved): migration `close_checkpoint_tables_to_anon` applied. The 4 checkpoint tables have RLS on and no `anon`/`authenticated` grants, and new `public` tables created by `postgres` get none by default. Evidence: anon REST requests went from 200 to 401 on all 4; `tests/live/test_db_drop.py` passed before and after. `schema.sql` updated; the DO block there was not run against a fresh project. Logged P12.
- 2026-12-24 (session 2, Bedrock): #2 and #19 passed; #21 run once. Spent about $1.20 (trace run $0.50, session $0.70) at the assumed `us.` price. At $0.70 a session, 20 sessions are about $14, over the $12 cap, so the other 19 were not run. The diagnosis step (1C-ii) used 13,470 to 13,992 output tokens of the 16,000 limit and took about 2 minutes. M01 stays `in progress`.
- 2026-12-24 (soak of 19, owner approved a $16 cap): 2 cases completed with 0 duplicate rows, then case 3 failed: `GET /pipeline/state` answered 401 although the token was minutes old. Cause: `get_current_doctor` turned every error into 401, which also signs the doctor out. The original error was swallowed, so a network fault to Supabase is the likely but unproven trigger. Fixed: 503 when the token cannot be checked, 401 only when it is refused (`tests/api/test_auth_errors.py`). The run cost $1.49; M01 total about $2.70. The soak has not been rerun. #21 so far: 3 of 20 completed, 1 failed.
- 2026-12-24 (cheaper model): the owner found Sonnet too costly (about $0.67 a case). `gpt-oss-120b` costs about $0.016 a case (third-party price of $0.15/$0.60 per million tokens, not confirmed from AWS). Its first case failed because the model sent an invalid `examination_datetime`; the server now sets that field itself (`tests/llm/test_exam_metadata.py`). Then 3/3 and 20/20 passed, closing #21. The default model is still Sonnet (ADR 0013); changing it is a separate decision. A completed case says nothing about diagnostic quality: no eval has been run (M05). All 21 checks have evidence; M01 stays `in progress` until the owner reviews and the changes are committed.
- 2026-12-25 (CI): the first run of `m01-stability` on GitHub failed its offline tests (2 in `tests/llm/test_clients.py`). Cause: they built a Bedrock client with the developer's own AWS login, which CI does not have. Fixed in `tests/conftest.py`: offline tests now get placeholder credentials and read no AWS files (`tests/test_offline_aws.py`). Reproduced and verified on Linux with Python 3.12: 176 passed, ruff clean; also 176 on Windows. Not yet run on GitHub.
- 2026-12-25 (done): CI passed on 322b53e; 176 offline tests, ruff, `npm test` 4/4 and `tsc` passed locally. The owner approved marking M01 `done`. Accepted with it: the 20/20 live soak ran on `gpt-oss-120b`, not the default Sonnet 4.6, and on local Redis, not Upstash.
