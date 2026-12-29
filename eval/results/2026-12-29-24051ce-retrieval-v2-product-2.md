# retrieval, v2-product, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.786 | 0.706-0.848 | 126 | +0.048 |
| candidate_recall_at_3 | 0.905 | 0.841-0.945 | 126 | +0.032 |
| candidate_recall_at_5 | 0.944 | 0.890-0.973 | 126 | +0.024 |
| candidate_recall_at_8 | 0.952 | 0.900-0.978 | 126 | +0.008 |
| candidate_recall_at_1_test | 0.784 | 0.677-0.862 | 74 | +0.054 |
| candidate_recall_at_3_test | 0.878 | 0.785-0.935 | 74 | +0.014 |
| candidate_recall_at_5_test | 0.919 | 0.834-0.962 | 74 | +0.014 |
| candidate_recall_at_8_test | 0.932 | 0.851-0.971 | 74 | -0.014 |
| hybrid_only_recall_at_1 | 0.167 | 0.112-0.241 | 126 | -0.071 |
| hybrid_only_recall_at_3 | 0.357 | 0.279-0.444 | 126 | -0.048 |
| hybrid_only_recall_at_8 | 0.540 | 0.453-0.624 | 126 | -0.071 |
| candidate_mrr | 0.853 |  | 126 | +0.038 |
| abstention_outside_kb | 0.733 | 0.480-0.891 | 15 | +0.000 |
| abstention_inside_kb | 0.016 | 0.004-0.056 | 126 | +0.016 |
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
| latency_find_disease_p50_ms | 5538.427 |  | 12 | +137.814 |
| latency_find_disease_p95_ms | 8633.940 |  | 12 | -1357.153 |
| latency_context_p50_ms | 2756.146 |  | 12 | +227.770 |
| latency_context_p95_ms | 5076.491 |  | 12 | +981.445 |
| citation_validity | 1.000 | 0.999-1.000 | 7159 | +0.000 |

Hard-zero failures: dose_recall = 0.7792207792207793
