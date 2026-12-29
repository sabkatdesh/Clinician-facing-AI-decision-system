import { useNavigate } from 'react-router-dom'
import { CheckCircle, ArrowRight } from 'lucide-react'
import type { PipelineStateResponse } from '@/api/pipeline'

export default function FinalReportView({ state }: { state: PipelineStateResponse }) {
  const navigate = useNavigate()
  const decision = state.values.doctor_decision
  const chosen = state.values.differential?.ranked.find(d => d.slug === decision?.slug)
  const name = chosen?.name ?? decision?.diagnosis_text ?? (decision ? 'Undetermined' : null)

  return (
    <div className="max-w-lg mx-auto px-4 py-6">
      <div className="text-center mb-5">
        <CheckCircle className="w-12 h-12 text-emerald-500 mx-auto mb-3" />
        <h1 className="text-lg font-semibold text-slate-800 mb-1">Case complete</h1>
        <p className="text-sm text-slate-500">The report is saved to the patient profile.</p>
      </div>

      {name && (
        <div className="bg-brand-50 border border-brand-100 rounded-xl px-4 py-3 mb-4">
          <p className="text-xs text-brand-600">Diagnosis by the doctor</p>
          <p className="text-sm font-semibold text-brand-800">{name}</p>
          {decision?.note && <p className="text-xs text-slate-600 mt-1">{decision.note}</p>}
        </div>
      )}

      {chosen && chosen.supports.length > 0 && (
        <ul className="border border-slate-100 rounded-xl px-4 py-3 space-y-1.5">
          {chosen.supports.map(l => (
            <li key={`${l.finding_id}-${l.claim_id}`} className="text-xs text-slate-700">
              <span className="font-medium">{l.finding}</span> — {l.claim}
              <span className="block text-[11px] text-slate-400">{l.sources.join('; ')}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-6 flex gap-3">
        <button onClick={() => navigate(`/patients/${state.session.patient_id}`)}
          className="flex-1 flex items-center justify-center gap-2 bg-brand-700 hover:bg-brand-800 text-white font-medium rounded-xl py-3 text-sm transition-colors">
          View patient profile <ArrowRight className="w-4 h-4" />
        </button>
        <button onClick={() => navigate('/worklist')}
          className="flex-1 flex items-center justify-center border border-slate-200 text-slate-600 font-medium rounded-xl py-3 text-sm hover:bg-slate-50 transition-colors">
          Worklist
        </button>
      </div>

      <p className="text-center text-xs text-slate-400 mt-6">Decision support only. The final judgement is yours.</p>
    </div>
  )
}
