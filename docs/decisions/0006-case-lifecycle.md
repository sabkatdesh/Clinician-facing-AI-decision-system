# 0006: Case lifecycle

- **Status:** accepted
- **Date:** 2026-12-21
- **Deciders:** Sabkat Desh

## Context
A patient who stops coming may have healed, gone elsewhere, or got worse. Auto-marking such a case "resolved" would be clinically false.

## Decision
- One case (EpisodeOfCare) per illness, and one Encounter per visit.
- States: **Active** → **Follow-up due** (date passed) → **Lost to follow-up** (after N days; hospital-configurable, default 15).
- If the patient returns, the case reopens and the reopening is logged.
- Only a doctor closes a case, and must give a reason: healed, referred, or died.
- The system never writes "resolved" by itself.
- Every state change is audited: who, when, what.

## Consequences
- Needs a scheduler job for the state transitions and a "due / lost" worklist for doctors.
