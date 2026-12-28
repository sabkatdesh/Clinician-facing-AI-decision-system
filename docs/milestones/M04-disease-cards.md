# M04: Disease cards (120 diseases)

- **Status:** in progress
- **Split (owner, 2026-12-28):** [M04a](M04a-card-foundations.md) sources, format, checks, 2 pilot cards · [M04b](M04b-card-batches.md) the other 118 cards

This file holds what both parts share. The checklists and progress logs are in the two files.

## Goal
120 pediatric disease cards: schema-validated, built from several sources, cited claim by claim, in our own words, and
machine-checked so that a doctor can sign them later without redoing them.

## Out of scope
- Using the cards in the diagnosis flow (M06).
- Retrieval quality and eval (M05).
- Any claim that the cards are clinically correct: `ai_checked` is a machine check.

## Context
M03 loaded one book (Nelson). Doctors will see disease cards, not book text (ADR 0003, 0008), and there are none yet. The owner has
no pediatrician time for the beta, wants 100-120 diseases, more sources, and two agents working in parallel. Outcome: 120 cited,
machine-checked cards that a doctor can sign later without redoing them.

## Owner decisions (2026-12-28)
| Topic | Decision |
| --- | --- |
| Size | 120 diseases: 2 pilots, then batches of 10. M05 starts after all 120 |
| Review | `card-validator` agent replaces the pediatrician **for the beta only**; result is `ai_checked`, never `signed` |
| Doses | shown in full, nothing hidden. Label: "Made with AI, taken from the cited books" plus the status |
| Sources | Nelson, Mollah, WHO Pocket Book 2013, BD IMCI 2019, BD Dengue 2025. Owner states all books are bought and lawful |
| Priority | BD guideline (10) > WHO (20) > Mollah (40) > Nelson (50). Lower number wins; both positions stay on the card |

Unchanged: the LLM never calculates a dose (ADR 0004); no uncited claim; no copied sentence; no `.env` values; no book text in git.

## Design

### 1. New sources (`app/ingestion/`)
Measured: Dengue has 221 outline entries. WHO has none, but numbered headings (`4.2.1`) and a printed contents list. Mollah has 3
entries, but consistent heading fonts. IMCI is page images.

- `profile.py`: `Outline.source: Literal["pdf", "headings", "contents"] = "pdf"`, `Outline.heading_levels: list[HeadingLevel]` (style -> level).
  Not part of `parse_hash`, so Nelson's saved pages stay valid.
- `outline.py`: `read_outline()` keeps its signature and picks the source:
  - `nodes_from_headings(flows, profile) -> list[Node]` (Mollah)
  - `nodes_from_contents(pdf, profile) -> list[Node]` (WHO; level = dots in the number)
- `transcript.py` (IMCI): `read_transcript(folder, profile) -> Book`, one section per chart page. I write the English pages from the
  images into `data/ingestion/bd-imci-2019/transcript/*.yaml`, then read the Bangla pages separately.
  `compare_numbers(en, bn) -> list[Mismatch]` must be empty or explained. The English copy lacks pages 44-51 (forms, growth charts); not needed for cards.
- Four profiles in `book_profiles/`: `mollah`, `who-pocket-book`, `bd-dengue-2025`, `bd-imci-2019`. Offsets: Mollah 12, WHO 24, Dengue 0.
- Heading labels: rules first, the rest by me in the session (`labels/*.yaml`). No Bedrock model call (owner rule).
- Reused as is: `assemble`, `chunker`, `embed`, `loader`, `KnowledgeStore.load_document`.
- **Known limit:** many tables in these books have no "Table 1.2" caption, so rows may arrive as loose text. Therefore a dose is always
  read from the **page itself** (the agents open the PDF page), not only from parsed text.

