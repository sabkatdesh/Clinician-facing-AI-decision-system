# How we work (with Claude Code)

This is the process every session follows. The root `CLAUDE.md` holds the short version.

## Layers of documents

| Layer | Where | Changes |
| --- | --- | --- |
| Vision and scope | `docs/plan/README.md`, `docs/plan/version-*.md` | rarely; only by owner decision |
| Decisions (the why) | `docs/decisions/` | when a choice is made |
| Roadmap | `docs/milestones/README.md` (index) | when milestones are planned or re-ordered |
| Milestone spec + log | `docs/milestones/MNN-*.md` | every session of that milestone |
| Current truth of the code | `docs/architecture/`, `docs/status/known-issues.md` | whenever the code changes |
| Rules for Claude | `CLAUDE.md` (root, `app/`, `frontend/`) | when a rule is learned |

## Session lifecycle

1. **Start.** Name the milestone. Claude reads `CLAUDE.md` → the milestone file → the linked plan section and ADRs. (`/milestone-start MNN` does this.)
2. **Plan (plan mode).** Fill the milestone's *Design* and *Low-level checklist*. Every decision is fixed here, before code. Anything open is asked, never guessed.
3. **Tests first.** Turn checklist items into failing tests or eval cases where possible.
4. **Implement** in small steps on the milestone branch. Run the tests after each step.
5. **Verify.** Go through the low-level checklist and attach evidence: test output, screenshots, logs. (`/milestone-verify MNN`.)
6. **Update the docs.** That means known-issues, architecture, and ADRs when needed.
7. **Hand off.** Append a progress-log entry: done, next, blockers. (`/session-end`.)
8. **Commit / PR.** Only when the owner says so. One milestone → one PR.

## Suggested improvements over a plain plan → code → test loop

- **Branch or worktree per milestone.** Parallel sessions never collide, and each PR is reviewable.
- **Executable acceptance criteria.** For the RAG, "everything is retrieved" becomes a **gold-set eval script** with metrics and a threshold. It is not judged by eye.
- **The progress log in the milestone file** replaces relying on chat history or compaction.
- **Independent review.** Before closing a milestone, a fresh reviewer, such as a subagent or `/code-review`, checks the diff against the milestone checklist.
- **A stability baseline first.** Fix the crash, timeout and retry issues (S1–S8) early, so later tests aren't flaky for unrelated reasons.
