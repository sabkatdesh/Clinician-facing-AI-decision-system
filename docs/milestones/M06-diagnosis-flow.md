# M06: Diagnosis flow redesign (retrieval before diagnosis)

- **Status:** planned
- **Version / stage:** V1 · Stage 1
- **Branch:** `m06-diagnosis-flow`
- **Depends on:** M05 (M01 required)
- **Plan reference:** ADR 0007, 0010; plan V1 § Stage 1, § Safety & confidence; known-issues R6, P8, P9, E6

## Goal
The provisional diagnosis is grounded in disease cards:
- every claim carries a verified citation;
- confidence comes from calibration, not from the LLM's self-report;
- the doctor confirms the diagnosis at HITL 3.

## Out of scope
- Stage 2 (investigation / management).
- Input UX changes (M07).

## High-level checklist (what must be true)
- [ ] New node order in `app/pipeline/graph.py`:
  1. structured findings
  2. candidate retrieval
  3. card fetch
  4. card-grounded differential with per-claim citations
  5. citation verifier (code)
  6. calibrated confidence
  7. HITL 3b (targeted)
  8. HITL 3
- [ ] Stage 1C-i is removed: findings arrive structured. Stage 1A is slimmed.
- [ ] CRAG's self-reported 0.90 is replaced by:
  - self-consistency (n≈5) agreement;
  - criteria-met rules from the card;
  - a top-2 margin rule.

  The thresholds are tuned on the gold set (ADR 0007).
- [ ] HITL 3b asks only for the specific missing criteria or tests, with a "not available" option.
- [ ] Schemas no longer ask the LLM to invent IDs or timestamps (E6). Code fills them.
- [ ] Kept stable: API routes and Celery task names. Node-name changes are listed in the Design section, and the frontend is updated to match.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks: n≈5 self-consistency multiplies cost and latency. Measure it and set a budget.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Graph routing and loop limits | `pytest tests/pipeline/ -m integration` with a mocked LLM | |
| 2 | Unsupported claim is dropped by the verifier | unit test | |
| 3 | Low confidence → targeted HITL 3b question | unit test | |
| 4 | End-to-end on the gold set: metrics computed | `python -m eval.run diagnosis` | |
| 5 | Latency and cost per case within budget | eval report | |
| 6 | UI works through HITL 3 | browser e2e | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] `docs/architecture/overview.md` rewritten for the new flow
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
