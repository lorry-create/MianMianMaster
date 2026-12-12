<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Mic, MicOff, PhoneOff, Loader2, Disc } from 'lucide-vue-next'
import { useAiInterviewStore } from '../../stores/aiInterview'
import { aiVoiceApi } from '../../api/aiInterview'
import { useVoiceChat, type VoiceVADStatus } from '../../composables/useVoiceChat'
import { saveAudioLocally } from '../../composables/useAudioStorage'

const emit = defineEmits<{ (e: 'ended'): void }>()

const store = useAiInterviewStore()
const status = ref<'initializing' | VoiceVADStatus>('initializing')
const isMuted = ref(false)
const activeSessionId = ref<number | null>(store.currentSession?.id ?? null)

let waitingForPlayback = false
let endPending = false
let abortController: AbortController | null = null

const statusLabels: Record<string, string> = {
  initializing: '正在连接 AI 语音面试官...',
  listening: '面试官正在聆听，请直接开口作答',
  speaking: '检测到您正在发言...',
  processing: '面试官正在思考并合成语音...',
  idle: 'AI 面试官正在播报...',
}

const latestSubtitle = computed(() => {
  const hist = store.voiceHistory
  for (let i = hist.length - 1; i >= 0; i--) {
    const item = hist[i]
    if (item && item.role === 'assistant' && item.content) {
      return item.content
    }
  }
  return '准备好开始全真语音模拟面试了吗？'
})

const progressPct = computed(() => {
  const cur = store.interviewProgress?.current || 1
  const total = store.interviewProgress?.total || store.maxQuestions || 5
  return Math.min(100, Math.round((cur / total) * 100))
})

const { startRecording, stopRecording, playPcmData, resetPcmState, setStreamEnded } = useVoiceChat({
  onAudioInput: handleUserAudio,
  isMuted: () => isMuted.value,
  isProcessing: () => status.value === 'processing',
  onVADStatusChange: (vad) => {
    if (endPending) return
    if (status.value === 'initializing' && vad !== 'listening' && vad !== 'idle') return
    status.value = vad
  },
  onPlaybackComplete: () => {
    if (waitingForPlayback) {
      waitingForPlayback = false
      startRecording().catch((err) => {
        store.apiError = err instanceof Error ? err.message : '无法访问麦克风'
      })
      status.value = 'listening'
    }
    if (endPending) {
      handleHangUp()
    }
  },
})

function blobToBase64(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onloadend = () => {
      const res = String(reader.result || '')
      resolve(res.split(',')[1] || '')
    }
    reader.onerror = reject
    reader.readAsDataURL(blob)
  })
}

async function consumeVoiceStream(resp: Response, onTextChunk: (t: string) => void) {
  const reader = resp.body?.getReader()
  if (!reader) throw new Error('无法读取语音流')
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    while (true) {
      const sep = buffer.indexOf('\n\n')
      if (sep === -1) break
      const block = buffer.slice(0, sep)
      buffer = buffer.slice(sep + 2)

      for (const line of block.split('\n')) {
        if (!line.startsWith('data: ')) continue
        try {
          const data = JSON.parse(line.slice(6))
          if (data.type === 'text') {
            onTextChunk(data.content || '')
          } else if (data.type === 'audio' && data.content) {
            playPcmData(data.content)
            status.value = 'idle'
          } else if (data.type === 'progress') {
            store.interviewProgress = {
              current: data.current,
              total: store.interviewProgress?.total || store.maxQuestions,
            }
          } else if (data.type === 'complete') {
            endPending = true
            setTimeout(() => {
              if (endPending) handleHangUp()
            }, 12000)
          } else if (data.type === 'done') {
            setStreamEnded()
          } else if (data.type === 'error') {
            store.apiError = data.message || '语音响应异常'
            status.value = 'listening'
          }
        } catch {
          // ignore malformed chunk
        }
      }
    }
  }
}

async function sendGreeting(sessionId: number, greetingText: string) {
  status.value = 'processing'
  resetPcmState()
  let fullText = ''
  store.voiceHistory = [...store.voiceHistory, { role: 'assistant', content: '', created_at: new Date().toISOString() }]

  abortController = new AbortController()
  const resp = await aiVoiceApi.streamVoiceChat(
    {
      session_id: sessionId,
      history: [],
      message: greetingText,
      is_greeting: true,
      api_config: store.getRequestApiConfig(),
    },
    abortController.signal
  )
  if (!resp.ok) throw new Error('开场白语音合成失败')

  await consumeVoiceStream(resp, (chunk) => {
    fullText += chunk
    const copy = [...store.voiceHistory]
    const last = copy[copy.length - 1]
    if (last) {
      copy[copy.length - 1] = { ...last, content: fullText }
      store.voiceHistory = copy
    }
  })
}

