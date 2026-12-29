# Architecture: as built today

> This describes the code as it is **now**. The target design is in [`../plan/`](../plan/). Known bugs and gaps are in [`../status/known-issues.md`](../status/known-issues.md).

## Runtime
Browser → FastAPI (`app.api.server`, Supabase JWT auth) → Celery task (broker/result: Upstash Redis)
→ LangGraph pipeline (`app.pipeline.graph`) → state checkpointed in **Supabase Postgres** (PostgresSaver).
HITL = node calls `interrupt()`; task returns; graph waits in the checkpoint; a resume task calls
`update_state` then `stream(None)`. Redis is NOT the checkpointer (old comments saying so are stale).

## Reliability (M01)
- **Database:** the checkpointer uses a pool (`app/pipeline/checkpoint.py`) that checks each connection before use.
- **Retry:** only transient errors (`app/errors.is_transient`), continuing from the checkpoint. Log rows have deterministic ids and are upserted. A session is marked failed once, with a code, never exception text.
- **Time limits:** Bedrock connect/read 10 s/180 s with 2 attempts; 900 s per task, checked before each node and model call (`app/deadline.py`); Celery 1300/1360 s on Linux; Redis visibility 1800 s; Supabase 15 s; the frontend stops polling after 8 minutes without change.
- **Lost tasks:** Linux redelivers through Celery's event loop; on Windows a thread in `celery_app.py` does the same check.
- **Resume:** 409 unless the graph is paused at `resume_type` and one atomic update claims the session; 503 if the task cannot be queued. The task carries the checkpoint id it answers. `resume_type: retry_failed` continues a failed session.
- **Status:** the API takes `running | paused | complete | failed` from the session row, not from the graph.
- **LLM output:** `app/llm/structured.py` extracts, checks and repairs once; then the session fails with `llm_output_invalid`.

## Pipeline (in-scope part)
| Stage | Node | Model today | Output |
|---|---|---|---|
| 1A | stage_1a | GPT_OSS_20B | PatientInfo (also updates patient row) |
| 1B | stage_1b | GPT_OSS_120B | AIIntegration1Output (6-step CoT, 3 ranked exam recs) |
| HITL1 | hitl_approval_node | — | approve / modify recommendation |
| HITL2 | hitl_exam_input_node | — | doctor types exam findings |
| 1C-i | stage_1c_i | LLAMA_3_70B | SystemicExaminationResults (normalized in `llm/stage_rules.py`) |
| 1C-ii | stage_1c_ii | LLAMA_4_SCOUT | SystemicExaminationCoT (primary + 2 alt diagnoses) |
| HITL3 | hitl_diagnosis_node | — | approve provisional diagnosis / note |
| RAG | rag_node | — | per diagnosis: today's hybrid search (top 15), or retrieval v2 with `RETRIEVAL_V2=true` |
After RAG: crag_node → route_after_crag → hitl_crag_missing_node ↔ crag_node → hitl_crag_node → final report.

## Retrieval (app.retrieval, app.knowledge)
1. `build_query(disease, "diagnosis")`.
2. `retrieval.search.search(query)`: Titan embedding (`knowledge.embeddings`), then `KnowledgeStore.hybrid_search`:
   pgvector cosine (HNSW) and Postgres full-text, joined by reciprocal rank fusion. No rerank and no filter.
3. If nothing is found for the primary diagnosis, `crag.apply_evidence_rule` marks the result unverified and turns a
   `confirmed` verdict into `uncertain`. Since M03b the knowledge tables hold Nelson Essentials.

### Retrieval v2 (`app/retrieval/v2/`, M05, off by default)
`RETRIEVAL_V2=true` makes `rag_node` use it. It serves disease cards (with `CARDS_BETA`, AI-checked ones, labelled).
- **Context for a named disease:** the whole card (claims with their source and page, every dose line). If the disease has
  no card, a search inside its mapped sections (`knowledge.disease_sections`) that returns whole sections. The product
  audience gets no book text from unlicensed sources, so with today's five sources it gets cards only.
- **Candidate diseases from findings** (`service.candidates_for`, not called by the pipeline yet; M06): claim-level index
  `knowledge.card_index` (Titan, as the section chunks; `CARD_EMBEDDING_MODEL_ID` can change it), vector + full-text, weighted RRF, then one listwise LLM rerank (`RERANK_MODEL_ID`).
- Index and disease-section map: `scripts/build_retrieval_index.py` (dev only). Measured by `python -m eval.run retrieval`.

