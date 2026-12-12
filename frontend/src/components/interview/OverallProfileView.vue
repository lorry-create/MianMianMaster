<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick, computed } from 'vue'
import Chart from 'chart.js/auto'
import { Award, RefreshCw, Loader2, ArrowLeft, CheckCircle2, AlertCircle, Sparkles } from 'lucide-vue-next'
import { aiInterviewApi, type CandidateProfileDTO } from '../../api/aiInterview'
import { useAiInterviewStore } from '../../stores/aiInterview'

const store = useAiInterviewStore()
const loading = ref(false)
const generating = ref(false)
const profile = ref<CandidateProfileDTO | null>(null)
const generatedAt = ref<string | null>(null)
const notice = ref('')
const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

const dimensions = computed(() => {
  if (!profile.value) return []
  return [
    { label: '专业能力', data: profile.value.professional_competence },
    { label: '执行与结果', data: profile.value.execution_results },
    { label: '逻辑与解题', data: profile.value.logic_problem_solving },
    { label: '沟通表达力', data: profile.value.communication },
    { label: '成长潜力', data: profile.value.growth_potential },
    { label: '团队协作', data: profile.value.collaboration },
  ]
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
          label: '综合能力得分',
          data: dimensions.value.map((d) => d.data.score),
          backgroundColor: 'rgba(79, 70, 229, 0.18)',
          borderColor: '#4f46e5',
          pointBackgroundColor: '#4f46e5',
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { r: { min: 0, max: 10, ticks: { stepSize: 2, display: false } } },
      plugins: { legend: { display: false } },
    },
  })
}

async function loadProfile() {
  loading.value = true
  notice.value = ''
  try {
    const res = await aiInterviewApi.getOverallProfile()
    if (res.success && res.profile) {
      profile.value = res.profile
      generatedAt.value = res.generated_at || null
      await renderRadar()
    } else {
      notice.value = res.message || '尚未生成综合能力画像'
    }
  } catch (err) {
    notice.value = err instanceof Error ? err.message : '读取综合画像失败'
  } finally {
    loading.value = false
  }
}

async function handleGenerate() {
  generating.value = true
  notice.value = ''
  try {
    const res = await aiInterviewApi.generateOverallProfile(store.getRequestApiConfig())
    if (res.success && res.profile) {
      profile.value = res.profile
      generatedAt.value = new Date().toISOString()
      notice.value = res.warning || '综合能力画像已基于您最近 5 个面试系列更新！'
      await renderRadar()
    } else {
      notice.value = res.message || '暂时无法生成综合画像'
    }
  } catch (err) {
    notice.value = err instanceof Error ? err.message : '生成综合画像失败'
  } finally {
    generating.value = false
  }
}

onMounted(loadProfile)
onUnmounted(() => chart?.destroy())
</script>

<template>
  <div class="bg-white rounded-3xl border border-neutral-border shadow-sm p-6 sm:p-8 space-y-6">
    <!-- Header -->
    <div class="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-neutral-border">
      <div class="flex items-center gap-3">
        <button
          @click="store.showOverallProfile = false"
          class="p-2 rounded-xl bg-neutral-bg hover:bg-neutral-border/50 text-neutral-body"
          title="返回面试界面"
        >
          <ArrowLeft :size="18" />
        </button>
        <div>
          <h2 class="text-lg font-black text-neutral-title flex items-center gap-2">
            <Award :size="20" class="text-indigo-600" />
            跨场次综合能力画像
          </h2>
          <p class="text-xs text-neutral-helper">
            基于您最近 5 次面试系列的最终轮次，采用时间衰减加权算法聚合生成
          </p>
        </div>
      </div>

      <button
        @click="handleGenerate"
        :disabled="generating"
        class="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-bold shadow-sm hover:bg-indigo-700 disabled:opacity-50 flex items-center gap-2"
      >
        <Loader2 v-if="generating" :size="14" class="animate-spin" />
        <RefreshCw v-else :size="14" />
        {{ generating ? '正在加权分析...' : profile ? '重新聚合生成' : '立即生成综合画像' }}
      </button>
    </div>

    <div v-if="notice" class="p-3.5 rounded-2xl bg-indigo-50 border border-indigo-200 text-xs text-indigo-800 font-medium">
      {{ notice }}
    </div>

    <div v-if="loading" class="py-16 flex flex-col items-center gap-3 text-neutral-helper">
      <Loader2 :size="28" class="animate-spin text-primary" />
      <p class="text-xs">加载综合能力画像中...</p>
    </div>

    <div v-else-if="!profile" class="py-16 text-center space-y-4">
      <Sparkles :size="40" class="mx-auto text-indigo-300" />
      <p class="text-sm font-bold text-neutral-title">尚未生成跨场次综合能力画像</p>
      <p class="text-xs text-neutral-helper max-w-md mx-auto">
        完成至少 1 场 AI 模拟面试后，点击右上角「立即生成综合画像」，系统将为您绘制长期能力成长曲线与技能标签图谱。
      </p>
    </div>

    <div v-else class="space-y-6">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        <div class="lg:col-span-5 h-72 bg-neutral-bg/50 rounded-2xl p-4 border border-neutral-border">
          <canvas ref="canvasRef"></canvas>
        </div>
        <div class="lg:col-span-7 space-y-4">
          <div class="text-xs text-neutral-helper" v-if="generatedAt">
            最近更新：{{ new Date(generatedAt).toLocaleString('zh-CN') }}
          </div>
          <p class="text-sm text-neutral-body leading-relaxed p-4 rounded-2xl bg-neutral-bg/60 border border-neutral-border">
            {{ profile.overall_assessment }}
          </p>
          <div v-if="profile.skill_tags?.length" class="flex flex-wrap gap-2">
            <span
              v-for="tag in profile.skill_tags"
              :key="tag"
              class="px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-bold"
            >
              {{ tag }}
            </span>
          </div>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div class="p-4 rounded-2xl bg-emerald-50/50 border border-emerald-200/70">
          <h4 class="text-xs font-bold text-emerald-700 mb-2 flex items-center gap-1.5">
            <CheckCircle2 :size="15" /> 长期稳定优势
          </h4>
          <ul class="space-y-1.5 text-xs text-neutral-body">
            <li v-for="(s, i) in profile.key_strengths" :key="i">• {{ s }}</li>
          </ul>
        </div>
        <div class="p-4 rounded-2xl bg-amber-50/50 border border-amber-200/70">
          <h4 class="text-xs font-bold text-amber-700 mb-2 flex items-center gap-1.5">
            <AlertCircle :size="15" /> 重点突破方向
          </h4>
          <ul class="space-y-1.5 text-xs text-neutral-body">
            <li v-for="(w, i) in profile.key_weaknesses" :key="i">• {{ w }}</li>
          </ul>
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        <div
          v-for="d in dimensions"
          :key="d.label"
          class="p-4 rounded-2xl border border-neutral-border bg-white space-y-2"
        >
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-neutral-title">{{ d.label }}</span>
            <span class="text-sm font-black text-indigo-600">{{ d.data.score.toFixed(1) }}</span>
          </div>
          <div class="h-1.5 bg-neutral-bg rounded-full overflow-hidden">
            <div class="h-full bg-indigo-600 rounded-full" :style="{ width: `${d.data.score * 10}%` }"></div>
          </div>
          <p class="text-[11px] text-neutral-helper leading-relaxed">{{ d.data.evidence }}</p>
        </div>
      </div>
    </div>
  </div>
</template>
