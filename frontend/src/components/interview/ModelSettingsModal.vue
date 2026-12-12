<script setup lang="ts">
import { ref, watch } from 'vue'
import { X, CheckCircle2, AlertCircle, Loader2, Sparkles, Zap, Headphones, ShieldCheck } from 'lucide-vue-next'
import { useAiInterviewStore } from '../../stores/aiInterview'
import { aiInterviewApi, type LLMChannelConfig } from '../../api/aiInterview'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const store = useAiInterviewStore()

const smart = ref<LLMChannelConfig>({ api_key: '', base_url: '', model: '' })
const fast = ref<LLMChannelConfig>({ api_key: '', base_url: '', model: '' })
const voice = ref<LLMChannelConfig>({ api_key: '', base_url: '', model: '' })

const testingChannel = ref<'smart' | 'fast' | 'voice' | null>(null)
const testResults = ref<Record<string, { ok: boolean; msg: string } | null>>({
  smart: null,
  fast: null,
  voice: null,
})

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) return
    smart.value = {
      api_key: store.userApiConfig.smart?.api_key || '',
      base_url: store.userApiConfig.smart?.base_url || 'https://api.deepseek.com/v1',
      model: store.userApiConfig.smart?.model || 'deepseek-chat',
    }
    fast.value = {
      api_key: store.userApiConfig.fast?.api_key || '',
      base_url: store.userApiConfig.fast?.base_url || 'https://api.deepseek.com/v1',
      model: store.userApiConfig.fast?.model || 'deepseek-chat',
    }
    voice.value = {
      api_key: store.userApiConfig.voice?.api_key || '',
      base_url: store.userApiConfig.voice?.base_url || 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      model: store.userApiConfig.voice?.model || 'qwen3-omni-flash-2025-12-01',
    }
    testResults.value = { smart: null, fast: null, voice: null }
  },
  { immediate: true }
)

function copySmartToFast() {
  fast.value = { ...smart.value }
}

async function testChannel(channel: 'smart' | 'fast' | 'voice') {
  const cfg = channel === 'smart' ? smart.value : channel === 'fast' ? fast.value : voice.value
  if (!cfg.api_key.trim() || !cfg.model.trim()) {
    testResults.value[channel] = { ok: false, msg: '请先填写 API Key 和模型名称' }
    return
  }
  testingChannel.value = channel
  testResults.value[channel] = null
  try {
    const res = await aiInterviewApi.validateConfig(cfg)
    testResults.value[channel] = { ok: res.success, msg: res.message }
  } catch (err) {
    testResults.value[channel] = { ok: false, msg: err instanceof Error ? err.message : '测试连接失败' }
  } finally {
    testingChannel.value = null
  }
}

