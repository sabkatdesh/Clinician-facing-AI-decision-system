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

## Pipeline (flow version 2, M06)
| # | Node | Kind | Output |
|---|---|---|---|
| 1 | `stage_1a` | code, or LLM for a text-only start | `IntakeSummary` (age in months, findings present/absent, vitals); updates the patient row |
| 2 | `stage_1b` | LLM | `AIIntegration1Output` (ranked exam recommendations; its advice carries no source) |
| 3 | `hitl_approval_node` | HITL 1 | approve or modify the recommendation |
| 4 | `hitl_exam_input_node` | HITL 2 | structured `exam_findings` (`exam_text` only from old clients) |
| 5 | `findings_node` | code | findings with ids and status (`pipeline/diagnosis/findings.py`) |
| 6 | `candidate_node` | retrieval v2 | up to 8 candidate cards; two abstentions mean `not_in_kb` |
| 7 | `differential_node` | LLM, n samples | ids only: ranked diseases, finding-claim links, unsourced names |
| 8 | `verify_node` | code | drops links it cannot stand behind, merges samples |
| 9 | `confidence_node` | code | High, Moderate or Low, and the questions to ask (`confidence.py`, `missing.py`) |
| 10 | `hitl_missing_data_node` | HITL 3b | only when not High: answers go back to 5; at most 2 rounds |
| 11 | `hitl_diagnosis_node` | HITL 3 | the doctor picks; code writes `final_reports`; END |

- **Structured input (ADR 0021):** the form sends `intake` with `/pipeline/start` and `pipeline/diagnosis/intake.py`
  turns it into the 1A summary (°F to °C in code). The exam items are data in `frontend/src/lib/examCatalog.ts`;
  an untouched item is not sent.
- **Labs (ADR 0022):** `app/clinical/ranges.py` applies the cited ranges in `ranges.yaml`; `GET /reference-ranges`
  serves them to the screens. Results typed at HITL 2 or 3b are state `labs`, and each becomes one finding with its
  flag (`pipeline/diagnosis/labs.py`).
- **Awaiting report:** resume type `hitl_3b_await_report` starts no task. The API marks the session
  `current_stage = 'awaiting_report'` and keeps the partial answers in `hitl_logs`; the worklist lists such cases and
  the form refills. Nothing resumes, expires or closes them.
- **Lab photo:** `POST /lab-reports/extract` (`app/llm/lab_photo.py`, Claude Haiku 4.5), off unless
  `LAB_PHOTO_ENABLED`. The file is not stored; each value must be confirmed by the doctor.
- **Entry time:** the browser adds up visible time per case (`lib/entryTimer.ts`); CSV export in Settings.
- **Ages (R34):** `candidate_node` removes claims that state another age group before anything reads the card
  (`ages.py`). Danger signs written for under-fives stay for older children.
- **Verifier limit:** it proves the claim is on the card and has a source, not that the finding matches it (R33).
- **Out of the knowledge base:** coverage list, cited names from card claims, and the model's own names in a box marked
  as unsourced (ADR 0019).
- **Confidence (ADR 0020):** sample agreement, margin and supported card criteria, never a percentage. Thresholds are
  in `pipeline/diagnosis/thresholds.yaml`, provisional. The report stores how often that band was right in tuning.
- **Questions:** card claims of the top two diseases that no finding answers. "Cannot check" and "awaiting" are never
  asked again and never read as absent.
- **No treatment amounts before the diagnosis:** claims that carry one are left out of the cards the step reads
  (`doses.py`).
- **Payloads** are checked before the session is claimed (`pipeline/diagnosis/answers.py`): 422. A case from the graph
  before M06 is neither resumed nor closed: 409 `legacy_session`.
- **Needed to run:** `KNOWLEDGE_DB_URL` pointing at a database with cards and `CARDS_BETA=true` (the main database has
  no cards yet); otherwise the step stops with a configuration error.

## Retrieval (app.retrieval.v2, app.knowledge; ADR 0018)
- **Candidates from findings** (`service.candidates_for`): claim-level index `knowledge.card_index` (Titan by default,
  `CARD_EMBEDDING_MODEL_ID` can change it), vector + full-text, weighted RRF, then one listwise LLM rerank
  (`RERANK_MODEL_ID`).
- **Cards** are read whole (`cards.fetch_cards`): claims with source and page. The pipeline sends no dose to the model.
- **Context for a named disease** (card, else a search inside its mapped sections) exists in `v2/` for the eval; the
  pipeline does not use it. The M05 baseline keeps its own query builder in `eval/retrieval/systems.py`.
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
- Supabase: auth, tables for doctors, patients, sessions, stage logs, HITL logs, CRAG attempts (no longer written), final reports
  (DDL in [`schema.sql`](schema.sql)), LangGraph checkpoint tables.
- `knowledge` schema (same Postgres, `db/migrations/`): sources, documents, diseases, sections, chunks, tables, figures, cards and reviews, the card index and the disease-section map. RLS on with no policies and no grants: only the backend's direct connection reads it.
- Upstash Redis: Celery broker/backend only (certificate verified on `rediss://`).

## Run commands

```
uvicorn app.api.server:app --reload
celery -A app.worker.celery_app worker -P solo -l info
```

Browser checks without Supabase tables, a queue or a login: `python scripts/e2e_server.py` (fake model; `--real-model`
uses Bedrock and the dev cards), then `npm run dev`.

## Models
- 1A and 1B use the one Claude Sonnet 4.6 client on Amazon Bedrock (`app/llm/clients.py`, ADR 0013), built on first call.
- The differential uses `DIFFERENTIAL_MODEL_ID` (default gpt-oss-120b, `DIFFERENTIAL_SAMPLES` = 3); the rerank uses
  `RERANK_MODEL_ID`.

## Observability and CI (M00)
- **Tracing:** every `app.stream(...)` call in `app/pipeline/graph.py` gets its config from `_traced_config(thread_id)`, which returns the thread id plus a Langfuse `CallbackHandler` when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set (`app/observability/tracing.py`). Callbacks reach the LLM calls inside the nodes through LangChain's context, so no node was edited. Metadata-only by default; error text is reduced to the exception type; any tracing failure is logged and the pipeline runs untraced. See ADR 0012. `update_state` and `get_pipeline_state` are not traced.
- **Health check:** `scripts/doctor.py` checks Supabase REST, Supabase Postgres, Upstash Redis, Bedrock (chat and Titan embeddings), the `knowledge` schema and Cohere.
- **Tests and CI:** `tests/` mirrors `app/`; the offline harness is described in `docs/testing.md`. `.github/workflows/ci.yml` runs on every push and pull request, with no secrets: ruff, `pytest -m "not live and not eval"`, and a frontend `tsc` typecheck and Vitest tests.
- **Frontend build output** (`frontend/assets/`, `*.tsbuildinfo`) is git-ignored. After a fresh clone, run `cd frontend; npm run build` before serving the built UI from FastAPI.

## Known issues
Moved to [`../status/known-issues.md`](../status/known-issues.md).
