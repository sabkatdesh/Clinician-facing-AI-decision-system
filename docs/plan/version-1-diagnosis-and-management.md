# Version 1: Diagnosis and management (Stage 1 + 2)

> Primary (English) plan. Bangla original: [bn/version-1-diagnosis-and-management.bn.md](bn/version-1-diagnosis-and-management.bn.md).
> Live doc (Bangla): https://claude.ai/artifact/KtYgt1UR9P9vnVW7ExN3GX · Written Dec 21, 2026 · Owner: Sabkat Desh

## Goal and scope

Version 1 is the first product that can be launched. It covers a patient's arrival through to a provisional diagnosis and an initial management plan, with doctor approval at every step. It starts with **pediatrics**, for non-specialist doctors at district and upazila hospitals in **Bangladesh**.

**In Version 1:**

- Stage 1: intake, systemic examination recommendation, provisional diagnosis
- Stage 2: investigation plan and supportive management
- HITL on every AI recommendation: accept, modify or override. An override must give a reason.
- Case lifecycle: each follow-up visit gets a SOAP note and a management update. A case stays open until the doctor closes it. The AI does not forecast anything in V1.

**Not in Version 1:**

- Follow-up prediction and simulation (Version 2)
- Final diagnosis and specific management plan (Version 2)
- Other specialties (gynae-obs, medicine) and international markets
- Integration with another EHR. The partner hospital runs on paper, so the system keeps its own records, structured as FHIR.

## Users and roles

V1 has four roles. Patients do not use the system themselves.

| Role | Can | Cannot |
| --- | --- | --- |
| Health assistant | Register new patients; enter intake, vitals and general exam; view the AI's exam recommendation | Approve a diagnosis or management |
| Doctor | Accept / modify / override at every HITL step; enter exam findings; give the final sign-off | Change another doctor's signed note |
| Senior doctor / consultant | See all patients in their own unit; review overrides | Delete the audit log |
| Admin | Create users and roles; manage hospital settings | See patients' clinical data (except via break-the-glass) |

## Stage 1: intake to provisional diagnosis

In Stage 1 the AI makes three proposals. None of them moves forward until the doctor approves it.

```mermaid
flowchart TD
    A[Intake: health assistant<br/>patient info, complaint, vitals, general exam] --> B[AI: structure complaint 1A<br/>free text to structured data]
    B --> C[AI: recommend systemic exam 1B<br/>primary + 2 alternatives, with reasons and sources]
    C --> D[HITL 1: doctor approves exam<br/>accept / modify / override with reason]
    D --> E[HITL 2: doctor enters exam findings<br/>separate field per system]
    E --> F[AI: provisional diagnosis<br/>disease card + rules, ranked differentials]
    F --> G{Evidence complete and<br/>confidence sufficient?}
    G -- No --> H[HITL 3b: missing data<br/>doctor answers AI's questions · max 3 rounds]
    H -- re-run --> F
    G -- Yes --> I[HITL 3: doctor reviews diagnosis<br/>accept / override with reason]
    I --> J[Go to Stage 2<br/>investigation and management]
```

The loop runs when the evidence is incomplete or the top 2 diagnoses are very close. The AI then asks the doctor specific questions and re-runs the diagnosis. After three rounds, if it is still uncertain, the decision goes straight to the doctor.

## Stage 2: investigation and supportive management

Stage 2 starts automatically once the doctor approves the provisional diagnosis. Every AI proposal first passes a rule-based safety check, and only then reaches the doctor.

1. **Investigation plan.** For each lab or imaging test, the plan gives:
   - the reason for the test;
   - its priority (urgent or routine);
   - which result would confirm the diagnosis and which would rule it out.
2. **Supportive management:** medicines, fluids, diet, rest and counseling. A deterministic **dosing engine** calculates doses from the child's weight. The LLM does not.
3. **Safety check:** drug–allergy, drug–drug interaction, maximum dose and red-flag rules. If a rule is broken, the proposal is blocked and the doctor sees why.
4. **HITL:** the doctor accepts, modifies or overrides the whole plan or each item in it. An override must give a reason.
5. **Storage:** the approved plan is stored as FHIR resources (ServiceRequest, MedicationRequest, CarePlan). Each resource goes from *draft* to *signed*.
6. **Follow-up note:** at the next visit the doctor writes a SOAP note, and the AI proposes a management update for the patient's current state (see the case lifecycle below). These notes become the data for Version 2.

