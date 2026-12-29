# M06: diagnosis evaluation

**Date:** 2026-12-29 · **Commit:** 29c594e plus the uncommitted M06b work · **Database:** dev project (cards), no clinical
table written · **Model:** gpt-oss-120b

## Read this first
Every number is **provisional**. The vignettes and the must-not-miss list were drafted by AI and no doctor has approved
them; the 42 cards are `ai_checked`; vignettes and cards come from the same sources, which favours the card system.
There are no real patients. The test split was run once; nothing was tuned on it.

## Verdict
On made-up cases the card flow ranks a little better than the same model without cards, and clearly better at keeping
the right disease in the first three and in not missing dangerous ones. Its main gain is that every shown claim has a
source. Bangla-script cases do much worse than English ones.

## Test split (82 cases: 74 with a card, 8 without), 3 samples
| Metric | With cards | No cards (same model, 1 sample) |
| --- | --- | --- |
| top-1 | 62/74, 84% (74-91) | 59/74, 80% (69-87) |
| top-3 | 71/74, 96% (89-99) | 65/74, 88% (79-94) |
| must-not-miss disease in top 5 | 29/29 | 24/29 |
| card found among 8 candidates | 71/74 | - |
| outside the cards: said "not in our sources" | 7/8 | 0/8 (cannot say it) |
| outside and dangerous: true condition named | 7/7 (unsourced box) | not scored |
| claims shown without a source | 0 | no claims to source |
| dose text shown | 0 | - |

Ranges are Wilson 95%. The top-1 difference is well inside the noise.

| Band | Cases | Top one right |
| --- | --- | --- |
| High | 44 | 42 (95%) |
| Moderate | 27 | 20 (74%) |
| Low | 11 | 0 |

ECE against the tuned accuracies: 0.055. 38 of 82 children were not High, so they would be asked questions. No child
outside the cards was rated High on test. The one outside case that was ranked anyway (immune thrombocytopenia shown as
dengue) was Low.

| Language of the vignette | top-1 |
| --- | --- |
| English | 24/24 |
| Banglish | 18/22 |
| Bangla | 20/28 |

Most misses are Bangla or Banglish, and most still have the right disease second or third.

## Sample count (tune split, 59 cases, one n=5 run re-scored)
| Samples | top-1 | top-3 | High band right | Outside rated High |
| --- | --- | --- | --- | --- |
| 1 | 43/52 | 47/52 | 14/17 | 0 |
| **3** | 42/52 | 49/52 | 30/32 | 0 |
| 5 | 42/52 | 49/52 | 21/23 | 0 |

Three is shipped: as good as five and cheaper. The same tune cases chose the thresholds, so tune accuracies are
optimistic.

## Search noise
20 test cases searched 3 times: the same first disease in 19, the same set of 8 in only 6, the right disease among the 8
in 18 of 18 each time. The order below the top moves from run to run (R29).

## Latency and cost
| | p50 | p95 |
| --- | --- | --- |
| search plus 3 samples (test, 3 cases at once) | 43 s | 57 s |
| search plus 5 samples (tune, 3 cases at once) | 44 s | 57 s |
| no cards, 1 sample | 4 s | 8 s |

This is slow for a doctor who is waiting, and a case that is asked questions pays it again for each round. It was not
broken down by step. Cost is about 0.011 USD a case a round. M06 spent about **2.49 USD** of the 4 USD cap, browser checks included.

## Dose text: found and fixed
The first tune run failed the hard zero: 23 shown texts carried an amount (for example "blood 10 ml/kg" inside a
complication claim). `doses.py` now leaves such claims out of everything the diagnosis step reads. Six claims on two
cards are affected (malaria, severe acute malnutrition), so two danger signs about re-feeding are not shown at this step.

## Not measured
- The answers to the targeted questions: vignettes hold none, so only the first round is scored.
- Whether a finding really matches its claim (R33). A 60-link sheet for the pediatrician is at
  `data/eval/m06b/link-sheet.md`.
- Real patients, real doctors.

## Run it again
```powershell
.venv\Scripts\python.exe -m eval.run diagnosis --system no-rag --samples 1 --split all
.venv\Scripts\python.exe -m eval.run diagnosis --system cards --samples 5 --split tune
.venv\Scripts\python.exe -m eval.diagnosis.compare
.venv\Scripts\python.exe -m eval.run diagnosis --system cards --samples 3 --split test
```
Raw replies stay in `data/eval/m06b/`; a second run re-scores them without paying. Result files are in `eval/results/`.
