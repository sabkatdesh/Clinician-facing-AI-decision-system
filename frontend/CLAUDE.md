# Frontend (`frontend/`) notes

React + TypeScript + Vite + Tailwind. State comes from Zustand (`src/stores/`). Server state comes from TanStack Query (`src/hooks/usePipelineState.ts`, which polls the pipeline state).

## Layout

| Path | Role |
| --- | --- |
| `src/api/` | typed API calls: `client.ts`, `auth.ts`, `pipeline.ts`, `sessions.ts`. |
| `src/pages/` | NewPatient, Session, Worklist… |
| `src/components/intake/` | the 5-step intake form (`Step1Who` … `Step5History`). |
| `src/components/pipeline/hitl/` | one screen per HITL gate (1, 2, 3, 3b, 4). |
| `src/lib/` | pure helpers. `examCatalog.ts` holds the pediatric exam items as data; `examPayload.ts` turns taps into structured findings (an untouched item is never sent); `labPayload.ts` does the same for lab results. |

## Rules

- **UX goal:** data entry must be faster than paper. Prefer chips, toggles and pre-filled defaults over free text, and keep forms short.
- A HITL screen resumes with `pipelineApi.resume(thread_id, <resume_type>, payload)`. The `resume_type` strings must match the backend exactly.
- Disable the submit button while a request is in flight, so a double submit can't resume twice.
- Show the medical disclaimer ("Decision support only. The final judgement is yours.") on clinical screens.
- A value read from a report photo is never sent until the doctor confirms or edits it.
- A new backend path also needs an entry in the dev proxy (`vite.config.ts`).

## Build quirk

`npm run build` writes into `frontend/` itself (`outDir: '.'`), overwriting `index.html`. Then `scripts/restore-dev-index.cjs` restores the dev `index.html`. Built assets land in `frontend/assets/`.
