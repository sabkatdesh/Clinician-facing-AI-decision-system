# Docs map

| Folder / file | What | Changes when |
| --- | --- | --- |
| [`plan/`](plan/) | **Product plan**: V1 (Stage 1+2) and V2 (Stage 3+4). English is primary; Bangla originals are in `plan/bn/`. Start at `plan/README.md`. | the owner changes scope |
| [`decisions/`](decisions/) | ADRs, one decision per file. | a choice is made |
| [`milestones/`](milestones/) | **The V1 roadmap (M00–M08)**, the milestone template, and one spec + progress log per milestone. Start a session with `/milestone-start NN`. | every working session |
| [`evaluation/`](evaluation/) | The evaluation framework (metrics, RAGAS, clinical-grade tiers), the gold-set guide for the pediatrician, and eval reports. | eval design changes, or a gate run |
| [`testing.md`](testing.md) | Test layers, conventions, debugging playbook. | the process changes |
| [`status/known-issues.md`](status/known-issues.md) | Known bugs, risks and gaps in today's code. | a bug is found or fixed |
| [`architecture/`](architecture/) | `overview.md` (how the code works **today**), `target-architecture.md` (where we're going), `infrastructure.md` (what services exist, what's broken, what's needed), `env.md` (env var names), `schema.sql` (Supabase DDL). | the code changes |
| [`workflow.md`](workflow.md) | How we work with Claude Code: the session lifecycle. | the process changes |
| [`research/`](research/) | Market, competitor, regulation and PDF-extraction research (Bangla). `reports/` holds the final report, `notes/` the raw notes. | new research |
| [`original-plan/`](original-plan/) | The three founding PDFs, kept for reference. They are git-ignored, so local only. | never |
| [`archive/`](archive/) | Old refactor plan, questions and file map. **History only; don't follow it.** | never |

Rules for Claude are in the root [`CLAUDE.md`](../CLAUDE.md), with more detail in `app/CLAUDE.md` and `frontend/CLAUDE.md`.
