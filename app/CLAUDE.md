# Backend (`app/`) notes

## Layout

| Package | Role |
| --- | --- |
| `config.py` | the single place for env-var names, defaults and SSL setup. Read env only here. |
| `api/server.py` | FastAPI routes, Supabase JWT auth, serves the built frontend. |
| `worker/celery_app.py` | Celery tasks: start and resume the pipeline. |
| `pipeline/graph.py` | LangGraph `PipelineState`, all nodes, routing, `run_pipeline`, `resume_after_*`. |
| `pipeline/crag.py` | the CRAG prompt and chain, `CONFIDENCE_THRESHOLD`, `MAX_CRAG_ATTEMPTS`. |
| `llm/clients.py` | the one Azure client. Every model alias points to it. |
| `llm/prompts.py` | prompts, parsers, chains. |
| `retrieval/` | `chapters.py` (chapter matching), `query_builder.py`, `search.py` (hybrid search + rerank). |
| `indexing/build_index.py` | PDF → chunks → Weaviate. |
| `schemas/clinical.py` | Pydantic models for LLM outputs. |
| `validation/validators.py` | pure validation functions. |
| `db/supabase_db.py` | Supabase reads and writes. |

## How HITL works

- A HITL node calls `interrupt()`. The Celery task ends, and the graph waits in the Postgres checkpoint.
- A resume task calls `app.update_state(...)`, then `app.stream(None, config)`.
- A node that has already received its input returns `{}` and moves on.

## Gotchas

- Eight modules do work at import time or import one that does: graph, crag, supabase_db, server, celery_app (S8), plus `llm/clients`, `llm/prompts` and `retrieval/chapters` (they raise or build the Azure client on import). Importing them needs env vars and network access. In offline tests, don't import them; check their structure (e.g. with `ast`) instead. `tests/conftest.py` fails any test that imports one.
- `app/config.py` calls `load_dotenv(override=True)`: importing it in a test would load the real `.env`. The test harness turns `load_dotenv` into a no-op.
- Tracing: `graph.py` passes `_traced_config(thread_id)` to every `app.stream` call (`app/observability/tracing.py`). Traces are metadata-only by default (ADR 0012). Never log or trace patient text or exception messages from LLM output.
- `graph.py` opens one long-lived Postgres connection at import (known issue S1).
- Celery on Windows must run with `-P solo`.
- Pydantic parse failures from the LLM are a known class of errors (S5, Q4). Handle them explicitly; don't let a retry hide them.

## Conventions

- Python 3, type hints on public functions.
- Absolute imports: `from app.<pkg>.<module> import ...`.
- Use `logging`, not `print`, in new code. Never log patient-identifying fields or secrets.
- Tests go in `tests/` and mirror this tree, e.g. `tests/retrieval/test_search.py`. Use synthetic data only.
