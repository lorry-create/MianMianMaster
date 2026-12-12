<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  Search,
  Filter,
  ChevronDown,
  Briefcase,
  BookOpen,
  Clock,
  Heart,
  ChevronRight,
  Bookmark,
  X,
} from 'lucide-vue-next'
import { questionsApi, learningApi, type QuestionBankDTO, type QuestionDTO } from '../api'

const router = useRouter()
const route = useRoute()

const searchQuery = ref(typeof route.query.keyword === 'string' ? route.query.keyword : '')
const selectedJobCategory = ref('all')
const selectedDifficulty = ref('all')
const selectedQuestionType = ref('all')
const showFilters = ref(false)
const currentPage = ref(1)
const questionsPerPage = ref(10)

const isLoading = ref(false)
const jobCategories = ref<QuestionBankDTO[]>([])
const questions = ref<QuestionDTO[]>([])
const totalCount = ref(0)
const totalPages = ref(1)
const favoriteQuestionIds = ref<Set<number>>(new Set())
const activeQuestion = ref<QuestionDTO | null>(null)

const loadBanks = async () => {
  try {
    jobCategories.value = await questionsApi.listBanks()
  } catch (err) {
    console.error('Failed to load question banks:', err)
  }
}

const loadFavorites = async () => {
  try {
    const favs = await learningApi.listQuestionRecords('favorite')
    favoriteQuestionIds.value = new Set(favs.map((f) => f.question_id))
  } catch {
    // ignore
  }
}

const loadQuestions = async () => {
  isLoading.value = true
  try {
    const res = await questionsApi.list({
      job: selectedJobCategory.value,
      difficulty: selectedDifficulty.value,
      type: selectedQuestionType.value,
      keyword: searchQuery.value.trim() || undefined,
      page: currentPage.value,
      size: questionsPerPage.value,
    })
    questions.value = res.items
    totalCount.value = res.total
    totalPages.value = res.pages
  } catch (err) {
    console.error('Failed to load questions:', err)
  } finally {
    isLoading.value = false
  }
}

const openDetail = async (q: QuestionDTO) => {
  try {
    const fresh = await questionsApi.getById(q.id)
    activeQuestion.value = fresh
    const idx = questions.value.findIndex((item) => item.id === q.id)
    if (idx !== -1) questions.value[idx] = fresh
  } catch {
    activeQuestion.value = q
  }
}

const handleLike = async (q: QuestionDTO) => {
  try {
    const updated = await questionsApi.like(q.id)
    const idx = questions.value.findIndex((item) => item.id === q.id)
    if (idx !== -1) questions.value[idx] = updated
    if (activeQuestion.value?.id === q.id) activeQuestion.value = updated
  } catch (err) {
    console.error('Like failed:', err)
  }
}

const handleFavorite = async (q: QuestionDTO) => {
  try {
    await learningApi.upsertQuestionRecord({
      question_id: q.id,
      record_type: 'favorite',
    })
    favoriteQuestionIds.value = new Set([...favoriteQuestionIds.value, q.id])
    alert('已收藏到个人题库！')
  } catch (err) {
    alert(err instanceof Error ? err.message : '收藏失败')
  }
}

const visiblePages = computed(() => {
  const pages: number[] = []
  const maxShow = Math.min(5, totalPages.value)
  for (let i = 1; i <= maxShow; i++) pages.push(i)
  return pages
})

const getDifficultyColor = (difficulty: string) => {
  switch (difficulty) {
    case 'easy': return 'bg-green-100 text-green-800'
    case 'medium': return 'bg-yellow-100 text-yellow-800'
    case 'hard': return 'bg-red-100 text-red-800'
    default: return 'bg-gray-100 text-gray-800'
  }
}

const getTypeColor = (type: string) => {
  switch (type) {
    case 'technical': return 'bg-blue-100 text-blue-800'
    case 'behavioral': return 'bg-purple-100 text-purple-800'
    case 'pressure': return 'bg-orange-100 text-orange-800'
    default: return 'bg-gray-100 text-gray-800'
  }
}

const goToPage = (page: number) => {
  if (page >= 1 && page <= totalPages.value) {
    currentPage.value = page
    loadQuestions()
  }
}

const resetFilters = () => {
  selectedJobCategory.value = 'all'
  selectedDifficulty.value = 'all'
  selectedQuestionType.value = 'all'
  searchQuery.value = ''
  currentPage.value = 1
}

let searchDebounce: number | undefined
watch([selectedJobCategory, selectedDifficulty, selectedQuestionType], () => {
  currentPage.value = 1
  loadQuestions()
})

watch(searchQuery, () => {
  clearTimeout(searchDebounce)
  searchDebounce = window.setTimeout(() => {
    currentPage.value = 1
    loadQuestions()
  }, 300)
})

onMounted(() => {
  loadBanks()
  loadFavorites()
  loadQuestions()
})
</script>

