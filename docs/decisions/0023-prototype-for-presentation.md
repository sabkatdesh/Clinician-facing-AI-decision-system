# 0023: A presentation prototype first; an AI stand-in does the pediatric review

- **Status:** accepted
- **Date:** 2026-12-30
- **Deciders:** owner

## Context
The advisor's time is not available now and the system is not going to patients. The owner wants a working prototype to
present to pediatricians and hospitals.

## Decision
- The current goal is a demonstration with synthetic cases only. No real patient, no clinical use.
- Where work would wait for the pediatrician (cases, exam items, ranges, reviews), the `pediatrician` sub-agent
  (`.claude/agents/pediatrician.md`) does it, and the work continues.
- Its results are labelled as AI-reviewed. Nothing becomes "approved", "signed" or "validated" by it.
- After a hospital or pediatrician accepts the idea, a pediatrician is hired and reviews everything before any
  clinical use.

## Alternatives considered
- Wait for the advisor: the prototype cannot be shown.
- Drop the review: errors would reach the presentation unnoticed.

## Consequences
- `provisional`, "AI-checked, not doctor-reviewed" and the disclaimer stay on screen.
- Milestone items that need a human (card sign-off M04a, the timing study B13, the T2 gate M08) stay open; an AI
  result does not close them.
- A presentation must say that no doctor has reviewed the content and no clinical accuracy has been measured.
