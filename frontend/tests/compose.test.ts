import assert from 'node:assert/strict'
import { test } from 'node:test'
import { ageText, composeIntakeText } from '../src/lib/compose.ts'
import { examFindings } from '../src/lib/examFindings.ts'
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

test('examination lines become findings with present and absent', () => {
  const found = examFindings(
    'RESPIRATORY SYSTEM:\n- Wheeze: Absent\n- Crackles: Present (fine)\n\n' +
      'CARDIOVASCULAR SYSTEM:\n- JVP: Not elevated\n- chest indrawing seen\n- Heart sounds: S1 S2 normal',
  )
  assert.deepEqual(found, [
    { system: 'RS', label: 'Wheeze', status: 'absent' },
    { system: 'RS', label: 'Crackles', status: 'present', value: 'fine' },
    { system: 'CVS', label: 'JVP elevated', status: 'absent' },
    { system: 'CVS', label: 'chest indrawing seen', status: 'present' },
    { system: 'CVS', label: 'Heart sounds', status: 'present', value: 'S1 S2 normal' },
  ])
})
