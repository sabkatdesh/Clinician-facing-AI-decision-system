# 0015: Books are parsed by our own layout rules on PyMuPDF

- **Status:** accepted (2026-12-27: the owner confirmed the gold tables and the gate passed)
- **Date:** 2026-12-27
- **Deciders:** Claude, on the owner's instruction to finish M03a without asking; confirmed by the owner in chat

## Context
Dosing tables must survive ingestion without a wrong number (ADR 0004, 0008). The M03a bake-off compared local parsers on 30 tables (31 pages) of Nelson Essentials. The plan had two candidates, PyMuPDF and Docling. PyMuPDF's own table finder did badly, so a third was added: our rules, which read the book's printed lines, fills and column positions through PyMuPDF.

| Parser | Cells right | Held-out cells right | Wrong numbers | Dosing errors | Missing tables | Seconds per page |
| --- | --- | --- | --- | --- | --- | --- |
| **rules** | 99.94% | 99.91% | 0 | 0 | 0 | 0.03 |
| Docling 2.159.2 | 87.96% | 88.99% | 76 | 32 | 0 | 6.0 (CPU) |
| PyMuPDF `find_tables` | 36.51% | 35.22% | 544 | 153 | 0 | 0.19 |

**Limits of these numbers**
- The gold tables are Claude's drafts from page images. The owner looked at them and confirmed in chat that they look right; Claude then compared all 30 with the page images again and found no difference. The owner did not save each table in the review page, so there is no per-table human record.
- `rules` was written for this book and tuned while looking at it; Docling and PyMuPDF ran as they are. The comparison answers "which one do we use for this book", not "which parser is better".
- Two held-out tables (45.6, 171.1) are not blind: their page images showed the unruled-row problem and the code was fixed for it.
- All 5 gold dosing tables are in the held-out split.

## Decision
Use the `rules` parser (`app/ingestion/parsers/rules.py`). The parser is a key in the book profile, so another book can use another one.

## Alternatives considered
- Docling: 32 dosing errors, about 200 times slower, and it needs its own environment with torch. It stays available for a book whose tables have no usable lines.
- PyMuPDF `find_tables`: merges or splits columns on this layout.
- Mistral OCR: not run. It was only to be added, after asking, if no local parser reached 98%.

## Consequences
- Parsing costs nothing, and the whole book takes about 10 seconds with 4 workers.
- A book with a different table design may need new rules, or `docling` in its profile. Score a sample of its tables before trusting it.
- Where the layout does not prove where a row starts, the table gets `needs_review` (12 of 438). M04 must not take a dose from such a table without looking at the page.
- The number check compares with the same text layer, so it cannot see a right number in the wrong row, or a digit whose meaning depends on its position. Only gold tables and the pediatrician's dose check (M04) can.
