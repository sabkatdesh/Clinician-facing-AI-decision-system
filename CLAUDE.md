# Clinician-facing diagnosis support system

A decision-support tool for doctors. It goes from intake to systemic exam recommendation, provisional diagnosis, and investigation + supportive management, with doctor approval (HITL) at every step.

- **Target:** pediatrics, district and upazila hospitals in Bangladesh.
- **Partner hospital:** paper-based.

The owner (Sabkat Desh) works solo with a pediatrician advisor. He writes in Bangla or Banglish. Reply in Bangla, keep technical terms in English, and keep replies short and conversational. All repo docs are in English.

## Current stage: presentation prototype (ADR 0023)

The system is being built to be **shown** to pediatricians and hospitals, not used on patients. Synthetic cases only.
Where work would wait for the pediatrician, use the `pediatrician` sub-agent and carry on. Its opinion is never a
sign-off: keep "provisional" and "not doctor-reviewed" labels, and never claim clinical validation. After acceptance a
real pediatrician is hired and reviews everything.

## Read first (in this order)

1. `docs/README.md`: map of all docs.
2. `docs/plan/README.md`: the product plan and the key decisions. V1 = Stage 1+2 (build now). V2 = Stage 3+4 (research, later).
3. `docs/milestones/README.md` (the roadmap, M00–M08), then the milestone file you are working on. Its progress log is where the last session stopped. **Current milestone: M07b** (M07a and M07b are both verifying: the timing study and the owner's and pediatrician's review are open; shared design in `M07-input-ux.md`; M06a and M06b are both verifying and wait for the owner, shared design in `M06-diagnosis-flow.md`; M05 is verifying: T1 not reached, see `docs/evaluation/reports/M05-retrieval-T1.md`) (M04 and M05 are each split into a and b; M04a awaits the owner's review, M04b is paused at 42 cards) (M01, M02 and M03 are done; M03 was split into M03a and M03b; M00 has open items, see its log).
4. `docs/status/known-issues.md`: known bugs and gaps. Don't rediscover them.
5. `docs/architecture/overview.md`: how the code works **today**. The design we are building toward is in `docs/architecture/target-architecture.md`, and the services are in `docs/architecture/infrastructure.md`.
6. When testing or evaluating: `docs/testing.md` and `docs/evaluation/framework.md`.

**Where truth lives:**
- The plan (`docs/plan/`) is the target.
- The architecture docs are the current state.
- Accepted ADRs (`docs/decisions/`) are fixed. Don't reopen them inside a coding task.
- `docs/archive/` is history only. Never follow instructions from it.

## Stack

- **Backend:** FastAPI (`app/api/server.py`), then Celery (`app/worker/celery_app.py`, broker Upstash Redis), then the LangGraph pipeline (`app/pipeline/graph.py`, checkpointed in Supabase Postgres).
- **LLM:** one Claude Sonnet 4.6 client on Amazon Bedrock (`app/llm/clients.py`, ADR 0013). Every model name is an alias of it.
- **Retrieval (today):** hybrid search (pgvector + full-text) on the `knowledge` schema in Supabase (`app/knowledge/`, `app/retrieval/`), Titan embeddings (ADR 0009, 0014). Migrations: `db/migrations/`, run with `scripts/migrate.py`. Nelson Essentials is loaded (M03b).
- **Data:** Supabase (auth + tables). The DDL is in `docs/architecture/schema.sql`.
- **Frontend:** React + TypeScript + Vite + Tailwind + Zustand + TanStack Query (`frontend/`).

## Commands (Windows, PowerShell; use the venv)

```powershell
.venv\Scripts\python.exe -m uvicorn app.api.server:app --reload --port 8000
.venv\Scripts\python.exe -m celery -A app.worker.celery_app worker -P solo -l info   # -P solo is required on Windows
cd frontend; npm run dev        # http://localhost:5173 (proxies to :8000)
cd frontend; npm run build      # outDir is frontend/ itself; restore-dev-index.cjs restores index.html afterwards
```

Tests, lint and health check (M00; details in `docs/testing.md`):

```powershell
.venv\Scripts\python.exe -m pytest -m "not live and not eval"   # offline tests (also what plain `pytest` runs)
.venv\Scripts\ruff.exe check .                                    # lint
.venv\Scripts\ruff.exe format --check tests app\observability scripts   # format check on new code
.venv\Scripts\python.exe scripts\doctor.py                       # PASS/FAIL per external service (real calls)
.venv\Scripts\python.exe scripts\trace_smoke.py --toy            # live: fake-LLM graph -> Langfuse trace (needs only LANGFUSE_* keys)
.venv\Scripts\python.exe scripts\trace_smoke.py                  # live: the real graph (needs Supabase + an LLM)
.venv\Scripts\python.exe scripts\trace_check.py --session <id> --marker <m>   # live: audit that trace (secrets, unmasked content, marker)
cd frontend; npx tsc -p tsconfig.json                              # frontend typecheck (also in CI)
```

Ingestion (M03; needs the book PDF; `parse` and `qa` write only to the git-ignored `data/`, `load` writes to the database):

```powershell
.venv\Scripts\python.exe -m app.ingestion.run parse --profile nelson-essentials   # add --pages 377-400 for a small range
.venv\Scripts\python.exe -m app.ingestion.run qa --profile nelson-essentials      # coverage report, numbers only
.venv\Scripts\python.exe scripts\gold_review.py                                  # owner checks gold tables at http://127.0.0.1:5180
.venv\Scripts\python.exe -m eval.run ingestion-tables                             # table gate, checked tables only
```

Retrieval eval (M05; dev database, paid Bedrock calls; exit 1 means a hard zero failed):

```powershell
.venv\Scripts\python.exe -m eval.run validate-datasets
.venv\Scripts\python.exe -m eval.run retrieval --system v2 --judge 60
.venv\Scripts\python.exe scripts\build_retrieval_index.py   # after a card changes
```

## Hard rules

**Patient safety**
- The LLM never computes doses, interactions, red flags or vitals limits. These come from deterministic engines (ADR 0004).
- Every AI output is a draft until a doctor signs it. Never auto-approve a HITL step, and never auto-close or auto-"resolve" a case (ADR 0006).
- Every recommendation must carry its source (card, book, chapter, page).

**Data and secrets**
- Never open, print or copy values from `.env`. Use variable names only (`docs/architecture/env.md`).
- Never put real patient data in tests, fixtures, logs, docs or prompts. Use synthetic cases.
- Don't send identifiable patient data to new external services.

**Copyright**
- Don't paste textbook text into the repo or into prompts meant to ship. Book PDFs stay out of git (`*.pdf` is ignored).
- Users see only our own disease cards, with citations. Verbatim book text (the section store) is internal only (ADR 0008).

**Quality claims**
- "Retrieval works" or "the diagnosis is good" is only claimed with an eval run behind it (`docs/evaluation/framework.md`). Hard-zero items (missed must-not-miss diagnoses, wrong doses, uncited claims) are never traded for better averages.

**Code**
- Keep these stable unless the milestone says otherwise:
  - API routes and Celery task names (`tasks.run_pipeline_task`, `tasks.resume_pipeline_task`);
  - LangGraph node names;
  - Supabase table and column names.
- To change one, write it in the milestone design first.
- Fix bugs inside the milestone scope only. Log other bugs in `docs/status/known-issues.md`.

**Git**
- Work on the milestone branch.
- Commit, push or open a PR only when the owner asks.

## How we work

The full process is in `docs/workflow.md`. Short version:

1. One milestone per session (or a few).
2. Plan mode: fill in the milestone's Design and Low-level checklist. Ask about anything open; don't guess.
3. Write the tests or eval cases first, then implement in small steps.
4. Verify every checklist item with evidence.
5. Update the docs: known-issues, architecture, ADRs.
6. Append a progress-log entry to the milestone file before ending.

Slash commands in `.claude/commands/`: `/milestone-start`, `/milestone-verify`, `/session-end`.

## Where to put things

| What | Where |
| --- | --- |
| A new decision (why we chose X) | `docs/decisions/NNNN-*.md` (from `0000-template.md`) |
| A new bug or gap found | `docs/status/known-issues.md` |
| Milestone spec, checklist, log | `docs/milestones/MNN-*.md` (from `_template.md`) |
| Research notes | `docs/research/` |
| Throwaway scripts | `scripts/` (one-off) or the session scratchpad, not `app/` |
| Tests | `tests/` (mirrors `app/` paths) |