<template>
  <div class="min-h-screen bg-gray-50">
    <!-- 顶部导航栏 -->
    <div class="bg-white shadow-sm rounded-2xl mb-6">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
        <h1 class="text-2xl font-bold text-gray-900">岗位专属题库</h1>
        <div class="flex items-center space-x-4">
          <button
            class="bg-primary text-white px-4 py-2 rounded-xl font-bold hover:opacity-90 transition-all"
            @click="router.push('/interview')"
          >
            回到面试实战
          </button>
        </div>
      </div>
    </div>

    <div class="max-w-7xl mx-auto px-2 sm:px-4 lg:px-6 py-4">
      <!-- 搜索和筛选 -->
      <div class="bg-white rounded-2xl shadow-sm p-6 mb-8 border border-neutral-border/50">
        <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div class="relative flex-1">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search class="h-5 w-5 text-gray-400" />
            </div>
            <input
              type="text"
              v-model="searchQuery"
              placeholder="搜索题干、解析或标签..."
              class="block w-full pl-10 pr-3 py-2.5 border border-gray-300 rounded-xl leading-5 bg-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary"
            />
          </div>

          <button
            @click="showFilters = !showFilters"
            class="flex items-center space-x-2 px-4 py-2.5 border border-gray-300 rounded-xl text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
          >
            <Filter class="h-4 w-4" />
            <span>筛选</span>
            <ChevronDown class="h-4 w-4" :class="{ 'transform rotate-180': showFilters }" />
          </button>
        </div>

        <div v-if="showFilters" class="mt-4 pt-4 border-t border-gray-200">
          <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-2">岗位分类</label>
              <select
                v-model="selectedJobCategory"
                class="block w-full pl-3 pr-10 py-2 text-base border border-gray-300 rounded-xl"
              >
                <option value="all">全部</option>
                <option v-for="category in jobCategories" :key="category.job_category" :value="category.job_category">
                  {{ category.name }}
                </option>
              </select>
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-2">难度</label>
              <select
                v-model="selectedDifficulty"
                class="block w-full pl-3 pr-10 py-2 text-base border border-gray-300 rounded-xl"
              >
                <option value="all">全部</option>
                <option value="easy">简单</option>
                <option value="medium">中等</option>
                <option value="hard">困难</option>
              </select>
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-2">问题类型</label>
              <select
                v-model="selectedQuestionType"
                class="block w-full pl-3 pr-10 py-2 text-base border border-gray-300 rounded-xl"
              >
                <option value="all">全部</option>
                <option value="technical">技术题</option>
                <option value="behavioral">行为题</option>
                <option value="pressure">压力题</option>
              </select>
            </div>
          </div>

          <div class="mt-4 flex justify-end">
            <button
              @click="resetFilters"
              class="mr-2 px-4 py-2 border border-gray-300 rounded-xl text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
            >
              重置
            </button>
            <button
              @click="showFilters = false"
              class="px-4 py-2 rounded-xl shadow-sm text-sm font-medium text-white bg-primary hover:opacity-90"
            >
              收起筛选
            </button>
          </div>
        </div>
      </div>

      <!-- 岗位分类卡片 -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
        <div
          v-for="category in jobCategories"
          :key="category.id"
          class="bg-white rounded-2xl shadow-sm p-6 border cursor-pointer hover:shadow-md transition-all"
          :class="selectedJobCategory === category.job_category ? 'border-primary ring-2 ring-primary/15' : 'border-gray-200'"
          @click="selectedJobCategory = selectedJobCategory === category.job_category ? 'all' : category.job_category"
        >
          <div class="flex items-center justify-between mb-4">
            <div class="flex items-center space-x-3">
              <div class="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center">
                <Briefcase class="h-5 w-5 text-primary" />
              </div>
              <h3 class="text-lg font-bold text-gray-900">{{ category.name }}</h3>
            </div>
            <span class="text-sm font-medium text-gray-500">{{ category.question_count }} 题</span>
          </div>
          <p class="text-sm text-gray-600 mb-4">{{ category.description }}</p>
          <span class="text-sm font-medium text-primary flex items-center">
            {{ selectedJobCategory === category.job_category ? '已选中（点击取消）' : '查看题库' }}
            <ChevronRight class="h-4 w-4 ml-1" />
          </span>
        </div>
      </div>

      <!-- 问题列表 -->
      <div class="bg-white rounded-2xl shadow-sm overflow-hidden border border-gray-200">
        <div class="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 class="text-lg font-bold text-gray-900">问题列表 ({{ totalCount }})</h2>
          <span v-if="isLoading" class="text-xs text-primary font-bold">加载中...</span>
        </div>

        <div v-if="!isLoading && questions.length === 0" class="p-10 text-center">
          <BookOpen class="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <p class="text-gray-500">没有找到匹配的问题</p>
        </div>

        <div v-else class="divide-y divide-gray-200">
          <div v-for="question in questions" :key="question.id" class="p-6 hover:bg-gray-50/70 transition-colors">
            <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
              <div class="flex-1">
                <h3 class="text-lg font-bold text-gray-900 mb-2">{{ question.content }}</h3>

                <div class="flex flex-wrap gap-2 mb-3">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium" :class="getDifficultyColor(question.difficulty)">
                    {{ question.difficulty === 'easy' ? '简单' : question.difficulty === 'medium' ? '中等' : '困难' }}
                  </span>
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium" :class="getTypeColor(question.question_type)">
                    {{ question.question_type === 'technical' ? '技术题' : question.question_type === 'behavioral' ? '行为题' : '压力题' }}
                  </span>
                  <span v-for="tag in question.tags" :key="tag" class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                    {{ tag }}
                  </span>
                </div>

                <div class="text-sm text-gray-600 mb-4 line-clamp-2">
                  {{ question.standard_answer }}
                </div>

                <div class="flex items-center space-x-5 text-sm text-gray-500">
                  <div class="flex items-center">
                    <Clock class="h-4 w-4 mr-1" />
                    <span>{{ question.views }} 次查看</span>
                  </div>
                  <button @click="handleLike(question)" class="flex items-center hover:text-red-500 transition-colors">
                    <Heart class="h-4 w-4 mr-1" />
                    <span>{{ question.likes }} 人点赞</span>
                  </button>
                  <button
                    @click="handleFavorite(question)"
                    class="flex items-center transition-colors"
                    :class="favoriteQuestionIds.has(question.id) ? 'text-primary font-bold' : 'hover:text-primary'"
                  >
                    <Bookmark class="h-4 w-4 mr-1" />
                    <span>{{ favoriteQuestionIds.has(question.id) ? '已收藏' : '收藏' }}</span>
                  </button>
                </div>
              </div>

              <div class="flex flex-col space-y-2 flex-shrink-0">
                <button
                  @click="openDetail(question)"
                  class="px-4 py-2 border border-gray-300 rounded-xl text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
                >
                  查看详情与解析
                </button>
                <button
                  @click="router.push('/interview')"
                  class="px-4 py-2 rounded-xl text-sm font-medium text-white bg-primary hover:opacity-90"
                >
                  去模拟实战
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- 分页 -->
        <div v-if="totalPages > 1" class="p-6 border-t border-gray-200 flex items-center justify-between">
          <p class="text-sm text-gray-700">
            第 {{ currentPage }} / {{ totalPages }} 页，共 {{ totalCount }} 题
          </p>
          <div class="flex items-center gap-2">
            <button
              @click="goToPage(currentPage - 1)"
              :disabled="currentPage === 1"
              class="px-3 py-1.5 border border-gray-300 rounded-lg text-sm disabled:opacity-40"
            >
              上一页
            </button>
            <button
              v-for="page in visiblePages"
              :key="page"
              @click="goToPage(page)"
              class="px-3.5 py-1.5 border rounded-lg text-sm font-medium"
              :class="currentPage === page ? 'border-primary bg-primary/10 text-primary' : 'border-gray-300 text-gray-600'"
            >
              {{ page }}
            </button>
            <button
              @click="goToPage(currentPage + 1)"
              :disabled="currentPage === totalPages"
              class="px-3 py-1.5 border border-gray-300 rounded-lg text-sm disabled:opacity-40"
            >
              下一页
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 题目详情弹窗 -->
    <div v-if="activeQuestion" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm" @click.self="activeQuestion = null">
      <div class="bg-white rounded-3xl max-w-2xl w-full p-8 shadow-2xl space-y-5 max-h-[85vh] overflow-y-auto">
        <div class="flex items-start justify-between gap-4">
          <h3 class="text-xl font-bold text-gray-900">{{ activeQuestion.content }}</h3>
          <button @click="activeQuestion = null" class="p-1.5 rounded-full hover:bg-gray-100 text-gray-500">
            <X :size="20" />
          </button>
        </div>
        <div class="flex flex-wrap gap-2">
          <span class="px-2.5 py-0.5 rounded-full text-xs font-medium" :class="getDifficultyColor(activeQuestion.difficulty)">
            {{ activeQuestion.difficulty === 'easy' ? '简单' : activeQuestion.difficulty === 'medium' ? '中等' : '困难' }}
          </span>
          <span v-for="tag in activeQuestion.tags" :key="tag" class="px-2.5 py-0.5 rounded-full text-xs bg-gray-100 text-gray-700">
            {{ tag }}
          </span>
        </div>
        <div class="p-5 bg-primary/5 rounded-2xl border border-primary/15 space-y-2">
          <p class="text-xs font-bold text-primary uppercase">参考答案</p>
          <p class="text-sm text-gray-800 leading-relaxed whitespace-pre-line">{{ activeQuestion.standard_answer }}</p>
        </div>
        <div v-if="activeQuestion.explanation" class="p-5 bg-gray-50 rounded-2xl space-y-2">
          <p class="text-xs font-bold text-gray-500 uppercase">答题思路与解析</p>
          <p class="text-sm text-gray-700 leading-relaxed">{{ activeQuestion.explanation }}</p>
        </div>
        <div class="flex justify-end gap-3 pt-2">
          <button @click="handleFavorite(activeQuestion)" class="px-5 py-2.5 rounded-xl border border-primary text-primary font-bold text-sm hover:bg-primary/5">
            收藏本题
          </button>
          <button @click="activeQuestion = null" class="px-5 py-2.5 rounded-xl bg-primary text-white font-bold text-sm">
            关闭
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
