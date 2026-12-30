# 0021: Intake and examination are sent as structured data

- **Status:** proposed
- **Date:** 2026-12-30
- **Deciders:** owner

## Context
The browser turned taps into text and parsed it back, so an untouched item reached the diagnosis as present
("Heart sounds: Not assessed"). The intake form became text that a model read again, including unit conversion.

## Decision
- `hitl_2_exam_input` sends `exam_findings: [{code, system, label, status: present|absent, value?}]`. Untouched
  items are not sent. Every item is worded as a sign, so `absent` means "examined, not there".
- `/pipeline/start` accepts `intake`, the form as typed. Code makes the 1A summary from it; no model reads it.
- The exam items are data in one file (`frontend/src/lib/examCatalog.ts`), for the pediatrician to change.
- Old inputs (`exam_text`, a start without `intake`) are still accepted.

- One code is read: `nutrition.muac` is a measurement, so it enters as a value, not a sign.

## Alternatives considered
- Keep the text and parse it better: the parser would keep guessing what the form already knew.
- Let the model read the intake text: costs a call and can change a number.

## Consequences
- A new exam item needs no backend change; `code` is kept in the HITL log but the diagnosis does not read it.
- Bangla complaints typed as free text are no longer rewritten by 1A (watch R37).
- A failed case retried with no checkpoint falls back to the stored text and the model.