function handleSave() {
  store.saveUserApiConfig({
    smart: { ...smart.value },
    fast: { ...fast.value },
    voice: { ...voice.value },
  })
  emit('close')
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[100] bg-black/50 backdrop-blur-sm flex items-center justify-center p-4"
      @click.self="emit('close')"
    >
      <div class="bg-white rounded-3xl shadow-2xl border border-neutral-border w-full max-w-2xl max-h-[90vh] flex flex-col overflow-hidden">
        <!-- Header -->
        <div class="px-6 py-5 border-b border-neutral-border flex items-center justify-between">
          <div>
            <h3 class="text-lg font-bold text-neutral-title">AI 面试大模型配置</h3>
            <p class="text-xs text-neutral-helper mt-0.5">
              支持 OpenAI 兼容接口（DeepSeek / 通义千问 / 智谱 / OpenAI 等），配置仅保存在当前浏览器本地
            </p>
          </div>
          <button @click="emit('close')" class="p-2 rounded-xl hover:bg-neutral-bg text-neutral-helper">
            <X :size="20" />
          </button>
        </div>

        <!-- Body -->
        <div class="p-6 overflow-y-auto space-y-5 flex-1">
          <!-- Server default hint -->
          <div
            v-if="store.serverConfigStatus.has_smart || store.serverConfigStatus.has_voice"
            class="p-3.5 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center gap-3 text-xs text-emerald-800"
          >
            <ShieldCheck :size="18" class="text-emerald-600 shrink-0" />
            <div>
              服务端已配置默认模型（
              <span v-if="store.serverConfigStatus.smart_model">Smart: {{ store.serverConfigStatus.smart_model }}</span>
              <span v-if="store.serverConfigStatus.voice_model"> · Voice: {{ store.serverConfigStatus.voice_model }}</span>
              ），留空则自动使用服务端默认配置，填写则优先使用您的自定义密钥。
            </div>
          </div>

          <!-- Smart Channel -->
          <div class="p-4 rounded-2xl bg-neutral-bg/70 border border-neutral-border space-y-3">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2 font-bold text-sm text-neutral-title">
                <Sparkles :size="16" class="text-primary" />
                Smart 深度模型（出题规划 / 面试总结 / 6维画像）
              </div>
              <button
                @click="testChannel('smart')"
                :disabled="testingChannel === 'smart'"
                class="text-xs px-3 py-1.5 rounded-lg bg-white border border-neutral-border hover:border-primary text-primary font-semibold flex items-center gap-1.5"
              >
                <Loader2 v-if="testingChannel === 'smart'" :size="13" class="animate-spin" />
                测试连通性
              </button>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-[11px] font-semibold text-neutral-helper mb-1">Base URL</label>
                <input
                  v-model="smart.base_url"
                  type="text"
                  placeholder="https://api.deepseek.com/v1"
                  class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-primary"
                />
              </div>
              <div>
                <label class="block text-[11px] font-semibold text-neutral-helper mb-1">模型名称</label>
                <input
                  v-model="smart.model"
                  type="text"
                  placeholder="deepseek-chat / qwen-plus / gpt-4o"
                  class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-primary"
                />
              </div>
            </div>
            <div>
              <label class="block text-[11px] font-semibold text-neutral-helper mb-1">API Key</label>
              <input
                v-model="smart.api_key"
                type="password"
                placeholder="sk-..."
                class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-primary"
              />
            </div>
            <div v-if="testResults.smart" class="flex items-center gap-1.5 text-xs" :class="testResults.smart.ok ? 'text-emerald-600' : 'text-red-500'">
              <CheckCircle2 v-if="testResults.smart.ok" :size="14" />
              <AlertCircle v-else :size="14" />
              <span>{{ testResults.smart.msg }}</span>
            </div>
          </div>

          <!-- Fast Channel -->
          <div class="p-4 rounded-2xl bg-neutral-bg/70 border border-neutral-border space-y-3">
            <div class="flex items-center justify-between flex-wrap gap-2">
              <div class="flex items-center gap-2 font-bold text-sm text-neutral-title">
                <Zap :size="16" class="text-amber-500" />
                Fast 极速模型（实时问答 / 回答思路提示，可复用 Smart）
              </div>
              <div class="flex items-center gap-2">
                <button
                  @click="copySmartToFast"
                  class="text-xs px-2.5 py-1.5 rounded-lg bg-white border border-neutral-border hover:bg-neutral-bg text-neutral-body"
                >
                  复用 Smart 配置
                </button>
                <button
                  @click="testChannel('fast')"
                  :disabled="testingChannel === 'fast'"
                  class="text-xs px-3 py-1.5 rounded-lg bg-white border border-neutral-border hover:border-primary text-primary font-semibold flex items-center gap-1.5"
                >
                  <Loader2 v-if="testingChannel === 'fast'" :size="13" class="animate-spin" />
                  测试
                </button>
              </div>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-[11px] font-semibold text-neutral-helper mb-1">Base URL</label>
                <input
                  v-model="fast.base_url"
                  type="text"
                  placeholder="https://api.deepseek.com/v1"
                  class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-primary"
                />
              </div>
              <div>
                <label class="block text-[11px] font-semibold text-neutral-helper mb-1">模型名称</label>
                <input
                  v-model="fast.model"
                  type="text"
                  placeholder="deepseek-chat / glm-4-flash / qwen-turbo"
                  class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-primary"
                />
              </div>
            </div>
            <div>
              <label class="block text-[11px] font-semibold text-neutral-helper mb-1">API Key（留空自动回退 Smart）</label>
              <input
                v-model="fast.api_key"
                type="password"
                placeholder="sk-..."
                class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-primary"
              />
            </div>
            <div v-if="testResults.fast" class="flex items-center gap-1.5 text-xs" :class="testResults.fast.ok ? 'text-emerald-600' : 'text-red-500'">
              <CheckCircle2 v-if="testResults.fast.ok" :size="14" />
              <AlertCircle v-else :size="14" />
              <span>{{ testResults.fast.msg }}</span>
            </div>
          </div>

          <!-- Voice Channel -->
          <div class="p-4 rounded-2xl bg-fuchsia-50/40 border border-fuchsia-200/70 space-y-3">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2 font-bold text-sm text-neutral-title">
                <Headphones :size="16" class="text-fuchsia-600" />
                Voice 实时语音模型（选填，用于语音连线面试）
              </div>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-[11px] font-semibold text-neutral-helper mb-1">Base URL</label>
                <input
                  v-model="voice.base_url"
                  type="text"
                  placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1"
                  class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-fuchsia-500"
                />
              </div>
              <div>
                <label class="block text-[11px] font-semibold text-neutral-helper mb-1">模型名称</label>
                <input
                  v-model="voice.model"
                  type="text"
                  placeholder="qwen3-omni-flash-2025-12-01"
                  class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-fuchsia-500"
                />
              </div>
            </div>
            <div>
              <label class="block text-[11px] font-semibold text-neutral-helper mb-1">API Key（阿里云百炼 DashScope Key）</label>
              <input
                v-model="voice.api_key"
                type="password"
                placeholder="sk-..."
                class="w-full px-3 py-2 bg-white border border-neutral-border rounded-xl text-xs focus:outline-none focus:border-fuchsia-500"
              />
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="px-6 py-4 border-t border-neutral-border bg-neutral-bg/40 flex justify-end gap-3">
          <button @click="emit('close')" class="px-5 py-2.5 rounded-xl bg-white border border-neutral-border text-sm font-semibold text-neutral-body hover:bg-neutral-bg">
            取消
          </button>
          <button
            @click="handleSave"
            class="px-6 py-2.5 rounded-xl bg-primary text-white text-sm font-bold shadow-md hover:opacity-95"
          >
            保存配置
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
