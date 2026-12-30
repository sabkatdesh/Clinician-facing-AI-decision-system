import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import type { Answer, AnswerStatus, MissingItem, PipelineStateResponse } from '@/api/pipeline'
import LabPanel, { LabField } from '@/components/pipeline/hitl/LabPanel'
import LabPhoto from '@/components/pipeline/hitl/LabPhoto'
import Chips from '@/components/ui/Chips'
import { useReferenceRanges } from '@/hooks/useReferenceRanges'
import { useEntryTimer } from '@/hooks/useEntryTimer'
import { useResume } from '@/hooks/useResume'
import {
  ageOf, fromLabs, fromPhoto, missingValue, toLabs, unconfirmed, type Lab, type LabEntry, type LabValues,
} from '@/lib/labPayload'

const LABELS: Record<AnswerStatus, string> = {
  present: 'Present',
  absent: 'Absent',
  value: 'Result',
  not_available: 'Not available',
  awaiting: 'Awaiting report',
}
const SIGN: AnswerStatus[] = ['present', 'absent', 'not_available']
const TEST: AnswerStatus[] = ['value', 'not_available', 'awaiting']

// A test or examination asks for a result: "Present" would record the card claim itself as true.
const isTest = (item: MissingItem) => item.field === 'investigations' || item.field === 'required_exams'

function restored(items: MissingItem[], answers: Answer[]) {
  const picked: Record<string, AnswerStatus> = {}
  const values: Record<string, string> = {}
  const results: LabValues = {}
  for (const a of answers) {
    const item = items.find((i) => i.item_id === a.item_id)
    if (!item) continue
    if (item.lab) {
      results[a.item_id] = {
        status: a.status === 'value' ? 'result' : a.status === 'awaiting' ? 'awaiting' : 'not_available',
        value: String(a.result?.value ?? ''),
        unit: a.result?.unit,
      }
    } else {
      picked[a.item_id] = a.status
      values[a.item_id] = a.value ?? ''
    }
  }
  return { picked, values, results }
}

