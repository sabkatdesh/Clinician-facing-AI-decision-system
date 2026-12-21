# 0003: Disease cards instead of raw textbook chunks

- **Status:** accepted (the detailed RAG design is still to be discussed)
- **Date:** 2026-12-21
- **Deciders:** Sabkat Desh

## Context
- Small-chunk retrieval returns half sections (R4) and loses tables and figures (R3).
- Cecil, Davidson and Nelson are Elsevier-copyrighted, so verbatim chunks can't ship commercially (R8).

## Decision
The primary knowledge unit is a **disease card**, one per disease:
- written in our own words;
- schema-defined: criteria, exams, investigations, management, weight-based doses, red flags, complications;
- every fact cited (book, chapter, page);
- approved by a pediatrician before use.

The whole card goes to the model. A fallback returns full parent sections, not chunks.

## Alternatives considered
- Better chunking alone: doesn't fix copyright, and still fragments.
- Long-context dump of whole chapters: costly and noisy.

## Consequences
- We need an ingestion pipeline (layout-aware OCR, heading tree, tables as units) and a card review workflow.
- The detailed RAG plan (multiple pediatric books, retrieval design) will be decided in a dedicated session and recorded as a new ADR.
