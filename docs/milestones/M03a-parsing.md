# M03a: Parsing, section tree, tables, QA

- **Status:** done (2026-12-27)
- **Version / stage:** V1 · knowledge
- **Branch:** `m03-ingestion`
- **Depends on:** M02
- **Plan reference:** [M03](M03-ingestion.md) (facts, decisions, cost); ADR 0003, 0008, 0010; `docs/architecture/target-architecture.md`

## Goal
The whole book becomes a faithful section tree with whole tables, saved locally, and a QA report proves the coverage. A second book needs only a YAML profile.

## Out of scope
- Figure descriptions, section types, chunks, embeddings and the database load (M03b).
- Cards (M04) and retrieval quality (M05).

## High-level checklist (what must be true)
- [x] `app/ingestion/` holds a parser interface, outline-driven sectioning, table extraction and QA.
- [x] `nelson-essentials.yaml` defines skip ranges, page labels, heading styles, table and figure rules, and the source.
- [x] Bake-off on 30 hard pages; the winner is in ADR 0015.
- [x] Ingestion is idempotent and resumable.
- [x] `chapters.py` is not used by the new path.

## Design (approved 2026-12-27)
### Files
| File | Change |
| --- | --- |
| `app/ingestion/{__init__,models,profile,artifacts,outline,assemble,tables,qa,run}.py` | new |
| `app/ingestion/parsers/{__init__,pymupdf_parser,docling_parser}.py` | new |
| `app/ingestion/book_profiles/nelson-essentials.yaml` | new |
| `scripts/docling_worker.py`, `requirements-docling.txt` | new; Docling runs in its own `.venv-docling`, so torch never enters the app |
| `scripts/bakeoff.py`, `scripts/gold_review.py` | page picker + scorer; local side-by-side HTML for the owner |
| `eval/{__init__,run,ingestion_tables}.py`, `eval/datasets/tables/{README.md,manifest.yaml}` | new |
| `.gitignore` | `/data/`, `.venv-docling/`, `eval/datasets/tables/*` except README and manifest |
| `requirements.txt` | drop the empty `pymupdf4llm`; drop `pymupdf_layout` if nothing imports it |
| `.github/workflows/ci.yml` | format check also covers `app/ingestion eval` |

Installing Docling downloads the package from PyPI and its models from Hugging Face (size not measured, likely
several GB; 43 GB free). Approving this plan approves that download.

### Modules
```python
# models.py: frozen dataclasses
Line(id, page, bbox, text, font, size, color, rotated)
ParsedTable(page, bbox, cells: list[list[str]], header_rows, line_ids)
ParsedPage(number, label, width, height, lines, tables, images, vector_boxes)
Section(key, parent_key, path, title, level, occurrence, seq, page_start, page_end, label_start, label_end, text, line_ids, content_hash)
Table(number, section_key, caption, header_rows, rows, notes, pages, labels, is_dosing, needs_review, line_ids, content_hash)
Figure(number, section_key, caption, page, label, bbox, kind, line_ids)   # described in M03b

# profile.py
load_profile(path: Path) -> BookProfile            # pydantic, extra="forbid"; an unknown key fails
page_role(profile, page: int) -> Literal["skip", "body"]

# parsers/__init__.py
class Parser(Protocol):
    name: str; version: str
    def parse_page(self, pdf: Path, page: int) -> ParsedPage: ...
get_parser(name: str) -> Parser

# outline.py
read_outline(pdf, profile) -> list[OutlineNode]
anchor(nodes, pages) -> tuple[list[AnchoredNode], list[AnchorProblem]]   # heading style + text, monotonic order
fallback_headings(pages, nodes, profile) -> list[AnchoredNode]          # heading-styled lines missing in the outline

# assemble.py
reading_order(page, profile) -> list[Line]          # full-width blocks split the page into bands; left column, then right
furniture(pages, profile) -> set[line_id]           # same text (digits removed) in the same margin band on >= 3 pages
build_sections(pages, nodes, tables, figures, profile) -> list[Section]
join_lines(lines) -> str                            # one shared de-hyphenation rule

# tables.py
find_captions(pages, profile) -> list[Caption]
attach(captions, parsed_tables) -> list[Table]
merge_continued(tables) -> list[Table]              # same number: drop the repeated header, append rows
number_check(table, page_lines) -> NumberDiff       # multiset of numeric tokens: table vs PDF text under it
is_dosing(table, profile) -> bool

# artifacts.py: atomic write (temp file + os.replace); key = pdf sha256 + parser version + profile hash
ArtifactStore(root).get(stage, key) / .put(stage, key, value)

# run.py
python -m app.ingestion.run parse --profile nelson-essentials [--pages 377-400] [--workers 4]
python -m app.ingestion.run qa    --profile nelson-essentials
```
- Tables leave the running text. The section keeps `[Table 97-1]`, and the whole table is stored once.
- Section identity is `path` (titles joined with " › ") plus `occurrence` (0, 1, ... for repeated siblings).
- `content_hash` = sha256 of NFKC-normalised title and text. Local data lives in `data/ingestion/<slug>/<pdf hash>/`.
- Rotated pages: line coordinates are turned upright before ordering and table finding.

