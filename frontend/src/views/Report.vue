<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import {
  Download,
  Share2,
  ChevronLeft,
  Target,
  AlertCircle,
  CheckCircle2,
  BookmarkPlus,
} from 'lucide-vue-next'
import { useRouter, useRoute } from 'vue-router'
import Chart from 'chart.js/auto'
import { reportsApi, learningApi, type ReportDetailDTO } from '../api'
import { useUserStore } from '../stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const isLoading = ref(true)
const loadError = ref('')
const activeSessionId = ref<number | null>(null)
const isRealData = ref(false)
let radarChart: Chart | null = null

const reportData = ref({
  candidate: {
    name: userStore.user.name || '候选人',
    position: '高级前端开发工程师',
    interviewTime: '暂无记录',
    duration: '0分钟',
  },
  summary: '',
  scores: {
    technical: 85,
    behavioral: 78,
    communication: 92,
    problemSolving: 88,
    overall: 86,
  },
  skills: [
    { name: '专业技术', score: 85 },
    { name: '问题解决', score: 88 },
    { name: '项目深度', score: 82 },
    { name: '沟通表达', score: 90 },
    { name: '行为素养', score: 80 },
    { name: '团队协作', score: 84 },
  ],
  analysis: {
    strengths: [] as string[],
    weaknesses: [] as string[],
    suggestions: [] as string[],
  },
  questions: [] as Array<{
    id: number
    questionId?: number | null
    question: string
    userAnswer: string
    score: number
    evaluation: string
  }>,
  comparison: {
    percentile: 85,
    comparedTo: '目标岗位候选人',
    ranking: 'TOP 15%',
  },
})

const overallScoreColor = computed(() => {
  const score = reportData.value.scores.overall
  if (score >= 90) return 'text-auxiliary-green'
  if (score >= 80) return 'text-primary'
  if (score >= 70) return 'text-auxiliary-orange'
  return 'text-auxiliary-red'
})

function formatDuration(seconds: number): string {
  if (!seconds) return '1分钟内'
  const mins = Math.max(1, Math.round(seconds / 60))
  return `${mins}分钟`
}

function formatDateTime(iso?: string | null): string {
  if (!iso) return new Date().toLocaleString('zh-CN')
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('zh-CN', { hour12: false })
}

function applyBackendReport(detail: ReportDetailDTO) {
  activeSessionId.value = detail.session_id
  isRealData.value = true
  reportData.value = {
    candidate: {
      name: detail.candidate_name || userStore.user.name || userStore.user.username,
      position: detail.job_title,
      interviewTime: formatDateTime(detail.interview_time || detail.created_at),
      duration: formatDuration(detail.duration_seconds),
    },
    summary: detail.summary || '',
    scores: {
      technical: Math.round(detail.technical_score),
      behavioral: Math.round(detail.behavioral_score),
      communication: Math.round(detail.communication_score),
      problemSolving: Math.round(detail.problem_solving_score),
      overall: Math.round(detail.overall_score),
    },
    skills:
      detail.dimensions && detail.dimensions.length > 0
        ? detail.dimensions.map((d) => ({ name: d.name, score: Math.round(d.score) }))
        : [
            { name: '专业技术', score: Math.round(detail.technical_score) },
            { name: '行为能力', score: Math.round(detail.behavioral_score) },
            { name: '沟通表达', score: Math.round(detail.communication_score) },
            { name: '问题解决', score: Math.round(detail.problem_solving_score) },
          ],
    analysis: {
      strengths: detail.strengths || [],
      weaknesses: detail.weaknesses || [],
      suggestions: detail.suggestions || [],
    },
    questions: (detail.answers || []).map((a, idx) => ({
      id: idx + 1,
      questionId: a.question_id,
      question: a.question_text,
      userAnswer: a.answer,
      score: Math.round(a.score),
      evaluation: a.feedback,
    })),
    comparison: {
      percentile: detail.percentile,
      comparedTo: detail.job_title,
      ranking: detail.ranking,
    },
  }
}