export default function HITL3bMissingData({ state }: { state: PipelineStateResponse }) {
  useEntryTimer(state.thread_id, 'questions')
  const items = state.values.missing_items ?? []
  const round = (state.values.missing_round ?? 0) + 1
  const parked = state.parked
  const [start] = useState(() => restored(items, parked?.answers ?? []))
  const [picked, setPicked] = useState(start.picked) // nothing is preselected (ADR 0006)
  const [values, setValues] = useState(start.values)
  const [results, setResults] = useState<LabValues>(start.results)
  const [labs, setLabs] = useState<LabValues>(() => fromLabs(parked?.labs ?? []))
  const [note, setNote] = useState(parked?.note ?? '')
  const { data: ranges, isPending } = useReferenceRanges(ageOf(state.values))
  const { submit, busy, error, setError } = useResume(state)

  const row = (item: MissingItem) => ranges?.find((r) => r.test === item.lab)

  // Decided from the item, so the field does not change kind when the ranges arrive. Without them, text.
  const asLab = (item: MissingItem) => !!item.lab && (isPending || !!row(item))

  function answerFor(item: MissingItem): Answer | null {
    if (asLab(item)) {
      const entry = results[item.item_id]
      if (!entry) return null
      if (entry.status !== 'result') return { item_id: item.item_id, status: entry.status }
      if (unconfirmed({ [item.lab!]: entry as LabEntry })) return null
      const [result] = toLabs({ [item.lab!]: entry })
      return result ? { item_id: item.item_id, status: 'value', result } : null
    }
    const status = picked[item.item_id]
    if (!status) return null
    if (status !== 'value') return { item_id: item.item_id, status }
    const value = (values[item.item_id] ?? '').trim()
    return value ? { item_id: item.item_id, status, value } : null
  }

  const answers = items.map(answerFor).filter((a): a is Answer => a !== null)
  const complete = answers.length === items.length
  const awaiting = answers.some((a) => a.status === 'awaiting') || Object.values(labs).some((l) => l.status === 'awaiting')
  const others = (ranges ?? []).filter((r) => !items.some((i) => i.lab === r.test))

  function send(resumeType: 'hitl_3b_missing_data' | 'hitl_3b_await_report') {
    const empty = missingValue(labs)
    if (empty) {
      const name = ranges?.find((r) => r.test === empty)?.name ?? empty
      setError(`Type the result of ${name}, or mark it not available or awaiting.`)
      return
    }
    const asked = Object.fromEntries(
      items.filter((i) => asLab(i) && results[i.item_id]).map((i) => [i.lab!, results[i.item_id] as LabEntry]),
    )
    const unchecked = unconfirmed({ ...labs, ...asked })
    if (unchecked) {
      const name = ranges?.find((r) => r.test === unchecked)?.name ?? unchecked
      setError(`Confirm ${name}, read from the photo, or correct it.`)
      return
    }
    const typed = toLabs(labs)
    submit(resumeType, {
      answers,
      ...(typed.length ? { labs: typed } : {}),
      ...(note.trim() ? { note: note.trim() } : {}),
    })
  }

  // A value for a test that was asked goes to that question; the rest to the other reports.
  function photoRead(read: Lab[]) {
    for (const lab of read) {
      const item = items.find((i) => i.lab === lab.test && asLab(i))
      if (item) setResults((r) => (r[item.item_id] ? r : { ...r, [item.item_id]: fromPhoto({}, [lab])[lab.test]! }))
      else setLabs((v) => fromPhoto(v, [lab]))
    }
    setError('')
  }

  const primary =
    'flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-brand-700 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-60'

  return (
    <div className="mx-auto max-w-lg space-y-4 px-4 py-6">
      <div>
        <h1 className="mb-1 text-lg font-semibold text-slate-800">A few more questions</h1>
        <p className="text-sm text-slate-500">
          Round {round} of 2. The findings so far do not settle it. Answer what you can.
        </p>
      </div>

      {parked && (
        <div role="status" className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Waiting for a report since {new Date(parked.since).toLocaleString()}. Fill it in when it arrives, or continue
          without it. This case stays here until you do.{' '}
          <Link to="/worklist" className="font-medium underline">
            Back to the worklist
          </Link>
        </div>
      )}

      <LabPhoto onRead={photoRead} />

      {items.map((item) => {
        const lab = row(item)
        return (
          <fieldset key={item.item_id} className="rounded-2xl border border-slate-100 bg-white p-4">
            <legend className="float-left mb-1 w-full text-sm text-slate-800">{item.question}</legend>
            <p className="clear-both text-xs text-slate-500">
              {item.sources.join('; ')}
              {item.has_limit && <span className="ml-1 text-amber-800">· limit not adjusted for age</span>}
            </p>
            <div className="mt-2 space-y-2">
              {asLab(item) && !lab && <p className="text-sm text-slate-500">Loading the range…</p>}
              {asLab(item) && lab && (
                <LabField
                  row={lab}
                  entry={results[item.item_id] as LabEntry | undefined}
                  onChange={(entry) => {
                    setResults((r) => ({ ...r, [item.item_id]: entry }))
                    setError('')
                  }}
                />
              )}
              {!asLab(item) && (
                <Chips
                  options={isTest(item) ? TEST : SIGN}
                  value={picked[item.item_id]}
                  format={(s) => (s === 'not_available' && !isTest(item) ? 'Not checked' : LABELS[s])}
                  onChange={(status) => {
                    setPicked((p) => {
                      const next = { ...p }
                      if (status) next[item.item_id] = status
                      else delete next[item.item_id]
                      return next
                    })
                    setError('')
                  }}
                />
              )}
              {!asLab(item) && picked[item.item_id] === 'value' && (
                <input
                  type="text"
                  value={values[item.item_id] ?? ''}
                  aria-label={`Result: ${item.question}`}
                  onChange={(e) => setValues((v) => ({ ...v, [item.item_id]: e.target.value }))}
                  placeholder="Type the result"
                  className="input-field min-h-11"
                />
              )}
            </div>
          </fieldset>
        )
      })}

      {ranges && (
        <details className="rounded-2xl border border-slate-100 bg-white p-4" open={Object.keys(labs).length > 0}>
          <summary className="min-h-11 cursor-pointer text-sm font-semibold text-slate-800">
            Other reports (optional)
          </summary>
          <div className="mt-2">
            <LabPanel rows={others} values={labs} onChange={setLabs} />
          </div>
        </details>
      )}

      <textarea
        rows={2}
        value={note}
        onChange={(e) => setNote(e.target.value)}
        aria-label="Note"
        placeholder="Note for the record (not read by the AI)"
        className="input-field resize-none"
      />

      {error && (
        <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {awaiting ? (
        <div className="space-y-2">
          <button type="button" onClick={() => send('hitl_3b_await_report')} disabled={busy} className={primary}>
            {busy && <Loader2 aria-hidden className="h-4 w-4 animate-spin" />}
            Save and wait for the report
          </button>
          <button
            type="button"
            onClick={() => send('hitl_3b_missing_data')}
            disabled={busy || !complete}
            className="min-h-12 w-full rounded-xl border border-slate-300 text-sm font-medium text-slate-700 disabled:opacity-60"
          >
            Continue without it
          </button>
        </div>
      ) : (
        <button type="button" onClick={() => send('hitl_3b_missing_data')} disabled={busy || !complete} className={primary}>
          {busy && <Loader2 aria-hidden className="h-4 w-4 animate-spin" />}
          Send answers
        </button>
      )}

      <p className="text-center text-xs text-slate-500">Decision support only. The final judgement is yours.</p>
    </div>
  )
}
