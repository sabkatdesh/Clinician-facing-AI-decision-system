import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Loader2, AlertCircle, Clock } from 'lucide-react'
import { usePipelineState, useInvalidatePipeline } from '@/hooks/usePipelineState'
import { pipelineApi, type PipelineStateResponse } from '@/api/pipeline'
import { useNoticeStore } from '@/stores/noticeStore'
import ProcessingScreen from '@/components/pipeline/ProcessingScreen'
import FinalReportView from '@/components/pipeline/FinalReportView'
import HITL1ExamApproval from '@/components/pipeline/hitl/HITL1ExamApproval'
import HITL2ExamFindings from '@/components/pipeline/hitl/HITL2ExamFindings'
import HITL3DiagnosisReview from '@/components/pipeline/hitl/HITL3DiagnosisReview'
import HITL3bMissingData from '@/components/pipeline/hitl/HITL3bMissingData'

export default function SessionPage() {
  const { threadId } = useParams<{ threadId: string }>()
  const navigate     = useNavigate()
  const { data, isLoading, isError, refetch, stalled, checkAgain } = usePipelineState(threadId)
  const { notice, setNotice } = useNoticeStore()

  // A notice belongs to one case; a new one (409) means the screen is out of date.
  useEffect(() => () => setNotice(null), [threadId, setNotice])
  useEffect(() => { if (notice) refetch() }, [notice, refetch])

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Loader2 className="w-8 h-8 text-brand-600 animate-spin" />
      </div>
    )
  }

  if (isError) {
    return (
      <div className="max-w-md mx-auto px-4 py-12 text-center">
        <AlertCircle className="w-10 h-10 text-red-400 mx-auto mb-3" />
        <p className="text-slate-700 font-medium mb-1">Could not load session</p>
        <p className="text-sm text-slate-400 mb-5">Your work is safe. Check your connection and try again.</p>
        <button onClick={() => refetch()}
          className="text-sm text-brand-700 border border-brand-200 px-4 py-2 rounded-xl hover:bg-brand-50 transition-colors">
          Try again
        </button>
      </div>
    )
  }

  if (!data || data.status === 'not_found') {
    return (
      <div className="max-w-md mx-auto px-4 py-12 text-center">
        <p className="text-slate-600">Session not found.</p>
        <button onClick={() => navigate('/worklist')} className="mt-4 text-sm text-brand-700 underline">
          Back to worklist
        </button>
      </div>
    )
  }

  const screen = data.legacy && data.status !== 'complete'
    ? <LegacyScreen message={data.error} />
    : data.status === 'failed'
    ? <FailedScreen state={data} />
    : stalled
      ? <SlowScreen onCheckAgain={checkAgain} />
      : pipelineScreen(data)

  return (
    <>
      {notice && (
        <div role="alert" className="max-w-md mx-auto mt-4 px-4 py-3 rounded-xl bg-amber-50 text-sm text-amber-800">
          {notice}
        </div>
      )}
      {screen}
    </>
  )
}

function FailedScreen({ state }: { state: PipelineStateResponse }) {
  const invalidate = useInvalidatePipeline()
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  const retry = async () => {
    setBusy(true)
    setProblem(null)
    try {
      await pipelineApi.resume(state.thread_id, 'retry_failed', {})
      invalidate(state.thread_id)
    } catch {
      setProblem('Could not retry. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="max-w-md mx-auto px-4 py-12 text-center">
      <AlertCircle className="w-10 h-10 text-red-400 mx-auto mb-3" />
      <h1 className="text-slate-800 font-medium mb-1">This case stopped with an error</h1>
      <p className="text-sm text-slate-500 mb-1">{state.error}</p>
      <p className="text-sm text-slate-400 mb-5">What you entered is saved.</p>
      {problem && <p className="text-sm text-red-600 mb-3">{problem}</p>}
      <button onClick={retry} disabled={busy}
        className="text-sm text-white bg-brand-700 px-5 py-2 rounded-xl disabled:opacity-50">
        {busy ? 'Retrying…' : 'Retry'}
      </button>
    </div>
  )
}

function LegacyScreen({ message }: { message?: string }) {
  return (
    <div className="max-w-md mx-auto px-4 py-12 text-center">
      <AlertCircle className="w-10 h-10 text-amber-500 mx-auto mb-3" />
      <h1 className="text-slate-800 font-medium mb-1">This case cannot be continued</h1>
      <p className="text-sm text-slate-500">{message}</p>
    </div>
  )
}

function SlowScreen({ onCheckAgain }: { onCheckAgain: () => void }) {
  return (
    <div className="max-w-md mx-auto px-4 py-12 text-center">
      <Clock className="w-10 h-10 text-amber-500 mx-auto mb-3" />
      <h1 className="text-slate-800 font-medium mb-1">This is taking longer than expected</h1>
      <p className="text-sm text-slate-400 mb-5">
        The case is saved. It has not changed for a while, so checking has paused.
      </p>
      <button onClick={onCheckAgain}
        className="text-sm text-brand-700 border border-brand-200 px-4 py-2 rounded-xl hover:bg-brand-50 transition-colors">
        Check again
      </button>
    </div>
  )
}

function pipelineScreen(data: PipelineStateResponse) {
  // Pipeline complete — show the final report
  if (data.status === 'complete') {
    return <FinalReportView state={data} />
  }

  // HITL gates — paused and waiting for the doctor
  if (data.status === 'paused' && data.paused_at) {
    switch (data.paused_at) {
      case 'hitl_1_recommendation_approval':
        return <HITL1ExamApproval state={data} />
      case 'hitl_2_exam_input':
        return <HITL2ExamFindings state={data} />
      case 'hitl_3b_missing_data':
        return <HITL3bMissingData key={data.values.missing_round ?? 0} state={data} />
      case 'hitl_3_diagnosis_approval':
        return <HITL3DiagnosisReview state={data} />
      default:
        return <HITLPlaceholder label="Your input needed" detail={data.paused_at} />
    }
  }

  // Running (either status='running' or status='paused' with no paused_at — pipeline between stages)
  return <ProcessingScreen state={data} />
}

function HITLPlaceholder({ label, detail }: { label: string; detail: string }) {
  return (
    <div className="max-w-md mx-auto px-4 py-12 text-center">
      <div className="w-14 h-14 rounded-full bg-amber-50 flex items-center justify-center mx-auto mb-4">
        <span className="text-2xl">⏸</span>
      </div>
      <h1 className="text-lg font-semibold text-slate-800 mb-2">{label}</h1>
      <div className="bg-amber-50 rounded-xl px-4 py-3 text-xs text-amber-700">
        Coming in {detail}
      </div>
    </div>
  )
}
