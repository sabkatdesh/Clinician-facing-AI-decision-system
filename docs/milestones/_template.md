# MNN: <milestone title>

- **Status:** planned
- **Version / stage:** V1 · Stage <n>
- **Branch:** `m<nn>-<slug>`
- **Depends on:** <milestones / ADRs>
- **Plan reference:** `docs/plan/version-1-...md` § <section>

## Goal
One or two sentences: what works at the end that did not work before, and how we will see it.

## Out of scope
- <things this milestone must not touch>

## High-level checklist (what must be true)
- [ ] <user-visible or system-level outcome>
- [ ] <...>

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks:

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | <specific behavior> | `pytest tests/...::test_x` | |
| 2 | <...> | | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] `docs/architecture/overview.md` matches the code
- [ ] Owner reviewed

## Progress log
Newest entry last. Each session appends a dated entry: what was done, what's next, and any blockers.

- YYYY-MM-DD: <entry>
