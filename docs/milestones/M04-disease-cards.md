# M04: Disease registry + card pipeline (first 10 diseases)

- **Status:** planned
- **Version / stage:** V1 · knowledge
- **Branch:** `m04-disease-cards`
- **Depends on:** M03b
- **Plan reference:** ADR 0003, 0008; plan V1 § Knowledge base; `docs/architecture/target-architecture.md` § Cards

## Goal
Ten pediatrician-approved disease cards. Each card is:
- schema-validated;
- built from several sources;
- cited field by field to real sections;
- free of copied text.

The pipeline then scales to 50.

## Out of scope
- Using the cards in the diagnosis flow (M06).
- Diseases beyond the first 10.

## High-level checklist (what must be true)
- [ ] The pediatrician picks 10 common BD pediatric diseases. Each is seeded in `diseases` with an ICD-11 code and synonyms.
- [ ] Source registry entries, with license and commercial-use flag, for:
  - Nelson Essentials
  - WHO Pocket Book of Hospital Care for Children (NC license, so permission is needed before commercial use)
  - the Bangladesh national IMCI guideline
- [ ] A card schema (Pydantic + exported JSON Schema) with these fields:
  - definition
  - diagnostic criteria
  - clinical features
  - required systemic exams
  - investigations
  - differentials
  - first-line / escalation management
  - weight-based dose entries (structured, for the dosing engine later)
  - red flags
  - complications
  - follow-up
- [ ] The LLM drafts each field from the relevant sections and cites `section_id`s.
- [ ] Multi-source merge with source priority: BD guideline > WHO > textbook. Conflicts are flagged.
- [ ] Overlap check against source text (ADR 0008). Above the threshold, the field is redrafted.
- [ ] Review workflow: the pediatrician reviews each field and signs off. The sign-off is stored in `card_reviews` with a version.
- [ ] The serving rule: only signed, current card versions are returned.

## Design (filled in during plan mode, before coding)
- Approach:
- Files to change:
- Data / schema changes:
- Decisions taken (link ADRs):
- Risks: pediatrician time is the bottleneck. Keep the review UI fast (accept / edit / reject per field).

## Low-level checklist (how we prove it)
| # | Check | How (command / test / manual step) | Evidence |
| --- | --- | --- | --- |
| 1 | All 10 cards validate against the schema | unit test | |
| 2 | 100% of fields have at least one citation | QA script | |
| 3 | Every citation resolves and supports its claim | NLI / LLM-judge pass + pediatrician spot check of 20% | |
| 4 | Overlap below the threshold for every field | overlap report | |
| 5 | Unsigned card is never served | unit test on the serving query | |
| 6 | Conflicts listed and resolved by the pediatrician | conflict report | |

## Definition of done
- [ ] Every low-level check has evidence (test output, screenshot, log)
- [ ] Tests added and passing: `python -m pytest`
- [ ] No new item left undocumented: known-issues, architecture and ADRs updated
- [ ] 10 signed cards; zero uncited fields
- [ ] Owner and pediatrician reviewed

## Progress log
- 2026-12-22: milestone defined (high-level plan).
