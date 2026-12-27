# M03b: Figures, typing, chunks, load

- **Status:** done (2026-12-27)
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
- [x] Figures are described in text (algorithm to decision steps) in notes written by Claude in the session; no image is stored, no Bedrock call. Unchecked flowchart steps never reach search.
- [x] Every section has a `section_type` and, where clear, a disease candidate.
- [x] Small-to-big chunks with contextual headers are embedded and searchable.
- [x] Loading twice changes nothing; the AWS cost stays under 2.50 USD for M03a + M03b.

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

### Figures: changed 2026-12-27 (owner)
Bedrock credit is only for tests and for running the app, so no model is called for figures. This replaces `vision_settings`,
`classify`, `describe` and `overlap` above.
- `run figures --render DIR` writes the pictures; Claude reads them and writes `data/ingestion/<slug>/notes/*.yaml` (git-ignored):
  `kind` (flowchart, chart, diagram, picture), `purpose`, `steps`, `doubts`, `checked_by`.
- `kind: flowchart` means anything a doctor could act on. Until `checked_by` names a doctor, its steps are stored in
  `figures.description` with `needs_review`, and the chunk holds only the caption and purpose.
- Numbers that are not printed on the page, doubts and missing notes also set `needs_review`. The 19 `caption_only` figures are never rendered.

### Resume and run time
Every page, figure, label batch and vector is saved as soon as it is done. After a crash at page 500 the same command
continues from there. The database load is one transaction, so a crash leaves no partial book and no duplicates.
Estimates, to be replaced by measured times: PyMuPDF parse 2-4 min with 4 workers (Docling is measured in the bake-off),
figures ~6 min, embeddings ~2-3 min, load 1-2 min with batched inserts.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Migration up, down, up | `tests/knowledge/test_migrate.py::test_up_down_up` (`-m integration`) | pass on dev; 0001 checksum unchanged | pass on dev while it was empty (2026-12-27); 0001 checksum unchanged. Skips itself when dev holds a book |
| 2 | Budget stop | `tests/ingestion/test_budget.py::test_stops_before_call`, `::test_ledger_survives_restart` | no call above the cap | pass |
| 3 | Figures | `test_figures.py::test_unchecked_flowchart_steps_never_reach_search`, `::test_checked_flowchart_is_searchable`, `::test_unknown_number_flagged`, `::test_missing_note_keeps_the_caption`, `test_enrich.py::test_figure_notes_reach_the_bundle` | pass, no model call | pass |
| 4 | Typing | `test_typing.py::test_compound_heading`, `::test_invalid_label`, `::test_only_headings_sent`, `::test_candidate_inherited` | pass | pass |
| 5 | Chunks | `test_chunker.py::test_max_size`, `::test_never_crosses_section`, `::test_table_header_repeated`, `::test_rebuilds_section` | pass | pass; whole book: 3,741 chunks, max 511 tokens, all sections rebuilt, no table number lost |
| 6 | Embedding cache | `test_embed.py::test_order_kept`, `::test_resume_uses_cache` | pass | pass |
| 7 | Load | `tests/knowledge/test_load.py::test_twice_same_ids_and_hashes`, `::test_crash_rolls_back`, `::test_stale_removed`, `::test_cited_section_blocks` | pass on dev | pass on dev, plus `::test_lost_client_frees_the_lock` and `::test_second_load_does_not_wait_for_ever` |
| 8 | Label quality | 100 random sections, I draft, owner checks | >= 95% correct, error list shown | pass, on the owner's word: reported in chat on 2026-12-27 that all are okay; the answer column of the file is empty. Claude's own count is 96 of 100 |
| 9 | Figure quality | Claude writes notes from the page; every word and number of the 26 flowcharts compared with the PDF text; a doctor checks each flowchart before its steps are used (M04) | 0 wrong decision steps among steps in use | 185 of 185 rendered figures have a note, 19 caption only. No changed word or number. **0 of 26 flowcharts checked by a doctor**, so 0 steps are in use |
| 10 | Dev load, then QA from the database | `run load --target dev`, `run qa --from-db dev` | same totals as local QA; second load changes 0 rows | pass: 2,817 sections, 438 tables, 204 figures, 3,741 chunks; all 12 totals equal; second load 0 inserted, changed or deleted (15 s) |
| 11 | Search smoke | 10 synthetic queries on dev | each returns a cited section; no quality claim (M05) | pass: 10 of 10 returned 15 hits, all with source, section and page |
| 12 | Main load, only after the owner's yes | migrate and load with `--target main --yes-main`; `doctor.py` | chunk count equals dev | pass: 3,741 chunks, all 12 totals equal local, second load 0 changes, clinical tables keep their row counts. `doctor.py` 6/7: only `upstash_redis` fails (E13, not part of M03) |
| 13 | End to end | `scripts/trace_smoke.py` (synthetic case, `PYTHONUTF8=1`), then `trace_check.py` | sources returned; 0 secrets and 0 unmasked content | pass: synthetic case 4/4 steps, 38 spans, 0 secrets, 0 unmasked; `search()` with the same kind of query gives 15 hits with source and page |

