# M00: Engineering foundation

- **Status:** planned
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
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks: import-time side effects (S8) make modules hard to import in tests. Use AST checks or mocks; don't refactor yet.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Offline tests pass with no network | `python -m pytest -m "not live and not eval"` with the network disabled | |
| 2 | Lint passes | `ruff check .` | |
| 3 | CI green | GitHub Actions run link | |
| 4 | Tracing works | one synthetic session → Langfuse trace screenshot with node spans | |
| 5 | No secrets or PHI in traces | inspect the trace: no keys, synthetic patient only | |
| 6 | Doctor script | `python scripts/doctor.py` output | |
| 7 | Fixture tests for pure modules | `tests/validation/`, `tests/retrieval/test_query_builder.py` pass | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] `docs/architecture/overview.md` matches the code
- [ ] `CLAUDE.md` "Commands" section has the real test, lint and doctor commands
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
