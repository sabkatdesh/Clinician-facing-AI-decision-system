# M02: Knowledge storage on Supabase pgvector

- **Status:** planned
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
- [ ] Owner has enabled `vector` on Supabase and created a separate **dev** Supabase project for tests.
- [ ] Versioned SQL migrations create these tables:
  - `sources` (title, edition, license, commercial_use, priority)
  - `documents`
  - `sections` (parent_id, path, page_start/end, section_type, disease_id)
  - `chunks` (text, contextual_header, embedding, tsvector)
  - `kb_tables`, `figures`
  - `diseases` (ICD-11 code, names, synonyms)
  - `cards`, `card_fields`, `card_citations`, `card_reviews`
- [ ] Repository layer `app/knowledge/store.py`. No raw SQL elsewhere.
- [ ] One embedding interface; model and dimension come from config.
- [ ] Weaviate code paths and env vars are removed; `env.md` updated.
- [ ] Clinical data tables and knowledge tables stay separate: knowledge holds no patient data.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs): 0009
- Risks: the embedding dimension is locked at table creation, so choose the model first (benchmark in M05; pick a safe default now).

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Migrations apply and roll back on the dev project | migration command output | |
| 2 | CRUD round-trip for each table | `pytest tests/knowledge/test_store.py -m integration` | |
| 3 | Hybrid query returns the expected fixture rows | integration test with 20 fixture chunks | |
| 4 | Index exists and is used | `EXPLAIN` shows an HNSW/IVFFlat + GIN index | |
| 5 | Weaviate fully gone | `grep -ri weaviate app/` → nothing | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] `docs/architecture/schema.sql` and `env.md` updated; ADR 0009 confirmed
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
