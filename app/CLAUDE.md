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

- Five modules do work at import time: graph, crag, supabase_db, server, celery_app. Importing them needs env vars and network access. In offline tests, don't import them; check their structure (e.g. with `ast`) instead.
- `graph.py` opens one long-lived Postgres connection at import (known issue S1).
- Celery on Windows must run with `-P solo`.
- Pydantic parse failures from the LLM are a known class of errors (S5, Q4). Handle them explicitly; don't let a retry hide them.

## Conventions

- Python 3, type hints on public functions.
- Absolute imports: `from app.<pkg>.<module> import ...`.
- Use `logging`, not `print`, in new code. Never log patient-identifying fields or secrets.
- Tests go in `tests/` and mirror this tree, e.g. `tests/retrieval/test_search.py`. Use synthetic data only.
