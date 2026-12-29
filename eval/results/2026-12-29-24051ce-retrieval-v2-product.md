# retrieval, v2-product, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.738 | 0.655-0.807 | 126 | -0.079 |
| candidate_recall_at_3 | 0.873 | 0.804-0.920 | 126 | -0.040 |
| candidate_recall_at_5 | 0.921 | 0.860-0.956 | 126 | -0.024 |
| candidate_recall_at_8 | 0.944 | 0.890-0.973 | 126 | -0.024 |
| candidate_recall_at_1_test | 0.730 | 0.619-0.818 | 74 | -0.108 |
| candidate_recall_at_3_test | 0.865 | 0.769-0.925 | 74 | -0.041 |
| candidate_recall_at_5_test | 0.905 | 0.817-0.953 | 74 | -0.041 |
| candidate_recall_at_8_test | 0.946 | 0.869-0.979 | 74 | -0.027 |
| hybrid_only_recall_at_1 | 0.238 | 0.172-0.320 | 126 | +0.087 |
| hybrid_only_recall_at_3 | 0.405 | 0.323-0.492 | 126 | +0.087 |
| hybrid_only_recall_at_8 | 0.611 | 0.524-0.692 | 126 | +0.071 |
| candidate_mrr | 0.815 |  | 126 | -0.055 |
| abstention_outside_kb | 0.733 | 0.480-0.891 | 15 | -0.067 |
| abstention_inside_kb | 0.000 | 0.000-0.030 | 126 | +0.000 |
| fact_recall | 0.841 | 0.820-0.860 | 1339 | +0.000 |
| dose_recall | 0.779 | 0.730-0.822 | 308 | +0.000 |
| fact_recall_as_shipped | 0.841 | 0.820-0.860 | 1339 | +0.000 |
| dose_recall_as_shipped | 0.779 | 0.730-0.822 | 308 | +0.000 |
| fact_recall_numbers_only | 0.921 | 0.905-0.934 | 1339 | +0.000 |
| dose_recall_numbers_only | 0.857 | 0.814-0.892 | 308 | +0.000 |
| anchored_claim_delivery | 1.000 | 0.997-1.000 | 1269 | +0.000 |
| card_coverage | 0.948 | 0.934-0.958 | 1339 | +0.000 |
| card_fidelity | 0.887 | 0.869-0.904 | 1269 | +0.000 |
| context_tokens | 6637.167 | 6249.514-7023.310 | 210 | +0.000 |
| noise_ratio | 0.000 | 0.000-0.000 | 210 | +0.000 |
| noise_ratio_sections_only | n/a |  | 0 |  |
| unlicensed_served | 0 |  | 393 | +0.000 |
| latency_find_disease_p50_ms | 5400.614 |  | 12 | +415.098 |
| latency_find_disease_p95_ms | 9991.093 |  | 12 | +302.288 |
| latency_context_p50_ms | 2528.377 |  | 12 | +264.940 |
| latency_context_p95_ms | 4095.046 |  | 12 | +878.365 |
| citation_validity | 1.000 | 0.999-1.000 | 7159 | +0.000 |
| faithfulness_uncalibrated | 0.905 | 0.874-0.929 | 441 | -0.010 |
| context_recall_uncalibrated | 0.920 | 0.883-0.945 | 299 | -0.012 |
| context_precision_uncalibrated | 1.000 | 1.000-1.000 | 47 | +0.000 |
| answer_relevancy_uncalibrated | 0.983 | 0.911-0.997 | 60 | -0.017 |
| judge_unreadable_uncalibrated | 0.000 | 0.000-0.060 | 60 | -0.017 |

Hard-zero failures: dose_recall = 0.7792207792207793
