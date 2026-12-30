# Product plan — start here

This folder holds the agreed product plan (Dec 2026). **Read the English files first** when working on code.

| File | What it is |
| --- | --- |
| [version-1-diagnosis-and-management.md](version-1-diagnosis-and-management.md) | **V1 = Stage 1 + 2.** Intake → exam → provisional diagnosis → investigation + supportive management, HITL, case lifecycle, disease cards, safety engines, FHIR/RBAC, paper-hospital workflow, launch gates. Build this first. |
| [version-2-follow-up-and-final-management.md](version-2-follow-up-and-final-management.md) | **V2 = Stage 3 + 4.** Follow-up prediction loop, final diagnosis/management, research papers, regulatory risks. Research track; not built until V1 is live. |
| [bn/](bn/) | Bangla originals of the two docs above (exported from Claude Docs), plus [`bn/v1-roadmap.bn.md`](bn/v1-roadmap.bn.md), a Bangla summary of the milestone roadmap. |
| [../milestones/README.md](../milestones/README.md) | **The V1 roadmap:** milestones M00–M08, up to diagnosis confirmation. |

## Current stage (2026-12-30): presentation prototype

What is built now is for presenting to pediatricians and hospitals, with synthetic cases only. An AI stand-in does the
pediatric review meanwhile ([ADR 0023](../decisions/0023-prototype-for-presentation.md)). The plan's human review,
evaluation gates and launch gates still apply before any clinical use.

## Related folders in `docs/`

- [`../original-plan/`](../original-plan/): the three founding PDFs written before this plan: `Clinical_RAG_Architecture.pdf`, `Sabkat_Desh_Clinical_AI_Overview.pdf`, `Sabkat_Desh_Clinical_AI_System_Design.pdf`. They are kept for reference; where they differ from this plan, this plan wins.
- [`../research/`](../research/): market, competitor, regulation and PDF-extraction research (in Bangla) that this plan is based on.
  - `reports/`: the final assessment report.
  - `notes/`: the raw research notes.
- [`../decisions/`](../decisions/): the key decisions below, each as an ADR with its reasons.

## Key decisions (one line each)

- Niche: pediatrics in Bangladesh first, with one anchor partner hospital (paper-based today).
- The system is the hospital's EHR (records stored as FHIR R4). Interoperability is shown through a SMART on FHIR / CDS Hooks sandbox demo.
- Knowledge: pediatrician-approved **disease cards** written in our own words, with citations. No verbatim textbook text in the product (Elsevier copyright).
- Doses, interactions, red flags and vitals come from deterministic engines, never from the LLM.
- Calibrated confidence (self-consistency and token probabilities) replaces the self-reported 0.90.
- Cases (EpisodeOfCare) close only by a doctor. No-show → *lost to follow-up* after N days (default 15), never auto-*resolved*.
- 4 roles: health assistant, doctor, senior doctor, admin. Keycloak, care-team rules, break-the-glass, immutable audit.
