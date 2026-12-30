// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, test, vi } from 'vitest'
import WorklistPage from '../src/pages/WorklistPage'

vi.mock('@/api/sessions', () => {
  const session = (id: string, name: string, stage: string) => ({
    id, thread_id: id, patient_id: 'p', status: 'paused_hitl', current_stage: stage,
    paused_at: 'hitl_3b_missing_data', created_at: new Date().toISOString(),
    updated_at: new Date(Date.now() - 3 * 3600_000).toISOString(), patients: { name, age: 2, gender: 'Female' },
  })
  return {
    sessionsApi: {
      list: vi.fn(async () => [
        session('a', 'Synthetic Waiting', 'awaiting_report'),
        session('b', 'Synthetic Asking', 'hitl_3b_missing_data'),
      ]),
      delete: vi.fn(),
    },
  }
})
afterEach(cleanup)

test('a case awaiting a report has its own group with the waiting time', async () => {
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <WorklistPage />
      </QueryClientProvider>
    </MemoryRouter>,
  )
  const waiting = within(await screen.findByRole('region', { name: 'Awaiting report' }))
  assert.ok(waiting.getByText('Synthetic Waiting'))
  assert.ok(waiting.getByText(/waiting 3h/i))
  assert.equal(waiting.queryByText('Synthetic Asking'), null)

  const action = within(screen.getByRole('region', { name: 'Needs your action' }))
  assert.ok(action.getByText('Synthetic Asking'))
  assert.equal(action.queryByText('Synthetic Waiting'), null)
})
