# M04a: Card foundations and 2 pilot cards

- **Status:** verifying (waiting for the owner's review)
- **Version / stage:** V1 · knowledge
- **Branch:** `m04-disease-cards`
- **Depends on:** M03b
- **Plan reference:** [M04 shared design](M04-disease-cards.md); ADR 0003, 0004, 0008, 0016, 0017

## Goal
Four more sources are readable, the card format and code checks exist, and two pilot cards (pneumonia, acute
gastroenteritis) pass them. The owner reads both before any batch starts.

## Steps
**M04a (about 2-3 sessions)**
1. Docs: split M04 into M04a/M04b, ADR 0016 (`ai_checked` beta cards; doctor sign-off before real patients), ADR 0017 (card format and copy threshold), roadmap. Fix the WHO license note (all rights reserved, not NC).
2. Tests, then `schema`, `checks`, `registry`, `progress` (synthetic diseases only).
3. Tests, then the new outline sources; parse Dengue, WHO, Mollah; QA each. Transcribe IMCI and compare numbers.
4. `pack`, final agent files, 2 pilots in parallel, planted-error test.
5. **Stop: owner reads both cards.** I report tokens per card and a real estimate for 118 more.
6. Migration 0003, load sources and pilots into dev (after the dev project is resumed). Main only after a separate yes.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Format is strict | `tests/cards/test_schema.py::test_claim_needs_cite`, `::test_covered_needs_claims`, `::test_signed_not_allowed_in_file` | pass | pass, offline suite 2026-12-28 |
| 2 | Citations resolve | `test_checks.py::test_unknown_section_fails`, `::test_page_outside_section_fails` | pass; 100% on real cards | pass; both pilot cards: 0 citation problems |
| 3 | Dose numbers | `::test_dose_not_on_cited_page_fails`, `::test_changed_unit_fails` | pass; 0 wrong on real cards | pass; both pilot cards: 0 code problems |
| 4 | Copying | `::test_ten_shared_words_fail`, `::test_nine_pass` | pass; 0 fields over the limit | pass; 0 fields over the limit |
| 5 | Conflicts | `::test_preferred_follows_priority`, `::test_single_position_fails` | pass; list in the report | pass; pneumonia 9 conflicts, gastroenteritis 10 |
| 6 | Section choice | `test_pack.py::test_wrong_label_still_found`, `::test_left_out_headings_listed`, `::test_unchecked_flowchart_excluded` | pass | pass |
| 7 | Parallel order and resume | `test_progress.py::test_validator_starts_while_next_is_drafted`, `::test_two_rounds_then_owner`, `::test_resume_after_stop` | pass | pass (test names as listed) |
| 8 | New outlines | `tests/ingestion/test_outline.py::test_from_headings`, `::test_from_contents`; Nelson QA rerun | pass; Nelson totals unchanged | `test_from_headings` passes; no `test_from_contents` (one headings method); Nelson fingerprint unchanged |
| 9 | Source QA | `python -m app.ingestion.run qa --profile <each>` | no text lost; every WHO contents entry and Mollah chapter found | dengue, WHO, Mollah pass; 236 WHO entries and 41 Mollah chapters found |
| 10 | IMCI transcript | `test_transcript.py::test_number_mismatch_reported`; real comparison | 0 unexplained mismatches | pass: all 40 typed pages compared with the Bangla pages; the differences are numbers written as words and list numbering, none in a dose. `bn-d.yaml` holds numbers read by eye |
| 11 | Validator can be trusted | 20 planted errors in copies of the 2 pilots, 8 of them doses | all dose errors and at least 18 of 20 found | pass: 20 of 20 found, doses 8 of 8 (`data/cards/_audit/result.md`) |
| 12 | Serving | `tests/knowledge/test_cards.py::test_ai_checked_hidden_by_default`, `::test_beta_has_label`, `::test_ai_cannot_sign`, `::test_only_current_version` (`-m integration`) | pass on dev | pass on dev (`test_cards.py`, `-m integration`); 42 cards loaded, `served_card` returns none by default and the labelled card with `beta=True` |
| 13 | Migration | `test_migrate.py::test_up_down_up` | pass; 0001 and 0002 checksums unchanged | `test_cards_down_and_up_keeps_books` passes on dev (rolled back). `test_up_down_up` is skipped there because the database holds books; 0001 and 0002 files unchanged |
| 14 | No book text in git | `tests/test_no_book_content.py`, extended to `data/cards` | pass | pass: `data/cards` is in the ignore test |

## Definition of done
- [x] Every low-level check has evidence
- [x] Tests added and passing: `python -m pytest`
- [x] known-issues, architecture and ADRs updated
- [ ] Owner reviewed

## Progress log
- 2026-12-28: plan approved. Started.
- 2026-12-28 (same day): built `app/cards/` (schema, checks, registry with 120 diseases, progress, packs, render, CLI) and the
  heading-based and typed-transcript sources. Dengue, WHO and Mollah parse and pass QA; all 236 numbered WHO contents entries and
  all 41 Mollah chapters are present; Nelson's fingerprint is unchanged (`cf2c8aa8…`). IMCI: pages 3-5, 11 and 15-18 typed and
  compared with the Bangla pages (the two number differences are a footnote-style "1st dose" and a list number).
  Changes from the plan: one "headings" method for both WHO and Mollah (no separate contents parser, so
  `test_from_contents` does not exist); the rest of the IMCI pages are typed after the pilots.
  Seen in the IMCI booklet itself: multivitamin for persistent diarrhoea is 14 days on page 5 and 10 days on page 16.
- 2026-12-28 (same day): two pilot cards drafted and checked. Pneumonia: `ai_checked`, 153 claims, 49 doses.
  Acute gastroenteritis: **needs owner**, 137 claims, 19 doses; it passed the third check, then a fresh validator
  in the planted-error test found omissions (`data/cards/acute-gastroenteritis/review-4.md`).
  Planted errors: 20 of 20 found. Agent tokens per card: about 390k (gastroenteritis) and 540k (pneumonia).
  Most findings came from IMCI pages that were not typed yet. Offline suite 397 passed, 52 skipped; ruff clean.
  **Stopped for the owner to read both cards.** Open: checks 12-13, the remaining IMCI pages (with the Bangla
  comparison), Nelson tables 38.4 and 152.1 against the page.
- 2026-12-28 M04a finished except the owner's review. Migration 0003 and the store functions (`upsert_diseases`,
  `save_card`, `sign_card`, `served_card`), `CARDS_BETA`, `app.cards.run load`. Dev project: 0003 applied; Mollah,
  WHO, Dengue and IMCI loaded with rule-only heading labels (R22); 42 cards loaded. Nothing loaded into main.
  Changes from the plan: tables and figures of books without parsed captions are cited by page only (R23); IMCI pages
  were typed and compared in full; Nelson tables 38.4 and 152.1 match their pages (R11).
  Verified: offline 404 passed; knowledge integration 57 passed, 1 skipped; ruff clean; `tsc` clean; `doctor.py`
  6/7 (`upstash_redis` fails as expected, E13); `trace_smoke.py` on dev 4/4 (the trace itself was not audited with
  `trace_check.py`). Titan embedding cost well under 0.10 USD. Not committed.
