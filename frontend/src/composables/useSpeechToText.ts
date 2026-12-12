import { ref, onUnmounted } from 'vue'

interface SpeechToTextOptions {
  lang?: string
  onTranscript: (text: string) => void
  onError?: (msg: string) => void
}

export function useSpeechToText(options: SpeechToTextOptions) {
  const isListening = ref(false)
  const isSupported = ref(false)
  let recognition: any = null

  const SpeechRecognitionCtor =
    typeof window !== 'undefined'
      ? (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
      : null

  isSupported.value = Boolean(SpeechRecognitionCtor)

  function start() {
    if (!SpeechRecognitionCtor) {
      options.onError?.('当前浏览器不支持语音转文字（建议使用 Chrome 或 Edge）')
      return
    }
    try {
      recognition = new SpeechRecognitionCtor()
      recognition.continuous = true
      recognition.interimResults = false
      recognition.lang = options.lang || 'zh-CN'

      recognition.onstart = () => {
        isListening.value = true
      }
      recognition.onresult = (event: any) => {
        for (let i = event.resultIndex; i < event.results.length; i++) {
          if (event.results[i].isFinal) {
            const text = event.results[i][0]?.transcript || ''
            if (text.trim()) {
              options.onTranscript(text)
            }
          }
        }
      }
      recognition.onerror = (event: any) => {
        if (event.error !== 'no-speech' && event.error !== 'aborted') {
          options.onError?.(`语音识别异常: ${event.error}`)
        }
        isListening.value = false
      }
      recognition.onend = () => {
        isListening.value = false
      }
      recognition.start()
    } catch {
      isListening.value = false
      options.onError?.('无法启动麦克风语音识别，请检查权限')
    }
  }

  function stop() {
    if (recognition) {
      try {
        recognition.stop()
      } catch {
        // ignore
      }
      recognition = null
    }
    isListening.value = false
  }

  function toggleListening() {
    if (isListening.value) {
      stop()
    } else {
      start()
    }
  }

  onUnmounted(() => {
    stop()
  })

  return {
    isListening,
    isSupported,
    start,
    stop,
    toggleListening,
  }
}
