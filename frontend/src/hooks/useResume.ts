import { useRef, useState } from 'react'
import { pipelineApi, type PipelineStateResponse } from '@/api/pipeline'
import { useInvalidatePipeline } from '@/hooks/usePipelineState'

/** One answer per pause: locked while it is sent, and after success until the case has moved. */
export function useResume(state: PipelineStateResponse) {
  const invalidate = useInvalidatePipeline()
  const pause = `${state.paused_at}|${state.session.updated_at}`
  const [sent, setSent] = useState('')
  const [error, setError] = useState('')
  const inFlight = useRef(false) // two clicks can land before React re-renders

  async function submit(resumeType: string, payload: Record<string, unknown>) {
    if (inFlight.current || sent === pause) return
    inFlight.current = true
    setSent(pause)
    setError('')
    try {
      await pipelineApi.resume(state.thread_id, resumeType, payload)
      invalidate(state.thread_id)
    } catch {
      setSent('')
      setError('Failed to submit. Please try again.')
    } finally {
      inFlight.current = false
    }
  }

  return { submit, busy: sent === pause, error, setError }
}
