// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, test, vi } from 'vitest'
import type { PipelineStateResponse } from '../src/api/pipeline'
import { pipelineApi } from '../src/api/pipeline'
import HITL2ExamFindings from '../src/components/pipeline/hitl/HITL2ExamFindings'

vi.mock('@/api/pipeline', () => ({ pipelineApi: { resume: vi.fn(() => new Promise(() => {})) } }))
vi.mock('@/api/reference', () => ({
  referenceApi: {
    ranges: vi.fn(async () => [
      {
        test: 'hb', name: 'Haemoglobin', units: ['g/dL'], factors: { 'g/dL': 1 }, qualitative: null,
        vital: false, range: null, source: null,
      },
    ]),
  },
}))

const state = (ageMonths: number | null): PipelineStateResponse => ({
  thread_id: 't1',
  status: 'paused',
  paused_at: 'hitl_2_exam_input',
  session: {
    id: 's1', thread_id: 't1', status: 'paused_hitl', current_stage: null,
    paused_at: 'hitl_2_exam_input', created_at: '', updated_at: '1', patient_id: 'p1',
  },
  values: {
    patient_info: { age_months: ageMonths },
    exam_recommendation: { primary_recommendation: { exam_types: ['RS'] } } as never,
    doctor_approved_recommendation: true,
    doctor_modified_recommendation: null,
    systemic_examination_text: null,
  },
})

const show = (ageMonths: number | null = 10) =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <HITL2ExamFindings state={state(ageMonths)} />
    </QueryClientProvider>,
  )

const header = (name: RegExp) =>
  screen.getAllByRole('button', { name }).find((b) => b.hasAttribute('aria-expanded'))!
const item = (name: string) => within(screen.getByRole('group', { name }))
const submit = () => screen.getByRole('button', { name: /submit examination/i })

beforeEach(() => {
  vi.mocked(pipelineApi.resume).mockClear()
})
afterEach(cleanup)

describe('exam form', () => {
  test('danger signs first, recommended system open, the rest folded', () => {
    show()
    const titles = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)
    assert.match(titles[0]!, /danger signs/i)
    assert.match(titles[1]!, /respiratory/i)
    assert.equal(header(/respiratory/i).getAttribute('aria-expanded'), 'true')
    assert.equal(header(/nervous/i).getAttribute('aria-expanded'), 'false')
    assert.equal(screen.queryByRole('group', { name: 'Neck stiffness' }), null)
  })

  test('the fontanelle is asked in an infant and not in an older child', async () => {
    const user = userEvent.setup()
    show(10)
    await user.click(header(/nervous/i))
    assert.ok(screen.queryByRole('group', { name: 'Bulging fontanelle' }))
    cleanup()
    show(30)
    await user.click(header(/nervous/i))
    assert.equal(screen.queryByRole('group', { name: 'Bulging fontanelle' }), null)
  })

  test('submits once, with only what was recorded', async () => {
    const user = userEvent.setup()
    show()
    await user.click(item('Lower chest wall indrawing').getByRole('button', { name: 'Present' }))
    await user.click(item('Lower chest wall indrawing').getByRole('button', { name: 'severe' }))
    await user.click(item('Wheeze').getByRole('button', { name: 'Absent' }))
    const button = submit() as HTMLButtonElement // its label changes while sending
    await user.dblClick(button)
    await user.click(button)
    assert.equal(button.disabled, true)
    assert.equal(vi.mocked(pipelineApi.resume).mock.calls.length, 1)
    assert.deepEqual(vi.mocked(pipelineApi.resume).mock.calls[0], [
      't1',
      'hitl_2_exam_input',
      {
        exam_findings: [
          { code: 'rs.chest_indrawing', system: 'RS', label: 'Lower chest wall indrawing', status: 'present', value: 'severe' },
          { code: 'rs.wheeze', system: 'RS', label: 'Wheeze', status: 'absent' },
        ],
      },
    ])
  })

  test('a second tap clears a sign, and an empty form is not sent', async () => {
    const user = userEvent.setup()
    show()
    const absent = () => item('Wheeze').getByRole('button', { name: 'Absent' })
    await user.click(absent())
    assert.equal(absent().getAttribute('aria-pressed'), 'true')
    await user.click(absent())
    assert.equal(absent().getAttribute('aria-pressed'), 'false')
    await user.click(submit())
    assert.equal(vi.mocked(pipelineApi.resume).mock.calls.length, 0)
    assert.ok(screen.getByRole('alert'))
  })

  test('all normal says what it marked and can be undone', async () => {
    const user = userEvent.setup()
    show()
    await user.click(screen.getByRole('button', { name: /all normal.*respiratory/i }))
    assert.equal(item('Crackles').getByRole('button', { name: 'Absent' }).getAttribute('aria-pressed'), 'true')
    assert.match(screen.getByRole('status', { name: /respiratory/i }).textContent!, /Crackles/)
    await user.click(screen.getByRole('button', { name: /undo/i }))
    assert.equal(item('Crackles').getByRole('button', { name: 'Absent' }).getAttribute('aria-pressed'), 'false')
  })

  test('keeps the disclaimer', () => {
    show()
    assert.ok(screen.getByText(/The final judgement is yours/))
  })
})

describe('reports in hand', () => {
  test('a result is sent with the exam, and a chosen test without one stops the submit', async () => {
    const user = userEvent.setup()
    show()
    await user.click(await screen.findByText(/reports already in hand/i))
    await user.click(screen.getByRole('button', { name: 'Haemoglobin' }))
    await user.click(screen.getByRole('button', { name: /all normal: danger/i }))
    await user.click(submit())
    assert.equal(vi.mocked(pipelineApi.resume).mock.calls.length, 0)
    assert.match(screen.getByRole('alert').textContent!, /result of Haemoglobin/)

    await user.type(screen.getByRole('textbox', { name: 'Haemoglobin result' }), '9')
    await user.click(submit())
    const payload = vi.mocked(pipelineApi.resume).mock.calls[0]![2] as { labs: unknown }
    assert.deepEqual(payload.labs, [{ test: 'hb', status: 'result', value: 9, unit: 'g/dL' }])
  })
})

