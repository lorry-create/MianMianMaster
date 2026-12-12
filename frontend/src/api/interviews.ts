import { apiRequest } from './client'
import type { QuestionDTO } from './questions'
import type { ReportSummaryDTO } from './reports'

export interface StartInterviewPayload {
  mode: string
  difficulty: string
  language: string
  job_title: string
  company?: string
  count?: number
  config_id?: number
  strategy_id?: number
}

export interface SubmitAnswerPayload {
  question_id?: number
  question_text?: string
  answer: string
  duration_seconds: number
}

export interface InterviewAnswerDTO {
  id: number
  session_id: number
  question_id?: number | null
  question_text: string
  answer: string
  score: number
  feedback: string
  keywords_matched: string[]
  duration_seconds: number
  fluency_score?: number | null
  logic_score?: number | null
  created_at?: string
}

export interface InterviewSessionDTO {
  id: number
  candidate_id: number
  config_id?: number | null
  strategy_id?: number | null
  mode: string
  difficulty: string
  language: string
  job_title: string
  company: string
  status: string
  score?: number | null
  feedback?: string | null
  total_duration_seconds: number
  start_time?: string | null
  end_time?: string | null
  created_at?: string
  questions: QuestionDTO[]
  answers: InterviewAnswerDTO[]
  has_report: boolean
}

export interface PaginatedSessionsDTO {
  items: InterviewSessionDTO[]
  total: number
  page: number
  size: number
}

export const interviewsApi = {
  createSession(payload: StartInterviewPayload) {
    return apiRequest<InterviewSessionDTO>('/api/v1/interview-sessions', {
      method: 'POST',
      body: payload,
    })
  },

  submitAnswer(sessionId: number, payload: SubmitAnswerPayload) {
    return apiRequest<InterviewAnswerDTO>(`/api/v1/interview-sessions/${sessionId}/answers`, {
      method: 'POST',
      body: payload,
    })
  },

  completeSession(sessionId: number) {
    return apiRequest<ReportSummaryDTO>(`/api/v1/interview-sessions/${sessionId}/complete`, {
      method: 'POST',
    })
  },

  listSessions(params?: { status?: string; page?: number; size?: number }) {
    return apiRequest<PaginatedSessionsDTO>('/api/v1/interview-sessions', { params })
  },

  getSession(sessionId: number) {
    return apiRequest<InterviewSessionDTO>(`/api/v1/interview-sessions/${sessionId}`)
  },
}
