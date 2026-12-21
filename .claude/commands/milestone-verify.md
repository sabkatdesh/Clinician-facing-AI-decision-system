---
description: Verify a milestone against its checklists with evidence
argument-hint: <milestone number>
---
Verify milestone M$ARGUMENTS (`docs/milestones/M$ARGUMENTS-*.md`).

1. For every row in the **Low-level checklist**, run its check: a test command, a script, or a manual step in the browser preview. Paste the short evidence into the Evidence column.
2. Run the full test suite, if one exists.
3. Check each **High-level checklist** item and each **Definition of done** item, and mark only those that are truly met.
4. Report in Bangla: what passed, what failed (with output), and what could not be verified. Don't claim done without evidence.
5. If anything failed, don't mark the milestone `done`. Add a progress-log entry instead.
