<script setup lang="ts">
import { ref, watch, onUnmounted, nextTick, computed } from 'vue'
import { useRouter } from 'vue-router'
import Chart from 'chart.js/auto'
import { X, Brain, RefreshCw, Loader2, CheckCircle2, AlertCircle, ExternalLink, Sparkles } from 'lucide-vue-next'
import { aiInterviewApi, type CandidateProfileDTO } from '../../api/aiInterview'

const props = defineProps<{ open: boolean; sessionId: number | null }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const router = useRouter()
const loading = ref(false)
const statusMsg = ref('')
const profile = ref<CandidateProfileDTO | null>(null)
const hasReport = ref(false)
const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null
let pollTimer: number | null = null

const dimensions = computed(() => {
  if (!profile.value) return []
  return [
    { key: 'professional_competence', label: '专业能力', data: profile.value.professional_competence },
    { key: 'execution_results', label: '执行与结果', data: profile.value.execution_results },
    { key: 'logic_problem_solving', label: '逻辑与解题', data: profile.value.logic_problem_solving },
    { key: 'communication', label: '沟通表达力', data: profile.value.communication },
    { key: 'growth_potential', label: '成长潜力', data: profile.value.growth_potential },
    { key: 'collaboration', label: '团队协作', data: profile.value.collaboration },
  ]
})

const recommendationBadge = computed(() => {
  const rec = profile.value?.recommendation
  if (rec === 'hire') return { text: '推荐录用', cls: 'bg-emerald-100 text-emerald-700' }
  if (rec === 'no_hire') return { text: '建议继续打磨', cls: 'bg-rose-100 text-rose-700' }
  return { text: '潜力待考察', cls: 'bg-amber-100 text-amber-700' }
})

