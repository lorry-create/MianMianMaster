<script setup lang="ts">
import { ref } from 'vue'
import {
  Plus,
  MessageSquare,
  Headphones,
  Pin,
  Trash2,
  Pencil,
  Check,
  X,
  Award,
  Settings2,
  ChevronLeft,
} from 'lucide-vue-next'
import { useAiInterviewStore } from '../../stores/aiInterview'
import type { AISessionSummaryDTO } from '../../api/aiInterview'

defineProps<{ collapsed?: boolean }>()
const emit = defineEmits<{
  (e: 'open-settings'): void
  (e: 'toggle-collapse'): void
}>()

const store = useAiInterviewStore()
const editingId = ref<number | null>(null)
const editingTitle = ref('')

function startRename(s: AISessionSummaryDTO) {
  editingId.value = s.id
  editingTitle.value = s.title
}

async function confirmRename(sessionId: number) {
  if (editingTitle.value.trim()) {
    await store.renameSession(sessionId, editingTitle.value.trim())
  }
  editingId.value = null
}

async function handleDelete(sessionId: number) {
  if (!confirm('确定要删除这场面试记录吗？')) return
  await store.deleteSession(sessionId)
}

function roundLabel(idx: number) {
  if (idx === 1) return '一面'
  if (idx === 2) return '二面'
  return '终面'
}
</script>

<template>
  <aside
    class="bg-white border border-neutral-border rounded-3xl shadow-sm flex flex-col overflow-hidden transition-all duration-300 shrink-0"
    :class="collapsed ? 'w-14' : 'w-full lg:w-72'"
  >
    <!-- Header -->
    <div class="p-3.5 border-b border-neutral-border flex items-center justify-between gap-2">
      <button
        v-if="!collapsed"
        @click="store.createNewSession()"
        class="flex-1 py-2.5 px-3.5 rounded-xl bg-primary text-white text-xs font-bold flex items-center justify-center gap-1.5 shadow-sm hover:opacity-95 transition-all"
      >
        <Plus :size="15" />
        开启新模拟面试
      </button>
      <button
        v-else
        @click="store.createNewSession()"
        title="开启新模拟面试"
        class="w-full py-2 rounded-xl bg-primary text-white flex items-center justify-center"
      >
        <Plus :size="16" />
      </button>
      <button
        v-if="!collapsed"
        @click="emit('toggle-collapse')"
        title="收起历史列表"
        class="p-2 rounded-xl text-neutral-helper hover:bg-neutral-bg hidden lg:flex"
      >
        <ChevronLeft :size="16" />
      </button>
    </div>

    <!-- Session List -->
    <div v-if="!collapsed" class="flex-1 overflow-y-auto p-2.5 space-y-1.5 min-h-[240px] max-h-[540px]">
      <div v-if="store.sessions.length === 0" class="py-10 px-4 text-center text-xs text-neutral-helper">
        暂无 AI 面试记录<br />完成右侧配置即可开启第一场
      </div>

      <div
        v-for="s in store.sessions"
        :key="s.id"
        @click="store.selectSession(s.id)"
        class="group p-3 rounded-2xl border cursor-pointer transition-all"
        :class="
          store.currentSession?.id === s.id && !store.showOverallProfile
            ? 'bg-primary/5 border-primary/40 shadow-sm'
            : 'bg-white border-transparent hover:bg-neutral-bg'
        "
      >
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0 flex-1">
            <Headphones v-if="s.session_type === 'ai_voice'" :size="14" class="text-fuchsia-500 shrink-0" />
            <MessageSquare v-else :size="14" class="text-primary shrink-0" />

            <div v-if="editingId === s.id" class="flex items-center gap-1 flex-1" @click.stop>
              <input
                v-model="editingTitle"
                @keyup.enter="confirmRename(s.id)"
                class="w-full px-2 py-0.5 text-xs bg-white border border-primary rounded-md focus:outline-none"
              />
              <button @click="confirmRename(s.id)" class="text-emerald-600 p-0.5"><Check :size="13" /></button>
              <button @click="editingId = null" class="text-neutral-helper p-0.5"><X :size="13" /></button>
            </div>
            <p v-else class="text-xs font-bold text-neutral-title truncate">
              {{ s.title }}
            </p>
          </div>

          <div class="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity shrink-0" @click.stop>
            <button
              @click="store.togglePinSession(s.id)"
              class="p-1 rounded-md hover:bg-white text-neutral-helper"
              :class="s.pinned ? '!text-amber-500 !opacity-100' : ''"
              :title="s.pinned ? '取消置顶' : '置顶'"
            >
              <Pin :size="12" />
            </button>
            <button @click="startRename(s)" class="p-1 rounded-md hover:bg-white text-neutral-helper" title="重命名">
              <Pencil :size="12" />
            </button>
            <button @click="handleDelete(s.id)" class="p-1 rounded-md hover:bg-red-50 text-neutral-helper hover:text-red-500" title="删除">
              <Trash2 :size="12" />
            </button>
          </div>
        </div>

        <div class="mt-2 flex items-center justify-between text-[10px] text-neutral-helper">
          <div class="flex items-center gap-1.5">
            <span class="px-1.5 py-0.5 rounded bg-neutral-bg text-neutral-body font-semibold">
              {{ roundLabel(s.round_index) }}
            </span>
            <span
              class="px-1.5 py-0.5 rounded font-semibold"
              :class="s.status === 'completed' ? 'bg-emerald-50 text-emerald-700' : 'bg-blue-50 text-blue-700'"
            >
              {{ s.status === 'completed' ? '已完成' : '进行中' }}
            </span>
          </div>
          <span v-if="s.score" class="font-bold text-primary">{{ Math.round(s.score) }}分</span>
          <span v-else>{{ s.question_count }}/{{ s.max_questions }}题</span>
        </div>
      </div>
    </div>

    <!-- Footer Actions -->
    <div v-if="!collapsed" class="p-3 border-t border-neutral-border space-y-1.5 bg-neutral-bg/30">
      <button
        @click="store.showOverallProfile = true"
        class="w-full py-2.5 px-3 rounded-xl text-xs font-bold flex items-center gap-2 transition-all"
        :class="
          store.showOverallProfile
            ? 'bg-indigo-600 text-white shadow-sm'
            : 'bg-white border border-neutral-border text-neutral-title hover:border-indigo-300 hover:text-indigo-600'
        "
      >
        <Award :size="15" />
        跨场次综合能力画像
      </button>
      <button
        @click="emit('open-settings')"
        class="w-full py-2.5 px-3 rounded-xl bg-white border border-neutral-border hover:border-primary text-xs font-bold text-neutral-body hover:text-primary flex items-center justify-between transition-all"
      >
        <span class="flex items-center gap-2">
          <Settings2 :size="15" />
          AI 模型与 API 设置
        </span>
        <span
          class="w-2 h-2 rounded-full"
          :class="store.hasTextLlmReady ? 'bg-emerald-500' : 'bg-amber-400 animate-pulse'"
        ></span>
      </button>
    </div>
  </aside>
</template>
