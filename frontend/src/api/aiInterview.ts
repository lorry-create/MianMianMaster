import { apiRequest, getAccessToken } from './client'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

export interface LLMChannelConfig {
  api_key: string
  base_url: string
  model: string
}

export interface DualApiConfig {
  smart?: LLMChannelConfig | null
  fast?: LLMChannelConfig | null
  voice?: LLMChannelConfig | null
}

export interface ApiConfigStatusDTO {
  has_smart: boolean
  has_fast: boolean
  has_voice: boolean
  smart_model?: string | null
  fast_model?: string | null
  voice_model?: string | null
}

export interface InterviewMessageDTO {
  id?: number
  role: 'user' | 'assistant' | 'system'
  content: string
  question_index?: number
  audio_url?: string | null
  created_at?: string | null
}

export interface DimensionScoreDTO {
  score: number
  evidence: string
  trend?: string | null
}

export interface CandidateProfileDTO {
  professional_competence: DimensionScoreDTO
  execution_results: DimensionScoreDTO
  logic_problem_solving: DimensionScoreDTO
  communication: DimensionScoreDTO
  growth_potential: DimensionScoreDTO
  collaboration: DimensionScoreDTO
  skill_tags: string[]
  overall_assessment?: string | null
  key_strengths: string[]
  key_weaknesses: string[]
  recommendation?: 'hire' | 'maybe' | 'no_hire' | string | null
  confidence?: number | null
  last_updated?: string | null
}

export interface AISessionSummaryDTO {
  id: number
  title: string
  session_type: 'ai_text' | 'ai_voice' | string
  mode: string
  status: string
  pinned: boolean
  job_title: string
  company_info?: string | null
  interviewer_personality: 'pressure' | 'friendly' | 'guidance' | string
  question_count: number
  max_questions: number
  round_index: number
  round_type: string
  series_id?: string | null
  parent_session_id?: number | null
  score?: number | null
  has_profile: boolean
  has_report: boolean
  created_at?: string | null
  updated_at?: string | null
}

export interface AISessionDetailDTO extends AISessionSummaryDTO {
  resume_id?: number | null
  resume_filename?: string | null
  resume_content?: string | null
  job_description?: string | null
  interview_plan: Array<{
    id?: number
    topic?: string
    content?: string
    type?: string
    hint?: string
  }>
  candidate_profile?: CandidateProfileDTO | null
  messages: InterviewMessageDTO[]
}

export interface AIInterviewStartPayload {
  session_id?: number
  resume_id?: number | null
  resume_filename?: string | null
  resume_context?: string
  job_title?: string
  job_description?: string
  company_info?: string
  interviewer_personality?: 'pressure' | 'friendly' | 'guidance'
  max_questions?: number
  api_config?: DualApiConfig | null
}

export interface AIInterviewStartResponse {
  success: boolean
  session_id: number
  title: string
  max_questions: number
  round_index: number
  round_type: string
  first_question: string
}

export interface AIVoiceStartResponse {
  success: boolean
  session_id: number
  title: string
  system_prompt: string
  first_question: string
  greeting_text?: string | null
  history: InterviewMessageDTO[]
  round_index: number
  question_count: number
  max_questions: number
}

function authFetchStream(path: string, body: unknown, signal?: AbortSignal): Promise<Response> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  const token = getAccessToken()
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  return fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
    signal,
  })
}

