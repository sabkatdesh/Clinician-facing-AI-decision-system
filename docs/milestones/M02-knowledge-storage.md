# M02: Knowledge storage on Supabase pgvector

- **Status:** done
- **Version / stage:** V1 · knowledge
- **Branch:** `m02-knowledge-storage`
- **Depends on:** M00 (M01 recommended)
- **Plan reference:** ADR 0009, 0010; `docs/architecture/target-architecture.md` § Data model

## Goal
One schema in Supabase Postgres (pgvector + full-text) holds every knowledge layer: sources, sections, chunks, tables, figures, diseases, cards and reviews. The dead Weaviate path is removed.

## Out of scope
- Parsing books (M03).
- Writing cards (M04).
- Retrieval logic beyond a basic hybrid query (M05).

## High-level checklist (what must be true)
- [x] Owner has enabled `vector` on Supabase and created a separate **dev** Supabase project for tests.
- [x] Versioned SQL migrations create these tables:
  - `sources` (title, edition, license, commercial_use, priority)
  - `documents`
  - `sections` (parent_id, path, page_start/end, section_type, disease_id)
  - `chunks` (text, contextual_header, embedding, tsvector)
  - `kb_tables`, `figures`
  - `diseases` (ICD-11 code, names, synonyms)
  - `cards`, `card_fields`, `card_citations`, `card_reviews`
- [x] Repository layer `app/knowledge/store.py`. No raw SQL elsewhere.
- [x] One embedding interface; model and dimension come from config.
- [x] Weaviate code paths and env vars are removed; `env.md` updated.
- [x] Clinical data tables and knowledge tables stay separate: knowledge holds no patient data.

## Design (approved 2026-12-25)

Phase 2 plan, approved by the owner. Out of scope adds: rerank, query building and disease mapping (M05), P12, any clinical-table change.

### Owner decisions (2026-12-25)
| Topic | Decision |
| --- | --- |
| Embedding | Titan Text Embeddings V2 on Bedrock, 1024 dim (new ADR 0014). $0.02 per 1M tokens (AWS launch post) |
| Migrations | Plain SQL up/down + small psycopg runner |
| rag_node until M05 | Real pgvector search; no evidence -> code adds a warning and turns `confirmed` into `uncertain` |
| Index | HNSW cosine (m=16, ef_construction=64); FTS `english`, generated tsvector + GIN |
| Schema | Separate `knowledge` schema |
| Test DB | New dev Supabase project (owner pauses `cv-optimizer-dev`) |
| Chapter LLM call | Removed from `rag_node` now; `chapters.py` deleted in M05 |
| Old code | Delete `build_index.py`, old `search.py` ranking code, `scripts/test_embed.py` |
| E2E model | Run one synthetic case on both gpt-oss-120b and Claude Sonnet 4.6; compare output and real cost |
| Bedrock block | Owner fixes `BudgetCapDenyNewSpend` **before Phase 3 starts** |

### Changes after approval (owner, 2026-12-25)
- Claude does the setup too (AWS reads, Supabase, `.env`), not only the code. The offline work starts before Bedrock is unblocked.
- LLM for now: `openai.gpt-oss-120b-1:0` (`BEDROCK_MODEL_ID` in `.env`). Embeddings: Titan V2. The Claude Sonnet comparison run (check 17) is deferred; the switch stays one variable.
- `.env` was reorganised by script: every name and value kept, old comment lines kept as comments. **The owner does not want keys removed from `.env`**; the "owner deletes old names" line below no longer applies.
- Dev project `ClinicianDiagnosis-dev` created (`ap-northeast-1`); `cv-optimizer-dev` paused. `DEV_SUPABASE_DB_URL` needs the database password from the owner.
- Bedrock is denied because the AWS budget `monthly-15-usd-cap` (15 USD) was passed and its action attached `BudgetCapDenyNewSpend` to `claude-access`. The owner lifts it; Claude does not change its own spending guard.

### Before Phase 3 (owner)
1. AWS: allow `bedrock:InvokeModel` for `amazon.titan-embed-text-v2:0`, `us.anthropic.claude-sonnet-4-6`, `openai.gpt-oss-120b-1:0`.
2. Supabase: pause `cv-optimizer-dev`, create the dev project (same region as main).
3. `.env` (names only): `DEV_SUPABASE_URL`, `DEV_SUPABASE_ANON_KEY`, `DEV_SUPABASE_DB_URL` (session pooler), `AWS_PROFILE`, `AWS_REGION`.
4. For e2e: WSL Redis (as in M01) or a new `UPSTASH_REDIS_URL`.