async function handleUserAudio(audioBlob: Blob, transcript?: string) {
  if (isMuted.value || !activeSessionId.value) return
  status.value = 'processing'
  resetPcmState()

  try {
    let audioId: string | null = null
    try {
      audioId = await saveAudioLocally(activeSessionId.value, audioBlob)
    } catch {
      // IndexedDB optional
    }
    const audioBase64 = await blobToBase64(audioBlob)
    const prevHistory = store.voiceHistory.map((m) => ({ role: m.role, content: m.content }))

    store.voiceHistory = [
      ...store.voiceHistory,
      { role: 'user', content: transcript || '[语音回答]', audio_url: audioId, created_at: new Date().toISOString() },
      { role: 'assistant', content: '', created_at: new Date().toISOString() },
    ]

    abortController?.abort()
    abortController = new AbortController()
    const resp = await aiVoiceApi.streamVoiceChat(
      {
        session_id: activeSessionId.value,
        history: prevHistory,
        audio: audioBase64,
        message: transcript || null,
        audio_id: audioId,
        api_config: store.getRequestApiConfig(),
      },
      abortController.signal
    )
    if (!resp.ok) throw new Error('语音发送失败')

    let fullText = ''
    await consumeVoiceStream(resp, (chunk) => {
      fullText += chunk
      const copy = [...store.voiceHistory]
      const last = copy[copy.length - 1]
      if (last) {
        copy[copy.length - 1] = { ...last, content: fullText }
        store.voiceHistory = copy
      }
    })
  } catch (err) {
    if ((err as Error).name !== 'AbortError') {
      store.apiError = err instanceof Error ? err.message : '语音对话出错，请重试'
      status.value = 'listening'
    }
  }
}

async function handleHangUp() {
  stopRecording()
  abortController?.abort()
  if (activeSessionId.value) {
    try {
      await store.fetchSessions()
      await store.selectSession(activeSessionId.value)
    } catch {
      // ignore
    }
  }
  store.isVoiceMode = false
  emit('ended')
}

onMounted(async () => {
  try {
    const res = await aiVoiceApi.startVoice({
      session_id: store.currentSession?.id,
      resume_id: store.resume?.id ?? null,
      resume_filename: store.resume?.filename ?? null,
      resume_context: store.resume?.content || '',
      job_title: store.jobTitle,
      job_description: store.jobDescription,
      company_info: store.companyInfo,
      interviewer_personality: store.interviewerPersonality,
      max_questions: store.maxQuestions,
      api_config: store.getRequestApiConfig(),
    })

    activeSessionId.value = res.session_id
    store.saveActiveSessionId(res.session_id)
    store.voiceSystemPrompt = res.system_prompt
    store.interviewProgress = { current: res.question_count + 1, total: res.max_questions }
    await store.fetchSessions()

    if (res.history && res.history.length > 0) {
      store.voiceHistory = res.history
      await startRecording()
      status.value = 'listening'
    } else if (res.greeting_text) {
      waitingForPlayback = true
      await sendGreeting(res.session_id, res.greeting_text)
    } else {
      await startRecording()
      status.value = 'listening'
    }
  } catch (err) {
    store.apiError = err instanceof Error ? err.message : '无法启动语音面试，请检查语音模型配置与麦克风权限'
    handleHangUp()
  }
})

onUnmounted(() => {
  stopRecording()
  abortController?.abort()
})
</script>

