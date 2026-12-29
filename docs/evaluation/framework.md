# Evaluation framework

This doc defines how we measure retrieval and diagnosis quality, and what "clinical-grade" means in numbers. The decision behind it is recorded in [ADR 0011](../decisions/0011-evaluation-and-clinical-grade-tiers.md).

**Rule: a claim of quality without an eval run is not accepted.** Every number in a milestone or report must come from `python -m eval.run …`, with the dataset version and the commit recorded.

## Datasets

All case data is **synthetic** but realistic. No real patient records are used in `eval/` (CLAUDE.md hard rules).

| Dataset | Written by | Size (V1) | Used in | Format |
| --- | --- | --- | --- | --- |
| **Must-have facts** | pediatrician | per disease: 15–40 atomic facts (criteria, exams, investigations, first-line management, doses, red flags) | M05 | `eval/datasets/facts/<disease>.yaml` |
| **Retrieval queries** | pediatrician + Claude draft | 5–10 per disease | M05 | `eval/datasets/retrieval/{queries,vignettes}/<disease>.yaml` |
| **Gold cases** | pediatrician | 50 (10 diseases × 5) | M06, M08 | `eval/datasets/cases/*.yaml` |
| **Ingestion tables** | owner/Claude, hand-checked | 30 tables | M03a (done) | `eval/datasets/tables/` |
| **Judge calibration set** | pediatrician labels | about 60 claims | M05 | `eval/datasets/judge/` |

How to write the facts and gold cases: [`gold-set-guide.md`](gold-set-guide.md).

**Splits.** Gold cases are split into **tune** (20) and **test** (30) before any tuning. The test split is locked: thresholds and prompts are never tuned on it.

**Versioning.** Each dataset file has `version` and `approved_by`. Results record the dataset version.

## Metrics

### Deterministic (our code, no LLM)

| Metric | Definition | Stage |
| --- | --- | --- |
| Candidate-disease recall@k | share of cases whose correct disease is among the top-k candidates | retrieval |
| Must-have-fact recall | share of a disease's must-have facts present in the retrieved context (matched by fact ID → card field / section) | retrieval |
| Dose/table fact recall | the same, restricted to dose and table facts | retrieval |
| Noise ratio | for a question about one disease: tokens that are neither its card nor a section its facts or card cite ÷ all retrieved tokens | retrieval |
| Card fidelity | share of facts stated on a card that reach the context when the card is fetched (gate: 100%) | retrieval |
| Card coverage | share of facts that the card states at all (reported, not a gate) | retrieval |
| Citation validity | share of cited IDs that exist and belong to the claimed field | generation |
| Uncited claims | count of claims in the output without a valid citation | generation |
| Top-1 / Top-3 accuracy | correct diagnosis at rank 1 / within the top 3 | diagnosis |
| Must-not-miss recall | share of cases where every must-not-miss diagnosis the pediatrician listed appears in the differential | diagnosis |
| Calibration (ECE) | expected calibration error of the system confidence vs. correctness, with 10 bins | diagnosis |
| Abstention rate and quality | how often the system defers to the doctor, and its accuracy when it doesn't | diagnosis |
| Latency (p50/p95), cost per case | from tracing | all |

### LLM-judged (our own prompts since M05, ADR 0018; the RAGAS names are kept)

| Metric | Use |
| --- | --- |
| `context_precision` | is the retrieved context relevant to the query? |
| `context_recall` | does the context contain what the reference needs? (cross-check against the deterministic must-have-fact recall) |
| `faithfulness` | are the output's claims supported by the context? |
| `answer_relevancy` | does the output address the question? |

**Judge calibration (required before the judged metrics count):**
1. The pediatrician labels about 60 claims as supported or unsupported.
2. The judge labels the same 60.
3. If they disagree on more than 10% of claims, the metric is reported as "untrusted" and is not used for a gate.
4. The judge model and prompt version are pinned.

## Clinical-grade tiers

The targets are **provisional**. The owner confirms them after the first real run (M05 for T1, M08 for T2), as the V1 plan requires.

| Tier | Name | Gate (all must hold) | Reached in |
| --- | --- | --- | --- |
| **T0** | Runs | pipeline completes on all gold cases; tests and CI green | M01 |
| **T1** | Retrieval-ready | candidate recall@8 ≥ 95% · must-have-fact recall ≥ 95% (card path 100%) · dose/table fact recall **100%** · noise ≤ 10% · faithfulness ≥ 0.95 (judge trusted) | M05 |
| **T2** | Offline clinical-grade (diagnosis) | must-not-miss recall **100%** · top-3 ≥ 90% · uncited claims **0** · ECE ≤ 0.10 · better than the no-RAG baseline on top-3 and must-not-miss | M08 |
| **T3** | Silent-mode ready | T2 + all cards pediatrician-signed + RBAC and audit log tested + partner hospital permission | after M08 |
| **T4** | Pilot-ready | silent-mode agreement report reviewed + ethics approval + legal review (copyright, PDPO) | after M08 |

Hard-zero items are never traded for better averages: missed must-not-miss diagnoses, wrong doses, uncited claims.

## Baselines

Every diagnosis eval runs:
1. the **system**;
2. the **same LLM with no retrieval** (the baseline);
3. optionally, the **previous release** (regression check).

A change that makes any hard-zero item worse fails, whatever the averages do.

## Harness

The harness is built in M05 and extended in M06 and M08.

```powershell
python -m eval.run retrieval                     # T1 metrics
python -m eval.run diagnosis --split tune        # while developing
python -m eval.run diagnosis --split test --baseline   # M08 gate
python -m eval.run ingestion-tables              # M03a, exists; the other suites come later
```

- **Output:** `eval/results/<date>-<commit>-<suite>.json` plus a markdown summary, with a diff against the last stored result.
- **Tests:** the `eval` pytest marker runs a small smoke subset, which is not part of the CI default.

## Reports

Gate reports go in [`reports/`](reports/), one per gate run. Each report has:
- dataset versions and the commit;
- every metric with a 95% CI;
- the pass/fail per tier item;
- the error review (every miss classified as knowledge / retrieval / reasoning / input);
- follow-ups.