async function renderRadar() {
  await nextTick()
  if (!canvasRef.value || !profile.value) return
  if (chart) chart.destroy()
  chart = new Chart(canvasRef.value, {
    type: 'radar',
    data: {
      labels: dimensions.value.map((d) => d.label),
      datasets: [
        {
          label: '本轮得分 (满分10)',
          data: dimensions.value.map((d) => d.data.score),
          backgroundColor: 'rgba(99, 102, 241, 0.18)',
          borderColor: '#6366f1',
          pointBackgroundColor: '#6366f1',
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: { min: 0, max: 10, ticks: { stepSize: 2, display: false } },
      },
      plugins: { legend: { display: false } },
    },
  })
}

async function fetchProfile() {
  if (!props.sessionId) return
  loading.value = true
  try {
    const res = await aiInterviewApi.getSessionProfile(props.sessionId)
    if (res.success && res.profile) {
      profile.value = res.profile
      hasReport.value = Boolean(res.has_report)
      statusMsg.value = ''
      stopPolling()
      await renderRadar()
    } else {
      profile.value = null
      statusMsg.value = res.message || '能力画像正在后台深度分析中，将自动刷新...'
      startPolling()
    }
  } catch (err) {
    statusMsg.value = err instanceof Error ? err.message : '加载能力画像失败'
  } finally {
    loading.value = false
  }
}

function startPolling() {
  if (pollTimer !== null) return
  pollTimer = window.setInterval(() => {
    if (props.open && !profile.value) fetchProfile()
  }, 4000)
}

function stopPolling() {
  if (pollTimer !== null) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function goFullReport() {
  if (!props.sessionId) return
  emit('close')
  router.push({ path: '/report', query: { sessionId: String(props.sessionId) } })
}

watch(
  () => [props.open, props.sessionId],
  ([open]) => {
    if (open) {
      fetchProfile()
    } else {
      stopPolling()
    }
  }
)

onUnmounted(() => {
  stopPolling()
  chart?.destroy()
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[100] bg-black/50 backdrop-blur-sm flex items-center justify-center p-4"
      @click.self="emit('close')"
    >
      <div class="bg-white rounded-3xl shadow-2xl border border-neutral-border w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden">
        <!-- Header -->
        <div class="px-6 py-4 border-b border-neutral-border flex items-center justify-between">
          <div class="flex items-center gap-2.5">
            <div class="w-9 h-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <Brain :size="20" />
            </div>
            <div>
              <h3 class="text-base font-bold text-neutral-title">本轮 6 维能力画像</h3>
              <p class="text-[11px] text-neutral-helper">由 Smart 大模型基于简历、岗位 JD 与完整问答记录深度评估</p>
            </div>
          </div>
          <div class="flex items-center gap-2">
            <button
              v-if="profile && hasReport"
              @click="goFullReport"
              class="px-3.5 py-2 rounded-xl bg-primary text-white text-xs font-bold flex items-center gap-1.5 hover:opacity-95"
            >
              <ExternalLink :size="14" /> 查看完整多维报告
            </button>
            <button @click="emit('close')" class="p-2 rounded-xl hover:bg-neutral-bg text-neutral-helper">
              <X :size="18" />
            </button>
          </div>
        </div>

        <!-- Body -->
        <div class="p-6 overflow-y-auto flex-1">
          <div v-if="loading && !profile" class="py-16 flex flex-col items-center justify-center gap-3 text-neutral-helper">
            <Loader2 :size="32" class="text-primary animate-spin" />
            <p class="text-sm font-medium">正在获取本轮能力画像...</p>
          </div>

          <div v-else-if="!profile" class="py-14 flex flex-col items-center justify-center gap-4 text-center">
            <Sparkles :size="36" class="text-indigo-400 animate-pulse" />
            <p class="text-sm font-semibold text-neutral-title">{{ statusMsg || '后台正在深度分析您的面试表现...' }}</p>
            <button
              @click="fetchProfile"
              class="px-4 py-2 rounded-xl border border-neutral-border text-xs font-bold text-primary hover:bg-primary/5 flex items-center gap-1.5"
            >
              <RefreshCw :size="14" /> 手动刷新
            </button>
          </div>

          <div v-else class="space-y-6">
            <!-- Top Overview: Radar + Summary -->
            <div class="grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
              <div class="md:col-span-5 h-64 bg-neutral-bg/50 rounded-2xl p-4 border border-neutral-border">
                <canvas ref="canvasRef"></canvas>
              </div>
              <div class="md:col-span-7 space-y-4">
                <div class="flex items-center justify-between flex-wrap gap-2">
                  <span class="px-3 py-1 rounded-full text-xs font-bold" :class="recommendationBadge.cls">
                    综合结论：{{ recommendationBadge.text }}
                  </span>
                  <span v-if="profile.confidence" class="text-xs text-neutral-helper">
                    评估置信度：{{ Math.round(profile.confidence * 100) }}%
                  </span>
                </div>
                <p class="text-sm text-neutral-body leading-relaxed bg-neutral-bg/60 p-4 rounded-2xl border border-neutral-border/70">
                  {{ profile.overall_assessment }}
                </p>
                <div v-if="profile.skill_tags?.length" class="flex flex-wrap gap-1.5">
                  <span
                    v-for="tag in profile.skill_tags"
                    :key="tag"
                    class="px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 text-xs font-semibold"
                  >
                    # {{ tag }}
                  </span>
                </div>
              </div>
            </div>

            <!-- Strengths & Weaknesses -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="p-4 rounded-2xl bg-emerald-50/50 border border-emerald-200/70">
                <h4 class="text-xs font-bold text-emerald-700 mb-2.5 flex items-center gap-1.5">
                  <CheckCircle2 :size="15" /> 核心亮点
                </h4>
                <ul class="space-y-1.5 text-xs text-neutral-body">
                  <li v-for="(s, idx) in profile.key_strengths" :key="idx">• {{ s }}</li>
                </ul>
              </div>
              <div class="p-4 rounded-2xl bg-amber-50/50 border border-amber-200/70">
                <h4 class="text-xs font-bold text-amber-700 mb-2.5 flex items-center gap-1.5">
                  <AlertCircle :size="15" /> 待提升项
                </h4>
                <ul class="space-y-1.5 text-xs text-neutral-body">
                  <li v-for="(w, idx) in profile.key_weaknesses" :key="idx">• {{ w }}</li>
                </ul>
              </div>
            </div>

            <!-- 6 Dimensions Detail -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div
                v-for="d in dimensions"
                :key="d.key"
                class="p-4 rounded-2xl bg-white border border-neutral-border space-y-2"
              >
                <div class="flex items-center justify-between">
                  <span class="text-xs font-bold text-neutral-title">{{ d.label }}</span>
                  <span class="text-sm font-black text-primary">{{ d.data.score.toFixed(1) }} / 10</span>
                </div>
                <div class="h-1.5 bg-neutral-bg rounded-full overflow-hidden">
                  <div class="h-full bg-primary rounded-full" :style="{ width: `${d.data.score * 10}%` }"></div>
                </div>
                <p class="text-[11px] text-neutral-helper leading-relaxed">{{ d.data.evidence }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>
