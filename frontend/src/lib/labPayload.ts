import type { PipelineValues } from '@/api/pipeline'
import type { Age, RangeRow } from '@/api/reference'

export type LabStatus = 'result' | 'not_available' | 'awaiting'

export interface LabEntry {
  status: LabStatus
  value: string
  unit?: string
  /** read from a photo: not used until confirmed */
  source?: 'photo'
  confirmed?: boolean
}

/** Keyed by test code. A test is here only when the doctor tapped it. */
export type LabValues = Record<string, LabEntry>

export interface Lab {
  test: string
  status: LabStatus
  value?: number | string
  unit?: string
  source?: 'typed' | 'photo'
  confirmed?: boolean
}

const QUALITATIVE = new Set(['positive', 'negative'])

function parsed(value: string): number | string | null {
  const text = value.trim()
  if (QUALITATIVE.has(text)) return text
  const number = Number(text)
  return text && Number.isFinite(number) ? number : null
}

/** The first chosen test that says "result" but has none. */
export function missingValue(values: LabValues): string | null {
  const found = Object.entries(values).find(([, e]) => e.status === 'result' && parsed(e.value) === null)
  return found ? found[0] : null
}

export function toLabs(values: LabValues): Lab[] {
  return Object.entries(values).flatMap(([test, entry]): Lab[] => {
    if (entry.status !== 'result') return [{ test, status: entry.status }]
    const value = parsed(entry.value)
    if (value === null) return []
    const photo = entry.source ? { source: entry.source, confirmed: !!entry.confirmed } : {}
    return [{ test, status: entry.status, value, ...(entry.unit ? { unit: entry.unit } : {}), ...photo }]
  })
}

/** The first value read from a photo that the doctor has not confirmed yet. */
export function unconfirmed(values: LabValues): string | null {
  const found = Object.entries(values).find(([, e]) => e.source === 'photo' && !e.confirmed)
  return found ? found[0] : null
}

/** Adds what was read from a photo. A test the doctor already chose is left as it is. */
export function fromPhoto(values: LabValues, results: Lab[]): LabValues {
  const next = { ...values }
  for (const lab of results) {
    next[lab.test] ??= {
      status: 'result', value: String(lab.value ?? ''), unit: lab.unit, source: 'photo', confirmed: false,
    }
  }
  return next
}

/** A hint while typing. The server works the flag out again. */
export function hintFor(row: RangeRow, value: string, unit: string | undefined): string {
  const number = parsed(value)
  const limits = row.range
  if (!limits || typeof number !== 'number') return ''
  const x = Math.round(number * (row.factors[unit ?? row.units[0]!] ?? 1) * 100) / 100
  if ((limits.low !== undefined && x < limits.low) || (limits.low_to !== undefined && x <= limits.low_to)) {
    return 'below the range'
  }
  if ((limits.high !== undefined && x > limits.high) || (limits.high_from !== undefined && x >= limits.high_from)) {
    return 'above the range'
  }
  return ''
}

export function rangeText(row: RangeRow): string {
  const r = row.range
  if (!r) return 'No sourced range'
  const unit = row.units[0] ?? ''
  if (r.low !== undefined && r.high !== undefined) return `Range for age: ${r.low}–${r.high} ${unit}`
  if (r.low !== undefined) return `Low for age: under ${r.low} ${unit}`
  if (r.high !== undefined) return `High for age: over ${r.high} ${unit}`
  if (r.low_to !== undefined) return `Low for age: ${r.low_to} ${unit} or under`
  if (r.high_from !== undefined) return `High for age: from ${r.high_from} ${unit}`
  return 'No sourced range'
}

/** Who the ranges are for: the form's age, else the months the summary has. */
export function ageOf(values: PipelineValues): Age {
  const form = values.intake
  const info = values.patient_info as { age_months?: number | null; sex?: Age['sex'] } | null
  if (!form) return { age_months: info?.age_months, sex: info?.sex }
  const typed = form.age_years !== undefined || form.age_months !== undefined
  return {
    age_months: typed ? (form.age_years ?? 0) * 12 + (form.age_months ?? 0) : undefined,
    age_days: form.age_days,
    sex: form.sex,
  }
}

/** What was already entered for this case, so the screen shows it again. */
export function fromLabs(labs: Lab[]): LabValues {
  return Object.fromEntries(
    labs.map((lab) => {
      const photo = lab.source === 'photo' ? { source: 'photo' as const, confirmed: !!lab.confirmed } : {}
      return [lab.test, { status: lab.status, value: String(lab.value ?? ''), unit: lab.unit, ...photo }]
    }),
  )
}
