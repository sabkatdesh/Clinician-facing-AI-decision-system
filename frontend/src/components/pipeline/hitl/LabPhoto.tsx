import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { referenceApi } from '@/api/reference'
import type { Lab } from '@/lib/labPayload'
import { readReportFile } from '@/lib/reportFile'

/** Reads a photo or PDF of a report. Nothing it reads is used until the doctor confirms each value. */
export default function LabPhoto({ onRead }: { onRead: (results: Lab[]) => void }) {
  const { data: enabled } = useQuery({ queryKey: ['lab-photo'], queryFn: () => referenceApi.photo(), staleTime: Infinity })
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  async function read(file: File) {
    setBusy(true)
    setMessage('')
    try {
      const { results, unread } = await referenceApi.extract(await readReportFile(file))
      onRead(results.map((r) => ({ ...r, status: 'result' })))
      const count = `Read ${results.length} ${results.length === 1 ? 'value' : 'values'}. Check each against the paper.`
      setMessage(unread.length ? `${count} Type these yourself: ${unread.join(', ')}.` : count)
    } catch {
      setMessage('The report could not be read. Type the values instead.')
    } finally {
      setBusy(false)
    }
  }

  if (!enabled) return null
  return (
    <div className="space-y-1">
      <label className="inline-flex min-h-11 cursor-pointer items-center rounded-xl border border-slate-300 px-3 text-sm font-medium text-slate-700 focus-within:ring-2 focus-within:ring-brand-600">
        {busy ? 'Reading the report…' : 'Read from a photo of a report'}
        <input
          type="file"
          accept="image/jpeg,image/png,application/pdf"
          className="sr-only"
          disabled={busy}
          onChange={(e) => {
            const file = e.target.files?.[0]
            e.target.value = ''
            if (file) void read(file)
          }}
        />
      </label>
      <p className="text-xs text-slate-500">Cover the patient&apos;s name before you take the photo.</p>
      {message && (
        <p role="status" className="text-sm text-slate-700">
          {message}
        </p>
      )}
    </div>
  )
}
