// The intake form as the data the backend reads (app/pipeline/diagnosis/intake.py). Empty fields are left out.
import type { IntakeFormData } from '../types/intake.ts'

export interface IntakePayload {
  name?: string
  patient_id?: string
  contact_number?: string
  age_years?: number
  age_months?: number
  age_days?: number
  sex?: 'M' | 'F' | 'Other'
  complaints: Array<{
    name: string
    duration?: number
    duration_unit: string
    onset?: string
    severity?: string
    progression?: string
  }>
  vitals: Record<string, number | string>
  signs: Array<{ text: string; status: 'present' | 'absent' }>
  allergies: string[]
  medications: string[]
  history: string[]
}

/** The keys that have a value; an empty string means "not entered". */
function filled<T extends Record<string, unknown>>(fields: T) {
  return Object.fromEntries(Object.entries(fields).filter(([, v]) => v !== '' && v !== undefined))
}

const number = (text: string) => (text.trim() === '' ? undefined : Number(text))

function signs(form: IntakeFormData): IntakePayload['signs'] {
  const out: IntakePayload['signs'] = []
  const add = (text: string, status: 'present' | 'absent') => out.push({ text, status })
  if (form.appearance === 'well') add('Ill-looking or distressed', 'absent')
  else if (form.appearance) add(`Appearance ${form.appearance}`, 'present')
  const tri = [
    ['Pallor', form.pallor],
    ['Jaundice', form.jaundice],
    ['Cyanosis', form.cyanosis],
    ['Clubbing', form.clubbing],
    ['Koilonychia', form.koilonychia],
    ['Bony tenderness', form.bonyTenderness],
  ] as const
  for (const [text, value] of tri) if (value !== 'not checked') add(text, value)
  if (form.lymphNodes === 'none') add('Enlarged lymph nodes', 'absent')
  else if (form.lymphNodes) add(`Enlarged ${form.lymphNodes} lymph nodes`, 'present')
  if (form.tongue === 'normal') add('Abnormal tongue', 'absent')
  else if (form.tongue) add(`Tongue ${form.tongue}`, 'present')
  return out
}

function history(form: IntakeFormData): string[] {
  const listed = (label: string, items: string[]) => items.filter(Boolean).map((item) => `${label}: ${item}`)
  return [
    ...listed('Past illness', form.pastIllnesses),
    ...listed('Family history', form.familyHistory),
    ...listed('Adverse drug reaction', form.adverseReactions),
    ...listed('Birth', [form.birth]),
    ...listed('Immunisation', [form.immunisation]),
    ...listed('Feeding', [form.feeding]),
  ]
}

export function intakePayload(form: IntakeFormData): IntakePayload {
  const temperature = number(form.temperature)
  const sex = { Male: 'M', Female: 'F', Other: 'Other', '': undefined } as const
  return {
    ...filled({
      name: form.name.trim(),
      patient_id: form.patientId.trim(),
      contact_number: form.contact.trim(),
      age_years: number(form.age),
      age_months: number(form.ageMonths),
      age_days: number(form.ageDays),
      sex: sex[form.gender],
    }),
    complaints: form.complaints.map(
      (c) =>
        filled({
          name: c.name,
          duration: number(c.duration),
          duration_unit: c.durationUnit,
          onset: c.onset,
          severity: c.severity,
          progression: c.progression,
        }) as IntakePayload['complaints'][number],
    ),
    vitals: filled({
      temperature,
      temperature_unit: temperature === undefined ? undefined : form.temperatureUnit,
      heart_rate: number(form.heartRate),
      respiratory_rate: number(form.respiratoryRate),
      spo2: number(form.spo2),
      bp_systolic: number(form.bpSystolic),
      bp_diastolic: number(form.bpDiastolic),
      weight_kg: number(form.weight),
      height_cm: number(form.height),
    }) as IntakePayload['vitals'],
    signs: signs(form),
    allergies: form.allergies.map((a) => a.trim()).filter(Boolean),
    medications: form.medications.map((m) => m.trim()).filter(Boolean),
    history: history(form),
  }
}
