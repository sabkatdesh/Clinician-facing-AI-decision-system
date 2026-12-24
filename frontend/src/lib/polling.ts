// Polling rules for a session. Pure, so they can be tested without a browser (tests/polling.test.ts).

/** After this long with no change in the session, stop polling and tell the doctor. */
export const NO_CHANGE_CAP_MS = 8 * 60 * 1000

export interface PollData {
  status: string
  paused_at: string | null
  session?: { status: string; current_stage: string | null; updated_at: string }
}

export interface Progress {
  key: string
  since: number
}

/** True when nothing more will happen without the doctor. */
function isSettled(data: PollData): boolean {
  if (data.status === 'complete' || data.status === 'failed' || data.status === 'not_found') return true
  return data.status === 'paused' && !!data.paused_at
}

function progressKey(data: PollData | undefined): string {
  if (!data) return 'no-data'
  const s = data.session
  return [data.status, data.paused_at, s?.status, s?.current_stage, s?.updated_at].join('|')
}

export function trackProgress(prev: Progress | null, data: PollData | undefined, now: number): Progress {
  const key = progressKey(data)
  return prev && prev.key === key ? prev : { key, since: now }
}

export function isStalled(data: PollData | undefined, progress: Progress, now: number, cap = NO_CHANGE_CAP_MS): boolean {
  if (data && isSettled(data)) return false
  return now - progress.since >= cap
}

export function nextInterval(
  data: PollData | undefined, progress: Progress, now: number, cap = NO_CHANGE_CAP_MS,
): number | false {
  if (data && isSettled(data)) return false
  if (isStalled(data, progress, now, cap)) return false
  return data ? 5000 : 3000
}