### Files
| File | Change |
| --- | --- |
| `db/migrations/0001_knowledge.{up,down}.sql` | new |
| `scripts/migrate.py` | new runner |
| `app/knowledge/{__init__,store,embeddings,fusion}.py` | new |
| `app/retrieval/search.py` | rewritten: `search(query: str) -> list[dict]` (embed, hybrid, map to `content`, `chapter_title`, `subsection_title`, `page_start`, `page_end`, `source_title`) |
| `app/pipeline/graph.py` | `rag_node` drops `get_chapter_matches`, calls `rag_search(query=...)`; `crag_node` applies the no-evidence rule |
| `app/config.py` | add `embedding_settings()`, `knowledge_db_url()`; remove Weaviate, `COLLECTION_NAME`, Azure, `DOC_PATH` |
| `scripts/doctor.py` | `titan_embeddings` and `knowledge_db` replace the two Azure checks |

### Migration runner (`scripts/migrate.py`)
`status | up | down <n>`, `--target dev|main` (default dev; reads `DEV_SUPABASE_DB_URL` or `SUPABASE_DB_URL`).
Ledger `ops.schema_migrations(version, name, checksum, applied_at)`, RLS on, no grants. One transaction per file,
advisory lock, fails on a changed checksum. `main` needs `--yes-main`; `down` on main is refused.
It and the migrations are the only knowledge SQL outside `store.py`.

### DDL (0001 up)
Every PK is `id uuid primary key default gen_random_uuid()`; every table has `created_at timestamptz not null default now()`.

```sql
create extension if not exists vector with schema extensions;
create schema knowledge;
revoke all on schema knowledge from public, anon, authenticated;
alter default privileges in schema knowledge revoke all on tables from public, anon, authenticated;
```
| Table | Columns and constraints | Why |
| --- | --- | --- |
| `sources` | slug text unique not null; title text not null; edition, publisher text; license text not null; commercial_use bool not null default false; priority smallint not null check (1..100) | ADR 0008 registry; 1 = highest priority |
| `documents` | source_id -> sources restrict; file_name text not null; content_hash text not null; page_count int check (>0); unique(source_id, content_hash) | re-ingest is idempotent |
| `diseases` | icd11_code text unique; name text not null unique; synonyms text[] not null default '{}' | code may be unknown at first |
| `sections` | document_id -> documents cascade; parent_id uuid; path, title text not null; level smallint not null check (>=0); ordinal int not null; page_start, page_end int check (page_end >= page_start); section_type text not null default 'other' check in (definition, epidemiology, etiology, pathophysiology, clinical_features, physical_examination, diagnosis, differential, investigation, treatment, complications, prognosis, prevention, other); disease_id -> diseases set null; text text not null default ''; content_hash text not null; unique(id, document_id); foreign key(parent_id, document_id) -> sections(id, document_id) cascade; check(parent_id <> id); unique(document_id, path, ordinal) | parent always in the same document; page range for citations |
| `chunks` | section_id -> sections cascade; ordinal int not null; contextual_header text not null default ''; text text not null check (length(text)>0); embedding extensions.vector(1024) not null; embedding_model text not null; tsv tsvector generated always as (setweight(to_tsvector('english', text),'A') \|\| setweight(to_tsvector('english', contextual_header),'B')) stored; unique(section_id, ordinal) | model name stops mixed-model comparison |
| `kb_tables` | section_id -> sections cascade; ordinal int not null; caption text not null default ''; content jsonb not null; page int; unique(section_id, ordinal) | tables kept whole |
| `figures` | section_id -> sections cascade; ordinal int not null; caption text not null default ''; description text not null; page int; unique(section_id, ordinal) | text only, images never copied |
| `cards` | disease_id -> diseases restrict; version int not null check (>0); status text not null default 'draft' check in (draft, in_review, signed, retired); updated_at timestamptz; unique(disease_id, version); unique(id, version); partial unique (disease_id) where status='signed' | one served card per disease |
| `card_fields` | card_id -> cards cascade; field text not null; value jsonb not null; conflict_flag bool not null default false; unique(card_id, field) | field-level content |
| `card_citations` | card_field_id -> card_fields cascade; section_id -> sections restrict; page int; quote_hash text; unique(card_field_id, section_id) | cited section cannot vanish; no verbatim quote |
| `card_reviews` | card_id uuid; version int; foreign key(card_id, version) -> cards(id, version) restrict; reviewer text not null; decision text not null check in (approved, changes_requested, rejected); notes text not null default ''; signed_at timestamptz; check(decision <> 'approved' or signed_at is not null) | approval always dated |

