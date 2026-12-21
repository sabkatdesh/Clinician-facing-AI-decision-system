# M03: Ingestion pipeline (Nelson Essentials first)

- **Status:** planned
- **Version / stage:** V1 · knowledge
- **Branch:** `m03-ingestion`
- **Depends on:** M02
- **Plan reference:** ADR 0003, 0008, 0010; `docs/architecture/target-architecture.md` § Ingestion; known-issues R1, R3, R4, R5

## Goal
`books/Nelson-essentials-of-pediatrics.pdf` (840 pages; a 2,853-entry outline, 7 levels) becomes a complete, faithful section tree in the knowledge store:
- tables kept whole as units;
- figures described in text (never copied);
- small-to-big chunks with contextual headers.

The pipeline is generic: adding a book means adding a profile YAML, not code.

## Out of scope
- Drafting disease cards (M04).
- Books other than Nelson Essentials, beyond proving that the profile mechanism works.

## High-level checklist (what must be true)
- [ ] `app/ingestion/` holds a parser interface, outline-driven sectioning, table and figure extraction, and chunking.
- [ ] `app/ingestion/book_profiles/nelson-essentials.yaml` defines: skip ranges (front matter, index), page offset, heading levels, section-type rules, source ID.
- [ ] **Parser bake-off** on 30 hand-picked hard pages (tables, flowcharts, multi-column). Candidates:
  - `pymupdf4llm` (baseline, already installed)
  - Docling or MinerU
  - Mistral OCR (hosted)
  - PaddleOCR-VL (GPU notebook)

  The winner is recorded in a new ADR.
- [ ] Figures are captioned by a vision-capable Azure model into text (algorithm → decision steps); the image itself is not stored for the product.
- [ ] Every section has a `section_type` (definition / clinical features / diagnosis / investigation / management / dosing table / complications / …) and, where clear, a `disease_id` candidate.
- [ ] Ingestion is idempotent: content hashes are stable across re-runs.
- [ ] `chapters.py` (hard-coded chapter list) is no longer needed by the new path.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks:
  - The outline may skip some sub-headings. Detect them from font size as a fallback.
  - Table spans across pages.

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | Outline coverage: every outline node → one section | QA script report | |
| 2 | Text coverage ≥ 99% of non-skipped page text assigned to a section | QA script (character accounting) | |
| 3 | Table accuracy ≥ 98% cell-level on 30 hand-checked tables | `python -m eval.run ingestion-tables` | |
| 4 | No orphan or duplicated text | QA script | |
| 5 | Idempotent | run twice → identical hashes | |
| 6 | Bake-off table with scores per parser | report in this file | |
| 7 | Second profile smoke: a tiny public PDF ingests with only a YAML | unit test | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] Ingestion QA report pasted below; parser ADR written
- [ ] Owner reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
