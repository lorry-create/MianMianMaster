<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import {
  Sparkles,
  BookOpenCheck,
  PanelLeftOpen,
  Settings2,
  AlertCircle,
  X,
} from 'lucide-vue-next'
import { useAiInterviewStore } from '../stores/aiInterview'
import InterviewSessionSidebar from '../components/interview/InterviewSessionSidebar.vue'
import InterviewSetupWizard from '../components/interview/InterviewSetupWizard.vue'
import TextInterviewRoom from '../components/interview/TextInterviewRoom.vue'
import VoiceInterviewRoom from '../components/interview/VoiceInterviewRoom.vue'
import VoiceDialogueReview from '../components/interview/VoiceDialogueReview.vue'
import OverallProfileView from '../components/interview/OverallProfileView.vue'
import ModelSettingsModal from '../components/interview/ModelSettingsModal.vue'
import ClassicInterviewPanel from '../components/interview/ClassicInterviewPanel.vue'

const store = useAiInterviewStore()

const activeWorkbenchTab = ref<'ai_agent' | 'classic'>('ai_agent')
const sidebarCollapsed = ref(false)
const showSettingsModal = ref(false)

const showSetupWizard = computed(
  () =>
    !store.showOverallProfile &&
    !store.isVoiceMode &&
    !store.currentSession &&
    store.messages.length === 0 &&
    !store.isInitializing
)

const showVoiceReview = computed(
  () =>
    !store.showOverallProfile &&
    !store.isVoiceMode &&
    store.currentSession?.session_type === 'ai_voice'
)

async function handleStartFromWizard(mode: 'text' | 'voice') {
  try {
    if (mode === 'voice') {
      store.enterNewVoiceInterview()
    } else {
      await store.startTextInterview()
    }
  } catch {
    // Error banner displays store.apiError
  }
}

onMounted(async () => {
  await Promise.all([
    store.fetchServerConfigStatus(),
    store.fetchSessions(),
    store.fetchExistingResumes(),
  ])
  await store.restoreLastSession()
})
</script>

<template>
  <div class="space-y-4">
    <!-- Top Workbench Switcher Header -->
    <div class="bg-white rounded-2xl border border-neutral-border px-5 py-3 shadow-sm flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <button
          v-if="activeWorkbenchTab === 'ai_agent' && sidebarCollapsed"
          @click="sidebarCollapsed = false"
          class="p-2 rounded-xl bg-neutral-bg hover:bg-neutral-border/50 text-neutral-body hidden lg:flex"
          title="展开历史会话"
        >
          <PanelLeftOpen :size="16" />
        </button>

        <div class="inline-flex bg-neutral-bg p-1 rounded-xl">
          <button
            @click="activeWorkbenchTab = 'ai_agent'"
            class="px-4 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-all"
            :class="
              activeWorkbenchTab === 'ai_agent'
                ? 'bg-white text-primary shadow-sm'
                : 'text-neutral-helper hover:text-neutral-title'
            "
          >
            <Sparkles :size="14" />
            AI 智能面试官实战
          </button>
          <button
            @click="activeWorkbenchTab = 'classic'"
            class="px-4 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-all"
            :class="
              activeWorkbenchTab === 'classic'
                ? 'bg-white text-primary shadow-sm'
                : 'text-neutral-helper hover:text-neutral-title'
            "
          >
            <BookOpenCheck :size="14" />
            经典题库速刷与攻略
          </button>
        </div>
      </div>

      <div v-if="activeWorkbenchTab === 'ai_agent'" class="flex items-center gap-2.5">
        <button
          @click="showSettingsModal = true"
          class="px-3.5 py-1.5 rounded-xl border border-neutral-border hover:border-primary text-xs font-bold text-neutral-body hover:text-primary flex items-center gap-1.5 transition-all"
        >
          <Settings2 :size="14" />
          AI 模型设置
          <span
            class="w-2 h-2 rounded-full"
            :class="store.hasTextLlmReady ? 'bg-emerald-500' : 'bg-amber-400 animate-pulse'"
          ></span>
        </button>
      </div>
    </div>

    <!-- Error Toast Banner -->
    <div
      v-if="store.apiError"
      class="px-4 py-3 rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-semibold flex items-center justify-between gap-3"
    >
      <div class="flex items-center gap-2">
        <AlertCircle :size="16" class="text-rose-500 shrink-0" />
        <span>{{ store.apiError }}</span>
      </div>
      <div class="flex items-center gap-2 shrink-0">
        <button
          @click="showSettingsModal = true"
          class="px-2.5 py-1 rounded-lg bg-white border border-rose-200 text-rose-700 hover:bg-rose-100"
        >
          检查配置
        </button>
        <button @click="store.apiError = null" class="p-1 hover:bg-rose-100 rounded-lg">
          <X :size="14" />
        </button>
      </div>
    </div>

    <!-- Mode 1: AI Interview Agent Workbench -->
    <div v-if="activeWorkbenchTab === 'ai_agent'" class="flex flex-col lg:flex-row gap-4 items-start">
      <InterviewSessionSidebar
        :collapsed="sidebarCollapsed"
        @toggle-collapse="sidebarCollapsed = !sidebarCollapsed"
        @open-settings="showSettingsModal = true"
      />

      <div class="flex-1 min-w-0 w-full">
        <OverallProfileView v-if="store.showOverallProfile" />

        <VoiceInterviewRoom v-else-if="store.isVoiceMode" />

        <VoiceDialogueReview v-else-if="showVoiceReview" />

        <InterviewSetupWizard
          v-else-if="showSetupWizard"
          @open-settings="showSettingsModal = true"
          @start="handleStartFromWizard"
        />

        <TextInterviewRoom v-else />
      </div>
    </div>

    <!-- Mode 2: Preserved Classic Question-Bank Mode & Guides -->
    <ClassicInterviewPanel v-else />

    <!-- Model Settings Modal -->
    <ModelSettingsModal :open="showSettingsModal" @close="showSettingsModal = false" />
  </div>
</template>
