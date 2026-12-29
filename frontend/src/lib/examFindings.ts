export interface ExamFinding {
  system: string
  label: string
  status: 'present' | 'absent'
  value?: string
}

const SYSTEMS: Record<string, string> = {
  'CARDIOVASCULAR SYSTEM': 'CVS',
  'RESPIRATORY SYSTEM': 'RS',
  'CENTRAL NERVOUS SYSTEM': 'CNS',
  'GASTROINTESTINAL SYSTEM': 'GIT',
  'GENITOURINARY SYSTEM': 'GUS',
  'MUSCULOSKELETAL SYSTEM': 'MSK',
}

/** The composed examination text as a list: the same lines the doctor previews. */
export function examFindings(text: string): ExamFinding[] {
  const found: ExamFinding[] = []
  let system = ''
  for (const raw of text.split('\n')) {
    const line = raw.trim().replace(/^- /, '')
    if (!line) continue
    const header = SYSTEMS[line.replace(/:$/, '')]
    if (header) { system = header; continue }
    const at = line.indexOf(': ')
    if (at < 0) { found.push({ system, label: line, status: 'present' }); continue }
    const label = line.slice(0, at)
    const value = line.slice(at + 2)
    if (value === 'Absent' || value === 'Negative') found.push({ system, label, status: 'absent' })
    else if (value === 'Not elevated') found.push({ system, label: `${label} elevated`, status: 'absent' })
    else if (value === 'Present' || value === 'Positive') found.push({ system, label, status: 'present' })
    else {
      const detail = /^Present \((.*)\)$/.exec(value)
      found.push({ system, label, status: 'present', value: detail ? detail[1] : value })
    }
  }
  return found
}