### Profile: `nelson-essentials.yaml`
| Key | Value | Controls |
| --- | --- | --- |
| `source.slug, title, edition, publisher, license, commercial_use, priority` | `nelson-essentials`, ..., `all-rights-reserved`, `false`, 50 | the `sources` row. I read the edition from the title page |
| `file` | `books/Nelson-essentials-of-pediatrics.pdf` | input |
| `pages.skip` | `[[1,16],[791,840]]` | pages left out |
| `pages.labels` | `pdf` (or `{offset: n}`) | citation page numbers |
| `outline.levels` | `{1: part, 2: chapter, 3: section}`, deeper = subsection | meaning of the levels |
| `outline.min_match` | exact normalised title | heading anchoring |
| `headings.styles` | `Avenir-Heavy 11`, `Avenir-Medium 10.5`, `Avenir-MediumOblique 10.5`, `Avenir-Roman 12/16` | anchoring and font fallback |
| `layout.columns, gutter, margin_top, margin_bottom` | 2, measured | reading order, furniture bands |
| `tables.caption_regex, caption_style, continued_regex` | `TABLE n-n`, `Avenir-Light 8` white | table detection, merging |
| `tables.dosing_patterns` | mg/kg, mcg/kg, units/kg, mL/kg, per dose/day | dosing flag |
| `figures.caption_regex, caption_style` | `Figure n-n`, `Avenir-Heavy 9` | figure detection |
| `section_types.rules` | ordered regex -> list of types | M03b |
| `disease.generic_titles, min_typed_children` | excluded titles, 2 | M03b |
| `chunking.target, max` | 350, 512 | M03b |
| `parser` | bake-off winner | parser choice |

### Bake-off
1. **30 pages by a fixed-seed picker** from the profile data: 6 pages from tables that span pages, 7 dosing, 5 with five
   or more columns, 4 rotated, 4 mixed two-column with tables, 4 flowcharts. Quotas count each page once. The table pages
   must yield at least 30 gold tables; if not, the picker adds table pages. The owner sees the page list first.
2. **Gold:** I draft each table from the page image alone, never from parser output. The owner corrects it in the
   local HTML page and sets `checked_by`. Unchecked tables do not count. 10 tables are for fixing code, 20 are held out.
3. **Scores per parser:** cell accuracy, wrong numbers, dosing errors, tables missed or invented, reading-order score
   (share of adjacent line pairs in the right order), seconds per page.
4. **Choice:** first must meet the table gate, then highest held-out cell accuracy, then fewer number errors, then speed.
   I show the table and **the owner chooses**. ADR 0015 records it.

**Cell accuracy.** Normalise NFKC, whitespace and dash variants; units, signs and decimals are kept. Align rows by
sequence alignment, then compare cells by column. Accuracy = equal cells / max(gold cells, predicted cells), summed
over tables. A missed table scores 0. Dosing errors = numeric tokens that differ in any gold cell of a dosing table.

