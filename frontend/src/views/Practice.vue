<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChevronLeft, Zap, Clock, Target, CheckCircle, ArrowRight } from 'lucide-vue-next'
import { extendedLearningApi, type PracticeSubmitResultDTO } from '../api'

const route = useRoute()
const router = useRouter()
const isLoading = ref(true)
const isSubmitting = ref(false)
const currentQuestionIndex = ref(0)
const selectedAnswers = ref<Record<number, string>>({})
const showResult = ref(false)
const submitResult = ref<PracticeSubmitResultDTO | null>(null)

interface PracticeQuestionItem {
  id: number
  title: string
  description: string
  type: 'essay' | 'multiple-choice'
  difficulty: string
  options: Array<{ id: string; text: string }>
  correctAnswer: string
}

const practiceData = ref({
  id: 1,
  title: '专属题库练习',
  description: '系统刷题并由后端 AI 评分，薄弱题自动收入错题本',
  category: '综合',
  questionCount: 0,
  estimatedTime: '30分钟',
  passRate: 75,
  questions: [] as PracticeQuestionItem[],
})

const loadBankPractice = async (bankId: number) => {
  isLoading.value = true
  currentQuestionIndex.value = 0
  selectedAnswers.value = {}
  showResult.value = false
  submitResult.value = null
  try {
    const res = await extendedLearningApi.getBankPractice(bankId)
    practiceData.value = {
      id: res.id,
      title: res.title,
      description: res.description,
      category: res.category,
      questionCount: res.questions.length,
      estimatedTime: res.estimatedTime,
      passRate: res.passRate,
      questions: res.questions.map((q) => ({
        id: q.id,
        title: q.content,
        description: q.explanation || `难度：${q.difficulty} · 标签：${(q.tags || []).join(' / ')}`,
        type: 'essay',
        difficulty: q.difficulty,
        options: [],
        correctAnswer: q.standard_answer || '',
      })),
    }
  } catch (err) {
    console.error('Failed to load bank practice:', err)
  } finally {
    isLoading.value = false
  }
}

watch(
  () => route.params.id,
  (newId) => {
    loadBankPractice(Number(newId) || 1)
  }
)

onMounted(() => {
  loadBankPractice(Number(route.params.id) || 1)
})

const currentQuestion = computed(() => practiceData.value.questions[currentQuestionIndex.value])

const progress = computed(() => {
  const len = practiceData.value.questions.length || 1
  return ((currentQuestionIndex.value + 1) / len) * 100
})

const isLastQuestion = computed(() => currentQuestionIndex.value >= practiceData.value.questions.length - 1)

const submitPractice = async () => {
  if (isSubmitting.value) return
  isSubmitting.value = true
  try {
    const answers = practiceData.value.questions.map((q) => ({
      question_id: q.id,
      answer: selectedAnswers.value[q.id] || '',
    }))
    submitResult.value = await extendedLearningApi.submitPractice({
      bank_id: practiceData.value.id,
      answers,
    })
    showResult.value = true
  } catch (err) {
    alert(err instanceof Error ? err.message : '提交练习失败')
  } finally {
    isSubmitting.value = false
  }
}

const nextQuestion = () => {
  if (!isLastQuestion.value) {
    currentQuestionIndex.value++
  } else {
    submitPractice()
  }
}

