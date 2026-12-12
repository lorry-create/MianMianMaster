import { apiRequest, apiUploadFile } from './client'
import type { QuestionDTO } from './questions'

// ================= Game =================

export interface GameLevelDTO {
  id: number
  name: string
  title: string
  description: string
  difficulty: string
  difficulty_label: string
  interviewer_role: string
  company_type: string
  interview_type: string
  question_count: number
  time_limit_minutes: number
  reward: string
  skills: string[]
  objectives: string[]
  unlock_after_level_id?: number | null
  icon: string
  background: string
  status: string
  progress: number
  attempts: number
  best_score: number
  total_time_seconds: number
  questions_answered: number
  questions_correct: number
  badge?: string | null
}

export interface GameOverviewDTO {
  completed_levels: number
  total_levels: number
  total_attempts: number
  total_questions_answered: number
  accuracy_rate: number
  total_time_minutes: number
  total_score: number
  levels: GameLevelDTO[]
}

export interface GameLevelDetailDTO extends GameLevelDTO {
  questions: QuestionDTO[]
}

export interface GameSubmitResultDTO {
  level_id: number
  score: number
  passed: boolean
  correct_count: number
  total_questions: number
  badge?: string | null
  unlocked_next_level_id?: number | null
  unlocked_achievements: string[]
  item_feedbacks: Array<{ question_id?: number; question_text: string; score: number; feedback: string }>
}

export interface AchievementDTO {
  id: number
  code: string
  name: string
  description: string
  icon: string
  points: number
  unlocked: boolean
  progress: number
  unlocked_at?: string | null
}

export interface LeaderboardEntryDTO {
  rank: number
  name: string
  score: number
  avatar: string
  completed_levels: number
  is_current_user: boolean
}

export const gameApi = {
  getOverview() {
    return apiRequest<GameOverviewDTO>('/api/v1/game/levels')
  },
  getLevelDetail(levelId: number) {
    return apiRequest<GameLevelDetailDTO>(`/api/v1/game/levels/${levelId}`)
  },
  submitLevel(
    levelId: number,
    payload: {
      total_time_seconds: number
      answers: Array<{ question_id?: number; question_text: string; answer: string; duration_seconds: number }>
    }
  ) {
    return apiRequest<GameSubmitResultDTO>(`/api/v1/game/levels/${levelId}/submit`, {
      method: 'POST',
      body: payload,
    })
  },
  getAchievements() {
    return apiRequest<AchievementDTO[]>('/api/v1/game/achievements')
  },
  getLeaderboard() {
    return apiRequest<LeaderboardEntryDTO[]>('/api/v1/game/leaderboard')
  },
}

// ================= Community =================

export interface PostCommentDTO {
  id: number
  post_id: number
  author_name: string
  content: string
  created_at?: string
}

export interface CommunityPostDTO {
  id: number
  author_name: string
  author_avatar: string
  post_type: string
  topic_id?: number | null
  content: string
  is_anonymous: boolean
  report_session_id?: number | null
  likes: number
  comments_count: number
  liked: boolean
  bookmarked: boolean
  created_at?: string
  comments: PostCommentDTO[]
}

export interface CommunityTopicDTO {
  id: number
  title: string
  description: string
  post_count: number
  participant_count: number
}

export interface WisdomCourseDTO {
  id: number
  title: string
  category: string
  level: string
  duration: string
  rating: number
  students: number
  description: string
  modules: string[]
  completed_modules: number[]
  progress: number
}

export const communityApi = {
  listPosts(params?: { post_type?: string; topic_id?: number }) {
    return apiRequest<CommunityPostDTO[]>('/api/v1/community/posts', { params })
  },
  createPost(payload: {
    post_type: string
    content: string
    is_anonymous?: boolean
    topic_id?: number
    report_session_id?: number
  }) {
    return apiRequest<CommunityPostDTO>('/api/v1/community/posts', { method: 'POST', body: payload })
  },
  toggleLike(postId: number) {
    return apiRequest<{ post_id: number; liked: boolean; likes: number }>(
      `/api/v1/community/posts/${postId}/like`,
      { method: 'POST' }
    )
  },
  toggleBookmark(postId: number) {
    return apiRequest<{ post_id: number; bookmarked: boolean }>(
      `/api/v1/community/posts/${postId}/bookmark`,
      { method: 'POST' }
    )
  },
  addComment(postId: number, content: string) {
    return apiRequest<PostCommentDTO>(`/api/v1/community/posts/${postId}/comments`, {
      method: 'POST',
      body: { content },
    })
  },
  listTopics() {
    return apiRequest<CommunityTopicDTO[]>('/api/v1/community/topics')
  },
  listFollowing() {
    return apiRequest<string[]>('/api/v1/community/following')
  },
  toggleFollow(target_name: string) {
    return apiRequest<{ target_name: string; followed: boolean }>('/api/v1/community/follow', {
      method: 'POST',
      body: { target_name },
    })
  },
  listCourses(category?: string) {
    return apiRequest<WisdomCourseDTO[]>('/api/v1/community/courses', {
      params: category ? { category } : undefined,
    })
  },
  updateCourseProgress(courseId: number, completed_modules: number[]) {
    return apiRequest<WisdomCourseDTO>(`/api/v1/community/courses/${courseId}/progress`, {
      method: 'PUT',
      body: { completed_modules },
    })
  },
}

