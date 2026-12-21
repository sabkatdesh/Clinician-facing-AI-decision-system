# Gold set guide (for the pediatrician)

This guide tells you how to write the test material that measures the system. You write medicine; Claude turns it into files.

You can write in **Word, Google Docs or a spreadsheet**, in English or Bangla. Claude converts it to the formats below, then you check the conversion once.

**Never use a real patient.** Every case is invented, though it should look like a real Bangladeshi child at a district or upazila hospital.

## Part 1: choose the 10 diseases (needed before M04)

Pick the 10 most common or most important pediatric conditions at your hospital. Include at least two where missing the diagnosis is dangerous (for example sepsis or meningitis). For each, give:
- name, plus common local names or synonyms;
- why it is on the list (common / dangerous / both).

## Part 2: must-have facts per disease (needed before M05)

For each disease, list **15–40 short facts** a doctor must have to diagnose and start management. Write one fact per line, one idea each.

| Category | Examples of the form, not real content |
| --- | --- |
| Diagnostic criteria | "Diagnosis requires X plus Y." |
| Key clinical features | "Typical age group is …" |
| Required examination | "Check for chest indrawing." |
| Investigations | "Order CBC; platelet trend is key." |
| First-line management | "First-line treatment is … for … days." |
| Dose | "Drug D: N mg/kg/dose every H hours, max M mg." |
| Red flags | "Refer or admit if …" |

Also add 5–10 questions a doctor might ask about this disease, e.g. "What is the fluid plan for severe dehydration?"

File format, which Claude makes: `eval/datasets/facts/<disease>.yaml`

```yaml
disease: <name>
version: 1
approved_by: <name>
facts:
  - id: F01
    category: dose
    text: "<one fact>"
    source_hint: "<book/guideline, optional>"
```

## Part 3: gold cases (needed before M06 and M08)

Write **5 cases per disease**, 50 in total. Vary them: classic, atypical, mild, severe, and one that looks like another disease.

Each case has:
1. **Child:** age, sex, weight.
2. **Complaint and history:** as a health assistant would record it.
3. **Vitals and general exam.**
4. **Systemic exam findings:** abnormal ones, and the important normal ones.
5. **Available tests:** what a district hospital would have, including "not available".
6. **Answer key:**
   - correct diagnosis;
   - acceptable alternatives (counted as correct);
   - **must-not-miss** diagnoses (dangerous ones the differential must include);
   - the key findings that support the diagnosis;
   - red flags present.

File format: `eval/datasets/cases/<disease>-<n>.yaml` (Claude makes it, you check it).

```yaml
case_id: <disease>-1
version: 1
approved_by: <name>
patient: {age_months: 18, sex: F, weight_kg: 9.5}
complaint: "..."
history: "..."
vitals: {temp_c: 39.1, hr: 150, rr: 52, spo2: 93}
general_exam: "..."
systemic_exam: {RS: "...", CVS: "normal"}
tests_available: {CBC: "...", CXR: "not available"}
answer:
  diagnosis: "<name>"
  acceptable: ["..."]
  must_not_miss: ["..."]
  key_findings: ["..."]
  red_flags: ["..."]
```

## Part 4: judge labels (M05, about 1 hour)

Claude shows you about 60 statements, each with the source text it claims to come from. Mark each one **supported** or **not supported**. This checks whether the automatic judge can be trusted.

## Rules

- Lock the test cases. Once a case is marked `test`, don't edit it after seeing system output. If a case is wrong, retire it and write a new one.
- If guidelines disagree, write what **you** would do at your hospital, and note the disagreement.
