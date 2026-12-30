import type { RangeRow } from '@/api/reference'
import Chips from '@/components/ui/Chips'
import { hintFor, rangeText, type LabEntry, type LabStatus, type LabValues } from '@/lib/labPayload'

const STATUS: Record<LabStatus, string> = {
  result: 'Result',
  not_available: 'Not available',
  awaiting: 'Awaiting report',
}

/** One test: its result (or why there is none), the range for this child and where the range comes from. */
export function LabField({
  row,
  entry,
  onChange,
}: {
  row: RangeRow
  /** undefined until the doctor touches it: nothing is preselected */
  entry: LabEntry | undefined
  onChange: (entry: LabEntry) => void
}) {
  const unit = entry?.unit ?? row.units[0]
  const value = entry?.value ?? ''
  const hint = hintFor(row, value, unit)
  const typing = !entry || entry.status === 'result'
  const current: LabEntry = entry ?? { status: 'result', value: '' }
  // Anything the doctor changes is theirs, so it counts as confirmed.
  const change = (next: LabEntry) => onChange(next.source ? { ...next, confirmed: true } : next)
  const unchecked = current.source === 'photo' && !current.confirmed
  return (
    <div className="space-y-2">
      <Chips
        options={Object.keys(STATUS) as LabStatus[]}
        value={entry?.status}
        format={(s) => STATUS[s]}
        onChange={(status) => status && change({ ...current, status })}
      />
      {typing && row.qualitative && (
        <Chips
          options={row.qualitative}
          value={value || undefined}
          onChange={(v) => change({ ...current, status: 'result', value: v ?? '' })}
        />
      )}
      {typing && !row.qualitative && (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              inputMode="decimal"
              aria-label={`${row.name} result`}
              value={value}
              onChange={(e) => change({ ...current, status: 'result', unit, value: e.target.value })}
              className="input-field min-h-11 w-32"
            />
            {row.units.length > 1 ? (
              <Chips options={row.units} value={unit} onChange={(u) => u && change({ ...current, unit: u })} />
            ) : (
              <span className="text-sm text-slate-500">{unit}</span>
            )}
            {hint && <span className="text-sm font-medium text-amber-800">{hint}</span>}
          </div>
          <p className="text-xs text-slate-500">
            {rangeText(row)}
            {row.source && <span className="ml-1 text-slate-400">({row.source})</span>}
          </p>
        </>
      )}
      {unchecked && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">
          Read from a photo: check it against the report.
          <button
            type="button"
            onClick={() => change(current)}
            className="min-h-11 rounded-xl border border-amber-700 px-3 font-medium focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-600"
          >
            Confirm
          </button>
        </div>
      )}
    </div>
  )
}

/** The tests the doctor taps. Vital signs are asked at intake, so they are not offered here. */
export default function LabPanel({
  rows,
  values,
  onChange,
}: {
  rows: RangeRow[]
  values: LabValues
  onChange: (values: LabValues) => void
}) {
  const tests = rows.filter((r) => !r.vital)

  function toggle(row: RangeRow) {
    const next = { ...values }
    if (next[row.test]) delete next[row.test]
    else next[row.test] = { status: 'result', value: '' }
    onChange(next)
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {tests.map((row) => (
          <button
            key={row.test}
            type="button"
            aria-pressed={!!values[row.test]}
            onClick={() => toggle(row)}
            className={`min-h-11 rounded-xl border px-3 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 ${
              values[row.test] ? 'border-brand-700 bg-brand-50 font-medium text-brand-800' : 'border-slate-200 text-slate-600'
            }`}
          >
            {row.name}
          </button>
        ))}
      </div>
      {tests
        .filter((row) => values[row.test])
        .map((row) => (
          <section key={row.test} aria-label={row.name} className="rounded-xl border border-slate-200 p-3">
            <h3 className="mb-2 text-sm font-medium text-slate-800">{row.name}</h3>
            <LabField row={row} entry={values[row.test]!} onChange={(e) => onChange({ ...values, [row.test]: e })} />
          </section>
        ))}
    </div>
  )
}