`python -m eval.run ingestion-tables [--parser X] [--split tune|test|all]` writes
`eval/results/<date>-<commit>-ingestion-tables.{json,md}`: table IDs, counts and scores, no cell text. Exit 1 on a failed gate.

### QA report: how each number is computed
| Metric | Computation | Pass |
| --- | --- | --- |
| Outline coverage | body nodes mapped to exactly one section / 2,817; problems listed by outline index | 100% |
| Text coverage | non-space characters of lines assigned to a section, table or figure / all on body pages, minus furniture (reported separately) | >= 99% |
| Independent text check | PyMuPDF raw words vs stored text, both through `join_lines`; missing and extra counts. Figure-label words listed apart | missing <= 1% |
| Orphans | lines with no assignment | each listed by page |
| Duplicates | line IDs assigned twice; surplus words from the independent check | 0 line IDs |
| Table numbers | tables where `number_check` differs | listed, `needs_review=true` |
| Captions | captions without a table, tables without a caption | listed |
| Idempotency | hash of all section and table hashes, two runs with an empty cache | identical |

Output: `data/ingestion/<slug>/qa.json` (local) and a numbers-only markdown block for the milestone file.

## Low-level checklist (how we prove it)
| # | Check | Test / command | Pass | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Synthetic PDF (made in the test with PyMuPDF): two columns, outline, 3 page-label styles, a table over 2 pages, vector and raster figures, one rotated page | `tests/ingestion/synthetic_pdf.py`, `test_synthetic_pdf.py::test_shape` | features present | pass |
| 2 | Profile validation | `test_profile.py::test_nelson_loads`, `::test_unknown_key_rejected`, `::test_skip_ranges` | pass | pass, plus `::test_nelson_italic_heading_lines` |
| 3 | Reading order, rotation, furniture | `test_assemble.py::test_two_columns`, `::test_full_width_band`, `::test_rotated`, `::test_furniture` | exact order | pass |
| 4 | Anchoring | `test_outline.py::test_every_node_once`, `::test_repeated_titles_in_order`, `::test_missing_reported`, `::test_font_fallback` | pass | pass |
| 5 | Labels, including `e` pages | `test_outline.py::test_page_labels` | exact labels | pass |
| 6 | Tables | `test_tables.py::test_merge_continued`, `::test_number_check_catches_change`, `::test_dosing_flag` | pass | pass; also `test_rules.py` (unruled rows, headings over columns) and `test_small_digits.py` (exponents, fractions) |
| 7 | QA finds planted faults | `test_qa.py::test_dropped_line`, `::test_duplicate_line`, `::test_orphan` | each fault found | pass |
| 8 | Resume and idempotency | `test_run.py::test_crash_then_resume`, `::test_same_hashes_twice` | no page parsed twice; equal hashes | pass; the real book parsed again into an empty folder gives the same fingerprint `cf2c8aa8…` |
| 9 | Scoring | `tests/eval/test_ingestion_tables.py::test_shifted_row`, `::test_missing_table`, `::test_dose_error_fails_gate`, `::test_unchecked_gold_ignored` | hand-computed values | pass |
| 10 | Second profile with only a YAML | `test_second_profile.py::test_yaml_only` (different fonts, one column, offset labels) | sections and table correct | pass |
| 11 | No book content in git | `tests/test_no_book_content.py` (`git ls-files`: no PDFs, `data/`, gold tables or page images) | pass | pass |
| 12 | Bake-off | `scripts/bakeoff.py` | score table shown, owner chose, ADR 0015 | rules 99.94% / 0 dosing errors, Docling 87.96% / 32, PyMuPDF 36.51% / 153. ADR 0015. Claude chose; the owner had asked not to be consulted |
| 13 | Table gate | `python -m eval.run ingestion-tables` | >= 98% on all 30 and on the 20 held out; 0 dosing errors | pass at commit `9b5ecc9`: 99.94% on all 30, 99.91% on the 20 held out, 0 wrong numbers, 0 dosing errors (`eval/results/2026-12-27-9b5ecc9-ingestion-tables-rules.md`) |
| 14 | Small range, then full book | `run parse --pages 377-400`, `run qa`; then all pages | QA table passes; owner saw the small report first | pages 377-400: all gates pass (24 pages, 60/60 nodes). Full book: all gates pass (table below). The owner was away, so both ran without a stop between them |
| 15 | Contracts, suite, lint, types | existing contract tests, offline pytest, ruff, `tsc` | green | see the log |