## Ingestion (app.ingestion, offline; nothing in the pipeline uses it yet)
`python -m app.ingestion.run parse|qa --profile nelson-essentials [--pages 377-400]` turns a book PDF into local files under
`data/ingestion/` (git-ignored). The second half (`figures`, `load`, `cost`) labels the headings, reads the figure notes (`data/ingestion/<slug>/notes/`, written by hand or by Claude in a session; unchecked flowchart steps stay out of search), cuts chunks, embeds them and loads one book in one
transaction (`KnowledgeStore.load_document`). Nelson Essentials is loaded in dev and main (M03b). Mollah, the WHO Pocket Book,
BD Dengue 2025 and BD IMCI 2019 (typed transcript) are loaded in dev only (M04a, `load --rules-only-labels`: no model labels
their headings, so most sections are `other`).
1. `profile.py` reads `book_profiles/<book>.yaml`: skipped pages, heading styles, caption patterns, dosing patterns, parser. A second book needs only a new YAML file.
2. `parsers/`: one page to lines, fills, rules, images and tables. `rules` (used, ADR 0015), `pymupdf`, `docling` (in its own `.venv-docling`).
3. `outline.py` ties each PDF outline entry to its printed heading; `assemble.py` puts lines in reading order and into sections; `tables.py` joins continued tables, checks numbers and flags `is_dosing` and `needs_review`.
4. `qa.py` reports coverage, orphans, duplicates and a fingerprint, in numbers only. `artifacts.py` saves each page, so a stopped run continues.

## Disease cards (app.cards, offline; served only by retrieval v2)
`python -m app.cards.run pack|check|event|status|show|report|load`. Cards are drafted and validated by agents into
`data/cards/` (git-ignored); code checks cover schema, citations, numbers and copying (ADR 0017). `load` writes the
AI-checked ones to `knowledge.cards` (migration 0003). `KnowledgeStore.served_card` returns signed cards only;
with `beta=True` (`CARDS_BETA`) also AI-checked ones, labelled. Only `sign_card`, for a doctor, can sign (ADR 0016).
42 of 120 cards exist (M04b paused); they are in dev only.

## Data stores
- Supabase: auth, tables for doctors, patients, sessions, stage logs, HITL logs, CRAG attempts, final reports
  (DDL in [`schema.sql`](schema.sql)), LangGraph checkpoint tables.
- `knowledge` schema (same Postgres, `db/migrations/`): sources, documents, diseases, sections, chunks, tables, figures, cards and reviews, the card index and the disease-section map. RLS on with no policies and no grants: only the backend's direct connection reads it.
- Upstash Redis: Celery broker/backend only (certificate verified on `rediss://`).

## Run commands

```
uvicorn app.api.server:app --reload
celery -A app.worker.celery_app worker -P solo -l info
```

## Models
All model names (GPT_OSS_120B, GPT_OSS_20B, LLAMA_3_70B, LLAMA_4_SCOUT, CRAG_LLM) are aliases of **one** Claude Sonnet 4.6 client on Amazon Bedrock in `app/llm/clients.py` (ADR 0013), built on the first call. The "Model today" column above shows the alias each node uses.

## Observability and CI (M00)
- **Tracing:** every `app.stream(...)` call in `app/pipeline/graph.py` gets its config from `_traced_config(thread_id)`, which returns the thread id plus a Langfuse `CallbackHandler` when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set (`app/observability/tracing.py`). Callbacks reach the LLM calls inside the nodes through LangChain's context, so no node was edited. Metadata-only by default; error text is reduced to the exception type; any tracing failure is logged and the pipeline runs untraced. See ADR 0012. `update_state` and `get_pipeline_state` are not traced.
- **Health check:** `scripts/doctor.py` checks Supabase REST, Supabase Postgres, Upstash Redis, Bedrock (chat and Titan embeddings), the `knowledge` schema and Cohere.
- **Tests and CI:** `tests/` mirrors `app/`; the offline harness is described in `docs/testing.md`. `.github/workflows/ci.yml` runs on every push and pull request, with no secrets: ruff, `pytest -m "not live and not eval"`, and a frontend `tsc` typecheck.
- **Frontend build output** (`frontend/assets/`, `*.tsbuildinfo`) is git-ignored. After a fresh clone, run `cd frontend; npm run build` before serving the built UI from FastAPI.

## Known issues
Moved to [`../status/known-issues.md`](../status/known-issues.md).
