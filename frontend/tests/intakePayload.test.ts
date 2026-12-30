import assert from 'node:assert/strict'
import { test } from 'vitest'
import { intakePayload } from '../src/lib/intakePayload.ts'
import { EMPTY_FORM } from '../src/types/intake.ts'

test('only what was entered is sent, as data', () => {
  assert.deepEqual(intakePayload(EMPTY_FORM), {
    complaints: [], vitals: {}, signs: [], allergies: [], medications: [], history: [],
  })
})

test('age, sex, complaints, vitals, signs and history', () => {
  const sent = intakePayload({
    ...EMPTY_FORM,
    age: '1', ageMonths: '8', gender: 'Female',
    complaints: [{ name: 'Cough', duration: '3', durationUnit: 'days', onset: 'sudden', severity: '', progression: '' }],
    temperature: '101', temperatureUnit: 'F', respiratoryRate: '52', weight: '8.2',
    pallor: 'absent', lymphNodes: 'none', tongue: 'coated', appearance: 'well',
    allergies: ['None known'], medications: [''], pastIllnesses: ['Pneumonia'], immunisation: 'up to date',
  })
  assert.deepEqual(sent, {
    age_years: 1, age_months: 8, sex: 'F',
    complaints: [{ name: 'Cough', duration: 3, duration_unit: 'days', onset: 'sudden' }],
    vitals: { temperature: 101, temperature_unit: 'F', respiratory_rate: 52, weight_kg: 8.2 },
    signs: [
      { text: 'Ill-looking or distressed', status: 'absent' },
      { text: 'Pallor', status: 'absent' },
      { text: 'Enlarged lymph nodes', status: 'absent' },
      { text: 'Tongue coated', status: 'present' },
    ],
    allergies: ['None known'], medications: [],
    history: ['Past illness: Pneumonia', 'Immunisation: up to date'],
  })
})
