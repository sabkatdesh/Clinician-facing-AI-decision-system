# Version 2: Follow-up prediction and final management (Stage 3 + 4)

> Primary (English) plan. Bangla original: [bn/version-2-follow-up-and-final-management.bn.md](bn/version-2-follow-up-and-final-management.bn.md).
> Live doc (Bangla): https://claude.ai/artifact/Nbc92PaRvEPhrFqAV5p94X · Written Dec 21, 2026 · Owner: Sabkat Desh
> Builds on [Version 1](version-1-diagnosis-and-management.md).

## Goal and why it is a separate version

Version 2 adds the later part of treatment:

- predicting the patient's state before each follow-up;
- comparing that prediction with the actual state;
- at the end, a final diagnosis and a specific management plan.

It is a separate version for four reasons:

- **It needs data.** Good prediction needs longitudinal follow-up data from real patients. That data builds up as Version 1 is used.
- **It is the hardest part.** Even an experienced doctor cannot be sure how a patient will be tomorrow on today's treatment.
- **It carries more regulatory risk.** A predictive feature looks like risk prediction, which is much more likely to count as a medical device.
- **It is the most novel idea.** No commercial product was found that predicts the next SOAP note and compares it with the real one. So it is proven in research first, and only then brought into the product.

## Entry criteria

V2 features reach the product only when all criteria below are met. The research work can start earlier.

- [ ] Version 1 is live in at least one hospital, and doctors use it regularly
- [ ] Each patient's diagnosis, plan and every follow-up SOAP note are being stored in structured form
- [ ] All overrides are stored with their reasons
- [ ] Research has published follow-up prediction results, or has at least shown a low false-alarm rate
- [ ] Ethics approval and permission to use patient data

Open question: how many patients' data are needed. Decide after the first research results.

## Stage 3: follow-up prediction

Before each follow-up the AI predicts how the patient will be. If the actual state doesn't match, the system stops and alerts the doctor.

```mermaid
flowchart TD
    A[Stage 2 approved plan<br/>treatment starts] --> B[AI: predict next follow-up<br/>expected ranges for vitals, symptoms, assessment]
    B --> C[Follow-up: doctor writes actual SOAP<br/>Subjective, Objective, Assessment, Plan]
    C --> D[AI: compare prediction vs actual<br/>match score per measure]
    D --> E{Match above threshold?}
    E -- No --> F[System hold<br/>doctor sees the mismatch · doctor gives new plan]
    F -- next prediction --> B
    E -- Yes --> G[AI: propose next plan<br/>HITL: doctor approves or overrides with reason]
    G --> H{Treatment finished?}
    H -- No --> B
    H -- Yes --> I[Go to Stage 4<br/>final diagnosis and specific management]
```

- **Match:** the AI proposes the next plan and the loop continues.
- **Mismatch:** the system predicts again, from the new plan the doctor gives.
- **Threshold:** the design uses 0.6 as a starting value. Tune it on real data.

## Stage 4: final diagnosis and specific management

When follow-up and test results are in, the AI proposes a final diagnosis and a specific treatment plan. The doctor makes the final decision.

1. **Final diagnosis:** the main diagnosis plus 2 alternatives, with the evidence for and against each, and card sources.
2. **Specific management:** medicines, therapy, diet, activity and counseling. Doses and interactions are still checked by the rule-based engines.
3. **Next follow-up:** when to come back, what to check, and which symptoms mean coming back early.
4. **HITL:** accept, modify or override. An override must give a reason.
5. **Discharge summary:** a report built from the approved plan and stored as a FHIR **Composition**.

Stage 4 is not very new in itself: it reuses most of Stage 2's engines and the disease cards. So the main work of V2 is really Stage 3.

## Data and modeling approach

The system predicts a few measurable items, not the whole SOAP note. That makes the comparison simpler and more trustworthy.

**What is predicted (defined in each disease card):**

- **Vitals:** expected ranges for temperature, heart rate, respiratory rate and SpO2
- **Key symptoms and signs:** improved / static / worse
- **Expected test results**
- **Overall assessment**

**Comparison:**

- Extract the same items from the actual note and measure the match for each one.
- A low match raises a **deviation** alert. Either the diagnosis may be wrong, or the patient is getting worse.
- The design's 0.6 threshold is only a starting guess. Tune it on real data.

**Data sources:**

1. Public ICU and hospital datasets such as MIMIC-IV, for the first experiments and the paper
2. Follow-up data on Bangladeshi children collected through V1, for local validation

**Model:**

- At first, the LLM predicts from the expected disease course in the card.
- Once enough data exists, compare it with structured trajectory models such as Foresight 2 and EHR2Path.

## Research track and papers

V2 starts as research. The first paper can be written before the product exists.

| Paper | Core question | Data | Suitable venues |
| --- | --- | --- | --- |
| Forecasting the next SOAP note | Can the deviation between predicted and actual notes catch a wrong diagnosis or deterioration early? | MIMIC-IV, then local data | ML4H, MLHC, JAMIA |
| Clinician override dataset | Where and why do doctors reject the AI, and can the model learn from it? | V1 override logs | JAMIA, npj Digital Medicine |
| Prospective evaluation in Bangladeshi pediatrics | Do doctors with AI make fewer errors than doctors without it? | Partner-hospital patients | npj Digital Medicine, Lancet Digital Health |

Before writing the first paper, search again for prior work on note-level forecasting. The first search found only structured event forecasting.

## Risks and regulation

V2's features are the main reason the product could count as a medical device. So they come last, and with the most care.

| Risk | Why | Mitigation |
| --- | --- | --- |
| False reassurance | A "patient is improving" prediction can make the doctor less vigilant | Show the prediction to the doctor only as an alert when it deviates; red-flag rules always run |
| Medical device classification | Under FDA's Jan 2026 CDS guidance, risk scores and predictions count as devices; under EU MDR Rule 11, at least Class IIa | Research and pilot in Bangladesh only at first; ISO 14971 and IEC 62304 before going abroad |
| Unclear Bangladesh rules | DGDA treats software as a device, but no software-specific guideline exists yet (third-party source) | Ask DGDA directly before launch |
| Too little data | Data from one hospital may not generalize | Don't put it in the product before validating at several hospitals |
| Patient privacy | Longitudinal data is more sensitive; PDPO 2025 restricts sending data abroad | De-identified data for research; store on in-country servers |
