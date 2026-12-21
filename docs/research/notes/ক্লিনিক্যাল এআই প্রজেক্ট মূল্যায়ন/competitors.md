# Competitive Landscape: AI Clinical Decision Support / Diagnosis Support for Clinicians (as of Dec 2026)

Research date: 2026-12-21. Many 2026 figures come from company press releases or estimates from aggregators such as Sacra. Each is marked where it matters. Several primary pages (BusinessWire, Fierce Healthcare) returned HTTP 403 to direct fetch, so some numbers rely on search-result summaries of those pages.

## Q1. What do the major Western competitors actually do, and which do DDx / workup / management / longitudinal follow-up?

### Takeaway
The market has split into three funded layers. (1) Evidence/reference Q&A that answers questions with citations: OpenEvidence, UpToDate Expert AI, ClinicalKey AI, DoxGPT/Pathway. This layer is huge and mostly free to clinicians or bundled into enterprise licences. (2) Ambient documentation: Abridge, Microsoft Dragon Copilot, Ambience, Suki, OpenEvidence Visits, Glass. These are now adding decision support. (3) EHR-native AI: Epic Art and Cosmos. Products that generate a DDx plus an assessment and plan exist (Glass Health, Isabel, DxGPT, Regard). None I found offers a staged inpatient workflow that goes exam recommendation, then provisional Dx, then plan, then predicted follow-up compared with the actual follow-up, then final Dx, with human-in-the-loop sign-off at each stage.

### Cited Findings

