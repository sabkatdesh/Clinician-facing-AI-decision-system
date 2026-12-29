# M05: retrieval evaluation and T1

**Date:** 2026-12-29 · **Commit:** 24051ce plus the uncommitted M05 work · **Database:** dev project only

## Verdict: T1 is not reached

Dose recall is a hard zero and stands at 0.779 for the product audience (gate 1.000). Fact recall and card fidelity
are below their gates too. Candidate recall, noise and unlicensed text pass.

Even a pass would only be **provisional**: the eval set was drafted by AI and no doctor has approved it, the judge is
not calibrated, and the 42 cards are `ai_checked`, not read by a doctor.

## What was measured
- 42 diseases, 1,339 must-have facts (308 dose or table facts), 210 queries, 126 findings vignettes from inside the
  knowledge base and 15 from outside it. All `draft`.
- **Baseline:** the search used before M05 (chunk search, 15 hits).
- **v2:** claim index, then LLM rerank, then the whole card (ADR 0018). `product` may not read unlicensed book text;
  `internal` may. The gate is `product`.
- Weights and pool size were tuned on the 40% tune split. Nothing was tuned on test.
- Ranges in brackets are Wilson 95% intervals.

## Finding the disease from the child's findings (126 vignettes)
| Metric | Baseline | v2 product | v2, test split only (74) |
| --- | --- | --- | --- |
| recall@1 | 0.151 | 0.786 | 0.784 |
| recall@3 | 0.270 | 0.905 | 0.878 |
| recall@5 | 0.317 | 0.944 | 0.919 |
| **recall@8** (gate 0.95) | 0.397 | **0.952** (0.900-0.978) | **0.932** (0.851-0.971) |
| MRR | 0.230 | 0.853 | |
| abstains outside the knowledge base (15) | 0.000 | 0.733 | |
| wrongly abstains inside (126) | 0.000 | 0.016 | |

Without the LLM rerank, v2's hybrid search alone gets 0.540 at 8. The rerank does most of the work.

**Candidate recall passes only barely, and the pass is not secure.** The reranker is not deterministic. Four runs of
the shipped configuration gave recall@8 of 0.968, 0.968, 0.952 and 0.960 (the table shows the last product run, on the
final code). The test split reached 0.932, under the gate, and the lower bound of every interval is under 0.95.
4 of 15 outside-knowledge-base children still get a disease list, and 2 of 126 inside are wrongly abstained.

## Reading the disease (1,339 facts)
| Metric | Gate | Baseline | v2 product | v2 internal |
| --- | --- | --- | --- | --- |
| fact recall | 0.95 | 0.668 | **0.841** | 0.955 |
| dose and table recall | 1.00 | 0.662 | **0.779** | 0.916 |
| fact recall, as the pipeline asks | | 0.246 | 0.841 | 0.895 |
| dose recall, as the pipeline asks | | 0.019 | 0.779 | 0.851 |
| card coverage (fact is on the card) | report | 0.948 | 0.948 | 0.948 |
| card fidelity (strict string match) | 1.00 | - | **0.887** | 0.887 |
| noise ratio | <= 0.10 | 0.800 | 0.000 | 0.055 |
| unlicensed items served | 0 | 5,895 | 0 | 754 (allowed) |
| citations that resolve | 1.00 | - | 1.000 (7,159) | 1.000 |
| mean context tokens | report | 4,367 | 6,637 | 10,379 |

"As the pipeline asks" is the query `rag_node` really sends (the diagnosis name). This is the closest number to what
a doctor gets today: with the baseline, 2 of 100 dose facts reached the model.

v2 noise is near zero by construction: search is limited to the named disease.

### Why facts are still missed
- **Strict matching.** A dose or threshold counts only if the fact's wording is on the card ("39 C or higher" does not
  match ">= 39 C"). Counting numbers only, recall is 0.921 and dose recall 0.857. This lenient number was added after
  the first results, is reported only and never gates. The true value lies between the two.
