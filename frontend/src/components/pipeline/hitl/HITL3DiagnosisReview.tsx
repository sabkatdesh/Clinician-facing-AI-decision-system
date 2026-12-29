import { useState } from 'react'
import { AlertTriangle, Loader2 } from 'lucide-react'
import type { PipelineStateResponse, CitedClaim, RankedDisease, Differential } from '@/api/pipeline'
import { pipelineApi } from '@/api/pipeline'
import { useInvalidatePipeline } from '@/hooks/usePipelineState'

function Source({ claim }: { claim: CitedClaim }) {
  return <span className="block text-[11px] text-slate-400">{claim.sources.join('; ')}</span>
}

function LinkList({ links }: { links: RankedDisease['supports'] }) {
  return (
    <ul className="mt-1 space-y-1.5">
      {links.map(l => (
        <li key={`${l.finding_id}-${l.claim_id}`} className="text-xs text-slate-700">
          <span className="font-medium">{l.finding}</span> — {l.claim}
          <Source claim={l} />
        </li>
      ))}
    </ul>
  )
}

/** A link made by only one of several samples is folded, not dropped. */
function Links({ title, links, tone, samples }: {
  title: string; links: RankedDisease['supports']; tone: string; samples: number
}) {
  if (links.length === 0) return null
  const sorted = [...links].sort((a, b) => b.samples - a.samples)
  const often = sorted.filter(l => l.samples >= Math.min(2, samples))
  const once = sorted.filter(l => l.samples < Math.min(2, samples))
  return (
    <div className="mt-2">
      <p className={`text-xs font-semibold ${tone}`}>{title}</p>
      <LinkList links={often} />
      {once.length > 0 && (
        <details className="mt-1">
          <summary className="text-xs text-slate-500 cursor-pointer">Less certain links ({once.length})</summary>
          <LinkList links={once} />
        </details>
      )}
    </div>
  )
}

