import React, { useEffect, useMemo, useRef, useState } from 'react'
import { MoodState, SomaticState, formatDisplayDate } from '../types'
import { PROMPT_BANK, getContextualPrompts } from '../mindPrompts'
import {
  BatteryLowIcon,
  CompassIcon,
  FlameIcon,
  HeartBreakIcon,
  MicIcon,
  MoodDepressedIcon,
  MoodHorribleIcon,
  MoodLockedInIcon,
  MoodNeutralIcon,
  MoodOverwhelmedIcon,
  MoodSteadyIcon,
  MoodStressedIcon,
  RefreshIcon,
  ShieldIcon,
  SparkleIcon,
  StopSquareIcon,
  TrashIcon,
} from './SomaticIcons'

interface Props {
  state: SomaticState
  onLogMood: (payload: Record<string, unknown>) => Promise<void>
  onDeleteMood?: (id: string) => Promise<void>
}

interface MoodOption {
  id: MoodState
  label: string
  group: 'positive' | 'neutral' | 'challenging'
  Icon: React.ComponentType<{ size?: number }>
}

const MOOD_OPTIONS: MoodOption[] = [
  // Positive
  { id: 'focused_energized', label: 'Focused', group: 'positive', Icon: MoodLockedInIcon },
  { id: 'happy_grateful', label: 'Grateful', group: 'positive', Icon: SparkleIcon },
  { id: 'good', label: 'Steady', group: 'positive', Icon: MoodSteadyIcon },
  { id: 'motivated', label: 'Motivated', group: 'positive', Icon: FlameIcon },
  // Neutral / Low Energy
  { id: 'neutral', label: 'Neutral', group: 'neutral', Icon: MoodNeutralIcon },
  { id: 'tired_drained', label: 'Drained', group: 'neutral', Icon: BatteryLowIcon },
  { id: 'restless', label: 'Restless', group: 'neutral', Icon: CompassIcon },
  // Challenging
  { id: 'stressed', label: 'Stressed', group: 'challenging', Icon: MoodStressedIcon },
  { id: 'frustrated_angry', label: 'Frustrated', group: 'challenging', Icon: FlameIcon },
  { id: 'low_self_esteem', label: 'Low Esteem', group: 'challenging', Icon: ShieldIcon },
  { id: 'overwhelmed', label: 'Overwhelmed', group: 'challenging', Icon: MoodOverwhelmedIcon },
  { id: 'sad_hurt', label: 'Sad / Hurt', group: 'challenging', Icon: HeartBreakIcon },
  { id: 'horrible', label: 'Horrible', group: 'challenging', Icon: MoodHorribleIcon },
  { id: 'depressed', label: 'Depressed', group: 'challenging', Icon: MoodDepressedIcon },
]

const MOOD_LABEL_MAP: Record<string, string> = {
  locked_in: 'Focused & Energized',
  focused_energized: 'Focused & Energized',
  happy_grateful: 'Happy & Grateful',
  good: 'Good / Steady',
  motivated: 'Motivated',
  neutral: 'Neutral / Flat',
  tired_drained: 'Tired / Drained',
  restless: 'Restless / Unsettled',
  stressed: 'Anxious / Stressed',
  frustrated_angry: 'Frustrated / Angry',
  low_self_esteem: 'Low Self-Esteem',
  overwhelmed: 'Overwhelmed',
  sad_hurt: 'Sad / Hurt',
  horrible: 'Horrible',
  depressed: 'Depressed / Low',
}

const CONTEXT_TAGS: Array<{ id: string; label: string }> = [
  { id: 'fight_with_gf', label: 'Fight w/ GF' },
  { id: 'low_self_esteem', label: 'Low Self-Esteem' },
  { id: 'relationship', label: 'Relationship' },
  { id: 'body_image', label: 'Body Image' },
  { id: 'work', label: 'Work' },
  { id: 'sleep', label: 'Sleep' },
  { id: 'lonely', label: 'Lonely' },
  { id: 'social', label: 'Social' },
  { id: 'family', label: 'Family' },
  { id: 'finances', label: 'Finances' },
  { id: 'physical_fatigue', label: 'Physical Fatigue' },
  { id: 'diet_cravings', label: 'Diet / Cravings' },
  { id: 'wins_progress', label: 'Wins / Progress' },
]

