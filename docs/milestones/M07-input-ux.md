# M07: Input UX for fast data entry

- **Status:** planned
- **Version / stage:** V1 · Stage 1
- **Branch:** `m07-input-ux`
- **Depends on:** M06 (the structured findings contract)
- **Plan reference:** plan V1 § Working in a paper-based hospital; known-issues P6, P7

## Goal
Entering findings and labs is faster than paper. The median time per case is measured, and it meets a target the owner sets.

## Out of scope
- AI interpretation of X-ray or other images. Not in V1; take the radiologist's report instead.

## High-level checklist (what must be true)
- [ ] Pediatric/IMCI exam fields: chest indrawing, capillary refill, fontanelle, dehydration signs (skin turgor, sunken eyes), skin/rash, ENT, IMCI danger signs.
- [ ] An "All normal" shortcut per system; only abnormal findings need taps.
- [ ] Findings are sent as structured JSON, matching the M06 contract. No text round trip.
- [ ] HITL 3b:
  - structured lab fields (value + unit) with age-specific ranges computed in code;
  - "not available" and "awaiting report" states;
  - a case waiting for a report doesn't block the worklist.
- [ ] Optional: lab-report photo or PDF → VLM extraction → the doctor confirms each value before it is used.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change: `frontend/src/components/pipeline/hitl/HITL2ExamFindings.tsx`, `HITL3bMissingData.tsx`, `frontend/src/lib/composeExamText.ts` (retire), API payloads
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks:

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Full case can be entered via browser e2e | preview / Playwright script | |
| 2 | Median time per synthetic case (pediatrician enters 5 cases) | stopwatch log | |
| 3 | "Not available" lab → pipeline continues correctly | integration test | |
| 4 | VLM-extracted lab values require confirmation | e2e test | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] Owner and pediatrician reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