// ================= Resumes =================

export interface ResumeDTO {
  id: number
  filename: string
  file_size: number
  extracted_text?: string
  summary: string
  overall_score: number
  diagnosis_result: {
    overallScore?: number
    summary?: string
    bestRole?: string
    strengths?: Array<{ name: string; score: number }>
    weaknesses?: Array<{ name: string; score: number }>
    suggestions?: string[]
    matchRate?: Record<string, number>
  }
  created_at?: string
}

export const resumesApi = {
  upload(file: File) {
    return apiUploadFile<ResumeDTO>('/api/v1/resumes/upload', file)
  },
  diagnose(payload: {
    resume_id?: number
    name?: string
    major?: string
    school?: string
    skills?: string[]
    experience?: string
    projects?: string
    target_position?: string
  }) {
    return apiRequest<ResumeDTO>('/api/v1/resumes/diagnose', { method: 'POST', body: payload })
  },
  list() {
    return apiRequest<ResumeDTO[]>('/api/v1/resumes')
  },
}

// ================= Jobs =================

export interface JobPostingDTO {
  id: number
  title: string
  company: string
  matchRate: number
  salary: string
  location: string
  experience: string
  education: string
  jobType: string
  logo: string
  tags: string[]
  description: string
  responsibilities: string[]
  requirements: string[]
  benefits: string[]
  companyInfo: string
  publishDate: string
  deadline: string
  isFavorite: boolean
  isApplied: boolean
}

export const jobsApi = {
  list(params?: { keyword?: string; location?: string }) {
    return apiRequest<JobPostingDTO[]>('/api/v1/jobs', { params })
  },
  toggleFavorite(jobId: number) {
    return apiRequest<{ job_id: number; isFavorite: boolean }>(`/api/v1/jobs/${jobId}/favorite`, {
      method: 'POST',
    })
  },
  apply(jobId: number, payload?: { resume_id?: number; note?: string }) {
    return apiRequest<{ id: number; job_id: number; status: string }>(`/api/v1/jobs/${jobId}/apply`, {
      method: 'POST',
      body: payload || {},
    })
  },
  listApplications() {
    return apiRequest<Array<{ id: number; job_id: number; job_title: string; company: string; status: string; created_at?: string }>>(
      '/api/v1/jobs/applications'
    )
  },
}

// ================= Practice & Profile Summary & Bank Favorites =================

export interface BankPracticeDTO {
  id: number
  title: string
  description: string
  category: string
  questionCount: number
  estimatedTime: string
  passRate: number
  questions: QuestionDTO[]
}

export interface PracticeSubmitResultDTO {
  attempt_id: number
  total_questions: number
  correct_count: number
  score: number
  wrong_recorded: number
  details: Array<{
    question_id: number
    content: string
    score: number
    passed: boolean
    feedback: string
    standard_answer: string
  }>
}

export interface ProfileAbilitySummaryDTO {
  total_interviews: number
  average_score: number
  certifications_count: number
  radar_indicators: Array<{ name: string; max: number }>
  current_scores: number[]
  required_scores: number[]
  gap_skills: Array<{ name: string; gap: number; level: string }>
  strengths: Array<{ name: string; score: number }>
  favorite_bank_ids: number[]
}

export const extendedLearningApi = {
  getBankPractice(bankId: number) {
    return apiRequest<BankPracticeDTO>(`/api/v1/practice/bank/${bankId}`)
  },
  submitPractice(payload: {
    bank_id?: number
    path_name?: string
    answers: Array<{ question_id: number; answer: string }>
  }) {
    return apiRequest<PracticeSubmitResultDTO>('/api/v1/practice/submit', {
      method: 'POST',
      body: payload,
    })
  },
  listFavoriteBanks() {
    return apiRequest<number[]>('/api/v1/question-banks/favorites')
  },
  toggleFavoriteBank(bankId: number) {
    return apiRequest<{ bank_id: number; favorited: boolean }>(
      `/api/v1/question-banks/${bankId}/favorite`,
      { method: 'POST' }
    )
  },
  interactKnowledgeResource(resourceId: number, action: 'like' | 'bookmark') {
    return apiRequest<{ resource_id: number; action: string; active: boolean; likes: number }>(
      `/api/v1/knowledge/resources/${resourceId}/interact`,
      { method: 'POST', body: { action } }
    )
  },
  getProfileAbilitySummary() {
    return apiRequest<ProfileAbilitySummaryDTO>('/api/v1/profile/ability-summary')
  },
}
