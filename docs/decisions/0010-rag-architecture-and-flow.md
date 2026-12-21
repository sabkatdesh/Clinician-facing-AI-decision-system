# 0010: RAG architecture and retrieval-before-diagnosis flow

- **Status:** accepted (direction); details are set per milestone (M03–M06)
- **Date:** 2026-12-22
- **Deciders:** Sabkat Desh

## Context
Today the provisional diagnosis is generated from the LLM's memory, and retrieval runs only afterwards, to verify it. The retrieval itself has four problems:
- it uses one adult textbook;
- the query is only the disease name;
- small chunks cause half retrieval;
- tables are lost.

The owner's goal: **full retrieval** of everything needed for diagnosis and management, minimal noise, minimal hallucination, and a design that scales to 10–20 pediatric sources without per-book code.

## Decision
1. **Three knowledge layers** (see `docs/architecture/target-architecture.md`):
   - ingestion → section store (internal);
   - disease cards (served);
   - a small-to-big section fallback.
2. **Book-agnostic ingestion:** one parser plus a per-book profile YAML. The heading tree comes from the PDF outline. Tables are kept as whole units, figures become text.
3. **Retrieval before diagnosis:**
   1. structured findings
   2. candidate-disease retrieval
   3. fetch cards **by ID**
   4. card-grounded differential with per-claim citations
   5. code-level citation verifier
   6. calibrated confidence
   7. targeted HITL 3b
   8. HITL 3
4. **Noise control:**
   - metadata filters (`disease_id`, `section_type`);
   - rerank, done listwise in one call rather than per-chunk LLM calls;
   - a context budget;
   - abstain when the knowledge is missing.
5. **No Microsoft-style GraphRAG.** The corpus is already hierarchical, and the questions are disease-specific. Symptom↔disease↔test↔drug links are kept as plain Postgres tables derived from the cards.
6. "Full retrieval" is **measured**, not asserted. See ADR 0011.

## Alternatives considered
- Better chunking only: doesn't fix copyright, fragmentation or tables.
- GraphRAG with community summaries: high cost; built for global sense-making over unstructured text.
- Long-context dump of whole chapters: costly and noisy, and it ships copyrighted text.

## Consequences
- The hard-coded chapter list (`app/retrieval/chapters.py`) is retired in M05.
- The graph changes in M06. API routes and Celery task names stay stable.
- Card quality depends on pediatrician review time. This is the main schedule risk.