const initCharts = () => {
  const skillsCanvas = document.getElementById('skillsRadarChart') as HTMLCanvasElement | null
  if (!skillsCanvas) return
  if (radarChart) {
    radarChart.destroy()
    radarChart = null
  }
  radarChart = new Chart(skillsCanvas, {
    type: 'radar',
    data: {
      labels: reportData.value.skills.map((skill) => skill.name),
      datasets: [
        {
          label: '技能评分',
          data: reportData.value.skills.map((skill) => skill.score),
          backgroundColor: 'rgba(24, 197, 199, 0.2)',
          borderColor: 'rgba(24, 197, 199, 1)',
          pointBackgroundColor: 'rgba(24, 197, 199, 1)',
          pointBorderColor: '#fff',
          pointHoverBackgroundColor: '#fff',
          pointHoverBorderColor: 'rgba(24, 197, 199, 1)',
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          angleLines: { display: true },
          suggestedMin: 0,
          suggestedMax: 100,
        },
      },
    },
  })
}

const loadReport = async () => {
  isLoading.value = true
  loadError.value = ''
  try {
    const querySessionId = Number(route.query.session_id)
    let targetSessionId = !Number.isNaN(querySessionId) && querySessionId > 0 ? querySessionId : null

    if (!targetSessionId) {
      const listRes = await reportsApi.list({ page: 1, size: 1 })
      if (listRes.items.length > 0 && listRes.items[0]) {
        targetSessionId = listRes.items[0].session_id
      }
    }

    if (targetSessionId) {
      const detail = await reportsApi.getBySessionId(targetSessionId)
      applyBackendReport(detail)
    } else {
      loadError.value = '您还没有完成过面试，先去“面试实战”完成一场模拟面试即可生成专属评估报告。'
    }
  } catch (err) {
    loadError.value = err instanceof Error ? err.message : '加载面试报告失败'
  } finally {
    isLoading.value = false
    await nextTick()
    if (isRealData.value) {
      initCharts()
    }
  }
}

const downloadReport = async () => {
  if (!activeSessionId.value) return
  try {
    await reportsApi.exportMarkdown(activeSessionId.value)
  } catch (err) {
    alert(err instanceof Error ? err.message : '报告导出失败')
  }
}

const shareReport = async () => {
  const url = window.location.href
  try {
    await navigator.clipboard.writeText(url)
    alert('报告链接已复制到剪贴板')
  } catch {
    alert(`报告链接：${url}`)
  }
}

const addQuestionToWrongBook = async (q: { questionId?: number | null; userAnswer: string }) => {
  if (!q.questionId) {
    alert('该自定义题目暂不支持加入错题本')
    return
  }
  try {
    await learningApi.upsertQuestionRecord({
      question_id: q.questionId,
      record_type: 'wrong',
      user_answer: q.userAnswer,
    })
    alert('已加入错题本，可在个人中心复习！')
  } catch (err) {
    alert(err instanceof Error ? err.message : '加入错题本失败')
  }
}

const backToInterview = () => router.push('/interview')
const backToHome = () => router.push('/')

onMounted(() => {
  loadReport()
})

onUnmounted(() => {
  if (radarChart) {
    radarChart.destroy()
  }
})
</script>

