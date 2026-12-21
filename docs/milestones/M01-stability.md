# M01: Stability

- **Status:** planned
- **Version / stage:** V1 · cross-cutting
- **Branch:** `m01-stability`
- **Depends on:** M00
- **Plan reference:** `docs/status/known-issues.md` S1–S5, S7, S8

## Goal
Sessions don't crash, hang or spin. After 20 consecutive synthetic sessions there are zero failures, and every failure that does happen shows a clear error in the UI.

## Out of scope
- Changing prompts, models or clinical logic.
- The flow redesign (M06).

## High-level checklist (what must be true)
- [ ] S1: the checkpointer uses a `psycopg_pool.ConnectionPool` with health checks and reconnect (`app/pipeline/graph.py`).
- [ ] S8: expensive clients are lazily initialised, not created at import.
- [ ] S2/S3: Celery retries only transient errors (network, 429, 5xx); `fail_session` runs only after the final attempt (`app/worker/celery_app.py`).
- [ ] S4: timeouts everywhere:
  - LLM `timeout` + `max_retries` (`app/llm/clients.py`)
  - Celery `soft_time_limit` / `time_limit`
  - the frontend polling cap shows an error and retry UI
- [ ] S5: LLM output parsing uses structured output / JSON schema, a repair step, and a typed `LLMOutputError`. Q4 is closed.
- [ ] S7: the resume endpoint rejects a `resume_type` that doesn't match the graph's current pause.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks: a retry must not re-run a node that already wrote rows, so writes must be idempotent.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | DB connection dropped mid-run → the run recovers | integration test that kills the pool connection | |
| 2 | LLM timeout → typed error, session marked failed once, UI shows it | test with a mocked slow LLM | |
| 3 | Malformed JSON → repair succeeds, or a typed error with no blind retry | unit test with recorded bad outputs (incl. Q4 sample) | |
| 4 | Double resume → second call rejected | API test | |
| 5 | Worker killed mid-task → no duplicate rows | integration test | |
| 6 | Soak: 20 sequential sessions, 0 crashes | `pytest -m live tests/soak/` | |
| 7 | Frontend stops polling after the cap and shows retry | browser check | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] S1–S5, S7, S8 removed from `known-issues.md`, each with its test named in the commit
- [ ] `docs/architecture/overview.md` matches the code
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
