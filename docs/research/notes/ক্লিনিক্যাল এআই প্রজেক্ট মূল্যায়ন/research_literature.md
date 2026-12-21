# Academic state of the art: LLM clinical diagnosis and decision support (as of Dec 2026), and where a paper on the user's system could be novel

Scope note: 16 tool calls total. Items marked "(not re-verified this session)" come from the researcher's prior knowledge with a known URL. They were not re-fetched, so check them before citing in a paper.

## Q1. Headline results: AMIE, MAI-DxO/SDBench, Med-PaLM 2, frontier models on NEJM CPCs, physician+LLM RCTs

### Takeaway
On hard cases, frontier LLMs working alone now match or beat physicians at differential diagnosis: AMIE, o1 and MAI-DxO all show this. The more consistent finding is that giving a physician an LLM does not reliably carry that accuracy through to the physician's own diagnoses (Goh 2024). Management gains are modest (Goh 2025). The field has moved on from "can the LLM diagnose?" to two questions: how do humans and AI work together, and does it hold up in real workflows?

### Cited Findings
- **AMIE DDx (McDuff et al., Nature, 9 Apr 2025, vol 642 pp 451–457).** Reader study on NEJM CPC-style cases. AMIE alone reached 59.1% top-10 accuracy, against 33.6% for unassisted clinicians (P=0.04). Clinicians assisted by AMIE reached 51.7%, against 36.1% unassisted and 44.4% with search only. — [PubMed 40205049](https://pubmed.ncbi.nlm.nih.gov/40205049/)
- **AMIE conversational (Tu et al., Nature 2025, pp 442–450).** Randomized, double-blind OSCE-style study: 149 scenarios from Canada, the UK and India, with 20 PCPs as comparators. Specialists rated AMIE higher on 28 of 32 axes and patient actors on 24 of 26. These were simulated text consultations, not real care. — [Nature/IDEAS record](https://ideas.repec.org/a/nat/nature/v642y2025i8067d10.1038_s41586-025-08866-7.html); [Google Research](https://research.google/pubs/towards-conversational-diagnostic-ai/)
- **AMIE disease management (Palepu et al., arXiv 2503.06074, Mar 2025; a Nature peer-review file with DOI 10.1038/s41586-026-10764-5 suggests a 2026 Nature publication).** Covers 100 multi-visit scenarios aligned to NICE and BMJ Best Practice. The comparator was 20 PCPs per the blog and 21 per the extended abstract. AMIE was non-inferior on management reasoning and better on precision of treatments and investigations and on guideline grounding. It uses a dual-agent design: a dialogue agent plus a management-reasoning (Mx) agent that does long-context in-context retrieval over guidelines, rather than classic RAG. — [Google Research blog](https://research.google/blog/from-diagnosis-to-treatment-advancing-amie-for-longitudinal-disease-management/); [arXiv](https://arxiv.org/abs/2503.06074?context=cs); [Nature ESM](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41586-026-10764-5/MediaObjects/41586_2026_10764_MOESM3_ESM.pdf)
- **AMIE prospective real-world feasibility (arXiv 2603.08448, Mar 2026).** Single-arm study with 100 real urgent-care patients and AMIE taking the pre-visit history. Chart review at 8 weeks found the final diagnosis in AMIE's DDx in 90% of cases, and in the top 3 in 75%. PCPs scored better on practicality and cost-effectiveness of management. — [arXiv 2603.08448](https://arxiv.org/html/2603.08448v2)
- **MAI-DxO / SDBench (Nori et al., Microsoft AI, arXiv 2506.22405, Jun 2025).** 304 NEJM CPC cases turned into interactive sequential encounters: the agent asks questions and orders tests, and each test has a cost. Off-the-shelf o3 scored 78.6% at $7,850 per case. MAI-DxO, an orchestrator of "virtual physician panel" roles, scored 79.9% at $2,397, or 85.5% at $7,184. Physicians (median 12 years' experience, no colleagues or internet) scored 20% at $2,963. Figures vary across arXiv versions. — [arXiv 2506.22405](https://arxiv.org/html/2506.22405v1); [Microsoft Research](https://www.microsoft.com/en-us/research/?p=1147771)
- **Later DxO follow-up.** Expanded to 629 cases and powered by GPT-5. It reported a better accuracy-cost frontier than participating physicians. Its numbers are not directly comparable to the original. — [EurekAlert](https://www.eurekalert.org/news-releases/1148310)
- **Critique of SDBench physician baseline.** The 20% physician accuracy reflects artificial constraints: no consultation and no references. Several sources note this, and the companion search summary also flags that figures depend on the version. — [Towards Data Science explainer](https://towardsdatascience.com/microsofts-revolutionary-diagnostic-medical-ai-explained/)
- **o1-preview clinical reasoning (Brodeur, Manrai, Rodman et al.; arXiv 2412.10849; later reported in Science).** On NEJM CPCs, o1-preview included the exact or very close diagnosis in 88.6% of cases, against 72.9% for GPT-4. On 76 real Boston ED cases at triage, o1 scored 67.1% against 55.3% and 50.0% for two attendings. The gap was widest when the least information was available. There was no improvement on probabilistic reasoning or triage DDx. — [arXiv 2412.10849](https://arxiv.org/abs/2412.10849v1); [Harvard Magazine](https://www.harvardmagazine.com/ai/ai-outperforms-doctors-diagnosis-harvard-study)
- **Goh et al., JAMA Netw Open 2024, "LLM Influence on Diagnostic Reasoning" RCT.** Single-blind, 50 physicians (26 attendings, 24 residents). Median diagnostic reasoning score was 76% with GPT-4 vs 74% with conventional resources (difference 2 pp, 95% CI −4 to 8, P=.60). **GPT-4 alone scored a median 92%**, 16 pp above the conventional group (P=.03). The authors conclude that human-computer interaction needs work. — [PMC11519755](https://pmc.ncbi.nlm.nih.gov/articles/PMC11519755/)
- **Goh et al., Nature Medicine, Feb 2025, management reasoning RCT.** 92 physicians on 5 expert-developed vignettes. GPT-4-assisted physicians scored 40.5% vs 33.4% with conventional resources (P=0.001). Assisted physicians were no different from GPT-4 alone (−0.9%, 95% CI −9.0 to 7.2). Assisted physicians spent 119.3 s more per case. — [Nature Med PDF](https://www.erichorvitz.com/GPT-4-management_reasoning_Nature_Med.pdf); [medRxiv](https://medrxiv.org/content/10.1101/2024.08.05.24311485v1.full.pdf+html); [Stanford news](https://med.stanford.edu/news/all-news/2025/02/physician-decision-chatbot.html)
- **Med-PaLM 2 (Singhal et al., Nature Medicine, Jan 2025).** 86.5% on MedQA. Physicians preferred its long-form answers on 8 of 9 axes. This is exam QA, not workflow evaluation (not re-verified this session). — [Nature Medicine](https://www.nature.com/articles/s41591-024-03423-7)

### Inferences
- Raw diagnostic accuracy on vignettes or CPCs, with a generic or open model, is no longer a publishable contribution by itself. AMIE, o1/o3, GPT-5 and MAI-DxO set a very high bar, and Azure-hosted GPT-OSS or Llama will likely trail them on CPC-type cases.
- The user's staged design (intake → exam recommendation → provisional DDx → management → follow-up) resembles SDBench's sequential information gathering combined with AMIE's longitudinal management. What separates it is that a doctor sits in the loop at each stage, with mandatory override rationale. Neither AMIE nor MAI-DxO evaluates this.
- The Goh results raise a direct research question the user's system could answer: does a structured, staged, HITL workflow close the gap between "LLM alone" and "physician with LLM"? A paper framed around that question is more defensible than one framed around accuracy.

### Gaps
- Full NEJM AI / Nature 2026 versions of AMIE management and the 629-case DxO follow-up were not read; their exact numbers are unverified.
- No peer-reviewed GPT-5 or o3 NEJM CPC accuracy paper was retrieved beyond the DxO follow-up.

## Q2. 2025–2026 RCTs and real-world deployments of LLM CDS

### Takeaway
Real-world evidence is thin but growing. The flagship study is Penda Health/OpenAI in Kenya: a quality-improvement study, not an RCT, with 16% fewer diagnostic errors. An evidence map finds that RCTs show smaller, more variable benefits than non-randomized studies. Automation-bias RCTs are appearing.

### Cited Findings
- **Penda Health "AI Consult" (Korom et al., OpenAI + Penda Health, arXiv 2507.16947, Jul 2025).** 39,849 visits across 15 Nairobi primary-care clinics, comparing clinicians with and without access. It is described as a quality-improvement study, not formally an RCT. Diagnostic errors fell 16% and treatment errors 13%, both rated by independent physicians. The tool works as a "safety net" that activates only when needed. Benefit depended on workflow-aligned implementation and active deployment. — [arXiv 2507.16947](https://arxiv.org/abs/2507.16947); [UCSF CoDEx summary](https://codex.ucsf.edu/news/editors-pick-ai-based-clinical-support-real-world)
- **Multi-country physician RCT (medRxiv, Dec 2025).** Identical prospective RCTs in Indonesia, Kenya and the Netherlands testing whether LLM access improves clinical reasoning. Results were not retrieved. — [medRxiv](https://www.medrxiv.org/content/10.64898/2025.12.17.25342338.full.pdf)
- **Nephrology vignette RCT (Kidney International Reports, 2026).** LLM support improved diagnostic accuracy. Only 1 of 69 initially correct answers flipped to incorrect after a wrong AI suggestion. — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2468024926029050)
- **Automation-bias nudge RCT (medRxiv, Jun 2026).** 72 physicians. A transparency-based behavioral nudge improved diagnostic reasoning by 7.6 pp over control. — [medRxiv](https://www.medrxiv.org/content/10.64898/2026.06.01.26354596v1.full)
- **Ophthalmology complementary human-AI reasoning (arXiv 2510.22414).** — [arXiv](https://arxiv.org/pdf/2510.22414)
- **Systematic evidence map (npj Digital Medicine, 2026).** Diagnostic accuracy in RCTs of LLM interventions was "notably lower and more variable" than in non-randomized studies, so non-randomized evaluations likely overestimate benefit. — [npj Digit Med](https://www.nature.com/articles/s41746-026-02837-6)

### Inferences
- Penda Health is the closest analogue to the user's ambition: an LMIC primary-care clinician-facing CDS. It shows that a prospective deployment with independent physician error rating counts as publishable top-tier evidence even without a formal RCT. A Bangladesh replication, staged and RAG-grounded, would be a natural, credible framing.
- Reviewers will expect bias controls: a comparison arm, blinded raters, and pre-registration.

### Gaps
- Results of the Indonesia, Kenya and Netherlands RCT were not found.
- No 2026 multi-site, peer-reviewed RCT reporting patient outcomes (not just error rates) was found.

## Q3. Medical RAG: MedRAG/MIRAGE, i-MedRAG, Self-BioRAG, CRAG, GraphRAG; textbooks vs guidelines; does RAG improve diagnosis or safety?

### Takeaway
RAG reliably helps smaller and open models on medical QA, by up to 18% relative. **Textbooks are the weakest corpus outside exam-style questions; PubMed and guidelines generalize better.** Iterative, self-reflective, corrective and graph variants all exist, so a CRAG loop alone is not novel. Evidence that RAG improves real diagnostic safety, as opposed to QA accuracy, is sparse.

### Cited Findings
- **MedRAG / MIRAGE (Xiong, Jin, Lu, Zhang; Findings of ACL 2024; arXiv 2402.13178).** 7,663 questions from 5 medical QA datasets. MedRAG improved six LLMs by up to 18% over CoT, lifting GPT-3.5 and Mixtral to GPT-4 level. **Textbooks and StatPearls help mainly on exam questions; PubMed was the only corpus that improved all MIRAGE tasks.** For GPT-3.5, textbooks gave the best MMLU-Med score (76.68%) but a lower average than CoT. — [arXiv 2402.13178](https://arxiv.org/abs/2402.13178)
- **i-MedRAG (Xiong et al., arXiv 2408.00727, 2024).** Iteratively generates follow-up queries, conceptually close to the user's "ask for missing info" retries but aimed at the corpus rather than the doctor. With plain CoT or single-shot MedRAG, Llama-3.1-8B still hallucinates. — [arXiv 2408.00727](https://arxiv.org/pdf/2408.00727)
- **Self-BioRAG (Jeong et al., Bioinformatics 2024).** Self-RAG adapted to biomedicine with the MedCPT retriever: decides when to retrieve, then self-reflects. 7.2% average gain over the best ≤7B open model. — [PMC11211826](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11211826/)
- **Self-correcting agentic Graph RAG for hepatology CDS (Dec 2025).** "Retrieve-evaluate-refine" loop over a clinically verified KG. Outperformed GPT-4, standard RAG and GraphRAG. This is effectively CRAG plus KG in medicine, already published. — [PMC12748213](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12748213/)
- **Self-MedRAG (arXiv 2601.04531, Jan 2026).** Self-reflective hybrid (sparse plus dense) RAG for medical QA. Hybrid search with self-reflection is already published. — [arXiv 2601.04531](https://arxiv.org/pdf/2601.04531)
- **MRD-RAG, multi-round diagnostic RAG (arXiv 2504.07724).** Multi-round dialogue RAG that emulates the clinician's questioning. Improved diagnosis on 4 benchmarks, with physician evaluation. — [arXiv 2504.07724](https://arxiv.org/html/2504.07724v2)
- **MedCoRAG (arXiv 2603.05129).** Combines UMLS KG path retrieval, guidelines and multi-agent consensus for diagnostic hypotheses. — [arXiv 2603.05129](https://arxiv.org/html/2603.05129v1)
- **MRAG benchmark (arXiv 2601.16503, 2026).** A newer biomedical RAG benchmark. — [arXiv 2601.16503](https://arxiv.org/html/2601.16503)
- **Original CRAG (Yan et al., arXiv 2401.15884, 2024).** A lightweight retrieval evaluator triggers corrective actions: refine, web search, or ambiguous (not re-verified this session). — [arXiv 2401.15884](https://arxiv.org/abs/2401.15884)

### Inferences
- The user's RAG stack (chapter scoping, hybrid search, reranking, CRAG loop, 6-step CoT) is an **engineering combination of published components**. As a method it is not novel at ACL BioNLP or ML4H level without a new mechanism or a strong ablation result.
- The user's "half retrieval" problem (incomplete context for management, tables and images in textbooks) is real, and MIRAGE's textbook finding supports it. A paper on **structure-aware retrieval of management tables and algorithm figures from clinical textbooks and guidelines**, measured as completeness of retrieved management steps, is a narrower gap that has not been well studied. No paper found measures it.
- Retrying against the doctor (asking for missing patient data) differs from i-MedRAG's retrying against the corpus. That distinction is a small but real point of difference.

### Gaps
- No paper found applying CRAG specifically to clinical diagnosis with outcome or safety metrics.
- No head-to-head of textbooks vs guidelines vs UpToDate-style corpora for diagnosis or management (as opposed to QA) was found.
- Multimodal table and figure RAG for medical textbooks was not searched; other researchers may cover it.

## Q4. Sequential, staged and agentic diagnosis; FHIR agent benchmarks; multi-agent

### Takeaway
Sequential information gathering is an active benchmark area: SDBench, AgentClinic, MedAgentBench and MRD-RAG. FHIR agent environments exist. None of them models a hospital stage pipeline with a human sign-off gate at each stage.

### Cited Findings
- **SDBench / MAI-DxO:** sequential question-asking and test-ordering with cost accounting, using a multi-role orchestrator ("virtual panel"). See Q1. — [arXiv 2506.22405](https://arxiv.org/html/2506.22405v1)
- **MedAgentBench (Jiang et al., Stanford; NEJM AI 2025; arXiv 2501.14654).** Virtual EHR exposed through a FHIR API: 100 patients, more than 700,000 records, and 300 clinician-written tasks in 10 categories. The best model (Claude 3.5 Sonnet v2) succeeded on 69.67% of tasks, with large variation across categories. — [arXiv 2501.14654](https://arxiv.org/abs/2501.14654); [Stanford HAI](https://hai.stanford.edu/news/stanford-develops-real-world-benchmarks-for-healthcare-ai-agents)
- **Follow-up FHIR agent work.** A locally deployable FHIR agent with "state enhanced logical skills" (arXiv 2603.06902), plus related work (arXiv 2509.19319). — [arXiv 2603.06902](https://arxiv.org/pdf/2603.06902); [arXiv 2509.19319](https://arxiv.org/html/2509.19319v2)
- **AgentClinic (Schmidgall et al., arXiv 2405.07960, 2024).** Multimodal simulated clinic with patient, measurement and moderator agents. Accuracy drops sharply when diagnosis must be done interactively rather than from a full vignette (not re-verified this session). — [arXiv 2405.07960](https://arxiv.org/abs/2405.07960)
- **AI Consilium (arXiv 2610.22298, Oct 2026).** Benchmark of LLM multidisciplinary second opinions, which reflects interest in multi-agent "tumor-board" style CDS. — [arXiv 2610.22298](https://arxiv.org/pdf/2610.22298)

### Inferences
- Because MedAgentBench exists, the user can evaluate the system's FHIR-facing parts on a public benchmark. That would be a cheap source of credibility.
- The user's "AI recommends systemic examinations" stage parallels SDBench's question and test selection. The physical-exam recommendation itself (which systems to examine) appears less benchmarked than lab or test ordering, a possible niche, though not confirmed by a dedicated search.

### Gaps
- No benchmark found that evaluates physical-examination recommendation specifically.
- No benchmark found with per-stage clinician approve or override gates.

## Q5. Human-in-the-loop, automation bias, and override capture as a learning signal

### Takeaway
The human-AI collaboration gap is the best-documented open problem: an LLM alone often beats physician+LLM. Automation-bias mitigation RCTs are just starting. No study was found that systematically captures **structured override rationales** as a dataset or training signal for clinical LLMs.

### Cited Findings
- Physician+GPT-4 did no better than conventional resources, while GPT-4 alone scored higher (92% vs 74%). — [Goh 2024, PMC11519755](https://pmc.ncbi.nlm.nih.gov/articles/PMC11519755/)
- On management, physician+GPT-4 equalled GPT-4 alone, so no complementarity. — [Goh 2025 Nature Med](https://www.erichorvitz.com/GPT-4-management_reasoning_Nature_Med.pdf)
- A transparency nudge cut automation bias, with a 7.6 pp gain (72 physicians). — [medRxiv 2026](https://www.medrxiv.org/content/10.64898/2026.06.01.26354596v1.full)
- Wrong AI suggestions rarely flipped correct answers in nephrology (1 of 69). — [KI Reports 2026](https://www.sciencedirect.com/science/article/pii/S2468024926029050)
- AMIE-assisted clinicians (51.7%) still trailed AMIE alone (59.1%) on top-10 DDx. — [McDuff 2025](https://pubmed.ncbi.nlm.nih.gov/40205049/)
- Penda's "activate only when needed" safety-net design preserved clinician autonomy and was associated with fewer errors. — [arXiv 2507.16947](https://arxiv.org/abs/2507.16947)

### Inferences
- **Novel angle:** a mandatory override-with-rationale gate at each stage produces a labelled dataset of where and why clinicians disagree with the AI, organized by stage. Studying override rates, override correctness against final diagnosis, and rationale categories could be a strong JAMIA, npj Digital Medicine or CHI-health paper. Using overrides for preference learning (DPO-style) would be a further ML contribution.
- It would also test whether staging plus forced reflection reduces automation bias, a direct follow-up to Goh 2024.

### Gaps
- No dedicated search on "override rationale as training signal" or RLHF from clinician corrections; absence is not confirmed, only not found in these results.

## Q6. Follow-up prediction: forecasting the next SOAP note and comparing it to the actual

### Takeaway
Trajectory forecasting exists for **structured events**: Foresight 2, EHR2Path, next-event-prediction foundation models. **No work was found that generates the next free-text SOAP note and uses the difference against the actual note as a clinical signal.** This looks like the most original element of the user's design.

### Cited Findings
- **Foresight 2 (arXiv 2412.10848).** LLM fine-tuned on MIMIC-III to predict the next biomedical concept. Precision/recall 0.73/0.66, against 0.52/0.32 for the prior state of the art. — [arXiv 2412.10848](https://arxiv.org/html/2412.10848v1)
- **EHR2Path (arXiv 2506.04831).** Forecasts all EHR elements at t+1 and rolls out iteratively to discharge or death. — [arXiv 2506.04831](https://arxiv.org/html/2506.04831v1)
- **Next Event Prediction EHR foundation model (arXiv 2509.25591).** — [arXiv 2509.25591](https://arxiv.org/html/2509.25591v1)
- **Clin-JEPA (arXiv 2605.10840).** ICU latent-state forecasting in hourly bins. — [arXiv 2605.10840](https://arxiv.org/pdf/2605.10840)

### Inferences
- "Predict the expected next SOAP note, then flag deviation from the actual follow-up as a warning that the diagnosis may be wrong or the patient is deteriorating" is a publishable idea. It is effectively **expectation-violation monitoring for diagnostic error**. Evaluation would need longitudinal real notes with known outcomes, such as MIMIC-IV notes or local hospital data, and metrics like detection of later diagnosis revision.
- Natural baselines: Foresight-style structured forecasting, and "no forecast" (an LLM judges the new note directly).

### Gaps
- The search covered event forecasting only. A targeted search for "clinical note generation forecasting" or "discharge summary prediction" was not done, so prior art on note-level forecasting cannot be ruled out.

## Q7. Calibration: are LLM self-reported confidences reliable? Implications for the 0.90 threshold

### Takeaway
No. Verbalized LLM confidence on medical questions is systematically high and poorly calibrated, and worse models can be more confident. A fixed 0.90 self-reported threshold has little empirical support unless it is calibrated against outcomes.

### Cited Findings
- 12 LLMs across 5 specialties: confidence and accuracy were **inversely** correlated (r=−0.40, P=.001); worse models were more confident. — [JMIR Med Inform 2025 e66917](https://medinform.jmir.org/2025/1/e66917)
- 9 models on 2,522 MedQA questions: general overconfidence. Token probabilities predicted accuracy better than verbalized confidence, and the authors advise against relying on self-rated certainty. — [JMIR 2025 e64348](https://www.jmir.org/2025/1/e64348/)
- 500 medical questions: large variation in abstention ability, with some models persistently producing high-confidence hallucinations ("unsafe confident error" metric). — [arXiv 2608.09080](https://arxiv.org/abs/2608.09080)
- Medical VQA: overconfidence is pervasive and not fixed by scaling or prompting; post-hoc calibration is recommended. — [arXiv 2604.02543](https://arxiv.org/pdf/2604.02543)
- Eliciting confidence with "atypical presentation" awareness improves calibration. — [arXiv 2409.03225](https://arxiv.org/pdf/2409.03225)
- Benchmarking LLM confidence in medical QA (Mount Sinai). — [Mount Sinai Scholars](https://scholars.mssm.edu/en/publications/benchmarking-the-confidence-of-large-language-models-in-answering/)

### Inferences
- The user should replace or augment the self-reported 0.90 with **calibrated** signals: sampling consistency across N runs, token logprobs (available for open models like GPT-OSS and Llama), retrieval-support scores, and a conformal-prediction set for the DDx. Then report ECE, a reliability diagram, and selective accuracy against coverage. A paper on calibrated abstention that triggers a request for more data from the doctor is novel and testable. It also fixes a design weakness reviewers would flag immediately.

### Gaps
- No study found that tests a fixed confidence threshold for triggering clinician data requests in a CDS workflow.

## Q8. LMIC / Bangladesh / South Asia evaluations and pediatric benchmarks

### Takeaway
Bangladesh-specific clinical LLM evidence is very thin: vignette preprints and Bangla NLP benchmarks only, with no real-patient evaluation found. Pediatric benchmarks exist, mainly Chinese. This is an opening for a locally grounded evaluation.

### Cited Findings
- **AmarDoctor (arXiv 2510.24724).** Bengali voice-based triage and CDS app. On 185 physician-built vignettes: top-1 diagnosis 81.08% vs physicians 50.27%, and specialty recommendation 91.35% vs 62.6%. Preprint, vignettes only. Notes 9.9 doctors per 10,000 people in Bangladesh. — [arXiv 2510.24724](https://arxiv.org/html/2510.24724)
- **Explainable conversational diagnosis (GPT-4o + RAG + XAI), Bangladesh University of Professionals (arXiv 2512.17559).** Observational physician questionnaire; the ethics date appears inconsistent. — [arXiv 2512.17559](https://arxiv.org/html/2512.17559v1)
- **Bangla patient-narrative specialty prediction (arXiv 2611.29151).** Gemini was best (~90%). — [arXiv 2611.29151](https://arxiv.org/pdf/2611.29151)
- **Bangla medical VQA benchmark (arXiv 2605.18111).** — [arXiv 2605.18111](https://arxiv.org/pdf/2605.18111)
- **Penda Health, Kenya:** the main LMIC real-world CDS evidence (see Q2). — [arXiv 2507.16947](https://arxiv.org/abs/2507.16947)
- **AMIE scenarios** partly from India. — [Tu et al. 2025](https://ideas.repec.org/a/nat/nature/v642y2025i8067d10.1038_s41586-025-08866-7.html)
- **PediaBench (Frontiers of Computer Science; arXiv 2412.06287).** Chinese pediatric QA, about 4,100–4,500 objective questions (count differs by version), 12 disease groups, 20 LLMs. — [arXiv 2412.06287](https://arxiv.org/abs/2412.06287v3)
- **PEDIASBench (arXiv 2511.13381, Nov 2025).** 19 departments and 211 diseases, covering knowledge, dynamic diagnosis and treatment, and safety. DeepSeek-R1 was best at case reasoning. LLMs "cannot practice pediatrics independently." — [arXiv 2511.13381](https://arxiv.org/abs/2511.13381v1)

### Inferences
- A **pediatric (or other niche) staged CDS evaluated prospectively in Bangladeshi hospitals or clinics** would fill a documented geographic gap. Comparing it against local physicians and grounding retrieval in local or WHO IMCI-style guidelines would likely be the most publishable framing for the user. Niche specialization also makes RAG corpus curation, including tables, tractable.

### Gaps
- No search was done on India or Pakistan clinical LLM RCTs, or on WHO IMCI-grounded LLMs.
- "PedsQA" could not be confirmed as a benchmark.

## Q9. Venues and evidence each expects; what is done vs open; evaluation required

### Takeaway
Systems papers without clinical evaluation fit only workshop or JMIR-tier venues. npj Digital Medicine, JAMIA and Lancet Digital Health expect a prospective or rigorous retrospective clinical evaluation. Nature, NEJM AI and Nature Medicine expect RCT or large real-world evidence at the AMIE or Penda scale.

### Cited Findings
- Top-tier precedents and their evidence levels: a randomized OSCE with 149 scenarios (AMIE, Nature); physician RCTs with 50 and 92 participants (JAMA Netw Open, Nature Med); a 39,849-visit deployment with blinded error rating (Penda, arXiv, then high-profile coverage); a FHIR benchmark with 300 tasks (NEJM AI). — sources as in Q1–Q4 ([AMIE](https://pubmed.ncbi.nlm.nih.gov/40205049/), [Goh 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11519755/), [Goh 2025](https://www.erichorvitz.com/GPT-4-management_reasoning_Nature_Med.pdf), [Penda](https://arxiv.org/abs/2507.16947), [MedAgentBench](https://hai.stanford.edu/news/stanford-develops-real-world-benchmarks-for-healthcare-ai-agents))
- RCT-level effects are smaller than non-randomized ones, so reviewers increasingly discount non-randomized claims. — [npj Digit Med evidence map 2026](https://www.nature.com/articles/s41746-026-02837-6)

### Inferences
**Already done (not novel on its own):**
- LLM DDx accuracy on vignettes or CPCs (AMIE, o1, MAI-DxO, GPT-5).
- Sequential test ordering with cost (SDBench); interactive clinic simulation (AgentClinic); FHIR agent tasks (MedAgentBench).
- Medical RAG with iterative or follow-up queries (i-MedRAG), self-reflection (Self-BioRAG, Self-MedRAG), corrective graph RAG (hepatology), and multi-round diagnostic RAG (MRD-RAG).
- Guideline-grounded longitudinal management (AMIE Mx agent).
- LMIC primary-care CDS deployment with error reduction (Penda, Kenya).

**Open, or plausibly novel, for the user:**
1. **Next-SOAP-note forecasting, with deviation from the actual note as a diagnostic-error or deterioration alarm.** No prior art found. Strongest originality.
2. **Stage-gated HITL with mandatory override rationale.** Measure complementarity (does it beat both LLM alone and physician alone?) and produce a structured override dataset, which could also serve as a preference-learning signal.
3. **Calibrated abstention that triggers clinician data requests**, replacing self-reported 0.90 with consistency, logprob or conformal signals, reported with ECE and selective accuracy.
4. **Completeness-aware retrieval of management tables and algorithms from textbooks and guidelines** ("half retrieval"). Define a management-completeness metric.
5. **Bangladesh, pediatric or niche prospective evaluation**: the geographic and specialty gap.
6. Physical-exam recommendation as a distinct stage. Likely under-benchmarked, but unconfirmed.

**Evaluation needed for a credible paper (minimum to stronger):**
- *Workshop tier (ML4H, MLHC findings, ACL BioNLP, AMIA Informatics Summit):* public benchmarks (MIRAGE subsets, MedAgentBench, SDBench-like cases or AgentClinic), ablations of each RAG component, calibration metrics, plus about 100–200 locally authored vignettes rated by blinded physicians.
- *JMIR or JAMIA tier:* the above plus a retrospective study on real de-identified local records (diagnosis concordance with final diagnosis, management completeness against guideline checklists, safety and harm rating by 2 or more blinded clinicians, inter-rater kappa), and a reader study of physician with tool vs without (Goh-style, about 30–60 physicians).
- *npj Digital Medicine or Lancet Digital Health tier:* prospective deployment (silent mode, then live) in one or more Bangladeshi facilities with a comparator arm, pre-registration, blinded error adjudication (Penda-style), override analytics, and subgroup or equity analyses. Report using TRIPOD-LLM, DECIDE-AI or CONSORT-AI as appropriate (these guidelines exist, though they were not searched this session).
- Use the strongest available models as baselines (GPT-5-class, plus whatever the user's GPT-OSS/Llama stack is) so reviewers can see what the architecture adds over the base model.

### Gaps
- Venue expectations are based on the evidence levels of precedent papers plus the researcher's general knowledge. No venue author guidelines were fetched.
- No search was done on TRIPOD-LLM, DECIDE-AI or CONSORT-AI specifics, or on regulatory status (FDA/CDS guidance) affecting publication.