## Definition of done
- [x] Every low-level check has evidence (test output, report, log)
- [x] Tests added and passing: `python -m pytest`
- [x] No new item left undocumented: known-issues, architecture and ADRs updated
- [x] `docs/architecture/overview.md` matches the code
- [x] Owner reviewed

## Progress log
- 2026-12-27: design approved together with M03a. Not started.
- 2026-12-27 (2): offline part built, nothing in any database yet. Spent 0.26 of 2.50 USD.
  - **Done, tests first:** migration 0002, `budget`, `bedrock`, `figures`, `typing`, `chunker`, `embed`, `loader`, `enrich`,
    `KnowledgeStore.load_document`, and the commands `run figures|load|cost` and `run qa --from-db`.
  - **Labels:** 1,126 by rule, 194 inherited, 1,217 by gpt-oss (0.03 USD). The first sample had 5 errors of 100. After two
    fixes a fresh sample had 4: the model may no longer answer `definition` (7 of 7 were wrong), and a disease listed under a
    differential is now its own candidate. Before, the treatment of DIC was filed under "Hemostatic Disorders"; 30 such
    headings changed. The sample is in `data/ingestion/.../label-sample.csv` for the owner.
  - **Figure trial failed on flowcharts.** 7 flowcharts and 2 pictures with Sonnet 4.6 and Nova 2 Lite, compared with the page
    by Claude. First prompt: 2 of 3 flowcharts had a wrong step. After asking for every arrow literally and cropping better:
    11.2, 130.2 and 163.1 right; 96.1 leaves one branch label out; 126.2 has a wrong arrow; 33.1 lost "unless
    contraindicated" beside KCl; 62.1 has at least 4 wrong arrows and **no check flagged it**. The pass rule is 0 wrong decision
    steps, so the remaining figures were not run. The owner has to choose another way.
  - **Deviation:** 19 pictures of unclothed children are never sent to a model (`describe.caption_only`); the caption is stored.
  - **Mistake, undone:** `ruff format app` also reformatted 9 files outside the scope. They were proven format-only and restored.
  - **Next:** the owner decides how flowcharts are stored and resumes the dev project. Then migration and load on dev, QA
    from the database, search smoke; main only after a yes.
