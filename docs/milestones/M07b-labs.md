# M07b: Labs, age ranges, awaiting report, lab photo, timing

- **Status:** verifying (B13, the timing study, waits for the pediatrician's cases)
- **Branch:** `m07-input-ux`
- **Depends on:** M07a
- **Shared context, decisions, rules and risks:** [M07-input-ux.md](M07-input-ux.md)

## Goal
Lab values are typed or confirmed with units and age ranges from code, a case can wait for a report, and entry time is measured against paper.


## Range engine
- `app/clinical/ranges.yaml`: per test: code, name, units with factors, bands `{min_age, max_age, sex?, low?, high?, source, page, provisional}`. Numbers and citations only, no book text.
- `app/clinical/ranges.py`: `for_child(age_days, age_months, sex)` and `assess(test, value, unit, child) -> {value, unit, flag: low|high|in_range|no_range, source}`. No LLM, no interpolation, no guess across gaps.
- **Sourced now:** Hb, Hct, WBC, neutrophil % (Nelson p565); pulse, systolic BP (WHO Table 30); respiratory rate. Each number is checked against the page before use.
- **Respiratory rate under 5 years uses the BD IMCI fast-breathing limits**, because Nelson's normal range (30-60 up to 9 months, p509) would call 55/min in a 5-month-old fine. Nelson from 5 years.
- **Waiting for the pediatrician:** platelets, glucose, Na, K, creatinine, bilirubin, calcium, CRP, ESR, SpO2 limit, age gaps (Hb between 3 and 6 months). Until then the value is kept and shown as "no sourced range".
- Screens never print "normal"; they show low, high, or the range. A flag is a hint, not a red-flag alert.
- New read-only route `GET /reference-ranges?age_months&age_days&sex` for live hints at intake and labs; the server recomputes every flag. Additive, so `test_routes_unchanged.py` gains one line.

## Labs and awaiting
- `LabPanel.tsx` (`{ranges, values, onChange}`): test chips, number, unit, then result / not available / awaiting; qualitative tests (malaria RDT, NS1) use positive/negative. Used in HITL 2 ("reports already in hand") and 3b.
- Payloads: `labs?: [{test, value?, unit?, status: result|not_available|awaiting, source?: typed|photo, confirmed?}]` on `hitl_2_exam_input` and `hitl_3b_missing_data`; a 3b answer may carry `result: {test, value, unit}`. State key `labs`. Unknown test or unit, or an impossible value: 422.
- A result becomes one finding: "Haemoglobin 8.2 g/dL (below the range for age)", origin `lab`. "Not available" and "awaiting" never become findings.
- **Parking:** new resume type `hitl_3b_await_report`, payload as 3b with partial answers and at least one `awaiting`. The API starts no task: it sets `sessions.current_stage = 'awaiting_report'` in one atomic update (`status` and `paused_at` stay) and saves the draft as its own `hitl_logs` row. `GET /pipeline/state` returns `parked: {since, answers, labs}`, and the form refills.
- **Worklist:** its own "Awaiting report" group with waiting time, from the existing `/sessions` query. Nothing resumes, expires or closes it.
- "Continue without it" sends the normal 3b answer.
- **No migration:** `current_stage` is free text. The migration tool also could not add a clinical column to dev, which has no `sessions` table.

## Targeted questions (R36), `missing.py`
- Signs: "The card for X says: ..." with **Present / Absent / Not checked**. "Awaiting" only for tests.
- A test claim gets a `lab` code by keyword and opens that lab field; an unmatched test keeps a text result.
- Claims carrying a limit show "limit not adjusted for age". Claims that cannot be observed in a child (rules, statistics) are skipped by a short tested list; the rest go to M04b.
- Add the missing disclaimer to 3b.

## Lab photo (last step; can move out without blocking M07b)
- `POST /lab-reports/extract` (JSON, base64 JPEG/PNG/PDF, 4 MB limit) to Claude Haiku 4.5 on Bedrock (`us.anthropic.claude-haiku-4-5-20251001-v1:0`; the account has no access to the planned Haiku 5.5), returning known tests, values and units only. The image is not stored or logged.
- Each value starts unconfirmed; the doctor confirms or edits each one. The API refuses `source: photo` without `confirmed: true`.
- Off by default (`LAB_PHOTO_ENABLED`) and dev-only while P10 is open: a real report shows the child's name.
- Cost: about 0.002 USD a report as measured; Bedrock's price and this account's model access are checked first. **The owner is asked before the first call.**

## Timing
`lib/entryTimer.ts` adds up visible time on intake, HITL 2 and 3b per case, excluding AI waits. It stays in the browser (case id and milliseconds) and exports as CSV from Settings. Paper is timed by stopwatch on the same 5 synthetic cases, alternating which comes first.

## Checklist
| # | Check | Test or command | Pass |
| --- | --- | --- | --- |
| B1 | Every band: inside, both edges, just outside, gap | `tests/clinical/test_ranges.py::test_bands` | pass |
| B2 | Units convert; unknown unit refused; no source, no flag | `test_ranges.py::test_units`, `::test_no_range` | pass |
| B3 | Every band has source and page; 5-month-old at 55/min is flagged | `test_ranges.py::test_cited`, `::test_rr_imci` | pass |
| B4 | Unavailable lab: pipeline continues, not read as absent | `tests/pipeline/test_labs_flow.py::test_not_available` | reaches HITL 3 |
| B5 | Parking starts no task, keeps the draft, changes no graph state | `tests/api/test_await_report.py::test_parks` | 0 tasks |
| B6 | Reappears, completes later, never moves alone; other cases run | `test_await_report.py::test_returns`, `::test_others_run` | pass |
| B7 | Two tabs: park against answer, one wins | `test_await_report.py::test_race` | one 409 |
| B8 | Worklist group and refill | `WorklistPage.test.tsx`, `HITL3bMissingData.test.tsx` | pass |
| B9 | Question wording and lab mapping | `tests/pipeline/diagnosis/test_missing.py::test_phrasing` | pass |
| B10 | Unconfirmed photo value refused; flag off means 404 | `tests/api/test_lab_photo.py` | 422 / 404 |
| B11 | Photo accuracy on 10 synthetic reports | `python -m eval.run lab-photo` | every wrong or missed value listed |
| B12 | Browser: case with labs, parked, returned, HITL 3 | `scripts/e2e_server.py` | screenshots |
| B13 | Timing study | CSV and stopwatch log | median ≤ 4 min and below paper |

If the pediatrician's cases are late, M07b stays `verifying` with B13 open. Timing by Claude or the owner does not count.

## Steps
7. Range engine. 8. Lab panel. **Stop: the owner reviews screenshots.** 9. Parking and worklist. 10. Questions. 11. Timer. 12. Lab photo, **after the owner's yes**. 13. E2E, timing study, verify, docs, ADR 0022 (range engine).

Tests come first in each step.

## Definition of done
- [ ] Every checklist item has evidence (test output, screenshot, log)
- [ ] Offline suite, ruff, frontend tests and `tsc` pass
- [ ] known-issues, architecture overview and ADRs updated
- [ ] Owner reviewed

## Evidence
Run on 2026-12-30. Offline suite 688 passed, 68 skipped; `ruff check` clean; Vitest 44 passed; `tsc` clean.
`-m integration tests/knowledge` on dev: 67 passed, 1 skipped. `doctor.py`: 6/7, Upstash fails (E13).

| # | Result | Evidence |
| --- | --- | --- |
| B1–B3 | pass | `tests/clinical/test_ranges.py` (`test_bands`, `test_units`, `test_no_range`, `test_cited`, `test_rr_imci`) |
| B4 | pass | `tests/pipeline/test_labs_flow.py` |
| B5–B7 | pass | `tests/api/test_await_report.py` (`test_parks`, `test_returns`, `test_race`); "others run" is covered by the worklist test and the park changing one row only, not by a test of its own |
| B8 | pass | `WorklistPage.test.tsx`, `HITL3bMissingData.test.tsx` |
| B9 | pass | `tests/pipeline/diagnosis/test_missing.py` (`test_phrasing`, `test_lab_mapping`) |
| B10 | pass | `tests/api/test_lab_photo.py`, `tests/api/test_resume.py` (unconfirmed photo value refused) |
| B11 | pass | `python -m eval.run lab-photo`: 23 of 23 values on 10 synthetic reports, none missed, wrong or extra (`eval/results/lab-photo-2026-12-30.json`). Printed pages rendered to images, not phone photos |
| B12 | pass | `scripts/e2e_server.py`, fake model, 390 px: photo read, unconfirmed value blocked, question round, "Awaiting report", worklist group, draft restored, HITL 3; the lab value reached the findings with its flag. Real model, 1280 px: intake, photo (3 values), HITL 3. Screenshots were viewed in the session and are not stored in the repo. No console error from the loaded page |
| B13 | **open** | needs the pediatrician's 5 cases and a paper stopwatch run |

Cost of paid calls for M07 (list prices, estimated from token counts): about 0.04 USD of the 0.50 cap.

## Progress log
- 2026-12-30: design approved by the owner; the owner then asked for the whole milestone to be finished without further stops, so the screenshot stop and the ask-before-the-first-paid-call were not held.
- 2026-12-30: range engine, lab panel, parking and worklist, question wording (R36), entry timer, age-range hints at intake, lab photo. Changes from the design: neutrophil % has no child range (the book table gives cord blood and adults only); Haiku 4.5 replaces Haiku 5.5 (no account access); a photo over 4 MB is made smaller in the browser. Found and fixed: the Vite dev proxy did not forward `/reference-ranges`. M07b stays `verifying`: B13 and the owner's review are open.
- 2026-12-30: owner: this is a presentation prototype (ADR 0023). An AI stand-in reviewed the exam list, ranges and questions; sourced bands added, wrong lab fields and a typed "normal" fixed, 5 synthetic cases run through the app. B13 stays open: a person has to be timed. No doctor has reviewed any of it.