- **The card does not hold it** (5.2% of facts, and more among doses): a card gap for M04b.
- Every claim anchored to a fact reached the context (1.000 of 1,269), so nothing is lost between card and model.
- The internal audience's higher numbers come from section text the product may not use. A licensed source (or owner
  permission) is worth about 11 points of fact recall and 14 of dose recall.

## Generated answers (60 queries, judge gpt-oss-120b, **uncalibrated**)
| Metric | Value |
| --- | --- |
| faithfulness (gate 0.95) | 0.905 (0.874-0.929), 441 statements |
| context recall | 0.920 |
| context precision | 1.000 (47) |
| answer relevancy | 0.983 (60) |
| unreadable judge replies | 0 of 60 |

An earlier run over the same context gave faithfulness 0.914. The generator and the judge are the same model, so it may accept its own mistakes. These numbers mean nothing until
the pediatrician labels the 60 statements in `data/eval/judge/calibration-sheet.md` (at most 10% disagreement).

## Latency (from the owner's machine, 12 uncached requests)
| Step | p50 | p95 |
| --- | --- | --- |
| find the disease (search and rerank) | 5.5 s | 8.6 s |
| read the disease | 2.8 s | 5.1 s |
| baseline search | 2.6 s | 4.9 s |

## Embedding model
**The card index stays on Titan V2** (ADR 0014, 0018).

| Measured over 126 vignettes | Titan V2 | Cohere embed-v4 |
| --- | --- | --- |
| vector search alone, recall@8 (test split) | 0.486 | 0.635 |
| hybrid search without rerank, recall@8 | 0.540 | 0.611 |
| whole system with rerank, recall@8, product run | 0.968, 0.952 | 0.944 |
| whole system with rerank, recall@8, internal run | 0.968, 0.960 | 0.960 |

Cohere is clearly better at search, which met the plan's switch rule, so the index was switched and measured again. The
whole system did not improve. The reason: with 42 diseases and a pool of 60, the reranker reads every disease, so the
embedding only changes the order it reads them in. The switch was undone. **Repeat this benchmark when there are more
than 60 carded diseases** (M04b reaches 120); the choice will matter then. `CARD_EMBEDDING_MODEL_ID` switches it, and
the index must then be rebuilt. Section chunks were not benchmarked.

## Cost
Bedrock spend for M05 was **1.67 USD** of the 3 USD cap (ledger `data/eval/cost.jsonl`): gpt-oss-120b 1.65, Cohere
0.013, Titan 0.006. The plan estimated 2.5 in total. There were more evaluation runs than the planned five; the rerank
and the judge share one model, so the ledger does not show whether the rerank line (1.00) was exceeded. Claude usage
for drafting and anchoring the eval set was about 9M tokens (plan: 5-8M).

## Deviations from the plan
- Rerank reads every candidate disease (pool 60); each disease gets one rank per search; weights (1.0, 0.5).
- One query and one vignette file per disease; section anchors and the tune/test split are computed, not stored.
- Latency comes from a separate uncached probe; other runs cache query embeddings in `data/eval/`.
- Numbers-only recall was added beside the strict metric.

## What would reach T1
1. Fix the card gaps behind the missed dose facts (M04b), then rerun.
2. Have the pediatrician approve the eval set; many strict misses are wording, which approval can settle per fact
   with the values a card must show.
3. Get a licence or permission for at least one dose source.
4. Calibrate the judge; raise faithfulness if it still reads under 0.95.

## How to rerun
```powershell
.venv\Scripts\python.exe -m eval.run validate-datasets
.venv\Scripts\python.exe -m eval.run retrieval --system baseline
.venv\Scripts\python.exe -m eval.run retrieval --system v2 --judge 60
.venv\Scripts\python.exe -m eval.run retrieval --system v2 --audience internal
.venv\Scripts\python.exe -m eval.run embedding-benchmark
```
A run exits with code 1 when a hard zero fails.