<template>
  <div class="flex flex-col gap-6 max-w-7xl mx-auto min-h-[80vh]">
    <!-- Header -->
    <div class="flex items-center justify-between">
      <button @click="backToInterview" class="flex items-center gap-2 text-neutral-title font-bold hover:text-primary transition-colors">
        <ChevronLeft :size="24" />
        返回面试实战
      </button>
      <h1 class="text-3xl font-black text-neutral-title">面试报告</h1>
      <div class="w-40"></div>
    </div>

    <!-- Loading -->
    <div v-if="isLoading" class="bg-white rounded-[32px] p-16 shadow-sm border border-neutral-border text-center space-y-4">
      <div class="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto"></div>
      <p class="text-sm font-bold text-neutral-helper">正在从后端加载您的多维面试评估报告...</p>
    </div>

    <!-- Empty / Error -->
    <div v-else-if="loadError" class="bg-white rounded-[32px] p-14 shadow-sm border border-neutral-border text-center space-y-6">
      <AlertCircle :size="48" class="text-auxiliary-orange mx-auto" />
      <p class="text-neutral-title font-bold text-lg">{{ loadError }}</p>
      <div class="flex justify-center gap-4">
        <button @click="backToInterview" class="px-8 py-3 gradient-primary text-white font-bold rounded-2xl shadow-lg">
          去参加模拟面试
        </button>
        <button @click="router.push('/profile')" class="px-8 py-3 bg-neutral-bg text-neutral-title font-bold rounded-2xl">
          查看个人中心
        </button>
      </div>
    </div>

    <!-- Real Report Content -->
    <template v-else>
      <!-- Report Header -->
      <div class="bg-white rounded-[32px] p-8 shadow-sm border border-neutral-border">
        <div class="flex flex-wrap items-center justify-between gap-6">
          <div class="space-y-2">
            <h2 class="text-2xl font-bold text-neutral-title">{{ reportData.candidate.name }}</h2>
            <p class="text-neutral-helper">
              {{ reportData.candidate.position }} | {{ reportData.candidate.interviewTime }} | 耗时 {{ reportData.candidate.duration }}
            </p>
            <p v-if="reportData.summary" class="text-sm text-neutral-body max-w-3xl leading-relaxed pt-1">
              {{ reportData.summary }}
            </p>
          </div>
          <div class="flex gap-4">
            <button @click="downloadReport" class="flex items-center gap-2 px-6 py-3 bg-neutral-bg text-neutral-title font-bold rounded-xl hover:bg-neutral-border/50 transition-all">
              <Download :size="18" />
              导出 Markdown 报告
            </button>
            <button @click="shareReport" class="flex items-center gap-2 px-6 py-3 gradient-primary text-white font-bold rounded-xl hover:shadow-lg hover:shadow-primary/20 transition-all">
              <Share2 :size="18" />
              分享报告
            </button>
          </div>
        </div>
      </div>

      <!-- Overall Score -->
      <div class="bg-white rounded-[32px] p-8 shadow-sm border border-neutral-border">
        <h3 class="text-xl font-bold text-neutral-title mb-6">综合评估</h3>
        <div class="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div class="text-center p-6 bg-neutral-bg rounded-2xl">
            <p class="text-sm text-neutral-helper mb-2">综合评分</p>
            <p :class="['text-4xl font-black', overallScoreColor]">{{ reportData.scores.overall }}</p>
            <p class="text-sm text-neutral-helper mt-2">{{ reportData.comparison.ranking }}</p>
          </div>
          <div class="text-center p-6 bg-neutral-bg rounded-2xl">
            <p class="text-sm text-neutral-helper mb-2">技术能力</p>
            <p class="text-4xl font-black text-primary">{{ reportData.scores.technical }}</p>
            <p class="text-sm text-neutral-helper mt-2">专业知识</p>
          </div>
          <div class="text-center p-6 bg-neutral-bg rounded-2xl">
            <p class="text-sm text-neutral-helper mb-2">行为能力</p>
            <p class="text-4xl font-black text-auxiliary-orange">{{ reportData.scores.behavioral }}</p>
            <p class="text-sm text-neutral-helper mt-2">软技能</p>
          </div>
          <div class="text-center p-6 bg-neutral-bg rounded-2xl">
            <p class="text-sm text-neutral-helper mb-2">沟通能力</p>
            <p class="text-4xl font-black text-auxiliary-green">{{ reportData.scores.communication }}</p>
            <p class="text-sm text-neutral-helper mt-2">表达能力</p>
          </div>
        </div>
      </div>

      <!-- Skills Radar Chart -->
      <div class="bg-white rounded-[32px] p-8 shadow-sm border border-neutral-border">
        <h3 class="text-xl font-bold text-neutral-title mb-6">技能雷达图</h3>
        <div class="h-80">
          <canvas id="skillsRadarChart"></canvas>
        </div>
      </div>

      <!-- Analysis -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div class="bg-white rounded-[32px] p-6 shadow-sm border border-neutral-border">
          <div class="flex items-center gap-2 mb-4">
            <div class="w-8 h-8 rounded-full bg-auxiliary-green/10 flex items-center justify-center text-auxiliary-green">
              <CheckCircle2 :size="18" />
            </div>
            <h3 class="font-bold text-neutral-title">优势</h3>
          </div>
          <ul class="space-y-3">
            <li v-for="(strength, index) in reportData.analysis.strengths" :key="index" class="flex items-start gap-2">
              <div class="mt-1.5 w-1.5 h-1.5 rounded-full bg-auxiliary-green flex-shrink-0"></div>
              <p class="text-sm text-neutral-body">{{ strength }}</p>
            </li>
          </ul>
        </div>

        <div class="bg-white rounded-[32px] p-6 shadow-sm border border-neutral-border">
          <div class="flex items-center gap-2 mb-4">
            <div class="w-8 h-8 rounded-full bg-auxiliary-red/10 flex items-center justify-center text-auxiliary-red">
              <AlertCircle :size="18" />
            </div>
            <h3 class="font-bold text-neutral-title">不足</h3>
          </div>
          <ul class="space-y-3">
            <li v-for="(weakness, index) in reportData.analysis.weaknesses" :key="index" class="flex items-start gap-2">
              <div class="mt-1.5 w-1.5 h-1.5 rounded-full bg-auxiliary-red flex-shrink-0"></div>
              <p class="text-sm text-neutral-body">{{ weakness }}</p>
            </li>
          </ul>
        </div>

        <div class="bg-white rounded-[32px] p-6 shadow-sm border border-neutral-border">
          <div class="flex items-center gap-2 mb-4">
            <div class="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center text-primary">
              <Target :size="18" />
            </div>
            <h3 class="font-bold text-neutral-title">改进建议</h3>
          </div>
          <ul class="space-y-3">
            <li v-for="(suggestion, index) in reportData.analysis.suggestions" :key="index" class="flex items-start gap-2">
              <div class="mt-1.5 w-1.5 h-1.5 rounded-full bg-primary flex-shrink-0"></div>
              <p class="text-sm text-neutral-body">{{ suggestion }}</p>
            </li>
          </ul>
        </div>
      </div>

      <!-- Question Analysis -->
      <div class="bg-white rounded-[32px] p-8 shadow-sm border border-neutral-border">
        <h3 class="text-xl font-bold text-neutral-title mb-6">逐题作答分析</h3>
        <div v-if="reportData.questions.length === 0" class="text-sm text-neutral-helper text-center py-6">
          本次面试未记录逐题明细。
        </div>
        <div v-else class="space-y-6">
          <div v-for="question in reportData.questions" :key="question.id" class="p-6 bg-neutral-bg rounded-2xl space-y-3">
            <div class="flex justify-between items-start gap-4">
              <h4 class="font-bold text-neutral-title">问题 {{ question.id }}: {{ question.question }}</h4>
              <div class="flex items-center gap-2 flex-shrink-0">
                <div
                  class="px-3 py-1 rounded-full text-xs font-bold"
                  :class="question.score >= 85 ? 'bg-auxiliary-green/10 text-auxiliary-green' : question.score >= 70 ? 'bg-auxiliary-orange/10 text-auxiliary-orange' : 'bg-auxiliary-red/10 text-auxiliary-red'"
                >
                  {{ question.score }}分
                </div>
                <button
                  v-if="question.questionId"
                  @click="addQuestionToWrongBook(question)"
                  class="px-3 py-1 rounded-full text-xs font-bold bg-white border border-neutral-border text-neutral-body hover:text-primary hover:border-primary transition-colors flex items-center gap-1"
                >
                  <BookmarkPlus :size="13" />
                  记入错题本
                </button>
              </div>
            </div>
            <p class="text-xs text-neutral-helper bg-white/70 rounded-xl p-3">
              <span class="font-bold text-neutral-title">我的回答：</span>{{ question.userAnswer || '（本题未作答）' }}
            </p>
            <p class="text-sm text-neutral-body">
              <span class="font-bold text-primary">AI 点评：</span>{{ question.evaluation }}
            </p>
          </div>
        </div>
      </div>
    </template>

    <!-- Footer -->
    <div class="flex justify-center gap-4 pb-6">
      <button @click="backToInterview" class="px-8 py-4 bg-neutral-bg text-neutral-title font-bold rounded-2xl hover:bg-neutral-border/50 transition-all flex items-center gap-2">
        <ChevronLeft :size="20" />
        返回面试实战
      </button>
      <button @click="backToHome" class="px-8 py-4 gradient-primary text-white font-bold rounded-2xl shadow-lg hover:shadow-primary/30 transition-all">
        返回主页
      </button>
    </div>
  </div>
</template>

<style scoped>
.gradient-primary {
  background: linear-gradient(135deg, var(--color-primary) 0%, #6366f1 100%);
}
</style>
