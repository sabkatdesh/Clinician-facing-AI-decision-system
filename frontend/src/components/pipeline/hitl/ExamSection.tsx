import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import Chips from '@/components/ui/Chips'
import { visibleItems, type ExamItem, type ExamSection as Section } from '@/lib/examCatalog'
import type { ExamValues, ItemValue } from '@/lib/examPayload'

const STATUS = ['present', 'absent'] as const
const STATUS_TONE = {
  present: 'bg-amber-600 border-amber-600 text-white',
  absent: 'bg-emerald-700 border-emerald-700 text-white',
}
const capital = (s: string) => s[0].toUpperCase() + s.slice(1)

function MeasureInput({ item, value, onChange }: { item: ExamItem; value: string; onChange: (v: string) => void }) {
  return (
    <label className="flex items-center gap-2 text-sm text-slate-500">
      <input
        type="text"
        inputMode="decimal"
        aria-label={`${item.label} in ${item.measure!.unit}`}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="input-field min-h-11 w-20"
      />
      {item.measure!.unit}
    </label>
  )
}

function Item({ item, value, onChange }: { item: ExamItem; value: ItemValue; onChange: (v: ItemValue) => void }) {
  return (
    <div role="group" aria-label={item.label} className="border-b border-slate-100 py-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-slate-800">{item.label}</span>
        {item.measureOnly ? (
          <MeasureInput item={item} value={value.measure ?? ''} onChange={(measure) => onChange({ measure })} />
        ) : (
          <Chips
            options={STATUS}
            value={value.status}
            format={capital}
            tone={(s) => STATUS_TONE[s]}
            onChange={(status) => onChange({ ...value, status })}
          />
        )}
      </div>
      {value.status === 'present' && (item.options || item.measure) && (
        <div className="mt-2 flex flex-wrap items-center justify-end gap-2">
          {item.options && (
            <Chips options={item.options} value={value.detail} onChange={(detail) => onChange({ ...value, detail })} />
          )}
          {item.measure && (
            <MeasureInput item={item} value={value.measure ?? ''} onChange={(measure) => onChange({ ...value, measure })} />
          )}
        </div>
      )}
    </div>
  )
}

export default function ExamSection({
  section,
  ageMonths,
  values,
  other,
  marked,
  startOpen,
  recommended,
  onChange,
  onOther,
  onAllNormal,
  onUndo,
}: {
  section: Section
  ageMonths: number | null
  values: ExamValues
  other: string
  /** Codes that "All normal" filled in this section. */
  marked: string[]
  startOpen: boolean
  recommended: boolean
  onChange: (code: string, value: ItemValue) => void
  onOther: (text: string) => void
  onAllNormal: () => void
  onUndo: () => void
}) {
  const [open, setOpen] = useState(startOpen)
  const [more, setMore] = useState(false)
  const items = visibleItems(section, ageMonths)
  const recorded = items.filter((i) => values[i.code]?.status || values[i.code]?.measure?.trim())
  const present = recorded.filter((i) => values[i.code].status === 'present').length
  const absent = recorded.filter((i) => values[i.code].status === 'absent').length
  // a recorded item stays on screen even when it lives under "More"
  const shown = items.filter((i) => !i.more || more || values[i.code]?.status)
  const stillMarked = items.filter((i) => marked.includes(i.code) && values[i.code]?.status === 'absent')
  const Chevron = open ? ChevronDown : ChevronRight

  return (
    <section className="rounded-2xl border border-slate-200 bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4">
        <h2 className="flex-1">
          <button
            type="button"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
            className="flex min-h-12 w-full items-center gap-2 text-left text-sm font-semibold text-slate-800"
          >
            <Chevron aria-hidden className="h-4 w-4 shrink-0 text-slate-400" />
            {section.title}
            {recommended && <span className="text-xs font-normal text-brand-700">recommended</span>}
            {recorded.length > 0 && (
              <span className="text-xs font-normal text-slate-500">
                {present} present, {absent} absent
              </span>
            )}
          </button>
        </h2>
        {open && (
          <button
            type="button"
            aria-label={`All normal: ${section.title}`}
            onClick={onAllNormal}
            className="min-h-11 rounded-xl border border-emerald-700 px-3 text-sm text-emerald-800 hover:bg-emerald-50"
          >
            All normal
          </button>
        )}
      </div>

      {open && (
        <div className="px-4 pb-3">
          {stillMarked.length > 0 && (
            <div className="mb-2 flex items-start justify-between gap-2 rounded-xl bg-emerald-50 px-3 py-2">
              <p role="status" aria-label={`Marked absent in ${section.title}`} className="text-xs text-emerald-900">
                Marked absent: {stillMarked.map((i) => i.label).join(', ')}
              </p>
              <button type="button" onClick={onUndo} className="min-h-11 shrink-0 px-2 text-sm text-emerald-900 underline">
                Undo
              </button>
            </div>
          )}
          {shown.map((item) => (
            <Item key={item.code} item={item} value={values[item.code] ?? {}} onChange={(v) => onChange(item.code, v)} />
          ))}
          <div className="flex flex-wrap items-center gap-3 pt-2">
            {items.some((i) => i.more) && (
              <button
                type="button"
                aria-expanded={more}
                onClick={() => setMore(!more)}
                className="min-h-11 text-sm text-brand-700"
              >
                {more ? 'Fewer signs' : 'More signs'}
              </button>
            )}
            <input
              type="text"
              aria-label={`Other signs seen: ${section.title}`}
              placeholder="Other signs seen…"
              value={other}
              onChange={(e) => onOther(e.target.value)}
              className="input-field min-h-11 min-w-40 flex-1"
            />
          </div>
        </div>
      )}
    </section>
  )
}
