# M07a: Pediatric exam form, structured findings, intake

- **Status:** verifying (waits for the owner and the pediatrician)
- **Branch:** `m07-input-ux`
- **Depends on:** M06b
- **Shared context, decisions, rules and risks:** [M07-input-ux.md](M07-input-ux.md)

## Goal
A synthetic case goes from intake to HITL 3 as structured data, on a one-screen pediatric exam form.


## Contract
`hitl_2_exam_input` (same resume type):
```json
{"exam_findings": [{"code": "rs.chest_indrawing", "system": "RS", "label": "Lower chest wall indrawing",
                    "status": "present", "value": "severe"}], "exam_text": "optional, old clients only"}
```
- `code` and `exam_text` are optional; at least one finding **or** text is required, else 422. Untouched items are not sent.
- Every item is worded as a sign, so `absent` always means "examined, not there". Measured items are `present` with a value.
- "Other" text: one finding per system, `code: "<system>.other"`.
- `POST /pipeline/start`: `{chief_complain, intake?}`. `intake` is a typed `IntakeForm` (age in years/months/days, sex, complaints with duration, vitals with unit, signs, history). Without it, 1A uses the LLM as today.
- `chief_complain` text is still composed and stored as the record; nothing parses it when `intake` exists.
- `run_pipeline_task` gets `intake=None`. Task names and routes stay. New state key `intake`. `flow_version` stays 2.

**Old sessions:** text-only payloads, checkpoints without `code` or `intake`, and queued tasks without the new argument all still work. `hitl_exam_input_node` passes when text **or** findings exist. Limit: a retry with no checkpoint falls back to text and the LLM.

## Exam items (draft; the pediatrician edits the catalogue, not code)
| Section | Core (covered by "All normal") | Under "More" |
| --- | --- | --- |
| Danger signs (IMCI) | cannot drink/feed, vomits everything, convulsions, lethargic/unconscious; AVPU | |
| Hydration/circulation | sunken eyes, slow skin pinch, capillary refill > 3 s, cold hands, weak fast pulse | |
| RS | chest indrawing, nasal flaring, grunting, stridor, wheeze, crackles, reduced air entry | percussion |
| CVS | murmur, gallop, oedema | JVP, irregular pulse |
| CNS | neck stiffness, bulging fontanelle (only when age < 18 months), abnormal tone, focal weakness | Kernig, pupils |
| GIT | distension, tenderness, guarding, hepatomegaly (cm), splenomegaly (cm), ascites | bowel sounds, umbilicus |
| Skin / ENT / eyes | rash (type), petechiae/bleeding; ear discharge, red throat, tonsil exudate; eye signs | |
| GUS, MSK, nutrition | flank/suprapubic tenderness; joint swelling, limited movement; visible wasting, MUAC | |

Adult GCS goes; AVPU replaces it. "All normal" marks only **untouched core** items as absent, lists them on screen, and can be undone. It never overwrites a tapped finding.

## Files
- **New** `frontend/src/lib/examCatalog.ts` (items as data), `lib/examPayload.ts` (`toFindings(state)`, `markNormal(state, section)`), `components/pipeline/hitl/ExamSection.tsx` (`{section, values, onChange, open}`), `components/ui/{Chips,TriToggle}.tsx`, `hooks/useResume.ts` (`submit`, `busy`, `error`; stays locked after success until the state changes).
- **Rewritten** `HITL2ExamFindings.tsx`. **Deleted** `lib/composeExamText.ts`, `lib/examFindings.ts`.
- **Intake:** `types/intake.ts`, `lib/intakePayload.ts` (new), `compose.ts` (keep "none"), `Step1Who` (days), `Step3Vitals` (remove adult hints and BMI labels), `Step4GenExam` (items asked at HITL 2 leave this step), `Step5History` ("None known"/"None" chips; pediatric history instead of smoking, alcohol, occupation), `NewPatientPage.tsx` (R35: review shows RR, weight and height).
- **Backend:** `pipeline/diagnosis/answers.py`, new `pipeline/diagnosis/intake.py` (`to_summary(form) -> IntakeSummary`, °F to °C), `graph.py` (`stage_1a`, HITL 2 node, state), `api/server.py`, `worker/celery_app.py`.
- **E19:** in `llm/structured.py` a malformed client reply (null text or token count) raises a raw `ValidationError` outside the repair step; reproduced offline. It will count as an unusable reply: one repair, then `llm_output_invalid`. This is a likely cause, not proven, and the log will say so.
- **Tests stack:** Vitest, Testing Library, user-event, jsdom as dev dependencies; the 6 `node --test` tests move over; `npm test` joins CI.
- **`scripts/e2e_server.py`:** local-only app with fake login and in-memory tables, fake model by default, `--real-model` opt-in. The current `.env` cannot run the full app (Upstash gone, `KNOWLEDGE_DB_URL` and `CARDS_BETA` unset); this avoids editing it.

