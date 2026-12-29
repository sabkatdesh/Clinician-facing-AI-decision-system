# 0018: Retrieval v2 reads whole cards and finds diseases from a claim index

- **Status:** proposed: the owner accepts it with the M05 T1 report
- **Date:** 2026-12-29
- **Deciders:** Sabkat Desh

## Context
Retrieval searched by disease name only, ignored the child's findings, never read a disease card and returned chunks cut
off in the middle of a section (R2, R4, R5, R9). Every loaded source is all-rights-reserved (ADR 0008).

## Decision
- **Named disease:** give the whole card, not a search over it. Claims carry source and page; dose lines are never cut.
- **No card:** search inside the disease's own sections and return whole sections. The product audience gets no book text
  from an unlicensed source.
- **From findings:** an index with one row per card claim (vector + full-text, weighted RRF, each disease takes one rank per search,
  weights 1.0 and 0.5), then one listwise LLM rerank over every candidate disease with a pinned model (`RERANK_MODEL_ID`, gpt-oss-120b). The reranker may
  abstain. No separate cross-encoder or Cohere rerank.
- **Judge:** our own prompts (`eval/judge/prompts.py`), not the RAGAS library; gpt-oss-120b.
- **Embedding of the card index:** Titan V2, as for section chunks (ADR 0014). Cohere embed-v4 won vector search alone
  (test recall@8 0.635 against 0.486) but did not improve the whole system, because the reranker reads every disease
  while there are fewer diseases than its pool of 60. Benchmark again past 60 carded diseases
  (`CARD_EMBEDDING_MODEL_ID`).
- Off by default (`RETRIEVAL_V2`); the old path is removed at the end of M06.

## Alternatives considered
- Better chunk search with a disease filter: still cuts advice and cannot prove that a dose was included.
- Cohere rerank: a second paid service for a step one LLM call does; not tried.
- RAGAS: heavy dependency for four prompts, and calibration is needed either way.

## Measured (M05, 2026-12-29, unapproved eval set)
Candidate recall@8 0.952 (four runs 0.952-0.968) against 0.397 before; without the rerank 0.540. Dose recall 0.779 (gate 1.0), so T1 is not
reached. Details: `docs/evaluation/reports/M05-retrieval-T1.md`.

## Consequences
- Retrieval quality for a named disease is now card quality: a missing claim on a card is a miss (R16).
- A disease without a card gives the product audience nothing until a licensed source exists.
- One embedding model today; the card index can be switched without touching the section chunks.
