# ENV — variable names and who reads them (values live only in `.env`)

| Variable | Used by | Needed for |
|---|---|---|
| AZURE_OPENAI_API_KEY, AZURE_FOUNDRY_ENDPOINT, AZURE_FOUNDRY_DEPLOYMENT | app.llm.clients | all LLM calls — one shared Azure client aliased as GPT_OSS_120B / GPT_OSS_20B / LLAMA_3_70B / LLAMA_4_SCOUT / CRAG_LLM |
| WEAVIATE_CLUSTER, WEAVIATE_API_KEY | indexing, search, list_chapters | retrieval |
| COLLECTION_NAME | indexing, search, list_chapters | **one value everywhere**; default `ClinicalRAG` in app.config |
| AZURE_EMBEDDING_DEPLOYMENT | indexing (3_new_indexing.py), search (filter_by_rag_2.py) | Azure OpenAI embedding deployment name; used with AZURE_FOUNDRY_ENDPOINT and AZURE_OPENAI_API_KEY to embed chunks and queries |
| HF_API_KEY | (removed — was indexing, search) | replaced by Azure embeddings; variable is no longer read by any file |
| COHERE_API_KEY | search | rerank (falls back to unranked top-N if missing) |
| DOC_PATH | build_index | indexing only; PDF kept outside the repo |
| SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY | db, api | auth + data (service key bypasses RLS) |
| SUPABASE_DB_URL | pipeline.graph | LangGraph Postgres checkpointer |
| UPSTASH_REDIS_URL | worker.celery_app | Celery (rediss:// SSL fix already in code) |
| ALLOWED_ORIGINS | api (Phase 6) | CORS |
| APP_ENV | observability.tracing (api, Phase 6) | `dev` / `development` / `local` allow trace content capture; anything else, or unset, is treated as `production` |
| AZURE_EMBEDDING_ENDPOINT | indexing (build_index), scripts/doctor.py | endpoint used when **indexing**. Search uses AZURE_FOUNDRY_ENDPOINT instead (E12) |
| LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST | observability.tracing, scripts/trace_check.py | Langfuse Cloud tracing. Without the two keys, tracing is off |
| LANGFUSE_TRACING_ENABLED | observability.tracing | `false` switches tracing off (default on) |
| LANGFUSE_CAPTURE_CONTENT | observability.tracing | `true` sends payload content, only when APP_ENV is a dev value. Synthetic cases only. Leave unset otherwise |

Hygiene: the current `.env` has duplicated/commented Weaviate blocks from old experiments. After the new sandbox is
created, rewrite `.env` with exactly one active value per name. `DATABASE_URL` / Render / Tavily from other
projects are NOT part of this project.