## Checklist
| # | Check | Test or command | Pass |
| --- | --- | --- | --- |
| A1 | Untouched items never sent (the bug above) | `examPayload.test.ts` "untouched is not sent" | fails on old code, passes on new |
| A2 | "All normal" keeps tapped findings, core only, undo | `examPayload.test.ts` "all normal" | pass |
| A3 | Fontanelle hidden from 18 months; danger signs first; recommended open | `HITL2ExamFindings.test.tsx` | pass |
| A4 | Payload equals the contract; double click sends once | `HITL2ExamFindings.test.tsx` "submits once" | one call |
| A5 | Findings reach retrieval and the differential unchanged | `tests/pipeline/test_structured_input.py::test_exam_reaches_differential` | same labels and status |
| A6 | Empty exam refused; text-only and code-less payloads accepted | `tests/api/test_resume.py::test_exam_payloads` | 422 / 202 |
| A7 | Form intake makes no 1A model call; °F converted | `tests/pipeline/diagnosis/test_intake.py` | 0 calls; 101 °F = 38.3 |
| A8 | Old sessions and old queued tasks resume | `tests/pipeline/test_old_sessions.py` | reach HITL 3 |
| A9 | Diagnosis prompt for eval vignettes unchanged | `test_structured_input.py::test_vignette_prompt_unchanged` | identical text |
| A10 | R35 and "none" oedema | `NewPatientPage.test.tsx`, `compose.test.ts` | pass |
| A11 | E19 malformed replies | `tests/llm/test_structured.py::test_malformed_client_reply` | repaired, or typed error |
| A12 | Old text path gone | `tests/test_import_hygiene.py::test_exam_text_round_trip_removed` | pass |
| A13 | Browser: full case to HITL 3 on phone, tablet and desktop widths | `scripts/e2e_server.py` | screenshots, 0 console errors |

## Steps
1. Docs: split M07 into shared, a and b files; roadmap; CLAUDE.md current milestone. 2. Vitest move. 3. Exam catalogue, payload, form. **Stop: the owner reviews screenshots.** 4. Backend contract, old sessions. 5. Intake, R35, E19. 6. E2E, verify, docs, ADR 0021 (findings and lab contract).

Tests come first in each step.

## Definition of done
- [ ] Every checklist item has evidence (test output, screenshot, log)
- [ ] Offline suite, ruff, frontend tests and `tsc` pass
- [ ] known-issues, architecture overview and ADRs updated
- [ ] Owner reviewed

## Evidence
Run on 2026-12-30. Offline suite 688 passed, 68 skipped; `ruff check` clean; Vitest 44 passed; `tsc` clean.
`-m live` on a local Redis with the fake model: 3 passed.

| # | Result | Evidence |
| --- | --- | --- |
| A1–A2 | pass | `frontend/tests/examPayload.test.ts`; the old behaviour was reproduced by a failing test first |
| A3–A4 | pass | `frontend/tests/HITL2ExamFindings.test.tsx` |
| A5, A9 | pass | `tests/pipeline/test_structured_input.py` |
| A6 | pass | `tests/api/test_resume.py` (`test_exam_payloads`, `test_empty_exam_refused`) |
| A7 | pass | `tests/pipeline/diagnosis/test_intake.py` |
| A8 | pass | `tests/pipeline/test_old_sessions.py` |
| A10 | pass | `NewPatientPage.test.tsx`, `compose.test.ts` |
| A11 | pass | `tests/llm/test_structured.py::test_malformed_client_reply` |
| A12 | pass | `tests/test_import_hygiene.py::test_exam_text_round_trip_removed` |
| A13 | pass | browser, fake model: intake to HITL 3 at 375, 768 and 1280 px, no console messages; screenshots not stored in the repo |

## Progress log
- 2026-12-30: design approved by the owner.
- 2026-12-30: docs split; frontend tests moved to Vitest (20 pass, `tsc` clean, `npm test` added to CI; vitest 5.1.2, jsdom 31.3.0, Testing Library, registry signatures verified). The "Not assessed is sent as present" bug was reproduced with a test against the old code, then the new pediatric exam form replaced `composeExamText.ts` and `examFindings.ts`. Waiting for the owner to review screenshots. **Until the backend step lands, the new form cannot submit to the backend (it still requires `exam_text`).** `frontend/zz-preview.{html,tsx}` are temporary, for the review; delete them before committing.
- 2026-12-30: backend contract, structured intake, R35 and E19 done; the form submits again and a full case reaches HITL 3. No `zz-preview` files remain. ADR 0021 written.
- 2026-12-30: owner: this is a presentation prototype (ADR 0023). An AI stand-in reviewed the exam list, ranges and questions; signs added and "All normal" no longer fills asked or instrument signs. No doctor has reviewed any of it.
