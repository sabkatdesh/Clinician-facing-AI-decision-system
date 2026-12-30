import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import type { PipelineStateResponse, ExamSystem } from '@/api/pipeline'
import ExamSection from '@/components/pipeline/hitl/ExamSection'
import LabPanel from '@/components/pipeline/hitl/LabPanel'
import LabPhoto from '@/components/pipeline/hitl/LabPhoto'
import { useReferenceRanges } from '@/hooks/useReferenceRanges'
import { useEntryTimer } from '@/hooks/useEntryTimer'
import { useResume } from '@/hooks/useResume'
import { SECTIONS, type ExamSection as Section } from '@/lib/examCatalog'
import { ageOf, fromPhoto, missingValue, toLabs, unconfirmed, type LabValues } from '@/lib/labPayload'
import { markNormal, toFindings, undoNormal, type ExamValues, type OtherText } from '@/lib/examPayload'

// ─── Determine systems from state ────────────────────────────────────────────

const ALL_SYSTEMS: ExamSystem[] = ['CVS', 'RS', 'CNS', 'GIT', 'GUS', 'MSK']
const KNOWN_CODES = new Set(ALL_SYSTEMS)

function resolveSystemsFromState(state: PipelineStateResponse): ExamSystem[] {
  const vals = state.values
  const approved = vals.doctor_approved_recommendation
  const rec = vals.exam_recommendation
  const modified = vals.doctor_modified_recommendation

  if (approved === true && rec?.primary_recommendation?.exam_types) {
    return rec.primary_recommendation.exam_types
  }
  if (approved === false && modified) {
    // Parse "CVS, RS" style text
    const parsed = modified.toUpperCase().split(/[,\s]+/).filter(t => KNOWN_CODES.has(t as ExamSystem)) as ExamSystem[]
    if (parsed.length > 0) return parsed
  }
  // Fallback to primary recommendation or all systems
  return rec?.primary_recommendation?.exam_types ?? ALL_SYSTEMS
}

/** Danger signs, then what was recommended (in that order), then the rest. */
function orderSections(systems: ExamSystem[]): Section[] {
  const rank = (s: Section) => {
    if (s.id === 'danger') return -1
    const at = s.examSystem ? systems.indexOf(s.examSystem) : -1
    return at < 0 ? systems.length : at
  }
  return [...SECTIONS].sort((a, b) => rank(a) - rank(b))
}

function ageInMonths(patientInfo: unknown): number | null {
  const age = (patientInfo as { age_months?: unknown } | null)?.age_months
  return typeof age === 'number' ? age : null
}

// ─── Main component ────────────────────────────────────────────────────────

export default function HITL2ExamFindings({ state }: { state: PipelineStateResponse }) {
  useEntryTimer(state.thread_id, 'exam')
  const systems = resolveSystemsFromState(state)
  const ageMonths = ageInMonths(state.values.patient_info)

  const [values, setValues] = useState<ExamValues>({})
  const [other, setOther] = useState<OtherText>({})
  const [marked, setMarked] = useState<Record<string, string[]>>({})
  const [labs, setLabs] = useState<LabValues>({})
  const { data: ranges } = useReferenceRanges(ageOf(state.values))
  const { submit, busy, error, setError } = useResume(state)

  const findings = toFindings(values, other, ageMonths)
  const present = findings.filter((f) => f.status === 'present').length

  function allNormal(section: Section) {
    const result = markNormal(values, section, ageMonths)
    setValues(result.values)
    setMarked((m) => ({ ...m, [section.id]: [...(m[section.id] ?? []), ...result.marked] }))
    setError('')
  }

  function undo(section: Section) {
    setValues((v) => undoNormal(v, marked[section.id] ?? []))
    setMarked((m) => ({ ...m, [section.id]: [] }))
  }

  function send() {
    if (findings.length === 0) {
      setError('Record at least one sign, or use "All normal".')
      return
    }
    const empty = missingValue(labs)
    if (empty) {
      const name = ranges?.find((r) => r.test === empty)?.name ?? empty
      setError(`Type the result of ${name}, or mark it not available or awaiting.`)
      return
    }
    const unchecked = unconfirmed(labs)
    if (unchecked) {
      const name = ranges?.find((r) => r.test === unchecked)?.name ?? unchecked
      setError(`Confirm ${name}, read from the photo, or correct it.`)
      return
    }
    const typed = toLabs(labs)
    submit('hitl_2_exam_input', { exam_findings: findings, ...(typed.length ? { labs: typed } : {}) })
  }

  return (
    <div className="mx-auto max-w-2xl px-4 pt-6">
      <div className="mb-4">
        <h1 className="text-lg font-semibold text-slate-800">Examination findings</h1>
        <p className="text-sm text-slate-500">
          Tap only what you examined. Anything left untouched is recorded as not examined.
        </p>
      </div>

      <div className="space-y-3">
        {orderSections(systems).map((section) => {
          const recommended = !!section.examSystem && systems.includes(section.examSystem)
          return (
            <ExamSection
              key={section.id}
              section={section}
              ageMonths={ageMonths}
              values={values}
              other={other[section.id] ?? ''}
              marked={marked[section.id] ?? []}
              startOpen={section.id === 'danger' || recommended}
              recommended={recommended}
              onChange={(code, value) => {
                setValues((v) => ({ ...v, [code]: value }))
                setError('')
              }}
              onOther={(text) => setOther((o) => ({ ...o, [section.id]: text }))}
              onAllNormal={() => allNormal(section)}
              onUndo={() => undo(section)}
            />
          )
        })}
        {ranges && (
          <details className="rounded-2xl border border-slate-100 bg-white p-4">
            <summary className="min-h-11 cursor-pointer text-sm font-semibold text-slate-800">
              Reports already in hand (optional)
            </summary>
            <div className="mt-2 space-y-3">
              <LabPhoto
                onRead={(read) => {
                  setLabs((v) => fromPhoto(v, read))
                  setError('')
                }}
              />
              <LabPanel
                rows={ranges}
                values={labs}
                onChange={(next) => {
                  setLabs(next)
                  setError('')
                }}
              />
            </div>
          </details>
        )}
      </div>

      <div className="safe-bottom sticky bottom-0 -mx-4 mt-4 border-t border-slate-200 bg-slate-50 px-4 py-3">
        {error && (
          <p role="alert" className="mb-2 rounded-xl bg-red-50 px-4 py-2 text-sm text-red-700">
            {error}
          </p>
        )}
        <button
          type="button"
          onClick={send}
          disabled={busy}
          className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-brand-700 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-60"
        >
          {busy && <Loader2 aria-hidden className="h-4 w-4 animate-spin" />}
          {busy ? 'Submitting…' : `Submit examination (${present} present, ${findings.length - present} absent)`}
        </button>
        <p className="mt-2 text-center text-xs text-slate-500">
          Decision support only. The final judgement is yours.
        </p>
      </div>
    </div>
  )
}
