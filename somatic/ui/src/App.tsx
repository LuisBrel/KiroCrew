import React, { useCallback, useEffect, useRef, useState } from 'react'
import { useAppApi } from '@kirocrew/app-sdk'
import { SOMATIC_CSS } from './somaticStyles'
import { SomaticThemeContext, getSomaticThemeVars } from './somaticTheme'
import SomaticFigureSvg from './components/SomaticFigureSvg'
import CameraQuickSheet from './components/CameraQuickSheet'
import DayJournal from './components/DayJournal'
import PlanView from './components/PlanView'
import TrainView from './components/TrainView'
import SignalsView from './components/SignalsView'
import MindView from './components/MindView'
import ToastBanner, { ToastNotice } from './components/ToastBanner'
import {
  BodyNavIcon,
  CalendarIcon,
  CameraUploadIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  MindNavIcon,
  MoonThemeIcon,
  PlanNavIcon,
  SignalsNavIcon,
  SunThemeIcon,
  TrainNavIcon,
  PlateMealIcon,
  WaterDropIcon,
} from './components/SomaticIcons'
import { APP_LAUNCH_DATE, HistoryDaySummary, PlanPayload, SomaticState, VisionAnalysisResponse, VisionRequest, formatDisplayDate } from './types'
import { EXERCISE_CATALOG } from './workoutProgram'
import {
  countOutboxMutations,
  enqueueOutboxMutation,
  flushSyncOutbox,
  isRetryableSyncError,
} from './syncOutbox'

type Tab = 'today' | 'body' | 'plan' | 'train' | 'signals' | 'mind'
const API_BASE = '/apps/somatic/api'

