# Pediatric input screens: AI review, 2026-12-30

**This is an AI review, not a doctor's.** It approves nothing and is not a clinical sign-off (ADR 0023). A real pediatrician must check every point before any clinical use. The strongest verdict used here is "no objection (AI)".

Page numbers are printed pages. "IMCI p.N" means the chart page in our transcript of BD IMCI 2019. "Judgement" means no source was used.

Sources: Nelson = Nelson Essentials; WHO = WHO Pocket Book, 2nd ed.; Mollah = Step on to Paediatrics (2017); IMCI = BD IMCI 2019; Dengue = BD dengue guideline 2025.

## Summary, ranked by patient risk

1. "All normal" records history questions and instrument-dependent signs as absent.
2. Several IMCI danger and severity signs have no item on the exam list.
3. The targeted questions can put the wrong thing into a lab field, and a typed "normal" counts as a positive finding.
4. The infant systolic BP limit flags very little; a stricter table is on another page of the same book.
5. SpO2 and temperature give no hint at all.
6. Young infants get the older child's screen.

## 1. "All normal" (examPayload.ts:46-57)

It marks every visible item without `more` or `measureOnly` as absent.

| Items | Problem | Proposed change | Basis |
| --- | --- | --- | --- |
| `danger.cannot_drink`, `danger.vomits_all`, `danger.convulsions` (examCatalog.ts:55-57) | These are asked, not examined. One tap records "no convulsions" and "can drink" without any question. It is the highest-risk tap on the screen, and the section opens by default. | No "All normal" on danger signs, or exclude these three. | IMCI p.3 (ask, then look) |
| `ent.ear_discharge` "Ear discharge or red eardrum" | Records a normal eardrum without an otoscope. | Split into "Ear discharge" (core) and "Red eardrum" (`more`). Add "Tender swelling behind the ear" (core). | IMCI p.7; judgement |
| `ent.red_throat`, `ent.tonsil_exudate` | Need a torch and tongue depressor. A missed membrane matters. | Make `more`, or keep out of "All normal". | Judgement |
| `cvs.murmur`, `cvs.gallop`, `rs.crackles`, `rs.wheeze`, `rs.air_entry` | Need auscultation. | Keep, but show "needs stethoscope" beside the button. | Judgement |
| `cns.fontanelle`, `cns.tone`, `cns.focal_weakness`, `cns.neck_stiffness` | Each needs a deliberate manoeuvre. | Keep. The list of what was marked is already shown, which helps. | Judgement |
| `skin.rash`, `skin.bleeding` | True only if the child was undressed. | Keep, with a note. | Judgement |
| `circulation.cap_refill`, `skin_pinch`, `cold_hands`, `weak_pulse` | Need touch and timing. | Keep, with a note. | Judgement |
| `nutrition.wasting` | "No visible wasting" can read as "no malnutrition" while oedema and MUAC were never checked. | Exclude from "All normal". | IMCI p.8 |

Related: `git.umbilicus` is under "More", so a newborn's umbilicus is not on screen. Make it a core item under 2 months (IMCI p.29).

## 2. Exam list

### Missing

| Add | Why | Basis |
| --- | --- | --- |
| Central cyanosis | Danger sign; no item anywhere. | IMCI p.29; WHO p.52 |
| Convulsing now | Different from a history of convulsions. | IMCI p.3 |
| Palmar pallor (some, severe) | Anaemia and malaria severity. No pallor item at all. | IMCI p.9 |
| Jaundice (eyes or skin; palms and soles) | No item at all. Yellow palms and soles is urgent in a young infant. | IMCI p.30 |
| Restless or irritable; drinks eagerly; drinks poorly | Without them "some dehydration" cannot be classified. | IMCI p.5 |
| Oedema of both feet, in Nutrition, core | Now only under CVS, so it is missed if CVS is not opened. | IMCI p.8 |
| Under 2 months: not feeding well; movement only when stimulated or none; apnoea; skin pustules; major bleeding | Young-infant severity signs. | IMCI p.29; WHO p.52 |
| Tourniquet test (`more`) | Used in dengue assessment. | Dengue p.31 |
| Mouth ulcers or thrush | Measles complications; young-infant feeding. | IMCI p.6, p.32 |
| Deep (acidotic) breathing; enlarged lymph nodes; neck swelling | Commonly recorded. | Judgement |

### Wrong or unclear

- `circulation.cap_refill` "over 3 s": Dengue p.34 treats normal as under 2 s, and Mollah p.149 uses over 2 s. A 2.5 s refill in dengue would be recorded absent. Offer options "over 2 s" and "over 3 s".
- `circulation.skin_pinch` and `sunken_eyes`: dehydration is over-called and hard to judge in severe acute malnutrition (WHO p.203, p.19). Show a note when wasting or low MUAC is recorded.
- `nutrition.muac` (examPayload.ts:25): any value is sent as `present`, so a normal 15 cm enters retrieval as a positive sign. Send it as a value, not a sign. No cut-off is shown; IMCI p.8 gives under 115 mm (11.5 cm) severe and 115 to under 125 mm moderate, from 6 months. The screen takes cm.
- `skin.bleeding` overlaps the `petechial` option of `skin.rash`. Judgement.
- `danger.lethargic` and `danger.avpu` can be recorded in contradiction. Judgement.

