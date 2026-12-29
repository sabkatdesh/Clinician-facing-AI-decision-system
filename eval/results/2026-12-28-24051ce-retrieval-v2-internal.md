# retrieval, v2-internal, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.786 | 0.706-0.848 | 126 |  |
| candidate_recall_at_3 | 0.905 | 0.841-0.945 | 126 |  |
| candidate_recall_at_5 | 0.944 | 0.890-0.973 | 126 |  |
| candidate_recall_at_8 | 0.968 | 0.921-0.988 | 126 |  |
| candidate_recall_at_1_test | 0.770 | 0.663-0.851 | 74 |  |
| candidate_recall_at_3_test | 0.919 | 0.834-0.962 | 74 |  |
| candidate_recall_at_5_test | 0.959 | 0.887-0.986 | 74 |  |
| candidate_recall_at_8_test | 0.986 | 0.927-0.998 | 74 |  |
| hybrid_only_recall_at_1 | 0.151 | 0.099-0.224 | 126 |  |
| hybrid_only_recall_at_3 | 0.317 | 0.243-0.403 | 126 |  |
| hybrid_only_recall_at_8 | 0.540 | 0.453-0.624 | 126 |  |
| candidate_mrr | 0.853 |  | 126 |  |
| abstention_outside_kb | 0.867 | 0.621-0.963 | 15 |  |
| abstention_inside_kb | 0.000 | 0.000-0.030 | 126 |  |
| fact_recall | 0.955 | 0.943-0.965 | 1339 |  |
| dose_recall | 0.916 | 0.879-0.942 | 308 |  |
| fact_recall_as_shipped | 0.895 | 0.878-0.911 | 1339 |  |
| dose_recall_as_shipped | 0.851 | 0.807-0.886 | 308 |  |
| fact_recall_numbers_only | 0.958 | 0.946-0.968 | 1339 |  |
| dose_recall_numbers_only | 0.909 | 0.872-0.936 | 308 |  |
| anchored_claim_delivery | 1.000 | 0.997-1.000 | 1269 |  |
| card_coverage | 0.948 | 0.934-0.958 | 1339 |  |
| card_fidelity | 0.887 | 0.869-0.904 | 1269 |  |
| context_tokens | 10378.614 | 9927.795-10864.590 | 210 |  |
| noise_ratio | 0.055 | 0.043-0.068 | 210 |  |
| noise_ratio_sections_only | 0.156 | 0.124-0.188 | 210 |  |
| unlicensed_served | 754 |  | 393 |  |
| latency_find_disease_p50_ms | 5959.769 |  | 12 |  |
| latency_find_disease_p95_ms | 10026.790 |  | 12 |  |
| latency_context_p50_ms | 5434.275 |  | 12 |  |
| latency_context_p95_ms | 7966.671 |  | 12 |  |
| citation_validity | 1.000 | 0.999-1.000 | 7159 |  |

Hard-zero failures: dose_recall = 0.9155844155844156
