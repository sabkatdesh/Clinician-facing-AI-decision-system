# retrieval, baseline, commit 24051ce

- facts: version 1, hash 05fbcebddf40, draft, not approved by a doctor
- queries: version 1, hash e1c4fe9db5eb, draft, not approved by a doctor
- vignettes: version 1, hash b4624a79606c, draft, not approved by a doctor

| metric | value | 95% CI | n | change |
| --- | --- | --- | --- | --- |
| candidate_recall_at_1 | 0.167 | 0.073-0.336 | 30 |  |
| candidate_recall_at_3 | 0.367 | 0.219-0.545 | 30 |  |
| candidate_recall_at_5 | 0.400 | 0.246-0.577 | 30 |  |
| candidate_recall_at_8 | 0.433 | 0.274-0.608 | 30 |  |
| candidate_recall_at_1_test | 0.056 | 0.010-0.258 | 18 |  |
| candidate_recall_at_3_test | 0.389 | 0.203-0.614 | 18 |  |
| candidate_recall_at_5_test | 0.444 | 0.246-0.663 | 18 |  |
| candidate_recall_at_8_test | 0.444 | 0.246-0.663 | 18 |  |
| candidate_mrr | 0.279 |  | 30 |  |
| abstention_outside_kb | 0.000 | 0.000-0.204 | 15 |  |
| fact_recall | 0.599 | 0.545-0.651 | 327 |  |
| dose_recall | 0.533 | 0.422-0.642 | 75 |  |
| fact_recall_as_shipped | 0.208 | 0.167-0.255 | 327 |  |
| dose_recall_as_shipped | 0.013 | 0.002-0.072 | 75 |  |
| card_coverage | 0.976 | 0.952-0.988 | 327 |  |
| noise_ratio | 0.781 | 0.740-0.822 | 50 |  |
| noise_ratio_sections_only | 0.781 | 0.740-0.822 | 50 |  |
| unlicensed_served | 1575 |  | 105 |  |
| latency_p50_ms | 2183.187 |  | 105 |  |
| latency_p95_ms | 3632.635 |  | 105 |  |

Hard-zero failures: dose_recall = 0.5333333333333333, unlicensed_served = 1575
