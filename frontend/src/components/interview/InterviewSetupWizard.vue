<script setup lang="ts">
import { ref, computed } from 'vue'
import {
  FileSignature,
  Briefcase,
  Building2,
  UserCheck,
  SlidersHorizontal,
  Upload,
  FileText,
  Loader2,
  ChevronLeft,
  ChevronRight,
  MessageSquare,
  Headphones,
  AlertCircle,
  Sparkles,
  Check,
  Flame,
  Smile,
  Compass,
} from 'lucide-vue-next'
import { useAiInterviewStore } from '../../stores/aiInterview'

const emit = defineEmits<{
  (e: 'open-settings'): void
  (e: 'start', mode: 'text' | 'voice'): void
}>()

const store = useAiInterviewStore()

const currentStep = ref(1)
const totalSteps = 5
const selectedMode = ref<'text' | 'voice'>('text')
const showCustomJobInput = ref(false)
const fileInputRef = ref<HTMLInputElement | null>(null)

const steps = [
  { step: 1, label: '上传简历', icon: FileSignature },
  { step: 2, label: '目标岗位', icon: Briefcase },
  { step: 3, label: '公司背景', icon: Building2 },
  { step: 4, label: '面试官性格', icon: UserCheck },
  { step: 5, label: '题数与模式', icon: SlidersHorizontal },
]

const presetJobs = [
  {
    title: '前端开发工程师',
    icon: '🖥️',
    description:
      '【岗位名称】前端开发工程师\n【工作经验】1-4年\n【技术要求】\n1. 精通 HTML5、CSS3、JavaScript(ES6+)、TypeScript\n2. 熟练掌握 Vue3 / React 框架原理及生态（Pinia/Router/Vite）\n3. 具备前端性能优化、工程化构建、跨端响应式开发经验\n4. 熟悉 HTTP 协议、浏览器渲染机制与常见安全防护',
  },
  {
    title: 'Java / Go 后端工程师',
    icon: '☕',
    description:
      '【岗位名称】后端开发工程师\n【工作经验】2-5年\n【技术要求】\n1. 精通 Java 或 Go / Python，熟悉并发编程与底层原理\n2. 熟练掌握 Spring Boot / FastAPI / 微服务架构\n3. 精通 MySQL 索引与事务调优、Redis 缓存与消息队列\n4. 具备高并发、高可用分布式系统设计与故障排查经验',
  },
  {
    title: 'Python / AI 算法工程师',
    icon: '🤖',
    description:
      '【岗位名称】AI 算法工程师\n【工作经验】1-5年\n【技术要求】\n1. 精通 Python 与数据结构算法，熟悉 PyTorch / Transformers\n2. 熟悉大语言模型（LLM）微调、RAG、Agent 工作流或 CV/NLP 项目落地\n3. 具备扎实的机器学习数学基础与模型评估优化经验',
  },
  {
    title: '资深产品经理',
    icon: '📊',
    description:
      '【岗位名称】产品经理\n【工作经验】2-5年\n【岗位要求】\n1. 熟练编写 PRD、原型设计及用户调研，具备完整产品生命周期经验\n2. 擅长数据分析、指标体系搭建与增长策略设计\n3. 具备出色的跨部门沟通协调与项目推进能力',
  },
]

const personalities = [
  {
    id: 'friendly' as const,
    name: '温和型面试官',
    desc: '友好鼓励、节奏从容，注重整体表达逻辑与综合素质考察',
    icon: Smile,
    activeCls: 'border-emerald-500 bg-emerald-50/40 ring-4 ring-emerald-50',
    iconCls: 'bg-emerald-100 text-emerald-600',
  },
  {
    id: 'pressure' as const,
    name: '压力型面试官',
    desc: '严谨直接、直击痛点，深挖技术底层细节与高压抗压反应',
    icon: Flame,
    activeCls: 'border-rose-500 bg-rose-50/40 ring-4 ring-rose-50',
    iconCls: 'bg-rose-100 text-rose-600',
  },
  {
    id: 'guidance' as const,
    name: '引导型面试官',
    desc: '循循善诱、启发式提问，侧重考察拆解与解决复杂问题的思路',
    icon: Compass,
    activeCls: 'border-violet-500 bg-violet-50/40 ring-4 ring-violet-50',
    iconCls: 'bg-violet-100 text-violet-600',
  },
]

