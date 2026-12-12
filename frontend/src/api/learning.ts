import { apiRequest } from './client'
import type { QuestionDTO } from './questions'
import type { AssessmentQuestion, AssessmentResult } from '../utils/assessment'

export interface UserQuestionRecordDTO {
  id: number
  user_id: number
  question_id: number
  record_type: 'wrong' | 'favorite'
  status: string
  user_answer: string
  mistake_count: number
  last_practiced_at?: string
  created_at?: string
  question?: QuestionDTO | null
}

export interface KnowledgeCategoryDTO {
  id: number
  name: string
  icon: string
  color: string
  description: string
  resource_count: number
  topics: Array<{
    id: number
    category_id: number
    name: string
    description: string
    is_hot: boolean
    resource_count: number
  }>
}

export interface KnowledgeResourceDTO {
  id: number
  category_id: number
  topic_id?: number | null
  title: string
  resource_type: string
  level: string
  duration: string
  instructor: string
  rating: number
  summary: string
  content: string
  cover_url: string
  tags: string[]
  views: number
  likes: number
}

export interface BackendAssessmentResultDTO extends AssessmentResult {
  id: number
  user_id: number
  assessment_type: string
  learningPlan?: {
    title: string
    duration: string
    focusAreas: string[]
    weeklyPlan: string[]
    resources: string[]
  }
  created_at?: string
}

export interface LearningPathDTO {
  id: number
  title: string
  job_category: string
  level: string
  description: string
  estimated_hours: number
  tags: string[]
  progress: number
  steps: Array<{
    id: number
    path_id: number
    step_order: number
    title: string
    description: string
    resource_type: string
    duration: string
    completed: boolean
    progress: number
  }>
}

export const learningApi = {
  // Wrong Book & Favorites
  upsertQuestionRecord(payload: {
    question_id: number
    record_type: 'wrong' | 'favorite'
    user_answer?: string
    status?: string
  }) {
    return apiRequest<UserQuestionRecordDTO>('/api/v1/user-question-records', {
      method: 'POST',
      body: payload,
    })
  },

  listQuestionRecords(type?: 'wrong' | 'favorite') {
    return apiRequest<UserQuestionRecordDTO[]>('/api/v1/user-question-records', {
      params: type ? { type } : undefined,
    })
  },

  updateQuestionRecord(id: number, payload: { status?: string; user_answer?: string }) {
    return apiRequest<UserQuestionRecordDTO>(`/api/v1/user-question-records/${id}`, {
      method: 'PATCH',
      body: payload,
    })
  },

  deleteQuestionRecord(id: number) {
    return apiRequest<{ deleted: boolean; id: number }>(`/api/v1/user-question-records/${id}`, {
      method: 'DELETE',
    })
  },

  // Knowledge Base
  listKnowledgeCategories() {
    return apiRequest<KnowledgeCategoryDTO[]>('/api/v1/knowledge/categories')
  },

  listKnowledgeResources(params?: { category_id?: number; topic_id?: number; keyword?: string }) {
    return apiRequest<KnowledgeResourceDTO[]>('/api/v1/knowledge/resources', { params })
  },

  // Assessments
  listAssessmentQuestions(type?: string) {
    return apiRequest<AssessmentQuestion[]>('/api/v1/assessments/questions', {
      params: type ? { type } : undefined,
    })
  },

  submitAssessment(assessment_type: string, answers: unknown[]) {
    return apiRequest<BackendAssessmentResultDTO>('/api/v1/assessments/submit', {
      method: 'POST',
      body: { assessment_type, answers },
    })
  },

  listAssessmentResults(type?: string) {
    return apiRequest<BackendAssessmentResultDTO[]>('/api/v1/assessments/results', {
      params: type ? { type } : undefined,
    })
  },

  // Learning Paths
  listLearningPaths(job?: string) {
    return apiRequest<LearningPathDTO[]>('/api/v1/learning-paths', {
      params: job ? { job } : undefined,
    })
  },

  updatePathStep(pathId: number, stepId: number, completed: boolean, progress?: number) {
    return apiRequest<LearningPathDTO['steps'][number]>(
      `/api/v1/learning-paths/${pathId}/steps/${stepId}`,
      {
        method: 'PUT',
        body: { completed, progress },
      }
    )
  },
}
