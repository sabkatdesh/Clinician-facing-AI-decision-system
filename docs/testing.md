# Testing and debugging

**Every milestone is proven by tests, not by eye.** A bug fix lands together with a test that would have caught it.

## Test layers

| Marker | What it covers | Needs | When it runs |
| --- | --- | --- | --- |
| `unit` | pure functions: validators, parsers, chunking, card schema, citation verifier, confidence math, (later) dosing engines | nothing | every push (CI) |
| `integration` | the graph with a **mocked LLM**, the API with TestClient, the repository against the **dev** Supabase or a local Postgres | dev DB | locally; in CI where possible |
| `live` | real Bedrock, Supabase and Redis calls; soak tests | `.env` | manually or nightly; never on every push |
| `eval` | dataset runs (`eval/`), compared with the stored baseline | `.env` + datasets | when a milestone touches retrieval or diagnosis |

Commands (also in `CLAUDE.md`). Plain `pytest` already means the offline run; `-m live` and `-m eval` must be asked for:

```powershell
.venv\Scripts\python.exe -m pytest -m "not live and not eval"   # default, offline
.venv\Scripts\python.exe -m pytest -m live                      # real services
.venv\Scripts\python.exe -m eval.run retrieval                  # see docs/evaluation/framework.md
ruff check .
```

Dev-database tests (they read `DEV_SUPABASE_*` from `.env` and roll back what they write):

```powershell
.venv\Scripts\python.exe -m pytest -m integration tests/knowledge
```

## Conventions

- Tests live in `tests/` and mirror `app/`, e.g. `tests/retrieval/test_fusion.py`.
- **Synthetic data only.** Fixtures go in `tests/fixtures/`. Never commit real patient data.
- **Mock the LLM** with recorded responses, including recorded **bad** outputs (malformed JSON, the Q4 sample), so the failure paths are tested.
- Every `app` module imports without env or network (`tests/test_import_hygiene.py`). Keep it that way: read env and build clients on first use.
- An unmarked test is `unit`. Tests that call real services are `@pytest.mark.live`; they are the only tests allowed to open sockets.
- Each milestone's low-level checklist names the exact test that proves each item.

## The offline harness (`tests/conftest.py`)

It runs before any test imports `app`, so it neutralizes the S8 side effects without touching app code:

1. `dotenv.load_dotenv` is a no-op, so the real `.env` is never read (`app/config.py` calls it with `override=True`).
2. Every service and secret env var is removed before each test. A test sets what it needs with `monkeypatch.setenv`.
3. Sockets to anything but loopback raise `NetworkBlocked`, unless the test is `live` or `integration`.
4. Modules are imported freely; a new import-time side effect fails `tests/test_import_hygiene.py`.

`tests/test_offline_guard.py` tests the harness itself. Fixtures in `tests/fixtures/` are synthetic JSON; load one with the `load_fixture` fixture.

## Live tests (M01)

`tests/live/` runs the real API and Celery worker against the real Supabase with a **fake model and fake retrieval** (`fake_worker.py`), so it costs nothing. It creates one synthetic doctor account and removes it afterwards.

```powershell
.venv\Scripts\python.exe -m pytest -s -m live tests/live
```

It needs the `SUPABASE_*` names and a Redis: `UPSTASH_REDIS_URL` in `.env`, or `LIVE_REDIS_URL` in the shell for a local one. `SOAK_SESSIONS` sets the soak length (default 20). A local Redis must be version 6 or newer (the Windows 3.0 port rejects `HELLO`); Redis in WSL works.

The frontend rules are tested with `cd frontend; npm test`.

## Tracing checks

- Offline: `tests/observability/` (secret scrubbing, mask policy, fail-open, error-text sanitizing, and a toy graph that proves callbacks reach nodes and LLM calls across interrupt + resume).
- Live, toy graph: `scripts/trace_smoke.py --toy` runs a fake-LLM LangGraph (two LLM calls, an interrupt, a resume, and a last node that fails on purpose) through the real tracing module and the real Langfuse backend. A synthetic marker string is in its input and in the error text. It needs only the `LANGFUSE_*` keys.
- Live, real graph: `scripts/trace_smoke.py` runs one synthetic case through `app/pipeline/graph.py` (needs Supabase and a working LLM).
- Audit: `scripts/trace_check.py --session <id> [--marker <m>]` prints the spans with latency and fails if it finds a credential, an unmasked payload, or the marker.

## Kinds of tests we rely on

- **Fault injection (M01):** a dropped DB connection, an LLM timeout, malformed JSON, a double resume, a killed worker.
- **Soak (M01):** 20 sequential synthetic sessions, zero failures.
- **Ingestion QA (M03a):** `python -m app.ingestion.run qa --profile nelson-essentials` (outline and text coverage, orphans, duplicates, fingerprint; exit 1 on a failed gate). Needs the book PDF.
- **Table gate (M03a):** `scripts/gold_review.py` opens the local page where the owner checks the gold tables; `python -m eval.run ingestion-tables` scores checked tables only. `--unchecked` scores drafts too and never passes. Results hold table numbers and scores, no cell text.
- **Retrieval and diagnosis evals (M05, M06, M08):** see the [framework](evaluation/framework.md).
- **Browser e2e (M06, M07):** the full case through HITL 3 in the preview browser.

## Debugging playbook

1. **Reproduce** with a synthetic case. Note the session or thread ID.
2. **Trace:** open the Langfuse trace to see which node failed, its latency and the error type. Traces are metadata-only (ADR 0012), so there is no patient or LLM text in them. For content, reproduce a synthetic case locally with `LANGFUSE_CAPTURE_CONTENT=true` and `APP_ENV=dev`.
3. **Services:** run `python scripts/doctor.py`, which reports PASS/FAIL per external service.
4. **Replay:** load the LangGraph checkpoint for the thread and re-run from the failing node.
5. **Regression:** if quality dropped, diff `eval/results/` against the last baseline.
6. **Fix:** write the failing test first, then fix the code, and log the root cause in the milestone progress log.
7. If the bug is out of scope for the current milestone, record it in [`status/known-issues.md`](status/known-issues.md) and don't fix it on the side.
