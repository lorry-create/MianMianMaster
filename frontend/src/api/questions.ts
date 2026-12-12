import { apiRequest } from './client'

export interface QuestionBankDTO {
  id: number
  name: string
  job_category: string
  description: string
  difficulty: string
  icon: string
  question_count: number
}

export interface QuestionDTO {
  id: number
  bank_id?: number | null
  content: string
  job_category: string
  sub_category: string
  question_type: 'technical' | 'behavioral' | 'pressure'
  difficulty: 'easy' | 'medium' | 'hard'
  standard_answer: string
  explanation: string
  tags: string[]
  likes: number
  views: number
  created_at?: string
}

export interface PaginatedQuestionsDTO {
  items: QuestionDTO[]
  total: number
  page: number
  size: number
  pages: number
}

export const questionsApi = {
  listBanks() {
    return apiRequest<QuestionBankDTO[]>('/api/v1/questions/banks')
  },

  list(params?: {
    job?: string
    difficulty?: string
    type?: string
    keyword?: string
    bank_id?: number
    page?: number
    size?: number
  }) {
    return apiRequest<PaginatedQuestionsDTO>('/api/v1/questions', { params })
  },

  random(params?: {
    job?: string
    difficulty?: string
    mode?: string
    count?: number
  }) {
    return apiRequest<QuestionDTO[]>('/api/v1/questions/random', { params })
  },

  getById(id: number) {
    return apiRequest<QuestionDTO>(`/api/v1/questions/${id}`)
  },

  like(id: number) {
    return apiRequest<QuestionDTO>(`/api/v1/questions/${id}/like`, { method: 'POST' })
  },
}
