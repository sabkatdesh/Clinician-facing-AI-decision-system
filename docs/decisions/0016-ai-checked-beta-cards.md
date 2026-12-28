# 0016: AI-checked cards for the beta; a doctor signs before real patients

- **Status:** accepted
- **Date:** 2026-12-28
- **Deciders:** Sabkat Desh

## Context
There is no pediatrician time for the beta, and the owner wants 100-120 diseases. ADR 0003 requires pediatrician approval
of every card before use.

## Decision
For the beta only, a card that passes the code checks and a separate `card-validator` agent gets the status `ai_checked`.
It may be shown, with all its content including doses, when `CARDS_BETA` is on, always labelled "Made with AI from the
cited books. Checked by AI only, not by a doctor." It is never `signed` and carries no `signed_at`. Before any real
patient, a doctor must sign each card version. This narrows ADR 0003 for the beta; it does not replace it.

## Alternatives considered
- Wait for a pediatrician: blocks all work now.
- Hide unconfirmed doses: the owner chose to show everything with the label.

## Consequences
- The database refuses `signed` without a doctor's approval, and serves `ai_checked` only when asked for explicitly.
- The beta runs on synthetic cases only.
- Drafter and validator are the same model and can share a mistake. No claim of clinical correctness rests on `ai_checked`.
- LLM-judged correctness is not an evaluation result (`docs/evaluation/framework.md`).