const previousQuestion = () => {
  if (currentQuestionIndex.value > 0) {
    currentQuestionIndex.value--
  }
}
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-6">
    <div class="flex items-center justify-between">
      <button @click="router.back()" class="flex items-center gap-2 text-neutral-title font-bold hover:text-primary">
        <ChevronLeft :size="20" />
        返回
      </button>
      <h1 class="text-2xl font-black text-neutral-title">{{ practiceData.title }}</h1>
      <div class="w-16"></div>
    </div>

    <div v-if="isLoading" class="bg-white rounded-3xl p-12 text-center border border-neutral-border">
      <div class="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
      <p class="text-sm text-neutral-helper">正在加载题库试题...</p>
    </div>

    <div v-else-if="showResult && submitResult" class="bg-white rounded-3xl p-8 border border-neutral-border space-y-6">
      <div class="text-center space-y-2">
        <CheckCircle :size="48" class="text-auxiliary-green mx-auto" />
        <h2 class="text-2xl font-black text-neutral-title">练习已完成！</h2>
        <p class="text-neutral-body">
          综合得分 <span class="text-primary font-black text-xl">{{ submitResult.score }}</span> 分 · 达标
          {{ submitResult.correct_count }} / {{ submitResult.total_questions }} 题
          <span v-if="submitResult.wrong_recorded > 0" class="text-auxiliary-orange font-bold">
            （已自动将 {{ submitResult.wrong_recorded }} 道薄弱题收入错题本）
          </span>
        </p>
      </div>

      <div class="space-y-4">
        <div v-for="(d, idx) in submitResult.details" :key="d.question_id" class="p-5 bg-neutral-bg rounded-2xl space-y-2">
          <div class="flex items-center justify-between">
            <h4 class="font-bold text-neutral-title">Q{{ idx + 1 }}: {{ d.content }}</h4>
            <span class="px-3 py-1 rounded-full text-xs font-bold" :class="d.passed ? 'bg-auxiliary-green/10 text-auxiliary-green' : 'bg-auxiliary-orange/10 text-auxiliary-orange'">
              {{ d.score }} 分
            </span>
          </div>
          <p class="text-sm text-neutral-body"><span class="font-bold text-primary">AI 点评：</span>{{ d.feedback }}</p>
          <p v-if="d.standard_answer" class="text-xs text-neutral-helper bg-white/80 rounded-xl p-3">
            <span class="font-bold text-neutral-title">参考答案：</span>{{ d.standard_answer }}
          </p>
        </div>
      </div>

      <div class="flex justify-center gap-4">
        <button @click="loadBankPractice(practiceData.id)" class="px-6 py-3 bg-neutral-bg rounded-xl font-bold text-neutral-title">
          再练一次
        </button>
        <button @click="router.push('/profile')" class="px-6 py-3 bg-primary text-white rounded-xl font-bold">
          前往错题本复盘
        </button>
      </div>
    </div>

    <div v-else-if="currentQuestion" class="bg-white rounded-3xl p-8 border border-neutral-border space-y-6">
      <div class="flex items-center justify-between text-xs text-neutral-helper">
        <span class="flex items-center gap-1"><Zap :size="14" class="text-primary" /> 题目 {{ currentQuestionIndex + 1 }} / {{ practiceData.questions.length }}</span>
        <span class="flex items-center gap-1"><Clock :size="14" /> 预计 {{ practiceData.estimatedTime }}</span>
        <span class="flex items-center gap-1"><Target :size="14" /> {{ practiceData.category }}</span>
      </div>

      <div class="h-2 bg-neutral-bg rounded-full overflow-hidden">
        <div class="h-full bg-primary transition-all duration-300" :style="{ width: `${progress}%` }"></div>
      </div>

      <div class="space-y-3">
        <h2 class="text-xl font-bold text-neutral-title">{{ currentQuestion.title }}</h2>
        <p class="text-xs text-neutral-helper">{{ currentQuestion.description }}</p>
      </div>

      <textarea
        v-model="selectedAnswers[currentQuestion.id]"
        rows="7"
        placeholder="请输入你的答题思路与核心要点，提交后由后端评分引擎给出实时反馈..."
        class="w-full p-5 bg-neutral-bg rounded-2xl border-2 border-transparent focus:border-primary/30 outline-none text-sm"
      ></textarea>

      <div class="flex justify-between pt-2">
        <button
          @click="previousQuestion"
          :disabled="currentQuestionIndex === 0"
          class="px-6 py-3 bg-neutral-bg text-neutral-title rounded-xl font-bold disabled:opacity-40"
        >
          上一题
        </button>
        <button
          @click="nextQuestion"
          :disabled="isSubmitting"
          class="px-8 py-3 bg-primary text-white rounded-xl font-bold flex items-center gap-2 disabled:opacity-50"
        >
          {{ isLastQuestion ? (isSubmitting ? '评分提交中...' : '提交并评分') : '下一题' }}
          <ArrowRight :size="16" />
        </button>
      </div>
    </div>
  </div>
</template>
