// What the doctor tapped, as the findings the backend takes. An untouched item is never sent.
import { SECTIONS, visibleItems, type ExamItem, type ExamSection } from './examCatalog.ts'

export interface ItemValue {
  status?: 'present' | 'absent'
  detail?: string
  measure?: string
}
export type ExamValues = Record<string, ItemValue>
/** Free text for signs the list does not have, by section id. */
export type OtherText = Record<string, string>

export interface ExamFinding {
  code: string
  system: string
  label: string
  status: 'present' | 'absent'
  value?: string
}

function finding(item: ExamItem, v: ItemValue | undefined): ExamFinding | null {
  const { code, system, label } = item
  const measure = v?.measure?.trim()
  const amount = measure && item.measure ? [measure, item.measure.unit, item.measure.suffix].filter(Boolean).join(' ') : ''
  if (item.measureOnly) return amount ? { code, system, label, status: 'present', value: amount } : null
  if (!v?.status) return null
  const value = v.status === 'present' ? [v.detail, amount].filter(Boolean).join(', ') : ''
  return { code, system, label, status: v.status, ...(value ? { value } : {}) }
}

export function toFindings(values: ExamValues, other: OtherText, ageMonths: number | null): ExamFinding[] {
  return SECTIONS.flatMap((section) => {
    const found = visibleItems(section, ageMonths)
      .map((item) => finding(item, values[item.code]))
      .filter((f) => f !== null)
    const text = other[section.id]?.trim()
    if (text) {
      const system = section.items[0].system
      found.push({ code: `${section.id.toLowerCase()}.other`, system, label: text, status: 'present' })
    }
    return found
  })
}

/** "All normal": the untouched core signs of one section become absent. Returns which, so it can be undone. */
export function markNormal(
  values: ExamValues,
  section: ExamSection,
  ageMonths: number | null,
): { values: ExamValues; marked: string[] } {
  const marked = visibleItems(section, ageMonths)
    .filter((i) => !i.more && !i.byHand && !i.measureOnly && !values[i.code]?.status)
    .map((i) => i.code)
  const next = { ...values }
  for (const code of marked) next[code] = { status: 'absent' }
  return { values: next, marked }
}

export function undoNormal(values: ExamValues, marked: string[]): ExamValues {
  const next = { ...values }
  for (const code of marked) if (next[code]?.status === 'absent') delete next[code]
  return next
}
