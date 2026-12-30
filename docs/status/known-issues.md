# Known issues

The single list of known bugs, risks and gaps in the code **as it is today**. Most were found by reading the code on 2026-12-22. Only open items are listed.

- When you fix an issue, delete its line here and mention its ID in the commit or milestone.
- When you find a new issue, add it here. Do not fix it on the side in an unrelated change.

The **Milestone** column says where each item gets fixed (see `docs/milestones/README.md`).

IDs: `S` = stability, `R` = RAG / knowledge, `P` = product and safety, `E` = engineering hygiene, `Q` = open question from the 2026 refactor.

## S: stability (crashes, hangs, timeouts)

| ID | Issue | Where | Effect | Milestone |
| --- | --- | --- | --- | --- |
| S13 | If `/pipeline/start` cannot queue the task, the patient and session rows stay with status `starting`. | `app/api/server.py` `start_pipeline` | The screen shows "running", then "taking longer than expected"; there is no Retry. | later |
| S14 | A task lost with its worker is only redelivered after the 30-minute visibility timeout. | `app/worker/celery_app.py` | The case looks stuck for up to 30 minutes, then continues. | later |
| S15 | Fixed in M06a (the old path is removed). Was: The diagnosis step (1C-ii) writes 13.5k to 14k output tokens, close to the 16,000 limit, and takes about 2 minutes. | `app/llm/prompts.py`, `app/config.py` | A longer case is cut off and fails with `llm_output_invalid`. It is also the largest part of the cost. | M06 |

## R: RAG and knowledge base