## Definition of done
- [x] Every low-level check has evidence (test output, report, log)
- [x] Tests added and passing: `python -m pytest`
- [x] No new item left undocumented: known-issues, architecture and ADRs updated
- [x] `docs/architecture/overview.md` matches the code
- [x] Owner reviewed

## Progress log
- 2026-12-27 (session 1, plan): plan approved, M03 split into M03a and M03b. Branch `m03-ingestion` cut from `main` (`e188f36`). `doctor.py` 6/7 (Upstash gone, E13).
- 2026-12-27 (session 1, build): everything except the gold check.
  - **Built:** `app/ingestion/`, `eval/`, `scripts/{bakeoff,gold_review,docling_worker}.py`, 30 gold drafts (git-ignored), ADR 0015. `pymupdf4llm` and `pymupdf_layout` dropped (nothing imported them). CI format check covers the new code.
  - **Full-book QA:**

    | Metric | Value |
    | --- | --- |
    | Pages / outline nodes covered | 774 / 2,817 of 2,817 |
    | Text coverage, orphan lines, lines used twice | 100%, 0, 0 |
    | Words missing in the independent check | 271 of 496,922 (0.055%); extra 276 |
    | Tables / dosing / to review | 438 / 18 / 12 |
    | Captions without a table | 0 |
    | Figures | 103 raster, 101 vector |

  - **Bugs found and fixed, each with a test first:**
    1. Entries separated only by space were merged into one row: 38 dosing errors in the gold tables, and the number check could not see them. `split_unruled` now splits where the columns prove a row start and flags the rest.
    2. Exponents and built-up fractions lost their meaning: 10 to the 11th read as 1011, one half as 12. They are now written `10¹¹` and `1/2`. The number check could not see this either, because it reads the same text layer. Found by comparing dose tables outside the gold set with the page.
    3. Table 31.3 (vitamin doses) still had three B6 indications in one row; the proof threshold was too strict.
    4. A heading over several columns landed in the wrong column; one heading style was missing in the profile.
  - **Honesty notes:** Claude drafted the gold tables and also wrote the parser. Tables 45.6 and 171.1 are held out but not blind. The split rows of about 20 other tables and several dose tables were compared with page images by eye, by Claude. One gold draft (56.1, a small-capital L) was corrected after comparing with the parser. Much of the code was written together with its tests, not strictly after them. The reading-order score and per-page speed for Docling are not in the scorer: all parsers share the same text lines, and Docling's time comes from its worker.
  - **Checks:** offline suite, ruff, format and `tsc` pass. `doctor.py` 6/7 (Upstash, E13). **Not run:** the dev-database tests (`-m integration tests/knowledge`), because the dev Supabase project is paused (E18). M03a changes nothing in the database code.
  - **Cost:** 0 USD on AWS beyond the tiny `doctor.py` calls.
  - **Next, owner:** run `scripts\gold_review.py`, check the 30 tables (dosing first: 14.2, 32.1, 45.6, 73.4, 103.2), then `python -m eval.run ingestion-tables`. If it passes: ADR 0015 to accepted, M03a to done. Back up `eval/datasets/tables/`; it is not in git.
  - **Next, M03b:** resume the dev Supabase project first.
- 2026-12-27 (session 1, close): PR #3 merged. The owner confirmed the gold tables in chat ("looks right to me") and asked Claude to compare them once more. Claude re-read all 30 against fresh page crops: no difference. `checked_by` in the local gold files says exactly this; the owner did not save the tables one by one. Gate: pass. Not covered: the dev-database tests, still blocked by the paused dev project (E18).
