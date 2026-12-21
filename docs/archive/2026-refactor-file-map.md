# FILE_MAP — old → new (authoritative for the refactor)

Legend: MOVE = rename/move only · SPLIT = mechanical split, no logic edits · DELETE · NEW.
"Import-time effects" = work done when the module is imported (smoke tests must NOT import these offline).

| Old file | New path | Op | Import-time effects / notes |
|---|---|---|---|
| main_2.py | app/pipeline/graph.py | MOVE | Builds PostgresSaver checkpointer + compiles graph at import (likely opens a Supabase PG connection — verify). Contains PipelineState, all stage/HITL/RAG/CRAG nodes, routing, `run_pipeline`, `get_pipeline_state`, 5 `resume_after_*`. Do NOT split in this phase. Imports `RedisSaver` (line ~23) — verify unused, then delete (T-R7). |
| crag.py | app/pipeline/crag.py | MOVE (frozen) | Creates Gemini client at import. Holds CONFIDENCE_THRESHOLD=0.90, MAX_CRAG_ATTEMPTS=3. |
| prompts.py | app/llm/clients.py + app/llm/prompts.py | SPLIT | clients.py = the 4 ChatGroq objects (+ later Azure swap). prompts.py = parsers, 4 PromptTemplates, 4 chains. `ChatGoogleGenerativeAI` import in prompts.py is unused → delete in T-R7. Keep the 4 model variable names until Phase 5. |
| models.py | app/schemas/clinical.py | MOVE | Pydantic models only. No split now. |
| validators.py | app/validation/validators.py | MOVE | Pure functions. Offline smoke OK. |
| chapter_findings.py | app/retrieval/chapters.py + app/retrieval/data/chapter_list.json | SPLIT | Hardcoded chapter list (~lines 40–500) → JSON, loaded at call time. Has its OWN Groq client (must be covered by LLM swap). Entry fn: `get_chapter_matches`. |
| rag_llm.py | app/retrieval/query_builder.py | SPLIT+DELETE | Keep only `build_query`. `orchestrate()` and `from main import run_pipeline` are dead → delete. |
| filter_by_rag_2.py | app/retrieval/search.py | MOVE | Entry fn `main(query, target_chapter_numbers, disease_term)` — keep name/signature. Existing `__main__` demo hits Weaviate → move under `--live`; add offline self-test of pure functions. |
| abstruct_retriving.py | app/indexing/list_chapters.py | MOVE | Runs Weaviate queries at import (no main guard) → wrap in `main()` + guard (allowed: structure only). |
| 3_new_indexing.py | app/indexing/build_index.py | MOVE | Reads env at import; default COLLECTION_NAME differs from retrieval → both read `app.config`. |
| 3_new_indexing_1.py | — | DELETE | Byte-identical duplicate. |
| database.py | app/db/supabase_db.py | MOVE | `os.environ[...]` at import (raises if missing). |
| api.py | app/api/server.py | MOVE | `os.environ[...]` at import; mounts `frontend/` folder; imports celery tasks + db + pipeline. |
| celery_app.py | app/worker/celery_app.py | MOVE | `os.environ["UPSTASH_REDIS_URL"]` at import. Task name strings must stay `tasks.run_pipeline_task` / `tasks.resume_pipeline_task`. Task bodies import `main_2`/`database` lazily → rewrite to `app.pipeline.graph` / `app.db.supabase_db`. |
| (none) | app/config.py | NEW | Single source for env names, defaults, certifi SSL setup, COLLECTION_NAME default `ClinicalRAG`. |
| (none) | scripts/ | NEW | structure snapshot, smoke_all, ping_weaviate, dump/restore collection. |
| .env | .env (unchanged) + .env.example | — | Names only in example. |

## Target tree
```
app/
  __init__.py
  config.py
  schemas/   __init__.py  clinical.py
  validation/ __init__.py validators.py
  llm/       __init__.py  clients.py  prompts.py
  retrieval/ __init__.py  chapters.py  query_builder.py  search.py  data/chapter_list.json
  indexing/  __init__.py  build_index.py  list_chapters.py
  pipeline/  __init__.py  graph.py  crag.py
  db/        __init__.py  supabase_db.py
  api/       __init__.py  server.py
  worker/    __init__.py  celery_app.py
frontend/    (static; built in Phase 7)
scripts/     snapshot_structure.py  smoke_all.py  ping_weaviate.py  dump_collection.py  restore_collection.py
docs/        PLAN.md FILE_MAP.md ARCHITECTURE.md ENV.md QUESTIONS.md schema.sql
tests/       (Phase 6)
```

## Smoke contract per module
| Module | Offline smoke asserts | `--live` |
|---|---|---|
| app.config | required names resolve; defaults correct | — |
| app.schemas.clinical | each model builds from a minimal fake dict | — |
| app.validation.validators | validate_* on a hand-built complete and an incomplete object → (True,[]) / (False,[errors]); normalize_exam_output lowercases | — |
| app.llm.prompts | each PromptTemplate formats with dummy vars; parsers' format_instructions non-empty (no LLM call) | one real chain call |
| app.llm.clients | AST-only: expected client names defined | build client + 1 trivial call |
| app.retrieval.query_builder | build_query returns text containing the disease for each intent | — |
| app.retrieval.search | detect_intent, detect_primary_disease, dedup_results, preference_score ordering, build filter object on fake rows | real hybrid query, chapter 75 "asthma" |
| app.retrieval.chapters | chapter_list.json loads, numbers unique, 369-gap reported | one real `get_chapter_matches` |
| app.indexing.build_index | chunking functions on a tiny synthetic page list | real index run (needs DOC_PATH) |
| app.indexing.list_chapters | pure helpers (`normalize_title`, `score_title`) | list chapters from Weaviate |
| app.pipeline.crag | AST-only | — |
| app.pipeline.graph | AST-only: node functions + `run_pipeline` + 5 `resume_after_*` exist | start a throwaway thread to first HITL |
| app.db.supabase_db | AST-only | read-only call (`get_client`) |
| app.api.server | AST-only: route table equals baseline snapshot | `/health` via TestClient |
| app.worker.celery_app | AST-only: 2 task names equal baseline | broker ping |
