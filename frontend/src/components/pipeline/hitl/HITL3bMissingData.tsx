import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import type { AnswerStatus, PipelineStateResponse } from '@/api/pipeline'
import { pipelineApi } from '@/api/pipeline'
import { useInvalidatePipeline } from '@/hooks/usePipelineState'

const CHOICES: [AnswerStatus, string][] = [
  ['present', 'Yes'],
  ['absent', 'No'],
  ['value', 'Result'],
  ['not_available', 'Cannot check'],
  ['awaiting', 'Awaiting result'],
]

// A test or examination asks for a result: "Yes" would record the card claim itself as true.
const choicesFor = (field: string) =>
  field === 'investigations' || field === 'required_exams'
    ? CHOICES.filter(([status]) => status !== 'present' && status !== 'absent')
    : CHOICES

export default function HITL3bMissingData({ state }: { state: PipelineStateResponse }) {
  const invalidate = useInvalidatePipeline()
  const items = state.values.missing_items ?? []
  const round = (state.values.missing_round ?? 0) + 1
  const [picked, setPicked] = useState<Record<string, AnswerStatus>>({})  // nothing is preselected (ADR 0006)
  const [values, setValues] = useState<Record<string, string>>({})
  const [note, setNote] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const ready = items.every(
    i => picked[i.item_id] && (picked[i.item_id] !== 'value' || (values[i.item_id] ?? '').trim() !== ''),
  )

  async function submit() {
    setError('')
    setSubmitting(true)
    const answers = items.map(i => ({
      item_id: i.item_id,
      status: picked[i.item_id],
      ...(picked[i.item_id] === 'value' ? { value: values[i.item_id].trim() } : {}),
    }))
    try {
      await pipelineApi.resume(state.thread_id, 'hitl_3b_missing_data', {
        answers,
        ...(note.trim() ? { note: note.trim() } : {}),
      })
      invalidate(state.thread_id)
    } catch {
      setError('Failed to submit. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-lg mx-auto px-4 py-6 space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-slate-800 mb-1">A few more questions</h1>
        <p className="text-sm text-slate-500">
          Round {round} of 2. The findings so far do not settle it. Answer what you can; "Cannot check" is fine.
        </p>
      </div>

      {items.map(item => (
        <fieldset key={item.item_id} className="rounded-2xl border border-slate-100 bg-white p-4">
          <legend className="sr-only">{item.question}</legend>
          <p aria-hidden="true" className="text-sm text-slate-800">{item.question}</p>
          <span className="block text-[11px] text-slate-400">
            For {item.name}. {item.sources.join('; ')}
          </span>
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1">
            {choicesFor(item.field).map(([status, label]) => (
              <label key={status} className="flex items-center gap-1.5 py-1 text-sm text-slate-700">
                <input type="radio" name={item.item_id} checked={picked[item.item_id] === status}
                  onChange={() => setPicked(p => ({ ...p, [item.item_id]: status }))} />
                {label}
              </label>
            ))}
          </div>
          {picked[item.item_id] === 'value' && (
            <input type="text" value={values[item.item_id] ?? ''} aria-label={`Result: ${item.question}`}
              onChange={e => setValues(v => ({ ...v, [item.item_id]: e.target.value }))}
              placeholder="Type the result" className="input-field mt-2" />
          )}
        </fieldset>
      ))}

      <textarea rows={2} value={note} onChange={e => setNote(e.target.value)} aria-label="Note"
        placeholder="Note for the record (not read by the AI)" className="input-field resize-none" />

      {error && <div className="bg-red-50 text-red-700 rounded-xl px-4 py-3 text-sm">{error}</div>}

      <button type="button" onClick={submit} disabled={!ready || submitting}
        className="w-full flex items-center justify-center gap-2 bg-brand-700 hover:bg-brand-800 text-white font-medium rounded-xl py-3 text-sm transition-colors disabled:opacity-60">
        {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
        Send answers
      </button>
    </div>
  )
}