### 2. Card format (`app/cards/schema.py`, Pydantic v2, `extra="forbid"`)
```python
class Cite:      source: str; section_key: str; page: str; table: str | None; figure: str | None
class Claim:     id: str; text: str; cites: list[Cite]            # at least 1
class Dose:      id; drug; indication; route; printed: str        # the amount exactly as printed
                 amount_min: Decimal | None; amount_max: Decimal | None; unit: str | None
                 per: Literal["kg/dose","kg/day","dose","day","m2/day"] | None
                 frequency; duration; max_dose; limits            # str | None, None = not in sources
                 cites: list[Cite]
class Field:     status: Literal["covered","not_in_sources"]; claims: list[Claim]   # covered <=> claims not empty
class Conflict:  topic: str; positions: list[Claim]; preferred: str                 # at least 2; preferred = by priority
class Card:      disease: str; format_version: "1"; status: Literal["draft","ai_checked"]
                 definition, diagnostic_criteria, clinical_features, required_exams, investigations, differentials,
                 first_line_management, escalation, red_flags, contraindications, complications, follow_up: Field
                 doses: list[Dose]; conflicts: list[Conflict]; doctor_questions: list[str]
```
JSON Schema exported to `docs/architecture/card.schema.json`. Structured: doses, conflicts, citations. Everything else is short claims.
Red flags on a card are cited text; the alerting engine stays separate (ADR 0004).

### 3. Files and modules (`app/cards/`)
| File | Main functions |
| --- | --- |
| `diseases.yaml` | 120 rows: slug, name, name_bn, synonyms, group, batch, icd11_code |
| `registry.py` | `load_registry(path) -> list[Disease]` |
| `pack.py` | `select_sections(disease, books) -> list[Pick]`, `write_pack(disease, picks, folder) -> Path` |
| `checks.py` | `check_schema`, `check_citations(card, books)`, `check_numbers(card, page_text)`, `longest_shared_run(text, source) -> int`, `check_overlap`, `check_conflicts`, `run_all(card) -> CheckReport` |
| `progress.py` | `next_step(states) -> list[Job]`, `record(slug, event)`; state in `data/cards/progress.json` |
| `render.py` | `to_markdown(card) -> str`, with label, sources and pages |
| `run.py` | commands `registry`, `pack`, `check`, `status`, `show`, `report`, `load` |

- **Section choice (R15):** match name and synonyms against section paths, `disease_candidate` and text; never `section_type` alone.
  The pack also lists every heading that mentions the disease but was left out, so the validator can object.
- **Unchecked material:** steps of the 26 flowcharts (R14) are left out of packs. A table with `needs_review` (R11) is marked; the agents must read
  the page. I compare the 2 dose tables (38.4, 152.1) with the page in M04a, the other 10 when a card uses them.
- **Copy rule:** 10 or more consecutive shared words with a cited page = redraft. Threshold checked on the pilots, then fixed.
- **ICD-11:** I propose codes; each is checked against WHO's published ICD-11 list. A code that is not found stays empty. I ask before downloading the list.
- Names in Bangla: proposed by me, owner corrects.

### 4. How the two agents run
```text
pack -> card-drafter -> code checks -> card-validator -> all ok? -> ai_checked
              ^               |               |
              +---- problems (at most 2 rounds), then "needs owner"
```
- The main session is the dispatcher. When card N is drafted, card N goes to checks and validator while the drafter starts N+1.
  One drafter and one validator at a time in the pilots; up to 2 + 2 later if usage allows.
- Code checks come before the validator, so tokens are not spent on a broken card.
- The validator has no Write tool; the main session saves its report. Each card is its own file, so a stop loses at most the card in work.
- Any new chat continues with `python -m app.cards.run status`.
- `.claude/agents/*.md` (already written) get the final format; `.gitignore` gets `!.claude/agents/`.

### 5. Storage and serving
Cards and packs are written to `data/cards/<slug>/` (git-ignored); the database is the record. Sections are cited by key and
resolved to `section_id` at load, so drafting does not wait for the database.

Migration `0003_cards.{up,down}.sql` (0001 and 0002 untouched, no new table, so RLS and no-anon grants stay as they are):
| Table | Change |
| --- | --- |
| `diseases` | + `slug` unique, `name_bn`, `disease_group`, `batch` |
| `cards` | status also allows `ai_checked`; + `format_version`, `content_hash`; one `ai_checked` per disease |
| `card_citations` | + `claim_id`, `kb_table_id`, `figure_id`, `page_label`; unique key includes them |
| `card_reviews` | + `reviewer_kind` (`ai`, `doctor`), `report jsonb`; decision also allows `checked`; an `ai` row can never be `approved` or carry `signed_at` |
| trigger | `cards.status = 'signed'` needs a `doctor` review `approved` for that exact version |

Status flow: `draft -> ai_checked -> in_review -> signed -> retired`. A changed card is a new version; a checked or signed version is never edited.
Down: drops these columns, trigger and constraints; it stops if `ai_checked` rows exist.

