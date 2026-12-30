// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, test, vi } from 'vitest'
import { referenceApi } from '../src/api/reference'
import LabPhoto from '../src/components/pipeline/hitl/LabPhoto'

vi.mock('@/api/reference', () => ({ referenceApi: { photo: vi.fn(), extract: vi.fn() } }))

const onRead = vi.fn()
const show = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LabPhoto onRead={onRead} />
    </QueryClientProvider>,
  )

beforeEach(() => {
  vi.mocked(referenceApi.photo).mockReset()
  vi.mocked(referenceApi.extract).mockReset()
  onRead.mockClear()
})
afterEach(cleanup)

test('nothing is shown when the server has photo reading switched off', async () => {
  vi.mocked(referenceApi.photo).mockResolvedValue(false)
  const { container } = show()

  await waitFor(() => assert.equal(vi.mocked(referenceApi.photo).mock.calls.length, 1))
  assert.equal(container.textContent, '')
})

test('the chosen file is sent and what could not be used is named', async () => {
  const user = userEvent.setup()
  vi.mocked(referenceApi.photo).mockResolvedValue(true)
  vi.mocked(referenceApi.extract).mockResolvedValue({
    results: [{ test: 'hb', value: 8, unit: 'g/dL' }],
    unread: ['Platelet count'],
  })
  show()

  await user.upload(await screen.findByLabelText(/photo of a report/i), new File(['abc'], 'r.png', { type: 'image/png' }))

  await waitFor(() => assert.equal(onRead.mock.calls.length, 1))
  assert.deepEqual(vi.mocked(referenceApi.extract).mock.calls[0], ['YWJj'])
  assert.deepEqual(onRead.mock.calls[0]![0], [{ test: 'hb', value: 8, unit: 'g/dL', status: 'result' }])
  assert.ok(screen.getByText(/Read 1 value/))
  assert.ok(screen.getByText(/Platelet count/))
  assert.ok(screen.getByText(/cover the patient's name/i))
})

test('a failed read says to type the values', async () => {
  const user = userEvent.setup()
  vi.mocked(referenceApi.photo).mockResolvedValue(true)
  vi.mocked(referenceApi.extract).mockRejectedValue(new Error('502'))
  show()

  await user.upload(await screen.findByLabelText(/photo of a report/i), new File(['abc'], 'r.png', { type: 'image/png' }))

  assert.ok(await screen.findByText(/type the values/i))
  assert.equal(onRead.mock.calls.length, 0)
})
