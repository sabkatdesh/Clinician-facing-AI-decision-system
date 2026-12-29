# M05: Retrieval v2 + evaluation harness

- **Status:** in progress
- **Split (owner, 2026-12-29):** [M05a](M05a-eval-baseline.md) harness, datasets, baseline · [M05b](M05b-retrieval-v2.md) retrieval v2, benchmark, judge, T1
- **Branch:** `m05-retrieval-eval`
- **Depends on:** M04a (runs on the 42 `ai_checked` cards of M04b)
- **Plan reference:** ADR 0010, 0011, 0014, 0016; `docs/evaluation/framework.md`; known-issues R2, R4, R5, R9, R22

This file holds what both parts share. The checklists and progress logs are in the two files.

## Goal
Retrieval is measurably "full and clean". Tier **T1 (retrieval-ready)** is reached, and an eval harness re-runs the numbers on every change.

## Owner decisions (2026-12-29)
| Topic | Decision |
| --- | --- |
| Split | M05a (harness, datasets, baseline) + M05b (v2, benchmark, judge, T1) |
| Provisional set | all 42 diseases, drafted by Sonnet subagents in batches of 10 |
| Candidates | claim-level card index, hybrid RRF, listwise LLM rerank from the start (`gpt-oss-120b` only) |
| Licence | strict: product audience gets no unlicensed book text; internal/eval audience may |
| Metrics | gate = card fidelity 100% and fact recall >= 95%; card coverage reported; noise = irrelevant tokens in a one-disease query |
| Judge | own prompts (no ragas library), judge = `gpt-oss-120b` |
| Embedding | benchmark Titan V2 1024 vs Cohere embed-v4 1024 (Bedrock) |
| Old path | delete `chapters.py`; `rag_node` behind `RETRIEVAL_V2` (default off); `search.py` removed at end of M06 |
| Cap | 3 USD Bedrock for M05, enforced by `CostMeter` |

Noted risk: generator and judge are the same model, so it can accept its own mistakes. Calibration (<=10% disagreement
with the pediatrician) decides; until then every judged number is printed as `uncalibrated`.

## Out of scope
Diagnosis graph redesign (M06), input UX (M07), more cards (M04b), dose engine, loading anything into main.

## Design

