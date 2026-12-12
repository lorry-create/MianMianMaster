import { ref, onUnmounted } from 'vue'

export type VoiceVADStatus = 'listening' | 'speaking' | 'processing' | 'idle'

interface UseVoiceChatOptions {
  onAudioInput: (audioBlob: Blob, transcript?: string) => void
  onVADStatusChange?: (status: VoiceVADStatus) => void
  onPlaybackComplete?: () => void
  isMuted: () => boolean
  isProcessing: () => boolean
}

export function useVoiceChat(options: UseVoiceChatOptions) {
  const isRecording = ref(false)
  const audioLevel = ref(0)

  let audioContext: AudioContext | null = null
  let mediaStream: MediaStream | null = null
  let analyser: AnalyserNode | null = null
  let scriptProcessor: ScriptProcessorNode | null = null
  let recognition: any = null

  let transcriptBuffer = ''
  let interimTranscript = ''
  let silenceStart: number | null = null
  let hasSpeech = false
  let audioChunks: Float32Array[] = []

  let isPlaying = false
  let isStopping = false
  let internalProcessing = false
  let pcmNextStartTime = 0
  let pcmActiveCount = 0
  let streamEnded = false

  const VAD_THRESHOLD = 0.02
  const SILENCE_DURATION = 1500

  function writeString(view: DataView, offset: number, str: string) {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i))
    }
  }

  function exportWAV(chunks: Float32Array[], sampleRate: number): Blob {
    let totalLen = 0
    chunks.forEach((c) => (totalLen += c.length))
    const merged = new Float32Array(totalLen)
    let offset = 0
    chunks.forEach((c) => {
      merged.set(c, offset)
      offset += c.length
    })

    const buffer = new ArrayBuffer(44 + merged.length * 2)
    const view = new DataView(buffer)
    writeString(view, 0, 'RIFF')
    view.setUint32(4, 36 + merged.length * 2, true)
    writeString(view, 8, 'WAVE')
    writeString(view, 12, 'fmt ')
    view.setUint32(16, 16, true)
    view.setUint16(20, 1, true)
    view.setUint16(22, 1, true)
    view.setUint32(24, sampleRate, true)
    view.setUint32(28, sampleRate * 2, true)
    view.setUint16(32, 2, true)
    view.setUint16(34, 16, true)
    writeString(view, 36, 'data')
    view.setUint32(40, merged.length * 2, true)

    let p = 44
    for (let i = 0; i < merged.length; i++, p += 2) {
      const sample = merged[i] ?? 0
      const s = Math.max(-1, Math.min(1, sample))
      view.setInt16(p, s < 0 ? s * 0x8000 : s * 0x7fff, true)
    }
    return new Blob([view], { type: 'audio/wav' })
  }

  function flushSpeechAndSend() {
    if (options.isMuted()) {
      hasSpeech = false
      audioChunks = []
      return
    }
    hasSpeech = false
    silenceStart = null
    internalProcessing = true
    options.onVADStatusChange?.('processing')

    const transcript = (transcriptBuffer + interimTranscript).trim()
    transcriptBuffer = ''
    interimTranscript = ''

    if (audioChunks.length > 0) {
      const wavBlob = exportWAV(audioChunks, audioContext?.sampleRate || 44100)
      options.onAudioInput(wavBlob, transcript)
    }
    audioChunks = []
  }

  async function startRecording() {
    isStopping = false
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    mediaStream = stream

    const AudioCtx = window.AudioContext || (window as any).webkitAudioContext
    audioContext = new AudioCtx()
    const source = audioContext.createMediaStreamSource(stream)
    analyser = audioContext.createAnalyser()
    analyser.fftSize = 256
    scriptProcessor = audioContext.createScriptProcessor(4096, 1, 1)

    source.connect(analyser)
    analyser.connect(scriptProcessor)
    scriptProcessor.connect(audioContext.destination)

    const SpeechRecognitionCtor = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    if (SpeechRecognitionCtor) {
      recognition = new SpeechRecognitionCtor()
      recognition.continuous = true
      recognition.interimResults = true
      recognition.lang = 'zh-CN'
      recognition.onresult = (event: any) => {
        if (options.isMuted()) return
        let interim = ''
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const res = event.results[i]
          if (res.isFinal) {
            transcriptBuffer += res[0].transcript
          } else {
            interim += res[0].transcript
          }
        }
        interimTranscript = interim
      }
      recognition.onend = () => {
        if (isRecording.value && !isStopping && !isPlaying) {
          try {
            recognition?.start()
          } catch {
            // ignore
          }
        }
      }
      try {
        recognition.start()
      } catch {
        // ignore
      }
    }

    scriptProcessor.onaudioprocess = (e) => {
      if (options.isMuted()) {
        audioLevel.value = 0
        if (hasSpeech) {
          hasSpeech = false
          audioChunks = []
          options.onVADStatusChange?.('listening')
        }
        return
      }

      const input = e.inputBuffer.getChannelData(0)
      let sum = 0
      for (let i = 0; i < input.length; i++) {
        const v = input[i] ?? 0
        sum += v * v
      }
      const rms = Math.sqrt(sum / input.length)
      audioLevel.value = Math.min(100, Math.round(rms * 1000))

      if (isPlaying || internalProcessing || options.isProcessing()) return

      if (rms > VAD_THRESHOLD) {
        if (!hasSpeech) {
          hasSpeech = true
          options.onVADStatusChange?.('speaking')
          audioChunks = []
        }
        silenceStart = null
      } else if (hasSpeech) {
        if (silenceStart === null) {
          silenceStart = Date.now()
        } else if (Date.now() - silenceStart > SILENCE_DURATION) {
          flushSpeechAndSend()
          return
        }
      }

      if (hasSpeech) {
        audioChunks.push(new Float32Array(input))
      }
    }

    isRecording.value = true
    options.onVADStatusChange?.('listening')
  }

  function stopRecording() {
    isStopping = true
    isPlaying = false
    pcmActiveCount = 0
    pcmNextStartTime = 0
    streamEnded = false

    if (scriptProcessor) {
      scriptProcessor.disconnect()
      scriptProcessor = null
    }
    if (analyser) {
      analyser.disconnect()
      analyser = null
    }
    if (mediaStream) {
      mediaStream.getTracks().forEach((t) => t.stop())
      mediaStream = null
    }
    if (audioContext) {
      audioContext.close().catch(() => {})
      audioContext = null
    }
    if (recognition) {
      try {
        recognition.abort()
      } catch {
        // ignore
      }
      recognition = null
    }
    hasSpeech = false
    silenceStart = null
    audioChunks = []
    transcriptBuffer = ''
    interimTranscript = ''
    internalProcessing = false
    isRecording.value = false
    options.onVADStatusChange?.('idle')
  }

  function resetPcmState() {
    pcmNextStartTime = 0
    pcmActiveCount = 0
    streamEnded = false
    isStopping = false
    if (recognition) {
      try {
        recognition.stop()
      } catch {
        // ignore
      }
    }
    transcriptBuffer = ''
    interimTranscript = ''
  }

  function playPcmData(base64Chunk: string) {
    if (isStopping) return
    if (!audioContext) {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext
      audioContext = new AudioCtx()
    }
    if (audioContext.state === 'suspended') {
      audioContext.resume().catch(() => {})
    }
    internalProcessing = true
    isPlaying = true

    try {
      const bin = window.atob(base64Chunk)
      const bytes = new Uint8Array(bin.length)
      for (let i = 0; i < bin.length; i++) {
        bytes[i] = bin.charCodeAt(i)
      }
      const int16 = new Int16Array(bytes.buffer)
      const float32 = new Float32Array(int16.length)
      for (let i = 0; i < int16.length; i++) {
        float32[i] = (int16[i] ?? 0) / 32768.0
      }

      const audioBuf = audioContext.createBuffer(1, float32.length, 24000)
      audioBuf.copyToChannel(float32, 0)
      const src = audioContext.createBufferSource()
      src.buffer = audioBuf
      src.connect(audioContext.destination)

      const now = audioContext.currentTime
      if (pcmNextStartTime < now) {
        pcmNextStartTime = now + 0.08
      }
      src.start(pcmNextStartTime)
      pcmNextStartTime += audioBuf.duration
      pcmActiveCount++

      src.onended = () => {
        pcmActiveCount--
        if (pcmActiveCount <= 0 && streamEnded) {
          isPlaying = false
          internalProcessing = false
          if (recognition) {
            try {
              recognition.start()
            } catch {
              // ignore
            }
          }
          options.onVADStatusChange?.('listening')
          options.onPlaybackComplete?.()
        }
      }
    } catch (err) {
      console.error('PCM chunk playback failed:', err)
    }
  }

  function setStreamEnded() {
    streamEnded = true
    if (pcmActiveCount <= 0) {
      isPlaying = false
      internalProcessing = false
      if (recognition) {
        try {
          recognition.start()
        } catch {
          // ignore
        }
      }
      options.onVADStatusChange?.('listening')
      options.onPlaybackComplete?.()
    }
  }

  onUnmounted(() => {
    stopRecording()
  })

  return {
    isRecording,
    audioLevel,
    startRecording,
    stopRecording,
    playPcmData,
    resetPcmState,
    setStreamEnded,
  }
}