interface SpeechRecognitionLike {
  continuous: boolean
  interimResults: boolean
  lang: string
  onresult: ((ev: { results: ArrayLike<{ 0: { transcript: string } }> }) => void) | null
  onerror: (() => void) | null
  start: () => void
  stop: () => void
}

export default function MindView({ state, onLogMood, onDeleteMood }: Props) {
  const [selectedMood, setSelectedMood] = useState<MoodState>('good')
  const [selectedTags, setSelectedTags] = useState<string[]>([])
  const [promptIndex, setPromptIndex] = useState(0)
  const [customPrompt, setCustomPrompt] = useState<string | null>(null)
  const [showPromptBank, setShowPromptBank] = useState(false)
  const [note, setNote] = useState('')
  const [transcript, setTranscript] = useState('')
  const [busy, setBusy] = useState(false)

  // Voice recording state
  const [startingVoice, setStartingVoice] = useState(false)
  const [encodingVoice, setEncodingVoice] = useState(false)
  const [recording, setRecording] = useState(false)
  const [recSeconds, setRecSeconds] = useState(0)
  const [waveBars, setWaveBars] = useState<number[]>(() => Array(24).fill(0.16))
  const [voicePreviewUrl, setVoicePreviewUrl] = useState<string>('')
  const [voiceBase64, setVoiceBase64] = useState<string>('')
  const [voiceMime, setVoiceMime] = useState<string>('audio/webm')
  const [micError, setMicError] = useState<string | null>(null)

  const mountedRef = useRef(false)
  const captureBusyRef = useRef(false)
  const readerRef = useRef<FileReader | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const recTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const recSecondsRef = useRef<number>(0)
  const speechRef = useRef<SpeechRecognitionLike | null>(null)
  const audioCtxRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const rafRef = useRef<number | null>(null)
  const fallbackWaveTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const habitToday = state.habits_14d.find((h) => h.date === state.today)

  const contextualPrompts = useMemo(
    () => getContextualPrompts(selectedMood, selectedTags),
    [selectedMood, selectedTags],
  )

  const activePrompt = customPrompt
    ? { category: 'Selected Prompt', question: customPrompt }
    : contextualPrompts[promptIndex % contextualPrompts.length] ?? {
        category: 'Daily Check-In',
        question: 'In three honest sentences, how did today feel from morning until now?',
      }

  useEffect(() => {
    setPromptIndex(0)
    setCustomPrompt(null)
  }, [selectedMood, selectedTags])

  const cleanupAudioMeter = () => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
    if (fallbackWaveTimerRef.current) {
      clearInterval(fallbackWaveTimerRef.current)
      fallbackWaveTimerRef.current = null
    }
    analyserRef.current = null
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {})
      audioCtxRef.current = null
    }
  }

  const releaseStream = () => {
    mediaStreamRef.current?.getTracks().forEach((track) => track.stop())
    mediaStreamRef.current = null
  }

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      if (recTimerRef.current) clearInterval(recTimerRef.current)
      cleanupAudioMeter()
      const speech = speechRef.current
      if (speech) {
        speech.onresult = null
        try { speech.stop() } catch { /* Already stopped. */ }
      }
      const recorder = mediaRecorderRef.current
      if (recorder) {
        recorder.onstop = null
        recorder.ondataavailable = null
        if (recorder.state !== 'inactive') {
          try { recorder.stop() } catch { /* Already stopped. */ }
        }
      }
      if (readerRef.current?.readyState === FileReader.LOADING) readerRef.current.abort()
      releaseStream()
    }
  }, [])

  useEffect(() => () => {
    if (voicePreviewUrl) URL.revokeObjectURL(voicePreviewUrl)
  }, [voicePreviewUrl])

  const toggleTag = (tag: string) => {
    setSelectedTags((prev) => (prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]))
  }

  const pickSupportedMime = (): string => {
    if (typeof MediaRecorder === 'undefined') return 'audio/webm'
    const candidates = ['audio/mp4', 'audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus']
    for (const c of candidates) {
      if (typeof MediaRecorder.isTypeSupported === 'function' && MediaRecorder.isTypeSupported(c)) {
        return c
      }
    }
    return ''
  }

  const startRecording = async () => {
    if (captureBusyRef.current || busy) return
    setMicError(null)
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === 'undefined') {
      setMicError('Voice recording is unavailable in this browser context. You can still type your answer below.')
      return
    }
    captureBusyRef.current = true
    setStartingVoice(true)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      if (!mountedRef.current) {
        stream.getTracks().forEach((track) => track.stop())
        return
      }
      mediaStreamRef.current = stream
      const mimeType = pickSupportedMime()
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
      const actualMime = recorder.mimeType || mimeType || 'audio/webm'
      setVoiceMime(actualMime)
      chunksRef.current = []

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) chunksRef.current.push(ev.data)
      }
      const finishEncoding = () => {
        readerRef.current = null
        captureBusyRef.current = false
        if (mountedRef.current) setEncodingVoice(false)
      }
      recorder.onstop = () => {
        releaseStream()
        if (!mountedRef.current) return
        const blob = new Blob(chunksRef.current, { type: actualMime })
        if (!blob.size) {
          setMicError('No audio was captured. Record again or save a written check-in.')
          finishEncoding()
          return
        }
        setVoicePreviewUrl(URL.createObjectURL(blob))
        const reader = new FileReader()
        readerRef.current = reader
        reader.onload = () => {
          if (mountedRef.current && typeof reader.result === 'string') setVoiceBase64(reader.result)
          finishEncoding()
        }
        const encodingFailed = () => {
          if (mountedRef.current) {
            setVoicePreviewUrl('')
            setMicError('The voice recording could not be saved. Record again or save a written check-in.')
          }
          finishEncoding()
        }
        reader.onerror = encodingFailed
        reader.onabort = finishEncoding
        try { reader.readAsDataURL(blob) } catch { encodingFailed() }
      }

      recorder.start()
      discardVoice()
      setWaveBars(Array(24).fill(0.16))
      mediaRecorderRef.current = recorder
      setRecording(true)
      recSecondsRef.current = 0
      setRecSeconds(0)
      recTimerRef.current = setInterval(() => {
        recSecondsRef.current += 1
        setRecSeconds(recSecondsRef.current)
      }, 1000)

      // Real-time microphone voice waveform via Web Audio AnalyserNode (with smooth fallback)
      try {
        const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
        const ctx = new AudioCtx()
        audioCtxRef.current = ctx
        void ctx.resume().catch(() => {})
        const src = ctx.createMediaStreamSource(stream)
        const analyser = ctx.createAnalyser()
        analyser.fftSize = 128
        analyser.smoothingTimeConstant = 0.72
        src.connect(analyser)
        analyserRef.current = analyser

        const bins = new Uint8Array(analyser.frequencyBinCount)
        let lastEmit = 0
        const tickWave = (ts: number) => {
          if (!analyserRef.current) return
          if (ts - lastEmit >= 55) {
            lastEmit = ts
            analyserRef.current.getByteFrequencyData(bins)
            // Focus on speech frequency range (low-mid bins) and mirror gently from center
            const sampled: number[] = []
            for (let i = 0; i < 12; i += 1) {
              const raw = bins[2 + i * 2] ?? 0
              sampled.push(Math.max(0.14, Math.min(1.0, raw / 185)))
            }
            const mirrored = [...sampled.slice().reverse(), ...sampled]
            setWaveBars(mirrored)
          }
          rafRef.current = requestAnimationFrame(tickWave)
        }
        rafRef.current = requestAnimationFrame(tickWave)
      } catch {
        let phaseTick = 0
        fallbackWaveTimerRef.current = setInterval(() => {
          phaseTick += 0.45
          setWaveBars(
            Array.from({ length: 24 }, (_, idx) => {
              const centerBoost = 1 - Math.abs(idx - 11.5) / 14
              const wave = Math.abs(Math.sin(phaseTick + idx * 0.52)) * 0.55 + 0.16
              return Math.max(0.14, Math.min(0.95, wave * (0.65 + centerBoost * 0.45)))
            }),
          )
        }, 90)
      }

      // Optional live browser speech-to-text if supported
      const win = window as unknown as {
        SpeechRecognition?: new () => SpeechRecognitionLike
        webkitSpeechRecognition?: new () => SpeechRecognitionLike
      }
      const SR = win.SpeechRecognition || win.webkitSpeechRecognition
      if (SR) {
        try {
          const recog = new SR()
          recog.continuous = true
          recog.interimResults = false
          recog.lang = 'en-US'
          recog.onresult = (ev) => {
            const parts: string[] = []
            for (let i = 0; i < ev.results.length; i += 1) {
              const item = ev.results[i]
              if (item && item[0] && item[0].transcript) parts.push(item[0].transcript.trim())
            }
            if (parts.length > 0) setTranscript(parts.join(' '))
          }
          recog.onerror = () => {}
          recog.start()
          speechRef.current = recog
        } catch {
          // Optional speech-to-text failed quietly; audio recording continues
        }
      }
    } catch {
      releaseStream()
      captureBusyRef.current = false
      if (mountedRef.current) setMicError('Microphone permission denied or unavailable. Check Safari/KiroCrew mic permission.')
    } finally {
      if (mountedRef.current) setStartingVoice(false)
    }
  }

  const stopRecording = () => {
    if (!recording) return
    setEncodingVoice(true)
    setRecording(false)
    if (recTimerRef.current) {
      clearInterval(recTimerRef.current)
      recTimerRef.current = null
    }
    cleanupAudioMeter()
    try {
      speechRef.current?.stop()
    } catch {
      // Ignore
    }
    speechRef.current = null
    try {
      const recorder = mediaRecorderRef.current
      if (!recorder || recorder.state === 'inactive') throw new Error('Recorder inactive')
      recorder.stop()
    } catch {
      releaseStream()
      captureBusyRef.current = false
      setEncodingVoice(false)
      setMicError('The voice recording could not be stopped cleanly.')
    }
  }

  const discardVoice = () => {
    setVoicePreviewUrl('')
    setVoiceBase64('')
    setRecSeconds(0)
    setTranscript('')
  }

  const submitMood = async () => {
    if (captureBusyRef.current || busy || recording || encodingVoice) return
    setBusy(true)
    try {
      await onLogMood({
        mood: selectedMood,
        context_tags: selectedTags,
        note: note.trim() || undefined,
        guided_prompt: activePrompt.question,
        voice_base64: voiceBase64 || undefined,
        voice_mime_type: voiceBase64 ? voiceMime : undefined,
        voice_duration_sec: voiceBase64 ? recSeconds : undefined,
        transcript: transcript.trim() || undefined,
      })
      setNote('')
      discardVoice()
    } catch {
      // App displays the error and the draft stays available.
    } finally {
      setBusy(false)
    }
  }

  const analytics = state.mood_analytics
  const historyList = state.moods_all ?? state.moods_14d

  return (
    <div className="somatic-two-col" style={{ display: 'grid', gap: 16 }}>
      {/* LEFT COLUMN: Physiological Context + 14-Emotion Check-In + Guided Vocal Diary */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {state.diagnostics.med_survival_active && (
          <div className="somatic-banner-amber">
            <div className="somatic-serif" style={{ fontSize: 16, fontWeight: 600, color: 'var(--s-amber)' }}>
              Minimum Effective Dose (MED) Survival Plan
            </div>
            <ul style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: 12, lineHeight: 1.6 }}>
              <li>Drink water steadily (skip perfection).</li>
              <li>Take a 15-minute walk outside in daylight.</li>
              <li>Aim for protein without stressing exact macros.</li>
              <li>Protect tonight&apos;s 19:30 kitchen guardrail &amp; sleep.</li>
            </ul>
          </div>
        )}

        {/* Physiology <-> Mood Context Strip */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--s-muted)' }}>
            Physiological Context ({formatDisplayDate(state.today)})
          </div>
          <div className="somatic-grid-2" style={{ fontSize: 12 }}>
            <div>Sleep: <strong className="somatic-mono">{habitToday?.sleep_hours ?? 7.5}h</strong></div>
            <div>Hydration: <strong className="somatic-mono">{Math.round(state.diagnostics.hydration_pct ?? 0)}%</strong></div>
            <div>Steps: <strong className="somatic-mono">{(habitToday?.steps_count ?? 0).toLocaleString()}</strong></div>
            <div>
              Brain Nutrients:{' '}
              <strong style={{ color: state.diagnostics.brain_deficit_active ? 'var(--s-rust)' : 'var(--s-sage)' }}>
                {state.diagnostics.brain_deficit_active ? 'Deficit' : 'Supported'}
              </strong>
            </div>
          </div>
        </div>

        {/* 14-Emotion Check-In & Trigger Tagging */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <h2 className="somatic-serif" style={{ fontSize: 19, fontWeight: 600, margin: 0 }}>
            1. Emotional &amp; Mood Check-In
          </h2>

          {(['positive', 'neutral', 'challenging'] as const).map((grp) => (
            <div key={grp} style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--s-muted)' }}>
                {grp === 'positive' ? 'Positive & Energized' : grp === 'neutral' ? 'Neutral / Low Energy' : 'Challenging / Heavy'}
              </div>
              <div className="somatic-grid-2">
                {MOOD_OPTIONS.filter((m) => m.group === grp).map(({ id, label, Icon }) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => setSelectedMood(id)}
                    className={`somatic-btn somatic-btn-compact ${selectedMood === id ? 'somatic-btn-active' : ''}`}
                    style={{ justifyContent: 'flex-start' }}
                  >
                    <Icon size={15} />
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{label}</span>
                  </button>
                ))}
              </div>
            </div>
          ))}

          <div>
            <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--s-muted)', marginBottom: 6 }}>
              2. What&apos;s Driving This? (Triggers / Context)
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {CONTEXT_TAGS.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => toggleTag(t.id)}
                  className={`somatic-chip ${selectedTags.includes(t.id) ? 'somatic-chip-active' : ''}`}
                  style={{ fontSize: 11, minHeight: 36 }}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>

          {/* 3. Guided Vocal Diary Step */}
          <div
            style={{
              padding: 12,
              borderRadius: 16,
              border: '1px solid var(--s-border)',
              background: 'var(--s-bg)',
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
            }}
          >
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
              <span className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', color: 'var(--s-sage)', fontWeight: 600 }}>
                3. Guided Vocal Diary · {activePrompt.category}
              </span>
              <div style={{ display: 'flex', gap: 5 }}>
                <button
                  type="button"
                  onClick={() => {
                    setCustomPrompt(null)
                    setPromptIndex((i) => i + 1)
                  }}
                  className="somatic-chip"
                  style={{ fontSize: 10, minHeight: 36, padding: '2px 8px', color: 'var(--s-ink)' }}
                >
                  <RefreshIcon size={11} />
                  Next Question
                </button>
                <button
                  type="button"
                  onClick={() => setShowPromptBank((v) => !v)}
                  className="somatic-chip"
                  style={{ fontSize: 10, minHeight: 36, padding: '2px 8px', color: 'var(--s-ink)' }}
                >
                  {showPromptBank ? 'Hide Bank' : 'Prompt Bank'}
                </button>
              </div>
            </div>

            <div className="somatic-serif" style={{ fontSize: 15, lineHeight: 1.45, fontWeight: 600 }}>
              &ldquo;{activePrompt.question}&rdquo;
            </div>

            {showPromptBank && (
              <div
                style={{
                  maxHeight: 220,
                  overflowY: 'auto',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 8,
                  padding: 8,
                  borderRadius: 12,
                  border: '1px solid var(--s-border)',
                  background: 'var(--s-surface)',
                }}
              >
                {PROMPT_BANK.map((cat) => (
                  <div key={cat.id} style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <div className="somatic-mono" style={{ fontSize: 10, fontWeight: 600, color: 'var(--s-sage)' }}>
                      {cat.label}
                    </div>
                    {cat.questions.map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => {
                          setCustomPrompt(q)
                          setShowPromptBank(false)
                        }}
                        style={{
                          textAlign: 'left',
                          fontSize: 11,
                          padding: '5px 8px',
                          borderRadius: 8,
                          border: '1px solid var(--s-border)',
                          background: 'var(--s-bg)',
                          color: 'var(--s-ink)',
                          cursor: 'pointer',
                        }}
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                ))}
              </div>
            )}

            {/* Live Voice Waveform & Duration HUD while recording */}
            {recording && (
              <div className="somatic-voice-rec-card" aria-live="polite">
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span className="somatic-rec-dot" />
                    <span className="somatic-mono" style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-rust)', letterSpacing: '0.06em' }}>
                      LIVE RECORDING
                    </span>
                  </div>
                  <span className="somatic-mono" style={{ fontSize: 18, fontWeight: 700, color: 'var(--s-ink)' }}>
                    {String(Math.floor(recSeconds / 60)).padStart(2, '0')}:{String(recSeconds % 60).padStart(2, '0')}
                  </span>
                </div>
                <div className="somatic-wave-row" aria-hidden="true">
                  {waveBars.map((level, idx) => (
                    <div
                      key={idx}
                      className="somatic-wave-bar"
                      style={{
                        height: `${Math.round(level * 40)}px`,
                        opacity: 0.45 + level * 0.55,
                      }}
                    />
                  ))}
                </div>
                <div style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                  Microphone active — speak naturally, then tap Stop Recording.
                </div>
              </div>
            )}

            {/* Voice Recorder Controls */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              {!recording ? (
                <button
                  type="button"
                  onClick={startRecording}
                  disabled={busy || startingVoice || encodingVoice}
                  className="somatic-btn"
                  style={{ flex: 1, minHeight: 40, borderColor: 'var(--s-sage)', color: 'var(--s-sage)', fontWeight: 600 }}
                >
                  <MicIcon size={15} />
                  {voiceBase64 ? 'Re-record Voice Answer' : 'Record Voice Answer'}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={stopRecording}
                  className="somatic-btn-danger"
                  style={{ flex: 1, minHeight: 40, borderRadius: 14 }}
                >
                  <StopSquareIcon size={14} />
                  Stop Recording ({String(Math.floor(recSeconds / 60)).padStart(2, '0')}:{String(recSeconds % 60).padStart(2, '0')})
                </button>
              )}
              {voicePreviewUrl && !recording && (
                <button type="button" disabled={encodingVoice || startingVoice || busy} onClick={discardVoice} className="somatic-chip" style={{ minHeight: 36, color: 'var(--s-rust)', borderColor: 'var(--s-rust)' }}>
                  Discard
                </button>
              )}
            </div>

            {micError && (
              <div style={{ fontSize: 11, color: 'var(--s-rust)' }}>{micError}</div>
            )}

            {voicePreviewUrl && !recording && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span className="somatic-pill somatic-pill-sage somatic-mono" style={{ fontSize: 10 }}>
                    Voice note captured · {String(Math.floor(recSeconds / 60)).padStart(2, '0')}:{String(recSeconds % 60).padStart(2, '0')}
                  </span>
                </div>
                <audio controls src={voicePreviewUrl} style={{ width: '100%', minHeight: 48 }} />
              </div>
            )}

            {transcript && (
              <div style={{ fontSize: 11, padding: '6px 8px', borderRadius: 10, border: '1px solid var(--s-border)', background: 'var(--s-surface)' }}>
                <strong>Transcript:</strong> {transcript}
              </div>
            )}

            <textarea
              rows={2}
              placeholder="Optional written thoughts or key takeaway from your voice answer..."
              value={note}
              onChange={(e) => setNote(e.target.value)}
              className="somatic-textarea"
            />
          </div>

          <button
            type="button"
            disabled={busy || startingVoice || recording || encodingVoice}
            onClick={submitMood}
            className="somatic-btn-primary"
            style={{ width: '100%' }}
          >
            {busy ? 'Saving Check-In…' : encodingVoice ? 'Preparing Voice Diary…' : voiceBase64 ? 'Save Check-In + Voice Diary' : 'Save Check-In'}
          </button>
        </div>
      </div>

      {/* RIGHT COLUMN: Emotional & Trigger Analytics + Vocal Diary History */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {/* Emotional & Trigger Analytics */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
              Emotional &amp; Trigger Analytics
            </h3>
            <span className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-muted)' }}>
              {analytics?.total_checkins ?? 0} logs · {analytics?.voice_notes_count ?? 0} voice
            </span>
          </div>

          {!analytics || analytics.total_checkins === 0 ? (
            <p style={{ fontSize: 12, color: 'var(--s-muted)', margin: 0 }}>
              Log your first check-in or voice note to unlock valence trends, top emotional triggers, and sleep/step correlations.
            </p>
          ) : (
            <>
              {/* Valence Stacked Bar */}
              <div>
                <div className="somatic-mono" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, marginBottom: 5 }}>
                  <span style={{ color: 'var(--s-sage)' }}>Pos {analytics.valence_summary.positive_pct}%</span>
                  <span style={{ color: 'var(--s-muted)' }}>Neu {analytics.valence_summary.neutral_pct}%</span>
                  <span style={{ color: 'var(--s-rust)' }}>Heavy {analytics.valence_summary.challenging_pct}%</span>
                </div>
                <div style={{ display: 'flex', height: 10, borderRadius: 99, overflow: 'hidden', background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
                  <div style={{ width: `${analytics.valence_summary.positive_pct}%`, background: 'var(--s-sage)' }} />
                  <div style={{ width: `${analytics.valence_summary.neutral_pct}%`, background: 'var(--s-muted)' }} />
                  <div style={{ width: `${analytics.valence_summary.challenging_pct}%`, background: 'var(--s-rust)' }} />
                </div>
              </div>

              {/* Mood Distribution */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--s-muted)' }}>Most Frequent States</div>
                {analytics.mood_distribution.slice(0, 5).map((item) => (
                  <div key={item.mood} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 11 }}>
                    <span style={{ width: 116, flexShrink: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {MOOD_LABEL_MAP[item.mood] ?? item.mood.replace(/_/g, ' ')}
                    </span>
                    <div style={{ flex: 1, height: 6, borderRadius: 99, background: 'var(--s-bg)', overflow: 'hidden' }}>
                      <div style={{ width: `${item.pct}%`, height: '100%', background: 'var(--s-sage)' }} />
                    </div>
                    <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', width: 46, flexShrink: 0, textAlign: 'right' }}>
                      {item.count} ({item.pct}%)
                    </span>
                  </div>
                ))}
              </div>

              {/* Top Triggers */}
              {analytics.top_triggers.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                  <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--s-muted)' }}>Top Drivers &amp; Challenging Impact</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                    {analytics.top_triggers.map((tr) => (
                      <span
                        key={tr.tag}
                        className="somatic-pill somatic-mono"
                        style={{
                          fontSize: 10,
                          borderColor: tr.challenging_pct >= 60 ? 'var(--s-rust)' : 'var(--s-border)',
                          color: tr.challenging_pct >= 60 ? 'var(--s-rust)' : 'var(--s-ink)',
                        }}
                      >
                        {tr.tag.replace(/_/g, ' ')} · {tr.count}× ({tr.challenging_pct}% heavy)
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Physiology Correlations */}
              <div className="somatic-grid-2" style={{ fontSize: 11, paddingTop: 6, borderTop: '1px solid var(--s-border)' }}>
                <div>
                  <span style={{ color: 'var(--s-muted)' }}>Avg Sleep (Positive vs Heavy):</span>
                  <div className="somatic-mono" style={{ fontWeight: 600, marginTop: 2 }}>
                    {analytics.physio_correlations.avg_sleep_positive ?? '—'}h vs {analytics.physio_correlations.avg_sleep_challenging ?? '—'}h
                  </div>
                </div>
                <div>
                  <span style={{ color: 'var(--s-muted)' }}>Avg Steps (Positive vs Heavy):</span>
                  <div className="somatic-mono" style={{ fontWeight: 600, marginTop: 2 }}>
                    {analytics.physio_correlations.avg_steps_positive?.toLocaleString() ?? '—'} vs {analytics.physio_correlations.avg_steps_challenging?.toLocaleString() ?? '—'}
                  </div>
                </div>
                <div>
                  <span style={{ color: 'var(--s-muted)' }}>Avg Water (Positive vs Heavy):</span>
                  <div className="somatic-mono" style={{ fontWeight: 600, marginTop: 2 }}>
                    {analytics.physio_correlations.avg_water_positive_l ?? '—'}L vs {analytics.physio_correlations.avg_water_challenging_l ?? '—'}L
                  </div>
                </div>
                <div>
                  <span style={{ color: 'var(--s-muted)' }}>Training Days (Pos vs Heavy):</span>
                  <div className="somatic-mono" style={{ fontWeight: 600, marginTop: 2 }}>
                    {analytics.physio_correlations.workout_day_positive_pct ?? '—'}% vs {analytics.physio_correlations.workout_day_challenging_pct ?? '—'}%
                  </div>
                </div>
              </div>
            </>
          )}
        </div>

        {/* Vocal Diary & Check-In History */}
        <div className="somatic-card">
          <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: '0 0 10px' }}>
            Vocal Diary &amp; Check-In History
          </h3>
          {historyList.length === 0 ? (
            <p style={{ fontSize: 12, color: 'var(--s-muted)', margin: 0 }}>No check-ins logged yet.</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 420, overflowY: 'auto' }}>
              {historyList.map((m) => (
                <div
                  key={m.id}
                  style={{
                    padding: 10,
                    borderRadius: 14,
                    border: '1px solid var(--s-border)',
                    background: 'var(--s-bg)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 6,
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                    <div>
                      <strong style={{ fontSize: 13 }}>
                        {MOOD_LABEL_MAP[m.mood] ?? m.mood.replace(/_/g, ' ')}
                      </strong>
                      <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginLeft: 8 }}>
                        {formatDisplayDate(m.date)}
                      </span>
                    </div>
                    {onDeleteMood && (
                      <button
                        type="button"
                        onClick={() => void onDeleteMood(m.id).catch(() => {})}
                        aria-label="Remove check-in"
                        className="somatic-chip"
                        style={{ minHeight: 36, padding: '4px 10px', color: 'var(--s-rust)', borderColor: 'var(--s-rust)' }}
                      >
                        <TrashIcon size={12} />
                      </button>
                    )}
                  </div>

                  {m.context_tags && m.context_tags.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                      {m.context_tags.map((tag) => (
                        <span key={tag} className="somatic-pill" style={{ fontSize: 9, padding: '2px 7px' }}>
                          {tag.replace(/_/g, ' ')}
                        </span>
                      ))}
                    </div>
                  )}

                  {m.guided_prompt && (
                    <div style={{ fontSize: 11, color: 'var(--s-sage)', fontStyle: 'italic' }}>
                      Prompt: &ldquo;{m.guided_prompt}&rdquo;
                    </div>
                  )}

                  {m.voice_filename && (
                    <audio
                      controls
                      preload="metadata"
                      src={`/apps/somatic/api/voice/${m.voice_filename}`}
                      style={{ width: '100%', minHeight: 48 }}
                    />
                  )}

                  {m.transcript && (
                    <div style={{ fontSize: 11, color: 'var(--s-ink)', lineHeight: 1.45 }}>
                      <strong>Voice Transcript:</strong> {m.transcript}
                    </div>
                  )}

                  {m.note && (
                    <div style={{ fontSize: 11, color: 'var(--s-muted)', lineHeight: 1.45 }}>
                      {m.note}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