const canProceed = computed(() => {
  if (currentStep.value === 1) return true // 简历可选，上传后体验更好
  if (currentStep.value === 2) return Boolean(store.jobDescription.trim() || store.jobTitle.trim())
  return true
})

async function handleFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    await store.uploadResume(file)
    if (currentStep.value === 1) {
      setTimeout(() => {
        if (currentStep.value === 1) currentStep.value = 2
      }, 400)
    }
  } catch {
    // store.apiError displays message
  }
}

function selectPresetJob(job: (typeof presetJobs)[number]) {
  store.jobTitle = job.title
  store.jobDescription = job.description
  showCustomJobInput.value = false
}

function handleStart() {
  if (!store.jobTitle.trim() && store.jobDescription.trim()) {
    const firstLine = store.jobDescription.trim().split('\n')[0] || ''
    store.jobTitle = firstLine.replace('【岗位名称】', '').slice(0, 20)
  }
  emit('start', selectedMode.value)
}
</script>

<template>
  <div class="bg-white rounded-3xl border border-neutral-border shadow-sm p-6 sm:p-8 max-w-3xl mx-auto w-full relative overflow-hidden">
    <!-- Title -->
    <div class="text-center mb-8">
      <div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 text-primary text-xs font-bold mb-2">
        <Sparkles :size="13" />
        AI 智能体定制面试
      </div>
      <h2 class="text-2xl font-black text-neutral-title">定制您的专属模拟面试</h2>
      <p class="text-xs text-neutral-helper mt-1">结合简历亮点与目标岗位 JD，生成个性化考题、实时追问与 6 维能力画像</p>
    </div>

    <!-- Stepper -->
    <div class="relative flex items-center justify-between mb-10 px-2">
      <div class="absolute left-6 right-6 top-5 h-1 bg-neutral-bg rounded-full z-0"></div>
      <div
        class="absolute left-6 top-5 h-1 bg-primary rounded-full z-0 transition-all duration-300"
        :style="{ width: `calc(${((currentStep - 1) / (totalSteps - 1)) * 100}% - 12px)` }"
      ></div>
      <button
        v-for="s in steps"
        :key="s.step"
        type="button"
        @click="currentStep = s.step"
        class="relative z-10 flex flex-col items-center gap-1.5 group"
      >
        <div
          class="w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all"
          :class="
            currentStep > s.step
              ? 'bg-primary border-primary text-white'
              : currentStep === s.step
                ? 'bg-white border-primary text-primary ring-4 ring-primary/15'
                : 'bg-white border-neutral-border text-neutral-helper'
          "
        >
          <component :is="s.icon" :size="16" />
        </div>
        <span
          class="text-[11px] font-bold"
          :class="currentStep >= s.step ? 'text-primary' : 'text-neutral-helper'"
        >
          {{ s.label }}
        </span>
      </button>
    </div>

    <!-- Step Content -->
    <div class="min-h-[260px]">
      <!-- Step 1: Resume -->
      <div v-if="currentStep === 1" class="space-y-4">
        <div class="text-center mb-3">
          <h3 class="text-base font-bold text-neutral-title">上传或选择已有简历</h3>
          <p class="text-xs text-neutral-helper">AI 将基于 PyMuPDF / Docx 精准解析您的项目经历并定向深挖</p>
        </div>

        <div
          @click="fileInputRef?.click()"
          class="w-full py-8 px-6 rounded-2xl border-2 border-dashed flex flex-col items-center justify-center gap-3 cursor-pointer transition-all"
          :class="
            store.resume
              ? 'border-primary/60 bg-primary/5'
              : 'border-neutral-border bg-neutral-bg/50 hover:border-primary/50'
          "
        >
          <input
            ref="fileInputRef"
            type="file"
            accept=".pdf,.docx,.txt,.md"
            class="hidden"
            @change="handleFileChange"
          />
          <template v-if="store.isLoading">
            <Loader2 :size="32" class="text-primary animate-spin" />
            <p class="text-sm font-bold text-primary">正在精准提取简历文本...</p>
          </template>
          <template v-else-if="store.resume">
            <div class="w-12 h-12 rounded-2xl bg-primary/15 text-primary flex items-center justify-center">
              <FileText :size="24" />
            </div>
            <p class="text-sm font-bold text-neutral-title">{{ store.resume.filename }}</p>
            <p class="text-xs text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full font-semibold">
              已就绪（提取 {{ store.resume.content.length }} 字）· 点击可重新上传
            </p>
          </template>
          <template v-else>
            <div class="w-12 h-12 rounded-2xl bg-white shadow-sm border border-neutral-border flex items-center justify-center text-primary">
              <Upload :size="22" />
            </div>
            <p class="text-sm font-bold text-neutral-title">点击上传简历文件</p>
            <p class="text-xs text-neutral-helper">支持 PDF / DOCX / TXT / MD（最大 10MB）</p>
          </template>
        </div>

        <!-- Existing resumes quick select -->
        <div v-if="store.existingResumes.length > 0" class="pt-2">
          <p class="text-xs font-bold text-neutral-helper mb-2">或直接复用历史已上传简历：</p>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="r in store.existingResumes.slice(0, 4)"
              :key="r.id"
              type="button"
              @click="store.selectExistingResume(r)"
              class="px-3 py-1.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 transition-all"
              :class="
                store.resume?.id === r.id
                  ? 'border-primary bg-primary/10 text-primary'
                  : 'border-neutral-border bg-white text-neutral-body hover:border-primary/40'
              "
            >
              <FileText :size="13" />
              <span class="max-w-[160px] truncate">{{ r.filename }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Step 2: Job Description -->
      <div v-else-if="currentStep === 2" class="space-y-4">
        <div class="text-center mb-3">
          <h3 class="text-base font-bold text-neutral-title">选择目标岗位或输入岗位 JD</h3>
          <p class="text-xs text-neutral-helper">明确的 JD 能让 AI 面试官的考察维度更贴近真实招聘标准</p>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <button
            v-for="job in presetJobs"
            :key="job.title"
            type="button"
            @click="selectPresetJob(job)"
            class="p-4 rounded-2xl border-2 text-left transition-all relative"
            :class="
              store.jobTitle === job.title && !showCustomJobInput
                ? 'border-primary bg-primary/5 ring-4 ring-primary/10'
                : 'border-neutral-border bg-white hover:border-primary/30'
            "
          >
            <div class="flex items-center justify-between mb-1.5">
              <span class="text-xl">{{ job.icon }}</span>
              <span
                v-if="store.jobTitle === job.title && !showCustomJobInput"
                class="w-5 h-5 rounded-full bg-primary text-white flex items-center justify-center"
              >
                <Check :size="12" />
              </span>
            </div>
            <h4 class="font-bold text-sm text-neutral-title">{{ job.title }}</h4>
            <p class="text-[11px] text-neutral-helper mt-1 line-clamp-2">{{ job.description }}</p>
          </button>
        </div>

        <div class="pt-1">
          <button
            type="button"
            @click="showCustomJobInput = !showCustomJobInput"
            class="text-xs font-bold text-primary hover:underline"
          >
            {{ showCustomJobInput ? '收起自定义 JD 编辑框' : '+ 自定义目标岗位名称与详细 JD' }}
          </button>
          <div v-if="showCustomJobInput || (store.jobDescription && !presetJobs.some(p => p.description === store.jobDescription))" class="mt-3 space-y-2.5">
            <input
              v-model="store.jobTitle"
              type="text"
              placeholder="目标岗位名称（例如：全栈开发工程师 / 鸿蒙开发）"
              class="w-full px-3.5 py-2.5 rounded-xl bg-neutral-bg border border-neutral-border text-xs font-semibold focus:outline-none focus:border-primary"
            />
            <textarea
              v-model="store.jobDescription"
              rows="4"
              placeholder="粘贴目标岗位职责与任职要求..."
              class="w-full p-3.5 rounded-xl bg-neutral-bg border border-neutral-border text-xs focus:outline-none focus:border-primary resize-none"
            ></textarea>
          </div>
        </div>
      </div>

      <!-- Step 3: Company -->
      <div v-else-if="currentStep === 3" class="space-y-4">
        <div class="text-center mb-4">
          <h3 class="text-base font-bold text-neutral-title">
            目标公司背景
            <span class="text-[11px] font-normal px-2 py-0.5 rounded bg-neutral-bg text-neutral-helper ml-1">选填</span>
          </h3>
          <p class="text-xs text-neutral-helper">输入目标企业或行业，AI 将模拟其业务场景与面试偏好</p>
        </div>
        <input
          v-model="store.companyInfo"
          type="text"
          placeholder="例如：字节跳动 / 腾讯 / 蚂蚁集团 / 新能源车企 / 外企 SaaS..."
          class="w-full px-4 py-3.5 rounded-2xl border-2 border-neutral-border bg-white text-sm focus:outline-none focus:border-primary"
        />
        <div class="flex flex-wrap gap-2">
          <button
            v-for="tag in ['字节跳动', '腾讯', '阿里巴巴', '美团', '华为', '外企跨国团队']"
            :key="tag"
            type="button"
            @click="store.companyInfo = tag"
            class="px-3 py-1.5 rounded-full text-xs font-semibold border transition-all"
            :class="
              store.companyInfo === tag
                ? 'border-primary bg-primary/10 text-primary'
                : 'border-neutral-border bg-neutral-bg/60 text-neutral-body hover:border-primary/40'
            "
          >
            {{ tag }}
          </button>
        </div>
      </div>

      <!-- Step 4: Personality -->
      <div v-else-if="currentStep === 4" class="space-y-3">
        <div class="text-center mb-3">
          <h3 class="text-base font-bold text-neutral-title">选择 AI 面试官性格</h3>
          <p class="text-xs text-neutral-helper">不同人设会直接影响提问语气、反馈风格与追问深度</p>
        </div>

        <div class="space-y-3">
          <button
            v-for="p in personalities"
            :key="p.id"
            type="button"
            @click="store.interviewerPersonality = p.id"
            class="w-full p-4 rounded-2xl border-2 text-left flex items-center gap-4 transition-all"
            :class="store.interviewerPersonality === p.id ? p.activeCls : 'border-neutral-border bg-white hover:bg-neutral-bg/40'"
          >
            <div class="w-11 h-11 rounded-xl flex items-center justify-center shrink-0" :class="p.iconCls">
              <component :is="p.icon" :size="22" />
            </div>
            <div class="flex-1">
              <h4 class="font-bold text-sm text-neutral-title">{{ p.name }}</h4>
              <p class="text-xs text-neutral-helper mt-0.5">{{ p.desc }}</p>
            </div>
            <div
              v-if="store.interviewerPersonality === p.id"
              class="w-6 h-6 rounded-full bg-primary text-white flex items-center justify-center shrink-0"
            >
              <Check :size="14" />
            </div>
          </button>
        </div>
      </div>

      <!-- Step 5: Question Count & Mode -->
      <div v-else class="space-y-5">
        <div class="text-center mb-2">
          <h3 class="text-base font-bold text-neutral-title">最后一步：题数与交互模式</h3>
          <p class="text-xs text-neutral-helper">文字模式支持实时思路提示与随时切换语音；语音模式全真连线对话</p>
        </div>

        <div class="p-4 rounded-2xl bg-neutral-bg/70 border border-neutral-border">
          <div class="flex items-center justify-between text-xs font-bold mb-3">
            <span class="text-neutral-title">本轮面试题目数量</span>
            <span class="px-2.5 py-1 rounded-full bg-primary/10 text-primary">{{ store.maxQuestions }} 道题</span>
          </div>
          <div class="flex items-center gap-3">
            <span class="text-[11px] text-neutral-helper">3题</span>
            <input
              v-model.number="store.maxQuestions"
              type="range"
              min="3"
              max="10"
              step="1"
              class="flex-1 accent-indigo-600 cursor-pointer"
            />
            <span class="text-[11px] text-neutral-helper">10题</span>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <button
            type="button"
            @click="selectedMode = 'text'"
            class="p-4 rounded-2xl border-2 text-left transition-all relative"
            :class="
              selectedMode === 'text'
                ? 'border-primary bg-primary/5 ring-4 ring-primary/10'
                : 'border-neutral-border bg-white hover:border-primary/40'
            "
          >
            <div class="w-10 h-10 rounded-xl bg-primary/10 text-primary flex items-center justify-center mb-2.5">
              <MessageSquare :size="20" />
            </div>
            <h4 class="font-bold text-sm text-neutral-title">文字流式面试（推荐）</h4>
            <p class="text-[11px] text-neutral-helper mt-1">支持语音转文字输入、回答提示、回退编辑与右侧微表情监控</p>
          </button>

          <button
            type="button"
            @click="store.hasVoiceLlmReady && (selectedMode = 'voice')"
            :disabled="!store.hasVoiceLlmReady"
            class="p-4 rounded-2xl border-2 text-left transition-all relative disabled:opacity-55 disabled:cursor-not-allowed"
            :class="
              selectedMode === 'voice'
                ? 'border-fuchsia-500 bg-fuchsia-50/40 ring-4 ring-fuchsia-50'
                : 'border-neutral-border bg-white hover:border-fuchsia-300'
            "
          >
            <div class="w-10 h-10 rounded-xl bg-fuchsia-100 text-fuchsia-600 flex items-center justify-center mb-2.5">
              <Headphones :size="20" />
            </div>
            <h4 class="font-bold text-sm text-neutral-title">全真语音连线</h4>
            <p class="text-[11px] text-neutral-helper mt-1">
              {{ store.hasVoiceLlmReady ? '自动静音断句 VAD + 实时语音播报，锻炼临场反应' : '需在「AI 模型设置」中配置语音模型 (Qwen-Omni)' }}
            </p>
          </button>
        </div>

        <!-- Missing API Warning -->
        <div
          v-if="!store.hasTextLlmReady && selectedMode === 'text'"
          class="p-3.5 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-between gap-3"
        >
          <div class="flex items-center gap-2 text-xs text-amber-900 font-semibold">
            <AlertCircle :size="16" class="text-amber-600 shrink-0" />
            尚未检测到可用的大模型 API Key，请先配置后再开启面试
          </div>
          <button
            type="button"
            @click="emit('open-settings')"
            class="px-3 py-1.5 rounded-xl bg-amber-600 text-white text-xs font-bold shrink-0 hover:bg-amber-700"
          >
            去配置
          </button>
        </div>
      </div>
    </div>

    <!-- Footer Navigation -->
    <div class="mt-8 pt-5 border-t border-neutral-border flex items-center justify-between gap-4">
      <button
        v-if="currentStep > 1"
        type="button"
        @click="currentStep--"
        class="px-5 py-3 rounded-xl border border-neutral-border text-sm font-bold text-neutral-body hover:bg-neutral-bg flex items-center gap-1"
      >
        <ChevronLeft :size="16" /> 上一步
      </button>
      <div v-else></div>

      <button
        v-if="currentStep < totalSteps"
        type="button"
        @click="currentStep++"
        :disabled="!canProceed"
        class="px-8 py-3 rounded-xl bg-neutral-title text-white text-sm font-bold hover:opacity-90 disabled:opacity-40 flex items-center gap-1"
      >
        下一步 <ChevronRight :size="16" />
      </button>
      <button
        v-else
        type="button"
        @click="handleStart"
        :disabled="store.isLoading || (selectedMode === 'text' && !store.hasTextLlmReady) || (selectedMode === 'voice' && !store.hasVoiceLlmReady)"
        class="px-8 py-3.5 rounded-2xl text-white text-sm font-black shadow-lg transition-all flex items-center gap-2 disabled:opacity-45"
        :class="selectedMode === 'voice' ? 'bg-fuchsia-600 hover:bg-fuchsia-700' : 'bg-primary hover:opacity-95'"
      >
        <Loader2 v-if="store.isLoading" :size="17" class="animate-spin" />
        <Headphones v-else-if="selectedMode === 'voice'" :size="17" />
        <Sparkles v-else :size="17" />
        {{ selectedMode === 'voice' ? '开启全真语音面试' : '开始 AI 模拟面试' }}
      </button>
    </div>
  </div>
</template>
