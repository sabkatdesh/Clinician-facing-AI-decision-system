# 0011: Evaluation framework and clinical-grade tiers

- **Status:** proposed: the thresholds are provisional until the first T1 run (M05) and T2 run (M08)
- **Date:** 2026-12-22
- **Deciders:** Sabkat Desh

## Context
"Retrieval works" and "diagnosis is good" must be provable and repeatable, and must not get worse silently. The owner asked for a defined level at which the system can be called clinical-grade.

## Decision
- **Datasets** written by the pediatrician, all synthetic:
  - must-have facts per disease;
  - retrieval queries;
  - 50 gold cases (10 diseases × 5), split into tune (20) and a locked test split (30).
- **Metrics:**
  - deterministic metrics computed by our code: candidate recall@k, must-have-fact recall, dose/table recall, noise, citation validity, top-k accuracy, must-not-miss recall, ECE, latency, cost;
  - **RAGAS** LLM-judged metrics (context precision/recall, faithfulness, answer relevancy), trusted only after the judge is calibrated against pediatrician labels (≤ 10% disagreement).
- **Tiers** T0–T4 as defined in `docs/evaluation/framework.md`. Hard-zero items are never traded for averages:
  - missed must-not-miss diagnoses;
  - wrong doses;
  - uncited claims.
- **Every diagnosis eval** includes a no-RAG baseline with the same LLM.

## Alternatives considered
- RAGAS only: LLM judges are unreliable without calibration, and miss domain must-haves.
- Manual review only: doesn't scale and isn't repeatable.

## Consequences
- The pediatrician's dataset work is on the critical path (before M04, M05, M08).
- The eval harness is built in M05 and is a required check for M05, M06 and M08.

## Update 2026-12-29 (M05)
The judged metrics use our own prompts instead of the RAGAS library (ADR 0018). The M05 eval set is drafted by Claude
and not approved by a doctor, so T1 can at best be provisionally reached, and the thresholds stay provisional.
First T1 run (2026-12-29): not reached (dose recall 0.779). Thresholds unchanged. Candidate recall@8 is now
measured (gate 0.95), and card fidelity is an added gate of 1.0.