| ID | Issue | Effect | Milestone |
| --- | --- | --- | --- |
| R1 | 42 `ai_checked` disease cards are loaded in dev only; main has Nelson Essentials and no cards. | Retrieval v2 cannot run against main; nothing is approved for doctors yet. | M04 |
| R16 | `ai_checked` does not mean complete. A fresh validator found omissions in a card that had passed three checks (M04a). | A card can miss advice the sources give. Doctor sign-off stays required before real patients. | M04b |
| R17 | IMCI English pages 3-27 and 29-43 are typed in condensed form. All 40 were compared by eye with their images once and their numbers with the Bangla pages (M04a, by Claude, no second reader). Differences were numbers written as words and list numbering. | A typing slip without a number can still pass into a card. | Owner: compare dose pages with a printed booklet |
| R18 | No source in the pneumonia pack says what to do for penicillin allergy. | The card is silent on it. | M04b |
| R19 | BD IMCI page 17 gives IM gentamicin for children referred urgently; the typed section heading says "severe pneumonia" and misled two drafts. Its diazepam 0.5 mg/kg line and volume table (1 mg/kg at 5 kg) disagree. | Wrong scope on a card; a dose question for a doctor. | M04b |
| R20 | WHO Pocket Book parsing splits large first letters ("S evere") and cuts some sentences (printed p175). Pack matching now rejoins headings; the text itself is unchanged. | A pack or a claim can miss a sentence. | M04b |
| R21 | The source pack often misses pages (dose tables, referral charts) that do not name the disease; they are added by hand with `extra_pages`. | Omissions and extra review rounds. Check coverage before drafting. | M04b |
| R23 | WHO, Mollah, Dengue and IMCI have no parsed tables or figures, and the code check does not verify a citation's `table` or `figure` number against them. Such a citation is stored by page only. | A wrong table number on a card would not be caught. | Doctor sign-off |
| R24 | The pipeline's embedder makes one attempt, and the Bedrock quota for Titan V2 is very low on this account (about one or two requests a second). Offline jobs retry; a busy pipeline would fail at `rag_node`. | A case can fail on throttling. | before pilot |
| R25 | Dose and table recall is 0.779 for the product audience (gate 1.000, M05 report). Part is wording (strict match), part is cards that lack the dose, mostly status epilepticus, anticonvulsants and iron. | T1 is not reached. | M04b |
| R26 | Some cards lack symptoms doctors report (dengue: retro-orbital pain), and generic IMCI danger-sign claims can outrank disease features in the claim index. | A disease can miss the candidate list before the rerank. | M04b |
| R27 | Source conflicts and likely misprints reported while drafting the eval set, not verified: dengue frusemide dose, UTI co-trimoxazole, WHO meningitis CSF value, AGN sublingual nifedipine (Mollah p207), Mollah p249 phenobarbitone and midazolam maxima, cholera Plan C order (Mollah p107), iron elemental strength (IMCI against WHO p364), neonatal jaundice light wavelength, a Nelson "induced hyperthermia" misprint, giardiasis metronidazole dose, rickets card c50 (Nelson p670), newborn weight limits. | A card may repeat a wrong value. | Pediatrician review, M04b |
| R28 | The `tb-meningitis` card states the rifampicin maximum as printed by WHO, "600 mg/kg per day"; the unit looks wrong (Mollah prints 600 mg). The card sets `max_dose` to null and asks for confirmation. | A reader could take the printed unit at face value. | Pediatrician review, M04b |
| R29 | The reranker abstains for only 11 of 15 children whose disease is outside the knowledge base, wrongly abstains for 2 of 126 inside it, and a few replies per run cannot be read (hybrid order is used). It is not deterministic: recall@8 moves between 0.952 and 0.968 across runs, around the 0.95 gate. | A wrong or empty disease list; a gate result that changes between runs. | M06 |
| R30 | M06b: the whole diagnosis step is p50 43 s, p95 57 s. Finding the disease takes 5.5 s at p50 and 9 s at p95 (search plus LLM rerank). | Slow once M06 puts it before diagnosis. | M06 |
| R31 | The card index embedding was chosen while the reranker reads all 42 diseases, which hides search quality (Cohere beats Titan by 15 points in vector search alone). | The choice may be wrong once diseases outnumber the pool of 60. | M04b |
| R32 | M06b measured it: 7 of 8 outside test cases said "not in our sources"; the other was rated Low. A condition with no card can be ranked with full agreement: a synthetic leukaemia-like case gave thalassemia top in 5 of 5 samples, `none_fits` never set (M06a, one case). | Abstention cannot be relied on outside the 42 conditions. | M06b (measure), M04b (cards) |
| R33 | The verifier proves a claim exists and has a source, not that the finding matches it. The first cases show wrong links (for example puffy cheeks to oedema of both feet; in M07b a raised white count was listed against bronchiolitis, linked to a claim about blood gas). | A doctor may read a wrong link as evidence. | M06b (finding-to-claim labels) |
| R34 | Fixed in M06a, partly: a claim that states another age group (a prefix or an opening clause) is now removed before the prompt (`app/pipeline/diagnosis/ages.py`); danger signs written for under-fives stay for older children. Claims that mention an age mid-sentence still show. | Some other-age evidence can still appear. | M06b, M04b |
| R35 | Fixed in M07a (the review screen shows every vital). Was: it left out respiratory rate, although it was sent. | The doctor cannot check the value before starting. | M07 |
| R36 | Partly handled in M07b: a claim is quoted as "The card for X says: …", signs are Present / Absent / Not checked, known tests open a lab field, claims with a limit are marked, and rules or statistics are skipped. Claims that are still hard to answer, and limits not adjusted for age, are card wording. | A doctor may not know what to answer. | M04b (card wording) |
| R37 | Bangla-script cases do worse: top-1 20 of 28 on the test split against 24 of 24 in English. | A Bangla note gets a weaker list. | M08 |
| R38 | Treatment amounts sit inside diagnosis fields of two cards; the diagnosis step drops the whole claim, and two re-feeding danger signs go with it. | Those signs are not shown before the diagnosis. | M04b |
| R39 | After answers the model is sampled again, so the band and order can move for reasons other than the answers. In one browser case Moderate became High after mostly "no" and "cannot check". Not measured. | The band after a question round may not mean what it says. | M08 |
| R2 | Fixed in M06a (the old path is removed). Was: `rag_node` still asks by disease name only, with either retrieval. Patient findings reach retrieval only through `candidates_for`, which the pipeline does not call yet. There is no management intent. | Retrieval in the pipeline ignores the patient. | M06 |
| R14 | Flowchart steps are written by Claude in the session (M03b) and no doctor has checked them: 26 figures. Vision models on Bedrock misread arrows in 4 of 7 trial flowcharts. | The steps are stored with `needs_review` and are kept out of the search chunks, so search finds the figure but not its steps. | M04 (pediatrician checks) |
| R15 | About 4 in 100 section labels may be wrong (Claude's count on 100 random sections, M03b). | A card could take text from the wrong kind of section. Check the heading as well as `section_type`. | M04 |
| R4 | Fixed in M06a (the old path is removed). Was: With `RETRIEVAL_V2` off (the default): small chunks, top 15. | "Half retrieval": a section arrives cut off. | M06 (removed with `search.py`) |
| R5 | Fixed in M06a (the old path is removed). Was: With `RETRIEVAL_V2` off (the default): search has no disease filter and no rerank. | Noisy results (noise ratio 0.80, M05). | M06 |
| R6 | Fixed in M06a (the old path is removed). Was: The confidence loop trusts the LLM's self-reported score (0.90) and its `retry_recommended`. Nothing in code enforces `MAX_CRAG_ATTEMPTS`. | The loop is driven by an uncalibrated number. | M06 |
| R9 | Fixed in M06a (the old path is removed). Was: The no-source warning only fires when the search returns nothing. Once books are loaded it always returns something, relevant or not. | An irrelevant passage counts as evidence. | M05, M06 |
| R11 | 12 of 438 tables have rows whose start the layout does not prove (30.1, 38.4, 42.1, 51.5, 61.2, 116.1, 126.10, 150.2, 152.1, 170.2, 174.5, 200.1). They carry `needs_review`. 38.4 and 152.1 hold doses; both match their pages (M04a). | A value may sit in the wrong row. | M04 (look at the page) |
| R12 | A hyphen at a line break is dropped when the book also knows the joined word, or knows neither half. Table 73.2 has one compound joined this way. | A few compound words lose their hyphen; no number is affected. | later |
| R8 | Book text is copyrighted (Elsevier). | It cannot ship verbatim in a commercial product (rule: ADR 0008). | M04 |

## P: product and safety gaps vs. the V1 plan

| ID | Missing | Milestone |
| --- | --- | --- |
| P1 | Stage 2 (investigation plan, supportive management) does not exist. | after M08 |
| P2 | No deterministic dosing, interaction, red-flag or vitals engine. | after M08 |
| P3 | Only doctor login. No 4-role RBAC, care-team rules or break-the-glass. | after M08 |
| P4 | No FHIR resources, no Provenance/AuditEvent, no immutable audit log. | after M08 |
| P5 | No case lifecycle (EpisodeOfCare: active / follow-up due / lost to follow-up / closed). | after M08 |
| P6 | Fixed in M07b (ADR 0022): structured lab fields with units and age ranges, "not available", "awaiting report" (the case waits at 3b) and report-photo reading behind `LAB_PHOTO_ENABLED`. Was: 3b took only free text. | M07 |
| P7 | Fixed in M07a (one pediatric exam screen, "All normal" per system; the item list still needs the pediatrician). Was: the form was adult-oriented. | M07 |
| P8 | Fixed in M07a (ADR 0021): intake and exam go as data; the text is only kept as the record. A browser bug it hid is gone too: untouched heart sounds reached the diagnosis as present, "Not assessed". | M06, M07 |
| P9 | Fixed in M06b: a result is asked only as "if already done". Was: The missing-data step (3b) asks for tests *during* diagnosis verification. Ordering tests belongs to the Stage 2 investigation plan. | M06 |
| P10 | Patient data goes to cloud LLMs without de-identification (PDPO 2025 residency not addressed). | after M08 |

| P13 | Reference ranges are still incomplete: CRP, ESR, creatinine, neutrophil % and total bilirubin have no flag, and nothing covers 13 years and over for blood counts. Bands added after the AI review rest on pages that state no age (platelets, sodium, potassium, calcium), and the glucose limit does not know about severe malnutrition. Every band is provisional. | No flag, or a flag at the wrong limit. | pediatrician |
| P15 | Left open from the AI review (`docs/research/pediatric-ai-review-2026-12-30.md`): a compound claim can open one lab field and drop the rest; advice and facts can take question slots; only the top two conditions are asked; no tourniquet test, urine output or history of the present illness field; no lower respiratory limit under 5 years; Kernig is not marked unreliable in infants. | A doctor may miss what was not asked. | pediatrician, M04b |
| P14 | Lab-photo reading is for development only while P10 is open: a real report carries the child's name. Accuracy was measured on printed synthetic pages (23 of 23 values), not on phone photos of real report layouts. | Switching it on for real patients would send names to the model. | after M08 |

## Security

| ID | Issue | Effect | Milestone |
| --- | --- | --- | --- |
| P12 | The RLS policies on the 7 clinical tables are `FOR ALL` to the signed-in doctor. With their own token and the anon key, a doctor can insert, change or delete their rows through the Supabase REST API, including `hitl_logs` and `final_reports` (read from the policies and grants on 2026-12-24, not exercised). | The API and its HITL checks can be bypassed, and the decision trail is not tamper-proof. | before pilot (with P4) |

## E: engineering hygiene

| ID | Issue | Milestone |
| --- | --- | --- |
| E2 | No eslint/prettier config and no pre-commit. (ruff, pytest and CI exist since M00.) | later |
| E6 | `SystemicExaminationCoT` requires fields the LLM must invent (`integration_id`, `session_id`, `ai_model`, `created_at`). | M06 |
| E8 | The git remote URL had a GitHub token embedded in it. On 2026-12-22 the URL no longer contains one, but nobody has confirmed the old token was **revoked**. Do that on GitHub. | owner, now |
| E10 | The code from before M00 has 78 ruff violations (unsorted imports, unused imports, module-level imports not at top, bare `raise` in `except`, `B008` in FastAPI defaults, one-line `if`/`for` bodies). They are listed per file in `pyproject.toml` (`per-file-ignores`). New code is strict. When you touch a legacy file, fix its violations and shrink its entry; nothing there may grow. | as files are touched |
| E16 | `app/config.py` calls `load_dotenv(override=True)`, so a `.env` file overrides real environment variables. | A variable set by a platform or a test runner is silently replaced. | later |
| E14 | Fixed after the M06 code review for pipeline nodes (the terminal runner still prints). Was: Pipeline nodes `print()` patient text and raw LLM output to the worker log. | later |
| E17 | Fixed after the M06 code review (no pipeline node prints; the first M06b fix covered only `stage_1b`). Was: The nodes' `print()` of model text raises `UnicodeEncodeError` when the output is redirected on Windows (cp1252), which fails the run. Seen 2026-12-25 with gpt-oss. Workaround: `PYTHONUTF8=1`. Fix with E14 (use logging). | before pilot |
| E15 | The processing screen gets no stage updates for 1A–1C (`sessions.current_stage` is written only from `rag_node` on). | later |
| E19 | Handled in M07a, cause not proven: a malformed model reply (null text or token count) raised a raw `ValidationError` inside the client call, which the repair step did not catch (reproduced offline). It now gets one retry, then `llm_output_invalid`. The differential and rerank calls do not go through this wrapper. | A case may fail once; retry works for failed sessions. | M07 |
| E20 | `npm audit` in `frontend/` reports 7 vulnerabilities (1 critical: vite; 4 high: axios, react-router, follow-redirects and one more; 2 moderate), seen 2026-12-30. `npm audit fix` is offered for all; not run, it is outside M07. | Known holes in the dev server and two shipped libraries. | before pilot |
| E21 | The `.env` on the development machine cannot run the full app: the Upstash database is gone (E13), and `KNOWLEDGE_DB_URL` and `CARDS_BETA` are unset (the main database has no cards). `scripts/e2e_server.py` avoids both. | The diagnosis stops in the normal app. | owner |
| E22 | CLAUDE.md names Claude Sonnet 4.6 as the pipeline model, but `.env` sets `BEDROCK_MODEL_ID` to `openai.gpt-oss-120b-1:0`. The Bedrock account also has no access to Claude Haiku 5.5. | Docs and runtime disagree. | owner |
| E18 | The free Supabase plan allows 2 active projects, so the dev project is normally paused and `-m integration tests/knowledge` cannot connect. To use it, `cv-optimizer-dev` must be paused first. | owner |
| E13 | Still missing (2026-12-25): the Upstash database is gone. | owner, now |
| E9 | `docs/` used to be git-ignored, so worktree sessions could not see the docs. Fixed in `.gitignore` on 2026-12-22 (commit 5726c59); remove this row once pushed. | done, pending push |

## Q: open questions carried over from the 2026 refactor

The full text is in [`../archive/2026-refactor-questions.md`](../archive/2026-refactor-questions.md). Status was not re-verified on 2026-12-22.

| ID | Question | Likely status | Milestone |
| --- | --- | --- | --- |
| Q2 | `cohere` pip backtracking | Probably resolved by the `requirements.txt` freeze (commit ee44f96) | M00 |
