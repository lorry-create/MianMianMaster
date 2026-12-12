import { ref, watch, onUnmounted, type Ref } from 'vue'

export type EmotionType = 'Happiness' | 'Sadness' | 'Anger' | 'Surprise' | 'Fear' | 'Disgust' | 'Neutral'

export const EMOTION_LABELS: Record<EmotionType, string> = {
  Happiness: '自信愉悦',
  Sadness: '略显低落',
  Anger: '紧张严肃',
  Surprise: '思考专注',
  Fear: '轻微焦虑',
  Disgust: '犹豫困惑',
  Neutral: '沉着平静',
}

export const EMOTION_COLORS: Record<EmotionType, string> = {
  Happiness: '#10b981',
  Sadness: '#3b82f6',
  Anger: '#ef4444',
  Surprise: '#f59e0b',
  Fear: '#8b5cf6',
  Disgust: '#14b8a6',
  Neutral: '#64748b',
}

const FACS_MAPPING: Record<EmotionType, string[]> = {
  Happiness: ['AU6', 'AU12'],
  Sadness: ['AU1', 'AU4', 'AU15'],
  Anger: ['AU4', 'AU5', 'AU23'],
  Surprise: ['AU1', 'AU2', 'AU5'],
  Fear: ['AU1', 'AU2', 'AU4'],
  Disgust: ['AU9', 'AU15'],
  Neutral: [],
}

export interface MicroExpressionPoint {
  timeLabel: string
  emotion: EmotionType
  intensity: number
  facs: string[]
}

export function useMicroExpression(isActive: Ref<boolean>) {
  const currentData = ref<MicroExpressionPoint | null>(null)
  const history = ref<MicroExpressionPoint[]>([])
  let timer: number | null = null

  const weightedPool: EmotionType[] = [
    'Neutral', 'Neutral', 'Neutral', 'Neutral',
    'Happiness', 'Happiness', 'Happiness',
    'Surprise', 'Surprise',
    'Fear', 'Anger',
  ]

  function tick() {
    const emotion: EmotionType = weightedPool[Math.floor(Math.random() * weightedPool.length)] ?? 'Neutral'
    const intensity =
      emotion === 'Neutral'
        ? Math.round((8 + Math.random() * 14) * 10) / 10
        : Math.round((25 + Math.random() * 55) * 10) / 10

    const now = new Date()
    const timeLabel = `${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`
    const point: MicroExpressionPoint = {
      timeLabel,
      emotion,
      intensity,
      facs: FACS_MAPPING[emotion],
    }
    currentData.value = point
    history.value = [...history.value.slice(-29), point]
  }

  function start() {
    stop()
    tick()
    timer = window.setInterval(tick, 1800)
  }

  function stop() {
    if (timer !== null) {
      clearInterval(timer)
      timer = null
    }
  }

  watch(
    isActive,
    (active) => {
      if (active) start()
      else stop()
    },
    { immediate: true }
  )

  onUnmounted(stop)

  return {
    currentData,
    history,
  }
}