## Case lifecycle: follow-up and case closure

Each illness of each patient gets one case (FHIR **EpisodeOfCare**). The case stays open until the doctor closes it. Each visit is a separate **Encounter**.

```mermaid
stateDiagram-v2
    [*] --> Active: Stage 1+2 done, next visit date set
    Active --> Active: follow-up visit → management update
    Active --> FollowUpDue: date passed
    FollowUpDue --> Active: patient came
    FollowUpDue --> LostToFollowUp: N days passed (default 15)
    LostToFollowUp --> Active: returned → case reopens
    Active --> Closed: doctor closes (healed / referred / died)
    Closed --> [*]
```

1. **First visit:** after Stage 1 and 2 the case is **Active**, and the doctor sets the next visit date.
2. **Next visit:**
   - The doctor writes a SOAP note.
   - The AI proposes a management update for the patient's current state: step up, step down, stop, or order new tests.
   - The doctor approves it or overrides it.
   - This repeats at every visit.
3. **Date passed:** the case becomes **Follow-up due**, and the doctor's list shows which patients did not come.
4. **Still absent after N days:** the case becomes **Lost to follow-up**, not *resolved*. The hospital sets N; the default is 15 days.
5. **Patient returns:** the case becomes **Active** again. The log records when it went inactive, when it reopened, and who reopened it.
6. **Closed:** only a doctor can close a case, and must give a reason: healed, referred, or died.

The system never marks a case "resolved" on its own. A patient may stay away because they recovered, went to another hospital, or got worse. Every state change goes into the audit log: who, when and what.

## What exists in code vs. what must be built

Most of Stage 1 works. Stage 2, the safety engine and the new knowledge base are still to do.

**Exists now (`app/` and `frontend/`):**

- 5-step intake form (Step1Who → Step5History)
- Stage 1A complaint extraction, 1B exam recommendation, and screens for HITL 1–3 and 3b
- LangGraph pipeline, Postgres checkpointing, Celery worker
- CRAG verification: 6-step chain-of-thought, 0.90 threshold, max 3 attempts
- Weaviate retrieval, Cohere rerank, chapter matching
- In Supabase: doctor auth, patient, session, HITL log, final report

**To build or change:**

- [ ] Stage 2 nodes and screens: investigation plan, supportive management
- [ ] Pediatric dosing engine and safety rules (allergy, interaction, red flag)
- [ ] New ingestion pipeline and disease-card knowledge base
- [ ] Calibrated confidence instead of the self-reported 0.90
- [ ] Role-based access with the four roles (today there is only doctor login)
- [ ] Store data as FHIR resources, with Provenance and AuditEvent logs; FHIR API and a SMART on FHIR sandbox demo
- [ ] Store the override reason as its own structured field
- [ ] Keep data inside Bangladesh (PDPO 2025)

## Knowledge base and retrieval

Searching smaller chunks will not stop half-retrieval. Instead, each disease gets one complete, verified **disease card**. The whole card goes to the model at once, so no part of the management section gets lost.

**A disease card contains:**

- definition and diagnostic criteria;
- the systemic exams it needs, and investigations;
- first-line and escalation management;
- weight-based doses;
- red flags and complications;
- a source for every fact (book, chapter, page).

**How cards are made:**

1. **Parse the PDF.**
   - Use PaddleOCR-VL (Apache-2.0), with Mistral OCR as a second parser for hard pages.
   - A table is kept whole as one unit.
   - A flowchart is kept as the image plus a text version of its decision paths.
2. **Build the book's heading tree**, and join all sections about one disease.
3. **Draft the card** with an LLM against a fixed schema, written in our own words.
4. **A pediatrician reviews and approves the card.** Only approved cards go into the product.

**Retrieval:**

1. Use hybrid search plus rerank on the patient data to pick the cards of likely diseases.
2. Give the whole card to the model.
3. For a question the cards don't cover, return the book's full parent section, not a small chunk.

**Copyright:**

- Cecil, Davidson and Nelson are copyrighted Elsevier books. The product will not contain book text verbatim. It holds only cards written in our own words, plus citations.
- WHO and Bangladesh national guidelines (IMCI etc.) will be added.
- Get legal advice before launch.

## Safety, confidence and rule-based engines

Where an error could harm the patient, the LLM does not decide. Those tasks run on fixed rules.