### Retrieval v2 (`app/retrieval/v2/`; SQL only in `app/knowledge/store.py`)
| Module | Signatures |
| --- | --- |
| `models.py` | `Findings(age_months:int\|None, sex, complaint, positives:list[str], negatives:list[str], vitals:dict)`; `Candidate(slug, name, score, matched:list[str])`; `ContextItem(kind:'card'\|'section', slug, ref, text, tokens, citations, licensed)`; `Retrieved(candidates, items, abstain:str\|None, timings_ms)` |
| `findings.py` | `query_texts(f) -> list[str]` (one joined text + one per positive; negatives left out; age band word added); `from_state(complaint, exam: dict) -> Findings` |
| `index.py` | `index_rows(card: dict, disease: Disease) -> list[IndexRow]` (names, synonyms, Bangla name, and each claim of definition, criteria, features, exams, red flags); `build_index(store, embedder) -> dict[str,int]` (skips unchanged `content_hash`) |
| `candidates.py` | `search_candidates(f, store, embedder, *, k=15, weights=(1,1), beta) -> list[Candidate]` (per query vector + full text, weighted RRF, disease score = sum of its best 3 claim scores) |
| `rerank.py` | `rerank(f, candidates, complete: Callable[[str,str],str]) -> list[Candidate]` one call; unknown/duplicate names dropped, missing ones keep hybrid order, bad reply -> hybrid order; may answer "none" -> abstain |
| `cards.py` | `fetch_cards(slugs, store, *, beta) -> list[dict]`; `render(card, purpose:'diagnosis'\|'management'\|'all') -> ContextItem` (claim text + ids, every dose line complete, label); `resolve_disease(name, registry) -> str\|None` |
| `fallback.py` | `section_fallback(query, slug, store, embedder, *, section_types=(), audience='product', budget) -> list[ContextItem]` (search inside the disease's sections; `section_type`/heading only boost, never exclude (R15, R22); return the whole parent subtree if it fits, else the section, never cut; product = `commercial_use` sources only) |
| `context.py` | `assemble(cards, sections, *, budget_tokens=40000) -> (items, dropped)`; lowest-ranked card dropped first, dose lines never cut |
| `service.py` | `candidates_for(f, *, k=8, beta) -> Retrieved`; `context_for(slug, query, *, purpose, audience, beta) -> Retrieved`; abstain = `not_in_knowledge_base` when no card and no licensed section |
| `llm.py` | `completer(settings) -> Callable[[str,str],str]` (Converse, temperature 0, pinned `RERANK_MODEL_ID`, not `BEDROCK_MODEL_ID`) |
| `adapter.py` | `rag_results_for(names: list[str], complaint) -> dict` with today's keys `primary_results`, `alt1_results`, `alt2_results` |

Existing code reused: `knowledge.fusion.rrf` (gets optional `weights`, default unchanged), `get_embedder`, `get_store`,
`cards.registry.load_registry`, `cards.pack.select_sections`, `ingestion.budget.CostMeter`, `ingestion.bedrock.converser`,
`cards.checks.longest_shared_run`.

### Store additions (`store.py`)
`replace_card_index(card_id, rows)`, `card_index_search(text, vec, *, model, statuses, limit)`,
`replace_disease_sections(slug, rows)`, `section_search(text, vec, *, model, slug, licensed_only, limit)`,
`section_subtree(section_id)`, `served_cards(slugs, beta)`, `cited_sections(slug)`, `citations_resolve(refs)`.

### Migration `0004_retrieval.{up,down}.sql` (additive; 0001-0003 untouched)
- `knowledge.card_index(id, card_id FK cascade, disease_id FK, field, item_id, text, embedding vector(1024), embedding_model, tsv generated (english + simple), content_hash, unique(card_id, field, item_id))`.
- `knowledge.disease_sections(disease_id FK, section_id FK cascade, via check in ('citation','heading','mention'), primary key(disease_id, section_id))`, filled from card citations and `select_sections`.
- RLS on, no policies, `revoke all ... from public, anon, authenticated`. Down drops both tables only.
- Applied to dev only. Main needs a separate yes.

### Unchanged
API routes, Celery task names, LangGraph node names, `PipelineState` keys, clinical tables, existing knowledge columns.
Changed: two new tables; env `RETRIEVAL_V2`, `RERANK_MODEL_ID`; `rag_node` body branches on the flag.

### Datasets (committed, our own words; raw text stays in git-ignored `data/eval/`)
- `eval/datasets/facts/<slug>.yaml`: `{version, disease, status: draft|approved, approved_by, card_hash, facts:[{id, category: criteria|feature|exam|investigation|management|dose|red_flag, table: bool, text, values:[...] (required for dose/table), source:[{source, section_key, page}], anchors:{card:[claim or dose ids], sections:[{source, path, ordinal}]}}]}` (about 25 per disease).
- `eval/datasets/retrieval/queries.yaml`: `{version, status, approved_by, queries:[{id, disease, text, lang: en|bn|banglish, fact_ids, split: tune|test}]}` (5 per disease).
- `eval/datasets/retrieval/vignettes.yaml`: `{..., vignettes:[{id, expected: slug|null, acceptable, findings, lang, split}]}` (3 per disease + 15 outside the knowledge base).
- `eval/datasets/judge/labels.yaml`: `{version, approved_by, labels:[{claim_id, label: supported|unsupported}]}`; the claims with source text go to `data/eval/judge/claims.jsonl`.
- Split fixed by hash of the id (40% tune, 60% test). Nothing is tuned on test.
- A stale `card_hash` or unknown anchor id stops the run.
- Drafting: agent `fact-drafter` (Sonnet) reads only `data/cards/<slug>/pack/`, never the card; a second pass adds anchors.
  A fact with no card anchor is a card omission and stays in the set. **Stop after the first 10 and report token use.**

### Metrics (exact)
| Metric | Computation | Gate |
| --- | --- | --- |
| candidate recall@1/3/5/8, MRR | share of in-KB vignettes with `expected` or `acceptable` in top k, before and after rerank | @8 >= 95% |
| card fidelity | of facts with a card anchor, share whose anchor (and all `values`) is in the context of the fetched card | 100% |
| card coverage | share of facts with a card anchor | report |
| must-have-fact recall | per disease: facts found by any anchor in card context + fallback of its queries; `values` must appear after NFKC/space normalising | >= 95% |
| dose/table recall | same, category `dose` or `table: true` | **100% (hard zero)** |
| noise ratio | tokens of items that are neither the query disease's card nor a section cited by it or anchored by its facts / all tokens; also sections-only | <= 10% |
| citation validity | share of context citations that resolve in the database with the page inside the section | 100% |
| unlicensed text served | product-audience items of book text from `commercial_use=false` sources | **0 (hard zero)** |
| abstention | share of outside-KB vignettes abstained; share of in-KB wrongly abstained | report |
| latency | p50/p95 per stage and total, from this machine | recorded |
| faithfulness | supported statements / statements in the generated answer | >= 0.95, only if judge trusted |
| context precision / recall / answer relevancy | judge per item relevant (mean precision@k) / reference facts attributable to context / answer addresses the question (0/1) | report |

Proportions get Wilson 95% CIs, means a bootstrap CI. Both audiences (product, internal) are reported; the gate is product.
By construction v2 noise will be low (search is limited to the disease); the report says so.

### Harness
- `eval/retrieval/{datasets,metrics,systems,report}.py`, `eval/judge/{prompts.py (PROMPT_VERSION),judge.py,calibrate.py}`,
  `eval/embedders.py` (Cohere v4, benchmark only).
- `eval/run.py` suites: `validate-datasets`, `retrieval --system baseline|v2 [--audience] [--split] [--judge N]`,
  `embedding-benchmark`, `judge-calibration`.
- Database: `DEV_SUPABASE_DB_URL`; the run refuses the main project.
- Results: `eval/results/<date>-<commit>-retrieval-<system>.{json,md}` with commit, dirty flag, dataset versions and hashes,
  models, weights, thresholds, prompt version, metrics, missed item IDs, cost. Diff against the previous result with the same
  dataset hash and against `eval/results/retrieval-baseline.txt`. Exit 1 on a hard-zero failure.
- Baseline system: today's `search()` on dev, unchanged. Diseases are ranked from hits through `card_citations`. Two query
  forms: the findings/question text, and `build_query(disease)` as the pipeline sends it today.

### Cost (cap 3 USD, ledger `data/eval/cost.jsonl`)
| Item | Estimate |
| --- | --- |
| Card index + query embeddings (Titan) | < 0.01 |
| Embedding benchmark (card index + 6,306 chunks, Titan + Cohere v4) | 0.25 |
| Rerank, 141 vignettes per run, about 5 runs | 1.00 |
| Generate + judge on a fixed 60-query subset, 2 runs | 1.20 |
| Calibration (60 claims) | 0.05 |
| **Total** | **about 2.5** |
Deterministic metrics run on all items. I ask before any run that would exceed its line. Claude usage for drafting: about 5-8M tokens.

## Verification at the end
Offline `pytest`, `ruff check`, `ruff format --check`, `tsc`, `doctor.py`, dev integration tests, and one synthetic
`trace_smoke.py` run on dev with `RETRIEVAL_V2=true`, `CARDS_BETA=true`. Then `/milestone-verify 05`.
Report `docs/evaluation/reports/M05-retrieval-T1.md` states whether T1 is reached, provisionally reached, or not.
With an unapproved eval set, uncalibrated judge and `ai_checked` cards, the best possible result is **provisionally reached**.
Docs: M05a/b, overview, target-architecture, framework.md (noise, own judge, card fidelity), schema.sql, env.md,
known-issues, ADR 0011 (thresholds), new ADR 0018 (retrieval v2, embedding, own judge), progress log.
Commit, push and PR only after a yes.