### Age limits

- `cns.kernig`: may not be present under 18 months (Mollah p.241). Show that warning, or hide it under that age. A recorded "absent" in an infant is falsely reassuring.
- `cns.neck_stiffness`: same concern in young infants (judgement).
- `cns.fontanelle` under 18 months: my search found no closure age in our sources. No objection (AI) to the limit; judgement.
- `gus.flank`, `gus.suprapubic`: hard to interpret in young infants (judgement).
- `examCatalog.ts` has only `maxAgeMonths`. The young-infant items need that too (under 2 months) so older children do not see them.

## 3. Existing bands, checked against the page text

| Band | Result |
| --- | --- |
| Hb, Hct, WBC (Nelson p.565, Table 149.2) | All eight numbers and ages for each of the three tests match. |
| Heart rate, systolic BP (WHO p.261, Table 30) | All match. |
| Respiratory rate under 5 y (Mollah p.92) | Match. |
| Respiratory rate 5 y and over (Nelson p.509, Table 133.2) | Match. |

I checked the parser's text, not the page images, except where said below.

Concerns with what matches:

- **Systolic BP.** WHO p.18 (triage) gives normal ranges far stricter than Table 30. With the current band a 10-month-old at 65 mmHg shows no flag. Proposed replacement (lower limits are the sensitive part; a doctor must choose between the two tables):

```yaml
bp_systolic:
  bands:
    - {from: 0d,  to: 3mo, low: 65, high: 85,  source: who, page: 18, provisional: true}
    - {from: 3mo, to: 6mo, low: 70, high: 90,  source: who, page: 18, provisional: true}
    - {from: 6mo, to: 1y,  low: 80, high: 100, source: who, page: 18, provisional: true}
    - {from: 1y,  to: 3y,  low: 90, high: 105, source: who, page: 18, provisional: true}
    - {from: 3y,  to: 6y,  low: 95, high: 110, source: who, page: 18, provisional: true}
```

- **Heart rate.** WHO p.121 counts over 120/min from 12 months to 5 years as tachycardia when assessing heart failure. The band allows up to 150 (1 to 3 y) and 140 (3 to 6 y).
- **Respiratory rate.** Under 5 years there is no lower limit, so a rate of 10 shows nothing. WHO p.53 treats under 20/min in a young infant as too slow. The yaml allows one source per band, so adding `low: 20` under 2 months needs a way to cite a second page.
- A very low Hb (3 g/dL) reads the same as a slightly low one ("below the range").

## 4. Tests and ages with no band

**Fix first:** `rangeText` (labPayload.ts:84-92) shows "No sourced range" for a band with only `low` or only `high`, while `hintFor` still flags it. Add those two cases before adding any one-sided band.

### Proposed, stated in our sources

```yaml
platelets:
  bands:
    - {from: 0d, to: 19y, low: 150000, source: nelson, page: 583, provisional: true}   # no age stated
sodium:
  bands:
    - {from: 0d, to: 19y, low: 135, high: 145, source: mollah, page: 314, provisional: true}   # no age stated
potassium:
  bands:
    - {from: 28d, to: 19y, low: 3.5, high: 5.5, source: mollah, page: 314, provisional: true}  # no age stated; not used for newborns (judgement)
calcium:   # total calcium, mg/dL
  bands:
    - {from: 0d,  to: 28d, low: 7, source: nelson, page: 234, provisional: true}
    - {from: 28d, to: 19y, low: 8.4, high: 10.2, source: mollah, page: 314, provisional: true}  # no age stated
glucose:   # mmol/L
  bands:
    - {from: 0d,  to: 2mo, low: 2.2, source: who, page: 53, provisional: true}
    - {from: 2mo, to: 19y, low: 2.5, source: who, page: 24, provisional: true}
hb:        # fills two gaps; lower limit for anaemia only
  bands:
    - {from: 2mo, to: 3mo, low: 9.3, source: who, page: 307, provisional: true}
    - {from: 4mo, to: 6mo, low: 9.3, source: who, page: 307, provisional: true}
hct:
  bands:
    - {from: 2mo, to: 3mo, low: 27, source: who, page: 307, provisional: true}
    - {from: 4mo, to: 6mo, low: 27, source: who, page: 307, provisional: true}
wbc:       # newborn sepsis screen, lower limit only
  bands:
    - {from: 0d,  to: 14d, low: 5000, source: mollah, page: 61, provisional: true}
    - {from: 21d, to: 28d, low: 5000, source: mollah, page: 61, provisional: true}
```

Vitals (under `vitals:`; `temperature` is a new entry and needs an `imci` source key):

```yaml
spo2:
  bands:
    - {from: 0d, to: 19y, low: 95, source: who, page: 315, provisional: true}
temperature:   # axillary, degrees C
  bands:
    - {from: 0d,  to: 2mo, low: 35.5, high_from: 37.5, source: imci, page: 29, provisional: true}
    - {from: 2mo, to: 5y,  high_from: 37.5, source: imci, page: 6, provisional: true}
```

