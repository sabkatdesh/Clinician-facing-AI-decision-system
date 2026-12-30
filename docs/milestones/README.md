# Milestones

Version 1 is built as a sequence of milestones. **One milestone per session, or a few sessions.** Each milestone is one file here, and that file is the session's single source of truth.

## Files

- `README.md`: this process, plus the milestone index below.
- `_template.md`: copy it to start a new milestone.
- `M00-…` to `M08-…`: one file per milestone.

## Index: V1 up to diagnosis confirmation

| # | Milestone | Depends on | Status |
| --- | --- | --- | --- |
| [M00](M00-foundation.md) | Engineering foundation: tests, CI, tracing, service health check | — | verifying |
| [M01](M01-stability.md) | Stability: crashes, retries, timeouts, parsing, resume guard | M00 | done |
| [M02](M02-knowledge-storage.md) | Knowledge storage on Supabase pgvector; retire Weaviate | M00 | done |
| [M03a](M03a-parsing.md) | Ingestion 1: parser bake-off, section tree, tables, QA ([shared facts](M03-ingestion.md)) | M02 | done |
| [M03b](M03b-knowledge-load.md) | Ingestion 2: figures, section types, chunks, embeddings, load | M03a | done |
| [M04a](M04a-card-foundations.md) | Cards 1: new sources, format, checks, 2 pilot cards ([shared design](M04-disease-cards.md)) | M03b | verifying |
| [M04b](M04b-card-batches.md) | Cards 2: 118 more cards, two agents, batches of 10 | M04a | paused (42 of 120 cards) |
| [M05a](M05a-eval-baseline.md) | Eval harness, datasets, baseline ([shared design](M05-retrieval-eval.md)) | M04a | verifying |
| [M05b](M05b-retrieval-v2.md) | Retrieval v2, embedding benchmark, judge: reach Tier T1 | M05a | verifying |
| [M06a](M06a-diagnosis-graph.md) | Diagnosis 1: new graph, card-grounded differential, citation verifier, out-of-KB ([shared design](M06-diagnosis-flow.md)) | M05b, M01 | verifying |
| [M06b](M06b-confidence-eval.md) | Diagnosis 2: confidence, targeted HITL 3b, diagnosis eval | M06a | verifying |
| [M07a](M07a-exam-findings.md) | Input UX 1: pediatric exam form, structured findings, intake ([shared design](M07-input-ux.md)) | M06b | verifying |
| [M07b](M07b-labs.md) | Input UX 2: labs and age ranges, awaiting report, lab photo, timing study | M07a | verifying |
| [M08](M08-clinical-eval.md) | Offline clinical evaluation on 50 gold cases: Tier T2 gate | M06b, M07b | planned |

Statuses are `planned`, `in progress`, `verifying` and `done`. A milestone becomes `done` only when every checklist item has evidence.

**Order:**

```mermaid
flowchart LR
  M00 --> M01
  M00 --> M02 --> M03a --> M03b --> M04a --> M05a --> M05b --> M06a --> M06b --> M07a --> M07b --> M08
  M04a --> M04b
  M01 --> M06a
```

- M01 and M02 can run in parallel: different files, different branches.

**Owner-side tasks running alongside:**
- A doctor signs cards before any real patient (ADR 0016).
- The pediatrician writes the must-have facts (before M05) and the 50 gold cases (before M08).
- The owner creates the accounts listed in [`../architecture/infrastructure.md`](../architecture/infrastructure.md).

**After M08** (planned later): Stage 2 (investigation + supportive management), deterministic safety engines, 4-role RBAC + audit, FHIR model + case lifecycle, printing, silent mode, the SMART/CDS Hooks demo, and growing to 50 cards.

## Starting a new session

1. Open a new Claude Code session in this repo, ideally in a worktree or on the milestone branch.
2. Type `/milestone-start 00`, using the milestone number. Claude:
   - reads `CLAUDE.md`, this index, the milestone file, and the linked plan sections and ADRs;
   - tells you where the last session stopped.
3. In plan mode, Claude fills in the milestone's **Design** and **Low-level checklist** and asks about every open decision. You approve.
4. Tests come first, then code, in small steps.
5. Type `/milestone-verify 00`. Each check gets evidence.
6. Type `/session-end`. The progress log, known-issues and docs get updated, and Claude asks whether to commit.

## Rules

- A milestone has **one goal** that can be demonstrated, and it should fit in about 1–3 sessions. If it doesn't fit, split it.
- **Acceptance criteria come before code.** Write them as tests or eval cases first, wherever possible.
- **The progress log is the memory.** A new session reads the milestone file and continues from its last log entry. Chat history is not memory.
- **Scope discipline.** A bug found outside the milestone goes into `docs/status/known-issues.md`, not into this change.
- **Decisions go to ADRs.** If a choice would surprise a future reader, write `docs/decisions/NNNN-*.md`.
