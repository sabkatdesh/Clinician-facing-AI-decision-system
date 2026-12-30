import { api } from './client'
import { useNoticeStore } from '@/stores/noticeStore'
import type { IntakePayload } from '@/lib/intakePayload'
import type { Lab } from '@/lib/labPayload'

const MOVED_ON = 'This case was already answered or has moved on. Showing the latest state.'

export type ExamSystem = 'CVS' | 'RS' | 'CNS' | 'GIT' | 'GUS' | 'MSK'

export interface ExaminationRecommendation {
  rank: number | null
  exam_types: ExamSystem[] | null
  confidence_score: number | null
  why_recommended: string | null
  supporting_findings: string[] | null
}

export interface CoTStep {
  step_number: number | null
  step_name: string | null
  reasoning: string | null
  conclusion: unknown
  confidence: number | null
}

export interface AIIntegration1Output {
  step_1: CoTStep | null
  step_2: CoTStep | null
  step_3: CoTStep | null
  step_4: CoTStep | null
  step_5: CoTStep | null
  step_6: CoTStep | null
  primary_recommendation: ExaminationRecommendation | null
  alternative_1: ExaminationRecommendation | null
  alternative_2: ExaminationRecommendation | null
  overall_confidence: number | null
  clinical_summary: string | null
  knowledge_gaps: string[] | null
  requires_hitl: boolean | null
  hitl_reason: string | null
}

export interface CitedClaim {
  claim_id: string
  claim: string
  field: string
  sources: string[]
}

export interface FindingLink extends CitedClaim {
  finding_id: string
  finding: string
  samples: number
}

export interface RankedDisease {
  slug: string
  name: string
  supported: boolean
  supports: FindingLink[]
  against: FindingLink[]
  missing: CitedClaim[]
}

export interface Differential {
  status: 'ok' | 'not_in_kb'
  samples: number
  label: string
  ranked: RankedDisease[]
  closest: { slug: string; name: string }[]
  other_possibilities: { slug: string; name: string; claims: CitedClaim[] }[]
  outside_kb: { name: string; findings: string[] }[]
  danger_signs: (CitedClaim & { slug: string; name: string })[]
  none_fits_share: number
  dropped: Record<string, number>
  coverage: string[]
}

export interface Confidence {
  band: 'high' | 'moderate' | 'low'
  provisional: boolean
}

export type AnswerStatus = 'present' | 'absent' | 'value' | 'not_available' | 'awaiting'

export interface Answer {
  item_id: string
  status: AnswerStatus
  value?: string
  result?: Lab
}

/** A case set aside until a report arrives (M07b), with what was already filled in. */
export interface Parked {
  since: string
  answers?: Answer[]
  labs?: Lab[]
  note?: string
}

export interface MissingItem extends CitedClaim {
  item_id: string
  name: string
  question: string
  /** the known test this claim is about: its result is typed as a number */
  lab?: string | null
  /** the claim states a number that is not adjusted to the child's age */
  has_limit?: boolean
}

export interface DoctorDecision {
  decision: 'confirm' | 'other' | 'undetermined'
  slug?: string
  diagnosis_text?: string
  note?: string
}

export interface PipelineValues {
  patient_info: unknown
  /** the intake form as typed (M07a) */
  intake?: { age_years?: number; age_months?: number; age_days?: number; sex?: 'M' | 'F' | 'Other' } | null
  labs?: Lab[] | null
  exam_recommendation: AIIntegration1Output | null
  doctor_approved_recommendation: boolean | null
  doctor_modified_recommendation: string | null
  systemic_examination_text: string | null
  differential?: Differential | null
  confidence?: Confidence | null
  missing_items?: MissingItem[] | null
  missing_round?: number | null
  doctor_decision?: DoctorDecision | null
}

export interface StartPipelineResponse {
  thread_id: string
  session_id: string
  patient_id: string
  task_id: string
  message: string
}

export interface PipelineStateResponse {
  thread_id: string
  status: 'running' | 'paused' | 'complete' | 'failed' | 'not_found'
  error?: string
  paused_at: string | null
  parked?: Parked
  /** started on the flow before M06: read-only */
  legacy?: boolean
  session: {
    id: string
    thread_id: string
    status: string
    current_stage: string | null
    paused_at: string | null
    created_at: string
    updated_at: string
    patient_id: string
  }
  values: PipelineValues
}

export const pipelineApi = {
  start: (chiefComplain: string, intake?: IntakePayload) =>
    api.post<StartPipelineResponse>('/pipeline/start', { chief_complain: chiefComplain, intake }).then(r => r.data),

  resume: (threadId: string, resumeType: string, payload: Record<string, unknown>) =>
    api.post(`/pipeline/resume/${threadId}`, { resume_type: resumeType, payload })
      .then(r => {
        useNoticeStore.getState().setNotice(null)
        return r.data
      })
      .catch(err => {
        if (err.response?.status === 409) useNoticeStore.getState().setNotice(MOVED_ON)
        throw err
      }),

  getState: (threadId: string) =>
    api.get<PipelineStateResponse>(`/pipeline/state/${threadId}`).then(r => r.data),
}