function DiseaseCard({ disease, rank, samples }: { disease: RankedDisease; rank: number; samples: number }) {
  return (
    <div className="rounded-2xl border border-slate-100 bg-white p-4">
      <p className="text-sm font-semibold text-slate-800">{rank}. {disease.name}</p>
      {!disease.supported && (
        <p className="mt-1 text-xs text-amber-700">No finding of this child matches a claim on its card.</p>
      )}
      <Links title="Findings that fit" links={disease.supports} tone="text-emerald-700" samples={samples} />
      <Links title="Findings against" links={disease.against} tone="text-amber-700" samples={samples} />
      {disease.missing.length > 0 && (
        <details className="mt-2">
          <summary className="text-xs text-slate-500 cursor-pointer">Not yet known ({disease.missing.length})</summary>
          <ul className="mt-1 space-y-1.5">
            {disease.missing.map(m => (
              <li key={m.claim_id} className="text-xs text-slate-600">{m.claim}<Source claim={m} /></li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}

function DangerList({ signs }: { signs: Differential['danger_signs'] }) {
  return (
    <ul className="mt-1.5 space-y-1">
      {signs.map(d => (
        <li key={`${d.slug}-${d.claim_id}`} className="text-xs text-red-700">
          {d.name}: {d.claim}<Source claim={d} />
        </li>
      ))}
    </ul>
  )
}

function DangerSigns({ diff }: { diff: Differential }) {
  if (diff.danger_signs.length === 0) return null
  const listed = diff.ranked.length > 0 ? diff.ranked : diff.closest
  const top = listed.slice(0, 2).map(d => d.slug)
  const first = diff.danger_signs.filter(d => top.includes(d.slug))
  const rest = diff.danger_signs.filter(d => !top.includes(d.slug))
  return (
    <details className="bg-red-50 border border-red-100 rounded-xl px-4 py-3">
      <summary className="text-xs font-semibold text-red-700 cursor-pointer">
        <AlertTriangle className="inline w-4 h-4 text-red-500 mr-1.5" />
        Danger signs to check ({diff.danger_signs.length}), not evaluated for this child
      </summary>
      <DangerList signs={first} />
      {rest.length > 0 && (
        <details className="mt-2">
          <summary className="text-xs text-red-600 cursor-pointer">For the other conditions ({rest.length})</summary>
          <DangerList signs={rest} />
        </details>
      )}
    </details>
  )
}

function OutsideList({ names }: { names: Differential['outside_kb'] }) {
  return (
    <ul className="space-y-1">
      {names.map(o => (
        <li key={o.name} className="text-xs text-slate-600">
          <span className="font-medium">{o.name}</span>
          {o.findings.length > 0 && ` (because of: ${o.findings.join(', ')})`}
        </li>
      ))}
    </ul>
  )
}

function OutOfSources({ diff }: { diff: Differential }) {
  return (
    <>
      {diff.other_possibilities.length > 0 && (
        <details className="border border-slate-100 rounded-2xl p-4">
          <summary className="text-xs font-semibold text-slate-600 cursor-pointer mb-2">
            Also consider (from the disease cards)
          </summary>
          {diff.other_possibilities.map(p => (
            <div key={p.slug} className="mb-2">
              <p className="text-xs font-medium text-slate-700">Listed under {p.name}</p>
              <ul className="space-y-1">
                {p.claims.map(c => (
                  <li key={c.claim_id} className="text-xs text-slate-600">{c.claim}<Source claim={c} /></li>
                ))}
              </ul>
            </div>
          ))}
        </details>
      )}
      {diff.outside_kb.length > 0 && (
        <div className="border border-dashed border-slate-300 rounded-2xl p-4">
          <p className="text-xs font-semibold text-slate-700 mb-2">
            Not from our sources. The AI suggested these names; check them yourself.
          </p>
          <OutsideList names={diff.outside_kb.slice(0, 5)} />
          {diff.outside_kb.length > 5 && (
            <details className="mt-1">
              <summary className="text-xs text-slate-500 cursor-pointer">More ({diff.outside_kb.length - 5})</summary>
              <OutsideList names={diff.outside_kb.slice(5)} />
            </details>
          )}
        </div>
      )}
      <details className="border border-slate-100 rounded-2xl px-4 py-3">
        <summary className="text-xs text-slate-500 cursor-pointer">
          This system covers {diff.coverage.length} conditions
        </summary>
        <p className="mt-2 text-xs text-slate-600">{diff.coverage.join(', ')}</p>
      </details>
    </>
  )
}

const BANDS = { high: 'High', moderate: 'Moderate', low: 'Low' }

type Choice = { kind: 'confirm'; slug: string } | { kind: 'other' } | { kind: 'undetermined' } | null

export default function HITL3DiagnosisReview({ state }: { state: PipelineStateResponse }) {
  const invalidate = useInvalidatePipeline()
  const [choice, setChoice] = useState<Choice>(null)  // nothing is preselected (ADR 0006)
  const [other, setOther] = useState('')
  const [note, setNote] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const diff = state.values.differential
  if (!diff) {
    return <p className="max-w-md mx-auto px-4 py-12 text-center text-sm text-slate-500">Not yet available.</p>
  }

  const ready = choice !== null && (choice.kind !== 'other' || other.trim() !== '')

  async function submit() {
    if (!choice) return
    setError('')
    setSubmitting(true)
    const payload: Record<string, unknown> = { decision: choice.kind }
    if (choice.kind === 'confirm') payload.slug = choice.slug
    if (choice.kind === 'other') payload.diagnosis_text = other.trim()
    if (note.trim()) payload.note = note.trim()
    try {
      await pipelineApi.resume(state.thread_id, 'hitl_3_diagnosis_approval', payload)
      invalidate(state.thread_id)
    } catch {
      setError('Failed to submit. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const option = (key: string, checked: boolean, pick: () => void, label: string) => (
    <label key={key} className="flex items-center gap-2 py-1.5 text-sm text-slate-700">
      <input type="radio" name="decision" checked={checked} onChange={pick} />
      {label}
    </label>
  )

  return (
    <div className="max-w-lg mx-auto px-4 py-6 space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-slate-800 mb-1">Choose the diagnosis</h1>
        <p className="text-sm text-slate-500">
          A draft from the disease cards ({diff.label}). You decide.
        </p>
        {state.values.confidence && diff.ranked.length > 0 && (
          <p className="mt-1 text-sm text-slate-600">
            Confidence in the first one: <span className="font-semibold">{BANDS[state.values.confidence.band]}</span>
            {state.values.confidence.provisional && ' (not yet validated by a doctor)'}
          </p>
        )}
      </div>

      {(diff.status === 'not_in_kb' || diff.ranked.length === 0) && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-sm text-amber-800">
          No condition in our sources matches these findings well enough to rank.
          {diff.closest.length > 0 && ` Closest cards: ${diff.closest.map(c => c.name).join(', ')}.`}
        </div>
      )}
      {diff.ranked.length > 0 && diff.none_fits_share > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-sm text-amber-800">
          The AI found that none of these may explain the findings. Think beyond this list.
        </div>
      )}

      <DangerSigns diff={diff} />

      {diff.ranked.map((d, i) => <DiseaseCard key={d.slug} disease={d} rank={i + 1} samples={diff.samples} />)}
      {Object.values(diff.dropped).some(n => n > 0) && (
        <p className="text-xs text-slate-400">
          {Object.values(diff.dropped).reduce((a, b) => a + b, 0)} AI-claimed links were removed because they did
          not match a card.
        </p>
      )}

      <OutOfSources diff={diff} />

      <fieldset className="border border-brand-200 rounded-2xl p-4">
        <legend className="px-1 text-xs font-semibold text-slate-600">Your diagnosis</legend>
        {diff.ranked.map(d =>
          option(d.slug, choice?.kind === 'confirm' && choice.slug === d.slug,
            () => setChoice({ kind: 'confirm', slug: d.slug }), d.name),
        )}
        {option('other', choice?.kind === 'other', () => setChoice({ kind: 'other' }), 'Another diagnosis')}
        {choice?.kind === 'other' && (
          <input type="text" value={other} onChange={e => setOther(e.target.value)}
            aria-label="Diagnosis" placeholder="Type the diagnosis" className="input-field mb-1" />
        )}
        {option('undetermined', choice?.kind === 'undetermined',
          () => setChoice({ kind: 'undetermined' }), 'Cannot determine yet')}
        <textarea rows={2} value={note} onChange={e => setNote(e.target.value)}
          aria-label="Note" placeholder="Note (optional)" className="input-field resize-none mt-2" />
      </fieldset>

      {error && <div className="bg-red-50 text-red-700 rounded-xl px-4 py-3 text-sm">{error}</div>}

      <button type="button" onClick={submit} disabled={!ready || submitting}
        className="w-full flex items-center justify-center gap-2 bg-brand-700 hover:bg-brand-800 text-white font-medium rounded-xl py-3 text-sm transition-colors disabled:opacity-60">
        {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
        Sign and save report
      </button>

      <p className="text-center text-xs text-slate-400">Decision support only. The final judgement is yours.</p>
    </div>
  )
}