`app/knowledge/store.py` (the only SQL): `upsert_diseases`, `save_card(card, report) -> UUID`, `sign_card(card_id, reviewer, notes)`,
`served_card(disease_slug, beta: bool = False) -> dict | None`.
- `served_card` returns signed cards only. With `beta=True` it may also return `ai_checked`, always with the label.
- `CARDS_BETA` (default off, in `env.md`) is the only switch. The doctor-facing flow does not use cards until M06.

**Unchanged:** API routes, Celery task names, LangGraph node names, `PipelineState`, clinical tables.

### 6. The 120 diseases (checked against the books: 146 candidates measured, 26 dropped)
| Group | Diseases |
| --- | --- |
| Newborn (14) | sepsis, asphyxia/HIE, preterm/LBW, RDS, transient tachypnea, meconium aspiration, jaundice, hypoglycemia, seizures, NEC, congenital hypothyroidism, tetanus, vitamin K deficiency bleeding, congenital syphilis |
| Respiratory (13) | **pneumonia**, bronchiolitis, asthma, croup, epiglottitis, pertussis, tuberculosis, effusion/empyema, pneumothorax, foreign body, pharyngitis/tonsillitis, otitis media, sinusitis |
| GI, liver (18) | **acute gastroenteritis**, dysentery, persistent diarrhea, cholera, GERD, constipation, intussusception, pyloric stenosis, appendicitis, Hirschsprung, viral hepatitis, acute liver failure, biliary atresia, chronic liver disease, Wilson, helminths, amebiasis/giardiasis, pancreatitis |
| Infection (24) | dengue, typhoid, bacterial meningitis, encephalitis, malaria, kala-azar, measles, rubella, mumps, varicella, diphtheria, tetanus, polio/AFP, TB meningitis, HIV, sepsis/septic shock, chikungunya, rabies, septic arthritis, osteomyelitis, cellulitis/abscess, impetigo, scabies, tinea/candidiasis |
| Nutrition (4) | severe acute malnutrition (with moderate), iron deficiency anemia, vitamin A deficiency, rickets |
| Blood, cancer (8) | thalassemia, aplastic anemia, hemolytic anemia/G6PD, ITP, hemophilia, acute leukemia, lymphoma, Wilms tumor |
| Kidney (6) | nephrotic syndrome, acute glomerulonephritis, UTI, acute kidney injury, chronic kidney disease, HUS |
| Heart (10) | rheumatic fever, rheumatic heart disease, heart failure, VSD, ASD, PDA, Fallot, endocarditis, myocarditis, Kawasaki |
| Neuro (10) | febrile seizure, epilepsy, status epilepticus, cerebral palsy, Guillain-Barre, hydrocephalus, migraine/headache, autism, Down syndrome, muscular dystrophy |
| Endocrine, immune, emergency (13) | diabetes/DKA, short stature, JIA, SLE, IgA vasculitis, anaphylaxis, atopic dermatitis, urticaria, organophosphate poisoning, kerosene poisoning, snake bite, drowning, burns |

**Batch 1 after the pilots:** dengue, typhoid, neonatal sepsis, bacterial meningitis, bronchiolitis, asthma, UTI, severe acute malnutrition, malaria, measles.
Measuring was by word search, so a thin disease shows only when its pack is made; then I report it and offer a replacement.

## Verification at the end
Run at the same time: offline `pytest` (split in two), `ruff check`, `tsc`, `doctor.py`. Then dev integration tests, one synthetic `trace_smoke.py` run,
and `/milestone-verify 04`. `upstash_redis` is expected to fail (E13).

## Cost
Bedrock: drafting and checking 0 USD. Titan embeddings for the new sources about 0.01-0.05 USD, one trace run about 0.02 USD: **I ask before either.**
Claude usage: the toy test took about 89,000 tokens per agent, so 120 cards is over 20 million; measured properly in the pilots.

## Risks
- Drafter and validator are the same model and can share a mistake. Hence code checks, planted errors, and doctor sign-off before real patients.
- IMCI comes from a third-party scan, compared with no official copy. The owner compares the dose pages with a printed booklet when possible.
- WHO is from 2013 and Nelson from 2019. The validator lists outdated-looking advice as a question for a doctor.
- `ai_checked` is a machine check. No claim that the cards are clinically correct is made from it.
