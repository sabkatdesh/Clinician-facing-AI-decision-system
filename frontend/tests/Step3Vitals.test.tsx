// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, test, vi } from 'vitest'
import { referenceApi } from '../src/api/reference'
import Step3Vitals from '../src/components/intake/Step3Vitals'
import { EMPTY_FORM } from '../src/types/intake'

vi.mock('@/api/reference', () => ({
  referenceApi: {
    ranges: vi.fn(async () => [
      {
        test: 'respiratory_rate', name: 'Respiratory rate', units: ['/min'], factors: { '/min': 1 }, qualitative: null,
        vital: true, range: { high_from: 50 }, source: 'Synthetic p.1',
      },
      {
        test: 'spo2', name: 'Oxygen saturation', units: ['%'], factors: { '%': 1 }, qualitative: null,
        vital: true, range: { low: 95 }, source: 'Synthetic p.2',
      },
      {
        test: 'temperature', name: 'Temperature', units: ['C'], factors: { C: 1 }, qualitative: null,
        vital: true, range: { high_from: 37.5 }, source: 'Synthetic p.3',
      },
    ]),
  },
}))
afterEach(cleanup)

test('a vital is hinted against the range for the age typed', async () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Step3Vitals form={{ ...EMPTY_FORM, ageMonths: '5', respiratoryRate: '55' }} onChange={() => {}} />
    </QueryClientProvider>,
  )

  assert.ok(await screen.findByText(/above the range/))
  assert.ok(screen.getByText(/High for age: from 50 \/min/))
  assert.deepEqual(vi.mocked(referenceApi.ranges).mock.calls[0]![0], {
    age_months: 5, age_days: undefined, sex: undefined,
  })
})

test('saturation and a Fahrenheit temperature are hinted too', async () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Step3Vitals
        form={{ ...EMPTY_FORM, ageMonths: '5', spo2: '92', temperature: '101', temperatureUnit: 'F' }}
        onChange={() => {}}
      />
    </QueryClientProvider>,
  )

  assert.ok(await screen.findByText(/below the range/))
  assert.ok(screen.getByText(/above the range/))
})
