import { useEffect, useRef, useState } from 'react'
import { SomaticState, StrengthLogEntry, formatDisplayDate } from '../types'
import {
  EXERCISE_CATALOG,
  HOME_STRENGTH_DAYS,
  PROGRAM_START_DATE,
  STRETCH_ROUTINE_STEPS,
  StrengthDayPlan,
  StrengthExerciseSpec,
} from '../workoutProgram'
import { MUSCLE_LABELS } from './somatic/somaticTypes'
import CommuteStepsCard from './CommuteStepsCard'
import IntervalTimerModal from './IntervalTimerModal'
import SomaticModal from './SomaticModal'
import {
  CheckIcon,
  PauseIcon,
  PlayIcon,
  StretchIcon,
  TimerIcon,
  TrainNavIcon,
  TrashIcon,
  TrophyIcon,
} from './SomaticIcons'

interface Props {
  state: SomaticState
  onLogWorkout: (payload: Record<string, unknown>) => Promise<void>
  onLogStrength: (payload: Record<string, unknown>) => Promise<void>
  onToggleHabit: (patch: Record<string, unknown>) => Promise<void>
  onDeleteWorkout?: (id: string) => Promise<void>
}

interface SetRowDraft {
  set: number
  weightInput: string
  repsInput: string
  weight_kg: number
  reps: number
  done: boolean
}

interface ExerciseDraft {
  weightInput: string
  setsInput: string
  repsInput: string
  weight_kg: number
  sets: number
  reps: number
  rpe: number
  set_details: SetRowDraft[]
  expanded: boolean
  editingEntryId: string | null
  validationError: string | null
}

const WEEKLY_SCHEDULE: Record<number, { title: string; modality: string; dur: number; met: number; detail: string }> = {
  1: { title: 'Mon · Day 1 Strength (Heavy Bench, Back & Arms)', modality: 'day_1', dur: 33, met: 5.4, detail: '3 supersets · Bench Press, DB Row, RDL, OHP, DB Curl, Tricep Ext' },
  2: { title: 'Tue · Barcelona Commute Walk + Mobility', modality: 'zone2_mict', dur: 40, met: 4.5, detail: 'Rosselló 300 ↔ Pallars 196 (3.1–6.2 km) + 12-Step Crocodile Stretch' },
  3: { title: 'Wed · Day 2 Strength (Legs, V-Taper & Forearms)', modality: 'day_2', dur: 32, met: 5.5, detail: '3 supersets · Bulgarian Split Squat, DB Row, DB Bench, Lat Raise, Hammer Curl, Calves' },
  4: { title: 'Thu · Active Recovery Walk + TVA Core', modality: 'zone2_mict', dur: 40, met: 4.5, detail: 'Commute steps (7.5–10k) + TVA Stomach Vacuums' },
  5: { title: 'Fri · Day 3 Strength (Bench Strength, Posterior & Arms)', modality: 'day_3', dur: 34, met: 5.5, detail: '3 supersets · Bench Press, Goblet Squat, Rear-Delt Fly, Hip Thrust, DB Curl, Plank' },
  6: { title: 'Sat · Outdoor Zone 2 + 12k Steps', modality: 'outdoor_zone2', dur: 45, met: 4.5, detail: 'Outdoor walk, Barcelona waterfront route, or sport' },
  0: { title: 'Sun · Parasympathetic Recovery', modality: 'mobility_recovery', dur: 20, met: 2.5, detail: 'Zero heavy fatigue: gentle crocodile mobility + 8–10k steps' },
}

const RPE_HINTS: Record<number, string> = {
  6: 'Moderate · 4+ reps left',
  7: 'Solid · 3 reps left',
  8: 'Optimal · 2 reps left',
  9: 'Hard · 1 rep left',
  10: 'Max effort · 0 reps left',
}

const ACTIVITY_TIER_META: Record<string, { label: string; color: string; bg: string; desc: string }> = {
  sedentary: {
    label: 'Movement logged',
    color: 'var(--s-rust)',
    bg: 'rgba(163, 68, 53, 0.14)',
    desc: 'Under 3,500 steps and no commute logged — walk Carrer de Rosselló 300 ↔ Carrer de Pallars 196 (3.1 km).',
  },
  light: {
    label: 'Light Activity',
    color: 'var(--s-amber)',
    bg: 'rgba(196, 108, 39, 0.14)',
    desc: 'One commute leg or light movement reached; aim for return leg or 7,500+ total daily steps.',
  },
  active_commuter: {
    label: 'Active Commuter',
    color: 'var(--s-sage)',
    bg: 'rgba(75, 99, 68, 0.14)',
    desc: 'Solid 6.2 km Barcelona walk or 7,000+ steps — metabolic clearance engaged.',
  },
  optimal: {
    label: 'Optimal · 10k+ Cleared',
    color: 'var(--s-sage)',
    bg: 'rgba(75, 99, 68, 0.22)',
    desc: 'Full 10,000+ step longevity threshold achieved today.',
  },
}

let sharedAudioCtx: AudioContext | null = null

/** iOS Safari only allows audio created/resumed inside a user gesture: keep ONE shared context and resume it on every Start tap. */
function unlockAudio(): AudioContext | null {
  try {
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
    if (!AudioCtx) return null
    if (!sharedAudioCtx) sharedAudioCtx = new AudioCtx()
    if (sharedAudioCtx.state === 'suspended') {
      sharedAudioCtx.resume().catch(() => {})
    }
    return sharedAudioCtx
  } catch {
    return null
  }
}

function playTone(freq: number, ms: number) {
  const ctx = unlockAudio()
  if (!ctx) return
  try {
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()
    osc.frequency.value = freq
    gain.gain.value = 0.12
    osc.connect(gain)
    gain.connect(ctx.destination)
    osc.start()
    setTimeout(() => {
      try {
        osc.stop()
        osc.disconnect()
        gain.disconnect()
      } catch {
        // Already stopped
      }
    }, ms)
  } catch {
    // Ignore if audio context blocked before user gesture
  }
}

function playChimeSequence(notes: number[], stepMs = 150) {
  notes.forEach((freq, idx) => {
    setTimeout(() => playTone(freq, 170), idx * stepMs)
  })
}