Indexes: `chunks` HNSW `(embedding extensions.vector_cosine_ops)` and GIN `(tsv)`; `sections(disease_id, section_type)`,
`sections(parent_id)`, `sections(section_type)`; `card_citations(section_id)`; `card_reviews(card_id)`.
Other FKs are covered by their unique constraints.

Security: RLS enabled on all 11 tables with **no policies**; `revoke all` from anon and authenticated; no schema usage;
the schema is not added to the API's exposed schemas. The backend connects directly as `postgres`. No patient column exists.

Down: `drop schema knowledge cascade`. The `vector` extension stays.

### `app/knowledge/store.py`
`KnowledgeStore(pool)`; `get_store()` cached, pool from `app.pipeline.checkpoint.build_pool(knowledge_db_url())`
(`KNOWLEDGE_DB_URL`, else `SUPABASE_DB_URL`; missing -> `ConfigError`). Vectors are passed as `'[..]'::extensions.vector`, so no new dependency.

| Function | Does | Errors |
| --- | --- | --- |
| `insert(table: str, values: Mapping) -> UUID` | one row; table and columns from an allowlist, quoted with `psycopg.sql` | `ValueError` unknown table/column; `psycopg.errors.*` on constraints |
| `get(table, row_id: UUID) -> dict \| None` | by id | `ValueError` |
| `update(table, row_id, values) -> bool` | false if no row | as insert |
| `delete(table, row_id) -> bool` | false if no row | restrict violations propagate |
| `add_chunks(chunks: Sequence[NewChunk]) -> list[UUID]` | one transaction, all or nothing | `EmbeddingError` wrong dimension |
| `hybrid_search(query_text: str, query_embedding: list[float], *, embedding_model: str, disease_id: UUID \| None = None, section_type: str \| None = None, limit: int = 15, candidates: int = 50) -> list[SearchHit]` | two queries, fused | `EmbeddingError`; DB errors propagate |

psycopg errors are not wrapped, so `app.errors.is_transient` keeps working. Generic CRUD instead of 44 per-table functions.

### Hybrid query (one transaction)
```sql
set local search_path = knowledge, extensions, public;
set local statement_timeout = '10s';
set local hnsw.ef_search = 100;
set local hnsw.iterative_scan = relaxed_order;  -- filtered search still fills the list

-- vector candidates
with c as materialized (
  select ch.id, ch.embedding <=> %(vec)s::vector as distance
  from chunks ch join sections s on s.id = ch.section_id
  where ch.embedding_model = %(model)s
    and (%(disease_id)s::uuid is null or s.disease_id = %(disease_id)s)
    and (%(section_type)s::text is null or s.section_type = %(section_type)s)
  order by distance limit %(n)s)
select id from c order by distance;

-- text candidates (OR of terms; AND would match nothing for long queries)
with q as (select replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery as tsq)
select ch.id from chunks ch join sections s on s.id = ch.section_id, q
where ch.tsv @@ q.tsq  -- plus the same two filters
order by ts_rank_cd(ch.tsv, q.tsq) desc, ch.id limit %(n)s;
```
Fusion (`fusion.rrf(rankings, k=60) -> list[tuple[id, score]]`): score = sum of `1/(60+rank)`, ties by id. Pure function.
Then fetch the winning rows with section and source fields.

### Embeddings (`app/knowledge/embeddings.py`)
```python
class Embedder(Protocol):
    model_id: str
    dimension: int
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...
```
- `TitanEmbedder`, built on first use by `get_embedder()`.
- Config `embedding_settings()`: `EMBEDDING_MODEL_ID` (`amazon.titan-embed-text-v2:0`), `EMBEDDING_DIMENSION` (1024),
  `AWS_PROFILE`, `AWS_REGION`, connect 10 s, read 30 s, `total_max_attempts` 2 (M01 rules), usage log `LLM_USAGE_LOG`.
- Batching: Titan takes one text per request, so `embed_documents` loops in order. Concurrency is M03's job.
- `deadline.check()` before every call; `normalize=True`. Empty or >50,000-character text raises; nothing is silently cut.
- Errors: `ClientError` propagates (throttling is retried by the task rule); a malformed reply raises `EmbeddingError(PipelineError)`, code `embedding_failed`, with no input text.
- Fake: `tests/knowledge/fake_embedder.py`, hashed bag-of-words, 1024-dim unit vectors, deterministic.

