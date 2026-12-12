import { apiRequest, apiDownloadText } from './client'
import type { InterviewAnswerDTO } from './interviews'

export interface ReportDimensionDTO {
  id?: number
  name: string
  score: number
  comment: string
}

export interface ReportSummaryDTO {
  id: number
  session_id: number
  user_id: number
  job_title: string
  mode: string
  overall_score: number
  technical_score: number
  behavioral_score: number
  communication_score: number
  problem_solving_score: number
  percentile: number
  ranking: string
  summary: string
  strengths: string[]
  weaknesses: string[]
  suggestions: string[]
  dimensions: ReportDimensionDTO[]
  created_at?: string
}

export interface ReportDetailDTO extends ReportSummaryDTO {
  candidate_name: string
  interview_time?: string | null
  duration_seconds: number
  answers: InterviewAnswerDTO[]
}

export interface PaginatedReportsDTO {
  items: ReportSummaryDTO[]
  total: number
  page: number
  size: number
}

export const reportsApi = {
  list(params?: { job?: string; page?: number; size?: number }) {
    return apiRequest<PaginatedReportsDTO>('/api/v1/reports', { params })
  },

  getBySessionId(sessionId: number) {
    return apiRequest<ReportDetailDTO>(`/api/v1/reports/${sessionId}`)
  },

  exportMarkdown(sessionId: number) {
    return apiDownloadText(`/api/v1/reports/${sessionId}/export`, `interview-report-${sessionId}.md`)
  },
}
