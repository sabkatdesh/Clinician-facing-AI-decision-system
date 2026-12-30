/**
 * How long the doctor spends typing a case (M07b timing study). Visible time on the entry screens only: the wait for
 * the AI is not on them. Kept in this browser as case id and milliseconds; nothing about the patient.
 */
export type Screen = 'intake' | 'exam' | 'questions'

type Times = Record<string, Partial<Record<Screen, number>>>

const KEY = 'cads_entry_times'
const SCREENS: Screen[] = ['intake', 'exam', 'questions']

function read(): Times {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}') as Times
  } catch {
    return {}
  }
}

function write(times: Times) {
  try {
    localStorage.setItem(KEY, JSON.stringify(times))
  } catch {
    // a full or blocked storage must never stop a case being entered
  }
}

/** Counts until the returned function is called. */
export function startTiming(caseId: string, screen: Screen): () => void {
  let since: number | null = null
  let spent = 0
  let done = false
  const pause = () => {
    if (since !== null) spent += Date.now() - since
    since = null
  }
  const visibility = () => {
    if (document.visibilityState === 'hidden') pause()
    else if (since === null) since = Date.now()
  }
  visibility()
  document.addEventListener('visibilitychange', visibility)
  return () => {
    if (done) return
    done = true
    document.removeEventListener('visibilitychange', visibility)
    pause()
    const times = read()
    const entry = (times[caseId] ??= {})
    entry[screen] = (entry[screen] ?? 0) + spent
    write(times)
  }
}

/** The intake has no case id until it is sent. */
export function assignDraft(caseId: string) {
  const times = read()
  if (!times.draft) return
  times[caseId] = { ...times[caseId], ...times.draft }
  delete times.draft
  write(times)
}

export function discardDraft() {
  const times = read()
  delete times.draft
  write(times)
}

export function clearTimes() {
  write({})
}

export function timesCsv(): string {
  const rows = Object.entries(read())
    .filter(([id]) => id !== 'draft')
    .map(([id, entry]) => {
      const seconds = SCREENS.map((s) => Math.round((entry[s] ?? 0) / 1000))
      return [id, ...seconds, seconds.reduce((a, b) => a + b, 0)].join(',')
    })
  return ['case,intake_s,exam_s,questions_s,total_s', ...rows].join('\n') + '\n'
}
