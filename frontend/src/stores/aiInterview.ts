import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  aiInterviewApi,
  aiVoiceApi,
  type AISessionDetailDTO,
  type AISessionSummaryDTO,
  type ApiConfigStatusDTO,
  type DualApiConfig,
  type InterviewMessageDTO,
} from '../api/aiInterview'
import { resumesApi, type ResumeDTO } from '../api/extended'

const API_CONFIG_STORAGE_KEY = 'mm_ai_interview_api_config_v1'
const ACTIVE_SESSION_STORAGE_KEY = 'mm_ai_active_session_id_v1'

function saveActiveSessionId(id: number | null) {
  try {
    if (id === null) {
      localStorage.removeItem(ACTIVE_SESSION_STORAGE_KEY)
    } else {
      localStorage.setItem(ACTIVE_SESSION_STORAGE_KEY, String(id))
    }
  } catch {
    // ignore storage errors
  }
}

function loadActiveSessionId(): number | null {
  try {
    const raw = localStorage.getItem(ACTIVE_SESSION_STORAGE_KEY)
    if (!raw) return null
    const parsed = Number(raw)
    return Number.isInteger(parsed) && parsed > 0 ? parsed : null
  } catch {
    return null
  }
}

export interface LocalResumeState {
  id?: number | null
  filename: string
  content: string
  summary?: string
  overallScore?: number
}

