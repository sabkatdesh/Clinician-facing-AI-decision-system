# retrieval, v2-product, commit 24051ce

- facts: version 1, hash 42472e1b22cb, draft, not approved by a doctor
- queries: version 1, hash a9c022173c7f, draft, not approved by a doctor
- vignettes: version 1, hash d355255751da, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.540 | 0.453-0.624 | 126 |  |
| candidate_recall_at_3 | 0.619 | 0.532-0.699 | 126 |  |
| candidate_recall_at_5 | 0.627 | 0.540-0.706 | 126 |  |
| candidate_recall_at_8 | 0.635 | 0.548-0.714 | 126 |  |
| candidate_recall_at_1_test | 0.514 | 0.402-0.624 | 74 |  |
| candidate_recall_at_3_test | 0.595 | 0.481-0.699 | 74 |  |
| candidate_recall_at_5_test | 0.595 | 0.481-0.699 | 74 |  |
| candidate_recall_at_8_test | 0.608 | 0.494-0.711 | 74 |  |
| hybrid_only_recall_at_1 | 0.079 | 0.044-0.140 | 126 |  |
| hybrid_only_recall_at_3 | 0.183 | 0.125-0.259 | 126 |  |
| hybrid_only_recall_at_8 | 0.452 | 0.368-0.539 | 126 |  |
| candidate_mrr | 0.580 |  | 126 |  |
| abstention_outside_kb | 0.800 | 0.548-0.930 | 15 |  |
| abstention_inside_kb | 0.111 | 0.067-0.178 | 126 |  |
| fact_recall | 0.841 | 0.820-0.860 | 1339 |  |
| dose_recall | 0.779 | 0.730-0.822 | 308 |  |
| fact_recall_as_shipped | 0.841 | 0.820-0.860 | 1339 |  |
| dose_recall_as_shipped | 0.779 | 0.730-0.822 | 308 |  |
| card_coverage | 0.948 | 0.934-0.958 | 1339 |  |
| card_fidelity | 0.887 | 0.869-0.904 | 1269 |  |
| context_tokens | 6637.167 | 6249.514-7023.310 | 210 |  |
| noise_ratio | 0.000 | 0.000-0.000 | 210 |  |
| noise_ratio_sections_only | n/a |  | 0 |  |
| unlicensed_served | 0 |  | 393 |  |
| latency_find_disease_p50_ms | 4961.736 |  | 12 |  |
| latency_find_disease_p95_ms | 9562.432 |  | 12 |  |
| latency_context_p50_ms | 2270.410 |  | 12 |  |
| latency_context_p95_ms | 3593.086 |  | 12 |  |
| citation_validity | 1.000 | 0.999-1.000 | 7159 |  |

Hard-zero failures: dose_recall = 0.7792207792207793