<template>
  <div class="bg-gradient-to-br from-slate-50 via-white to-indigo-50/40 rounded-3xl border border-neutral-border shadow-sm min-h-[600px] h-[calc(100vh-12rem)] flex flex-col justify-between p-6 sm:p-8 relative overflow-hidden">
    <!-- Top Status & Progress -->
    <div class="flex items-center justify-between gap-4 relative z-10">
      <div>
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-neutral-border shadow-sm text-[11px] font-bold text-neutral-helper mb-1">
          <span
            class="w-2 h-2 rounded-full"
            :class="
              status === 'listening'
                ? 'bg-emerald-500 animate-pulse'
                : status === 'speaking'
                  ? 'bg-blue-500 animate-ping'
                  : 'bg-amber-500 animate-pulse'
            "
          ></span>
          LIVE VOICE INTERVIEW
        </div>
        <h2 class="text-xl font-black text-neutral-title">AI 全真语音面试官</h2>
      </div>

      <div class="bg-white/90 border border-neutral-border px-4 py-2.5 rounded-2xl shadow-sm min-w-[140px]">
        <div class="flex justify-between text-[11px] font-bold mb-1.5">
          <span class="text-neutral-helper">面试进度</span>
          <span class="text-primary">
            {{ store.interviewProgress?.current || 1 }} / {{ store.interviewProgress?.total || store.maxQuestions }}
          </span>
        </div>
        <div class="h-1.5 bg-neutral-bg rounded-full overflow-hidden">
          <div class="h-full bg-gradient-to-r from-primary to-fuchsia-500 transition-all duration-500" :style="{ width: `${progressPct}%` }"></div>
        </div>
      </div>
    </div>

    <!-- Center Animated Voice Orb & Subtitle -->
    <div class="flex-1 flex flex-col items-center justify-center text-center gap-8 relative z-10 py-6">
      <div class="relative w-48 h-48 flex items-center justify-center">
        <div
          v-if="status === 'listening' || status === 'speaking'"
          class="absolute inset-[-14%] rounded-full border-2 border-primary/25 animate-ping"
        ></div>
        <div
          class="w-40 h-40 rounded-full flex items-center justify-center transition-all duration-500 border-4 border-white shadow-xl"
          :class="
            status === 'speaking'
              ? 'bg-gradient-to-br from-blue-500 to-indigo-600 scale-110'
              : status === 'processing'
                ? 'bg-gradient-to-br from-amber-400 to-orange-500'
                : status === 'listening'
                  ? 'bg-gradient-to-br from-emerald-400 to-teal-500'
                  : 'bg-gradient-to-br from-indigo-500 to-fuchsia-500'
          "
        >
          <Loader2 v-if="status === 'initializing' || status === 'processing'" :size="44" class="text-white animate-spin" />
          <Mic v-else :size="44" class="text-white" />
        </div>
      </div>

      <div class="space-y-4 max-w-2xl px-4">
        <div class="inline-block px-4 py-1.5 rounded-full bg-white border border-neutral-border shadow-sm text-xs font-bold text-neutral-body">
          {{ isMuted ? '当前已静音' : statusLabels[status] || statusLabels.idle }}
        </div>
        <p class="text-lg sm:text-xl font-bold text-neutral-title leading-relaxed min-h-[64px]">
          {{ latestSubtitle }}
        </p>
      </div>
    </div>

    <!-- Bottom Controls -->
    <div class="flex justify-center relative z-10">
      <div class="bg-white/95 backdrop-blur border border-neutral-border px-8 py-4 rounded-full shadow-lg flex items-center gap-10">
        <button @click="isMuted = !isMuted" class="flex flex-col items-center gap-1.5 text-xs font-bold">
          <div
            class="w-12 h-12 rounded-full flex items-center justify-center border transition-all"
            :class="isMuted ? 'bg-rose-50 border-rose-200 text-rose-500' : 'bg-neutral-bg border-neutral-border text-neutral-title'"
          >
            <MicOff v-if="isMuted" :size="20" />
            <Mic v-else :size="20" />
          </div>
          <span :class="isMuted ? 'text-rose-500' : 'text-neutral-helper'">{{ isMuted ? '取消静音' : '静音' }}</span>
        </button>

        <button @click="handleHangUp" class="flex flex-col items-center gap-1.5 text-xs font-bold -mt-3">
          <div class="w-16 h-16 rounded-full bg-rose-500 hover:bg-rose-600 text-white flex items-center justify-center shadow-lg border-4 border-white transition-transform hover:scale-105">
            <PhoneOff :size="26" />
          </div>
          <span class="text-neutral-title">结束通话</span>
        </button>

        <div class="flex flex-col items-center gap-1.5 text-xs font-bold text-neutral-helper">
          <div class="w-12 h-12 rounded-full bg-neutral-bg border border-neutral-border flex items-center justify-center relative">
            <Disc :size="20" :class="status !== 'initializing' ? 'animate-spin' : ''" />
            <span class="w-2 h-2 rounded-full bg-rose-500 absolute top-2 right-2 animate-pulse"></span>
          </div>
          <span>本地录制</span>
        </div>
      </div>
    </div>
  </div>
</template>
