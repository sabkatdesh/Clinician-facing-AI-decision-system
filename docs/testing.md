# Testing and debugging

**Every milestone is proven by tests, not by eye.** A bug fix lands together with a test that would have caught it.

## Test layers

| Marker | What it covers | Needs | When it runs |
| --- | --- | --- | --- |
| `unit` | pure functions: validators, parsers, chunking, card schema, citation verifier, confidence math, (later) dosing engines | nothing | every push (CI) |
| `integration` | the graph with a **mocked LLM**, the API with TestClient, the repository against the **dev** Supabase or a local Postgres | dev DB | locally; in CI where possible |
| `live` | real Azure, Supabase and Redis calls; soak tests | `.env` | manually or nightly; never on every push |
| `eval` | dataset runs (`eval/`), compared with the stored baseline | `.env` + datasets | when a milestone touches retrieval or diagnosis |

Commands are added to `CLAUDE.md` in M00:

```powershell
.venv\Scripts\python.exe -m pytest -m "not live and not eval"   # default, offline
.venv\Scripts\python.exe -m pytest -m live                      # real services
.venv\Scripts\python.exe -m eval.run retrieval                  # see docs/evaluation/framework.md
ruff check .
```

## Conventions

- Tests live in `tests/` and mirror `app/`, e.g. `tests/retrieval/test_fusion.py`.
- **Synthetic data only.** Fixtures go in `tests/fixtures/`. Never commit real patient data.
- **Mock the LLM** with recorded responses, including recorded **bad** outputs (malformed JSON, the Q4 sample), so the failure paths are tested.
- Modules with import-time side effects (S8) are not imported in `unit` tests until M01 makes them lazy. Check their structure (e.g. `ast`) instead.
- Each milestone's low-level checklist names the exact test that proves each item.

## Kinds of tests we rely on

- **Fault injection (M01):** a dropped DB connection, an LLM timeout, malformed JSON, a double resume, a killed worker.
- **Soak (M01):** 20 sequential synthetic sessions, zero failures.
- **Ingestion QA (M03):** outline coverage, text coverage, table cell accuracy, idempotency.
- **Retrieval and diagnosis evals (M05, M06, M08):** see the [framework](evaluation/framework.md).
- **Browser e2e (M06, M07):** the full case through HITL 3 in the preview browser.

## Debugging playbook

1. **Reproduce** with a synthetic case. Note the session or thread ID.
2. **Trace:** open the Langfuse trace (M00) to see which node failed, its inputs and outputs, latency and retrieved IDs.
3. **Services:** run `python scripts/doctor.py` (M00), which reports PASS/FAIL per external service.
4. **Replay:** load the LangGraph checkpoint for the thread and re-run from the failing node.
5. **Regression:** if quality dropped, diff `eval/results/` against the last baseline.
6. **Fix:** write the failing test first, then fix the code, and log the root cause in the milestone progress log.
7. If the bug is out of scope for the current milestone, record it in [`status/known-issues.md`](status/known-issues.md) and don't fix it on the side.
