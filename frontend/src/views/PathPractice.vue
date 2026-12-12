<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Clock, PlayCircle, ChevronLeft, CheckCircle2 } from 'lucide-vue-next'
import { learningApi, type LearningPathDTO } from '../api'

const route = useRoute()
const router = useRouter()

const pathName = ref((route.query.path as string) || '专项通关路径')
const paths = ref<LearningPathDTO[]>([])
const activePath = ref<LearningPathDTO | null>(null)
const isLoading = ref(true)

const loadPaths = async () => {
  isLoading.value = true
  try {
    paths.value = await learningApi.listLearningPaths()
    activePath.value =
      paths.value.find((p) => p.title.includes(pathName.value)) || paths.value[0] || null
  } catch (err) {
    console.error('Failed to load learning paths:', err)
  } finally {
    isLoading.value = false
  }
}

const toggleStep = async (stepId: number, currentCompleted: boolean) => {
  if (!activePath.value) return
  try {
    const updated = await learningApi.updatePathStep(activePath.value.id, stepId, !currentCompleted)
    const step = activePath.value.steps.find((s) => s.id === stepId)
    if (step) {
      step.completed = updated.completed
      step.progress = updated.progress
    }
    const doneCount = activePath.value.steps.filter((s) => s.completed).length
    activePath.value.progress = Math.round((doneCount / Math.max(1, activePath.value.steps.length)) * 100)
  } catch (err) {
    alert(err instanceof Error ? err.message : '更新进度失败')
  }
}

const progressPercent = computed(() => activePath.value?.progress || 0)
const goBack = () => router.push('/knowledge')

onMounted(() => {
  loadPaths()
})
</script>

<template>
  <div class="flex flex-col gap-6 max-w-5xl mx-auto">
    <div class="bg-white rounded-2xl shadow-sm border border-neutral-border px-6 py-4 flex items-center justify-between">
      <div class="flex items-center gap-3">
        <button @click="goBack" class="p-2 hover:bg-neutral-bg rounded-full transition-colors">
          <ChevronLeft :size="20" class="text-neutral-title" />
        </button>
        <h1 class="text-xl font-bold text-neutral-title">专项通关路径</h1>
      </div>
      <div class="flex gap-2">
        <button
          v-for="p in paths"
          :key="p.id"
          @click="activePath = p"
          class="px-4 py-1.5 rounded-xl text-xs font-bold transition-all"
          :class="activePath?.id === p.id ? 'bg-primary text-white' : 'bg-neutral-bg text-neutral-body'"
        >
          {{ p.title }}
        </button>
      </div>
    </div>

    <div v-if="isLoading" class="bg-white rounded-3xl p-12 text-center border border-neutral-border">
      <p class="text-sm text-neutral-helper">正在加载学习路径...</p>
    </div>

    <div v-else-if="activePath" class="bg-white rounded-[32px] p-8 shadow-sm border border-neutral-border space-y-6">
      <div class="p-6 bg-neutral-bg rounded-[24px] space-y-4">
        <div class="flex items-start justify-between gap-4">
          <div>
            <h2 class="text-xl font-bold text-neutral-title mb-2">{{ activePath.title }}</h2>
            <p class="text-sm text-neutral-helper">{{ activePath.description }}</p>
          </div>
          <span class="text-xs font-bold text-primary bg-primary/10 px-3 py-1 rounded-full flex-shrink-0">
            {{ activePath.level }} · {{ activePath.estimated_hours }}小时
          </span>
        </div>

        <div class="space-y-2">
          <div class="flex justify-between text-sm font-bold">
            <span>当前通关进度</span>
            <span class="text-primary">{{ progressPercent }}%</span>
          </div>
          <div class="h-2.5 bg-white rounded-full overflow-hidden">
            <div class="h-full bg-primary transition-all duration-300" :style="{ width: `${progressPercent}%` }"></div>
          </div>
        </div>
      </div>

      <div class="space-y-3">
        <h3 class="text-base font-bold text-neutral-title">阶段任务清单（点击打卡持久化到后端）</h3>
        <div
          v-for="step in activePath.steps"
          :key="step.id"
          @click="toggleStep(step.id, step.completed)"
          class="p-5 rounded-2xl border cursor-pointer transition-all flex items-center justify-between gap-4"
          :class="step.completed ? 'bg-auxiliary-green/5 border-auxiliary-green/30' : 'bg-neutral-bg border-transparent hover:border-primary/30'"
        >
          <div class="flex items-center gap-4">
            <div
              class="w-8 h-8 rounded-full flex items-center justify-center font-bold text-sm"
              :class="step.completed ? 'bg-auxiliary-green text-white' : 'bg-white text-neutral-helper'"
            >
              <CheckCircle2 v-if="step.completed" :size="18" />
              <span v-else>{{ step.step_order }}</span>
            </div>
            <div>
              <h4 class="font-bold text-neutral-title">{{ step.title }}</h4>
              <p class="text-xs text-neutral-helper mt-0.5">{{ step.description }}</p>
            </div>
          </div>
          <div class="flex items-center gap-3 text-xs text-neutral-helper flex-shrink-0">
            <span class="px-2.5 py-1 bg-white rounded-lg font-medium">{{ step.resource_type }}</span>
            <span class="flex items-center gap-1"><Clock :size="13" /> {{ step.duration }}</span>
          </div>
        </div>
      </div>

      <div class="flex justify-end gap-3 pt-4 border-t border-neutral-border">
        <button @click="router.push('/practice/1')" class="px-6 py-3 bg-primary text-white font-bold rounded-xl flex items-center gap-2">
          <PlayCircle :size="16" />
          前往专项刷题
        </button>
      </div>
    </div>
  </div>
</template>
