<script setup lang="ts">
import { ref, toRef, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { Camera, CameraOff, Activity, AlertCircle } from 'lucide-vue-next'
import { useMicroExpression, EMOTION_COLORS, EMOTION_LABELS, type EmotionType } from '../../composables/useMicroExpression'

const props = defineProps<{ isActive: boolean }>()
const emit = defineEmits<{ (e: 'toggle'): void }>()

const activeRef = toRef(props, 'isActive')
const videoRef = ref<HTMLVideoElement | null>(null)
const lineChartRef = ref<HTMLDivElement | null>(null)
const pieChartRef = ref<HTMLDivElement | null>(null)
const cameraError = ref<string | null>(null)

let mediaStream: MediaStream | null = null
let lineChart: echarts.ECharts | null = null
let pieChart: echarts.ECharts | null = null

const { currentData, history } = useMicroExpression(activeRef)

async function syncCamera(active: boolean) {
  if (!active) {
    if (mediaStream) {
      mediaStream.getTracks().forEach((t) => t.stop())
      mediaStream = null
    }
    if (videoRef.value) videoRef.value.srcObject = null
    return
  }
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 360 }, audio: false })
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
    }
    cameraError.value = null
  } catch (err: any) {
    cameraError.value =
      err?.name === 'NotAllowedError'
        ? '未授予摄像头权限，可在浏览器地址栏开启'
        : '未检测到可用摄像头（不影响文字面试）'
  }
}

function updateCharts() {
  if (!props.isActive) return
  if (lineChartRef.value) {
    if (!lineChart) lineChart = echarts.init(lineChartRef.value)
    lineChart.setOption({
      grid: { top: 8, right: 8, bottom: 8, left: 26 },
      xAxis: { type: 'category', show: false, data: history.value.map((p) => p.timeLabel) },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        splitLine: { lineStyle: { color: '#f1f5f9' } },
        axisLabel: { fontSize: 9, color: '#94a3b8' },
      },
      tooltip: { trigger: 'axis' },
      series: [
        {
          type: 'line',
          smooth: true,
          showSymbol: false,
          lineStyle: { color: '#6366f1', width: 2 },
          areaStyle: { color: 'rgba(99,102,241,0.08)' },
          data: history.value.map((p) => p.intensity),
        },
      ],
    })
  }

  if (pieChartRef.value) {
    if (!pieChart) pieChart = echarts.init(pieChartRef.value)
    const counts: Record<string, number> = {}
    history.value.forEach((p) => {
      counts[p.emotion] = (counts[p.emotion] || 0) + 1
    })
    const pieData = Object.entries(counts).map(([k, v]) => ({
      name: EMOTION_LABELS[k as EmotionType] || k,
      value: v,
      itemStyle: { color: EMOTION_COLORS[k as EmotionType] || '#94a3b8' },
    }))
    pieChart.setOption({
      tooltip: { trigger: 'item' },
      series: [
        {
          type: 'pie',
          radius: ['45%', '75%'],
          label: { show: false },
          data: pieData.length > 0 ? pieData : [{ name: '平静', value: 1, itemStyle: { color: '#e2e8f0' } }],
        },
      ],
    })
  }
}

watch(
  () => props.isActive,
  async (val) => {
    await nextTick()
    await syncCamera(val)
    if (val) updateCharts()
  },
  { immediate: true }
)

watch(history, updateCharts, { deep: true })

onMounted(() => {
  if (props.isActive) {
    syncCamera(true)
    updateCharts()
  }
})

onUnmounted(() => {
  if (mediaStream) mediaStream.getTracks().forEach((t) => t.stop())
  lineChart?.dispose()
  pieChart?.dispose()
})
</script>

<template>
  <div class="w-full xl:w-72 bg-white border border-neutral-border rounded-3xl shadow-sm flex flex-col overflow-hidden shrink-0">
    <!-- Header -->
    <div class="px-4 py-3.5 border-b border-neutral-border flex items-center justify-between">
      <div class="flex items-center gap-2 text-xs font-bold text-neutral-title">
        <Camera :size="15" class="text-primary" />
        面试实时监控与微表情
      </div>
      <button
        @click="emit('toggle')"
        class="p-1.5 rounded-lg transition-colors"
        :class="isActive ? 'text-neutral-helper hover:text-red-500 hover:bg-red-50' : 'text-primary bg-primary/10'"
        :title="isActive ? '关闭摄像头' : '开启摄像头'"
      >
        <Camera v-if="isActive" :size="15" />
        <CameraOff v-else :size="15" />
      </button>
    </div>

    <div class="p-3.5 space-y-3.5 overflow-y-auto flex-1">
      <!-- Video -->
      <div class="relative w-full aspect-video bg-slate-900 rounded-2xl overflow-hidden shadow-inner">
        <video
          v-if="isActive"
          ref="videoRef"
          autoplay
          playsinline
          muted
          class="w-full h-full object-cover -scale-x-100"
        />
        <div v-if="isActive && cameraError" class="absolute inset-0 bg-slate-900/90 text-white p-3 flex flex-col items-center justify-center text-center gap-1.5">
          <AlertCircle :size="20" class="text-amber-400" />
          <p class="text-[11px] leading-relaxed">{{ cameraError }}</p>
        </div>
        <div v-if="!isActive" class="absolute inset-0 flex flex-col items-center justify-center text-slate-400 gap-1.5">
          <CameraOff :size="24" class="opacity-60" />
          <p class="text-[11px]">摄像头监控已关闭</p>
        </div>
      </div>

      <!-- FACS Live Panel -->
      <template v-if="isActive">
        <div class="p-3 rounded-2xl bg-neutral-bg/70 border border-neutral-border">
          <div class="flex items-center justify-between mb-1.5">
            <span class="text-[11px] font-bold text-neutral-title flex items-center gap-1">
              <Activity :size="13" class="text-primary" /> 实时 FACS 状态
            </span>
            <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          </div>
          <div class="flex items-end justify-between">
            <div>
              <div
                class="text-lg font-black"
                :style="{ color: currentData ? EMOTION_COLORS[currentData.emotion] : '#64748b' }"
              >
                {{ currentData ? EMOTION_LABELS[currentData.emotion] : '采集分析中...' }}
              </div>
              <div class="text-[10px] font-mono text-neutral-helper">
                {{ currentData?.facs.length ? `AUs: ${currentData.facs.join(' + ')}` : 'AUs: Baseline' }}
              </div>
            </div>
            <div class="text-right">
              <div class="text-base font-black text-neutral-title tabular-nums">
                {{ currentData ? currentData.intensity.toFixed(1) : '0.0' }}
              </div>
              <div class="text-[10px] text-neutral-helper">波动强度</div>
            </div>
          </div>
        </div>

        <div class="p-3 rounded-2xl bg-neutral-bg/50 border border-neutral-border space-y-2">
          <p class="text-[10px] font-bold text-neutral-helper">表情强度实时曲线</p>
          <div ref="lineChartRef" class="w-full h-24"></div>
          <p class="text-[10px] font-bold text-neutral-helper pt-1 border-t border-neutral-border/60">近期情绪占比</p>
          <div ref="pieChartRef" class="w-full h-24"></div>
        </div>
      </template>

      <p class="text-[10px] text-neutral-helper text-center leading-relaxed">
        视频画面仅在您的浏览器本地渲染，不会上传或保存原始影像。
      </p>
    </div>
  </div>
</template>
