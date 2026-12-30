# ENV — variable names and who reads them (values live only in `.env`)

| Variable | Used by | Needed for |
|---|---|---|
| AWS_PROFILE, AWS_REGION | app.config `llm_settings` → llm.clients, doctor | Bedrock credentials (a profile, never keys in `.env`). Region defaults to `us-east-1` |
| BEDROCK_MODEL_ID | llm.clients | optional; default `us.anthropic.claude-sonnet-4-6` |
| LLM_USAGE_LOG | llm.clients | optional path; token counts per call are appended as JSON lines |
| EMBEDDING_MODEL_ID, EMBEDDING_DIMENSION | app.config `embedding_settings` → knowledge.embeddings, doctor | optional; default `amazon.titan-embed-text-v2:0`, 1024 (ADR 0014). The dimension must match the column |
| KNOWLEDGE_DB_URL | app.config `knowledge_db_url` → knowledge.store, doctor | optional; where the `knowledge` schema lives. Defaults to `SUPABASE_DB_URL` |
| DIFFERENTIAL_MODEL_ID | app.config `differential_model_id()` → pipeline.diagnosis.differential | optional; default `openai.gpt-oss-120b-1:0` |
| DIFFERENTIAL_SAMPLES | app.config `differential_samples()` → pipeline.graph | optional; default 3 |
| RERANK_MODEL_ID | app.config `rerank_model_id()` → retrieval.v2 rerank, eval | optional; default `openai.gpt-oss-120b-1:0`. Separate from `BEDROCK_MODEL_ID` |
| CARD_EMBEDDING_MODEL_ID | app.config `card_embedding_settings()` → retrieval.v2 card index, scripts/build_retrieval_index | optional; default `EMBEDDING_MODEL_ID` (Titan); a `cohere.` model uses the Cohere request format (ADR 0018), `EMBEDDING_DIMENSION` wide. Rebuild the index after changing it |
| CARDS_BETA | app.config `cards_beta()` → callers of knowledge.store `served_card` | optional, default off. `true` lets AI-checked cards be served, always labelled (ADR 0016). Used by the pipeline's candidate step; without it (and with no signed card) the diagnosis stops |
| LAB_PHOTO_ENABLED | app.config `lab_photo_enabled()` → `/lab-reports/extract` | optional, default off (the route answers 404). Switch on for development with synthetic reports only while de-identification (P10) is open: a real report shows the child's name |
| LAB_PHOTO_MODEL_ID | app.config `lab_photo_model_id()` → llm.lab_photo | optional; default `us.anthropic.claude-haiku-4-5-20251001-v1:0` |
| DEV_SUPABASE_URL, DEV_SUPABASE_ANON_KEY, DEV_SUPABASE_DB_URL | tests (`-m integration`), scripts/migrate.py, `app.ingestion.run load` | the dev project. Tests refuse it if it points at the main project |
| COHERE_API_KEY | scripts/doctor.py | rerank returns in M05 |
| SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY | db, api | auth + data (service key bypasses RLS) |
| SUPABASE_DB_URL | pipeline.checkpoint, knowledge.store, scripts/migrate.py `--target main` | LangGraph checkpointer and the knowledge schema |
| UPSTASH_REDIS_URL | worker.celery_app | Celery broker and backend; the certificate is verified on `rediss://` |
| ALLOWED_ORIGINS | api | comma-separated browser origins; default localhost 5173 and 8000 |
| APP_ENV | observability.tracing (api, Phase 6) | `dev` / `development` / `local` allow trace content capture; anything else, or unset, is treated as `production` |
| LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST or LANGFUSE_BASE_URL | observability.tracing, scripts/trace_check.py | Langfuse Cloud tracing. Without the two keys, tracing is off |
| LANGFUSE_TRACING_ENABLED | observability.tracing | `false` switches tracing off (default on) |
| LANGFUSE_CAPTURE_CONTENT | observability.tracing | `true` sends payload content, only when APP_ENV is a dev value. Synthetic cases only. Leave unset otherwise |

`.env` may also hold names that no code reads any more (old Azure and Weaviate entries). They are still scrubbed from traces.
