// @vitest-environment jsdom
import assert from 'node:assert/strict'
import { beforeEach, test, vi } from 'vitest'
import { assignDraft, clearTimes, discardDraft, startTiming, timesCsv } from '../src/lib/entryTimer'

const hide = (hidden: boolean) => {
  Object.defineProperty(document, 'visibilityState', { configurable: true, value: hidden ? 'hidden' : 'visible' })
  document.dispatchEvent(new Event('visibilitychange'))
}

beforeEach(() => {
  vi.useFakeTimers()
  clearTimes()
  hide(false)
})

test('only visible time counts, per case and screen', () => {
  const intake = startTiming('draft', 'intake')
  vi.advanceTimersByTime(60_000)
  hide(true)
  vi.advanceTimersByTime(600_000)
  hide(false)
  vi.advanceTimersByTime(30_000)
  intake()
  assignDraft('case-1')
  const exam = startTiming('case-1', 'exam')
  vi.advanceTimersByTime(45_000)
  exam()
  exam() // stopping twice adds nothing

  assert.equal(timesCsv(), 'case,intake_s,exam_s,questions_s,total_s\ncase-1,90,45,0,135\n')
})

test('an abandoned intake is not added to the next case', () => {
  const first = startTiming('draft', 'intake')
  vi.advanceTimersByTime(50_000)
  first()
  discardDraft()
  const second = startTiming('draft', 'intake')
  vi.advanceTimersByTime(10_000)
  second()
  assignDraft('case-2')

  assert.match(timesCsv(), /case-2,10,0,0,10/)
})
