// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { afterEach, describe, test } from 'vitest'
import type { RangeRow } from '../src/api/reference'
import LabPanel from '../src/components/pipeline/hitl/LabPanel'
import type { LabValues } from '../src/lib/labPayload'

const rows: RangeRow[] = [
  {
    test: 'hb', name: 'Haemoglobin', units: ['g/dL', 'g/L'], factors: { 'g/dL': 1, 'g/L': 0.1 }, qualitative: null,
    vital: false, range: { low: 10.5, high: 14 }, source: 'Synthetic p.1',
  },
  {
    test: 'heart_rate', name: 'Heart rate', units: ['/min'], factors: { '/min': 1 }, qualitative: null,
    vital: true, range: null, source: null,
  },
]

let latest: LabValues = {}
function Harness() {
  const [values, setValues] = useState<LabValues>({})
  latest = values
  return <LabPanel rows={rows} values={values} onChange={setValues} />
}

afterEach(cleanup)

describe('lab panel', () => {
  test('nothing is preselected, vitals are not offered, and a chosen test shows its range and source', async () => {
    const user = userEvent.setup()
    render(<Harness />)
    assert.deepEqual(latest, {})
    assert.equal(screen.queryByRole('button', { name: 'Heart rate' }), null)

    await user.click(screen.getByRole('button', { name: 'Haemoglobin' }))
    await user.type(screen.getByRole('textbox', { name: 'Haemoglobin result' }), '8')

    assert.ok(screen.getByText(/Range for age: 10.5–14 g\/dL/))
    assert.ok(screen.getByText(/Synthetic p.1/))
    assert.ok(screen.getByText(/below the range/))
    assert.deepEqual(latest.hb, { status: 'result', value: '8', unit: 'g/dL' })

    await user.click(screen.getByRole('button', { name: 'Awaiting report' }))
    assert.equal(screen.queryByRole('textbox', { name: 'Haemoglobin result' }), null)

    await user.click(screen.getByRole('button', { name: 'Haemoglobin' }))
    assert.deepEqual(latest, {})
  })
})

test('a value read from a photo is confirmed by a tap or by editing it', async () => {
  const user = userEvent.setup()
  const photo = { status: 'result', value: '8', unit: 'g/dL', source: 'photo', confirmed: false } as const
  function Photo() {
    const [values, setValues] = useState<LabValues>({ hb: photo })
    latest = values
    return <LabPanel rows={rows} values={values} onChange={setValues} />
  }
  render(<Photo />)

  assert.ok(screen.getByText(/check it against the report/i))
  await user.click(screen.getByRole('button', { name: 'Confirm' }))
  assert.equal(latest.hb!.confirmed, true)
  assert.equal(screen.queryByText(/check it against the report/i), null)

  cleanup()
  render(<Photo />)
  await user.type(screen.getByRole('textbox', { name: 'Haemoglobin result' }), '.4')
  assert.deepEqual(latest.hb, { ...photo, value: '8.4', confirmed: true })
})
