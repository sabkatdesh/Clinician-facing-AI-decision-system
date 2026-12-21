---
description: Close the session cleanly so the next session can continue
---
Before we stop:

1. Append a dated entry to the current milestone's **Progress log**: what was done, what's next, blockers, and open questions.
2. Update `docs/status/known-issues.md`: remove fixed items, and add new bugs found.
3. If a decision was made, write an ADR in `docs/decisions/` from the template, and add it to the index.
4. If the code structure or behavior changed, update `docs/architecture/overview.md` (and `env.md` / `schema.sql` if relevant).
5. List the files changed in this session, and ask me whether to commit.
