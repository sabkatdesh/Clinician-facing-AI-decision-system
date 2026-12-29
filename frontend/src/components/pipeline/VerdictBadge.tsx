import { CheckCircle, XCircle, AlertCircle } from 'lucide-react'
import type { FinalReport } from '@/api/sessions'

const BADGES = {
  confirmed: { label: 'Confirmed', icon: CheckCircle, style: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  uncertain: { label: 'Undetermined', icon: AlertCircle, style: 'bg-amber-50 text-amber-700 border-amber-200' },
  incorrect: { label: 'Changed by doctor', icon: XCircle, style: 'bg-sky-50 text-sky-700 border-sky-200' },
}

export default function VerdictBadge({ verdict }: { verdict: FinalReport['verdict'] }) {
  const { label, icon: Icon, style } = BADGES[verdict]
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full border ${style}`}>
      <Icon className="w-3.5 h-3.5" />{label}
    </span>
  )
}
