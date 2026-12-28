# M04b: 118 more cards, in batches of 10

- **Status:** planned
- **Version / stage:** V1 · knowledge
- **Branch:** `m04-disease-cards`
- **Depends on:** M04a
- **Plan reference:** [M04 shared design](M04-disease-cards.md); ADR 0003, 0004, 0008, 0016, 0017

## Goal
120 cards are `ai_checked`.

## Steps
**M04b:** 12 batches. After each: `report`, a short Bangla summary, progress log. Stop the run if a batch has a wrong dose after `ai_checked`.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| 15 | Real cards | `python -m app.cards.run report` | 120 `ai_checked`; 100% cited; 0 dose, citation or copy failures | |
| 16 | Second look | I open the page for 20% of claims and all doses in each batch; owner reads 1 card per batch | 0 wrong doses | |

## Definition of done
- [ ] Every low-level check has evidence
- [ ] Tests added and passing: `python -m pytest`
- [ ] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-28: defined. Not started.
- 2026-12-28: batch 1 drafted and checked: 10 cards (dengue, typhoid, neonatal sepsis, bacterial meningitis, bronchiolitis, asthma, UTI,
  severe acute malnutrition, malaria, measles), all `ai_checked`. With the 2 pilots: 12 cards, `report` shows 0 code-check problems.
  The validator found real errors and omissions (for example neonatal gentamicin in week 1, missing referral advice); several small fixes made
  after the last validator round were not re-checked (see each `data/cards/<slug>/review-*.md`).
  Not done: IMCI typed pages against images and remaining Bangla pages; spot audit (check 16); doctor questions are open. Nothing committed.
- 2026-12-28: all 40 typed IMCI English pages compared with their images; dropped return and counselling lines added (page 14 had also lost treatment steps, fixed earlier). Packs rebuilt, `report` 12 cards 0 problems. The cards were not redrafted for the added lines. A typed section title is part of its citation key: do not rename it after a card cites it.
- 2026-12-28: batch 2 in progress. Owner decision: Haiku 5.5 drafts and fixes, Sonnet validates (Haiku as validator missed several dangerous errors that Sonnet found in 2 cards). `ai_checked`: febrile-seizure, dysentery (14 total). In work: heart-failure (fix round after Sonnet check), rheumatic-fever (13 doses fail the schema on amount fields; Sonnet check running), persistent-diarrhea (14 code problems; Sonnet check running). Not started: sepsis-septic-shock, perinatal-asphyxia, neonatal-jaundice, preterm-low-birth-weight, tuberculosis (packs need missing pages first). Nothing committed.
- 2026-12-28 (later): `ai_checked` 17 (batch 2 adds heart-failure, rheumatic-fever, persistent-diarrhea). Each needed fix rounds after the Sonnet check. Missing source pages were the main cause of wrong "not in sources" statements; extra_pages added for the last five. neonatal-jaundice, preterm-low-birth-weight and sepsis-septic-shock are with the Haiku drafter; perinatal-asphyxia and tuberculosis not started.
- 2026-12-28 (end of run): `ai_checked` 20 of 120; `report`: 20 cards, 0 code problems. Batch 2 has 8 of 10; perinatal-asphyxia and tuberculosis are left (packs ready). Haiku drafts had dangerous errors in every card the Sonnet check saw: dropped conditions and age bands, adult or dengue-only rules used generally, wrong source names on citations. The last small fixes in several cards were not re-checked; see each `review-2.md`. Nothing committed.
- 2026-12-28 (batch 2 done): perinatal-asphyxia and tuberculosis recorded; `ai_checked` 22 of 120. Both needed a fix round (missing neonatal antibiotic doses; ethambutol missing and then not limited to the intensive phase). The TB card has no national TB guideline among its sources.
- 2026-12-28 batch 3 in progress (nephrotic to viral hepatitis): nephrotic-syndrome, acute-glomerulonephritis, epilepsy, status-epilepticus, neonatal-seizures drafted and Sonnet-checked, fix rounds running; neonatal-hypoglycemia, otitis-media, pharyngitis-tonsillitis, croup, viral-hepatitis with the drafter. extra_pages added for six of them.
- 2026-12-28 batch 3 state: all 10 drafted. Done: acute-glomerulonephritis (ai_checked 23). Fixed, narrow Sonnet check running: nephrotic-syndrome, epilepsy, status-epilepticus, neonatal-seizures. First Sonnet check running: neonatal-hypoglycemia, otitis-media, pharyngitis-tonsillitis, croup, viral-hepatitis (copy fixes pending: otitis c103,c83,c202,c203; croup c45,c108; pharyngitis c71). Record each with `app.cards.run event <slug> draft_started|drafted|validation_started|passed`, add review-2.md, then report. Stop after batch 3 (owner).
- 2026-12-28 batch 3 done (nephrotic syndrome to viral hepatitis, 10 cards): `ai_checked` 32 of 120, `report` 32 cards, 0 with code-check problems. Haiku 5.5 drafted and fixed, Sonnet did a full check and a narrow re-check of each. Both rounds found dangerous errors (wrong dose bands, dropped exclusions, missing emergency steps), so a passing code check does not make a card safe. Small fixes made after the narrow checks were not re-validated (see each `review-2.md`). Source gaps: viral hepatitis lacks the liver failure sections; neonatal hypoglycemia lacks the WHO young-infant antibiotic dose pages. No doctor has read any card. Stopped after batch 3 (owner); next: batch 4, starting with encephalitis.
- 2026-12-28 batch 4 started (encephalitis to thalassemia; owner: same method, then stop): extra_pages added, packs built, 10 Haiku drafters launched. Next per card: code check, Sonnet full check, Haiku fix, code check, Sonnet narrow check, small fixes, events + review-2.md.
- 2026-12-28 batch 4 state: all 10 drafted and Sonnet-checked (dangerous errors in each one seen); Haiku fix rounds running (kala-azar fixed, narrow check running). Remaining per card: code check, narrow Sonnet check, small fixes, `event <slug> draft_started|drafted|validation_started|passed`, `show`, review-2.md. Then report and stop.
- 2026-12-28 batch 4 state: `ai_checked` 39 of 120 (7 of the batch). Left: encephalitis and iron-deficiency-anemia (last fix round), cholera (narrow check). Then events, show, review-2.md, report, stop.
- 2026-12-28 batch 4 done (encephalitis to thalassemia, 10 cards): `ai_checked` 42 of 120. Same method; every first check found dangerous errors, and several cards needed pages added after drafting and a third fix round. Fixes made after the last check were not re-validated (see each `review-2.md`). Flagged for a doctor: the IMCI iron syrup strength (20 mg/ml elemental, possibly the salt strength), rifampicin maximum in TB meningitis, midazolam maximum in encephalitis, SAM cautions in cholera. No doctor has read any card. Stopped after batch 4 (owner); next: batch 5, starting with whooping-cough.
- 2026-12-28 **paused (owner):** M04b stops at 42 cards. The other 78 are written later, after the rest of V1 is complete. M05 no longer waits for all 120.
