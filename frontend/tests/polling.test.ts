import { test } from 'node:test'
import assert from 'node:assert/strict'
import { isStalled, nextInterval, trackProgress, NO_CHANGE_CAP_MS } from '../src/lib/polling.ts'
import type { PollData } from '../src/lib/polling.ts'

const running = (stage: string): PollData => ({
  status: 'running', paused_at: null, session: { status: 'running', current_stage: stage, updated_at: stage },
})

test('polls while running and stops when nothing changes for the cap', () => {
  const start = trackProgress(null, running('a'), 0)
  assert.equal(nextInterval(running('a'), start, 1000), 5000)
  assert.equal(nextInterval(running('a'), start, NO_CHANGE_CAP_MS), false)
  assert.equal(isStalled(running('a'), start, NO_CHANGE_CAP_MS), true)
})

test('a change in the session restarts the clock', () => {
  const start = trackProgress(null, running('a'), 0)
  const same = trackProgress(start, running('a'), 1000)
  const moved = trackProgress(same, running('b'), 2000)
  assert.equal(same.since, 0)
  assert.equal(moved.since, 2000)
})

test('the cap also applies when no state ever arrives', () => {
  const start = trackProgress(null, undefined, 0)
  assert.equal(nextInterval(undefined, start, 1000), 3000)
  assert.equal(nextInterval(undefined, start, NO_CHANGE_CAP_MS), false)
})

test('finished, failed and doctor-waiting states stop polling and are never stalled', () => {
  for (const data of [
    { status: 'complete', paused_at: null },
    { status: 'failed', paused_at: null },
    { status: 'not_found', paused_at: null },
    { status: 'paused', paused_at: 'hitl_2_exam_input' },
  ] as PollData[]) {
    const start = trackProgress(null, data, 0)
    assert.equal(nextInterval(data, start, 1000), false)
    assert.equal(isStalled(data, start, NO_CHANGE_CAP_MS * 2), false)
  }
})
