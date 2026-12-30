// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, test, vi } from 'vitest'
import type { MissingItem, PipelineStateResponse } from '../src/api/pipeline'
import { pipelineApi } from '../src/api/pipeline'
import HITL3bMissingData from '../src/components/pipeline/hitl/HITL3bMissingData'

vi.mock('@/api/pipeline', () => ({ pipelineApi: { resume: vi.fn(() => new Promise(() => {})) } }))
vi.mock('@/api/reference', () => ({
  referenceApi: {
    ranges: vi.fn(async () => [
      {
        test: 'hb', name: 'Haemoglobin', units: ['g/dL'], factors: { 'g/dL': 1 }, qualitative: null,
        vital: false, range: { low: 10.5, high: 14 }, source: 'Synthetic p.1',
      },
    ]),
    photo: vi.fn(async () => true),
    extract: vi.fn(async () => ({ results: [{ test: 'hb', value: 8, unit: 'g/dL' }], unread: [] })),
  },
}))

const item = (id: string, field: string, question: string, extra: Partial<MissingItem> = {}): MissingItem => ({
  item_id: id, claim_id: id, claim: 'synthetic', field, sources: ['Synthetic p.1'], name: 'Fooitis', question, ...extra,
})

const SIGN = item('a:sign', 'clinical_features', 'The card for Fooitis says: green spots', { has_limit: true })
const HB = item('a:hb', 'investigations', 'The card for Fooitis says: low haemoglobin', { lab: 'hb' })

const state = (parked?: PipelineStateResponse['parked']): PipelineStateResponse => ({
  thread_id: 't1', status: 'paused', paused_at: 'hitl_3b_missing_data', parked,
  session: {
    id: 's1', thread_id: 't1', status: 'paused_hitl', current_stage: null,
    paused_at: 'hitl_3b_missing_data', created_at: '', updated_at: '1', patient_id: 'p1',
  },
  values: {
    patient_info: { age_months: 24 }, exam_recommendation: null, doctor_approved_recommendation: true,
    doctor_modified_recommendation: null, systemic_examination_text: null, missing_items: [SIGN, HB],
  },
})

const show = (parked?: PipelineStateResponse['parked']) =>
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <HITL3bMissingData state={state(parked)} />
      </QueryClientProvider>
    </MemoryRouter>,
  )
const group = (question: RegExp) => within(screen.getByRole('group', { name: question }))
const sent = () => vi.mocked(pipelineApi.resume).mock.calls

beforeEach(() => {
  vi.mocked(pipelineApi.resume).mockClear()
})
afterEach(cleanup)

describe('targeted questions', () => {
  test('a sign has no "awaiting"; a claim with a number is marked; nothing is preselected', async () => {
    show()
    const sign = group(/green spots/)
    assert.ok(sign.getByRole('button', { name: 'Present' }))
    assert.ok(sign.getByRole('button', { name: 'Not checked' }))
    assert.equal(sign.queryByRole('button', { name: 'Awaiting report' }), null)
    assert.ok(sign.getByText(/not adjusted for age/))
    assert.ok(screen.queryAllByRole('button', { pressed: true }).length === 0)
    assert.ok((screen.getByRole('button', { name: 'Send answers' }) as HTMLButtonElement).disabled)
    assert.ok(screen.getByText(/decision support only/i))
  })

  test('a known test is answered with a number', async () => {
    const user = userEvent.setup()
    show()
    await user.click(group(/green spots/).getByRole('button', { name: 'Absent' }))
    await user.type(await screen.findByRole('textbox', { name: 'Haemoglobin result' }), '8')
    await user.click(screen.getByRole('button', { name: 'Send answers' }))

    assert.deepEqual(sent()[0]!.slice(1), [
      'hitl_3b_missing_data',
      {
        answers: [
          { item_id: 'a:sign', status: 'absent' },
          { item_id: 'a:hb', status: 'value', result: { test: 'hb', value: 8, unit: 'g/dL', status: 'result' } },
        ],
      },
    ])
  })

  test('an awaited report parks the case without answering the rest', async () => {
    const user = userEvent.setup()
    show()
    const hb = await screen.findByRole('group', { name: /low haemoglobin/ })
    await user.click(await within(hb).findByRole('button', { name: 'Awaiting report' }))
    await user.click(screen.getByRole('button', { name: 'Save and wait for the report' }))

    assert.deepEqual(sent()[0]!.slice(1), [
      'hitl_3b_await_report',
      { answers: [{ item_id: 'a:hb', status: 'awaiting' }] },
    ])
  })

  test('a parked case comes back filled, and can go on without the report', async () => {
    const user = userEvent.setup()
    show({
      since: '2026-12-30T10:00:00Z',
      answers: [{ item_id: 'a:sign', status: 'present' }, { item_id: 'a:hb', status: 'awaiting' }],
    })
    assert.ok(screen.getByText(/waiting for a report/i))
    assert.equal(group(/green spots/).getByRole('button', { name: 'Present' }).getAttribute('aria-pressed'), 'true')

    await user.click(screen.getByRole('button', { name: 'Continue without it' }))
    assert.equal(sent()[0]![1], 'hitl_3b_missing_data')
  })
})

test('a value from a photo fills the question it answers and must be confirmed before sending', async () => {
  const user = userEvent.setup()
  show()
  await user.click(group(/green spots/).getByRole('button', { name: 'Absent' }))
  const file = new File(['abc'], 'r.png', { type: 'image/png' })
  await user.upload(await screen.findByLabelText(/photo of a report/i), file)

  const hb = await screen.findByRole('group', { name: /low haemoglobin/ })
  await within(hb).findByDisplayValue('8')
  const send = screen.getByRole('button', { name: 'Send answers' }) as HTMLButtonElement
  assert.ok(send.disabled)

  await user.click(within(hb).getByRole('button', { name: 'Confirm' }))
  await user.click(send)

  const payload = sent()[0]![2] as { answers: { result?: unknown }[] }
  assert.deepEqual(payload.answers[1]!.result, {
    test: 'hb', status: 'result', value: 8, unit: 'g/dL', source: 'photo', confirmed: true,
  })
})
