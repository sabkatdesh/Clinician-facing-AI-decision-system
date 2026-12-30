import assert from 'node:assert/strict'
import { test } from 'vitest'
import { ageText, composeIntakeText } from '../src/lib/compose.ts'
import { EMPTY_FORM } from '../src/types/intake.ts'

test('age keeps the months', () => {
  assert.equal(ageText('1', '8'), '1y 8mo')
  assert.equal(ageText('', '8'), '8mo')
  assert.equal(ageText('3', ''), '3y')
  assert.equal(ageText('0', '0'), '0mo')
  assert.equal(ageText('', ''), '')
  const text = composeIntakeText({ ...EMPTY_FORM, name: 'Test', age: '1', ageMonths: '8', gender: 'Male' })
  assert.match(text, /^PATIENT: Test, 1y 8mo, Male/)
})

test('"none" for lymph nodes is kept in the record', () => {
  const text = composeIntakeText({ ...EMPTY_FORM, lymphNodes: 'none' })
  assert.match(text, /Lymph nodes: none/)
})

test('a young infant\'s age is printed in days', () => {
  assert.equal(ageText('', '', '12'), '12d')
  assert.equal(ageText('1', '', '12'), '1y')
})
