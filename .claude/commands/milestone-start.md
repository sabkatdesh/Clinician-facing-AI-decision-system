---
description: Start or resume work on a milestone (reads all context, then plans)
argument-hint: <milestone number, e.g. 03>
---
We are working on milestone M$ARGUMENTS.

1. Read `CLAUDE.md`, `docs/milestones/README.md`, and the file `docs/milestones/M$ARGUMENTS-*.md`. If no file exists, copy `docs/milestones/_template.md` to a new one and ask me for the goal.
2. Read the plan section and the ADRs that the milestone links, plus `docs/status/known-issues.md` entries that touch its scope.
3. Read the last entry in the milestone's **Progress log** and tell me, in 3–5 lines (in Bangla), where we stopped and what is next.
4. If the Design or the Low-level checklist is empty, enter plan mode and fill them in. Ask me about every open decision; don't guess.
5. Don't write code until I approve the plan.
