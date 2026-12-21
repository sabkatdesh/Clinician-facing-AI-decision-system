# 0009: Supabase pgvector replaces Weaviate

- **Status:** accepted
- **Date:** 2026-12-22
- **Deciders:** Sabkat Desh

## Context
- The Weaviate Cloud cluster no longer responds: its Meta endpoint returns 301, and the sandbox has probably expired.
- The card-based design (ADR 0003, 0010) needs only a small search index: card clinical-feature fields plus internal section chunks. Most of it is lookup by ID with SQL filters.
- We already run Supabase Postgres for auth, clinical data and LangGraph checkpoints.

## Decision
Store all knowledge layers in **Supabase Postgres**:
- `pgvector` for embeddings, with an HNSW index;
- Postgres full-text search (`tsvector` + GIN) for the keyword side of hybrid search;
- the two results fused in code (e.g. reciprocal rank fusion).

Tests run against a **separate dev Supabase project**. Weaviate code and env vars are removed in M02.

## Alternatives considered
- New Weaviate Cloud cluster: a sandbox expires in 14 days, and a permanent cluster is another paid service with a second data store.
- Qdrant Cloud: a good product, but a new service and new code with no gain at our scale.

## Consequences
- One database to back up, secure and keep in-region.
- The embedding dimension is fixed per table, so the model is chosen before the first ingestion. A re-embed is a migration.
- Watch the Supabase plan limits (storage, connections). Use a connection pool (M01).
