# M03: Ingestion pipeline (Nelson Essentials first)

- **Status:** done (2026-12-27)
- **Version / stage:** V1 · knowledge
- **Split (owner, 2026-12-27):** [M03a](M03a-parsing.md) parsing, section tree, tables, QA · [M03b](M03b-knowledge-load.md) figures, typing, chunks, load

This file holds what both parts share. The checklists and progress logs are in the two files.

## Goal
`books/Nelson-essentials-of-pediatrics.pdf` becomes a complete, faithful section tree in the knowledge store: tables kept
whole, figures described in text (never copied), small-to-big chunks with contextual headers. Adding a book means adding
a profile YAML, not code.

## Measured facts (2026-12-27)
| Fact | Number | Consequence |
| --- | --- | --- |
| Pages | 840: front 1-16, body 17-790, index 791-840 | skip ranges in the profile |
| Outline | 2,853 entries; body 2,817 (L1 26, L2 254, L3 1,209, L4 1,017, L5 223, L6 87, L7 1) | outline is the section tree |
| Outline position | target x is 0 for all 2,537 L3+ entries | it cannot tell the column; anchor on heading text instead |
| Heading text match (L3+) | 2,303 unique, 230 several, 4 none | several: resolve by outline order; none: font fallback, then report |
| Page labels | offset 16, then 19, then 22; six pages like `364.e1` | use PDF page labels, never one fixed offset |
| Tables | 438 distinct, 456 captions, 14 span pages (20 "continued") | merge by table number |
| Figures | 198 distinct on 173 pages; 85 of those pages have no raster image | vector ones are probably flowcharts/charts |
| Layout | 783 two-column pages, 14 with rotated text | column-aware order; rotate coordinates |
| Text layer | 16 pages under 50 characters, no broken characters; no scanned body page seen | no OCR needed; QA lists these pages |
| Baseline speed | `find_tables` 0.2-0.4 s/page on 12 table pages | full book in minutes |
| `pymupdf4llm==2.0` | installed distribution has no code; import fails | baseline is PyMuPDF itself; drop the pin |
| LLM in `.env` | `openai.gpt-oss-120b-1:0`, not Sonnet | vision needs its own setting |
| AWS budget this month | 16.22 of 22 USD used, **5.78 left** | hard cap below |

Doctor: 6/7 PASS; `upstash_redis` FAIL (E13, not needed here).

## Decisions (owner, 2026-12-27)
| Topic | Decision |
| --- | --- |
| Split | **M03a** bake-off, section tree, tables, QA. **M03b** figures, typing, chunks, embeddings, load |
| Bake-off | PyMuPDF (baseline) and Docling, both local, 0 USD. Neither reaches 98%: stop and ask before adding Mistral |
| Gold tables | Claude drafts from page images in the session, owner checks. Content is git-ignored |
| Table gate | >= 98% cells **and** 0 wrong numbers in dosing cells; number check on every table in the book |
| Figures | changed after the trial (owner, 2026-12-27): Claude writes notes in the session, no Bedrock call; text only, no image stored. See [M03b](M03b-knowledge-load.md) |
| `section_type` | YAML rules, then gpt-oss-120b on heading paths only |
| Disease candidate | text column on `sections`; M04 maps it to `disease_id` |
| Chunks | target 350 tokens, max 512, never across a section |
| AWS cap | **2.50 USD** for M03a + M03b, enforced in code |

## Cost
| Item | Basis | USD |
| --- | --- | --- |
| Bake-off, gold, tables | local | 0 |
| ~85 vector figures, Sonnet 4.6 (3.30 / 16.50 per 1M) | ~1,800 in, 400 out each | 1.07 |
| ~113 other figures, Nova 2 Lite (0.33 / 2.75 per 1M) | same | 0.19 |
| Heading labels, gpt-oss (0.15 / 0.60 per 1M) | ~1,200 headings | < 0.05 |
| Titan V2 (0.02 per 1M) | ~1.3M tokens; vectors reused for main | 0.03-0.05 |
| One e2e run, gpt-oss | M02 measured ~0.015 | 0.02 |
| Retries, one prompt revision | allowance | ~0.35 |
| **Total** | | **~1.70** |

Prices are from the AWS price list; token counts are my estimates until a 5-figure trial replaces them. At the full cap
3.28 USD of this month's budget remains; at the estimate, about 4.08.

## Out of scope
Cards and disease registry (M04); retrieval quality, parent expansion, rerank (M05); other real books; the graph.
**Unchanged:** API routes, Celery task names, LangGraph node names, `PipelineState`, clinical tables. The only schema
change is migration 0002, additive, in `knowledge`. `chapters.py` is not used by the new path; M05 deletes it.