const madridCalendar = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit', day: '2-digit',
})
function shiftIsoDate(isoDate: string, deltaDays: number): string {
  const base = new Date(`${isoDate}T12:00:00`)
  if (Number.isNaN(base.getTime())) return isoDate
  base.setDate(base.getDate() + deltaDays)
  const y = base.getFullYear()
  const m = String(base.getMonth() + 1).padStart(2, '0')
  const d = String(base.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export default function App() {
  const api = useAppApi() as {
    get?: <T = SomaticState>(p: string) => Promise<T>
    post?: (p: string, b?: unknown) => Promise<SomaticState>
  } | null

  const [clock, setClock] = useState(() => new Date())
  useEffect(() => {
    const timer = setInterval(() => setClock(new Date()), 30_000)
    return () => clearInterval(timer)
  }, [])
  const todayIso = madridCalendar.format(clock)
  const [selectedDate, setSelectedDate] = useState<string>(todayIso)
  const activeDate = useRef(selectedDate)
  const stateRequest = useRef(0)
  const planRequest = useRef(0)
  const historyRequest = useRef(0)
  const activeWeek = useRef(1)
  const [snapshot, setState] = useState<SomaticState | null>(null)
  const [planSnapshot, setPlan] = useState<PlanPayload | null>(null)
  const [weekNumber, setWeekNumber] = useState<number>(1)
  const state = snapshot?.today === selectedDate ? snapshot : null
  const plan = planSnapshot?.date === selectedDate && planSnapshot.week_number === weekNumber ? planSnapshot : null
  const [historyError, setHistoryError] = useState<string | null>(null)
  const lastToday = useRef(todayIso)
  const [historyDays, setHistoryDays] = useState<HistoryDaySummary[]>([])
  const [tab, setTab] = useState<Tab>('today')
  const [dark, setDark] = useState(false)
  const [fabOpen, setFabOpen] = useState(false)
  const [fabInitialTab, setFabInitialTab] = useState<'water' | 'blueprint' | 'manual' | 'photo'>('manual')
  const [prefillGrams, setPrefillGrams] = useState<number>()
  const [prefillFoodId, setPrefillFoodId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [planError, setPlanError] = useState<string | null>(null)
  const [notice, setNotice] = useState<ToastNotice | null>(null)
  const noticeSeq = useRef(0)
  const showNotice = useCallback((next: Omit<ToastNotice, 'id'>) => {
    noticeSeq.current += 1
    setNotice({ ...next, id: noticeSeq.current })
  }, [])
  useEffect(() => {
    if (!notice) return
    const ms = notice.undo ? 6500 : 4500
    const timer = window.setTimeout(() => {
      setNotice((cur) => (cur?.id === notice.id ? null : cur))
    }, ms)
    return () => window.clearTimeout(timer)
  }, [notice])
  const [outboxCount, setOutboxCount] = useState<number>(0)
  const [syncingOutbox, setSyncingOutbox] = useState<boolean>(false)

  const clampDate = useCallback(
    (iso: string) => {
      if (iso < APP_LAUNCH_DATE) return APP_LAUNCH_DATE
      if (iso > todayIso) return todayIso
      return iso
    },
    [todayIso],
  )

  const selectDate = (date: string) => {
    const next = clampDate(date)
    if (next === activeDate.current) return
    activeDate.current = next
    stateRequest.current += 1
    planRequest.current += 1
    setSelectedDate(next)
  }

  useEffect(() => {
    if (lastToday.current === todayIso || fabOpen) return
    const previousDay = lastToday.current
    lastToday.current = todayIso
    if (activeDate.current === previousDay && tab === 'today') {
      activeDate.current = todayIso
      setSelectedDate(todayIso)
    }
  }, [todayIso, tab, fabOpen])

  const openQuickSheet = useCallback((initialTab: 'water' | 'blueprint' | 'manual' | 'photo', foodId: string | null = null, grams?: number) => {
    setPrefillGrams(grams)
    setFabInitialTab(initialTab)
    setPrefillFoodId(foodId)
    setFabOpen(true)
  }, [])

  const openWeighPlate = useCallback((foodId: string, grams?: number) => {
    openQuickSheet('manual', foodId, grams)
  }, [openQuickSheet])

  const refreshHistory = useCallback(async () => {
    const sequence = ++historyRequest.current
    try {
      let hist: HistoryDaySummary[] | { days?: HistoryDaySummary[] }
      if (api && typeof api.get === 'function') {
        hist = await api.get<HistoryDaySummary[] | { days?: HistoryDaySummary[] }>(`${API_BASE}/history?days=90`)
      } else {
        const res = await fetch(`${API_BASE}/history?days=90`)
        if (!res.ok) throw new Error(`History HTTP ${res.status}`)
        hist = (await res.json()) as HistoryDaySummary[] | { days?: HistoryDaySummary[] }
      }
      const list = Array.isArray(hist) ? hist : Array.isArray(hist?.days) ? hist.days : []
      if (sequence === historyRequest.current) { setHistoryDays(list); setHistoryError(null) }
    } catch (err) {
      if (sequence === historyRequest.current) setHistoryError(err instanceof Error ? err.message : 'Could not load history')
    }
  }, [api])

  const refreshPlan = useCallback(
    async (wk: number, targetDate: string = activeDate.current) => {
      if (targetDate !== activeDate.current || wk !== activeWeek.current) return
      const sequence = ++planRequest.current
      const isCurrent = () => sequence === planRequest.current && targetDate === activeDate.current && wk === activeWeek.current
      try {
        const url = `${API_BASE}/plan?week=${wk}&date=${encodeURIComponent(targetDate)}`
        let json: PlanPayload
        if (api && typeof api.get === 'function') {
          json = await api.get<PlanPayload>(url)
        } else {
          const res = await fetch(url)
          if (!res.ok) throw new Error(`Plan HTTP ${res.status}`)
          json = (await res.json()) as PlanPayload
        }
        if (!isCurrent()) return
        setPlan(json)
        setPlanError(null)
      } catch (err) {
        if (isCurrent()) setPlanError(err instanceof Error ? err.message : 'Could not load meal plan')
      }
    },
    [api],
  )

  const refresh = useCallback(
    async (targetDate: string = activeDate.current, loadProfileWeek = false) => {
      if (targetDate !== activeDate.current) return
      const sequence = ++stateRequest.current
      const previousPlanRequest = planRequest.current
      const isCurrent = () => sequence === stateRequest.current && targetDate === activeDate.current
      const url = `${API_BASE}/state?date=${encodeURIComponent(targetDate)}`
      for (let attempt = 0; isCurrent(); attempt += 1) {
        try {
          let json: SomaticState
          if (api && typeof api.get === 'function') {
            json = await api.get<SomaticState>(url)
          } else {
            const res = await fetch(url)
            if (!res.ok) throw new Error(`HTTP ${res.status}`)
            json = (await res.json()) as SomaticState
          }
          if (!isCurrent()) return
          setState(json)
          setError(null)
          if (loadProfileWeek && previousPlanRequest === planRequest.current) {
            activeWeek.current = json.profile?.protocol_week ?? 1
            setWeekNumber(activeWeek.current)
          }
          void refreshHistory()
          void refreshPlan(activeWeek.current, targetDate)
          return
        } catch (err) {
          if (!isCurrent()) return
          const msg = err instanceof Error ? err.message : 'Failed to load SOMATIC state'
          if (attempt >= 5 || (!msg.includes('502') && !msg.includes('reachable backend'))) {
            setError(msg)
            return
          }
          setError('Starting SOMATIC backend…')
          await new Promise((resolve) => setTimeout(resolve, 1500))
        }
      }
    },
    [api, refreshHistory, refreshPlan],
  )

  useEffect(() => {
    void refresh(selectedDate, true)
    return () => {
      stateRequest.current += 1
      planRequest.current += 1
      historyRequest.current += 1
    }
  }, [refresh, selectedDate])

  const sendServerPost = useCallback(
    async <T = Record<string, unknown>>(endpoint: string, body: Record<string, unknown>): Promise<T> => {
      if (api && typeof api.post === 'function') {
        return (await api.post(`${API_BASE}/${endpoint}`, body)) as unknown as T
      }
      const res = await fetch(`${API_BASE}/${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!res.ok) {
        let detail = `POST ${endpoint} failed (${res.status})`
        try {
          const parsed = (await res.json()) as { error?: string; detail?: string; message?: string }
          detail = parsed.message || parsed.detail || parsed.error || detail
        } catch {
          // Ignore non-JSON error body
        }
        const err = new Error(detail) as Error & { status?: number }
        err.status = res.status
        throw err
      }
      return (await res.json()) as T
    },
    [api],
  )

  const refreshOutboxCount = useCallback(async () => {
    try {
      const count = await countOutboxMutations()
      setOutboxCount(count)
    } catch {
      // Non-blocking IndexedDB read
    }
  }, [])

  const flushOutboxQueue = useCallback(async () => {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) return
    setSyncingOutbox(true)
    try {
      const result = await flushSyncOutbox(async (endpoint, payload) => {
        await sendServerPost(endpoint, payload)
      })
      setOutboxCount(result.remaining)
      if (result.sent > 0) {
        showNotice({
          title: 'Synced offline entries',
          detail: `${result.sent} pending entr${result.sent === 1 ? 'y' : 'ies'} saved.`,
          tone: 'sage',
        })
        await refresh()
      }
      if (result.lastError) setError(result.dropped
        ? 'An entry could not be saved. ' + result.lastError
        : 'Sync is waiting for your gateway. ' + result.lastError)
    } finally {
      setSyncingOutbox(false)
    }
  }, [refresh, sendServerPost, showNotice])

  useEffect(() => {
    refreshOutboxCount().then(() => {
      flushOutboxQueue()
    })
    const onOnline = () => {
      flushOutboxQueue()
    }
    window.addEventListener('online', onOnline)
    return () => window.removeEventListener('online', onOnline)
  }, [flushOutboxQueue, refreshOutboxCount])

  useEffect(() => {
    if (!outboxCount) return
    const timer = window.setInterval(() => { if (!document.hidden) void flushOutboxQueue() }, 30_000)
    return () => window.clearInterval(timer)
  }, [outboxCount, flushOutboxQueue])

  const postMutation = useCallback(
    async (endpoint: string, payload: Record<string, unknown>) => {
      const mutationId = `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        mutation_id: mutationId,
      }
      const prevStrengthIds = new Set(snapshot?.strength_progress?.today_logs?.map((l) => l.id) ?? [])
      const prevWorkoutIds = new Set(snapshot?.workouts_14d?.map((w) => w.id) ?? [])
      try {
        const json = await sendServerPost<SomaticState>(endpoint, body)
        if (json.today === activeDate.current && selectedDate === activeDate.current) {
          stateRequest.current += 1
          setState(json)
          setError(null)
          void refreshPlan(activeWeek.current, selectedDate)
        }
        const dateLabel = formatDisplayDate(selectedDate)
        if (endpoint === 'strength/log') {
          const exName = String(payload.exercise_name || payload.exercise_id || 'Exercise')
          const sets = Number(payload.sets_completed ?? 0)
          const reps = Number(payload.reps ?? 0)
          const weight = Number(payload.weight_kg ?? 0)
          const rpe = payload.rpe !== undefined ? ` · RPE ${payload.rpe}` : ''
          const unit = payload.is_timed_sec ? 's' : ''
          const weightTxt = weight > 0 ? `${weight} kg` : 'BW'
          const isUpdate = Boolean(payload.entry_id)
          const createdLog = !isUpdate
            ? (json.strength_progress?.today_logs ?? []).find(
                (l) => !prevStrengthIds.has(l.id) && l.exercise_id === payload.exercise_id,
              ) ?? (json.strength_progress?.today_logs ?? []).find((l) => l.exercise_id === payload.exercise_id)
            : undefined
          showNotice({
            title: isUpdate ? `Updated ${exName}` : `Recorded ${exName}`,
            detail: `${sets}×${reps}${unit} @ ${weightTxt}${rpe} · ${dateLabel}`,
            tone: 'sage',
            undo: createdLog ? { label: 'Undo', endpoint: 'workout/delete', payload: { id: createdLog.id } } : undefined,
          })
        } else if (endpoint === 'workout') {
          const exLabel =
            EXERCISE_CATALOG.find((e) => e.id === payload.exercise_id)?.name ??
            String(payload.modality || 'Activity').replaceAll('_', ' ')
          const dur = Number(payload.duration_min ?? 0)
          const createdWorkout = (json.workouts_14d ?? []).find((w) => !prevWorkoutIds.has(w.id))
          showNotice({
            title: `Recorded ${exLabel}`,
            detail: `${dur > 0 ? `${dur} min · ` : ''}${dateLabel}`,
            tone: 'sage',
            undo: createdWorkout ? { label: 'Undo', endpoint: 'workout/delete', payload: { id: createdWorkout.id } } : undefined,
          })
        } else if (endpoint.endsWith('/delete')) {
          showNotice({ title: 'Entry removed', detail: dateLabel, tone: 'amber' })
        } else if (endpoint === 'habits') {
          let title = 'Routine updated'
          if ('morning_stretch_done' in payload || 'stretch_steps' in payload) {
            if (payload.morning_stretch_done) {
              title = 'Morning stretch completed (12/12)'
            } else if (Array.isArray(payload.stretch_steps) && payload.stretch_steps.length > 0) {
              title = `Stretch progress saved (${payload.stretch_steps.length}/12)`
            } else {
              title = 'Morning stretch cleared'
            }
          } else if ('tva_vacuums_done' in payload) {
            title = payload.tva_vacuums_done ? 'TVA vacuum recorded' : 'TVA vacuum cleared'
          } else if ('steps_count' in payload) {
            title = `Steps updated (${Number(payload.steps_count).toLocaleString()})`
          } else if ('commute_to_work' in payload || 'commute_to_home' in payload) {
            title = 'Commute leg updated'
          } else if ('day_mode' in payload) {
            title = `Day mode set to ${String(payload.day_mode).replaceAll('_', ' ')}`
          }
          showNotice({ title, detail: dateLabel, tone: 'sage' })
        } else {
          const messages: Record<string, string> = {
            food: 'Meal saved',
            measurements: 'Measurements saved',
            mood: 'Check-in saved',
            water: 'Drink saved',
            'labels/save': 'Food label saved',
            'labels/upload': 'Photo saved for review',
          }
          showNotice({ title: messages[endpoint] ?? 'Changes saved', detail: dateLabel, tone: 'sage' })
        }
        void refreshHistory()
      } catch (err) {
        if (isRetryableSyncError(err)) {
          await enqueueOutboxMutation(endpoint, body)
          const pending = await countOutboxMutations()
          setOutboxCount(pending)
          showNotice({
            title: 'Saved offline — waiting to sync',
            detail: 'Keep this page open until your gateway reconnects.',
            tone: 'amber',
          })
          return
        }
        setError(err instanceof Error ? err.message : 'Request failed')
        throw err
      }
    },
    [refreshHistory, refreshPlan, selectedDate, sendServerPost, showNotice, snapshot],
  )

  const postPlanAction = useCallback(
    async (endpoint: string, payload: Record<string, unknown>) => {
      const mutationId = `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        week_number: payload.week_number ?? weekNumber,
        mutation_id: mutationId,
      }
      try {
        const json = await sendServerPost<{ state?: SomaticState; plan?: PlanPayload } & Record<string, unknown>>(endpoint, body)
        if (json.state?.today === activeDate.current && selectedDate === activeDate.current) {
          stateRequest.current += 1
          setState(json.state)
          setError(null)
        }
        if (json.plan?.date === activeDate.current && json.plan.week_number === activeWeek.current) {
          planRequest.current += 1
          setPlan(json.plan)
          setPlanError(null)
        }
        if (endpoint === 'plan/log-meal') showNotice({ title: 'Meal saved', detail: formatDisplayDate(selectedDate), tone: 'sage' })
        if (Array.isArray(json.shortfalls) && json.shortfalls.length > 0) {
          const names = (json.shortfalls as Array<{ food_id?: string; name?: string; shortfall_grams?: number }>)
            .map((s) => `${s.name || s.food_id || 'Item'}${s.shortfall_grams ? ` (-${s.shortfall_grams}g)` : ''}`)
            .slice(0, 3)
            .join(', ')
          showNotice({ title: 'Pantry low after logging', detail: names || 'Check Food → Pantry', tone: 'amber' })
        }
        refreshHistory()
        return json
      } catch (err) {
        if (isRetryableSyncError(err)) {
          await enqueueOutboxMutation(endpoint, body)
          const pending = await countOutboxMutations()
          setOutboxCount(pending)
          showNotice({
            title: 'Saved offline — waiting to sync',
            detail: 'Keep this page open until your gateway reconnects.',
            tone: 'amber',
          })
          return { queued: true, outbox_count: pending }
        }
        setError(err instanceof Error ? err.message : 'Request failed')
        throw err
      }
    },
    [refreshHistory, selectedDate, sendServerPost, showNotice, weekNumber],
  )

  const analyzeVision = useCallback(
    async (payload: VisionRequest): Promise<VisionAnalysisResponse> => {
      return sendServerPost<VisionAnalysisResponse>('vision/analyze', {
        ...payload,
        date: payload.date ?? selectedDate,
      })
    },
    [selectedDate, sendServerPost],
  )

  const handleChangeWeek = useCallback(
    async (wk: number) => {
      activeWeek.current = wk
      planRequest.current += 1
      setWeekNumber(wk)
      try {
        await postMutation('profile', { protocol_week: wk })
      } catch {
        // Non-blocking profile week persistence
      }
      await refreshPlan(wk, selectedDate)
    },
    [postMutation, refreshPlan, selectedDate],
  )

  const themeVars = getSomaticThemeVars(dark)

  const latestMeas = state?.measurements[0]
  const habitToday = state?.habits_14d.find((h) => h.date === state.today)
  const waterMl = state ? state.water_today.reduce((sum, w) => sum + w.amount_ml, 0) : 0
  const kcalToday = state ? state.food_today.reduce((sum, f) => sum + f.total_kcal, 0) : 0
  const proteinToday = state ? state.food_today.reduce((sum, f) => sum + f.total_protein_g, 0) : 0
  const navItems: Array<{ id: Tab; label: string; Icon: React.ComponentType<{ size?: number }> }> = [
    { id: 'today', label: 'Diary', Icon: CalendarIcon },
    { id: 'plan', label: 'Food', Icon: PlanNavIcon },
    { id: 'train', label: 'Activity', Icon: TrainNavIcon },
    { id: 'signals', label: 'Progress', Icon: SignalsNavIcon },
    { id: 'mind', label: 'Mind', Icon: MindNavIcon },
  ]
  const pageTop = useRef<HTMLDivElement>(null)
  function navigate(next: Tab) {
    setTab(next)
    pageTop.current?.scrollIntoView?.({ block: 'start' })
  }
  const sectionName = tab === 'body' ? 'Body map' : navItems.find(item => item.id === tab)?.label
  const workoutsToday = state ? state.workouts_14d.filter((w) => w.date === state.today) : []
  const selectedIsoDow = (() => {
    const d = new Date(`${selectedDate}T12:00:00`)
    return Number.isNaN(d.getTime()) ? 1 : ((d.getDay() + 6) % 7) + 1
  })()
  const plannedMealsToday = plan?.days?.find((d) => d.day_of_week === selectedIsoDow)?.meals ?? []
  const nextUnloggedMeal = plannedMealsToday.find((m) => !m.logged_today)
  const canStepBack = selectedDate > APP_LAUNCH_DATE
  const canStepForward = selectedDate < todayIso

  return (
    <SomaticThemeContext.Provider value={dark}>
      <div style={themeVars} className="somatic-root">
        <style>{SOMATIC_CSS}</style>

        <div className="somatic-container">
          <header ref={pageTop} className="somatic-header">
            <div className="somatic-brand"><BodyNavIcon size={20} /> Somatic</div>
            <nav aria-label="Somatic sections" className="somatic-desktop-nav">
              {navItems.map(({ id, label, Icon }) => (
                <button key={id} type="button" className="somatic-chip" aria-current={(tab === id || (id === 'signals' && tab === 'body')) ? 'page' : undefined}
                  onClick={() => navigate(id)}><Icon size={15} />{label}</button>
              ))}
            </nav>
            <button type="button" className="somatic-icon-btn" onClick={() => setDark(!dark)} aria-label="Switch color theme">
              {dark ? <SunThemeIcon size={17} /> : <MoonThemeIcon size={17} />}
            </button>
          </header>
          <div className="somatic-page-heading">
            <h1>{tab === 'today' ? (selectedDate === todayIso ? 'Today' : 'Day diary') : sectionName}</h1>
            <div className="somatic-day-picker">
              <button type="button" aria-label="Previous day" disabled={!canStepBack} onClick={() => selectDate(shiftIsoDate(selectedDate, -1))}><ChevronLeftIcon size={15} /></button>
              <span>{formatDisplayDate(selectedDate)}</span>
              <button type="button" aria-label="Next day" disabled={!canStepForward} onClick={() => selectDate(shiftIsoDate(selectedDate, 1))}><ChevronRightIcon size={15} /></button>
            </div>
            {selectedDate !== todayIso && <button className="somatic-chip" onClick={() => selectDate(todayIso)}>Back to today</button>}
          </div>
          {!state && !error && <p role="status">Loading your diary…</p>}
          {error && <div role="alert" className="somatic-banner-rust">{error} <button className="somatic-chip" onClick={() => void refresh()}>Retry</button></div>}
          {planError && <div role="alert" className="somatic-banner-amber">Meal plan unavailable. <button className="somatic-chip" onClick={() => void refreshPlan(weekNumber)}>Retry plan</button></div>}
          {historyError && <div role="alert" className="somatic-banner-amber">History unavailable. <button className="somatic-chip" onClick={() => void refreshHistory()}>Retry history</button></div>}
        {outboxCount > 0 && (
          <div className="somatic-banner-amber" style={{ marginBottom: 12, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <span className="somatic-mono" style={{ fontSize: 11 }}>
              {outboxCount} {outboxCount === 1 ? 'entry' : 'entries'} waiting to sync.
            </span>
            <button
              type="button"
              disabled={syncingOutbox}
              onClick={() => flushOutboxQueue()}
              className="somatic-chip"
              style={{ minHeight: 36 }}
            >
              {syncingOutbox ? 'Syncing…' : 'Retry Sync'}
            </button>
          </div>
        )}

        {state && (
          <>
            {tab === 'today' && (
              <main className="somatic-diary somatic-enter">
                <section className="somatic-intake">
                  <div className="somatic-intake-head"><h2>Daily intake</h2><button onClick={() => navigate('signals')}>View progress →</button></div>
                  <div className="somatic-energy"><strong>{Math.round(kcalToday).toLocaleString()}</strong><span> / {state.diagnostics.targets.kcal.toLocaleString()} kcal</span></div>
                  <progress aria-label="Calories logged" value={kcalToday} max={state.diagnostics.targets.kcal} />
                  <div className="somatic-stat-row">
                    <div><span>Protein</span><strong>{Math.round(proteinToday)} g</strong></div>
                    <div><span>Water</span><strong>{Number((waterMl / 1000).toFixed(2))} L</strong></div>
                    <div><span>Activity</span><strong>{workoutsToday.reduce((n, w) => n + w.duration_min, 0)} min</strong></div>
                  </div>
                </section>
                <section className="somatic-action-section"><h2>Add to your diary</h2>
                  <div className="somatic-action-grid">
                    <button onClick={() => openQuickSheet('manual')}><PlateMealIcon size={22} />Log food</button>
                    <button onClick={() => openQuickSheet('photo')}><CameraUploadIcon size={22} />Meal photo</button>
                    <button onClick={() => navigate('train')}><TrainNavIcon size={22} />Log activity</button>
                    <button onClick={() => openQuickSheet('water')}><WaterDropIcon size={22} />Log water</button>
                  </div>
                </section>
                {nextUnloggedMeal && <button className="somatic-next-meal" onClick={() => openQuickSheet('blueprint')}>
                  <CalendarIcon size={20}/><span><small>Next planned meal · {nextUnloggedMeal.meal_slot.replaceAll('_', ' ')}</small><strong>{nextUnloggedMeal.title}</strong></span><ChevronRightIcon size={18}/>
                </button>}
                <DayJournal state={state} onRemove={(endpoint, id) => postMutation(endpoint, { id })}/>
                <button className="somatic-btn" onClick={() => navigate('body')}><BodyNavIcon size={18}/> Explore body map</button>
              </main>
            )}
            {tab === 'body' && (
              <section className="somatic-card somatic-map-panel somatic-enter">
                <button className="somatic-chip" onClick={() => navigate('signals')}>← Progress</button>
                <h2 className="somatic-serif">{workoutsToday.length ? 'Activity on this day' : 'Training history'}</h2>
                <p>{workoutsToday.length
                  ? 'Green highlights show the muscles in your logged sessions. Rotate the figure and tap a muscle for its history.'
                  : 'No sessions logged for this day. Tap a muscle to see whether you trained it this week.'}</p>
                <button className="somatic-btn" onClick={() => navigate('train')}>Log an activity</button>
                <p className="somatic-help">{latestMeas ? 'Measurement from ' + formatDisplayDate(latestMeas.date) : 'Showing your profile baseline'} · illustrative body map</p>
                  <SomaticFigureSvg
                    weightKg={latestMeas?.weight_kg ?? state.profile.baseline_weight_kg}
                    waistCm={latestMeas?.waist_cm ?? state.profile.baseline_waist_cm}
                    heightCm={state.profile.height_cm}
                    neckCm={latestMeas?.neck_cm ?? 41}
                    goalWaistCm={state.profile.goal_waist_cm}
                    targetWeightKg={(state.profile.target_weight_min_kg + state.profile.target_weight_max_kg) / 2}
                    chestCm={latestMeas?.chest_cm ?? 110}
                    hipCm={latestMeas?.hip_cm ?? 106}
                    navyBfPct={latestMeas?.navy_bf_pct ?? 24.4}
                    dark={dark}
                    muscleStatus={state.diagnostics.muscle_activation_map ?? {}}
                    alerts={{
                      brainProcessingDeficit: false,
                      hydrationPct: state.diagnostics.hydration_pct ?? 0,
                      hydrationCritical: false,
                      sedentaryStagnation: false,
                      stiffnessRisk: false,
                    }}
                  />
              </section>
            )}

            {tab === 'plan' && (<>
              <div className="somatic-section-actions"><button className="somatic-btn-primary" onClick={() => openQuickSheet('manual')}>Log food</button><button className="somatic-btn" onClick={() => openQuickSheet('photo')}><CameraUploadIcon size={17}/> Meal photo</button></div>
              <PlanView
                plan={plan}
                weekNumber={weekNumber}
                onChangeWeek={handleChangeWeek}
                effectiveDayMode={state.diagnostics.effective_day_mode}
                baseDayMode={habitToday?.day_mode}
                daysUntilLeptinRefeed={state.diagnostics.days_until_leptin_refeed}
                dietStartDate={state.profile.diet_start_date}
                onSetDayMode={async (mode) => {
                  await postMutation('habits', { day_mode: mode })
                }}
                onLogPlannedMeal={async (mealEntryId) => {
                  await postPlanAction('plan/log-meal', { meal_entry_id: mealEntryId })
                }}
                onUpdatePlannedMeal={async (mealEntryId, items, applyFuture) => {
                  await postPlanAction('plan/update-meal', {
                    meal_entry_id: mealEntryId,
                    items,
                    apply_to_future_weeks: applyFuture,
                  })
                }}
                onRestockPantry={async (items, mode = 'add') => {
                  await postPlanAction('pantry/restock', { items, mode })
                }}
                onExportReminders={async (listName) => {
                  const res = await postPlanAction('shopping/export-reminders', { list_name: listName })
                  return res as {
                    exported: boolean
                    list_name?: string
                    created_count?: number
                    skipped_count?: number
                    error?: string
                    fallback_text?: string
                  }
                }}
              /></>
            )}

            {tab === 'train' && (
              <TrainView key={state.today}
                state={state}
                onLogWorkout={(p) => postMutation('workout', p)}
                onLogStrength={(p) => postMutation('strength/log', p)}
                onToggleHabit={(p) => postMutation('habits', p)}
                onDeleteWorkout={(id) => postMutation('workout/delete', { id })}
              />
            )}

            {tab === 'signals' && (<>
              <button className="somatic-next-meal" onClick={() => navigate('body')}><BodyNavIcon size={22}/><span><strong>Body map</strong><small>Measurements and muscles trained</small></span><ChevronRightIcon size={18}/></button>
              <SignalsView
                state={state}
                historyDays={historyDays}
                onSelectDate={(iso) => {
                  selectDate(iso)
                  navigate('today')
                }}
                onToggleHabit={(p) => postMutation('habits', p)}
                onLogMeasurement={(p) => postMutation('measurements', p)}
                onLogLab={(p) => postMutation('labs', p)}
                onOpenWeighPlate={openWeighPlate}
              /></>
            )}

            {tab === 'mind' && (
              <MindView
                state={state}
                onLogMood={(p) => postMutation('mood', p)}
                onDeleteMood={(id) => postMutation('mood/delete', { id })}
              />
            )}
          </>
        )}
      </div>

      <nav className="somatic-mobile-bar" aria-label="Somatic sections">
        <div className="somatic-mobile-bar-inner">
          {navItems.map(({ id, label, Icon }) => {
            const active = tab === id || (id === 'signals' && tab === 'body')
            return <button key={id} type="button" aria-current={active ? 'page' : undefined} onClick={() => navigate(id)}
              className={`somatic-nav-item ${active ? 'somatic-nav-item-active' : ''}`}><Icon size={20}/>{label}</button>
          })}
        </div>
      </nav>

      <ToastBanner
        notice={notice}
        onUndo={(undoAction) => {
          setNotice(null)
          void postMutation(undoAction.endpoint, undoAction.payload).catch(() => {})
        }}
        onDismiss={() => setNotice(null)}
      />

      {fabOpen && state && <CameraQuickSheet key={selectedDate}
        open={fabOpen}
        initialFoodId={prefillFoodId}
        initialGrams={prefillGrams}
        initialTab={fabInitialTab}
        plannedMealsToday={plannedMealsToday}
        customFoods={state.food_catalog ?? state.custom_foods}
        onLogPlannedMeal={async (mealEntryId) => {
          const result = await postPlanAction('plan/log-meal', { meal_entry_id: mealEntryId })
          return { foodLogId: typeof result.food_log_id === 'string' && !result.already_logged ? result.food_log_id : undefined }
        }}
        onClose={() => {
          setFabOpen(false)
          setPrefillFoodId(null)
        }}
        onLogWater={(ml, beverageType) => postMutation('water', { amount_ml: ml, beverage_type: beverageType })}
        onLogFood={(payload) => postMutation('food', payload)}
        onUploadLabel={(payload) => postMutation('labels/upload', payload)}
        onUndoPlannedMeal={(id) => postMutation('food/delete', { id })}
        onSaveLabel={(payload) => postMutation('labels/save', payload)}
        onAnalyzeVision={analyzeVision}
      />}
    </div>
    </SomaticThemeContext.Provider>
  )
}