function formatMMSS(totalSec: number): string {
  const s = Math.max(0, Math.floor(totalSec))
  const m = Math.floor(s / 60)
  const r = s % 60
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`
}

function formatNum(n: number): string {
  if (!Number.isFinite(n)) return '0'
  return Number.isInteger(n) ? String(n) : String(Number(n.toFixed(2)))
}

function parseDecimal(raw: string): number | null {
  const normalized = raw.trim().replace(',', '.')
  if (!normalized || normalized === '.' || normalized.endsWith('.')) {
    if (!normalized || normalized === '.') return null
  }
  const val = Number(normalized)
  if (!Number.isFinite(val) || val < 0) return null
  return Math.round(val * 100) / 100
}

function parsePositiveInt(raw: string, max?: number): number | null {
  const normalized = raw.trim()
  if (!normalized || !/^\d+$/.test(normalized)) return null
  const val = Number.parseInt(normalized, 10)
  if (!Number.isFinite(val) || val < 1) return null
  if (max !== undefined && val > max) return null
  return val
}

function summarizeSetRows(rows: SetRowDraft[], fallbackWeight: number, fallbackReps: number) {
  const weight = rows.length ? Math.max(...rows.map((r) => r.weight_kg)) : fallbackWeight
  const reps = rows.length ? rows[0].reps : fallbackReps
  return { weight, reps }
}

function buildInitialDraft(
  ex: StrengthExerciseSpec,
  refByEx: Record<string, StrengthLogEntry> | undefined,
): ExerciseDraft {
  const prev = refByEx?.[ex.id]
  const weight = prev ? prev.weight_kg : ex.defaultWeightKg
  const reps = prev ? prev.reps : ex.defaultReps
  const sets = prev ? Math.max(1, Math.min(8, prev.sets_completed)) : ex.targetSets
  const rpe = prev ? Math.max(6, Math.min(10, Math.round(prev.rpe))) : 8
  const prevDetails = prev?.set_details?.length ? prev.set_details : null
  const setDetails: SetRowDraft[] = prevDetails
    ? prevDetails.slice(0, 8).map((row, i) => ({
        set: i + 1,
        weightInput: formatNum(row.weight_kg),
        repsInput: String(Math.max(1, Math.round(row.reps))),
        weight_kg: row.weight_kg,
        reps: Math.max(1, Math.round(row.reps)),
        done: false,
      }))
    : Array.from({ length: sets }, (_, i) => ({
        set: i + 1,
        weightInput: formatNum(weight),
        repsInput: String(reps),
        weight_kg: weight,
        reps,
        done: false,
      }))
  return {
    weightInput: formatNum(weight),
    setsInput: String(setDetails.length),
    repsInput: String(reps),
    weight_kg: weight,
    sets: setDetails.length,
    reps,
    rpe,
    set_details: setDetails,
    expanded: false,
    editingEntryId: null,
    validationError: null,
  }
}

function buildDraftFromEntry(ex: StrengthExerciseSpec, entry: StrengthLogEntry): ExerciseDraft {
  const rawDetails = entry.set_details?.length
    ? entry.set_details.slice(0, 8)
    : Array.from({ length: Math.max(1, Math.min(8, entry.sets_completed)) }, (_, i) => ({
        set: i + 1,
        weight_kg: entry.weight_kg,
        reps: entry.reps,
        done: true,
      }))
  const setDetails: SetRowDraft[] = rawDetails.map((row, i) => ({
    set: i + 1,
    weightInput: formatNum(row.weight_kg),
    repsInput: String(Math.max(1, Math.round(row.reps))),
    weight_kg: row.weight_kg,
    reps: Math.max(1, Math.round(row.reps)),
    done: row.done ?? true,
  }))
  const hasVariedSets = setDetails.some(
    (row) => row.weight_kg !== setDetails[0].weight_kg || row.reps !== setDetails[0].reps,
  )
  return {
    weightInput: formatNum(entry.weight_kg),
    setsInput: String(setDetails.length),
    repsInput: String(entry.reps),
    weight_kg: entry.weight_kg,
    sets: setDetails.length,
    reps: entry.reps,
    rpe: Math.max(6, Math.min(10, Math.round(entry.rpe))),
    set_details: setDetails,
    expanded: hasVariedSets,
    editingEntryId: entry.id,
    validationError: null,
  }
}

const SESSION_SECONDS = 35 * 60
const TVA_REST_SECONDS = 20
const stretchEnds = STRETCH_ROUTINE_STEPS.reduce<number[]>((ends, step) => {
  ends.push((ends.at(-1) ?? 0) + step.durationSec)
  return ends
}, [])
const stretchTotal = stretchEnds.at(-1) ?? 0

function useCountdown(initialSeconds: number, onComplete: () => void) {
  const [secondsLeft, setSecondsLeft] = useState(initialSeconds)
  const [running, setRunning] = useState(false)
  const deadline = useRef<number | null>(null)
  const remainingMs = useRef(initialSeconds * 1000)
  const completeRef = useRef(onComplete)
  useEffect(() => { completeRef.current = onComplete }, [onComplete])

  useEffect(() => {
    if (!running) return
    const tick = () => {
      if (deadline.current === null) return
      remainingMs.current = Math.max(0, deadline.current - Date.now())
      setSecondsLeft(Math.ceil(remainingMs.current / 1000))
      if (remainingMs.current === 0) {
        deadline.current = null
        setRunning(false)
        completeRef.current()
      }
    }
    const interval = setInterval(tick, 250)
    document.addEventListener('visibilitychange', tick)
    return () => {
      clearInterval(interval)
      document.removeEventListener('visibilitychange', tick)
    }
  }, [running])

  return {
    secondsLeft,
    running,
    reset(seconds: number, start = false) {
      remainingMs.current = seconds * 1000
      deadline.current = start ? Date.now() + remainingMs.current : null
      setSecondsLeft(seconds)
      setRunning(start)
    },
    toggle() {
      if (deadline.current !== null) {
        remainingMs.current = Math.max(0, deadline.current - Date.now())
        deadline.current = null
        setSecondsLeft(Math.ceil(remainingMs.current / 1000))
        setRunning(false)
      } else if (remainingMs.current > 0) {
        deadline.current = Date.now() + remainingMs.current
        setRunning(true)
      }
    },
  }
}

export default function TrainView({ state, onLogWorkout, onLogStrength, onToggleHabit, onDeleteWorkout }: Props) {
  const [section, setSection] = useState<'sport' | 'strength' | 'routine'>('sport')
  const [savingActivity, setSavingActivity] = useState(false)
  const protocolWeek = state.profile.protocol_week
  const muscleStatus = state.diagnostics.muscle_activation_map ?? {}
  const weeklyMetMin = state.diagnostics.weekly_met_min
  const habitToday = state.habits_14d.find((h) => h.date === state.today)
  const strengthProg = state.strength_progress

  const dayIdx = new Date(`${state.today}T12:00:00`).getDay()
  const resolvedDayIdx = Number.isNaN(dayIdx) ? new Date().getDay() : dayIdx
  const todayPlan = WEEKLY_SCHEDULE[resolvedDayIdx]

  // Default Strength Split Day selector (Mon=day_1, Wed=day_2, Fri=day_3)
  const defaultSplitDay: StrengthDayPlan['id'] =
    resolvedDayIdx === 3 ? 'day_2' : resolvedDayIdx === 5 ? 'day_3' : 'day_1'
  const [activeDayId, setActiveDayId] = useState<StrengthDayPlan['id']>(defaultSplitDay)
  useEffect(() => {
    setActiveDayId(defaultSplitDay)
  }, [defaultSplitDay])

  const activeDayPlan = HOME_STRENGTH_DAYS.find((d) => d.id === activeDayId) ?? HOME_STRENGTH_DAYS[0]

  // Per-exercise strength draft state seeded from prev_by_exercise (fallback last_by_exercise)
  const [drafts, setDrafts] = useState<Record<string, ExerciseDraft>>({})
  const [loggingExId, setLoggingExId] = useState<string | null>(null)
  const [missingArt, setMissingArt] = useState<Record<string, boolean>>({})
  const [confirmDeleteLogId, setConfirmDeleteLogId] = useState<string | null>(null)
  const [deletingLogId, setDeletingLogId] = useState<string | null>(null)
  const [recentlySaved, setRecentlySaved] = useState<Record<string, { mode: 'logged' | 'updated'; summary: string }>>({})
  const savedTimersRef = useRef<Record<string, number>>({})

  useEffect(() => {
    const timers = savedTimersRef.current
    return () => {
      Object.values(timers).forEach((id) => window.clearTimeout(id))
    }
  }, [])

  const lastMapRef = useRef<Record<string, { id: string }>>({})

  useEffect(() => {
    const refMap = strengthProg?.last_by_exercise ?? {}
    const previousLastMap = lastMapRef.current
    setDrafts((prev) => {
      const next: Record<string, ExerciseDraft> = { ...prev }
      for (const d of HOME_STRENGTH_DAYS) {
        for (const ss of d.supersets) {
          for (const ex of ss.exercises) {
            const key = `${d.id}:${ex.id}`
            if (prev[key]?.editingEntryId) continue
            const changed = !prev[key] || refMap[ex.id]?.id !== previousLastMap[ex.id]?.id
            if (changed) next[key] = buildInitialDraft(ex, refMap)
          }
        }
      }
      return next
    })
    lastMapRef.current = refMap
  }, [strengthProg?.last_by_exercise])

  const sessionTimer = useCountdown(SESSION_SECONDS, () => playChimeSequence([587, 784, 988], 160))
  const restTimer = useCountdown(0, () => playChimeSequence([660, 880], 140))
  const { secondsLeft: sessionSecLeft, running: sessionRunning } = sessionTimer
  const { secondsLeft: restSecLeft, running: restRunning } = restTimer

  const [selectedExId, setSelectedExId] = useState('zone2_incline')
  const [exDuration, setExDuration] = useState(EXERCISE_CATALOG.find(ex => ex.id === 'zone2_incline')!.default_min)
  const [showStretchChecklist, setShowStretchChecklist] = useState(false)
  const [lightboxImage, setLightboxImage] = useState<{ src: string; title: string } | null>(null)

  const [stretchModalOpen, setStretchModalOpen] = useState(false)
  const [tvaModalOpen, setTvaModalOpen] = useState(false)
  const completion = useRef<{ stretch?: Promise<void>; tva?: Promise<void> }>({})
  const logCompletion = (name: 'stretch' | 'tva', payload: Record<string, unknown>) => {
    const current = completion.current
    current[name] ??= onToggleHabit(payload).catch((error: unknown) => {
      delete current[name]
      throw error
    })
    return current[name]
  }
  const logStretch = () => logCompletion('stretch', {
    morning_stretch_done: 1,
    stretch_steps: STRETCH_ROUTINE_STEPS.map((step) => step.label),
  })
  const logTva = () => logCompletion('tva', { tva_vacuums_done: 1 })

  const stretchTimer = useCountdown(stretchTotal, () => {
    playChimeSequence([523, 659, 784, 1046], 150)
    void logStretch().catch(() => {})
  })
  const stretchElapsed = stretchTotal - stretchTimer.secondsLeft
  const nextStretchIndex = stretchEnds.findIndex((end) => end > stretchElapsed)
  const stretchStepIdx = nextStretchIndex === -1 ? stretchEnds.length - 1 : nextStretchIndex
  const stretchSecLeft = stretchEnds[stretchStepIdx] - stretchElapsed
  const stretchRunning = stretchTimer.running
  const lastStretchStep = useRef(0)
  useEffect(() => {
    if (stretchRunning && lastStretchStep.current !== stretchStepIdx) playChimeSequence([587, 880], 130)
    lastStretchStep.current = stretchStepIdx
  }, [stretchStepIdx, stretchRunning])

  const tvaHoldSec = protocolWeek >= 3 ? 35 : 20
  const tvaRounds = protocolWeek >= 3 ? 5 : 4
  const tvaCycleSeconds = tvaHoldSec + TVA_REST_SECONDS
  const tvaTotal = tvaRounds * tvaCycleSeconds - TVA_REST_SECONDS
  const tvaTimer = useCountdown(tvaTotal, () => {
    playChimeSequence([523, 784, 1046], 150)
    void logTva().catch(() => {})
  })
  const tvaElapsed = tvaModalOpen ? Math.max(0, tvaTotal - tvaTimer.secondsLeft) : 0
  const tvaRound = Math.min(tvaRounds, 1 + Math.floor(tvaElapsed / tvaCycleSeconds))
  const tvaRoundElapsed = tvaElapsed - (tvaRound - 1) * tvaCycleSeconds
  const tvaPhase = tvaRoundElapsed < tvaHoldSec || tvaTimer.secondsLeft === 0 ? 'work' : 'rest'
  const tvaSecLeft = (tvaPhase === 'work' ? tvaHoldSec : tvaCycleSeconds) - tvaRoundElapsed
  const tvaRunning = tvaTimer.running
  const lastTvaPhase = useRef(tvaPhase)
  useEffect(() => {
    if (tvaRunning && lastTvaPhase.current !== tvaPhase) playTone(tvaPhase === 'rest' ? 520 : 780, 200)
    lastTvaPhase.current = tvaPhase
  }, [tvaPhase, tvaRunning])

  const wakeLockRef = useRef<WakeLockSentinel | null>(null)

  const acquireWakeLock = async () => {
    try {
      if ('wakeLock' in navigator && !wakeLockRef.current) {
        wakeLockRef.current = await navigator.wakeLock.request('screen')
      }
    } catch {
      // Optional on unsupported browsers
    }
  }

  const releaseWakeLock = () => {
    if (wakeLockRef.current) {
      wakeLockRef.current.release().catch(() => {})
      wakeLockRef.current = null
    }
  }

  useEffect(() => {
    return () => releaseWakeLock()
  }, [])

  // Wake Lock lifecycle: held only while a timer/modal is active, re-acquired after iOS drops it on screen lock / tab switch.
  const anyTimerActive = sessionRunning || restRunning || stretchModalOpen || tvaModalOpen
  useEffect(() => {
    if (!anyTimerActive) {
      releaseWakeLock()
      return
    }
    void acquireWakeLock()
    const onVisibility = () => {
      if (document.visibilityState === 'visible') {
        wakeLockRef.current = null
        void acquireWakeLock()
      }
    }
    document.addEventListener('visibilitychange', onVisibility)
    return () => document.removeEventListener('visibilitychange', onVisibility)
  }, [anyTimerActive])

  const openGuidedStretch = () => {
    unlockAudio()
    delete completion.current.stretch
    lastStretchStep.current = 0
    stretchTimer.reset(stretchTotal, true)
    setStretchModalOpen(true)
    playTone(780, 150)
  }

  const closeGuidedStretch = () => {
    stretchTimer.reset(stretchTotal)
    setStretchModalOpen(false)
  }

  const jumpStretchStep = (idx: number) => {
    const index = Math.max(0, Math.min(stretchEnds.length - 1, idx))
    lastStretchStep.current = index
    stretchTimer.reset(stretchTotal - (stretchEnds[index - 1] ?? 0), stretchRunning)
  }

  const finishGuidedStretchNow = async () => {
    if (stretchRunning) stretchTimer.toggle()
    if (!completion.current.stretch) playChimeSequence([523, 659, 784], 140)
    await logStretch()
    closeGuidedStretch()
  }

  const openTvaModal = () => {
    unlockAudio()
    delete completion.current.tva
    lastTvaPhase.current = 'work'
    tvaTimer.reset(tvaTotal, true)
    setTvaModalOpen(true)
    playTone(780, 150)
  }

  const closeTvaModal = () => {
    tvaTimer.reset(tvaTotal)
    setTvaModalOpen(false)
  }

  const startRestTimer = (seconds: number) => {
    unlockAudio()
    restTimer.reset(seconds, true)
    playTone(640, 110)
  }

  const startSessionTimer = () => {
    unlockAudio()
    if (sessionSecLeft === 0) sessionTimer.reset(SESSION_SECONDS, true)
    else sessionTimer.toggle()
  }

  const updateExerciseDraft = (exId: string, updater: (cur: ExerciseDraft) => ExerciseDraft) => {
    setDrafts((prev) => {
      const key = `${activeDayPlan.id}:${exId}`
      const cur = prev[key]
      if (!cur) return prev
      return { ...prev, [key]: updater(cur) }
    })
  }

  const syncSetCount = (cur: ExerciseDraft, nextSets: number, setsInputStr?: string): ExerciseDraft => {
    const count = Math.max(1, Math.min(8, Math.round(nextSets)))
    const details: SetRowDraft[] = Array.from({ length: count }, (_, i) => {
      const existing = cur.set_details[i]
      if (existing) return { ...existing, set: i + 1 }
      return {
        set: i + 1,
        weightInput: formatNum(cur.weight_kg),
        repsInput: String(cur.reps),
        weight_kg: cur.weight_kg,
        reps: cur.reps,
        done: false,
      }
    })
    return {
      ...cur,
      sets: count,
      setsInput: setsInputStr ?? String(count),
      set_details: details,
      validationError: null,
    }
  }

  const startEditingEntry = (ex: StrengthExerciseSpec, entry: StrengthLogEntry) => {
    setConfirmDeleteLogId(null)
    const key = `${activeDayPlan.id}:${ex.id}`
    setDrafts((prev) => ({
      ...prev,
      [key]: buildDraftFromEntry(ex, entry),
    }))
  }

  const cancelEditingEntry = (ex: StrengthExerciseSpec) => {
    const key = `${activeDayPlan.id}:${ex.id}`
    const refMap = strengthProg?.last_by_exercise ?? {}
    setDrafts((prev) => ({
      ...prev,
      [key]: buildInitialDraft(ex, refMap),
    }))
  }

  const handleLogStrengthExercise = async (ex: StrengthExerciseSpec) => {
    const key = `${activeDayPlan.id}:${ex.id}`
    const draft = drafts[key]
    if (!draft || loggingExId !== null) return

    const parsedWeight = parseDecimal(draft.weightInput)
    const parsedSets = parsePositiveInt(draft.setsInput, 8)
    const parsedReps = parsePositiveInt(draft.repsInput, 1000)

    if (parsedWeight === null || parsedSets === null || parsedReps === null) {
      updateExerciseDraft(ex.id, (cur) => ({
        ...cur,
        validationError: 'Enter valid weight (≥ 0), sets (1–8), and reps (≥ 1).',
      }))
      return
    }

    const validatedRows: SetRowDraft[] = []
    for (const row of draft.set_details) {
      const rowW = parseDecimal(row.weightInput)
      const rowR = parsePositiveInt(row.repsInput, 1000)
      if (rowW === null || rowR === null) {
        updateExerciseDraft(ex.id, (cur) => ({
          ...cur,
          validationError: `Set ${row.set} needs a valid weight and reps.`,
        }))
        return
      }
      validatedRows.push({
        ...row,
        weight_kg: rowW,
        reps: rowR,
        weightInput: formatNum(rowW),
        repsInput: String(rowR),
      })
    }

    const checkedRows = validatedRows.filter((s) => s.done)
    const useCheckedOnly =
      draft.expanded &&
      !draft.editingEntryId &&
      checkedRows.length > 0 &&
      checkedRows.length < validatedRows.length
    const rowsToSave = (useCheckedOnly ? checkedRows : validatedRows).map((r, idx) => ({
      set: idx + 1,
      weight_kg: r.weight_kg,
      reps: r.reps,
      done: true,
    }))

    const payloadWeight = rowsToSave.length
      ? Math.max(...rowsToSave.map((s) => s.weight_kg))
      : parsedWeight
    const payloadReps = rowsToSave.length ? rowsToSave[0].reps : parsedReps
    const payloadSets = rowsToSave.length || parsedSets
    const isUpdate = Boolean(draft.editingEntryId)

    setLoggingExId(ex.id)
    updateExerciseDraft(ex.id, (cur) => ({ ...cur, validationError: null }))
    try {
      await onLogStrength({
        entry_id: draft.editingEntryId ?? undefined,
        workout_day: activeDayPlan.id,
        exercise_id: ex.id,
        exercise_name: ex.name,
        target_muscles: [...ex.primary_muscles, ...ex.secondary_muscles],
        sets_completed: payloadSets,
        reps: payloadReps,
        weight_kg: payloadWeight,
        rpe: draft.rpe,
        set_details: rowsToSave,
        is_timed_sec: ex.isTimedSec ? true : undefined,
        duration_min: ex.defaultMin,
        met_value: ex.met,
      })
      playTone(880, 150)

      const unit = ex.isTimedSec ? 's' : ''
      const weightLabel = payloadWeight > 0 ? `${formatNum(payloadWeight)} kg` : 'BW'
      const summary = `${payloadSets}×${payloadReps}${unit} @ ${weightLabel} · RPE ${draft.rpe}`
      setRecentlySaved((prev) => ({ ...prev, [ex.id]: { mode: isUpdate ? 'updated' : 'logged', summary } }))
      if (savedTimersRef.current[ex.id]) window.clearTimeout(savedTimersRef.current[ex.id])
      savedTimersRef.current[ex.id] = window.setTimeout(() => {
        setRecentlySaved((prev) => {
          const copy = { ...prev }
          delete copy[ex.id]
          return copy
        })
      }, 3500)

      const existingSetsToday = (strengthProg?.today_logs ?? [])
        .filter((l) => l.exercise_id === ex.id && l.workout_day === activeDayPlan.id)
        .reduce((sum, l) => sum + l.sets_completed, 0)
      const remainingSets = !isUpdate ? Math.max(0, ex.targetSets - (existingSetsToday + payloadSets)) : 0
      const nextSetCount = remainingSets > 0 ? remainingSets : Math.max(1, Math.min(8, ex.targetSets))
      const nextRows: SetRowDraft[] = Array.from({ length: nextSetCount }, (_, i) => ({
        set: i + 1,
        weightInput: formatNum(payloadWeight),
        repsInput: String(payloadReps),
        weight_kg: payloadWeight,
        reps: payloadReps,
        done: false,
      }))
      setDrafts((prev) => ({
        ...prev,
        [key]: {
          weightInput: formatNum(payloadWeight),
          setsInput: String(nextSetCount),
          repsInput: String(payloadReps),
          weight_kg: payloadWeight,
          sets: nextSetCount,
          reps: payloadReps,
          rpe: draft.rpe,
          set_details: nextRows,
          expanded: false,
          editingEntryId: null,
          validationError: null,
        },
      }))
    } catch {
      // App displays the mutation error.
    } finally {
      setLoggingExId(null)
    }
  }

  const selectedEx = EXERCISE_CATALOG.find((e) => e.id === selectedExId) ?? EXERCISE_CATALOG[0]

  const stretchStepsDone = habitToday?.stretch_steps ?? []
  const morningStretchDone = Boolean(habitToday?.morning_stretch_done)
  const commuteToWork = Boolean(habitToday?.commute_to_work)
  const commuteToHome = Boolean(habitToday?.commute_to_home)
  const commuteKm = state.diagnostics.commute_km ?? ((commuteToWork ? 3.1 : 0) + (commuteToHome ? 3.1 : 0))
  const tierKey = state.diagnostics.activity_tier ?? 'sedentary'
  const tierMeta = ACTIVITY_TIER_META[tierKey] ?? ACTIVITY_TIER_META.sedentary

  const toggleStretchStep = async (stepLabel: string) => {
    const nextSteps = stretchStepsDone.includes(stepLabel)
      ? stretchStepsDone.filter((s) => s !== stepLabel)
      : [...stretchStepsDone, stepLabel]
    const allDone = nextSteps.length >= STRETCH_ROUTINE_STEPS.length
    await onToggleHabit({
      stretch_steps: nextSteps,
      morning_stretch_done: allDone ? 1 : 0,
    })
  }

  const toggleFullMorningStretch = async () => {
    const nextDone = !morningStretchDone
    await onToggleHabit({
      morning_stretch_done: nextDone ? 1 : 0,
      stretch_steps: nextDone ? STRETCH_ROUTINE_STEPS.map((s) => s.label) : [],
    })
  }

  const clampedMet = Math.min(1650, Math.max(0, weeklyMetMin))
  const markerT = clampedMet / 1650
  const markerX = 20 + markerT * 220
  const markerY = (1 - markerT) * (1 - markerT) * 22 + 2 * (1 - markerT) * markerT * 88 + markerT * markerT * 42

  const metZoneText =
    weeklyMetMin >= 1420
      ? 'Overtraining Ceiling (>1,420) — scale intensity down'
      : weeklyMetMin >= 430
        ? 'Optimal Fat-Loss & Metabolic Zone (430–1,420)'
        : 'Below Weekly Threshold (<430) — add Strength or Commute steps'

  const benchGoal = strengthProg?.goals.bench_press ?? {
    start_kg: 42,
    home_cap_kg: 50,
    target_kg: 100,
    current_kg: 42,
    pct: 0,
    absolute_pct: 42,
    home_cap_reached: false,
  }
  const curlGoal = strengthProg?.goals.db_bicep_curl ?? {
    start_kg: 10,
    target_kg: 25,
    current_kg: 10,
    pct: 0,
    absolute_pct: 40,
  }
  const todayLogs = strengthProg?.today_logs ?? []
  const todayLogsByDayEx = new Map<string, StrengthLogEntry[]>()
  for (const log of todayLogs) {
    const dayKey = `${log.workout_day}:${log.exercise_id}`
    const list = todayLogsByDayEx.get(dayKey)
    if (list) list.push(log)
    else todayLogsByDayEx.set(dayKey, [log])
  }
  const getDayStats = (day: StrengthDayPlan) => {
    let targetSets = 0
    let loggedSets = 0
    let completedEx = 0
    let partialEx = 0
    let totalEx = 0
    for (const ss of day.supersets) {
      for (const ex of ss.exercises) {
        totalEx += 1
        targetSets += ex.targetSets
        const exSets = (todayLogsByDayEx.get(`${day.id}:${ex.id}`) ?? []).reduce((sum, l) => sum + l.sets_completed, 0)
        loggedSets += Math.min(ex.targetSets, exSets)
        if (exSets >= ex.targetSets) completedEx += 1
        else if (exSets > 0) partialEx += 1
      }
    }
    const pct = targetSets > 0 ? Math.min(100, Math.round((loggedSets / targetSets) * 100)) : 0
    return { targetSets, loggedSets, completedEx, partialEx, totalEx, pct }
  }
  const activeDayStats = getDayStats(activeDayPlan)

  const todayWorkouts = state.workouts_14d.filter((w) => w.date === state.today)
  const tvaDoneToday = Boolean(habitToday?.tva_vacuums_done)
  const commuteOrStepsDone =
    (commuteToWork && commuteToHome) || (habitToday?.steps_count ?? 0) >= 7500
  const routineCompletedCount =
    (morningStretchDone ? 1 : 0) + (tvaDoneToday ? 1 : 0) + (commuteOrStepsDone ? 1 : 0)
  const routinePct = Math.round((routineCompletedCount / 3) * 100)
  const stretchStepPct = Math.min(
    100,
    Math.round(((morningStretchDone ? STRETCH_ROUTINE_STEPS.length : stretchStepsDone.length) / STRETCH_ROUTINE_STEPS.length) * 100),
  )
  const weeklyMetPct = Math.min(100, Math.round((weeklyMetMin / 1100) * 100))

  const activeStretchStep = STRETCH_ROUTINE_STEPS[stretchStepIdx] ?? STRETCH_ROUTINE_STEPS[0]
  const nextStretchStep = STRETCH_ROUTINE_STEPS[stretchStepIdx + 1] ?? null

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="somatic-section-tabs" aria-label="Activity type">
        {(['sport', 'strength', 'routine'] as const).map((id, i) => <button key={id} aria-pressed={section === id} onClick={() => setSection(id)}>
          {['Log sport', 'Strength', 'Mobility'][i]}
        </button>)}
      </div>
      {section === 'sport' && <>
          {/* Additional Strength / Sport Quick Logger */}
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <TrainNavIcon size={17} />
                <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                  Log an activity
                </h3>
              </div>

            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.8fr) minmax(0, 1fr)', gap: 8 }}>
              <label className="somatic-field-grow">
                <span className="somatic-field-label">Exercise or Sport</span>
                <select
                  value={selectedEx.id}
                  onChange={(e) => {
                    const ex = EXERCISE_CATALOG.find((x) => x.id === e.target.value)
                    setSelectedExId(e.target.value)
                    if (ex) setExDuration(ex.default_min)
                  }}
                  className="somatic-select"
                >
                  {EXERCISE_CATALOG.map((ex) => (
                    <option key={ex.id} value={ex.id}>
                      {ex.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="somatic-field-grow">
                <span className="somatic-field-label">Duration (min)</span>
                <input
                  type="number"
                  inputMode="numeric"
                  min={1} max={1440}
                  value={exDuration || ''}
                  onChange={(e) => {
                    const minutes = Math.round(e.target.valueAsNumber)
                    setExDuration(Number.isFinite(minutes) ? minutes : 0)
                  }}
                  className="somatic-input somatic-mono"
                />
              </label>
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
              {selectedEx.primary_muscles.map((m) => (
                <span key={m} className="somatic-pill somatic-pill-sage" style={{ fontSize: 10 }}>
                  Primary: {MUSCLE_LABELS[m]}
                </span>
              ))}
              {selectedEx.secondary_muscles.map((m) => (
                <span key={m} className="somatic-pill" style={{ fontSize: 10 }}>
                  {MUSCLE_LABELS[m]}
                </span>
              ))}
            </div>

            <button
              type="button"
              disabled={savingActivity || exDuration < 1 || exDuration > 1440}
              onClick={async () => {
                setSavingActivity(true)
                try {
                  await onLogWorkout({
                    modality: selectedEx.modality, exercise_id: selectedEx.id,
                    target_muscles: [...selectedEx.primary_muscles, ...selectedEx.secondary_muscles],
                    duration_min: exDuration, met_value: selectedEx.met, completed: true,
                  })
                } catch { /* The diary displays the error. */ }
                finally { setSavingActivity(false) }
              }}
              className="somatic-btn-primary"
              style={{ width: '100%' }}
            >
              {savingActivity ? 'Saving…' : 'Save activity'}
            </button>

          </div>
          {/* Today's Scheduled Training Split */}
          <div className="somatic-card">
            <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--s-muted)' }}>
              Today&apos;s Scheduled Plan
            </div>
            <h3 className="somatic-serif" style={{ fontSize: 18, fontWeight: 600, margin: '4px 0 0' }}>{todayPlan.title}</h3>
            <p style={{ fontSize: 12, color: 'var(--s-muted)', margin: '6px 0 0', lineHeight: 1.5 }}>{todayPlan.detail}</p>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginTop: 12, gap: 8 }}>
              <span className="somatic-mono" style={{ fontSize: 12, color: 'var(--s-sage)', fontWeight: 600 }}>
                {todayPlan.dur} min · {todayPlan.met} METs ({Math.round(todayPlan.dur * todayPlan.met)} MET-min)
              </span>
              {todayPlan.modality.startsWith('day_') ? (
                <button type="button" className="somatic-btn" onClick={() => setSection('strength')}>
                  {(strengthProg?.today_logs ?? []).some((log) => log.workout_day === todayPlan.modality) ? 'Logged via Strength Split' : 'Open strength routine'}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() =>
                    onLogWorkout({
                      modality: todayPlan.modality,
                      duration_min: todayPlan.dur,
                      met_value: todayPlan.met,
                      completed: true,
                    }).catch(() => {})
                  }
                  className="somatic-btn-primary"
                  style={{ borderRadius: 999, padding: '8px 16px', fontSize: 12 }}
                >
                  Log planned session
                </button>
              )}
            </div>
          </div>

          {/* Today's Recorded Activities */}
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
              <span style={{ fontSize: 13, fontWeight: 600 }}>Recorded today ({formatDisplayDate(state.today)})</span>
              <span className={`somatic-status-pill somatic-mono ${todayWorkouts.length > 0 ? 'somatic-status-pill--complete' : 'somatic-status-pill--pending'}`}>
                {todayWorkouts.length > 0 ? `${todayWorkouts.length} session${todayWorkouts.length === 1 ? '' : 's'}` : 'None yet'}
              </span>
            </div>
            {todayWorkouts.length === 0 ? (
              <div style={{ fontSize: 12, color: 'var(--s-muted)' }}>
                No activities recorded yet today. Save an activity above or open the Strength tab.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {todayWorkouts.map((w) => {
                  const exList = w.exercises ?? []
                  const label = exList.length > 1
                    ? `${w.modality.replace('_', ' ').toUpperCase()} · ${exList.length} exercises`
                    : exList[0]?.name
                      ? `${exList[0].name} · ${exList[0].sets ?? 3}×${exList[0].reps ?? 8}${exList[0].weight_kg ? ` @ ${exList[0].weight_kg} kg` : ''}`
                      : EXERCISE_CATALOG.find((e) => e.id === w.exercise_id)?.name ?? w.modality.replaceAll('_', ' ')
                  return (
                    <div key={w.id} className="somatic-alt-row" style={{ fontSize: 12 }}>
                      <span style={{ minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontWeight: 500 }}>
                        {label}
                      </span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                        <span className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-sage)', fontWeight: 600 }}>
                          {w.duration_min} min · +{Math.round(w.met_minutes)} MET-m
                        </span>
                        {onDeleteWorkout && (
                          <button
                            type="button"
                            onClick={() => void onDeleteWorkout(w.id).catch(() => {})}
                            aria-label={`Remove ${label}`}
                            className="somatic-chip"
                            style={{ minHeight: 32, padding: '2px 7px', color: 'var(--s-rust)', borderColor: 'var(--s-rust)' }}
                          >
                            <TrashIcon size={12} />
                          </button>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

      </>}
      {/* TOP DEDICATED SECTION: 3x/Week Max 35-Min Strength & Muscle Split */}
      {section === 'strength' && <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <TrainNavIcon size={18} />
            <div>
              <h2 className="somatic-serif" style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>
                Home strength program
              </h2>
              <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 2 }}>
                Bench Press (up to 50 kg at home) + 2 Adjustable Dumbbells · Starts Mon {formatDisplayDate(PROGRAM_START_DATE)}
              </div>
            </div>
          </div>
          <span className="somatic-pill somatic-pill-sage somatic-mono" style={{ fontSize: 10 }}>
            Mon / Wed / Fri · Superset Format
          </span>
        </div>

        {/* Strength Goal Progress Strip: 42->100 kg Bench & 10->25 kg DB Curl (Stacks 1-col on iPhone, 2-col on desktop) */}
        <div className="somatic-grid-responsive-2">
          <div style={{ padding: 12, borderRadius: 14, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12, fontWeight: 600 }}>
                <TrophyIcon size={14} />
                Bench Press Goal
              </span>
              <span className="somatic-mono" style={{ fontSize: 12, fontWeight: 700, color: 'var(--s-sage)' }}>
                {benchGoal.current_kg} / 100 kg
              </span>
            </div>
            <div style={{ position: 'relative', height: 8, borderRadius: 99, background: 'var(--s-surface)', border: '1px solid var(--s-border)', marginTop: 8, overflow: 'hidden' }}>
              <div style={{ width: `${benchGoal.absolute_pct}%`, height: '100%', background: 'var(--s-sage)', borderRadius: 99 }} />
              <div
                title="50 kg home bench plate cap"
                style={{ position: 'absolute', left: '50%', top: 0, bottom: 0, width: 2, background: 'var(--s-amber)' }}
              />
            </div>
            <div className="somatic-mono" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--s-muted)', marginTop: 5 }}>
              <span>Start 42 kg</span>
              <span style={{ color: 'var(--s-amber)' }}>50 kg Home Cap</span>
              <span>Goal 100 kg</span>
            </div>
          </div>

          <div style={{ padding: 12, borderRadius: 14, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12, fontWeight: 600 }}>
                <TrophyIcon size={14} />
                Dumbbell Curl Goal
              </span>
              <span className="somatic-mono" style={{ fontSize: 12, fontWeight: 700, color: 'var(--s-sage)' }}>
                {curlGoal.current_kg} / 25 kg
              </span>
            </div>
            <div style={{ position: 'relative', height: 8, borderRadius: 99, background: 'var(--s-surface)', border: '1px solid var(--s-border)', marginTop: 8, overflow: 'hidden' }}>
              <div style={{ width: `${curlGoal.absolute_pct}%`, height: '100%', background: 'var(--s-sage)', borderRadius: 99 }} />
            </div>
            <div className="somatic-mono" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--s-muted)', marginTop: 5 }}>
              <span>Start 10 kg</span>
              <span>{curlGoal.pct}% of climb</span>
              <span>Goal 25 kg</span>
            </div>
          </div>
        </div>

        {/* Consolidated 2-Row Day Selector + 35-Min Session Countdown & Rest Timer */}
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: 8,
            padding: 10,
            borderRadius: 16,
            border: '1px solid var(--s-border)',
            background: 'var(--s-bg)',
          }}
        >
          <div className="somatic-seg-3">
            {HOME_STRENGTH_DAYS.map((day) => {
              const active = day.id === activeDayId
              const dStats = getDayStats(day)
              const hasWork = dStats.completedEx > 0 || dStats.partialEx > 0
              return (
                <button
                  key={day.id}
                  type="button"
                  onClick={() => setActiveDayId(day.id)}
                  className={`somatic-seg-btn ${active ? 'somatic-seg-btn-active' : ''}`}
                >
                  <span>{day.shortLabel}</span>
                  {hasWork && (
                    <span className="somatic-mono" style={{ fontSize: 10, opacity: 0.9 }}>
                      {dStats.completedEx === dStats.totalEx ? '✓' : `${dStats.completedEx}/${dStats.totalEx}`}
                    </span>
                  )}
                </button>
              )
            })}
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
            {/* 35-min session timer */}
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 10px', borderRadius: 999, border: '1px solid var(--s-border)', background: 'var(--s-surface)' }}>
              <TimerIcon size={14} />
              <span
                className="somatic-mono"
                style={{
                  fontSize: 14,
                  fontWeight: 700,
                  color: sessionSecLeft <= 300 && sessionRunning ? 'var(--s-amber)' : 'var(--s-ink)',
                }}
              >
                {formatMMSS(sessionSecLeft)}
              </span>
              <button
                type="button"
                onClick={startSessionTimer}
                className="somatic-chip"
                style={{ minHeight: 36, padding: '2px 9px', fontSize: 11, color: 'var(--s-sage)', borderColor: 'var(--s-sage)', fontWeight: 600 }}
              >
                {sessionRunning ? <PauseIcon size={10} /> : <PlayIcon size={10} />}
                {sessionRunning ? 'Pause' : 'Go'}
              </button>
              <button
                type="button"
                onClick={() => sessionTimer.reset(SESSION_SECONDS)}
                className="somatic-chip"
                style={{ minHeight: 36, padding: '2px 8px', fontSize: 10 }}
              >
                Reset
              </button>
            </div>

            {/* 60s / 90s Rest timer */}
            {restRunning || restSecLeft > 0 ? (
              <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 10px', borderRadius: 999, border: '1px solid var(--s-sage)', background: 'rgba(75, 99, 68, 0.14)' }}>
                <span className="somatic-mono" style={{ fontSize: 13, fontWeight: 700, color: 'var(--s-sage)' }}>
                  Rest {formatMMSS(restSecLeft)}
                </span>
                <button
                  type="button"
                  onClick={() => restTimer.reset(0)}
                  className="somatic-chip"
                  style={{ minHeight: 36, padding: '2px 8px', fontSize: 10 }}
                >
                  Stop
                </button>
              </div>
            ) : (
              <div style={{ display: 'inline-flex', gap: 5 }}>
                <button type="button" onClick={() => startRestTimer(60)} className="somatic-chip" style={{ minHeight: 36, fontSize: 11, color: 'var(--s-ink)' }}>
                  60s Rest
                </button>
                <button type="button" onClick={() => startRestTimer(90)} className="somatic-chip" style={{ minHeight: 36, fontSize: 11, color: 'var(--s-ink)' }}>
                  90s Rest
                </button>
              </div>
            )}
          </div>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
          <div style={{ fontSize: 12, color: 'var(--s-muted)', flex: 1, minWidth: 200 }}>
            <strong style={{ color: 'var(--s-ink)' }}>{activeDayPlan.title}</strong> — {activeDayPlan.subtitle}
          </div>
          <button
            type="button"
            onClick={() => setLightboxImage({ src: activeDayPlan.posterUrl, title: activeDayPlan.title })}
            className="somatic-chip"
            style={{ minHeight: 36, fontSize: 11, borderColor: 'var(--s-sage)', color: 'var(--s-sage)', fontWeight: 600 }}
          >
            Full Day Poster
          </button>
        </div>

        {/* Workout Day Progress Bar + 6-Exercise Overview Chips */}
        <div
          style={{
            padding: 12,
            borderRadius: 14,
            border: '1px solid var(--s-border)',
            background: 'var(--s-bg)',
            display: 'flex',
            flexDirection: 'column',
            gap: 8,
          }}
        >
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
            <span style={{ fontSize: 12, fontWeight: 700 }}>
              Workout Progress · {activeDayStats.completedEx}/{activeDayStats.totalEx} exercises complete
            </span>
            <span className="somatic-mono" style={{ fontSize: 12, fontWeight: 700, color: activeDayStats.pct >= 100 ? 'var(--s-sage)' : 'var(--s-ink)' }}>
              {activeDayStats.loggedSets}/{activeDayStats.targetSets} sets ({activeDayStats.pct}%)
            </span>
          </div>
          <div
            role="progressbar"
            aria-label={`${activeDayPlan.shortLabel} workout progress`}
            aria-valuemin={0}
            aria-valuemax={activeDayStats.targetSets}
            aria-valuenow={activeDayStats.loggedSets}
            className="somatic-progress-track"
            style={{ height: 9 }}
          >
            <div
              className={`somatic-progress-fill ${activeDayStats.pct >= 100 ? 'somatic-progress-fill--complete' : ''}`}
              style={{ width: `${activeDayStats.pct}%` }}
            />
          </div>
          <div className="somatic-day-summary-chips">
            {activeDayPlan.supersets.flatMap((ss, ssIdx) =>
              ss.exercises.map((ex, slotIdx) => {
                const exSets = (todayLogsByDayEx.get(`${activeDayPlan.id}:${ex.id}`) ?? []).reduce((sum, l) => sum + l.sets_completed, 0)
                const isDone = exSets >= ex.targetSets
                const isPartial = exSets > 0 && !isDone
                const shortName = ex.name.split(' ').slice(0, 2).join(' ')
                return (
                  <button
                    key={`${ss.id}-${ex.id}`}
                    type="button"
                    onClick={() => {
                      document.getElementById(`ex-${activeDayPlan.id}-${ex.id}`)?.scrollIntoView?.({ behavior: 'smooth', block: 'nearest' })
                    }}
                    className={`somatic-status-pill somatic-mono ${
                      isDone
                        ? 'somatic-status-pill--complete'
                        : isPartial
                          ? 'somatic-status-pill--partial'
                          : 'somatic-status-pill--pending'
                    }`}
                    style={{ cursor: 'pointer' }}
                  >
                    {ssIdx + 1}{slotIdx === 0 ? 'A' : 'B'} {shortName} · {exSets}/{ex.targetSets}
                  </button>
                )
              }),
            )}
          </div>
        </div>

        {/* 3 Supersets for Selected Day (Flat divider on mobile to maximize horizontal width) */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {activeDayPlan.supersets.map((ss) => {
            const ssTargetSets = ss.exercises.reduce((sum, ex) => sum + ex.targetSets, 0)
            const ssLoggedSets = ss.exercises.reduce(
              (sum, ex) =>
                sum + Math.min(ex.targetSets, (todayLogsByDayEx.get(`${activeDayPlan.id}:${ex.id}`) ?? []).reduce((s, l) => s + l.sets_completed, 0)),
              0,
            )
            const ssPct = ssTargetSets > 0 ? Math.min(100, Math.round((ssLoggedSets / ssTargetSets) * 100)) : 0
            return (
            <div key={ss.id} className="somatic-superset-box">
              <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                <span className="somatic-mono" style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-sage)', textTransform: 'uppercase' }}>
                  {ss.label}
                </span>
                <span className={`somatic-status-pill somatic-mono ${ssPct >= 100 ? 'somatic-status-pill--complete' : ssLoggedSets > 0 ? 'somatic-status-pill--partial' : 'somatic-status-pill--pending'}`}>
                  {ssLoggedSets}/{ssTargetSets} sets · {ssPct >= 100 ? 'Complete ✓' : ssLoggedSets > 0 ? 'In progress' : 'Not started'}
                </span>
              </div>
              <div
                role="progressbar"
                aria-label={`${ss.label} progress`}
                aria-valuemin={0}
                aria-valuemax={ssTargetSets}
                aria-valuenow={ssLoggedSets}
                className="somatic-progress-track"
                style={{ height: 5 }}
              >
                <div
                  className={`somatic-progress-fill ${ssPct >= 100 ? 'somatic-progress-fill--complete' : ''}`}
                  style={{ width: `${ssPct}%` }}
                />
              </div>
              <span style={{ fontSize: 11, color: 'var(--s-muted)' }}>{ss.restNote}</span>

              <div className="somatic-two-col" style={{ gap: 12 }}>
                {ss.exercises.map((ex, slotIdx) => {
                  const refMap = strengthProg?.last_by_exercise ?? {}
                  const draft = drafts[`${activeDayPlan.id}:${ex.id}`] ?? buildInitialDraft(ex, refMap)
                  const prevEntry =
                    strengthProg?.prev_by_exercise?.[ex.id] ??
                    (strengthProg?.last_by_exercise?.[ex.id]?.date !== state.today
                      ? strengthProg?.last_by_exercise?.[ex.id]
                      : undefined)
                  const exTodayLogs = todayLogsByDayEx.get(`${activeDayPlan.id}:${ex.id}`) ?? []
                  const setsToday = exTodayLogs.reduce((sum, l) => sum + l.sets_completed, 0)
                  const exPct = Math.min(100, Math.round((setsToday / ex.targetSets) * 100))
                  const exComplete = setsToday >= ex.targetSets
                  const exPartial = setsToday > 0 && !exComplete
                  const artMissing = Boolean(missingArt[ex.id])
                  const savedBanner = recentlySaved[ex.id]
                  const checkedCount = draft.set_details.filter((s) => s.done).length
                  const useCheckedOnly =
                    draft.expanded &&
                    !draft.editingEntryId &&
                    checkedCount > 0 &&
                    checkedCount < draft.set_details.length
                  const ctaSetsCount = useCheckedOnly ? checkedCount : draft.sets
                  const activeRows = useCheckedOnly
                    ? draft.set_details.filter((s) => s.done)
                    : draft.set_details
                  const hasVariedReps =
                    activeRows.length > 1 && activeRows.some((r) => r.reps !== activeRows[0].reps)
                  const ctaUnit = ex.isTimedSec ? 's' : ''
                  const ctaWeight = draft.weight_kg > 0 ? `${formatNum(draft.weight_kg)}kg` : 'BW'
                  const ctaVolume = hasVariedReps
                    ? `${ctaSetsCount} sets (${activeRows.map((r) => r.reps).join('/')}${ctaUnit})`
                    : `${ctaSetsCount}×${draft.reps}${ctaUnit}`

                  return (
                    <div
                      id={`ex-${activeDayPlan.id}-${ex.id}`}
                      key={ex.id}
                      style={{
                        padding: 12,
                        borderRadius: 14,
                        border: `1.5px solid ${
                          draft.editingEntryId
                            ? 'var(--s-amber)'
                            : exComplete
                              ? 'rgba(75, 99, 68, 0.55)'
                              : exPartial
                                ? 'rgba(196, 108, 39, 0.45)'
                                : 'var(--s-border)'
                        }`,
                        background: exComplete ? 'rgba(75, 99, 68, 0.06)' : 'var(--s-surface)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 9,
                      }}
                    >
                      {/* Top header + Always-visible Recorded Status Pill */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                          <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                            {slotIdx === 0 ? 'A' : 'B'} · {ex.equipment} · {ex.targetSets}×{ex.repRange}
                          </span>
                          <span
                            className={`somatic-status-pill somatic-mono ${
                              exComplete
                                ? 'somatic-status-pill--complete'
                                : exPartial
                                  ? 'somatic-status-pill--partial'
                                  : 'somatic-status-pill--pending'
                            }`}
                          >
                            {exComplete && <CheckIcon size={10} />}
                            {exComplete
                              ? `Complete · ${setsToday}/${ex.targetSets}`
                              : exPartial
                                ? `In progress · ${setsToday}/${ex.targetSets}`
                                : 'Not recorded'}
                          </span>
                        </div>

                        {!artMissing ? (
                          <button
                            type="button"
                            onClick={() => setLightboxImage({ src: ex.imageUrl, title: ex.name })}
                            style={{
                              width: '100%',
                              borderRadius: 12,
                              border: '1px solid var(--s-border)',
                              padding: 0,
                              overflow: 'hidden',
                              cursor: 'pointer',
                              background: '#f7f6f2',
                            }}
                            aria-label={`View crocodile illustration for ${ex.name}`}
                          >
                            <img
                              src={ex.imageUrl}
                              alt={`Crocodile performing ${ex.name}`}
                              onError={() => setMissingArt((m) => ({ ...m, [ex.id]: true }))}
                              style={{ width: '100%', maxHeight: 205, objectFit: 'contain', display: 'block', margin: '0 auto' }}
                            />
                          </button>
                        ) : (
                          <div
                            title={`Add crocodile illustration at assets/exercises/${ex.slotFilename}`}
                            style={{
                              width: '100%',
                              height: 72,
                              borderRadius: 12,
                              border: '1px dashed var(--s-border)',
                              background: 'var(--s-bg)',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              gap: 8,
                              color: 'var(--s-muted)',
                            }}
                          >
                            <TrainNavIcon size={18} />
                            <span className="somatic-mono" style={{ fontSize: 10 }}>
                              Croc slot: {ex.slotFilename}
                            </span>
                          </div>
                        )}

                        <div>
                          <div style={{ fontSize: 14, fontWeight: 700 }}>{ex.name}</div>
                          <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 2, lineHeight: 1.35 }}>
                            {ex.cue}
                          </div>
                        </div>

                        {/* Per-Exercise Set Progress Bar */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                            <span style={{ color: 'var(--s-muted)' }}>Set progress</span>
                            <span className="somatic-mono" style={{ fontWeight: 600, color: exComplete ? 'var(--s-sage)' : exPartial ? 'var(--s-amber)' : 'var(--s-muted)' }}>
                              {setsToday} / {ex.targetSets} sets ({exPct}%)
                            </span>
                          </div>
                          <div
                            role="progressbar"
                            aria-label={`${ex.name} progress`}
                            aria-valuemin={0}
                            aria-valuemax={ex.targetSets}
                            aria-valuenow={setsToday}
                            className="somatic-progress-track"
                          >
                            <div
                              className={`somatic-progress-fill ${exComplete ? 'somatic-progress-fill--complete' : ''}`}
                              style={{ width: `${exPct}%` }}
                            />
                          </div>
                        </div>
                      </div>

                      {/* Recorded Today Box with Exact Logged Values, Edit & Remove */}
                      {exTodayLogs.length > 0 && (
                        <div className="somatic-recorded-box">
                          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                            <span className="somatic-mono" style={{ fontSize: 10, fontWeight: 700, color: 'var(--s-sage)', textTransform: 'uppercase' }}>
                              Recorded today
                            </span>
                            <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-sage)' }}>
                              {setsToday} set{setsToday === 1 ? '' : 's'}
                            </span>
                          </div>
                          {exTodayLogs.map((entry) => {
                            const varied =
                              entry.set_details?.length > 1 &&
                              entry.set_details.some(
                                (r) => r.weight_kg !== entry.set_details[0].weight_kg || r.reps !== entry.set_details[0].reps,
                              )
                            const wText = entry.weight_kg > 0 ? `${formatNum(entry.weight_kg)} kg` : 'BW'
                            const isConfirmingDelete = confirmDeleteLogId === entry.id
                            return (
                              <div
                                key={entry.id}
                                style={{
                                  display: 'flex',
                                  flexDirection: 'column',
                                  gap: 5,
                                  paddingTop: 5,
                                  borderTop: '1px solid rgba(75, 99, 68, 0.2)',
                                }}
                              >
                                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6, flexWrap: 'wrap' }}>
                                  <span className="somatic-mono" style={{ fontSize: 11, fontWeight: 600 }}>
                                    {entry.sets_completed}×{entry.reps}{ex.isTimedSec ? 's' : ''} @ {wText} · RPE {entry.rpe}
                                  </span>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                                    <button
                                      type="button"
                                      aria-label={`Edit ${ex.name} entry`}
                                      onClick={() => startEditingEntry(ex, entry)}
                                      className="somatic-chip"
                                      style={{ minHeight: 30, padding: '2px 8px', fontSize: 10, color: 'var(--s-ink)' }}
                                    >
                                      Edit
                                    </button>
                                    {onDeleteWorkout && (
                                      isConfirmingDelete ? (
                                        <>
                                          <button
                                            type="button"
                                            disabled={deletingLogId === entry.id}
                                            onClick={async () => {
                                              setDeletingLogId(entry.id)
                                              try {
                                                await onDeleteWorkout(entry.id)
                                                setConfirmDeleteLogId(null)
                                                if (draft.editingEntryId === entry.id) cancelEditingEntry(ex)
                                              } catch {
                                                // App displays error
                                              } finally {
                                                setDeletingLogId(null)
                                              }
                                            }}
                                            className="somatic-chip"
                                            style={{ minHeight: 30, padding: '2px 8px', fontSize: 10, color: '#ffffff', background: 'var(--s-rust)', borderColor: 'var(--s-rust)' }}
                                          >
                                            Confirm
                                          </button>
                                          <button
                                            type="button"
                                            onClick={() => setConfirmDeleteLogId(null)}
                                            className="somatic-chip"
                                            style={{ minHeight: 30, padding: '2px 8px', fontSize: 10 }}
                                          >
                                            Keep
                                          </button>
                                        </>
                                      ) : (
                                        <button
                                          type="button"
                                          aria-label={`Remove ${ex.name} entry`}
                                          onClick={() => setConfirmDeleteLogId(entry.id)}
                                          className="somatic-chip"
                                          style={{ minHeight: 30, padding: '2px 7px', fontSize: 10, color: 'var(--s-rust)', borderColor: 'rgba(163, 68, 53, 0.45)' }}
                                        >
                                          Remove
                                        </button>
                                      )
                                    )}
                                  </div>
                                </div>
                                {varied && (
                                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                                    {entry.set_details.map((row, rIdx) => (
                                      <span key={`${entry.id}-s${rIdx}`} className="somatic-pill somatic-mono" style={{ fontSize: 9, padding: '2px 6px' }}>
                                        S{row.set ?? rIdx + 1}: {row.weight_kg > 0 ? `${formatNum(row.weight_kg)}kg` : 'BW'}×{row.reps}{ex.isTimedSec ? 's' : ''}
                                      </span>
                                    ))}
                                  </div>
                                )}
                              </div>
                            )
                          })}
                        </div>
                      )}

                      {/* Previous Session Memory + Target Muscles */}
                      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 5 }}>
                        <span className="somatic-pill somatic-mono" style={{ fontSize: 10 }}>
                          {prevEntry
                            ? `Prev (${formatDisplayDate(prevEntry.date)}): ${prevEntry.sets_completed}×${prevEntry.reps}${ex.isTimedSec ? 's' : ''} @ ${prevEntry.weight_kg > 0 ? `${formatNum(prevEntry.weight_kg)}kg` : 'BW'} · RPE ${prevEntry.rpe}`
                            : `Start target: ${ex.defaultWeightKg > 0 ? `${ex.defaultWeightKg} kg` : 'BW'} × ${ex.defaultReps}${ex.isTimedSec ? 's' : ''}`}
                        </span>
                        {ex.primary_muscles.slice(0, 3).map((m) => (
                          <span
                            key={m}
                            className={`somatic-pill ${muscleStatus[m] === 'worked_today' ? 'somatic-pill-sage' : ''}`}
                            style={{ fontSize: 9, padding: '2px 7px' }}
                          >
                            {MUSCLE_LABELS[m]}
                          </span>
                        ))}
                      </div>

                      {draft.editingEntryId && (
                        <div className="somatic-banner-amber" style={{ padding: '7px 10px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                          <span style={{ fontSize: 11, fontWeight: 600 }}>Editing recorded entry</span>
                          <button
                            type="button"
                            onClick={() => cancelEditingEntry(ex)}
                            className="somatic-chip"
                            style={{ minHeight: 28, padding: '2px 8px', fontSize: 10 }}
                          >
                            Cancel
                          </button>
                        </div>
                      )}

                      {/* Weight Stepper + Sets / Reps Steppers (Free typing + Backspace safe) */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        <label className="somatic-field-grow">
                          <span className="somatic-field-label">Weight (kg) · step ±{ex.weightStepKg} kg</span>
                          <div className="somatic-stepper">
                            <button
                              type="button"
                              aria-label={`Decrease ${ex.name} weight`}
                              className="somatic-stepper-btn"
                              onClick={() => {
                                const nextW = Math.max(0, Math.round((draft.weight_kg - ex.weightStepKg) * 100) / 100)
                                updateExerciseDraft(ex.id, (cur) => ({
                                  ...cur,
                                  weight_kg: nextW,
                                  weightInput: formatNum(nextW),
                                  validationError: null,
                                  set_details: cur.set_details.map((s) => ({
                                    ...s,
                                    weight_kg: nextW,
                                    weightInput: formatNum(nextW),
                                  })),
                                }))
                              }}
                            >
                              −
                            </button>
                            <input
                              type="text"
                              inputMode="decimal"
                              value={draft.weightInput}
                              onChange={(e) => {
                                const raw = e.target.value
                                const parsed = parseDecimal(raw)
                                updateExerciseDraft(ex.id, (cur) => ({
                                  ...cur,
                                  weightInput: raw,
                                  validationError: null,
                                  ...(parsed !== null
                                    ? {
                                        weight_kg: parsed,
                                        set_details: cur.set_details.map((s) => ({
                                          ...s,
                                          weight_kg: parsed,
                                          weightInput: formatNum(parsed),
                                        })),
                                      }
                                    : {}),
                                }))
                              }}
                              onBlur={() => {
                                updateExerciseDraft(ex.id, (cur) => {
                                  const parsed = parseDecimal(cur.weightInput)
                                  const nextW = parsed !== null ? parsed : cur.weight_kg
                                  return { ...cur, weight_kg: nextW, weightInput: formatNum(nextW) }
                                })
                              }}
                              className="somatic-stepper-input somatic-mono"
                            />
                            <button
                              type="button"
                              aria-label={`Increase ${ex.name} weight`}
                              className="somatic-stepper-btn"
                              onClick={() => {
                                const nextW = Math.round((draft.weight_kg + ex.weightStepKg) * 100) / 100
                                updateExerciseDraft(ex.id, (cur) => ({
                                  ...cur,
                                  weight_kg: nextW,
                                  weightInput: formatNum(nextW),
                                  validationError: null,
                                  set_details: cur.set_details.map((s) => ({
                                    ...s,
                                    weight_kg: nextW,
                                    weightInput: formatNum(nextW),
                                  })),
                                }))
                              }}
                            >
                              +
                            </button>
                          </div>
                        </label>

                        <div className="somatic-grid-2" style={{ gap: 8 }}>
                          <label className="somatic-field-grow">
                            <span className="somatic-field-label">Sets</span>
                            <div className="somatic-stepper">
                              <button
                                type="button"
                                aria-label={`Decrease ${ex.name} sets`}
                                className="somatic-stepper-btn"
                                disabled={draft.sets <= 1}
                                onClick={() =>
                                  updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, Math.max(1, cur.sets - 1)))
                                }
                              >
                                −
                              </button>
                              <input
                                type="text"
                                inputMode="numeric"
                                value={draft.setsInput}
                                onChange={(e) => {
                                  const raw = e.target.value
                                  const parsed = parsePositiveInt(raw, 8)
                                  updateExerciseDraft(ex.id, (cur) =>
                                    parsed !== null
                                      ? syncSetCount(cur, parsed, raw)
                                      : { ...cur, setsInput: raw, validationError: null },
                                  )
                                }}
                                onBlur={() => {
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const parsed = parsePositiveInt(cur.setsInput, 8)
                                    const count = parsed !== null ? parsed : cur.sets
                                    return syncSetCount(cur, count, String(count))
                                  })
                                }}
                                className="somatic-stepper-input somatic-mono"
                              />
                              <button
                                type="button"
                                aria-label={`Increase ${ex.name} sets`}
                                className="somatic-stepper-btn"
                                disabled={draft.sets >= 8}
                                onClick={() =>
                                  updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, Math.min(8, cur.sets + 1)))
                                }
                              >
                                +
                              </button>
                            </div>
                          </label>

                          <label className="somatic-field-grow">
                            <span className="somatic-field-label">{ex.isTimedSec ? 'Hold (s)' : 'Reps'}</span>
                            <div className="somatic-stepper">
                              <button
                                type="button"
                                aria-label={`Decrease ${ex.name} ${ex.isTimedSec ? 'hold seconds' : 'reps'}`}
                                className="somatic-stepper-btn"
                                disabled={draft.reps <= 1}
                                onClick={() => {
                                  const step = ex.isTimedSec ? 5 : 1
                                  const nextR = Math.max(1, draft.reps - step)
                                  updateExerciseDraft(ex.id, (cur) => ({
                                    ...cur,
                                    reps: nextR,
                                    repsInput: String(nextR),
                                    validationError: null,
                                    set_details: cur.set_details.map((s) => ({
                                      ...s,
                                      reps: nextR,
                                      repsInput: String(nextR),
                                    })),
                                  }))
                                }}
                              >
                                −
                              </button>
                              <input
                                type="text"
                                inputMode="numeric"
                                value={draft.repsInput}
                                onChange={(e) => {
                                  const raw = e.target.value
                                  const parsed = parsePositiveInt(raw, 1000)
                                  updateExerciseDraft(ex.id, (cur) => ({
                                    ...cur,
                                    repsInput: raw,
                                    validationError: null,
                                    ...(parsed !== null
                                      ? {
                                          reps: parsed,
                                          set_details: cur.set_details.map((s) => ({
                                            ...s,
                                            reps: parsed,
                                            repsInput: String(parsed),
                                          })),
                                        }
                                      : {}),
                                  }))
                                }}
                                onBlur={() => {
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const parsed = parsePositiveInt(cur.repsInput, 1000)
                                    const nextR = parsed !== null ? parsed : cur.reps
                                    return { ...cur, reps: nextR, repsInput: String(nextR) }
                                  })
                                }}
                                className="somatic-stepper-input somatic-mono"
                              />
                              <button
                                type="button"
                                aria-label={`Increase ${ex.name} ${ex.isTimedSec ? 'hold seconds' : 'reps'}`}
                                className="somatic-stepper-btn"
                                onClick={() => {
                                  const step = ex.isTimedSec ? 5 : 1
                                  const nextR = draft.reps + step
                                  updateExerciseDraft(ex.id, (cur) => ({
                                    ...cur,
                                    reps: nextR,
                                    repsInput: String(nextR),
                                    validationError: null,
                                    set_details: cur.set_details.map((s) => ({
                                      ...s,
                                      reps: nextR,
                                      repsInput: String(nextR),
                                    })),
                                  }))
                                }}
                              >
                                +
                              </button>
                            </div>
                          </label>
                        </div>
                      </div>

                      {/* RPE Difficulty Picker (1-10) */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                          <span style={{ color: 'var(--s-muted)' }}>Effort (RPE 6–10)</span>
                          <span className="somatic-mono" style={{ fontWeight: 600, color: draft.rpe >= 9 ? 'var(--s-amber)' : 'var(--s-sage)' }}>
                            RPE {draft.rpe} · {RPE_HINTS[draft.rpe] ?? 'Working set'}
                          </span>
                        </div>
                        <div style={{ display: 'flex', gap: 4 }}>
                          {[6, 7, 8, 9, 10].map((val) => (
                            <button
                              key={val}
                              type="button"
                              onClick={() => updateExerciseDraft(ex.id, (cur) => ({ ...cur, rpe: val }))}
                              className={`somatic-seg-btn somatic-mono ${draft.rpe === val ? 'somatic-seg-btn-active' : ''}`}
                              style={{ flex: 1, minHeight: 36 }}
                            >
                              {val}
                            </button>
                          ))}
                        </div>
                      </div>

                      {/* Expandable Set-by-Set Rows (Zero horizontal overflow at 375px) */}
                      {draft.expanded && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, paddingTop: 6, borderTop: '1px solid var(--s-border)' }}>
                          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: 10, color: 'var(--s-muted)' }}>
                            <span>Set-by-set ({checkedCount}/{draft.set_details.length} checked)</span>
                            {draft.set_details.length < 8 && (
                              <button
                                type="button"
                                onClick={() =>
                                  updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, cur.set_details.length + 1))
                                }
                                className="somatic-chip"
                                style={{ minHeight: 28, padding: '2px 8px', fontSize: 10, color: 'var(--s-sage)', borderColor: 'var(--s-sage)' }}
                              >
                                + Add set
                              </button>
                            )}
                          </div>
                          {draft.set_details.map((st, idx) => (
                            <div key={st.set} className="somatic-set-row">
                              <span className="somatic-mono" style={{ color: 'var(--s-muted)' }}>
                                S{st.set}
                              </span>
                              <input
                                type="text"
                                inputMode="decimal"
                                aria-label={`${ex.name} Set ${st.set} weight`}
                                value={st.weightInput}
                                onChange={(e) => {
                                  const raw = e.target.value
                                  const w = parseDecimal(raw)
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const nextDetails = cur.set_details.map((row, j) =>
                                      j === idx
                                        ? { ...row, weightInput: raw, ...(w !== null ? { weight_kg: w } : {}) }
                                        : row,
                                    )
                                    const summary = summarizeSetRows(nextDetails, cur.weight_kg, cur.reps)
                                    return {
                                      ...cur,
                                      set_details: nextDetails,
                                      weight_kg: summary.weight,
                                      weightInput: formatNum(summary.weight),
                                      validationError: null,
                                    }
                                  })
                                }}
                                onBlur={() => {
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const nextDetails = cur.set_details.map((row, j) => {
                                      if (j !== idx) return row
                                      const parsed = parseDecimal(row.weightInput)
                                      const nextW = parsed !== null ? parsed : row.weight_kg
                                      return { ...row, weight_kg: nextW, weightInput: formatNum(nextW) }
                                    })
                                    return { ...cur, set_details: nextDetails }
                                  })
                                }}
                                className="somatic-input somatic-mono"
                              />
                              <span style={{ fontSize: 10, color: 'var(--s-muted)' }}>kg×</span>
                              <input
                                type="text"
                                inputMode="numeric"
                                aria-label={`${ex.name} Set ${st.set} reps`}
                                value={st.repsInput}
                                onChange={(e) => {
                                  const raw = e.target.value
                                  const r = parsePositiveInt(raw, 1000)
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const nextDetails = cur.set_details.map((row, j) =>
                                      j === idx
                                        ? { ...row, repsInput: raw, ...(r !== null ? { reps: r } : {}) }
                                        : row,
                                    )
                                    const summary = summarizeSetRows(nextDetails, cur.weight_kg, cur.reps)
                                    return {
                                      ...cur,
                                      set_details: nextDetails,
                                      reps: summary.reps,
                                      repsInput: String(summary.reps),
                                      validationError: null,
                                    }
                                  })
                                }}
                                onBlur={() => {
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const nextDetails = cur.set_details.map((row, j) => {
                                      if (j !== idx) return row
                                      const parsed = parsePositiveInt(row.repsInput, 1000)
                                      const nextR = parsed !== null ? parsed : row.reps
                                      return { ...row, reps: nextR, repsInput: String(nextR) }
                                    })
                                    return { ...cur, set_details: nextDetails }
                                  })
                                }}
                                className="somatic-input somatic-mono"
                              />
                              <button
                                type="button"
                                onClick={() => {
                                  const nextDone = !st.done
                                  updateExerciseDraft(ex.id, (cur) => ({
                                    ...cur,
                                    set_details: cur.set_details.map((row, j) => (j === idx ? { ...row, done: nextDone } : row)),
                                  }))
                                  if (nextDone) startRestTimer(60)
                                }}
                                className={`somatic-seg-btn ${st.done ? 'somatic-seg-btn-active' : ''}`}
                                style={{ minHeight: 36, fontSize: 10 }}
                              >
                                {st.done ? 'Done' : 'Check'}
                              </button>
                              <button
                                type="button"
                                aria-label={`Remove set ${st.set}`}
                                disabled={draft.set_details.length <= 1}
                                onClick={() => {
                                  updateExerciseDraft(ex.id, (cur) => {
                                    const remaining = cur.set_details
                                      .filter((_, j) => j !== idx)
                                      .map((row, j) => ({ ...row, set: j + 1 }))
                                    const summary = summarizeSetRows(remaining, cur.weight_kg, cur.reps)
                                    return {
                                      ...cur,
                                      sets: remaining.length,
                                      setsInput: String(remaining.length),
                                      weight_kg: summary.weight,
                                      weightInput: formatNum(summary.weight),
                                      reps: summary.reps,
                                      repsInput: String(summary.reps),
                                      set_details: remaining,
                                    }
                                  })
                                }}
                                className="somatic-chip"
                                style={{ minHeight: 32, padding: 0, width: 28, fontSize: 12, color: 'var(--s-muted)' }}
                              >
                                ×
                              </button>
                            </div>
                          ))}
                        </div>
                      )}

                      {draft.validationError && (
                        <div className="somatic-banner-rust" style={{ padding: '7px 10px', fontSize: 11 }}>
                          {draft.validationError}
                        </div>
                      )}

                      {savedBanner && (
                        <div className="somatic-banner-sage" style={{ padding: '7px 10px', fontSize: 11, fontWeight: 600 }}>
                          ✓ {savedBanner.mode === 'updated' ? 'Updated' : 'Saved'} · {savedBanner.summary}
                        </div>
                      )}

                      {/* Action Footer */}
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <button
                          type="button"
                          onClick={() => updateExerciseDraft(ex.id, (cur) => ({ ...cur, expanded: !cur.expanded }))}
                          className="somatic-btn somatic-btn-compact"
                        >
                          {draft.expanded ? 'Hide Sets' : `Sets (${draft.sets})`}
                        </button>
                        <button
                          type="button"
                          disabled={loggingExId === ex.id}
                          onClick={() => handleLogStrengthExercise(ex)}
                          className="somatic-btn-primary somatic-btn-compact"
                          style={{ flex: 1 }}
                        >
                          {loggingExId === ex.id
                            ? 'Saving…'
                            : draft.editingEntryId
                              ? `Save changes (${ctaVolume} @ ${ctaWeight})`
                              : useCheckedOnly
                                ? `Log ${checkedCount} checked set${checkedCount === 1 ? '' : 's'} (${ctaWeight})`
                                : setsToday > 0
                                  ? `+ Log ${ctaVolume} (${ctaWeight})`
                                  : `Log ${ctaVolume} @ ${ctaWeight}`}
                        </button>
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
            )
          })}
        </div>
      </div>

      }
      {/* LOWER TWO-COLUMN GRID: Morning Routine & Commute | Scheduled Plan, Additional Logger, MET Gauge */}
      <div style={{ display: 'grid', gap: 16 }}>
        {/* LEFT COLUMN: Morning Stretch, TVA Vacuum, Barcelona Commute */}
        {section === 'routine' && <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <StretchIcon size={18} />
                <h2 className="somatic-serif" style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>
                  Daily Morning Routine &amp; Commute
                </h2>
              </div>
              <span className={`somatic-status-pill somatic-mono ${routineCompletedCount === 3 ? 'somatic-status-pill--complete' : routineCompletedCount > 0 ? 'somatic-status-pill--partial' : 'somatic-status-pill--pending'}`}>
                {routineCompletedCount}/3 complete
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
                <span style={{ color: 'var(--s-muted)' }}>Daily Routine Progress</span>
                <span className="somatic-mono" style={{ fontWeight: 600, color: routineCompletedCount === 3 ? 'var(--s-sage)' : 'var(--s-ink)' }}>
                  {routineCompletedCount} / 3 ({routinePct}%)
                </span>
              </div>
              <div
                role="progressbar"
                aria-label="Daily mobility routine progress"
                aria-valuemin={0}
                aria-valuemax={3}
                aria-valuenow={routineCompletedCount}
                className="somatic-progress-track"
              >
                <div
                  className={`somatic-progress-fill ${routineCompletedCount === 3 ? 'somatic-progress-fill--complete' : ''}`}
                  style={{ width: `${routinePct}%` }}
                />
              </div>
            </div>

            {/* A. Morning 12-Step Crocodile Stretch + Guided Popup Trigger */}
            <div
              style={{
                padding: 12,
                borderRadius: 16,
                border: `1px solid ${morningStretchDone ? 'rgba(75, 99, 68, 0.45)' : 'rgba(196, 108, 39, 0.5)'}`,
                background: morningStretchDone ? 'rgba(75, 99, 68, 0.08)' : 'rgba(196, 108, 39, 0.08)',
                display: 'flex',
                flexDirection: 'column',
                gap: 10,
              }}
            >
              <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
                <div>
                  <div style={{ fontSize: 13, fontWeight: 600 }}>Morning 12-Step Crocodile Stretch</div>
                  <div style={{ fontSize: 11, color: morningStretchDone ? 'var(--s-sage)' : 'var(--s-amber)', marginTop: 2 }}>
                    {morningStretchDone
                      ? `Completed (${stretchStepsDone.length || 12}/12) · Neck, spine & hips decompressed`
                      : 'Not logged yet today — start the guided timer upon waking'}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => void toggleFullMorningStretch().catch(() => {})}
                  className={morningStretchDone ? 'somatic-btn-primary' : 'somatic-btn'}
                  style={{ minHeight: 36, padding: '6px 12px', fontSize: 11, flexShrink: 0 }}
                >
                  {morningStretchDone ? (
                    <>
                      <CheckIcon size={13} />
                      Done
                    </>
                  ) : (
                    'Mark Complete'
                  )}
                </button>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                  <span style={{ color: 'var(--s-muted)' }}>Stretch steps</span>
                  <span className="somatic-mono" style={{ fontWeight: 600 }}>
                    {morningStretchDone ? STRETCH_ROUTINE_STEPS.length : stretchStepsDone.length} / {STRETCH_ROUTINE_STEPS.length} ({stretchStepPct}%)
                  </span>
                </div>
                <div
                  role="progressbar"
                  aria-label="Morning stretch steps progress"
                  aria-valuemin={0}
                  aria-valuemax={STRETCH_ROUTINE_STEPS.length}
                  aria-valuenow={morningStretchDone ? STRETCH_ROUTINE_STEPS.length : stretchStepsDone.length}
                  className="somatic-progress-track"
                >
                  <div
                    className={`somatic-progress-fill ${morningStretchDone ? 'somatic-progress-fill--complete' : ''}`}
                    style={{ width: `${stretchStepPct}%` }}
                  />
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <button
                  type="button"
                  onClick={() =>
                    setLightboxImage({
                      src: '/apps/somatic/api/assets/morning_stretch_croc.jpg',
                      title: '12-Step Morning Crocodile Stretch Routine (~15 min)',
                    })
                  }
                  style={{
                    border: '1px solid var(--s-border)',
                    borderRadius: 10,
                    padding: 0,
                    overflow: 'hidden',
                    cursor: 'pointer',
                    background: 'var(--s-bg)',
                    width: 68,
                    height: 88,
                    flexShrink: 0,
                  }}
                  aria-label="Enlarge 12-step crocodile stretching guide"
                >
                  <img
                    src="/apps/somatic/api/assets/morning_stretch_croc.jpg"
                    alt="Morning 12-step crocodile stretch chart"
                    style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
                  />
                </button>
                <div style={{ flex: 1, fontSize: 11, color: 'var(--s-muted)', lineHeight: 1.45 }}>
                  Guided step-by-step timer shows each crocodile pose, audio chime on switch, and what&apos;s coming next.
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
                    <button
                      type="button"
                      onClick={openGuidedStretch}
                      className="somatic-btn-primary"
                      style={{ minHeight: 36, padding: '5px 12px', fontSize: 11, borderRadius: 999 }}
                    >
                      <PlayIcon size={11} />
                      Start Guided Stretch
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowStretchChecklist((v) => !v)}
                      className="somatic-chip"
                      style={{ fontSize: 10, minHeight: 36, color: 'var(--s-ink)' }}
                    >
                      {showStretchChecklist ? 'Hide 12 Steps' : `Checklist (${stretchStepsDone.length}/12)`}
                    </button>
                  </div>
                </div>
              </div>

              {showStretchChecklist && (
                <div className="somatic-grid-responsive-2" style={{ gap: 6 }}>
                  {STRETCH_ROUTINE_STEPS.map((step) => {
                    const checked = stretchStepsDone.includes(step.label)
                    return (
                      <button
                        key={step.id}
                        type="button"
                        onClick={() => void toggleStretchStep(step.label).catch(() => {})}
                        className={`somatic-chip ${checked ? 'somatic-chip-active' : ''}`}
                        style={{ fontSize: 11, minHeight: 36, justifyContent: 'flex-start', borderRadius: 10 }}
                      >
                        {step.label}
                      </button>
                    )
                  })}
                </div>
              )}
            </div>

            {/* B. TVA Stomach Vacuum w/ Crocodile Guide & Popup Timer */}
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
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                    <span style={{ fontSize: 13, fontWeight: 600 }}>
                      TVA Stomach Vacuum ({tvaRounds} × {tvaHoldSec}s Hold · Wk {protocolWeek})
                    </span>
                    <span className={`somatic-status-pill somatic-mono ${tvaDoneToday ? 'somatic-status-pill--complete' : 'somatic-status-pill--pending'}`}>
                      {tvaDoneToday ? '✓ Recorded today' : 'Not recorded'}
                    </span>
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 2 }}>
                    Deep transverse abdominis bracing against visceral distension.
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => void onToggleHabit({ tva_vacuums_done: tvaDoneToday ? 0 : 1 }).catch(() => {})}
                  className={tvaDoneToday ? 'somatic-btn-primary' : 'somatic-btn'}
                  style={{ minHeight: 36, padding: '5px 11px', fontSize: 11, flexShrink: 0 }}
                >
                  {tvaDoneToday ? 'Logged' : 'Mark Done'}
                </button>
              </div>
              <div
                role="progressbar"
                aria-label="TVA vacuum progress"
                aria-valuemin={0}
                aria-valuemax={1}
                aria-valuenow={tvaDoneToday ? 1 : 0}
                className="somatic-progress-track"
                style={{ height: 5 }}
              >
                <div
                  className={`somatic-progress-fill ${tvaDoneToday ? 'somatic-progress-fill--complete' : ''}`}
                  style={{ width: `${tvaDoneToday ? 100 : 0}%` }}
                />
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <button
                  type="button"
                  onClick={() =>
                    setLightboxImage({
                      src: '/apps/somatic/api/assets/tva_vacuum_croc.png',
                      title: 'TVA Stomach Vacuum — 4-Step Crocodile Execution Guide',
                    })
                  }
                  style={{
                    border: '1px solid var(--s-border)',
                    borderRadius: 10,
                    padding: 0,
                    overflow: 'hidden',
                    cursor: 'pointer',
                    background: '#ffffff',
                    width: 82,
                    height: 82,
                    flexShrink: 0,
                  }}
                  aria-label="Enlarge crocodile TVA stomach vacuum illustration"
                >
                  <img
                    src="/apps/somatic/api/assets/tva_vacuum_croc.png"
                    alt="Crocodile demonstrating 4-step TVA stomach vacuum"
                    style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
                  />
                </button>
                <div style={{ flex: 1, fontSize: 11, color: 'var(--s-muted)', lineHeight: 1.45 }}>
                  Exhale completely, draw navel inward toward spine without rounding back, and hold isometric tension.
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
                    <button
                      type="button"
                      onClick={openTvaModal}
                      className="somatic-btn-primary"
                      style={{ minHeight: 36, padding: '5px 12px', fontSize: 11, borderRadius: 999 }}
                    >
                      <PlayIcon size={11} />
                      Start Guided TVA
                    </button>
                  </div>
                </div>
              </div>
            </div>

            {/* C. Shared Barcelona Commute & Laziness / Step Monitor */}
            <CommuteStepsCard
              key={state.today}
              commuteToWork={commuteToWork}
              commuteToHome={commuteToHome}
              commuteKm={commuteKm}
              stepsCount={habitToday?.steps_count ?? 0}
              badgeText={tierMeta.label}
              badgeStyle={{ color: tierMeta.color, background: tierMeta.bg, borderColor: tierMeta.color }}
              footerNote={tierMeta.desc}
              footerColor={tierMeta.color}
              onToggleCommute={async (patch) => {
                await onToggleHabit(patch)
              }}
              onSaveSteps={async (steps) => {
                await onToggleHabit({ steps_count: steps })
              }}
            />
          </div>
        </div>

        }
        {/* RIGHT COLUMN: Scheduled Split, Quick Sport Logger & Xu et al. U-Curve */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {/* Weekly Training Volume (Xu et al. U-Curve) */}
          <div className="somatic-card">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
              <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                Weekly Volume Gauge (MET-Min)
              </h3>
              <span className="somatic-mono" style={{ fontSize: 12, fontWeight: 600, color: 'var(--s-sage)' }}>{weeklyMetMin} / 1,100</span>
            </div>
            <p style={{ fontSize: 11, color: 'var(--s-muted)', margin: '0 0 8px', lineHeight: 1.45 }}>
              Weekly activity volume combines the duration and intensity of logged sessions.
            </p>
            <div
              role="progressbar"
              aria-label="Weekly MET-minute volume progress"
              aria-valuemin={0}
              aria-valuemax={1100}
              aria-valuenow={Math.min(1100, Math.round(weeklyMetMin))}
              className="somatic-progress-track"
              style={{ marginBottom: 8 }}
            >
              <div
                className={`somatic-progress-fill ${weeklyMetMin >= 430 && weeklyMetMin <= 1420 ? 'somatic-progress-fill--complete' : ''}`}
                style={{ width: `${weeklyMetPct}%` }}
              />
            </div>
            <svg viewBox="0 0 260 94" style={{ width: '100%', height: 96 }}>
              <path d="M 20 22 Q 130 88 240 42" fill="none" stroke="var(--s-border)" strokeWidth="3.5" strokeLinecap="round" />
              <line x1="77" y1="15" x2="77" y2="76" stroke="#656b63" strokeDasharray="3 3" strokeWidth="1" />
              <line x1="167" y1="15" x2="167" y2="76" stroke="#4b6344" strokeDasharray="3 3" strokeWidth="1.5" />
              <line x1="209" y1="15" x2="209" y2="76" stroke="#a34435" strokeDasharray="3 3" strokeWidth="1" />
              <circle cx={markerX} cy={markerY} r="6.5" fill={weeklyMetMin > 1420 ? '#a34435' : '#4b6344'} stroke="#ffffff" strokeWidth="1.5" />
              <text x="77" y="89" textAnchor="middle" fontSize="8" fill="var(--s-muted)">430 Min</text>
              <text x="167" y="89" textAnchor="middle" fontSize="8" fill="#4b6344">1,100 Peak</text>
              <text x="209" y="89" textAnchor="middle" fontSize="8" fill="#a34435">1,420 Max</text>
            </svg>
            <div style={{ fontSize: 11, fontWeight: 600, color: weeklyMetMin > 1420 ? 'var(--s-rust)' : 'var(--s-sage)', marginTop: 2 }}>
              {metZoneText}
            </div>

            {state.workouts_14d.length > 0 && (
              <div style={{ marginTop: 12, paddingTop: 10, borderTop: '1px solid var(--s-border)', display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--s-muted)' }}>Recent Workouts (14d)</div>
                {state.workouts_14d.slice(0, 6).map((w) => {
                  const exList = w.exercises ?? []
                  const ex0 = exList[0]
                  const label = exList.length > 1
                    ? `${w.modality.replace('_', ' ').toUpperCase()} · ${exList.length} exercises`
                    : ex0?.name
                      ? `${ex0.name} · ${ex0.sets ?? 3}×${ex0.reps ?? 8} @ ${ex0.weight_kg ?? 0}kg`
                      : `${w.modality} · ${w.duration_min} min`
                  return (
                    <div key={w.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 11, gap: 6 }}>
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{label}</span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                        <span className="somatic-mono" style={{ color: 'var(--s-muted)' }}>
                          +{Math.round(w.met_minutes)} · {formatDisplayDate(w.date)}
                        </span>
                        {onDeleteWorkout && (
                          <button
                            type="button"
                            onClick={() => void onDeleteWorkout(w.id).catch(() => {})}
                            aria-label={`Remove ${w.modality} workout`}
                            className="somatic-chip"
                            style={{ minHeight: 36, padding: '2px 6px', color: 'var(--s-rust)', borderColor: 'var(--s-rust)' }}
                          >
                            <TrashIcon size={12} />
                          </button>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* GUIDED 12-STEP MORNING CROCODILE STRETCH MODAL (IntervalTimerModal + SVG Ring) */}
      <IntervalTimerModal
        open={stretchModalOpen}
        onClose={closeGuidedStretch}
        eyebrow={`Guided Morning Stretch · Step ${activeStretchStep.stepNumber} of ${STRETCH_ROUTINE_STEPS.length}`}
        title={activeStretchStep.title}
        maxWidth={520}
        totalSeconds={activeStretchStep.durationSec}
        secondsLeft={stretchSecLeft}
        running={stretchRunning}
        centerLabel={formatMMSS(stretchSecLeft)}
        statusLabel={stretchSecLeft === 0 ? 'DONE' : undefined}
        accentColor="var(--s-sage)"
        ringSize={138}
        stepTitle={activeStretchStep.focusArea}
        stepSubtitle={activeStretchStep.cue}
        stepMeta={`Step ${activeStretchStep.stepNumber} / ${STRETCH_ROUTINE_STEPS.length}`}
        totalSteps={STRETCH_ROUTINE_STEPS.length}
        currentStepIndex={stretchStepIdx}
        completedStepIndices={stretchEnds.flatMap((end, index) => end <= stretchElapsed ? [index] : [])}
        onJumpStep={(idx) => jumpStretchStep(idx)}
        visualSlot={
          <div
            className="somatic-stretch-panel"
            style={{
              width: '100%',
              aspectRatio: '285 / 171',
              backgroundImage: "url('/apps/somatic/api/assets/morning_stretch_croc.jpg')",
              backgroundSize: '200% 600%',
              backgroundPosition: `${activeStretchStep.col * 100}% ${(activeStretchStep.row / 5) * 100}%`,
            }}
          >
            <span
              className="somatic-pill somatic-mono"
              style={{
                position: 'absolute',
                top: 8,
                left: 8,
                background: 'var(--s-sage)',
                borderColor: 'var(--s-sage)',
                color: '#ffffff',
                fontSize: 10,
                fontWeight: 700,
              }}
            >
              DO NOW · {activeStretchStep.focusArea}
            </span>
          </div>
        }
        nextStepPreview={
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px', borderRadius: 12, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
            {nextStretchStep ? (
              <>
                <div
                  className="somatic-stretch-panel"
                  style={{
                    width: 82,
                    aspectRatio: '285 / 171',
                    flexShrink: 0,
                    backgroundImage: "url('/apps/somatic/api/assets/morning_stretch_croc.jpg')",
                    backgroundSize: '200% 600%',
                    backgroundPosition: `${nextStretchStep.col * 100}% ${(nextStretchStep.row / 5) * 100}%`,
                  }}
                />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', textTransform: 'uppercase' }}>
                    Up Next · {formatMMSS(nextStretchStep.durationSec)}
                  </div>
                  <div style={{ fontSize: 13, fontWeight: 600 }}>{nextStretchStep.title}</div>
                  <div style={{ fontSize: 11, color: 'var(--s-muted)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {nextStretchStep.cue}
                  </div>
                </div>
              </>
            ) : (
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--s-sage)' }}>
                Final Step (12/12) — Finish strong to mark Morning Stretch complete!
              </div>
            )}
          </div>
        }
        onToggleRunning={stretchTimer.toggle}
        primaryActionLabel={stretchRunning ? 'Pause' : 'Resume'}
        onPrevStep={() => jumpStretchStep(stretchStepIdx - 1)}
        prevDisabled={stretchStepIdx === 0}
        onNextStep={
          stretchStepIdx + 1 < STRETCH_ROUTINE_STEPS.length
            ? () => jumpStretchStep(stretchStepIdx + 1)
            : undefined
        }
        onFinishNow={finishGuidedStretchNow}
        finishLabel="Finish & Mark Stretch Done"
      />

      {/* GUIDED TVA STOMACH VACUUM MODAL (IntervalTimerModal + SVG Ring) */}
      <IntervalTimerModal
        open={tvaModalOpen}
        onClose={closeTvaModal}
        eyebrow={`TVA Stomach Vacuum · Round ${tvaRound} / ${tvaRounds}`}
        title={tvaPhase === 'work' ? 'Exhale & Draw Navel to Spine' : 'Recovery Nasal Breathing'}
        maxWidth={460}
        totalSeconds={tvaPhase === 'work' ? tvaHoldSec : 20}
        secondsLeft={tvaSecLeft}
        running={tvaRunning}
        centerLabel={formatMMSS(tvaSecLeft)}
        statusLabel={tvaSecLeft === 0 ? 'DONE' : tvaRunning ? (tvaPhase === 'work' ? 'VACUUM' : 'RECOVER') : 'PAUSED'}
        accentColor={tvaPhase === 'work' ? 'var(--s-sage)' : 'var(--s-amber)'}
        ringSize={144}
        stepTitle={tvaPhase === 'work' ? `Hold Isometric Vacuum (${tvaHoldSec}s)` : 'Diaphragm Recovery (20s)'}
        stepSubtitle={
          tvaPhase === 'work'
            ? 'Exhale gently, draw navel toward spine while keeping neck & jaw relaxed.'
            : 'Relax diaphragm for 20s nasal breathing before next round.'
        }
        stepMeta={`Round ${tvaRound} / ${tvaRounds}`}
        totalSteps={tvaRounds}
        currentStepIndex={Math.max(0, tvaRound - 1)}
        completedStepIndices={Array.from({ length: Math.max(0, tvaRound - 1) }, (_, i) => i)}
        visualSlot={
          <img
            src="/apps/somatic/api/assets/tva_vacuum_croc.png"
            alt="Crocodile 4-step TVA stomach vacuum guide"
            style={{ width: '100%', height: 210, objectFit: 'contain', borderRadius: 12, background: '#ffffff', border: '1px solid var(--s-border)' }}
          />
        }
        onToggleRunning={tvaTimer.toggle}
        primaryActionLabel={tvaRunning ? 'Pause' : 'Resume'}
        onFinishNow={async () => {
          if (tvaRunning) tvaTimer.toggle()
          await logTva()
          closeTvaModal()
        }}
        finishLabel="Finish & Log"
      />

      {/* Fullscreen Illustration Lightbox (Portaled + 100dvh centered) */}
      <SomaticModal
        open={lightboxImage !== null}
        onClose={() => setLightboxImage(null)}
        title={lightboxImage?.title ?? 'Exercise Guide'}
        maxWidth={560}
      >
        {lightboxImage && (
          <img
            src={lightboxImage.src}
            alt={lightboxImage.title}
            style={{ width: '100%', height: 'auto', maxHeight: '72dvh', objectFit: 'contain', borderRadius: 12, display: 'block', margin: '0 auto' }}
          />
        )}
      </SomaticModal>
    </div>
  )
}
