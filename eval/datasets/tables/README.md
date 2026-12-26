# Gold tables for ingestion (M03a)

30 tables from 31 PDF pages, picked by `scripts/bakeoff.py pick` with a fixed seed. `manifest.yaml` lists table numbers,
pages and the split (10 tune, 20 test). **The tables themselves are book content: git-ignored, on the owner's computer
only.** Keep a private backup of this folder.

| Field | Meaning |
| --- | --- |
| `rows` | cell text, header rows first |
| `is_dosing` | the table tells how much to give |
| `drafted_from` | always `page images`: the draft was never made from parser output |
| `checked_by` | who compared it with the page. Empty means it does not count |

Check them with `.venv\Scripts\python.exe scripts\gold_review.py`. Start with the red (dose) tables.

## How a table is written down
- Read it as a person would: one row for each entry, even where the publisher left out the line between two entries.
- Paragraphs inside a cell are joined with a space. A word split at a line end is written whole.
- Text that covers several columns or rows goes to the first one. The others stay empty.
- On a continued table, the repeated header is left out. A repeated group heading ("... cont'd") stays.
- Footnote marks stay in the cell. The notes below the table are not part of it.
- Kinds of dashes, spaces and superscripts do not matter to the score. Letter case, signs, units and decimals do.
