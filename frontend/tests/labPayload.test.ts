import assert from 'node:assert/strict'
import { test } from 'vitest'
import { fromLabs, fromPhoto, hintFor, missingValue, rangeText, toLabs, unconfirmed, type LabValues } from '../src/lib/labPayload'
import type { RangeRow } from '../src/api/reference'

const hb: RangeRow = {
  test: 'hb', name: 'Haemoglobin', units: ['g/dL', 'g/L'], factors: { 'g/dL': 1, 'g/L': 0.1 }, qualitative: null,
  vital: false, range: { low: 10.5, high: 14 }, source: 'Synthetic p.1',
}

test('a result carries a number and unit; waiting and unavailable carry no value', () => {
  assert.deepEqual(
    toLabs({
      hb: { status: 'result', value: ' 8.2 ', unit: 'g/dL' },
      wbc: { status: 'awaiting', value: '12', unit: '/mm3' },
      crp: { status: 'not_available', value: '' },
      malaria_rdt: { status: 'result', value: 'positive' },
    }),
    [
      { test: 'hb', status: 'result', value: 8.2, unit: 'g/dL' },
      { test: 'wbc', status: 'awaiting' },
      { test: 'crp', status: 'not_available' },
      { test: 'malaria_rdt', status: 'result', value: 'positive' },
    ],
  )
})

test('a chosen test with no result is reported, not sent as zero', () => {
  assert.equal(missingValue({ hb: { status: 'result', value: '  ' } }), 'hb')
  assert.equal(missingValue({ hb: { status: 'result', value: 'abc' } }), 'hb')
  assert.equal(missingValue({ hb: { status: 'awaiting', value: '' } }), null)
})

test('the hint follows the unit and never says normal', () => {
  assert.equal(hintFor(hb, '82', 'g/L'), 'below the range')
  assert.equal(hintFor(hb, '15', 'g/dL'), 'above the range')
  assert.equal(hintFor(hb, '12', 'g/dL'), '')
  assert.equal(hintFor(hb, '', 'g/dL'), '')
  assert.equal(hintFor({ ...hb, range: { high_from: 50 } }, '50', 'g/dL'), 'above the range')
  assert.equal(hintFor({ ...hb, range: { low_to: 60 } }, '60', 'g/dL'), 'below the range')
  assert.equal(rangeText(hb), 'Range for age: 10.5–14 g/dL')
  assert.equal(rangeText({ ...hb, range: null }), 'No sourced range')
  assert.equal(rangeText({ ...hb, range: { low: 150000 } }), 'Low for age: under 150000 g/dL')
  assert.equal(rangeText({ ...hb, range: { high: 5 } }), 'High for age: over 5 g/dL')
})

test('a value from a photo stays unconfirmed until the doctor says so, and never replaces a typed one', () => {
  const typed: LabValues = { hb: { status: 'result', value: '9' } }
  const merged = fromPhoto(typed, [
    { test: 'hb', status: 'result', value: 12 },
    { test: 'crp', status: 'result', value: 48, unit: 'mg/L' },
  ])

  assert.equal(merged.hb!.value, '9')
  assert.deepEqual(merged.crp, { status: 'result', value: '48', unit: 'mg/L', source: 'photo', confirmed: false })
  assert.equal(unconfirmed(merged), 'crp')
  assert.deepEqual(toLabs({ crp: { ...merged.crp!, confirmed: true } }), [
    { test: 'crp', status: 'result', value: 48, unit: 'mg/L', source: 'photo', confirmed: true },
  ])
  assert.equal(unconfirmed(fromLabs(toLabs({ crp: { ...merged.crp!, confirmed: true } }))), null)
})