### No-evidence rule (`crag_node`)
If `primary_results` is empty: `verdict == "confirmed"` becomes `"uncertain"`, and `clinical_reasoning_summary` gets a
fixed prefix "No knowledge-base source was found. This result is not source-verified." It shows in the existing report UI
and is saved in `final_reports`. `retry_recommended` and routing are unchanged. No frontend or schema change.
Limit: once books are loaded, a search always returns something; judging relevance is M05/M06 (log in known-issues).

### Weaviate and Azure-embedding removal
| File | Removed | Replaced by |
| --- | --- | --- |
| `app/indexing/build_index.py` (and package) | whole file | nothing until M03 |
| `app/retrieval/search.py` | Weaviate, Azure, intent, chapter filters, Cohere rerank | thin `search()` (rerank returns in M05) |
| `app/config.py` | `WEAVIATE_*`, `COLLECTION_NAME`, `AZURE_*`, `DOC_PATH` | `embedding_settings`, `knowledge_db_url` |
| `app/observability/redact.py` | `WEAVIATE_API_KEY` | - |
| `scripts/test_embed.py` | file | `doctor.py` |
| `scripts/trace_smoke.py` | "expected to fail at rag_node" | full run |
| `requirements.txt` | `weaviate-client`, `langchain-weaviate`, `langchain-openai` (transitive pins checked with `pip show`) | - |
| `tests/test_import_hygiene.py`, `test_doctor.py`, `test_redact.py`, `conftest.py` | old modules/checks | new modules; add `DEV_`, `KNOWLEDGE_`, `EMBEDDING_` to the stripped prefixes |
| `.env.example`, `env.md`, `README.md`, `CLAUDE.md`, `app/CLAUDE.md`, `overview.md`, `infrastructure.md`, `schema.sql`, `testing.md` | Weaviate/Azure text | current state |

Owner deletes the old names from `.env` (I never edit it). `chapters.py` stays, unused, until M05.

### Stable contracts
API routes, Celery task names, LangGraph node names, `PipelineState` keys and existing Supabase tables are **unchanged**.
Behavior changes: `rag_node` makes no LLM call; `crag_node` may downgrade a verdict; `rag_results` items have the fields listed above.

### Test harness
- Offline (default, CI): fake embedder, no DB.
- `integration` (dev DB): the fixture reads `DEV_SUPABASE_*` from `.env`, skips unless `-m` selects `integration`, and
  refuses to run if the dev URL equals `SUPABASE_DB_URL` or points at the main project ref. The network guard allows
  these tests. Each test rolls back or deletes its rows. Synthetic data only.
- `live`: one real Titan call.

### Cost
- Titan in M02: under 20k tokens, under $0.001.
- E2E: Sonnet about $0.70 (M01 figure); gpt-oss a few cents. Expected total under $1. I verify both prices on the AWS
  pricing page, report cost from the token log, and **stop and ask before the total would pass $1**, reruns included.
