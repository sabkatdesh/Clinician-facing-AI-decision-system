import { useEffect, useRef } from 'react'
import { startTiming, type Screen } from '@/lib/entryTimer'

/** Times this screen for this case. The returned function stops early, before the case gets its id. */
export function useEntryTimer(caseId: string, screen: Screen) {
  const stop = useRef<() => void>(() => {})
  useEffect(() => {
    stop.current = startTiming(caseId, screen)
    return () => stop.current()
  }, [caseId, screen])
  return () => stop.current()
}
