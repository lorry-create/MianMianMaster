<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import {
  Bot,
  User as UserIcon,
  Send,
  Square,
  Lightbulb,
  Mic,
  MicOff,
  Headphones,
  Brain,
  Plus,
  RotateCcw,
  Pencil,
  Check,
  X,
  Loader2,
  Camera,
  FileBarChart,
} from 'lucide-vue-next'
import { useAiInterviewStore } from '../../stores/aiInterview'
import { aiInterviewApi } from '../../api/aiInterview'
import { useSpeechToText } from '../../composables/useSpeechToText'
import { renderMarkdown } from '../../utils/markdown'
import CameraMonitorPanel from './CameraMonitorPanel.vue'
import SessionProfileModal from './SessionProfileModal.vue'

const store = useAiInterviewStore()
const router = useRouter()

const input = ref('')
const messagesBoxRef = ref<HTMLDivElement | null>(null)
const showCameraPanel = ref(true)
const showProfileModal = ref(false)
const hintContent = ref<string | null>(null)
const isLoadingHint = ref(false)
const nextRoundQuestions = ref(5)
const isCreatingNextRound = ref(false)

// Inline edit/rollback message
const editingIdx = ref<number | null>(null)
const editingText = ref('')

const { isListening, toggleListening } = useSpeechToText({
  onTranscript: (text) => {
    input.value = input.value ? `${input.value} ${text}` : text
  },
  onError: (msg) => {
    store.apiError = msg
  },
})

const isCompleted = computed(() => {
  const prog = store.interviewProgress
  return (
    store.currentSession?.status === 'completed' ||
    Boolean(prog && prog.total > 0 && prog.current >= prog.total)
  )
})

const progressPct = computed(() => {
  const prog = store.interviewProgress
  if (!prog || !prog.total) return 0
  return Math.min(100, Math.round((prog.current / prog.total) * 100))
})

const roundLabel = computed(() => {
  const r = store.currentSession?.round_index || 1
  if (r === 1) return '第 1 轮 · 基础与项目考察'
  if (r === 2) return '第 2 轮 · 简历深度追问'
  return '第 3 轮 · 综合素质与终面'
})

watch(
  () => store.messages.length,
  async () => {
    await nextTick()
    if (messagesBoxRef.value) {
      messagesBoxRef.value.scrollTop = messagesBoxRef.value.scrollHeight
    }
  }
)

watch(
  () => store.messages[store.messages.length - 1]?.content,
  async () => {
    await nextTick()
    if (messagesBoxRef.value) {
      messagesBoxRef.value.scrollTop = messagesBoxRef.value.scrollHeight
    }
  }
)

async function handleSend() {
  if (!input.value.trim() || store.isStreaming) return
  const text = input.value.trim()
  input.value = ''
  hintContent.value = null
  await store.sendMessage(text)
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}

async function handleGetHint() {
  if (!store.currentSession || isLoadingHint.value) return
  isLoadingHint.value = true
  try {
    const aiCount = store.messages.filter((m) => m.role === 'assistant').length
    const qIdx = Math.max(0, aiCount - 1)
    const res = await aiInterviewApi.getHint(store.currentSession.id, qIdx)
    hintContent.value = res.hint
  } catch (err) {
    store.apiError = err instanceof Error ? err.message : '获取回答提示失败'
  } finally {
    isLoadingHint.value = false
  }
}

function startEdit(idx: number, content: string) {
  editingIdx.value = idx
  editingText.value = content
}

async function confirmEdit(idx: number) {
  if (!editingText.value.trim() || store.isStreaming) return
  const newContent = editingText.value.trim()
  editingIdx.value = null
  await store.rollbackChat(idx)
  await store.sendMessage(newContent)
}

async function handleRegenerate(aiIndex: number) {
  if (store.isStreaming || store.isInitializing) return
  // Regenerate opening question (index 0)
  if (aiIndex === 0) {
    hintContent.value = null
    await store.regenerateOpening()
    return
  }
  const prevUserIdx = aiIndex - 1
  if (prevUserIdx < 0 || store.messages[prevUserIdx]?.role !== 'user') return
  const prevText = store.messages[prevUserIdx].content
  await store.rollbackChat(prevUserIdx)
  await store.sendMessage(prevText)
}

