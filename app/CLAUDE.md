# Backend (`app/`) notes

## Layout

| Package | Role |
| --- | --- |
| `config.py` | the single place for env-var names, defaults and SSL setup. Read env only here. |
| `api/server.py` | FastAPI routes, Supabase JWT auth, serves the built frontend. |
| `worker/celery_app.py` | Celery tasks: start and resume the pipeline. |
| `pipeline/graph.py` | LangGraph `PipelineState`, all nodes, routing, `run_pipeline`, `resume_after_*`. |
| `pipeline/crag.py` | the CRAG prompt and chain, `CONFIDENCE_THRESHOLD`, `MAX_CRAG_ATTEMPTS`. |
| `llm/clients.py` | the one Bedrock client (ADR 0013), built on first call. Every model alias points to it. |
| `llm/structured.py`, `llm/stage_rules.py` | parse, check and repair LLM JSON. |
| `errors.py`, `deadline.py` | typed errors, the retry rule, safe messages; the per-task time limit. |
| `pipeline/checkpoint.py` | the Postgres connection pool for the checkpointer. |
| `llm/prompts.py` | prompts, parsers, chains. |
| `retrieval/` | today's path: `query_builder.py`, `search.py`. `v2/` (cards, claim index, rerank, section fallback; M05) runs only with `RETRIEVAL_V2=true`; `v2/adapter.py` is what `rag_node` calls. |
| `knowledge/` | `store.py` (the only knowledge SQL, with `db/migrations/`), `embeddings.py`, `fusion.py`. |
| `schemas/clinical.py` | Pydantic models for LLM outputs. |
| `validation/validators.py` | pure validation functions. |
| `db/supabase_db.py` | Supabase reads and writes. |

## How HITL works

- A HITL node calls `interrupt()`. The Celery task ends, marks the session paused, and the graph waits in the Postgres checkpoint.
- The resume route checks the graph's pause and claims the session with one update; only the task writes "paused".
- A resume task applies the answer only if the checkpoint is still the one the doctor saw, then `app.stream(None, config)`.
- A node that has already received its input returns `{}` and moves on.

## Gotchas

- No module does work at import time. Read env and build clients on first use.
- `app/config.py` calls `load_dotenv(override=True)`: importing it in a test would load the real `.env`. The test harness turns `load_dotenv` into a no-op.
- Tracing: `graph.py` passes `_traced_config(thread_id)` to every `app.stream` call (`app/observability/tracing.py`). Traces are metadata-only by default (ADR 0012). Never log or trace patient text or exception messages from LLM output.
- On Windows, `-P solo` has no Celery time limits and no event loop: `deadline.py` bounds tasks, and a thread in `celery_app.py` redelivers lost ones.
- Celery on Windows must run with `-P solo`.
- Use `structured_chain` for every LLM call that must return JSON. Never put reply text in an exception.

## Conventions

- Python 3, type hints on public functions.
- Absolute imports: `from app.<pkg>.<module> import ...`.
- Use `logging`, not `print`, in new code. Never log patient-identifying fields or secrets.
- Tests go in `tests/` and mirror this tree, e.g. `tests/retrieval/test_search.py`. Use synthetic data only.
