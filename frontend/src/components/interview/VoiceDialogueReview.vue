<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { Mic, Award, Brain, Plus, Loader2, Volume2, Square, FileBarChart, Bot, User as UserIcon } from 'lucide-vue-next'
import { useAiInterviewStore } from '../../stores/aiInterview'
import { aiVoiceApi } from '../../api/aiInterview'
import { getAudioUrl } from '../../composables/useAudioStorage'
import { renderMarkdown } from '../../utils/markdown'
import SessionProfileModal from './SessionProfileModal.vue'

const store = useAiInterviewStore()
const router = useRouter()

const showProfileModal = ref(false)
const isGeneratingSummary = ref(false)
const isStartingNext = ref(false)
const nextRoundCount = ref(5)
const playingAudioId = ref<string | null>(null)
let audioEl: HTMLAudioElement | null = null

const isCompleted = computed(() => store.currentSession?.status === 'completed')
const roundIndex = computed(() => store.currentSession?.round_index || 1)
const hasSummary = computed(() => store.messages.some((m) => m.content.includes('【面试总结】')))

async function playClip(audioId?: string | null) {
  if (!audioId) return
  if (playingAudioId.value === audioId && audioEl) {
    audioEl.pause()
    playingAudioId.value = null
    return
  }
  const url = await getAudioUrl(audioId)
  if (!url) {
    store.apiError = '本地浏览器未找到该条录音缓存'
    return
  }
  audioEl?.pause()
  audioEl = new Audio(url)
  playingAudioId.value = audioId
  audioEl.onended = () => {
    playingAudioId.value = null
    URL.revokeObjectURL(url)
  }
  await audioEl.play()
}

async function handleGenerateSummary() {
  if (!store.currentSession || isGeneratingSummary.value) return
  isGeneratingSummary.value = true
  try {
    const resp = await aiVoiceApi.streamVoiceSummary(store.currentSession.id, store.getRequestApiConfig())
    if (!resp.ok) throw new Error('生成语音面试总结失败')
    const reader = resp.body?.getReader()
    if (reader) {
      while (true) {
        const { done } = await reader.read()
        if (done) break
      }
    }
    await store.selectSession(store.currentSession.id)
  } catch (err) {
    store.apiError = err instanceof Error ? err.message : '生成总结失败'
  } finally {
    isGeneratingSummary.value = false
  }
}

async function handleNextRound() {
  if (isStartingNext.value) return
  isStartingNext.value = true
  try {
    await store.startNextRound(nextRoundCount.value)
  } finally {
    isStartingNext.value = false
  }
}

function goFullReport() {
  if (!store.currentSession) return
  router.push({ path: '/report', query: { sessionId: String(store.currentSession.id) } })
}
</script>

<template>
  <div class="bg-white rounded-3xl border border-neutral-border shadow-sm p-6 sm:p-8 space-y-6">
    <!-- Header -->
    <div class="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-neutral-border">
      <div>
        <h2 class="text-lg font-black text-neutral-title flex items-center gap-2">
          <span class="w-2.5 h-2.5 rounded-full bg-fuchsia-500"></span>
          语音面试对话回顾 · {{ store.currentSession?.title }}
        </h2>
        <p class="text-xs text-neutral-helper mt-0.5">共 {{ store.messages.length }} 条对话记录</p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5">
        <button
          v-if="!isCompleted"
          @click="store.isVoiceMode = true"
          class="px-5 py-2.5 rounded-xl bg-fuchsia-600 text-white text-xs font-bold shadow-sm hover:bg-fuchsia-700 flex items-center gap-1.5"
        >
          <Mic :size="14" /> 继续语音面试
        </button>

        <template v-else>
          <button
            v-if="!hasSummary"
            @click="handleGenerateSummary"
            :disabled="isGeneratingSummary"
            class="px-4 py-2 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs font-bold flex items-center gap-1.5"
          >
            <Loader2 v-if="isGeneratingSummary" :size="14" class="animate-spin" />
            <Award v-else :size="14" />
            生成反馈总结与画像
          </button>
          <button
            @click="showProfileModal = true"
            class="px-4 py-2 rounded-xl bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-bold flex items-center gap-1.5"
          >
            <Brain :size="14" /> 查看 6 维画像
          </button>
          <button
            @click="goFullReport"
            class="px-4 py-2 rounded-xl bg-primary/10 text-primary text-xs font-bold flex items-center gap-1.5"
          >
            <FileBarChart :size="14" /> 完整报告
          </button>
          <div v-if="roundIndex < 3" class="flex items-center gap-1.5 bg-neutral-bg p-1 rounded-xl">
            <select v-model.number="nextRoundCount" class="text-xs font-bold bg-transparent px-2 focus:outline-none">
              <option v-for="n in [3, 4, 5, 6, 7, 8]" :key="n" :value="n">{{ n }} 题</option>
            </select>
            <button
              @click="handleNextRound"
              :disabled="isStartingNext"
              class="px-3 py-1.5 rounded-lg bg-primary text-white text-xs font-bold flex items-center gap-1"
            >
              <Loader2 v-if="isStartingNext" :size="12" class="animate-spin" />
              <Plus v-else :size="12" /> 开启第 {{ roundIndex + 1 }} 轮
            </button>
          </div>
        </template>
      </div>
    </div>

    <!-- Transcript list -->
    <div class="space-y-4 max-h-[540px] overflow-y-auto pr-1">
      <div
        v-for="(m, idx) in store.messages"
        :key="idx"
        class="flex gap-3"
        :class="m.role === 'user' ? 'flex-row-reverse' : 'flex-row'"
      >
        <div
          class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0"
          :class="m.role === 'user' ? 'bg-fuchsia-600 text-white' : 'bg-neutral-bg text-primary'"
        >
          <UserIcon v-if="m.role === 'user'" :size="15" />
          <Bot v-else :size="15" />
        </div>
        <div
          class="max-w-[80%] p-4 rounded-2xl text-sm leading-relaxed"
          :class="m.role === 'user' ? 'bg-fuchsia-50 text-neutral-title border border-fuchsia-100 whitespace-pre-wrap' : 'bg-neutral-bg/70 text-neutral-title'"
        >
          <div v-if="m.role === 'assistant'" class="md-bubble" v-html="renderMarkdown(m.content)"></div>
          <p v-else>{{ m.content }}</p>
          <button
            v-if="m.audio_url"
            @click="playClip(m.audio_url)"
            class="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white border border-fuchsia-200 text-fuchsia-700 text-xs font-semibold hover:bg-fuchsia-50"
          >
            <Square v-if="playingAudioId === m.audio_url" :size="12" />
            <Volume2 v-else :size="12" />
            {{ playingAudioId === m.audio_url ? '停止播放' : '回放我的录音' }}
          </button>
        </div>
      </div>
    </div>

    <SessionProfileModal
      :open="showProfileModal"
      :session-id="store.currentSession?.id ?? null"
      @close="showProfileModal = false"
    />
  </div>
</template>