Caveats:

- **Glucose.** In severe acute malnutrition the limit is under 3.0 mmol/L (WHO p.201, p.24). The engine does not know nutrition status, so 2.7 would show "in range" in such a child. Show this beside the hint. Mollah p.67 also treats a newborn under 50 mg/dL (about 2.8) as hypoglycaemic, stricter than WHO p.53; a doctor must pick. High side: Mollah p.226 and Nelson p.639 give about 11.1 mmol/L as a diabetes criterion, not a normal range.
- **Calcium, newborn.** Only a lower limit for the newborn is given.
- **SpO2.** Under 90% is the oxygen and severe-pneumonia threshold (WHO p.315; IMCI p.4). 95% is the normal floor. A single flag cannot show both; the hint should name the 90% threshold too. SpO2 also needs a `hint()` call in Step3Vitals.tsx:118-123.
- **Temperature.** The hint must convert Fahrenheit first (Step3Vitals.tsx passes the typed number). WHO p.52 uses over 38 for young infants; IMCI's 37.5 is more sensitive.
- **WHO p.307 Hb.** It is written for children under 6 years in a treatment chapter; I did not apply it under 2 months. A doctor should confirm.

### Do not add as a range flag

- **Bilirubin.** Nelson p.250 gives evaluation thresholds for term infants (over 5 mg/dL on day 1, over 13 later). WHO p.65 gives phototherapy thresholds by day and risk, some lower than 13. An "in range" reading could falsely reassure for a preterm or ill baby. No normal range for older children: not in our sources.

### Not in our sources

| Test | Note |
| --- | --- |
| CRP | No general cut-off. Mollah p.61 says only "positive" for newborn sepsis. The "over 1 mg/dL" on that page belongs to haptoglobin (checked by line position), so do not use it for CRP. |
| ESR | No normal range. Mollah p.61 gives micro-ESR (a different test) over 15 mm for newborns; Nelson p.746 uses over 20 mm/h only to tell joint infection from synovitis. |
| Creatinine | No age range. WHO p.157 gives over 265 umol/L as a severe malaria sign only. |
| Neutrophils (%) | No percentage range. Nelson p.565 gives means only for children. Nelson p.301 and p.309 define neutropenia by absolute count (under 1500/mm3 over 1 year), and Mollah p.61 gives under 2500 for term newborns. That needs a new absolute-count test. |
| Hb, Hct, WBC, 13 years and over | Nelson p.565 has an "adult" row with no starting age. |
| WBC, 4 to 5 months, and 1 to 3 months outside the existing band | Nothing found. |
| Platelets, upper limit | Nothing found. |

I did not search for heart rate or BP limits from 6 years.

## 5. Targeted questions (missing.py, HITL3bMissingData.tsx)

Ranked. Examples come from running `lab_code` and `observable` over `data/cards/*/card.json`.

1. **A typed result counts as positive.** For a non-lab test or examination item the doctor types free text. `findings.py:57-58` stores it as `value`, and `retrieval_findings` (line 109) puts it in positives. "Neck stiffness ...: normal" or "negative" supports the disease. Fix: offer normal/abnormal, and send normal as absent.
2. **Physical signs asked as a lab value.** Rickets `required_exams`: "Check for signs of low calcium: tetany, seizure or stridor" and the carpopedal spasm claim both open a serum calcium field. The signs are never asked. Fix: map tests from `investigations` and `diagnostic_criteria` only, or skip claims that speak of signs.
3. **Wrong test (missing.py:25-40).**
   - "...glucose-6-phosphate dehydrogenase screening" opens **blood glucose**.
   - "Direct bilirubin above 1.5 mg/dL" and "Direct-reacting hyperbilirubinemia..." open **total bilirubin**. A direct value entered there is wrong data.
   - "Haemoglobin electrophoresis ..." and "... fetal haemoglobin falls ..." open **Hb in g/dL**.
   - "Rachitic index" opens serum calcium.
4. **Compound claim reduced to one number.** Dengue: "fever 2-7 days plus two of nausea, vomiting, rash, aches, positive tourniquet test, WBC <5000/mm3" opens only a WBC field; the rest is not asked.
5. **Non-questions.** Advice and facts pass the filter: "Without glucose testing in that situation, give oral sugar or IV glucose", "Use a quick glucose test when one is available", "Mollah's reference Hb ... is not a cut-off", "In Table 150.3 ...". These can use up the five slots.
6. **Present or Absent on a multi-part claim** records the whole sentence as true or false (judgement).
7. **Only the top two conditions are asked** (missing.py:69). A must-not-miss condition ranked third gets no question (judgement).
8. The "limit not adjusted for age" warning is useful. No objection (AI).

`labPayload.ts`: no objection (AI) to what it sends. The only issue is the one-sided range text in section 4.

## Not checked

- The screens were not run; this is from the code.
- The medical content of the cards, the diagnosis output, `LabPanel` and `LabPhoto`.
- Page images, apart from the line positions on Mollah p.61.
- The Bangla IMCI chart and Bangla wording.
- Unit conversion factors and the `possible` limits.