**Rule-based engines (no LLM):**

- **Dosing:** dose by weight and age, maximum-dose limits, fluid calculation
- **Interaction:** drug–drug and drug–allergy checks against the local drug list (formulary)
- **Red flag:** rules like the IMCI danger signs, which always raise an alert whatever the AI answers
- **Vitals:** flag any value outside the normal range for the patient's age

**Confidence:** an LLM's self-reported confidence cannot be trusted. One JMIR 2025 study found it correlated r = −0.40 with accuracy. So instead of the 0.90 threshold:

- Run the same question several times and measure how much the answers agree (self-consistency), together with token probabilities.
- If the top 2 diagnoses are close, or a card's criteria are not fully met, ask the doctor for the missing data.
- Set the threshold on the gold set, not by guesswork.

**Other rules:**

- Every AI output is a draft. Nothing is final without the doctor's signature.
- Every recommendation shows its card source, so the doctor can check it.

## Privacy, FHIR and RBAC

V1 does not need full EHR integration. The structures below must be in place now, because adding them later costs far more.

- **FHIR R4 structure:** Patient, Encounter, Observation, Condition, ServiceRequest, MedicationRequest, CarePlan, plus EpisodeOfCare for cases. The open-source server is HAPI FHIR or Medplum.
- **Audit:** every AI output is logged as FHIR Provenance and AuditEvent, together with the cards it used, the model version and the doctor's decision. No one can delete these logs.
- **Access control:**
  - Keycloak roles, as in the roles table above.
  - Care-team rules: a doctor sees only their own patients.
  - Break-the-glass for emergencies, logged with a reason.
- **AI follows the same rules:** retrieval and the pipeline run with the permissions of the user who triggered them.
- **Data residency:**
  - PDPO 2025 restricts sending data outside Bangladesh.
  - Either keep patient data on in-country servers, or strip names and addresses before sending anything to an LLM.
  - Still to verify: whether the law has been finalized.
- **Encryption:** at rest and in transit.

**Interoperability demo.** Use a public sandbox, with no hospital EHR, to show that the system can plug into any FHIR-capable EHR.

- **FHIR R4 API:** read and write patients, encounters, observations, conditions and plans in FHIR format.
- **SMART on FHIR app:** run in the SMART Health IT sandbox, later in Epic's developer sandbox. The app launches inside the EHR, reads a test patient's data and shows a diagnosis.
- **CDS Hooks:** the system shows suggestion cards by itself when a patient is opened in the EHR (`patient-view`) or a medicine is ordered (`order-sign`).
- **Evidence:** a demo video and link to show investors, reviewers and hospitals.

## Working in a paper-based hospital

The partner hospital still keeps paper records. V1 therefore needs no EHR integration: the system itself is the patient's only digital record.

- **Fast data entry:** dropdowns, pre-filled options, short forms.
  - If entry takes longer than paper, doctors won't use it. Silent mode therefore measures the time per patient.
  - Bangla and English voice input come later.
- **Printing:** approved prescriptions, investigation lists and follow-up notes can be printed and filed, because the rest of the hospital still works on paper.
- **Records and backup:** this is the only digital copy. Automatic backups and restore tests must run from day one. This follow-up data is the foundation of Version 2.
- **Open question:** whether the system must work offline when the internet is weak. Decide after checking the partner hospital's connectivity.

## Evaluation and launch criteria

V1 launches in three phases, each gated by criteria.

1. **Offline evaluation** on a gold set of 100–200 Bangladeshi cases built by a pediatrician.
   - Measures:
     - top-3 diagnosis accuracy;
     - how much of the management checklist is covered;
     - dosing errors;
     - missed red flags;
     - calibration.
   - Compare against a GPT-5-class model working alone.
2. **Silent mode:** runs on real patients at the partner hospital, but doctors don't see the AI output. Afterwards, compare the AI output with the doctors' decisions.
3. **Live pilot:** with a few doctors. All overrides and errors are reviewed every week.

**Gate to pass before each phase:**

- [ ] No serious dosing error and no missed red flag on the gold set
- [ ] All cards approved by a pediatrician
- [ ] Audit log and role-based access tested
- [ ] Written permission from the partner hospital, and ethics approval
- [ ] Legal advice on copyright and PDPO

**Open question:** the accuracy target. Set it after the first gold-set results.
