// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, test, vi } from 'vitest'
import { pipelineApi } from '../src/api/pipeline'
import NewPatientPage from '../src/pages/NewPatientPage'

vi.mock('@/api/pipeline', () => ({ pipelineApi: { start: vi.fn(() => new Promise(() => {})) } }))
vi.mock('@/api/reference', () => ({ referenceApi: { ranges: vi.fn(async () => []) } }))
afterEach(cleanup)

test('review shows every vital (R35), and the case is sent once as text and data', async () => {
  const user = userEvent.setup()
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <NewPatientPage />
      </QueryClientProvider>
    </MemoryRouter>,
  )
  const next = () => user.click(screen.getByRole('button', { name: /next/i }))
  await user.type(screen.getByLabelText('Age in days'), '20')
  await user.click(screen.getByRole('button', { name: 'Male' }))
  await next()
  await user.click(screen.getByRole('button', { name: 'Fever' }))
  await next()
  await user.type(screen.getByLabelText(/respiratory rate/i), '62')
  await user.type(screen.getByLabelText(/weight/i), '3.4')
  await user.type(screen.getByLabelText(/height/i), '52')
  await next()
  await next()
  await user.click(screen.getByRole('button', { name: 'None known' }))
  await user.click(screen.getByRole('button', { name: 'None' }))
  await next()

  const review = document.body.textContent!
  for (const value of ['20d', 'RR 62', 'Wt 3.4', 'Ht 52']) assert.ok(review.includes(value), value)

  await user.dblClick(screen.getByRole('button', { name: /start analysis/i }))
  assert.equal(vi.mocked(pipelineApi.start).mock.calls.length, 1)
  const [text, intake] = vi.mocked(pipelineApi.start).mock.calls[0]
  assert.match(text, /^PATIENT: Unknown, 20d, Male/)
  assert.equal(intake!.age_days, 20)
  assert.equal(intake!.vitals.respiratory_rate, 62)
})
