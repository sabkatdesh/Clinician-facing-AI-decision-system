# retrieval, v2-product, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.817 | 0.741-0.875 | 126 | +0.278 |
| candidate_recall_at_3 | 0.913 | 0.850-0.951 | 126 | +0.294 |
| candidate_recall_at_5 | 0.944 | 0.890-0.973 | 126 | +0.317 |
| candidate_recall_at_8 | 0.968 | 0.921-0.988 | 126 | +0.333 |
| candidate_recall_at_1_test | 0.838 | 0.738-0.905 | 74 | +0.324 |
| candidate_recall_at_3_test | 0.905 | 0.817-0.953 | 74 | +0.311 |
| candidate_recall_at_5_test | 0.946 | 0.869-0.979 | 74 | +0.351 |
| candidate_recall_at_8_test | 0.973 | 0.907-0.993 | 74 | +0.365 |
| hybrid_only_recall_at_1 | 0.151 | 0.099-0.224 | 126 | +0.071 |
| hybrid_only_recall_at_3 | 0.317 | 0.243-0.403 | 126 | +0.135 |
| hybrid_only_recall_at_8 | 0.540 | 0.453-0.624 | 126 | +0.087 |
| candidate_mrr | 0.871 |  | 126 | +0.291 |
| abstention_outside_kb | 0.800 | 0.548-0.930 | 15 | +0.000 |
| abstention_inside_kb | 0.000 | 0.000-0.030 | 126 | -0.111 |
| fact_recall | 0.841 | 0.820-0.860 | 1339 | +0.000 |
| dose_recall | 0.779 | 0.730-0.822 | 308 | +0.000 |
| fact_recall_as_shipped | 0.841 | 0.820-0.860 | 1339 | +0.000 |
| dose_recall_as_shipped | 0.779 | 0.730-0.822 | 308 | +0.000 |
| fact_recall_numbers_only | 0.921 | 0.905-0.934 | 1339 |  |
| dose_recall_numbers_only | 0.857 | 0.814-0.892 | 308 |  |
| anchored_claim_delivery | 1.000 | 0.997-1.000 | 1269 |  |
| card_coverage | 0.948 | 0.934-0.958 | 1339 | +0.000 |
| card_fidelity | 0.887 | 0.869-0.904 | 1269 | +0.000 |
| context_tokens | 6637.167 | 6249.514-7023.310 | 210 | +0.000 |
| noise_ratio | 0.000 | 0.000-0.000 | 210 | +0.000 |
| noise_ratio_sections_only | n/a |  | 0 |  |
| unlicensed_served | 0 |  | 393 | +0.000 |
| latency_find_disease_p50_ms | 4985.516 |  | 12 | +23.780 |
| latency_find_disease_p95_ms | 9688.805 |  | 12 | +126.372 |
| latency_context_p50_ms | 2263.436 |  | 12 | -6.974 |
| latency_context_p95_ms | 3216.681 |  | 12 | -376.405 |
| citation_validity | 1.000 | 0.999-1.000 | 7159 | +0.000 |
| faithfulness_uncalibrated | 0.914 | 0.884-0.938 | 421 |  |
| context_recall_uncalibrated | 0.932 | 0.896-0.956 | 280 |  |
| context_precision_uncalibrated | 1.000 | 1.000-1.000 | 41 |  |
| answer_relevancy_uncalibrated | 1.000 | 0.939-1.000 | 59 |  |
| judge_unreadable_uncalibrated | 0.017 | 0.003-0.089 | 60 |  |

Hard-zero failures: dose_recall = 0.7792207792207793
