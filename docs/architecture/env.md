# ENV — variable names and who reads them (values live only in `.env`)

| Variable | Used by | Needed for |
|---|---|---|
| AWS_PROFILE, AWS_REGION | app.config `llm_settings` → llm.clients, doctor | Bedrock credentials (a profile, never keys in `.env`). Region defaults to `us-east-1` |
| BEDROCK_MODEL_ID | llm.clients | optional; default `us.anthropic.claude-sonnet-4-6` |
| LLM_USAGE_LOG | llm.clients | optional path; token counts per call are appended as JSON lines |
| AZURE_OPENAI_API_KEY, AZURE_FOUNDRY_ENDPOINT | search, indexing | Azure embeddings only (replaced in M02). No LLM call uses Azure (ADR 0013) |
| WEAVIATE_CLUSTER, WEAVIATE_API_KEY | indexing, search, list_chapters | retrieval |
| COLLECTION_NAME | indexing, search, list_chapters | **one value everywhere**; default `ClinicalRAG` in app.config |
| AZURE_EMBEDDING_DEPLOYMENT | indexing (3_new_indexing.py), search (filter_by_rag_2.py) | Azure OpenAI embedding deployment name; used with AZURE_FOUNDRY_ENDPOINT and AZURE_OPENAI_API_KEY to embed chunks and queries |
| HF_API_KEY | (removed — was indexing, search) | replaced by Azure embeddings; variable is no longer read by any file |
| COHERE_API_KEY | search | rerank (falls back to unranked top-N if missing) |
| DOC_PATH | build_index | indexing only; PDF kept outside the repo |
| SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY | db, api | auth + data (service key bypasses RLS) |
| SUPABASE_DB_URL | pipeline.checkpoint | LangGraph Postgres checkpointer (connection pool) |
| UPSTASH_REDIS_URL | worker.celery_app | Celery broker and backend; the certificate is verified on `rediss://` |
| ALLOWED_ORIGINS | api | comma-separated browser origins; default localhost 5173 and 8000 |
| APP_ENV | observability.tracing (api, Phase 6) | `dev` / `development` / `local` allow trace content capture; anything else, or unset, is treated as `production` |
| AZURE_EMBEDDING_ENDPOINT | indexing (build_index), scripts/doctor.py | endpoint used when **indexing**. Search uses AZURE_FOUNDRY_ENDPOINT instead (E12) |
| LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST or LANGFUSE_BASE_URL | observability.tracing, scripts/trace_check.py | Langfuse Cloud tracing. Without the two keys, tracing is off |
| LANGFUSE_TRACING_ENABLED | observability.tracing | `false` switches tracing off (default on) |
| LANGFUSE_CAPTURE_CONTENT | observability.tracing | `true` sends payload content, only when APP_ENV is a dev value. Synthetic cases only. Leave unset otherwise |

Hygiene: the current `.env` has duplicated/commented Weaviate blocks from old experiments. After the new sandbox is
created, rewrite `.env` with exactly one active value per name. `DATABASE_URL` / Render / Tavily from other
projects are NOT part of this project.
