import { useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { pipelineApi } from '@/api/pipeline'
import { isStalled, nextInterval, trackProgress, NO_CHANGE_CAP_MS, type Progress } from '@/lib/polling'

// The override is for checking the slow screen by hand; unset in normal use.
const CAP_MS = Number(import.meta.env.VITE_POLL_CAP_MS) || NO_CHANGE_CAP_MS

export function usePipelineState(threadId: string | undefined) {
  const progress = useRef<{ threadId?: string; value: Progress | null }>({ value: null })
  const [, setRestarts] = useState(0)

  const track = (data: Parameters<typeof trackProgress>[1]) => {
    if (progress.current.threadId !== threadId) progress.current = { threadId, value: null }
    return (progress.current.value = trackProgress(progress.current.value, data, Date.now()))
  }

  const query = useQuery({
    queryKey: ['pipeline', threadId],
    queryFn: () => pipelineApi.getState(threadId!),
    enabled: !!threadId,
    staleTime: 0,
    refetchInterval: (q) => nextInterval(q.state.data, track(q.state.data), Date.now(), CAP_MS),
    refetchIntervalInBackground: false,
  })

  // Read so that a poll returning the same data still re-renders, and the slow screen can appear.
  void query.dataUpdatedAt
  const stalled = !!query.data && isStalled(query.data, track(query.data), Date.now(), CAP_MS)

  const checkAgain = () => {
    progress.current.value = null
    setRestarts((n) => n + 1)
    query.refetch()
  }

  return { ...query, stalled, checkAgain }
}

export function useInvalidatePipeline() {
  const qc = useQueryClient()
  return (threadId: string) => {
    qc.invalidateQueries({ queryKey: ['pipeline', threadId] })
    qc.invalidateQueries({ queryKey: ['sessions'] })
  }
}
