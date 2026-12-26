# M03b: Figures, typing, chunks, load

- **Status:** planned
- **Version / stage:** V1 · knowledge
- **Branch:** `m03b-knowledge-load`
- **Depends on:** M03a
- **Plan reference:** [M03](M03-ingestion.md) (facts, decisions, cost); ADR 0003, 0008, 0010; `docs/architecture/target-architecture.md`

## Goal
The parsed book is in the knowledge schema: typed sections, tables, figure descriptions, and embedded chunks that lead back to their section, table and printed page.

## Out of scope
- Cards and the disease registry (M04).
- Retrieval quality, parent expansion and rerank (M05).

## High-level checklist (what must be true)
- [ ] Figures are described in text by a Bedrock vision model (algorithm to decision steps); no image is stored.
- [ ] Every section has a `section_type` and, where clear, a disease candidate.
- [ ] Small-to-big chunks with contextual headers are embedded and searchable.
- [ ] Loading twice changes nothing; the AWS cost stays under 2.50 USD for M03a + M03b.

## Design (approved 2026-12-27)
### Migration `0002_ingestion.{up,down}.sql` (0001 is untouched)
| Table | Added | Why |
| --- | --- | --- |
| `sections` | `seq int`, `page_label_start text`, `page_label_end text`, `extra_types text[] not null default '{}'`, `section_type_source text` check (rule, llm, inherited, none), `disease_candidate text` | document order; printed citation; "Etiology and epidemiology" has two types |
| `kb_tables` | `number text`, `page_label text`, `is_dosing boolean not null default false`, `needs_review boolean not null default false`, `content_hash text` | dosing filter and review flag |
| `figures` | `number text`, `page_label text`, `description_model text`, `needs_review boolean not null default false`, `content_hash text` | provenance |
| `chunks` | `kb_table_id uuid`, `figure_id uuid` (FK, cascade), `content_hash text` | a hit leads to the whole table |
| `documents` | `pipeline_version text`, `ingested_at timestamptz` | null means incomplete |

Index on `sections(disease_candidate)`. `sections.ordinal` stores `occurrence`; `page_*` stay PDF pages.
Milestone names map to the existing check list: management = `treatment`; "dosing table" = `kb_tables.is_dosing`.
**Rollback:** down drops exactly these columns and the index; reload restores the data. Down stays refused on main.

### Modules
```python
# app/config.py
vision_settings() -> dict      # VISION_MODEL_ID (Sonnet 4.6), VISION_LIGHT_MODEL_ID (us.amazon.nova-2-lite-v1:0)

# app/ingestion/budget.py: ledger survives restarts
CostMeter(ledger: Path, cap_usd: float).reserve(model, est_in, max_out)   # raises BudgetExceeded before the call
CostMeter.record(model, tokens_in, tokens_out)

# figures.py
classify(figure, page) -> Literal["vector", "raster"]
describe(png: bytes, caption: str, kind, client) -> FigureText   # purpose, decision steps, labels, unreadable parts
overlap(description, source_text) -> float                       # longest shared word run; >= 12 words: rewrite once, then flag

# typing.py
type_by_rule(title, profile) -> list[str]
type_by_llm(paths: list[str], client, meter) -> dict[str, str]   # headings only; an invalid label becomes 'other'
inherit(sections) -> list[Section]                               # untyped child takes its parent's type
disease_candidates(sections, profile) -> list[Section]           # node with >= 2 typed children; descendants inherit

# chunker.py
split(section, tables, figures, profile) -> list[ChunkDraft]     # paragraph, then sentence; table rows repeat the header
header(section, book_title) -> str                               # "Nelson Essentials › Chapter 97 ... › Treatment"

# embed.py
embed_all(drafts, embedder, cache, workers=8) -> list[Vector]    # cache key = model + sha256(header + text)

# loader.py
load(bundle, store) -> LoadReport

# app/knowledge/store.py (the only SQL)
load_document(bundle) -> LoadReport      # one transaction: upsert by natural key, keep IDs, delete stale rows
document_stats(document_id) -> dict
```
- A figure model may only describe what is visible. Doses it reads are never served: figures are internal, and drug doses
  come from the deterministic engines (ADR 0004). Numbers absent from the PDF text under the figure set `needs_review`.
- Unchanged rows keep their UUIDs, so M04 citations survive a re-run. If a cited section would vanish, the load fails whole.
- Chunk token counts use `tiktoken` as an approximation; Titan's 50,000-character limit is still enforced.
- `run load --target dev|main`; main needs `--yes-main`, as in `scripts/migrate.py`.

### Resume and run time
Every page, figure, label batch and vector is saved as soon as it is done. After a crash at page 500 the same command
continues from there. The database load is one transaction, so a crash leaves no partial book and no duplicates.
Estimates, to be replaced by measured times: PyMuPDF parse 2-4 min with 4 workers (Docling is measured in the bake-off),
figures ~6 min, embeddings ~2-3 min, load 1-2 min with batched inserts.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Migration up, down, up | `tests/knowledge/test_migrate.py::test_up_down_up` (`-m integration`) | pass on dev; 0001 checksum unchanged | |
| 2 | Budget stop | `tests/ingestion/test_budget.py::test_stops_before_call`, `::test_ledger_survives_restart` | no call above the cap | |
| 3 | Figures | `test_figures.py::test_bad_reply`, `::test_unknown_number_flagged`, `::test_overlap_rewrite`, `::test_no_image_saved` | pass, fake client | |
| 4 | Typing | `test_typing.py::test_compound_heading`, `::test_invalid_label`, `::test_only_headings_sent`, `::test_candidate_inherited` | pass | |
| 5 | Chunks | `test_chunker.py::test_max_size`, `::test_never_crosses_section`, `::test_table_header_repeated`, `::test_rebuilds_section` | pass | |
| 6 | Embedding cache | `test_embed.py::test_order_kept`, `::test_resume_uses_cache` | pass | |
| 7 | Load | `tests/knowledge/test_load.py::test_twice_same_ids_and_hashes`, `::test_crash_rolls_back`, `::test_stale_removed`, `::test_cited_section_blocks` | pass on dev | |
| 8 | Label quality | 100 random sections, I draft, owner checks | >= 95% correct, error list shown | |
| 9 | Figure quality | 5-figure trial (cost and text) shown before the rest; owner then checks 20 flowcharts | 0 wrong decision steps after fixes | |
| 10 | Dev load, then QA from the database | `run load --target dev`, `run qa --from-db dev` | same totals as local QA; second load changes 0 rows | |
| 11 | Search smoke | 10 synthetic queries on dev | each returns a cited section; no quality claim (M05) | |
| 12 | Main load, only after the owner's yes | migrate and load with `--target main --yes-main`; `doctor.py` | chunk count equals dev | |
| 13 | End to end | `scripts/trace_smoke.py` (synthetic case, `PYTHONUTF8=1`), then `trace_check.py` | sources returned; 0 secrets and 0 unmasked content | |

## Definition of done
- [ ] Every low-level check has evidence (test output, report, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] `docs/architecture/overview.md` matches the code
- [ ] Owner reviewed

## Progress log
- 2026-12-27: design approved together with M03a. Not started.
