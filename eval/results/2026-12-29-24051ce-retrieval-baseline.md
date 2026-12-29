# retrieval, baseline, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.151 | 0.099-0.224 | 126 |  |
| candidate_recall_at_3 | 0.270 | 0.200-0.353 | 126 |  |
| candidate_recall_at_5 | 0.317 | 0.243-0.403 | 126 |  |
| candidate_recall_at_8 | 0.397 | 0.316-0.484 | 126 |  |
| candidate_recall_at_1_test | 0.176 | 0.106-0.278 | 74 |  |
| candidate_recall_at_3_test | 0.324 | 0.229-0.437 | 74 |  |
| candidate_recall_at_5_test | 0.365 | 0.264-0.479 | 74 |  |
| candidate_recall_at_8_test | 0.405 | 0.301-0.519 | 74 |  |
| candidate_mrr | 0.230 |  | 126 |  |
| abstention_outside_kb | 0.000 | 0.000-0.204 | 15 |  |
| abstention_inside_kb | 0.000 | 0.000-0.030 | 126 |  |
| fact_recall | 0.668 | 0.643-0.693 | 1339 |  |
| dose_recall | 0.662 | 0.608-0.713 | 308 |  |
| fact_recall_as_shipped | 0.246 | 0.224-0.270 | 1339 |  |
| dose_recall_as_shipped | 0.019 | 0.009-0.042 | 308 |  |
| fact_recall_numbers_only | 0.660 | 0.634-0.685 | 1339 |  |
| dose_recall_numbers_only | 0.643 | 0.588-0.694 | 308 |  |
| card_coverage | 0.948 | 0.934-0.958 | 1339 |  |
| context_tokens | 4367.338 | 4271.838-4465.529 | 210 |  |
| noise_ratio | 0.800 | 0.776-0.821 | 210 |  |
| noise_ratio_sections_only | 0.800 | 0.776-0.821 | 210 |  |
| unlicensed_served | 5895 |  | 393 |  |
| latency_find_disease_p50_ms | 2582.844 |  | 12 |  |
| latency_find_disease_p95_ms | 4925.368 |  | 12 |  |
| latency_context_p50_ms | 2605.559 |  | 12 |  |
| latency_context_p95_ms | 2876.701 |  | 12 |  |

Hard-zero failures: dose_recall = 0.6623376623376623, unlicensed_served = 5895
