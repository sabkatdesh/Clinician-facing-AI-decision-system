# M07: Input UX for fast data entry

- **Status:** in progress (split into [M07a](M07a-exam-findings.md) and [M07b](M07b-labs.md), 2026-12-30)
- **Version / stage:** V1 · Stage 1
- **Branch:** `m07-input-ux`
- **Depends on:** M06 (the structured findings contract)
- **Plan reference:** plan V1 § Working in a paper-based hospital; known-issues P6, P7, P8

## Goal
Entering findings and labs is faster than paper. The median time per case is measured, and it meets the owner's target.

This file holds what both parts share. The design, checklists and progress logs are in the two files.

## Context
Entering a case is slower and less safe than it should be, and the hospital works on paper: if entry is slower than paper, doctors will not use it.
- The exam form is adult (JVP, GCS), shows only the AI-recommended systems, and turns taps into text that the browser parses back (P7, P8).
- The intake form becomes text and an LLM rebuilds it, including °F to °C (P8).
- 3b takes free text only; "awaiting result" does not wait (P6). Card claims are shown as yes/no questions (R36).
- **Bug confirmed by running it:** untouched heart sounds reach the diagnosis as `present`, "Not assessed" (`composeExamText.ts:89`, `examFindings.ts:33`).
- Vitals hints use one range for every age (`Step3Vitals.tsx`): SpO2 85% gets no warning.

**Outcome:** a synthetic pediatric case goes from intake to HITL 3 with structured data only, in a median of at most 4 minutes and faster than paper.

## Owner decisions (2026-12-30)
| Topic | Decision |
| --- | --- |
| Split | M07a: exam form, structured findings, intake, R35, E19. M07b: labs, ranges, awaiting report, R36, lab photo, timing |
| Exam form | One screen: danger signs, recommended systems open, the rest folded, "All normal" per system |
| Contract | Exam **and** intake as JSON; no LLM in 1A when the case comes from the form |
| Ranges | Book values now, with page, `provisional`; pediatrician fills the rest; no source means no flag |
| Awaiting report | Case parks at 3b; doctor returns to it; no migration |
| R36 | Rephrased by code; awkward claims logged to M04b |
| Lab photo | Small version, last step of M07b |
| Target | Median ≤ 4 min of active entry **and** below the paper median, 5 cases |

## Out of scope
X-ray or image interpretation, Stage 2, red-flag and dose engines, the M08 gate, R32/R33/R37/R39, loading cards into main, de-identification (P10).

## Rules for both screens
- Tap targets at least 44 px; number keypad for numbers; Tab order follows the page; chips work with arrows and Space; status is never shown by colour alone.
- Defaults are neutral: nothing clinical is preselected. Free text only for "Other".
- Disclaimer on every clinical screen; submit locked while in flight and after success.

## Verification
After each step: offline pytest, ruff, Vitest and `tsc`, run in parallel. Before each part closes: `doctor.py` (Upstash FAIL expected), `-m integration tests/knowledge` on dev, `-m live` on local Redis with the fake model, one real-model browser case, then `/milestone-verify`.

**Spend cap for M07: 0.50 USD** (two real-model cases at about 0.05 each; photo runs under 0.10). Ask the owner before passing it.

## Risks
- "All normal" records signs as examined and absent. The covered list is always visible; the pediatrician must agree to it.
- Bangla free-text complaints no longer pass through the LLM first, which could affect R37. One Bangla case is compared before and after.
- Book ranges are old and not Bangladeshi; they stay `provisional` until she signs them.
- M07b is the larger half. If it passes two sessions, the lab photo moves out first.

## Known-issues updates
Close P6, P7, P8, R35 when proven; R36 partly (rest to M04b); E19 with its evidence. Add: "Not assessed" bug (fixed), `.env` gaps for running the app, CLAUDE.md naming Sonnet while `.env` uses gpt-oss-120b.

## Needed from others
- **Pediatrician:** exam list, 10-12 labs with units, ranges with source, 5 synthetic cases.
- **Owner:** fix or replace `UPSTASH_REDIS_URL`; review screenshots at the two stops; M06 review.

## Progress log
- 2026-12-22: milestone defined (high-level plan).
- 2026-12-30: plan approved and split into M07a and M07b.