export const aiInterviewApi = {
  getConfigStatus() {
    return apiRequest<ApiConfigStatusDTO>('/api/v1/ai-interview/config/status')
  },

  validateConfig(payload: LLMChannelConfig) {
    return apiRequest<{ success: boolean; message: string }>('/api/v1/ai-interview/config/validate', {
      method: 'POST',
      body: payload,
    })
  },

  listSessions(params?: { status?: string; session_type?: string; limit?: number }) {
    return apiRequest<AISessionSummaryDTO[]>('/api/v1/ai-interview/sessions', { params })
  },

  getSession(sessionId: number) {
    return apiRequest<AISessionDetailDTO>(`/api/v1/ai-interview/sessions/${sessionId}`)
  },

  updateSession(sessionId: number, payload: { title?: string; status?: string; pinned?: boolean }) {
    return apiRequest<AISessionSummaryDTO>(`/api/v1/ai-interview/sessions/${sessionId}`, {
      method: 'PATCH',
      body: payload,
    })
  },

  deleteSession(sessionId: number) {
    return apiRequest<{ success: boolean; message: string }>(`/api/v1/ai-interview/sessions/${sessionId}`, {
      method: 'DELETE',
    })
  },

  createNextRound(sessionId: number, maxQuestions = 5) {
    return apiRequest<AISessionDetailDTO>(`/api/v1/ai-interview/sessions/${sessionId}/next-round`, {
      method: 'POST',
      body: { max_questions: maxQuestions },
    })
  },

  startInterview(payload: AIInterviewStartPayload) {
    return apiRequest<AIInterviewStartResponse>('/api/v1/ai-interview/start', {
      method: 'POST',
      body: payload,
    })
  },

  streamChat(payload: { session_id: number; message: string; api_config?: DualApiConfig | null }, signal?: AbortSignal) {
    return authFetchStream('/api/v1/ai-interview/stream', payload, signal)
  },

  getHint(sessionId: number, questionIndex: number) {
    return apiRequest<{ success: boolean; generating: boolean; hint: string; topic: string; question: string }>(
      `/api/v1/ai-interview/hint/${sessionId}/${questionIndex}`
    )
  },

  rollback(sessionId: number, index: number) {
    return apiRequest<{ success: boolean; message: string }>('/api/v1/ai-interview/rollback', {
      method: 'POST',
      body: { session_id: sessionId, index },
    })
  },

  getSessionProfile(sessionId: number) {
    return apiRequest<{ success: boolean; message?: string; profile?: CandidateProfileDTO; has_report?: boolean }>(
      `/api/v1/ai-interview/profile/session/${sessionId}`
    )
  },

  generateOverallProfile(apiConfig?: DualApiConfig | null) {
    return apiRequest<{ success: boolean; message?: string; warning?: string; profile?: CandidateProfileDTO }>(
      '/api/v1/ai-interview/profile/overall/generate',
      {
        method: 'POST',
        body: { api_config: apiConfig || null },
      }
    )
  },

  getOverallProfile() {
    return apiRequest<{ success: boolean; message?: string; profile?: CandidateProfileDTO; generated_at?: string | null }>(
      '/api/v1/ai-interview/profile/overall'
    )
  },
}

export const aiVoiceApi = {
  startVoice(payload: AIInterviewStartPayload) {
    return apiRequest<AIVoiceStartResponse>('/api/v1/ai-voice/start', {
      method: 'POST',
      body: payload,
    })
  },

  streamVoiceChat(
    payload: {
      session_id: number
      history: Array<{ role: string; content: string }>
      audio?: string | null
      message?: string | null
      audio_id?: string | null
      is_greeting?: boolean
      api_config?: DualApiConfig | null
    },
    signal?: AbortSignal
  ) {
    return authFetchStream('/api/v1/ai-voice/chat', payload, signal)
  },

  cloneToVoice(sourceSessionId: number, maxQuestions?: number) {
    return apiRequest<{ success: boolean; new_session_id: number }>('/api/v1/ai-voice/clone', {
      method: 'POST',
      body: { source_session_id: sourceSessionId, max_questions: maxQuestions },
    })
  },

  streamVoiceSummary(sessionId: number, apiConfig?: DualApiConfig | null, signal?: AbortSignal) {
    return authFetchStream('/api/v1/ai-voice/summary', { session_id: sessionId, api_config: apiConfig || null }, signal)
  },
}