**OpenEvidence (evidence Q&A; the category leader)**
- Funding history: $75M Series A from Sequoia at a $1B valuation (Feb 2025); $210M at a $3.5B valuation (Jul/Aug 2025); $200M at $6.1B led by GV (Oct 2025); $250M Series D at $12B co-led by Thrive and DST (Jan 2026) — [SiliconANGLE](https://siliconangle.com/2026/01/21/healthcare-ai-startup-openevidence-raises-250m-12b-valuation/); [HealthcareITToday](https://www.healthcareittoday.com/2025/08/04/openevidence-the-fastest-growing-application-for-physicians-in-history-announces-210-million-round-at-3-5-billion-valuation/); [eWeek](https://www.eweek.com/news/openevidence-250m-series-d-healthcare-ai/)
- Later rounds: a reported $15B valuation after another $250M (Sept 2026), and reported talks of $200M at $20B (Jul 2026). Neither is confirmed by a primary source — [Sacra](https://sacra.com/c/openevidence/); [AI Magazine](https://aimagazine.com/news/openevidence-doctors-ai-search-engine-valued-at-us-15bn); [Dealroom](https://dealroom.co/news/139883-openevidence-eyes-200m-raise-at-20b-valuation-up-from-12b/)
- Usage claimed by the company (Jan 2026): used daily by more than 40% of US physicians, across more than 10,000 hospitals. About 20M clinical consultations per month in Jan 2026, up from about 3M per month a year earlier. 1M consultations in a single day on 10 Mar 2026 — [BusinessWire release via search](https://www.businesswire.com/news/home/20260121029132/en); [Fierce Healthcare](https://www.fiercehealthcare.com/ai-and-machine-learning/openevidence-clinches-250m-series-d-rapidly-growing-its-reach-doctors)
- Becker's reported 271M queries from 952,000 clinicians over 2.5 years. Sacra reports more than 1.12M verified US clinicians by Sept 2026 — [Becker's](https://www.beckershospitalreview.com/healthcare-information-technology/ai/openevidence-drew-271m-queries-from-952000-clinicians-in-2-5-years/); [Sacra](https://sacra.com/c/openevidence/)
- Critics say the daily-use methodology is unpublished and the 40% figure cannot be verified — [iatroX analysis](https://www.iatrox.com/blog/openevidence-daily-active-users-adoption-numbers); [DataDrivenMed assessment](https://datadrivenmed.github.io/OpenEvidence)
- Revenue: estimated $150M annualized at end of 2025 and about $300M annualized by Jul 2026. These are Sacra estimates. The business model is ad-supported and free to verified clinicians — [Sacra](https://sacra.com/research/openevidence)
- Products beyond search: DeepConsult, a research agent that is free to verified US clinicians (mid-2025). Visits, an ambient scribe launched Aug 2025 (company claims 37M minutes processed). Coding Intelligence for ICD-10/E&M/CPT (Mar 2026). An AI dialer — [HIT Consultant](https://hitconsultant.net/2025/07/16/openevidence-secures-210m-launches-free-ai-agent-for-clinicians/); [Sacra](https://sacra.com/research/openevidence); [Fierce](https://www.fiercehealthcare.com/ai-and-machine-learning/openevidence-releases-ai-integrated-dialer-feature-expand-its-reach)
- OpenEvidence sued Pathway Medical in Feb 2025, alleging misconduct, and Pathway moved to dismiss. This shows how aggressively the incumbent defends its position — [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/doximity-acquires-pathway-medical-63m-bolster-ai-tools-doctors)

**Doximity GPT + Pathway Medical**
- Doximity acquired Pathway (Montreal) for $63M: $26M cash plus up to $37M in equity. The deal closed 29 Jul 2025 and was announced 7 Aug 2025. Pathway's corpus and model are now inside DoxGPT, which is free to verified US physicians, NPs, PAs and medical students. Doximity says Pathway scored 96% on a USMLE benchmark (self-reported) — [Doximity IR](https://investors.doximity.com/news/news-details/2025/Doximity-Acquires-Pathway-a-Leader-in-AI-Clinical-Reference/default.aspx); [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/doximity-acquires-pathway-medical-63m-bolster-ai-tools-doctors)

**UpToDate Expert AI (Wolters Kluwer)**
- Launched 24 Sep 2025 and grounded only in UpToDate's expert-authored content, backed by about 7,600 expert authors. It rolled out to Enterprise customers from Q4 2025 — [Wolters Kluwer](https://wolterskluwer.com/en/news/uptodate-expert-ai-genai-clinical-decision-support); [Fierce Healthcare](https://fiercehealthcare.com/ai-and-machine-learning/wolters-kluwer-rolls-out-gen-ai-version-uptodate-clinical-decision-support)
- Lexidrug was added in Nov 2025. UpToDate Pro Plus (Oct 2025) targets residents, students and group practices — [Wolters Kluwer Nov 2025](https://www.wolterskluwer.com/da-dk/news/wolters-kluwer-adds-uptodate-lexidrug-to-genai-powered-clinical-decision-support-uptodate-expert-ai); [WK HLTH 2025](https://www.wolterskluwer.com/en/news/uptodate-expert-ai-workflow-hlth-2025)
- Aug 2026: about 2,500 US hospitals and health systems, more than 90% of US Enterprise customers, have chosen Expert AI (company claim). An UpToDate–Epic workflow collaboration was announced Sept 2026 — [Wolters Kluwer Aug 2026](https://www.wolterskluwer.com/en/news/health-system-adoption-uptodate-expert-ai-reaching-2500-us-hospitals-health-systems); [WK Sept 2026](https://www.wolterskluwer.com/en/expert-insights/uptodate-and-epic-collaborating-to-streamline-workflows-help-transform-patient-care)

**Elsevier ClinicalKey AI**
- Used at more than 1,200 hospital sites worldwide (Nov 2026), up from more than 300 hospitals cited in Feb 2026. Elsevier acquired WellSheet (EHR data aggregation) in Jun 2026. At HLTH 2026 it announced that ClinicalKey AI can read a patient's full EHR context. "Ask AI" in ClinicalKey reaches more than 1,500 US hospital sites. ClinicalKey Nursing AI launched Sept 2026. All figures are company-reported — [Fierce Healthcare HLTH 2026](https://www.fiercehealthcare.com/health-tech/hlth-2026-elsevier-upgrades-clinicalkey-ai-full-patient-ehr-context); [Elsevier](https://www.elsevier.com/about/press-releases/elsevier-makes-new-ask-ai-feature-in-clinicalkey-available-to-more-than-1-500-hospital-sites-in-the-us); [Elsevier Nursing AI](https://www.elsevier.com/about/press-releases/elsevier-launches-clinicalkey-nursing-ai-a-new-evidenced-based-clinical-ai-solution-built-specifically-for-nurses)
- Relevance: Elsevier owns textbook content of the same kind the user is RAG-ing (its catalogue includes Davidson's, Nelson and Goldman-Cecil). It is now combining that content with patient EHR context, which is directly adjacent to the user's design.

**Glass Health (closest product-level analogue: DDx + A&P)**
- Funding: $1.5M pre-seed from Breyer (2022), YC W23, and a $5M seed led by Initialized (Sept 2023). Total raised is about $6.6M–7M. I found no 2025–2026 round — [Glass blog](https://blog.glass.health/glass-health-raises-5m-for-ai-powered-clinical-decision-support-platform); [TechCrunch 2023](https://techcrunch.com/2023/09/08/glass-health-is-building-an-ai-for-suggesting-medical-diagnoses/); [CB Insights](https://www.cbinsights.com/company/glass-health)
- Product: generates differential diagnoses and draft assessment and plans from patient summaries. Content was created by about 20 physicians (Glass AI 2.0) — [YC](https://www.ycombinator.com/companies/glass-health)
- 2026 product (vendor pages): "Ambient CDS", an ambient scribe that produces H&P, progress notes and discharge summaries. Integrates with Epic, athenahealth, eClinicalWorks and Elation via SMART on FHIR. The Max tier with EHR integration costs about $200 per month per a third-party review — [Glass ambient CDS](https://glass.health/ambient-cds); [Glass integrations](https://glass.health/integrations); [Glass SMART on FHIR guide](https://glass.health/resources/clinical-ai-api-ehr-integration); [Plaud review](https://www.plaud.ai/blogs/articles/glass-health-review)

**Isabel Healthcare**
- An ML-based DDx engine with about 25 years of clinical use. "Isabel DDx Companion with LLM" (ChatGPT integration) launched Oct 2025, and its outputs remain anchored to the validated Isabel engine — [Isabel blog](https://info.isabelhealthcare.com/blog/introducing-isabel-ddx-companion-with-llm-for-clinicians); [iatroX UK guide](https://www.iatrox.com/blog/ai-differential-diagnosis-tools-uk-clinician-guide-2026)

**DxGPT (Foundation 29, Spain)**
- A GPT-4-based DDx tool focused on rare and paediatric disease, piloted in Madrid's public health service (SERMAS). The vendor now describes the professional version as an EU Class IIa medical device. The Jan 2026 guide called it non-device decision support, so its regulatory status has shifted — [iatroX 2025 review](https://www.iatrox.com/blog/ai-tools-for-doctors-uk-2025-comparison-review); [iatroX 2026 guide](https://www.iatrox.com/blog/ai-differential-diagnosis-tools-uk-clinician-guide-2026)

**Ada Health / Infermedica**
- Both are mainly symptom checkers and triage engines. Infermedica sells mostly through B2B APIs to health systems and insurers, not to individual clinicians. A vendor-sponsored survey of 155 physicians (Jul 2025) rated Ada strong on accuracy and auditability and Infermedica on explainability. This is low-rigour evidence — [AccessNewswire](https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/clinicians-benchmark-real-world-ai-performance-in-clinical-workflows-1050134); [iatroX](https://www.iatrox.com/blog/ai-tools-for-doctors-uk-2025-comparison-review)

**Regard (inpatient diagnosis surfacing; closest to the user's "inpatient" angle)**
- Founded 2017. Raised a $61M Series B (Jul 2024) after a $15.3M Series A. It analyzes EHR data to surface undiagnosed conditions, and that capability is commercially tied to new billing and coding opportunities for hospitals — [TechCrunch](https://techcrunch.com/?p=2807408); [dot.la](https://dot.la/regard-ai-2657599161.html)

**Navina (outpatient / value-based care copilot)**
- Raised a $55M Series C led by Goldman Sachs Alternatives (Mar 2025), for about $100M total. Its outpatient AI copilot gives pre-visit patient summaries and risk-gap closure — [Navina](https://www.navina.ai/news/navina-secures-55m-series-c-funding-led-by-growth-equity-at-goldman-sachs-alternatives); [Fierce](https://www.fiercehealthcare.com/ai-and-machine-learning/navina-reels-55m-series-c-led-goldman-sachs)

**Abridge (ambient scribe moving into decision support)**
- $300M Series E led by a16z at a $5.3B valuation (Jun 2025). Sacra reports a $316M extension (Apr 2026) at the same price. ARR is estimated at about $100M–117M and total raised at about $758M–778M. Becker's framed the valuation as "note-taking was just the start" — [Becker's](https://www.beckershospitalreview.com/healthcare-information-technology/with-a-5-3b-valuation-abridge-sends-a-message-note-taking-was-just-the-start/); [Sacra](https://sacra.com/c/abridge/)
- A Jun 2026 strategic investment led by Eli Lilly is reported by a single aggregator only — [Multiples.vc](https://multiples.vc/private-comps/abridge)

**Microsoft Dragon Copilot (Nuance DAX + Dragon Medical One)**
- Launched 3 Mar 2025 as a unified voice and ambient assistant for documentation, information retrieval and task automation. It was extended to nurses and partners in Oct 2025. Named customers include Intermountain and Cooper University Health Care (Epic-integrated) — [Microsoft](https://news.microsoft.com/source/2025/03/03/microsoft-dragon-copilot-provides-the-healthcare-industrys-first-unified-voice-ai-assistant-that-enables-clinicians-to-streamline-clinical-documentation-surface-information-and-automate-task/); [Microsoft Oct 2025](https://news.microsoft.com/source/2025/10/16/microsoft-extends-ai-advancements-in-dragon-copilot-to-nurses-and-partners-to-enhance-patient-care/); [Cooper story](https://www.microsoft.com/en/customers/story/25565-cooper-university-health-care-microsoft-dragon-copilot)
- Microsoft AI's MAI-DxO, a research system, is the closest research analogue to "AI decides which exam or test to do next". SDBench converts 304 NEJM CPC cases into sequential encounters where a gatekeeper reveals findings only when asked. With o3, MAI-DxO reached 80–85.5% accuracy versus about 20% for generalist physicians, at about 20% lower test cost. A later Science publication reportedly gives 83.2% versus 22.3% for physicians. That figure comes from a secondary source. A real-world evaluation with BIDMC was planned, not completed — [arXiv 2506.22405](https://arxiv.org/abs/2506.22405v1); [Microsoft AI](https://microsoft.ai/news/the-path-to-medical-superintelligence/)

**Epic (EHR-native; biggest structural threat in the US)**
- Art is Epic's clinician-facing AI. At UGM 2026, Epic showed Art telling clinicians how common or uncommon a diagnosis is among Cosmos lookalike patients, and showed Cosmos outcome comparisons for similar patients on different treatments. A "diagnosis checker" that suggests next steps from symptoms, history and outcomes was previewed at HIMSS 2026, and its availability is unconfirmed. Epic is also building an agent platform called "Factory" — [Becker's](https://www.beckershospitalreview.com/healthcare-information-technology/ehrs/judy-faulkner-unveils-healthcare-intelligence/); [Fierce HIMSS26](https://www.fiercehealthcare.com/ai-and-machine-learning/himss26-epic-expands-ai-roadmap-previews-factory-build-and-orchestrate-ai); [Fierce UGM](https://fiercehealthcare.com/health-tech/epic-expands-ai-ambitions-agent-platform-cosmos-powered-predictions-and-deeper-workflow)
- Cosmos covers more than 1,760 hospitals and about 300M patients. That figure is from 2025 and may be dated — [Fierce 2025](https://www.fiercehealthcare.com/health-tech/epic-unveils-major-ai-features-ai-charting-microsoft-cosmos-ai-risk-prediction-and-rcm)

**Hippocratic AI (not direct: patient-facing non-diagnostic agents)**
- $141M Series B at $1.64B (Jan 2025). $126M Series C at $3.5B led by Avenir (Nov 2025). Total raised about $404M, and reported revenue about $78M. It builds patient-facing agents for nursing-type tasks such as follow-up calls and education, not physician diagnosis — [BusinessWire](https://www.businesswire.com/news/home/20251103432446/en/Hippocratic-AI-Raises-%2524126-Million-in-Series-C-at-%25243.5-Billion-Valuation-Led-by-Avenir-Growth-to-Expand-Clinically-Safe-Generative-AI-Agents-Across-Healthcare); [Fierce](https://www.fiercehealthcare.com/ai-and-machine-learning/hippocratic-ai-banks-141m-series-b-hits-unicorn-status-it-rolls-out-ai)

**Google AMIE (research; closest to longitudinal management)**
- AMIE for disease management, published in Nature (2026): a randomized, blinded virtual OSCE across 100 multi-visit scenarios against 20–21 PCPs. The study design explicitly tests remembering earlier visits and adapting the plan as results change. AMIE matched PCPs overall and beat them on plan precision and guideline alignment. A management-reasoning agent cross-references hundreds of pages of guidelines, which is a RAG analogue. It was simulated only, with no patient-outcome data — [Google Research blog](https://research.google/blog/from-diagnosis-to-treatment-advancing-amie-for-longitudinal-disease-management/); [Google blog (Nature)](https://blog.google/innovation-and-ai/models-and-research/google-research/amie-for-disease-management-in-nature/); [News-Medical](https://www.news-medical.net/news/20260621/Googlee28099s-AMIE-beats-doctors-on-key-simulated-disease-management-tasks.aspx)

**Overlap matrix (inference, from the findings above)**

| Product | DDx + confidence | Exam/test recommendation | Mgmt plan | Longitudinal follow-up | Inpatient staged workflow | HITL per stage | Price to clinician |
|---|---|---|---|---|---|---|---|
| OpenEvidence | via Q&A | via Q&A | via Q&A | no | no | n/a | free (ads) |
| UpToDate Expert AI | via Q&A | via Q&A | yes (content) | no | no | n/a | enterprise licence |
| ClinicalKey AI | via Q&A + EHR context | via Q&A | yes | partial (EHR context) | no | n/a | enterprise |
| DoxGPT/Pathway | via Q&A | via Q&A | via Q&A | no | no | n/a | free |
| Glass Health | yes | partial | yes (A&P draft) | progress notes via scribe | no | clinician edits | ~$200/mo tier |
| Isabel / DxGPT | yes (DDx) | limited | no | no | no | n/a | subscription / free |
| Regard | surfaces dx in EHR | no | partial | inpatient | inpatient, not staged | clinician accepts | enterprise |
| Epic Art/Cosmos | lookalike dx frequency | "diagnosis checker" preview | outcome comparisons | Cosmos predictions | EHR-native | yes | bundled |
| MAI-DxO (research) | yes | yes (sequential) | no | no | no | no | not a product |
| AMIE (research) | yes | yes | yes | yes (multi-visit) | no (outpatient sim) | no | not a product |

### Inferences
- Reference Q&A for US clinicians is effectively closed to a solo builder. OpenEvidence gives its product away free with ad revenue and has $12B+ valuations. UpToDate and Elsevier sit in 2,500 and 1,200+ hospitals respectively and own the textbook and guideline content.
- The user's RAG-over-textbooks design is the same idea as ClinicalKey AI and UpToDate Expert AI, but those companies own the licences. Using Cecil, Davidson and Nelson commercially would need licences from Elsevier, which is a direct competitor. This is a serious commercial and legal risk for any product, as opposed to a research paper.
- The differentiated parts of the user's design are the workflow structure and the follow-up prediction loop, not the RAG layer: staged inpatient flow, AI-recommended systemic exams, per-stage HITL with captured override rationale, and predicted versus actual next-day SOAP.

### Gaps
- I did not research Ambience, Suki, K Health or Viz.ai individually within the call budget. From unverified background knowledge only: Ambience and Suki are ambient scribes; K Health is a consumer/primary-care AI plus virtual care company; Viz.ai is an FDA-cleared imaging-triage company for stroke and similar conditions. Their current funding and adoption need verification.
- Total customer count for Dragon Copilot was not found.
- No 2025–2026 funding was found for Glass Health or Regard. Glass may be bootstrapping on revenue, or the round was not found.
- Direct fetches of primary pages (BusinessWire, Fierce) returned 403, so some numbers are from search summaries.

## Q2. Does any product implement a staged, stage-by-stage inpatient workflow with HITL per stage and follow-up outcome prediction?

### Takeaway
I found no commercial product that implements the full staged inpatient loop with per-stage sign-off and next-day prediction compared against actual findings. The nearest pieces are scattered. MAI-DxO does sequential test selection (research). AMIE does multi-visit management adaptation (research, simulated). Epic Cosmos offers lookalike-outcome predictions inside the EHR. Academic work forecasts structured next-timepoint trajectories (EHR2Path, DT-GPT, Foresight 2), but I found none that generates next-day SOAP findings and scores them against the real note.

### Cited Findings
- MAI-DxO and SDBench: sequential diagnosis, where the model chooses which question or test to request next, scored on accuracy and test cost — [arXiv](https://arxiv.org/abs/2506.22405v1)
- AMIE: multi-visit scenarios that test memory of earlier visits and plan adaptation as results change. Simulated only — [Google Research](https://research.google/blog/from-diagnosis-to-treatment-advancing-amie-for-longitudinal-disease-management/)
- EHR2Path predicts the next time point's labs, procedures and state transitions, and applies the model iteratively to simulate patient pathways — [arXiv 2506.04831](https://arxiv.org/pdf/2506.04831)
- DT-GPT: LLM "digital twin" forecasting, including next-24h ICU forecasting — [PMC12488890](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12488890/)
- Foresight 2: LLM next-biomedical-concept prediction on MIMIC-III timelines — [arXiv 2412.10848](https://arxiv.org/pdf/2412.10848)
- Forecasting from textual time series (timestamped findings extracted from notes); no single model dominates — [arXiv 2504.10340](https://arxiv.org/pdf/2504.10340v5)
- Training LLMs to predict clinical events (2026 preprint) — [arXiv 2605.12817](https://arxiv.org/pdf/2605.12817)
- Epic Cosmos shows how similar patients fared on different treatments, inside Art — [Becker's](https://www.beckershospitalreview.com/healthcare-information-technology/ehrs/judy-faulkner-unveils-healthcare-intelligence/)

### Inferences
- "Predict tomorrow's SOAP, then compare with actual" is a novel framing as an evaluation and calibration loop. It works as a built-in, continuous, prospective benchmark of the model's understanding of the clinical course, and as an early-warning signal when actual findings diverge from predicted ones. That makes it a publishable research contribution, especially if paired with MIMIC-IV notes for retrospective validation.
- The novelty is mostly in the framing and evaluation. The underlying trajectory-forecasting task has active prior art (EHR2Path, DT-GPT, Foresight), which any paper must cite and benchmark against.
- Capturing override rationale at each HITL stage creates a proprietary dataset of clinician-AI disagreement with reasons. Incumbent Q&A tools do not structurally collect this, and it is a defensible data asset.

### Gaps
- I did not exhaustively search clinical NLP venues (ACL/EMNLP clinical tracks, ML4H, JAMIA) for "next progress note generation". There may be a direct precedent I missed.
- No prospective real-world deployments of sequential-diagnosis agents were found. MAI-DxO's BIDMC study was announced, not reported.

## Q3. South Asia / LMIC competitors for clinician-facing CDS

### Takeaway
In Bangladesh and South Asia, AI for clinicians is mostly imaging AI (Qure.ai, CARPL), documentation (Eka Care, O-Health), ICU tele-care (Cloudphysician), or community-health-worker decision support (CMED's iGP). I found no funded Bangladeshi product offering hospital-physician diagnostic CDS with a staged inpatient workflow. The Bangladeshi health-tech players (Praava, DocTime, CMED) are care-delivery, telemedicine or CHW companies, not clinician-CDS software vendors.

### Cited Findings
- CMED Health's "Intelligent GP" model gives community health workers AI decision support with point-of-care devices for screening, risk assessment and referral — [MIT Solve](https://solve.mit.edu/solutions/86959)
- Praava Health blends telemedicine with physical clinics and diagnostics. DocTime offers video consultations with payments — [MIT Solve Praava](https://solve.mit.edu/solutions/11245); [Daily Sun](https://www.daily-sun.com/dailysun-15th-anniversary/835414/from-apps-to-ai-robots-bangladesh-embraces-a-health-tech-boom)
- Bangladesh's digital health market is estimated at $605M (2025) and projected at $849M (2029). The country has about 9.9 doctors per 10,000 people (as reported) — [Daily Sun](https://www.daily-sun.com/dailysun-15th-anniversary/835414/from-apps-to-ai-robots-bangladesh-embraces-a-health-tech-boom)
- AmarDoctor, an academic Bengali voice app for triage and CDS, was evaluated on 185 physician-made vignettes. The paper notes most digital health tools support only English or European languages — [arXiv 2510.24724](https://arxiv.org/html/2510.24724)
- An unverified LinkedIn post by a Bangladeshi physician describes a Dhaka test in which none of 24 AI systems matched doctors' decisions on diabetes visits, and argues that AI is unregulated locally — [LinkedIn](https://bd.linkedin.com/in/dr-ishtique-zahid/recent-activity/articles/)
- India: Qure.ai (imaging; stroke workflow cut turnaround by 85% in Punjab), Cloudphysician (ICU, $10.5M Series A led by Peak XV), CARPL.ai (radiology marketplace, $10M led by IFC), Eka Care (GenAI records and CDS cues), O-Health (ambient notes and assessments, backed by Apollo's Sangita Reddy), Jivi (Andrew Ng's AI Fund) — [Entrepreneur India](https://india.entrepreneur.com/?p=3457); [Entrepreneur (Cloudphysician)](https://india.entrepreneur.com/?p=10283); [Entrepreneur (CARPL)](https://india.entrepreneur.com/business-news/carpl-ai-raises-usd-10-mn-led-by-ifc); [YourStory (Eka)](https://yourstory.com/2025/11/healthtech-startup-eka-care-ai-standardise-medical-records-doctor-patient); [Dealroom (O-Health)](https://dealroom.co/news/169033-apollos-sangita-reddy-backs-o-healths-edge-ai-for-doctors/); [Inc42 (Jivi)](https://inc42.com/buzz/andrew-ngs-ai-fund-marks-maiden-india-bet-with-ai-healthcare-startup-jivi)

### Inferences
- The white space is real in Bangladesh and similar LMICs. Hospitals are understaffed, and global Q&A tools are US-centric: OpenEvidence and DoxGPT are free only to verified US clinicians, and UpToDate and ClinicalKey are expensive enterprise licences. Local disease patterns (dengue, enteric fever, TB, snakebite, malnutrition in paediatrics) and local guidelines (DGHS/BMDC national protocols, WHO) are underserved. Bengali-language and low-bandwidth needs are also unmet.
- Willingness to pay in Bangladeshi hospitals is low. A realistic path is B2B contracts with private hospital chains, donor-funded or government pilots, or research partnerships, rather than SaaS sold to individual doctors.
- In LMICs, the stronger near-term wedge may be structured inpatient documentation plus a guided workflow (FHIR-based EHR-lite), with CDS layered on top. Many hospitals lack EHRs, so "integrate with Epic" is not the bottleneck there; "be the EHR workflow" is.

### Gaps
- Not verified: Wadhwani AI's current clinician-facing products (its known work, from background, is TB/ASHA tools), Praktice.ai, mPower, Maya, and Sheba.xyz's current AI offerings. I found no sources within budget.
- Qure.ai's 2025–2026 funding was not found.
- I found no info on Bangladesh's regulatory pathway for software as a medical device (DGDA). This needs separate research.

## Q4. Commercial lessons and failures (IBM Watson for Oncology, Babylon Health)

### Takeaway
Both failures came from hype outrunning validation and from a mismatch with real clinical workflows. Watson's recommendations were not grounded in local practice, and Babylon scaled before demonstrating safety. The lesson for the user is to validate prospectively in a narrow niche, keep clinicians in control, and avoid overclaiming accuracy.

### Cited Findings
- STAT (2018) reported that Watson for Oncology did not live up to expectations, and IBM sold Watson Health assets in 2021 — [STAT](https://www.statnews.com/2021/03/10/ibm-watson-health-sale-lessons/)
- IEEE Spectrum attributes Watson Health's failure to a mismatch between how machines learn and how doctors work, and to overpromising — [IEEE Spectrum](https://spectrum.ieee.org/amp/how-ibm-watson-overpromised-and-underdelivered-on-ai-health-care-2650278241)
- Babylon grew too fast without enough regard for patient safety or responsible AI development, and used NHS legitimacy and media presence to keep raising funding rounds — [The Week](https://theweek.com/health/babylon-health-the-failed-ai-wonder-app-that-dazzled-politicians); [MedCity News](https://medcitynews.com/2023/09/babylon-healthcare-ai-uk/); [ERP Today](https://erp.today/the-fall-of-babylon-lessons-for-ai-in-the-nhs/)
- The Watson collapse was described as a structural failure spanning technical, training, marketing and clinical-alignment problems (commentary) — [healthcare.digital](https://www.healthcare.digital/single-post/the-collapse-of-ibm-watson-health-a-post-mortem-on-technological-prematurity-governance-failure-a)

### Inferences
- Watson's core problem was content built at one institution (MSK) and generalized poorly. That maps directly onto the user's risk of grounding in Western textbooks (Cecil, Davidson, Nelson) and deploying in Bangladesh, where local epidemiology, drug availability and guidelines differ.
- Babylon's lesson for the user is not to market diagnostic accuracy numbers from vignette benchmarks as clinical performance. The user's mandatory HITL and override-rationale capture is the right safety posture and should be the headline, not "AI diagnoses".
- The incumbents' 2025–2026 success (OpenEvidence, UpToDate Expert AI) came from grounding in trusted content, citations, and positioning as support rather than replacement. This validates the user's corrective-RAG plus HITL approach, but it also means that approach alone is not differentiating.

### Gaps
- I did not open the full STAT or IEEE articles, so specific figures (Watson spend, Babylon peak valuation and bankruptcy date) are not cited here and need verification. From unverified background: Babylon went public via SPAC in 2021 at about $4.2B and collapsed into administration in Aug 2023.