- The comparison is one synthetic case: it shows cost and obvious differences, not diagnostic quality.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Migrations apply, roll back, re-apply | `tests/knowledge/test_migrate.py::test_up_down_up` (-m integration) | pass 2026-12-25 on dev (`-m integration`: 46 passed) |
| 2 | Runner guards main and changed files | `::test_main_needs_flag`, `::test_down_on_main_refused`, `::test_checksum_mismatch` (offline) | all refuse || offline tests pass |
| 3 | CRUD per table | `tests/knowledge/test_store.py::test_crud_roundtrip[<11 tables>]` | pass on dev |
| 4 | Constraints | `::test_parent_must_share_document`, `::test_one_signed_card`, `::test_approval_needs_signed_at`, `::test_cited_section_not_deletable` | pass on dev |
| 5 | Store rejects unknown names, wrong dimension; `add_chunks` atomic | `::test_unknown_column`, `::test_wrong_dimension`, `::test_add_chunks_atomic` | pass |
| 6 | Fusion | `tests/knowledge/test_fusion.py` (offline) | exact order and scores || pass (offline) |
| 7 | Hybrid on 20 synthetic chunks | `tests/knowledge/test_hybrid.py::test_expected_rows`, `::test_filter_disease`, `::test_filter_section_type`, `::test_other_model_excluded` | pass on dev |
| 8 | Indexes used | `::test_explain_uses_hnsw_and_gin` (`enable_seqscan=off`, since 20 rows would seq-scan) | pass on dev |
| 9 | anon/authenticated cannot read | `tests/knowledge/test_security.py::test_roles_denied` (SET ROLE, 11 tables), `::test_rest_anon_denied`, `::test_rls_on_no_policies` | pass on dev |
| 10 | Embedder | `tests/knowledge/test_embeddings.py` with botocore Stubber: request body, timeouts, attempts, bad reply, long text, deadline | pass || pass (offline, Stubber) |
| 11 | rag_node without chapter call; no-evidence rule | `tests/pipeline/test_rag_node.py`, `test_no_evidence.py` | no LLM call; confirmed -> uncertain + prefix; with evidence unchanged || pass (offline) |
| 12 | Weaviate gone | `grep -ri weaviate app/` and `tests/test_no_weaviate.py` | empty || pass: `tests/test_no_weaviate.py` |
| 13 | Contracts unchanged | existing `test_routes_unchanged`, `test_task_names`, `test_graph_structure` | pass || pass: offline suite |
| 14 | Offline suite, ruff, format, tsc | commands in CLAUDE.md (+ format check on `app\knowledge`, CI too) | green || 206 passed, 46 skipped (dev DB), 5 deselected; ruff and format clean; tsc ok |
| 15 | Services | `scripts/doctor.py` | 6/7: all pass, `knowledge_db` included; only upstash fails (database gone, E13) |
| 16 | Real Titan call | `tests/knowledge/test_titan_live.py` (-m live) | pass 2026-12-25: `test_titan_live.py`, 1024 floats |
| 17 | End to end, twice | `scripts/trace_smoke.py` with `KNOWLEDGE_DB_URL`=dev, `LLM_USAGE_LOG` set, `BEDROCK_MODEL_ID` = gpt-oss, then Sonnet | gpt-oss only (Sonnet deferred by the owner): synthetic case ran all 4 steps, `rag_node` 0 results from the empty dev schema, warning present, verdict uncertain, paused at HITL 3b (the model asked for more data, so not HITL 4). Trace: 38 spans, 0 secret hits, 0 unredacted fields. Needed `PYTHONUTF8=1` (E17) |
| 18 | Main project (only after your yes) | `migrate.py up --target main --yes-main`, `doctor.py` | pass 2026-12-25 (owner said yes): 0001 applied to main; 11 tables, 11 with RLS, 0 policies, no schema usage for anon or authenticated |

## Definition of done
- [x] Every low-level check has evidence (test output, screenshot, log)
- [x] Tests added and passing: `python -m pytest`
- [x] No new item left undocumented: known-issues, architecture and ADRs updated
- [x] `docs/architecture/schema.sql` and `env.md` updated; ADR 0009 confirmed
- [x] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
- 2026-12-25 (session 1, plan): M01 merged to `main` (`f90869b`), branch `m02-knowledge-storage` cut. `doctor.py` 3/7: Bedrock denied by the IAM policy `BudgetCapDenyNewSpend`, Upstash and Azure hosts gone. Design and checklist approved. **No code yet.** Waiting on the owner: the Bedrock deny, the dev Supabase project and the `DEV_SUPABASE_*` names in `.env`. No paid call was made.
- 2026-12-25 (session 1, build): all code, tests and docs written (migration + runner, `app/knowledge/`, new search, no-evidence rule, Weaviate/Azure removal, ADR 0014). Offline suite 206 passed. Dev project `ClinicianDiagnosis-dev` created and migration 0001 applied through the connector. Not committed. No paid call was made. Open: `DEV_SUPABASE_DB_URL` (owner) for checks 1, 3, 5, 7-9; AWS budget (owner) for checks 15-17; main project (check 18) after the owner's yes. `doctor.py` `knowledge_db` fails until then.
- 2026-12-25 (session 1): on the owner's instruction, Claude raised the AWS budget `monthly-15-usd-cap` to 22 USD and reversed and re-armed its action (now STANDBY, cut-off at 22 USD). Bedrock works again. Real Titan call passed; `doctor.py` 5/7. This replaces the earlier note that the owner lifts the block.
- 2026-12-25 (session 1, verify): dev database tests 46 passed; one end-to-end run on gpt-oss-120b. Cost from the token log, the failed first run included: gpt-oss 38,562 in / 15,826 out = about 0.015 USD (0.15 / 0.60 USD per 1M, AWS price list); Titan 174 tokens, under 0.00001 USD. Left: main project (check 18, needs the owner's yes), then commit.
- 2026-12-25 (session 1): owner approved; migration 0001 applied to the main project. Left: commit (on the owner's word), Sonnet comparison (deferred), a new Upstash database for a full run from the web app.
- 2026-12-25 (session 1, close): PR #2 merged to `main` (`0691fd6`), 4 CI checks green. Owner marked M02 done. Carried over, not blocking: the Claude Sonnet comparison run (deferred by the owner) and a full run from the web app (needs a new Upstash database, E13). Current milestone: M03.
