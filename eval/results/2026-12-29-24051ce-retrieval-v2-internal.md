# retrieval, v2-internal, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.778 | 0.698-0.842 | 126 | -0.008 |
| candidate_recall_at_3 | 0.913 | 0.850-0.951 | 126 | +0.008 |
| candidate_recall_at_5 | 0.952 | 0.900-0.978 | 126 | +0.008 |
| candidate_recall_at_8 | 0.960 | 0.910-0.983 | 126 | -0.008 |
| candidate_recall_at_1_test | 0.770 | 0.663-0.851 | 74 | +0.000 |
| candidate_recall_at_3_test | 0.905 | 0.817-0.953 | 74 | -0.014 |
| candidate_recall_at_5_test | 0.932 | 0.851-0.971 | 74 | -0.027 |
| candidate_recall_at_8_test | 0.946 | 0.869-0.979 | 74 | -0.041 |
| hybrid_only_recall_at_1 | 0.238 | 0.172-0.320 | 126 | +0.087 |
| hybrid_only_recall_at_3 | 0.405 | 0.323-0.492 | 126 | +0.087 |
| hybrid_only_recall_at_8 | 0.611 | 0.524-0.692 | 126 | +0.071 |
| candidate_mrr | 0.846 |  | 126 | -0.007 |
| abstention_outside_kb | 0.733 | 0.480-0.891 | 15 | -0.133 |
| abstention_inside_kb | 0.000 | 0.000-0.030 | 126 | +0.000 |
| fact_recall | 0.955 | 0.943-0.965 | 1339 | +0.000 |
| dose_recall | 0.916 | 0.879-0.942 | 308 | +0.000 |
| fact_recall_as_shipped | 0.895 | 0.878-0.911 | 1339 | +0.000 |
| dose_recall_as_shipped | 0.851 | 0.807-0.886 | 308 | +0.000 |
| fact_recall_numbers_only | 0.958 | 0.946-0.968 | 1339 | +0.000 |
| dose_recall_numbers_only | 0.909 | 0.872-0.936 | 308 | +0.000 |
| anchored_claim_delivery | 1.000 | 0.997-1.000 | 1269 | +0.000 |
| card_coverage | 0.948 | 0.934-0.958 | 1339 | +0.000 |
| card_fidelity | 0.887 | 0.869-0.904 | 1269 | +0.000 |
| context_tokens | 10378.614 | 9927.795-10864.590 | 210 | +0.000 |
| noise_ratio | 0.055 | 0.043-0.068 | 210 | +0.000 |
| noise_ratio_sections_only | 0.156 | 0.124-0.188 | 210 | +0.000 |
| unlicensed_served | 754 |  | 393 | +0.000 |
| latency_find_disease_p50_ms | 5912.376 |  | 12 | -47.393 |
| latency_find_disease_p95_ms | 8977.016 |  | 12 | -1049.774 |
| latency_context_p50_ms | 6905.733 |  | 12 | +1471.459 |
| latency_context_p95_ms | 9637.986 |  | 12 | +1671.316 |
| citation_validity | 1.000 | 0.999-1.000 | 7159 | +0.000 |

Hard-zero failures: dose_recall = 0.9155844155844156
