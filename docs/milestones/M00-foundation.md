# M00: Engineering foundation

- **Status:** verifying (offline checks done; live checks #3, #4, #5, #6, #10 and Q2 wait on the owner)
- **Version / stage:** V1 · cross-cutting
- **Branch:** `m00-foundation`
- **Depends on:** none
- **Plan reference:** `docs/testing.md`; `docs/architecture/infrastructure.md`; known-issues E1, E2, Q3

## Goal
A test suite exists and runs in CI, every pipeline run produces a trace, and one command reports the health of every external service. Every later milestone builds on this.

## Out of scope
- Fixing the stability bugs (M01). M00 only makes them observable and testable.
- Any change to pipeline behavior.

## High-level checklist (what must be true)
- [ ] `tests/` exists (mirrors `app/`), with synthetic fixtures only.
- [ ] `pyproject.toml` defines the pytest config, the markers `unit` / `integration` / `live` / `eval`, and ruff.
- [ ] GitHub Actions runs lint + `pytest -m "not live and not eval"` on every push, with no secrets.
- [ ] Langfuse tracing wraps every LLM call and every graph node; a trace shows per-node latency.
- [ ] `scripts/doctor.py` checks each service (Supabase REST, Supabase Postgres, Upstash Redis, Azure LLM, Azure embeddings, Cohere) and prints PASS/FAIL per service.
- [ ] Q3 (Azure embedding 401) is re-verified: closed, or kept with the current error.

## Design (filled in during plan mode, before coding)
- **Approach:** add the safety net around the code as it is; do not change behavior. Tests run offline by neutralizing dotenv, stripping env vars and blocking the network in `tests/conftest.py`. Modules with import-time side effects (S8) are never imported in tests; they are checked with `ast`. Tracing uses Langfuse through the LangChain/LangGraph callback, passed in the `config` of each `app.stream(...)` call, so no node is edited.
- **Owner decisions (2026-12-22):**
  - Traces are **metadata-only by default**. Content capture needs `LANGFUSE_CAPTURE_CONTENT=true` **and** `APP_ENV` in dev/development/local, synthetic cases only. Secrets are always scrubbed.
  - Ruff: new code strict; legacy files get per-file-ignores for the codes they already violate, and the debt is logged in known-issues.
  - Extra scope: **E7** (frontend build artifacts out of git) and a **frontend typecheck** job in CI.
  - Live tracing proof: `scripts/trace_smoke.py` drives the real graph with empty session/patient IDs (no Supabase table writes). It is expected to fail at `rag_node` (Weaviate is dead) and that shows as an error span.
- **Files to change:** `pyproject.toml`, `requirements.txt` (+langfuse), `requirements-dev.txt`, `tests/**`, `app/config.py` (+`langfuse_settings()`), `app/observability/{redact,tracing}.py`, `app/pipeline/graph.py` (only the 5 `app.stream` calls get a traced config), `scripts/{doctor,trace_smoke,trace_check}.py`, `.github/workflows/ci.yml`, `.gitignore` (+E7), docs.
- **Facts found while building:** Langfuse's `mask` covers input/output/metadata only. The error `status_message` is built from `str(error)` and is not masked, so `app/observability/tracing.py` overrides `_get_error_level_and_status_message` to send the exception type only (ADR 0012). LangGraph interrupts are control flow and stay at level `DEFAULT`, not `ERROR`. `graph.py` has 6 `app.stream` calls (not 5): `run_pipeline` + 5 `resume_after_*`. `langfuse` upgraded `opentelemetry-api` 1.45.1 -> 1.46.2, so that pin changed in `requirements.txt`.
- **Data / schema changes:** none.
- **Decisions taken (link ADRs):** ADR 0012 (Observability: Langfuse, metadata-only by default), written in this milestone.
- **Risks:** S8 makes 8 modules unimportable offline (graph, crag, supabase_db, server, celery_app, plus `llm/clients`, `llm/prompts`, `retrieval/chapters`). Linux CI may not install the Windows-frozen `requirements.txt`. The Langfuse SDK API must be checked against the installed version. The frontend typecheck may already fail.
- **Out of scope here:** fixing S1-S8, eslint, pre-commit, a Supabase dev project, tests of `search.py` (M05 rewrites it), spans for FastAPI/Celery themselves.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Offline tests pass with the network blocked | `.venv\Scripts\python.exe -m pytest -m "not live and not eval"`; `tests/test_offline_guard.py` proves the block | 2026-12-22: `pytest -m "not live and not eval"` -> **81 passed in 0.95s**. Network block proven by `tests/test_offline_guard.py`; also a deliberately bad probe test (S8 import + public socket) failed with `AZURE_OPENAI_API_KEY is missing` and `NetworkBlocked`, then was deleted. |
| 2 | Lint passes | `ruff check .` and `ruff format --check` on the new paths | `ruff check .` -> All checks passed! `ruff format --check` on new paths -> 19 files already formatted. Legacy baseline: 78 violations listed per file in `pyproject.toml` (E10). |
| 3 | CI green, no secrets | GitHub Actions run link (backend + frontend jobs); `tests/ci/test_workflow.py` | |
| 4 | Tracing wraps every node and LLM call, with per-node latency | offline: `tests/observability/test_callback_propagation.py`, `tests/pipeline/test_graph_structure.py`; live: `scripts/trace_smoke.py` then `scripts/trace_check.py --session <thread>`; Langfuse screenshot | offline part done: `test_callback_propagation.py` (callbacks reach nodes + LLM calls across interrupt/resume) + `test_graph_structure.py` (all 6 `app.stream` calls use `_traced_config`): 25 passed. **Live part (owner decision 2026-12-22):** proved with `scripts/trace_smoke.py --toy` then `scripts/trace_check.py --session <id> --marker <m>` on a fake-LLM graph through the real tracing module and real Langfuse (Azure is gone and Supabase is paused, so the real graph cannot run). **The same proof on the real graph moves to the Bedrock step.** **Toy run 2026-12-24** (session `m00-toy-5a7a7ccd-08ec-4696-beeb-b3cc55d86e8a`): `trace_check.py` read 13 spans from Langfuse (v2 observations API). |
| 5 | No secrets or PHI in traces | offline: `test_redact.py`, `test_tracing.py`; live: `trace_check.py` reports 0 secret hits and 0 unredacted content fields | offline part done: `test_redact.py` + `test_tracing.py`: 31 passed. **Live part (toy graph, see #4):** `trace_check.py` must report 0 secret hits, 0 unredacted content fields and 0 marker hits, and the failing node must show `ERROR` with the exception type only. **Toy run 2026-12-24** (same session, marker `TOYPHI-adf8ceae83`): 0 secret hits, 0 unredacted content fields, marker absent, exit 0. |
| 6 | Doctor script | `python scripts/doctor.py` output; `tests/scripts/test_doctor.py` | `tests/scripts` + `tests/ci`: 16 passed. **Live run 2026-12-22 (works as a tool, result is bad news): 1/7 passed.** `PASS cohere`; `FAIL supabase_rest` and `supabase_postgres` (project `ClinicianDiagnosis` is `INACTIVE`/paused per the Supabase connector); `FAIL upstash_redis`, `azure_llm`, `azure_embeddings[search]`, `azure_embeddings[index]` (host NXDOMAIN on 1.1.1.1 and 8.8.8.8). Exit code 1. |
| 7 | Fixture tests for pure modules | `pytest tests/validation tests/retrieval/test_query_builder.py tests/schemas` | `pytest tests/validation tests/retrieval/test_query_builder.py tests/schemas` -> 22 passed. |
| 8 | S8: no side-effect module imported offline | `tests/test_import_hygiene.py` + the conftest collection check | `tests/test_import_hygiene.py` + conftest runtime guard + probe above: 12 passed (with #9). |
| 9 | Stability guards (node and task names unchanged) | `tests/pipeline/test_graph_structure.py`, `tests/worker/test_task_names.py` | `tests/pipeline/test_graph_structure.py` (12 node names) + `tests/worker/test_task_names.py`: passed. |
| 10 | Q3 re-verified | doctor `azure_embeddings` lines; known-issues updated | Doctor 2026-12-22: both `azure_embeddings[search]` and `[index]` fail with `getaddrinfo failed` (NXDOMAIN on two public resolvers), so Q3 is no longer a 401: the Azure resource is gone. Q3 kept open in known-issues with this error (milestone M02). |
| 11 | Q1 / Q2 closed | Q1: `app/retrieval/chapters.py` exists and `graph.py` imports it; Q2: CI install log | Q1: `app/retrieval/chapters.py` exists and `graph.py:42` imports it -> closed. Q2: **pending CI install log**. |
| 12 | E7 done | `git ls-files frontend/assets frontend/tsconfig.tsbuildinfo` is empty; `git status` clean after `npm run build` | `git ls-files frontend/assets frontend/tsconfig.tsbuildinfo` -> 0 files; after a real `npm run build`, `git status frontend` shows no new or modified files (only the 3 staged removals). |
| 13 | Frontend typecheck | `npx tsc -p tsconfig.json` locally + the CI frontend job | `npx tsc -p tsconfig.json` -> exit 0, no errors. CI job pending push. |
| 14 | Tracing fails open | test in `test_tracing.py`: broken init gives an untraced config and raises nothing | `tests/observability/test_tracing.py::test_tracing_fails_open_*` passed. |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] `docs/architecture/overview.md` matches the code
- [ ] `CLAUDE.md` "Commands" section has the real test, lint and doctor commands
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
- 2026-12-22 (session 1): plan approved; wrote tests first, then `pyproject.toml`, `tests/` (81 offline tests), `app/observability/{redact,tracing}.py`, `langfuse_settings()` in `app/config.py`, the `_traced_config` edit in `graph.py` (6 stream calls, nothing else), `scripts/{doctor,trace_smoke,trace_check}.py`, `.github/workflows/ci.yml`, E7. Offline checks 1, 2, 7, 8, 9, 11 (Q1), 12, 13, 14 have evidence; docs and ADR 0012 updated. **Still open:** #3 CI (needs push; remote returned 403 earlier), #4/#5 live trace (needs Langfuse keys in `.env`), #6/#10 doctor live run + Q3, Q2 (CI install log). Not committed.
- 2026-12-22 (session 1, later): ran `scripts/doctor.py` live with the owner's OK. **1/7 passed** (Cohere only). Supabase project is paused; Upstash and both Azure hosts no longer exist in DNS. This blocks live checks #4/#5 (`trace_smoke.py` needs the Postgres checkpointer and an LLM) and the real CI/push evidence for #3 is still open. Found and fixed a leak in the doctor itself (libpq printed the project ref via the DB user name); added a test. Logged E13, updated `infrastructure.md` and Q3. Owner is creating a Langfuse account. Next: owner restores/recreates Supabase, Upstash and Azure, then `doctor.py` -> `trace_smoke.py` -> `trace_check.py`.
- 2026-12-22 (session 1, end): owner confirmed Azure credits are gone. Decision: switch the LLM to AWS Bedrock (Claude Sonnet 4.6, us-east-1, budget about $22) **as a separate step after M00 verify**, not inside M00 (M00 must not change pipeline behavior). It needs ADR 0013 and a change to `app/llm/clients.py`. The app will need its own AWS credentials (a profile, `AWS_PROFILE` and `AWS_REGION` in `.env`; never keys in chat). Waiting on the owner: reconnect the AWS connector, restore Supabase, add the Langfuse keys, fix the GitHub 403. M00 stays `in progress`.
- 2026-12-22 (session 1, later): owner agreed to prove live tracing with a **toy graph** now and the real graph in the Bedrock step. Added `scripts/trace_smoke.py --toy` (fake LLM, interrupt + resume, a node that fails on purpose with a synthetic marker in its message) and `--marker` in `scripts/trace_check.py`; 89 offline tests pass. Remaining for M00: owner adds the `LANGFUSE_*` keys and fixes the GitHub push; then run `trace_smoke.py --toy`, `trace_check.py`, and read the CI result.
- 2026-12-24 (during M01): toy trace proof for #4/#5 passed. Fixed on the way: the code read `LANGFUSE_HOST` while `.env` sets `LANGFUSE_BASE_URL` (both work now); `trace_check.py` moved to the v2 observations API (v1 was removed) and ignores platform fields that carry the Langfuse public key. The span `ERROR` status was not re-checked by eye. Real-graph proof stays in M01 #19.
