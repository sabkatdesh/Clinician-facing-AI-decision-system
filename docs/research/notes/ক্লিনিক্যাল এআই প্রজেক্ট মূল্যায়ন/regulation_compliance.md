# Regulatory, Compliance, Interoperability and Copyright Requirements for a Clinician-Facing AI Diagnosis and Management Support System (as of December 2026)

Scope note: research done 2026-12-21 with web search and fetch. Law-firm client alerts and news were the main sources; primary texts (FDA guidance PDF, EUR-Lex, Bangladesh Gazette) were not all fetched in full. Where an item rests on a standard reference URL that was not opened this session, it is marked "(reference, not fetched)". Uncertainty is flagged inline.

## 1. US FDA: does this product count as a regulated device (SaMD)?

### Takeaway
FDA revised its Clinical Decision Support (CDS) guidance in January 2026, and the new version is somewhat more lenient: FDA will now use enforcement discretion for a single recommendation, such as one specific drug, if the other criteria are met. The core 4-criterion test is unchanged, though. Time-critical use still pushes software into device territory (now under Criterion 4), and the guidance says nothing about AI or LLMs. FDA's thinking on generative AI is still only a discussion paper (August 2026), not guidance.

### Cited Findings
- FDA issued a revised final CDS guidance on **January 6, 2026**, with no formal comment period. It supersedes the September 2022 CDS guidance. Commissioner Makary framed it as intended to "cut unnecessary regulation and promote innovation." — [Covington, Jan 2026](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- **Date conflict:** a search summary of the FDA-hosted document says it is dated January 29, 2026 and supersedes a version issued January 6, 2026. This could not be verified; check the FDA page. — [FDA CDS guidance page](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software); [FDA PDF](https://www.fda.gov/media/109618/download)
- The guidance still interprets the statutory non-device CDS criteria in FD&C Act section 520(o)(1)(E). Software is excluded from the device definition only if it meets all four:
  1. It does not acquire, process or analyze medical images, IVD signals or physiological signal patterns.
  2. It displays, analyzes or prints medical information.
  3. It supports or provides recommendations to an HCP.
  4. It lets the HCP independently review the basis for the recommendations, so the HCP does not rely mainly on them.
  — [FDA CDS guidance page](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software); [King & Spalding](https://www.kslaw.com/insights/articles/fda-updates-general-wellness-and-clinical-decision-support-guidance-documents)
- **Single recommendations:** the 2022 guidance treated software that gives a "specific preventative, diagnostic, or treatment output or directive" as failing Criterion 3. In 2026, FDA will exercise enforcement discretion for tools that give one output when only one recommendation is "clinically appropriate," provided the other criteria are met. FDA did **not** change its reading of the statute. — [Covington](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- FDA "stops short of saying such functions can satisfy Criterion 3." Several **risk-score functions** are among the examples FDA would still regulate. — summary of [Cooley, 2026-01-20](https://www.cooley.com/news/insight/2026/2026-01-20-automation-bias-and-clinical-practice-fda-makes-incremental-updates-to-clinical-decision-support-software-guidance) and [DLA Piper, Jan 2026](https://www.dlapiper.com/en-nl/insights/publications/2026/01/fda-updates-its-clinical-decision-support-and-general-wellness-guidances-key-points)
- **Time-critical decisions:** the 2022 guidance handled these under Criterion 3. The 2026 guidance moves the limit to Criterion 4, on the reasoning that an HCP may not have time to independently review the basis for a recommendation. The guidance does not define "time-critical." — [Covington](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- **New examples that may get enforcement discretion:**
  - software recommending a specific FDA-approved drug for an HCP to consider, based on symptoms and medical history
  - software summarizing a radiologist's findings with a specific diagnostic recommendation, provided there is no image analysis, it relies on "well-understood and accepted sources," and an HCP stays involved
  — [Covington](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- The Criterion 4 discussion emphasizes presenting decision-relevant information without overload and grounding recommendations in well-understood and accepted sources. Cooley's alert headlines **automation bias** as a theme of the update. — [Covington](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance); [Cooley](https://www.cooley.com/news/insight/2026/2026-01-20-automation-bias-and-clinical-practice-fda-makes-incremental-updates-to-clinical-decision-support-software-guidance)
- The guidance is **silent on AI**, as the 2022 version was. It does not explain how AI tools meet the criteria or how generative AI products, such as clinician-facing chatbots, will be regulated. FDA plans to revise its device software functions policy in FY26. — [Covington](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- **Generative AI:** on August 18, 2026, CDRH's Digital Health Center of Excellence issued a discussion paper, "Considerations for the Regulation of Generative AI-Enabled Medical Devices." Comments were due October 19, 2026 (docket FDA-2026-N-7874).
  - It is nonbinding and is neither draft nor final guidance.
  - It notes that GenAI devices accept open-ended inputs and produce variable outputs.
  - Cooley describes it as floating a "competency-based" path ("regulating AI like a doctor").
  — [Arnold & Porter, Sept 2026](https://www.arnoldporter.com/en/perspectives/advisories/2026/09/fda-seeks-public-feedback-on-regulatory-approach-for-generative-ai-enabled-medical-devices); [Cooley, 2026-09-28](https://www.cooley.com/news/insight/2026/2026-09-28-regulating-ai-like-a-doctor-fda-floats-competency-based-path-for-generative-ai-enabled-devices); [Covington PDF, Aug 2026](https://www.cov.com/-/media/files/corporate/publications/2026/08/fda-releases-highly-anticipated-discussion-paper-august-2026.pdf)
- **Digital Health Advisory Committee:**
  - First GenAI meeting on November 20–21, 2024, covering premarket evaluation, risk management and postmarket monitoring of GenAI devices.
  - Second meeting on November 6, 2025, on GenAI digital mental-health devices.
  - The committee stressed LLM vulnerabilities: hallucinations, confabulations, data drift and bias.
  - At that point, none of FDA's more than 1,200 authorized AI devices involved GenAI for mental health.
  — [Haynes Boone](https://www.haynesboone.com/news/alerts/fda-develops-regulatory-blueprint-generative-ai-enabled-devices); [FDA material](https://fda.gov/media/182871/download)
- **No final FDA guidance specific to generative AI or LLM devices** was found as of this research. — [Arnold & Porter](https://www.arnoldporter.com/en/perspectives/advisories/2026/09/fda-seeks-public-feedback-on-regulatory-approach-for-generative-ai-enabled-medical-devices)
- **PCCP (Predetermined Change Control Plan):** FDA finalized "Marketing Submission Recommendations for a PCCP for AI-Enabled Device Software Functions" in December 2024. A PCCP lets a cleared or approved device's AI model be updated within pre-agreed bounds without a new submission. (Reference, not fetched: [FDA PCCP guidance](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/marketing-submission-recommendations-predetermined-change-control-plan-artificial-intelligence))
- **ONC/ASTP HTI-5 final rule:**
  - Announced late October 2026; effective **December 28, 2026**, with some amendments from January 1, 2027.
  - It removes HTI-1's source-attribute ("model card") and intervention risk-management requirements for predictive Decision Support Interventions in certified health IT, citing no evidence users relied on them.
  - The DSI criterion itself is reportedly retained in revised form; sources differ on how much was kept.
  - This applies to ONC-certified EHR developers, not to FDA device status.
  — [Akin Gump](https://www.akingump.com/en/insights/ai-law-and-regulation-tracker/onc-issues-hti-5-final-rule-removing-model-card-and-risk-management-requirements-for-predictive-decision-support-interventions); [McDermott](https://www.mcdermottlaw.com/insights/oncs-hti-5-final-rule-trims-health-it-certification-requirements-charts-fhir-forward-course/); [WSGR](https://www.wsgr.com/en/insights/certification-rollback-what-hti-5-means-for-health-it-and-ai-developers.html); [HIT Consultant, 2026-10-26](https://hitconsultant.net/2026/10/26/hhs-onc-finalizes-hti-5-deregulatory-rule-unleash-prosperity-health-it-certification/)
- **Market signal:** UpToDate Expert AI (Wolters Kluwer) says it is considered a clinical decision support tool in certain jurisdictions and a reference-only tool in others. Incumbents are positioning as non-device or reference tools. — [Wolters Kluwer](https://www.wolterskluwer.com/en/solutions/uptodate/uptodate-expert-ai)

### Inferences
- **Feature by feature, against the four criteria:**
  - **Suggested examinations, a differential with ranked provisional diagnoses, and management options citing sources an HCP can read:** most defensible as non-device CDS, if Criterion 4 transparency is met (show the retrieved source passages, guideline and logic) and there is no image or signal analysis.
  - **Confidence scores and follow-up or outcome predictions:** these behave like risk scores or probabilistic outputs whose basis an HCP cannot independently verify. The 2026 guidance lists risk-score functions among those FDA would still regulate. This is the single most likely trigger for device status.
  - **Time-critical uses** (sepsis, stroke, emergency triage, acute pediatric dosing): fail Criterion 4, so device.
  - **Analysis of uploaded images, ECG waveforms, lab-analyzer signals or dermatology photos:** fails Criterion 1, so device.
  - **A single specific drug and dose recommendation:** now possibly under enforcement discretion, but only where it is the single clinically appropriate option and the basis is reviewable. This is discretion, not an exemption, and can be withdrawn.
- **LLM output:** because the guidance is silent on AI, an LLM's opaque synthesis may struggle with Criterion 4 ("independently review the basis"). RAG with verbatim citations to the source passages is the strongest design argument.
- **Practical US path:** launch with a narrowly scoped non-device CDS intended use: HCP only, non-urgent, transparent sources, no image or signal inputs, and confidence shown as evidence strength rather than a calibrated probability. Route the prediction and risk-score features into a later 510(k) or De Novo with a PCCP.
- Being a Bangladesh-based developer does not avoid FDA. If the product is marketed to US clinicians, FDA jurisdiction applies.

### Gaps
- Could not confirm whether FDA's final CDS text is dated January 6 or January 29, 2026, or whether there was a correction re-issue.
- Did not verify the exact wording of the risk-score examples in the 2026 guidance PDF.
- Did not find whether FDA's planned FY26 revision of the device software functions policy has been published.
- No FDA-cleared LLM-based diagnostic or management CDS predicate could be confirmed in this research.

## 2. EU: AI Act high-risk timelines (Digital Omnibus) and MDR Rule 11

### Takeaway
Medical-device AI falls under AI Act Annex I and is high-risk when it needs notified-body conformity assessment under the MDR. Under the Digital Omnibus on AI, high-risk obligations for Annex I systems now apply at the latest by **2 August 2028**, and for Annex III systems by 2 December 2027. Under MDR Rule 11, diagnosis and therapy decision software is at least **Class IIa**, so a notified body is needed. In practice the EU is a heavy market for a startup.

### Cited Findings
- The Commission proposed the Digital Omnibus on AI on 19 November 2025. High-risk rules would apply after the Commission confirms that standards and support tools are available: 6 months later for Annex III systems and 12 months later for Annex I systems. Backstop dates are 2 December 2027 for Annex III and 2 August 2028 for Annex I. — [CMS, 17 Dec 2025, updated 2026-04-30](https://cms.law/en/gbr/publication/digital-omnibus-on-ai-adjusted-timelines-and-transitional-provisions-explained)
- The European Parliament Legislative Train lists the outcome as **Regulation (EU) 2026/1744 of 8 July 2026 on Digital Omnibus on AI**. This is from a search snippet only: the page returned HTTP 403 when fetched, and Official Journal details were not verified. — [EP Legislative Train](https://www.europarl.europa.eu/legislative-train/package-digital-package/file-digital-omnibus-on-ai); [EPRS briefing 2026](https://www.europarl.europa.eu/RegData/etudes/BRIE/2026/782651/EPRS_BRI%282026%29782651_EN.pdf)
- **Medtech specifics:**
  - Medical devices with AI fall under Annex I, and the Article 113 amendment extends their transitional period.
  - AI Act conformity assessment follows the MDR/IVDR procedures, so there is one notified-body route.
  - The omnibus does not amend the MDR/IVDR itself.
  - MedTech Europe lobbied for 2 August 2029, which was not adopted.
  — [DLA Piper, 2025](https://www.dlapiper.com/en/insights/blogs/cortex-life-sciences-insights/2025/digital-omnibus-and-ai-act-updates-key-implications-for-medtech)
- **MDR Rule 11** (Regulation (EU) 2017/745, Annex VIII): software that provides information used to take decisions for diagnosis or therapy is Class IIa. It is Class IIb if decisions may cause serious deterioration of health or surgical intervention, and Class III if they may cause death or irreversible deterioration. MDCG 2019-11 provides the qualification and classification guidance. (Reference, not fetched: [EUR-Lex MDR 2017/745](https://eur-lex.europa.eu/eli/reg/2017/745/oj); [MDCG 2019-11](https://health.ec.europa.eu/system/files/2020-09/md_mdcg_2019_11_guidance_qualification_classification_software_en_0.pdf))

### Inferences
- In the EU, there is no FDA-style "non-device CDS" carve-out for patient-specific diagnostic or treatment suggestions. A tool that outputs patient-specific diagnoses and management plans almost certainly qualifies as medical device software, at least Class IIa and plausibly IIb, given medication recommendations and pediatric dosing.
- That means:
  - QMS under ISO 13485
  - IEC 62304 software lifecycle
  - ISO 14971 risk management
  - IEC 62366 usability
  - clinical evaluation
  - notified-body certification
  - post-market surveillance
  - from 2028, the AI Act high-risk requirements: data governance, logging, transparency, human oversight, accuracy and robustness
- GDPR applies separately, and health data is an Article 9 special category.
- The 2028 backstop gives some runway, but MDR certification is needed now for EU market entry. The AI Act adds obligations on top; it does not replace MDR.

### Gaps
- Final text and Official Journal citation of Regulation (EU) 2026/1744 not verified.
- Did not verify whether the final text changed the backstop dates or the Article 6(1) or Article 113 mechanics from the proposal.
- Did not research the European Health Data Space (EHDS) Regulation's EHR-system requirements, which may affect EHR or FHIR features.

## 3. Bangladesh and India: device-software regulation, data protection, digital health

### Takeaway
- **Bangladesh** now has a gazetted Personal Data Protection Ordinance 2025 (amended February 2026), but it remains an executive ordinance whose permanence depends on parliamentary ratification, which was not confirmed.
- **DGDA** treats medical-purpose software as a medical device under the Drug and Cosmetics Act 2023, but no software-specific DGDA guideline was found.
- **India** is much more mature: CDSCO finalized a Medical Device Software guidance in July 2026, and the DPDP Rules 2025 are being phased in through May 2027.

### Cited Findings
- **Bangladesh Personal Data Protection Ordinance 2025:**
  - Approved by the interim government's Council of Advisers on 9 October 2025, together with a National Data Governance Ordinance; both gazetted in November 2025.
  - One report gives 6 November 2025 as the effective date. Sources disagree on promulgation vs. effective date.
  — [TBS News](https://www.tbsnews.net/node/1281356); [Dhaka Tribune](https://www.dhakatribune.com/bangladesh/393590/bangladesh-government-approves-personal-data); [Jago News](https://www.jagonews24.com/en/national/news/86241)
- **Content of the ordinance:**
  - It treats individuals as owners of their data, with government and private entities as custodians or processors.
  - It applies to all processing in Bangladesh and to foreign entities handling Bangladeshi citizens' data.
  - Cross-border transfer is allowed only where the receiver guarantees equivalent protection.
  — [The Daily Star](https://www.thedailystar.net/tech-startup/news/bangladeshs-personal-data-protection-ordinance-2025-key-takeaways-4015401); [Asia News Network](https://asianews.network/bangladeshs-personal-data-protection-ordinance-2025-key-takeaways/)
- **Amendment and criticism:**
  - A Personal Data Protection (Amendment) Ordinance was gazetted on 5 February 2026.
  - Critics argue the National Data Management Authority lacks independence.
  - TIB criticized the hasty, secretive approval.
  - Prothom Alo warns of misuse through unchecked executive powers.
  — [TBS opinion](https://www.tbsnews.net/node/1416106); [Prothom Alo](https://en.prothomalo.com/bangladesh/ikh9acxpg5); [PrivacyLaws.com](https://www.privacylaws.com/reports-gateway/articles/int201/int201bangladesh/)
- **DGDA and medical device software:**
  - Under the Drug and Cosmetics Act 2023, software with a medical purpose is treated as a medical device (a drug category); administrative, billing and scheduling software is outside scope.
  - Devices are Class A–D: Class A exempt, Classes B–D require registration, typically valid 5 years.
  - A software-specific DGDA guideline is listed as "pending."
  - IEC 62304 documentation and a local authorized representative are expected.
  — Third-party resource, verify with DGDA: [RAPath BD overview](https://rapath.github.io/bd/legislation/overview/); [RAPath recent changes](https://rapath.github.io/bd/whats-new/recent-changes/); [RAPath software](https://rapath.github.io/bd/classification/software-ivd/); [Pure Global](https://pureglobal.com/markets/bangladesh)
- New DGDA registrations are often cited as taking 4–6 months. — [US Commercial Service, Bangladesh healthcare guide](https://trade.gov/country-commercial-guides/bangladesh-healthcare-and-pharmaceuticals)
- **Bangladesh Digital Health Strategy 2023–2027** (MoHFW):
  - It aims at integrated digital health, nutrition and family-planning services, aligned with the WHO Global Strategy on Digital Health 2020–2025.
  - It references a **Bangladesh Digital Health Architecture (BDHA)** that will set standards; whether these name FHIR was not confirmed.
  - DGHS runs this work through the "HIS and eHealth" operational plans.
  — [DGHS strategy PDF](https://dghs.portal.gov.bd/sites/default/files/files/dghs.portal.gov.bd/page/4124d18a_ab99_40e2_8fef_ff4052948739/2024-04-23-07-09-0e2e4af1153a33f0a651103801c4a5ad.pdf); [dig.watch](https://dig.watch/resource/the-bangladesh-digital-health-strategy-2023-2027); [UN SDG partnership](https://sdgs.un.org/partnerships/digitalization-health); [WHO Bangladesh](https://www.who.int/bangladesh/news/detail/03-01-2021-advancing-digital-health-strategy-in-bangladesh)
- A Bangladeshi academic SWOT review reports no standard rules on telemedicine licensure, data protection or interoperability, and says interoperable EHRs are rare or siloed. This is a single source, and it may predate the 2025 ordinance. — [Bangladesh Medical Journal (BanglaJOL)](https://banglajol.info/index.php/BMJ/article/view/84645/55100)
- **India CDSCO:**
  - Draft guidance on medical device software issued 21 October 2025: it separates SiMD and SaMD, SiMD takes the hardware's risk class, and SaMD classification depends on intended use.
  - **Final guidance** issued by circular on 21 July 2026 (Doc No. CDSCO/MD/GD/MDSW/01/2026) under the Medical Devices Rules 2017.
  - Commentators say it aligns India with international software practice but does not amend the legal framework.
  — [Emergo by UL](https://www.emergobyul.com/news/india-cdsco-finalizes-guidance-medical-device-software?linkId=987899634); [Nishith Desai](https://www.nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/from-code-to-compliance-decoding-indias-medical-device-software-guidance-15623); [Cyril Amarchand, Jan 2026](https://corporate.cyrilamarchandblogs.com/2026/01/medical-device-as-software-has-cdsco-guidance-changed-the-rules/); [India Briefing](https://www.india-briefing.com/news/cdsco-draft-guidance-medical-software-40691.html)
- **India DPDP Rules 2025:**
  - Notified by MeitY gazette dated 13 November 2025 (announced 14 November).
  - Phased rollout over 18 months, to about **12 May 2027**.
  - Definitions and the Data Protection Board took effect immediately; consent-manager and detailed notice obligations come later.
  - Children's-data exemptions cover healthcare establishments processing for health protection.
  — [Hogan Lovells](https://www.hoganlovells.com/en/publications/indias-digital-personal-data-protection-act-2023-brought-into-force-); [PIB document](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf); [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months); [India Briefing](https://www.india-briefing.com/news/dpdp-rules-2025-india-data-protection-law-compliance-40769.html)

### Inferences
- In Bangladesh today, the binding constraints are:
  - the PDPO 2025 (consent, purpose limitation, cross-border transfer limits). This matters if inference runs on US LLM APIs or patient data is hosted abroad.
  - DGDA device registration if the product is marketed with a medical purpose.
- With no software guideline, DGDA will likely look to international norms (IEC 62304, ISO 13485 and ISO 14971, and possibly CE or FDA evidence via reliance).
- Bangladesh's lighter, unsettled regime makes it a feasible pilot market (hospital or clinic pilots under institutional ethics approval, such as BMRC). Building to international standards from day one keeps later EU, US and India doors open.
- The legal status of the PDPO after a new parliament is a material risk. Ordinances in Bangladesh generally need parliamentary ratification to survive (general constitutional practice, not verified here).
- India is a realistic next market. CDSCO's software guidance now gives a defined classification route, and DPDP compliance is a parallel requirement.

### Gaps
- No primary DGDA text on software-as-a-medical-device was found; consultancy and third-party sites only.
- No DGHS telemedicine guideline document was located.
- No Bangladesh-specific health-data or e-health regulation (beyond the PDPO) was found.
- Parliamentary ratification status of the PDPO 2025 after the 2026 elections was not confirmed.
- Did not determine whether Bangladesh's BDHA mandates HL7 FHIR or a specific Shared Health Record standard.

## 4. HIPAA and GDPR implications; which standards are needed first

### Takeaway
- **HIPAA** applies if US covered entities use the product: the vendor becomes a Business Associate, needing a BAA plus Security Rule safeguards. The proposed Security Rule overhaul is delayed to July 2027 at the earliest; the current rule remains enforceable.
- **GDPR** treats health data as special-category.
- **Practical first standards:**
  - HL7 FHIR R4, SMART on FHIR and CDS Hooks for integration
  - FHIR AuditEvent and Provenance for traceability
  - ISO 14971 and IEC 62304 discipline from the start
  - ISO 13485 and SOC 2 or ISO 27001 when selling to institutions
  - ISO/IEC 42001 and IEC 82304 as later differentiators

### Cited Findings
- **HIPAA Security Rule:** HHS pushed the final amendments (RIN 0945-AA22) from May 2026 to **July 2027** and moved them to the "Long-Term Actions" agenda. The current Security Rule remains fully in force, and OCR could still finalize, revise or withdraw the proposal. — [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/feds-push-back-hipaa-security-rule-overhaul-july-2027); [Holland & Knight, July 6 2026](https://hklaw.com/en/insights/publications/2026/07/hipaa-security-rule-amendments-now-projected-for-july-2027); [Alston & Bird, July 10 2026](https://www.alston.com/en/insights/publications/2026/07/hhs-delays-hipaa-security-rule-2027); [DWT, July 2026](https://www.dwt.com/blogs/privacy--security-law-blog/2026/07/hhs-updates-hipaa-rulemaking-timeframes)
- Separately, HIPAA Privacy Rule modifications were reported as expected around August 2026; their final status was not confirmed. — [Physicians Practice, July 24 2026](https://www.physicianspractice.com/view/hipaa-security-rule-postponed-privacy-rule-imminent)
- The HTI-5 final rule (effective December 28, 2026) is described as charting a "FHIR-forward" course for certified health IT. — [McDermott](https://www.mcdermottlaw.com/insights/oncs-hti-5-final-rule-trims-health-it-certification-requirements-charts-fhir-forward-course/); [Reed Smith](https://www.reedsmith.com/our-insights/blogs/health-industry-washington-watch/102m1ob/hti-5-proposal-signals-health-it-deregulation-and-fhir-first-interoperability-and/)
- **Standards references** (reference, not fetched this session):
  - [HL7 FHIR R4](https://hl7.org/fhir/R4/) is the version mandated in US certification (US Core).
  - [FHIR R5](https://hl7.org/fhir/R5/)
  - [SMART App Launch](https://hl7.org/fhir/smart-app-launch/): OAuth2/OIDC app launch inside EHRs.
  - [CDS Hooks](https://cds-hooks.hl7.org/): EHR-triggered decision-support cards such as patient-view and order-select.
  - [FHIR AuditEvent](https://hl7.org/fhir/R4/auditevent.html) and [FHIR Provenance](https://hl7.org/fhir/R4/provenance.html)
  - IHE profiles: [IHE ATNA](https://profiles.ihe.net/ITI/TF/Volume1/ch-9.html) (audit trail and node authentication), BALP (Basic Audit Log Patterns), IUA (Internet User Authorization)
  - [ISO 13485:2016](https://www.iso.org/standard/59752.html): medical device QMS
  - [IEC 62304](https://www.iso.org/standard/38421.html): software lifecycle
  - [ISO 14971:2019](https://www.iso.org/standard/72704.html): risk management
  - [IEC 82304-1](https://www.iso.org/standard/59543.html): health software product safety
  - [ISO/IEC 42001:2023](https://www.iso.org/standard/81230.html): AI management system
  - [AICPA SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2)

### Inferences
- **Priority order for a Bangladesh-based team building a "full" system:**
  1. **Immediately, as architecture decisions that are cheap now and costly later:**
     - FHIR R4 data model (Patient, Encounter, Observation, Condition, MedicationRequest, CarePlan, ServiceRequest)
     - SMART on FHIR authorization
     - CDS Hooks as the delivery channel for suggestions
     - FHIR Provenance on every AI-generated resource (model version, prompt or retrieval source IDs, the reviewing clinician)
     - AuditEvent (IHE BALP) for every read and write
     - Store AI suggestions as draft or proposed resources (status=draft or proposed) that a clinician must sign. This implements human-in-the-loop in the data model itself.
  2. **Before the first hospital pilot:**
     - ISO 14971 risk file and hazard analysis (hallucination, wrong dose, missed red flag, automation bias)
     - IEC 62304 processes (requirements traceability, SOUP list including LLMs and libraries, verification)
     - Security controls mapped to the HIPAA Security Rule and ISO 27001
     - A PDPO 2025 privacy notice and consent flow
  3. **Before selling to institutions or abroad:** ISO 13485 QMS certification; SOC 2 Type II (US buyers) or ISO 27001.
  4. **Differentiators:** ISO/IEC 42001 (helps EU AI Act readiness) and IEC 82304-1.
- **Data-flow risk:** sending PHI to a third-party LLM API triggers HIPAA BAA requirements, GDPR processor and transfer rules, and PDPO cross-border restrictions. A de-identification layer or self-hosted models reduce exposure.

### Gaps
- Did not fetch the HL7, IHE or ISO pages to confirm current versions (for example, whether FHIR R6 has been balloted or published by late 2026).
- Did not research GDPR-specific guidance on AI in health, such as EDPB opinions.
- Did not confirm the final HIPAA Privacy Rule changes.

## 5. Role-based access control best practice and open-source building blocks

### Takeaway
Health IT best practice combines several mechanisms:
- RBAC for coarse roles
- ABAC or policy-based control for context such as treating relationship, department, purpose of use, consent and sensitivity labels
- "minimum necessary" filtering
- audited break-the-glass emergency access

The open-source stack fits the user's needs: Keycloak for identity, HAPI FHIR or Medplum as the FHIR server, and OpenMRS or Bahmni (with DHIS2 for public-health reporting) as Bangladesh-relevant EMR ecosystems. Research support for these was thin this session.

### Cited Findings
- **HIPAA minimum necessary** standard: covered entities must limit PHI use and disclosure to the minimum necessary, and implement role-based access policies for workforce members. (Reference, not fetched: [HHS minimum necessary](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/minimum-necessary-requirement/index.html))
- **FHIR security building blocks** (reference, not fetched):
  - FHIR [security labels](https://hl7.org/fhir/R4/security-labels.html) (confidentiality codes such as N, R, V; sensitivity categories such as HIV or mental health)
  - [Consent resource](https://hl7.org/fhir/R4/consent.html)
  - purpose-of-use codes (including BTG / "break the glass")
  - AuditEvent
- DHIS2 appears in Bangladesh's Digital Health Strategy acronym list, consistent with its use in DGHS's health information system. — [DGHS strategy PDF](https://dghs.portal.gov.bd/sites/default/files/files/dghs.portal.gov.bd/page/4124d18a_ab99_40e2_8fef_ff4052948739/2024-04-23-07-09-0e2e4af1153a33f0a651103801c4a5ad.pdf)
- **Open-source projects** (reference, not fetched):
  - [HAPI FHIR](https://hapifhir.io/): Java FHIR server and library
  - [Medplum](https://www.medplum.com/): TypeScript FHIR-native platform with AccessPolicy-based ABAC and SMART support
  - [OpenMRS](https://openmrs.org/), with an FHIR2 module
  - [Bahmni](https://www.bahmni.org/): OpenMRS-based hospital system used in South Asia
  - [DHIS2](https://dhis2.org/)
  - [Keycloak](https://www.keycloak.org/): OIDC/OAuth2 identity provider, usable as a SMART authorization server with extensions

### Inferences
- **Recommended access model:**
  - Keycloak handles identity, MFA and coarse roles (doctor, nurse, resident, pharmacist, admin, auditor, patient).
  - A policy engine (for example, Medplum AccessPolicy, OPA or XACML-style rules) enforces ABAC: care-team membership, facility, encounter status, consent directives and FHIR security labels.
  - Break-the-glass grants time-boxed access with a mandatory reason, real-time alerting and after-the-fact review.
  - Every access goes to an AuditEvent stream.
- **AI-specific rules:**
  - The retriever and LLM must operate under the requesting clinician's access scope, so the AI cannot surface data the user is not allowed to see.
  - AI outputs carry Provenance and remain drafts until signed.
- **Bangladesh deployments:** OpenMRS/Bahmni familiarity and DHIS2 reporting compatibility could ease integration with government and NGO facilities. Whether DGHS's Shared Health Record (SHR) uses FHIR was not verified.

### Gaps
- No 2025–2026 source on RBAC/ABAC best practice specific to clinical AI was fetched.
- Did not verify the current Bahmni and OpenMRS deployment footprint in Bangladesh, or the DGHS Shared Health Record's technical standard.
- Did not verify Medplum or HAPI licensing terms (both believed Apache 2.0, not confirmed this session).

## 6. Copyright: textbook RAG and content licensing

### Takeaway
Chunking, storing and serving passages of Cecil, Davidson or Nelson in a commercial product without a license is high-risk.
- **US courts:** no case has yet held RAG to be fair use. The Cohere case is proceeding past dismissal on RAG and verbatim-output claims, and the US Copyright Office has said RAG that summarizes retrieved content is less likely to be transformative.
- **Market practice:** serious players license content. OpenEvidence signed deals with NEJM, JAMA, Wiley and Springer Nature; Elsevier and Wolters Kluwer build AI on their own copyright-cleared content, and Elsevier's ClinicalKey AI already includes **Nelson Textbook of Pediatrics**.
- **Safer alternatives:** open-licensed guidelines, plus licensing deals for textbooks.

### Cited Findings
- **Cohere case:** in November 2025, Judge Colleen McMahon (SDNY) denied Cohere's motion to dismiss publishers' claims (Advance Local, Condé Nast and others). She said fair use is fact-bound and belongs at summary judgment. Claims based on crawling websites for real-time RAG responses, and on verbatim-copy outputs, were not challenged and proceed. — [Press Gazette](https://pressgazette.co.uk/media_law/news-publishers-cohere-ai-copyright-lawsuit-motion-to-dismiss/); [News/Media Alliance](https://www.newsmediaalliance.org/judge-denies-cohere-motion-to-dismiss/); [ChatGPT Is Eating the World, 2025-11-14](https://chatgptiseatingtheworld.com/2025/11/14/cohere-loses-its-partial-motion-to-dismiss-advance-local-medias-direct-copyright-infringement-claim/)
- **Perplexity:** sued by News Corp/Dow Jones (October 2024), The New York Times (December 5, 2025), and Britannica and Merriam-Webster. No merits ruling was found. — [Press Gazette AI rulings tracker](https://pressgazette.co.uk/media_law/ai-legal-rulings/); [The Media Brain](https://themediabrain.substack.com/p/perplexitys-use-of-rag-opens-up-3)
- **US Copyright Office:** its report (Part 3, generative AI training) reportedly says RAG is less likely to be transformative where the purpose is to generate outputs that summarize or abridge retrieved content. This is reported second-hand. — [Tech Policy Press](https://techpolicy.press/the-missing-fair-use-argument-in-the-copyright-battle-over-ai-summaries); [RightsTech](https://rightstech.substack.com/p/from-rag-to-riches)
- **Thomson Reuters v. Ross:** the court rejected fair use for AI built on Westlaw headnotes. Commentators say this leaves room for fair use where outputs don't compete with the source. A medical RAG answering the same questions as the textbook would compete directly. — [DeepLearning.AI The Batch](https://www.deeplearning.ai/the-batch/u-s-court-rejects-fair-use-defense-in-thomson-reuters-ai-lawsuit)
- **OpenEvidence licensing deals:**
  - NEJM Group, February 19, 2025: multi-year; content from 1990 onward across NEJM, NEJM Evidence, NEJM AI, Catalyst and Journal Watch.
  - JAMA Network, June 2025: multi-year; 13 journals, full text and multimedia.
  - Wiley, March 2026: more than 400 journals and books plus the Cochrane Database of Systematic Reviews. A reported 5-year deal plus an equity stake is unverified (secondary source only).
  - Springer Nature, August 2026, which says similar agreements exist with NEJM, Wiley, JAMA and specialist societies.
  - Financial terms were not disclosed.
  — [OpenEvidence–NEJM](https://openevidence.com/announcements/openevidence-and-nejm); [JAMA Network](https://media.jamanetwork.com/announcement/openevidence-and-the-jama-network-sign-strategic-content-agreement/); [Fierce Healthcare](https://www.fiercehealthcare.com/ai-and-machine-learning/jama-signs-multi-year-deal-openevidence-inform-ai-powered-medical-search); [Wiley press release 2026](https://newsroom.wiley.com/press-releases/press-release-details/2026/Wiley-and-OpenEvidence-Partner-to-Deliver-Trusted-Research-to-Physicians-at-the-Point-of-Care/default.aspx); [Springer Nature](https://group.springernature.com/fr/group/media/press-releases/open-evidence/53064470); [Sacra (equity claim, unverified)](https://sacra.com/chat/h/a220c12b-a090-4c15-9665-2b15326311cd/)
- **Elsevier ClinicalKey AI:**
  - RAG over Elsevier content described as "copyright-cleared proprietary and third-party sources."
  - Its listed sources include medical reference books such as Braunwald's Heart Disease and the **Nelson Textbook of Pediatrics** (an Elsevier title; Elsevier also publishes Goldman-Cecil Medicine and Davidson's).
  — [Elsevier ClinicalKey AI](https://www.elsevier.com/en-gb/products/clinicalkey/clinicalkey-ai)
- **Wolters Kluwer UpToDate Expert AI:** built solely on UpToDate content written by more than 7,600 clinical experts, with inline links to source topics. — [Wolters Kluwer](https://www.wolterskluwer.com/en/solutions/uptodate/uptodate-expert-ai)
- **NCBI Bookshelf:**
  - License terms are set per document by the statement on each page, and they differ across documents.
  - Crawlers and automated processes may not systematically retrieve Bookshelf content; bulk access is only via the NLM LitArch FTP service for the Open Access subset.
  - PMC classifies CC BY-NC-ND as a non-commercial license.
  — [NCBI Bookshelf copyright](https://ncbi.nlm.nih.gov/books/about/copyright/); [PMC text mining](https://pmc.ncbi.nlm.nih.gov/tools/textmining/)
- **StatPearls:** its specific license was not confirmed this session. The researcher's recollection is that StatPearls chapters carry CC BY-NC-ND 4.0, which would bar commercial reuse; verify on a chapter page. — [NCBI Bookshelf copyright](https://ncbi.nlm.nih.gov/books/about/copyright/)
- **WHO publications** are typically CC BY-NC-SA 3.0 IGO (non-commercial). NICE content is UK-licensed and needs a licence for use outside the UK and in commercial AI products. The BNF requires a licence from the BMJ/Pharmaceutical Press. (Reference, not fetched: [WHO copyright](https://www.who.int/about/policies/publishing/copyright); [NICE re-use of content](https://www.nice.org.uk/re-using-our-content))

### Inferences
- **For the user's product:** using personally purchased Cecil, Davidson or Nelson PDFs as a commercial RAG corpus that returns passages, tables or images is very likely infringing in the US, EU and UK, and probably under Bangladesh's Copyright Act 2023 (not researched).
  - The infringement risk is highest for verbatim chunk display and for reproduced tables and figures, which the user specifically wants for management-plan extraction.
  - Elsevier, which owns Nelson, Cecil and Davidson, is itself a direct competitor with ClinicalKey AI, so a license is plausible but expensive, and enforcement is plausible.
- **Research vs. commercial use:** for a research paper or prototype (non-commercial, internal evaluation, no redistribution), the risk is lower but non-zero. Many publishers' TDM terms and the EU DSM Directive Article 3 allow research TDM by research organizations. Commercial deployment is a different matter.
- **Lower-risk corpus strategy:**
  1. Bangladesh national guidelines from DGHS and its programmes (government works; reuse terms should be checked).
  2. WHO guidelines (check the NC clause; seek WHO permission for commercial use).
  3. Open-access CC BY literature from the PMC OA subset.
  4. Openly licensed drug labels (for example, DailyMed or openFDA labels, which are US public domain).
  5. Licensed textbook or point-of-care content via a negotiated deal, including Elsevier and Wolters Kluwer API or partner programs.
  6. Clinician-authored in-house protocols.
- **Design mitigations that reduce, but do not eliminate, risk:**
  - Show short citations and links rather than full passages.
  - Keep a license-provenance field per chunk.
  - Allow per-tenant private corpora, where the hospital uploads content it has licensed.

### Gaps
- StatPearls' exact license and any commercial-licensing program were not verified.
- No Bangladesh Copyright Act 2023 analysis of TDM or AI was done.
- No information was found on whether Elsevier licenses Cecil, Davidson or Nelson content to third-party AI developers, or on what that would cost.
- The US Copyright Office report text was not fetched directly.
- Did not check licensing terms of Bangladesh national treatment guidelines (DGHS/NASP/NTP and others).
