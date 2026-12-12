import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  interviewsApi,
  reportsApi,
  type InterviewSessionDTO,
  type InterviewAnswerDTO,
  type StartInterviewPayload,
  type SubmitAnswerPayload,
  type ReportSummaryDTO,
  type ReportDetailDTO,
} from '../api'

export const useInterviewStore = defineStore('interview', () => {
  const sessions = ref<InterviewSessionDTO[]>([])
  const currentSession = ref<InterviewSessionDTO | null>(null)
  const latestReportSummary = ref<ReportSummaryDTO | null>(null)
  const currentReportDetail = ref<ReportDetailDTO | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const activeSessions = computed(() =>
    sessions.value.filter(
      (session) => session.status === 'in_progress' || session.status === 'scheduled'
    )
  )

  const completedSessions = computed(() =>
    sessions.value.filter((session) => session.status === 'completed')
  )

  async function fetchSessions(status?: string) {
    loading.value = true
    error.value = null
    try {
      const res = await interviewsApi.listSessions({ status, page: 1, size: 50 })
      sessions.value = res.items
      return res.items
    } catch (err) {
      error.value = err instanceof Error ? err.message : '获取面试记录失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function startInterview(payload: StartInterviewPayload) {
    loading.value = true
    error.value = null
    try {
      const session = await interviewsApi.createSession(payload)
      currentSession.value = session
      latestReportSummary.value = null
      sessions.value = [session, ...sessions.value.filter((s) => s.id !== session.id)]
      return session
    } catch (err) {
      error.value = err instanceof Error ? err.message : '创建面试会话失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function answerQuestion(sessionId: number, payload: SubmitAnswerPayload): Promise<InterviewAnswerDTO> {
    loading.value = true
    error.value = null
    try {
      const ans = await interviewsApi.submitAnswer(sessionId, payload)
      if (currentSession.value && currentSession.value.id === sessionId) {
        currentSession.value.answers = [...(currentSession.value.answers || []), ans]
      }
      return ans
    } catch (err) {
      error.value = err instanceof Error ? err.message : '提交回答失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function completeInterview(sessionId: number): Promise<ReportSummaryDTO> {
    loading.value = true
    error.value = null
    try {
      const report = await interviewsApi.completeSession(sessionId)
      latestReportSummary.value = report
      if (currentSession.value && currentSession.value.id === sessionId) {
        currentSession.value.status = 'completed'
        currentSession.value.score = report.overall_score
        currentSession.value.has_report = true
      }
      return report
    } catch (err) {
      error.value = err instanceof Error ? err.message : '生成面试报告失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchReportDetail(sessionId: number): Promise<ReportDetailDTO> {
    loading.value = true
    error.value = null
    try {
      const detail = await reportsApi.getBySessionId(sessionId)
      currentReportDetail.value = detail
      return detail
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载面试报告失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  function getSessionById(id: number) {
    return sessions.value.find((session) => session.id === id)
  }

  return {
    sessions,
    currentSession,
    latestReportSummary,
    currentReportDetail,
    loading,
    error,
    activeSessions,
    completedSessions,
    fetchSessions,
    startInterview,
    answerQuestion,
    completeInterview,
    fetchReportDetail,
    getSessionById,
  }
})
