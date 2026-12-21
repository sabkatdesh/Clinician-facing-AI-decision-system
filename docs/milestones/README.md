# Milestones

Version 1 is built as a sequence of milestones. **One milestone per session, or a few sessions.** Each milestone is one file here, and that file is the session's single source of truth.

> The milestone list has **not been written yet.** It will be written after the RAG and plan discussions. Until then this folder holds only the process and the template.

## Files

- `README.md`: this process, plus the milestone index below.
- `_template.md`: copy it to start a milestone.
- `M01-<slug>.md`, `M02-<slug>.md`, …: one per milestone.

## Index

| # | Milestone | Status |
| --- | --- | --- |
| — | (to be planned) | — |

Statuses are `planned`, `in progress`, `verifying` and `done`. A milestone becomes `done` only when every checklist item has evidence.

## Rules

- A milestone has **one goal** that can be demonstrated, and it should fit in about 1–3 sessions. If it doesn't fit, split it.
- **Acceptance criteria come before code.** Write them as tests or eval cases first, wherever that is possible.
- **The progress log is the memory.** A new session reads the milestone file and continues from its last log entry. Chat history is not memory.
- **Scope discipline.** A bug found outside the milestone goes into `docs/status/known-issues.md`, not into this change.
- **Decisions go to ADRs.** If a choice would surprise a future reader, write `docs/decisions/NNNN-*.md`.