function loadStoredApiConfig(): DualApiConfig {
  try {
    const raw = localStorage.getItem(API_CONFIG_STORAGE_KEY)
    if (raw) {
      return JSON.parse(raw) as DualApiConfig
    }
  } catch {
    // ignore storage errors
  }
  return {
    smart: { api_key: '', base_url: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
    fast: { api_key: '', base_url: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
    voice: { api_key: '', base_url: 'https://dashscope.aliyuncs.com/compatible-mode/v1', model: 'qwen3-omni-flash-2025-12-01' },
  }
}

export const useAiInterviewStore = defineStore('aiInterview', () => {
  // ===== Model Configuration =====
  const userApiConfig = ref<DualApiConfig>(loadStoredApiConfig())
  const serverConfigStatus = ref<ApiConfigStatusDTO>({
    has_smart: false,
    has_fast: false,
    has_voice: false,
  })

  const hasTextLlmReady = computed(() => {
    const uSmart = Boolean(userApiConfig.value.smart?.api_key?.trim() && userApiConfig.value.smart?.model?.trim())
    const uFast = Boolean(userApiConfig.value.fast?.api_key?.trim() && userApiConfig.value.fast?.model?.trim())
    return uSmart || uFast || (serverConfigStatus.value.has_smart && serverConfigStatus.value.has_fast)
  })

  const hasVoiceLlmReady = computed(() => {
    const uVoice = Boolean(userApiConfig.value.voice?.api_key?.trim() && userApiConfig.value.voice?.model?.trim())
    return uVoice || serverConfigStatus.value.has_voice
  })

  function getRequestApiConfig(): DualApiConfig | null {
    const payload: DualApiConfig = {}
    if (userApiConfig.value.smart?.api_key?.trim()) {
      payload.smart = { ...userApiConfig.value.smart }
    }
    if (userApiConfig.value.fast?.api_key?.trim()) {
      payload.fast = { ...userApiConfig.value.fast }
    }
    if (userApiConfig.value.voice?.api_key?.trim()) {
      payload.voice = { ...userApiConfig.value.voice }
    }
    return Object.keys(payload).length > 0 ? payload : null
  }

  function saveUserApiConfig(cfg: DualApiConfig) {
    userApiConfig.value = {
      smart: cfg.smart ? { ...cfg.smart } : undefined,
      fast: cfg.fast ? { ...cfg.fast } : undefined,
      voice: cfg.voice ? { ...cfg.voice } : undefined,
    }
    try {
      localStorage.setItem(API_CONFIG_STORAGE_KEY, JSON.stringify(userApiConfig.value))
    } catch {
      // ignore
    }
  }

  async function fetchServerConfigStatus() {
    try {
      serverConfigStatus.value = await aiInterviewApi.getConfigStatus()
    } catch {
      // ignore if offline
    }
  }

  // ===== Setup State =====
  const resume = ref<LocalResumeState | null>(null)
  const existingResumes = ref<ResumeDTO[]>([])
  const jobTitle = ref('')
  const jobDescription = ref('')
  const companyInfo = ref('')
  const interviewerPersonality = ref<'pressure' | 'friendly' | 'guidance'>('friendly')
  const maxQuestions = ref(5)

  // ===== Active Session & Chat State =====
  const sessions = ref<AISessionSummaryDTO[]>([])
  const currentSession = ref<AISessionDetailDTO | null>(null)
  const messages = ref<InterviewMessageDTO[]>([])
  const interviewProgress = ref<{ current: number; total: number } | null>(null)
  const isLoading = ref(false)
  const isInitializing = ref(false)
  const isStreaming = ref(false)
  const apiError = ref<string | null>(null)
  const showOverallProfile = ref(false)

  // ===== Voice Interview State =====
  const isVoiceMode = ref(false)
  const voiceHistory = ref<InterviewMessageDTO[]>([])
  const voiceSystemPrompt = ref('')

  let abortController: AbortController | null = null

  async function fetchExistingResumes() {
    try {
      existingResumes.value = await resumesApi.list()
    } catch {
      existingResumes.value = []
    }
  }

  async function uploadResume(file: File) {
    isLoading.value = true
    apiError.value = null
    try {
      const res = await resumesApi.upload(file)
      resume.value = {
        id: res.id,
        filename: res.filename,
        content: res.extracted_text || res.summary || '',
        summary: res.summary,
        overallScore: res.overall_score,
      }
      await fetchExistingResumes()
      return resume.value
    } catch (err) {
      apiError.value = err instanceof Error ? err.message : '简历上传解析失败'
      throw err
    } finally {
      isLoading.value = false
    }
  }

  function selectExistingResume(r: ResumeDTO) {
    resume.value = {
      id: r.id,
      filename: r.filename,
      content: r.extracted_text || r.summary || '',
      summary: r.summary,
      overallScore: r.overall_score,
    }
  }

  async function fetchSessions() {
    try {
      sessions.value = await aiInterviewApi.listSessions({ limit: 50 })
    } catch (err) {
      console.error('加载 AI 面试历史失败:', err)
    }
  }

  async function selectSession(sessionId: number) {
    isLoading.value = true
    apiError.value = null
    try {
      const detail = await aiInterviewApi.getSession(sessionId)
      currentSession.value = detail
      messages.value = detail.messages || []
      maxQuestions.value = detail.max_questions || 5
      jobTitle.value = detail.job_title || ''
      jobDescription.value = detail.job_description || ''
      companyInfo.value = detail.company_info || ''
      interviewerPersonality.value = (detail.interviewer_personality as 'pressure' | 'friendly' | 'guidance') || 'friendly'
      if (detail.resume_filename || detail.resume_content) {
        resume.value = {
          id: detail.resume_id,
          filename: detail.resume_filename || '已关联简历',
          content: detail.resume_content || '',
        }
      }
      interviewProgress.value = {
        current: detail.question_count || 0,
        total: detail.max_questions || 5,
      }
      if (detail.session_type === 'ai_voice') {
        voiceHistory.value = detail.messages || []
      }
      saveActiveSessionId(detail.id)
      isVoiceMode.value = false
      showOverallProfile.value = false
      return detail
    } catch (err) {
      apiError.value = err instanceof Error ? err.message : '加载会话详情失败'
      throw err
    } finally {
      isLoading.value = false
    }
  }

  async function restoreLastSession() {
    if (currentSession.value || isVoiceMode.value) return
    const savedId = loadActiveSessionId()
    if (!savedId) return
    const exists = sessions.value.some((s) => s.id === savedId)
    if (!exists) {
      saveActiveSessionId(null)
      return
    }
    try {
      await selectSession(savedId)
    } catch {
      saveActiveSessionId(null)
    }
  }

  function createNewSession() {
    stopStreaming()
    saveActiveSessionId(null)
    currentSession.value = null
    messages.value = []
    interviewProgress.value = null
    isVoiceMode.value = false
    voiceHistory.value = []
    voiceSystemPrompt.value = ''
    showOverallProfile.value = false
  }

  async function deleteSession(sessionId: number) {
    await aiInterviewApi.deleteSession(sessionId)
    sessions.value = sessions.value.filter((s) => s.id !== sessionId)
    if (currentSession.value?.id === sessionId) {
      createNewSession()
    } else if (loadActiveSessionId() === sessionId) {
      saveActiveSessionId(null)
    }
  }

  async function renameSession(sessionId: number, title: string) {
    const updated = await aiInterviewApi.updateSession(sessionId, { title })
    sessions.value = sessions.value.map((s) => (s.id === sessionId ? updated : s))
    if (currentSession.value?.id === sessionId) {
      currentSession.value.title = updated.title
    }
  }

  async function togglePinSession(sessionId: number) {
    const target = sessions.value.find((s) => s.id === sessionId)
    if (!target) return
    const updated = await aiInterviewApi.updateSession(sessionId, { pinned: !target.pinned })
    sessions.value = sessions.value.map((s) => (s.id === sessionId ? updated : s))
    await fetchSessions()
  }

  async function startTextInterview(existingSessionId?: number) {
    if (!hasTextLlmReady.value) {
      apiError.value = '请先在「AI 模型设置」中配置大模型 API Key'
      throw new Error(apiError.value)
    }

    isLoading.value = true
    isInitializing.value = true
    apiError.value = null
    messages.value = []
    showOverallProfile.value = false
    isVoiceMode.value = false

    try {
      const res = await aiInterviewApi.startInterview({
        session_id: existingSessionId,
        resume_id: resume.value?.id ?? null,
        resume_filename: resume.value?.filename ?? null,
        resume_context: resume.value?.content || '',
        job_title: jobTitle.value,
        job_description: jobDescription.value,
        company_info: companyInfo.value,
        interviewer_personality: interviewerPersonality.value,
        max_questions: maxQuestions.value,
        api_config: getRequestApiConfig(),
      })

      await fetchSessions()
      const detail = await aiInterviewApi.getSession(res.session_id)
      currentSession.value = detail
      saveActiveSessionId(detail.id)
      messages.value =
        detail.messages && detail.messages.length > 0
          ? detail.messages
          : [{ role: 'assistant', content: res.first_question, created_at: new Date().toISOString() }]
      interviewProgress.value = { current: 0, total: res.max_questions }
      return detail
    } catch (err) {
      apiError.value = err instanceof Error ? err.message : '启动 AI 面试失败'
      throw err
    } finally {
      isLoading.value = false
      isInitializing.value = false
    }
  }

  async function regenerateOpening() {
    if (!currentSession.value || isStreaming.value || isInitializing.value) return
    const sessionId = currentSession.value.id
    await rollbackChat(0)
    await startTextInterview(sessionId)
  }

  async function sendMessage(content: string) {
    if (!currentSession.value || !content.trim() || isStreaming.value) return
    const trimmed = content.trim()
    const sessionId = currentSession.value.id

    messages.value = [
      ...messages.value,
      { role: 'user', content: trimmed, created_at: new Date().toISOString() },
    ]
    isStreaming.value = true
    apiError.value = null

    abortController = new AbortController()
    let aiAccumulated = ''

    try {
      const resp = await aiInterviewApi.streamChat(
        {
          session_id: sessionId,
          message: trimmed,
          api_config: getRequestApiConfig(),
        },
        abortController.signal
      )

      if (!resp.ok) {
        const errText = await resp.text()
        throw new Error(errText || `请求失败 (${resp.status})`)
      }

      const reader = resp.body?.getReader()
      if (!reader) throw new Error('浏览器不支持流式读取')

      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          try {
            const evt = JSON.parse(line.slice(6))
            if (evt.type === 'token' || evt.type === 'content') {
              aiAccumulated += evt.content || ''
              const copy = [...messages.value]
              const last = copy[copy.length - 1]
              if (last && last.role === 'assistant') {
                copy[copy.length - 1] = { ...last, content: aiAccumulated }
              } else {
                copy.push({ role: 'assistant', content: aiAccumulated, created_at: new Date().toISOString() })
              }
              messages.value = copy
            } else if (evt.type === 'state_update') {
              const st = JSON.parse(evt.content)
              if (typeof st.question_count === 'number') {
                const total = st.max_questions || maxQuestions.value
                interviewProgress.value = { current: st.question_count, total }
                if (currentSession.value) {
                  currentSession.value.question_count = st.question_count
                  if (st.question_count >= total) {
                    currentSession.value.status = 'completed'
                  }
                }
              }
            } else if (evt.type === 'error') {
              apiError.value = evt.content || 'AI 回复出现异常'
            }
          } catch {
            // ignore partial JSON
          }
        }
      }

      await fetchSessions()
      if (currentSession.value?.status === 'completed') {
        const fresh = await aiInterviewApi.getSession(sessionId)
        currentSession.value = fresh
        if (fresh.messages.length > 0) {
          messages.value = fresh.messages
        }
      }
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        apiError.value = err instanceof Error ? err.message : '发送消息失败'
      }
    } finally {
      isStreaming.value = false
      abortController = null
    }
  }

  function stopStreaming() {
    if (abortController) {
      abortController.abort()
      abortController = null
    }
    isStreaming.value = false
  }

  async function rollbackChat(index: number) {
    if (!currentSession.value) return
    await aiInterviewApi.rollback(currentSession.value.id, index)
    messages.value = messages.value.slice(0, index)
    currentSession.value.status = 'active'
    const userCount = messages.value.filter((m) => m.role === 'user').length
    currentSession.value.question_count = userCount
    interviewProgress.value = {
      current: userCount,
      total: currentSession.value.max_questions || maxQuestions.value,
    }
  }

  async function startNextRound(nextQuestionsCount: number) {
    if (!currentSession.value) return
    maxQuestions.value = nextQuestionsCount
    const isVoice = currentSession.value.session_type === 'ai_voice'
    const nextSess = await aiInterviewApi.createNextRound(currentSession.value.id, nextQuestionsCount)
    await fetchSessions()
    if (isVoice) {
      currentSession.value = nextSess
      voiceHistory.value = []
      isVoiceMode.value = true
    } else {
      await startTextInterview(nextSess.id)
    }
  }

  async function switchTextToVoice() {
    if (!currentSession.value) return
    if (!hasVoiceLlmReady.value) {
      apiError.value = '请先在「AI 模型设置」中配置语音大模型（如 qwen3-omni-flash）'
      throw new Error(apiError.value)
    }
    const res = await aiVoiceApi.cloneToVoice(currentSession.value.id, currentSession.value.max_questions)
    await fetchSessions()
    await selectSession(res.new_session_id)
    isVoiceMode.value = true
  }

  function enterNewVoiceInterview() {
    if (!hasVoiceLlmReady.value) {
      apiError.value = '请先在「AI 模型设置」中配置语音大模型'
      throw new Error(apiError.value)
    }
    currentSession.value = null
    voiceHistory.value = []
    voiceSystemPrompt.value = ''
    interviewProgress.value = { current: 1, total: maxQuestions.value }
    showOverallProfile.value = false
    isVoiceMode.value = true
  }

  return {
    userApiConfig,
    serverConfigStatus,
    hasTextLlmReady,
    hasVoiceLlmReady,
    getRequestApiConfig,
    saveUserApiConfig,
    fetchServerConfigStatus,

    resume,
    existingResumes,
    jobTitle,
    jobDescription,
    companyInfo,
    interviewerPersonality,
    maxQuestions,

    sessions,
    currentSession,
    messages,
    interviewProgress,
    isLoading,
    isInitializing,
    isStreaming,
    apiError,
    showOverallProfile,

    isVoiceMode,
    voiceHistory,
    voiceSystemPrompt,

    fetchExistingResumes,
    uploadResume,
    selectExistingResume,
    fetchSessions,
    selectSession,
    restoreLastSession,
    saveActiveSessionId,
    createNewSession,
    deleteSession,
    renameSession,
    togglePinSession,
    startTextInterview,
    regenerateOpening,
    sendMessage,
    stopStreaming,
    rollbackChat,
    startNextRound,
    switchTextToVoice,
    enterNewVoiceInterview,
  }
})