async function handleNextRound() {
  if (isCreatingNextRound.value) return
  isCreatingNextRound.value = true
  try {
    await store.startNextRound(nextRoundQuestions.value)
  } finally {
    isCreatingNextRound.value = false
  }
}

async function handleSwitchVoice() {
  try {
    await store.switchTextToVoice()
  } catch {
    // store.apiError handles display
  }
}

function goFullReport() {
  if (!store.currentSession) return
  router.push({ path: '/report', query: { sessionId: String(store.currentSession.id) } })
}
</script>

<template>
  <div class="flex flex-col xl:flex-row gap-4 h-[calc(100vh-12rem)] min-h-[600px]">
    <!-- Main Chat Card -->
    <div class="flex-1 bg-white border border-neutral-border rounded-3xl shadow-sm flex flex-col overflow-hidden min-w-0">
      <!-- Top Progress Header -->
      <div class="px-5 py-3.5 border-b border-neutral-border bg-white space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-2.5 min-w-0">
            <span
              class="w-2.5 h-2.5 rounded-full shrink-0"
              :class="isCompleted ? 'bg-emerald-500' : 'bg-primary animate-pulse'"
            ></span>
            <h3 class="font-bold text-sm text-neutral-title truncate">
              {{ store.currentSession?.title || 'AI 模拟面试' }}
            </h3>
            <span class="px-2 py-0.5 rounded-md bg-neutral-bg text-[11px] font-semibold text-neutral-helper shrink-0">
              {{ roundLabel }}
            </span>
          </div>

          <div class="flex items-center gap-2">
            <span v-if="store.interviewProgress" class="text-xs font-bold text-primary">
              第 {{ Math.min((store.interviewProgress.current || 0) + (isCompleted ? 0 : 1), store.interviewProgress.total) }} /
              {{ store.interviewProgress.total }} 题
            </span>
            <button
              v-if="!isCompleted && store.hasVoiceLlmReady"
              @click="handleSwitchVoice"
              class="px-2.5 py-1.5 rounded-xl bg-fuchsia-50 text-fuchsia-700 hover:bg-fuchsia-100 text-xs font-bold flex items-center gap-1"
            >
              <Headphones :size="13" /> 切换语音连线
            </button>
            <button
              @click="showCameraPanel = !showCameraPanel"
              class="p-1.5 rounded-xl border border-neutral-border text-neutral-helper hover:text-primary"
              :title="showCameraPanel ? '隐藏监控面板' : '展开监控面板'"
            >
              <Camera :size="15" />
            </button>
          </div>
        </div>

        <div class="h-1.5 w-full bg-neutral-bg rounded-full overflow-hidden">
          <div class="h-full bg-primary transition-all duration-500 rounded-full" :style="{ width: `${progressPct}%` }"></div>
        </div>
      </div>

      <!-- Messages List -->
      <div ref="messagesBoxRef" class="flex-1 overflow-y-auto px-5 py-5 space-y-5 bg-neutral-bg/25">
        <div v-if="store.isInitializing && store.messages.length === 0" class="py-20 flex flex-col items-center gap-3 text-neutral-helper">
          <Loader2 :size="32" class="text-primary animate-spin" />
          <p class="text-sm font-bold text-neutral-title">AI 面试官正在阅读您的简历并定制专属题单...</p>
          <p class="text-xs">通常需要 3~8 秒，请稍候</p>
        </div>

        <div
          v-for="(msg, idx) in store.messages"
          :key="idx"
          class="flex gap-3 group"
          :class="msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'"
        >
          <!-- Avatar -->
          <div
            class="w-9 h-9 rounded-2xl flex items-center justify-center shrink-0 shadow-sm"
            :class="msg.role === 'user' ? 'bg-primary text-white' : 'bg-white border border-neutral-border text-primary'"
          >
            <UserIcon v-if="msg.role === 'user'" :size="18" />
            <Bot v-else :size="18" />
          </div>

          <!-- Bubble -->
          <div class="max-w-[82%] space-y-1">
            <div
              class="px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-sm"
              :class="
                msg.role === 'user'
                  ? 'bg-primary text-white rounded-tr-sm whitespace-pre-wrap'
                  : 'bg-white border border-neutral-border text-neutral-title rounded-tl-sm'
              "
            >
              <template v-if="editingIdx === idx">
                <textarea
                  v-model="editingText"
                  rows="3"
                  class="w-full p-2 rounded-xl bg-white text-neutral-title text-sm focus:outline-none"
                ></textarea>
                <div class="flex justify-end gap-2 mt-2">
                  <button @click="editingIdx = null" class="px-2.5 py-1 rounded-lg bg-white/20 text-white text-xs flex items-center gap-1">
                    <X :size="12" /> 取消
                  </button>
                  <button @click="confirmEdit(idx)" class="px-2.5 py-1 rounded-lg bg-white text-primary font-bold text-xs flex items-center gap-1">
                    <Check :size="12" /> 保存并重新发送
                  </button>
                </div>
              </template>
              <div v-else-if="msg.role === 'assistant'" class="md-bubble" v-html="renderMarkdown(msg.content)"></div>
              <template v-else>{{ msg.content }}</template>
            </div>

            <!-- Action toolbar -->
            <div
              v-if="!store.isStreaming && !store.isInitializing && editingIdx !== idx"
              class="flex items-center gap-2 px-1 opacity-0 group-hover:opacity-100 transition-opacity"
              :class="msg.role === 'user' ? 'justify-end' : 'justify-start'"
            >
              <button
                v-if="msg.role === 'user'"
                @click="startEdit(idx, msg.content)"
                class="text-[11px] text-neutral-helper hover:text-primary flex items-center gap-1"
              >
                <Pencil :size="11" /> 编辑并回退重答
              </button>
              <button
                v-if="msg.role === 'assistant'"
                @click="handleRegenerate(idx)"
                class="text-[11px] text-neutral-helper hover:text-primary flex items-center gap-1"
              >
                <RotateCcw :size="11" /> {{ idx === 0 ? '重新生成开场白' : '重新生成' }}
              </button>
            </div>
          </div>
        </div>

        <div
          v-if="store.isStreaming && store.messages[store.messages.length - 1]?.role === 'user'"
          class="flex items-center gap-2 text-xs text-neutral-helper pl-12 animate-pulse"
        >
          <Bot :size="15" class="text-primary" />
          面试官正在思考回复...
        </div>
      </div>

      <!-- Hint Box -->
      <div v-if="hintContent" class="mx-5 mb-2 p-3.5 rounded-2xl bg-amber-50 border border-amber-200 flex items-start gap-3">
        <Lightbulb :size="18" class="text-amber-600 shrink-0 mt-0.5" />
        <div class="flex-1 text-xs text-amber-900 leading-relaxed">
          <p class="font-bold mb-0.5">AI 回答思路提示</p>
          <div class="md-bubble" v-html="renderMarkdown(hintContent)"></div>
        </div>
        <button @click="hintContent = null" class="text-amber-700 hover:bg-amber-100 p-1 rounded-lg">
          <X :size="14" />
        </button>
      </div>

      <!-- Completion Banner -->
      <div
        v-if="isCompleted"
        class="mx-5 mb-3 p-4 rounded-2xl bg-gradient-to-r from-indigo-50 to-sky-50 border border-indigo-200 flex flex-wrap items-center justify-between gap-4"
      >
        <div>
          <h4 class="text-sm font-black text-indigo-950">
            {{ (store.currentSession?.round_index || 1) >= 3 ? '🎉 恭喜完成全部 3 轮模拟面试！' : '✅ 本轮面试已圆满结束！' }}
          </h4>
          <p class="text-xs text-indigo-700 mt-0.5">
            AI 已自动生成 6 维能力画像并同步至多维报告中心，您也可以开启下一轮深度追问。
          </p>
        </div>
        <div class="flex flex-wrap items-center gap-2.5">
          <button
            @click="showProfileModal = true"
            class="px-3.5 py-2 rounded-xl bg-white border border-indigo-200 text-indigo-700 text-xs font-bold hover:bg-indigo-50 flex items-center gap-1.5"
          >
            <Brain :size="14" /> 本轮 6 维画像
          </button>
          <button
            @click="goFullReport"
            class="px-3.5 py-2 rounded-xl bg-white border border-primary/30 text-primary text-xs font-bold hover:bg-primary/5 flex items-center gap-1.5"
          >
            <FileBarChart :size="14" /> 查看完整报告
          </button>

          <div
            v-if="(store.currentSession?.round_index || 1) < 3"
            class="flex items-center gap-1.5 bg-white p-1 rounded-xl border border-indigo-200"
          >
            <select
              v-model.number="nextRoundQuestions"
              class="text-xs font-bold text-indigo-900 bg-transparent px-2 py-1 focus:outline-none"
            >
              <option v-for="n in [3, 4, 5, 6, 7, 8]" :key="n" :value="n">{{ n }} 道题</option>
            </select>
            <button
              @click="handleNextRound"
              :disabled="isCreatingNextRound"
              class="px-3 py-1.5 rounded-lg bg-primary text-white text-xs font-bold hover:opacity-95 flex items-center gap-1 disabled:opacity-50"
            >
              <Loader2 v-if="isCreatingNextRound" :size="13" class="animate-spin" />
              <Plus v-else :size="13" />
              开启第 {{ (store.currentSession?.round_index || 1) + 1 }} 轮
            </button>
          </div>
        </div>
      </div>

      <!-- Input Composer -->
      <div v-if="!isCompleted" class="p-4 border-t border-neutral-border bg-white">
        <div class="flex items-end gap-2.5 bg-neutral-bg rounded-2xl p-2.5 border border-neutral-border focus-within:border-primary/50 focus-within:bg-white transition-all">
          <div class="flex flex-col gap-1.5 shrink-0">
            <button
              type="button"
              @click="handleGetHint"
              :disabled="isLoadingHint || store.isStreaming"
              title="获取本题回答思路提示"
              class="p-2 rounded-xl bg-white border border-neutral-border text-amber-600 hover:bg-amber-50 disabled:opacity-40"
            >
              <Loader2 v-if="isLoadingHint" :size="16" class="animate-spin" />
              <Lightbulb v-else :size="16" />
            </button>
            <button
              type="button"
              @click="toggleListening"
              title="语音转文字输入"
              class="p-2 rounded-xl border transition-all"
              :class="
                isListening
                  ? 'bg-rose-500 border-rose-500 text-white animate-pulse'
                  : 'bg-white border-neutral-border text-neutral-helper hover:text-primary'
              "
            >
              <MicOff v-if="isListening" :size="16" />
              <Mic v-else :size="16" />
            </button>
          </div>

          <textarea
            v-model="input"
            @keydown="handleKeydown"
            rows="3"
            placeholder="输入你的回答（Enter 发送，Shift+Enter 换行，或点击左侧麦克风语音转文字）..."
            class="flex-1 bg-transparent text-sm text-neutral-title resize-none focus:outline-none py-1 px-1"
          ></textarea>

          <button
            v-if="store.isStreaming"
            type="button"
            @click="store.stopStreaming()"
            class="px-4 py-2.5 rounded-xl bg-rose-500 text-white text-xs font-bold flex items-center gap-1.5 shrink-0 hover:bg-rose-600"
          >
            <Square :size="14" /> 停止
          </button>
          <button
            v-else
            type="button"
            @click="handleSend"
            :disabled="!input.trim()"
            class="px-5 py-2.5 rounded-xl bg-primary text-white text-xs font-bold flex items-center gap-1.5 shrink-0 hover:opacity-95 disabled:opacity-40"
          >
            <Send :size="14" /> 发送
          </button>
        </div>
      </div>
    </div>

    <!-- Right Camera + Micro-Expression Monitor -->
    <CameraMonitorPanel v-if="showCameraPanel" :is-active="showCameraPanel" @toggle="showCameraPanel = !showCameraPanel" />

    <!-- Session 6D Profile Modal -->
    <SessionProfileModal
      :open="showProfileModal"
      :session-id="store.currentSession?.id ?? null"
      @close="showProfileModal = false"
    />
  </div>
</template>