- 2026-12-27 (3): figures done without Bedrock; the database part is still blocked. Spent 0.26 of 2.50 USD, nothing new.
  - **M03a rechecked** on this branch: QA passes with the same numbers, table gate 99.9% with 0 dosing errors.
  - **Owner's decision:** Bedrock credit is for tests and for running the app only. Reading the book is done by Claude in the session.
  - **Figures:** 26 flowcharts (306 steps) and 159 charts, diagrams and pictures have notes. The word check found no changed word or
    number. It cannot see a wrong arrow; those were compared by eye only, so all 26 stay unchecked until the pediatrician confirms them.
    78.3 is a dose table: its doses are deliberately not copied.
  - **Doubts to ask the pediatrician:** 35.1, 78.1, 96.1, 151.4 (two), and 139.1, where the book seems to print tricuspid
    *stenosis* for regurgitation under holosystolic murmurs.
  - **Removed:** the vision-model code, `vision_settings` and its two env names.
  - **Chunks:** 3,741 (2,972 text, 564 table, 205 figure), 891,651 tokens, max 511; no unchecked step in any chunk.
  - **Checks:** offline suite 164 + 184 passed, 50 integration tests skipped, ruff and `tsc` pass.
  - **Blocked:** `ClinicianDiagnosis-dev` is still paused (E18). Next: owner resumes it, then migration 0002, integration tests, dev load
    (Titan embeddings, about 0.02 USD), QA from the database, search smoke; main only after a separate yes.
  - **Resume refused by Supabase:** the free plan allows 2 active projects, and the main project and `cv-optimizer-dev` are active. One must be paused first (owner's choice).
- 2026-12-27 (4): the book is loaded in the dev project. Main is untouched (0002 pending there). Spent 0.2816 of 2.50 USD.
  - `cv-optimizer-dev` was paused for this with the owner's yes and restored afterwards; `ClinicianDiagnosis-dev` is paused again.
  - **Bug, test order:** the load tests ran before the migration test and failed on a database without 0002. A session fixture now migrates first.
  - **Bug, throttling:** Titan refused calls and the embedding step stopped. It now waits and tries again (up to 20 times, only for
    throttling), with 4 workers. Vectors came at about 110 a minute; all are cached, so the main load pays nothing for them.
  - **Bug, stuck lock:** one second load lost its connection (cause of the drop not known) and the server kept its transaction and
    the load lock, so the next load hung until the 2-minute limit. The server now ends an idle load transaction after 60 s, and a
    load waits at most 90 s for the lock. The repeated second load changed 0 rows.
  - **Checks:** offline 128 + 223 passed, 52 skipped (database tests); on dev 6 + 45 passed, 1 skipped (up/down/up, because the book is there).
  - **Next:** owner's yes for main: migrate, load, `doctor.py`, `trace_smoke.py`, `trace_check.py`. Owner checks `label-sample.csv`.
- 2026-12-27 (5): main migrated and loaded with the owner's yes (load 35 s, database 15 -> 82 MB, no new embedding cost).
  - Second load 0 changes; clinical tables have the same row counts as before; `anon` and `authenticated` have no access to `knowledge`.
  - End to end: a synthetic case ran to the CRAG question for missing data, and its trace has no secret and no unmasked content.
  - Offline suite 128 + 223 passed, ruff and `tsc` pass. The full web app was not run: Celery needs the missing Upstash database (E13).
  - **Open before M03 is done:** the owner checks `label-sample.csv` (at least 95 of 100). Flowchart check by the pediatrician is R14, M04.
  - **Bug, CI:** `tiktoken` was used by the chunker but was only on the owner's PC as a leftover of a removed package, so 3 tests failed in
    CI. Reproduced by hiding the package, then pinned in `requirements.txt`.
    CI then failed on the same 3 tests: `tiktoken` downloads its table on first use and offline tests have no network. The owner's PC had
    the table cached. The tests now use a word tokenizer; checked with an empty `TIKTOKEN_CACHE_DIR`.
- 2026-12-27 (6): **M03b done, and with it M03.** PR #4 is merged into `main` (`5afd860`), CI green.
  - Label check: the owner reported that the labels are all okay. No row-by-row answers were written in `label-sample.csv`; Claude's count
    of the same 100 was 96 correct, so about 4 in 100 labels may still be wrong. M04 must not trust `section_type` alone.
  - Carried over: flowchart check by the pediatrician (R14, M04), Upstash database (E13).
  - **Next:** M04. It needs the pediatrician's list of 10 diseases.
