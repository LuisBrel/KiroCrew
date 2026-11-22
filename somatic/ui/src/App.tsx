import React, { useCallback, useEffect, useState } from 'react'
import { useAppApi } from '@kirocrew/app-sdk'
import { SOMATIC_CSS } from './somaticStyles'
import { SomaticThemeContext, getSomaticThemeVars } from './somaticTheme'
import SomaticFigureSvg from './components/SomaticFigureSvg'
import CameraQuickSheet from './components/CameraQuickSheet'
import CommuteStepsCard from './components/CommuteStepsCard'
import PlanView from './components/PlanView'
import TrainView from './components/TrainView'
import SignalsView from './components/SignalsView'
import MindView from './components/MindView'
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
  TrashIcon,
} from './components/SomaticIcons'
import { APP_LAUNCH_DATE, HistoryDaySummary, PlanPayload, SomaticState, formatDisplayDate } from './types'

type Tab = 'body' | 'plan' | 'train' | 'signals' | 'mind'
const API_BASE = '/apps/somatic/api'

function localIsoToday(): string {
  const now = new Date()
  const y = now.getFullYear()
  const m = String(now.getMonth() + 1).padStart(2, '0')
  const d = String(now.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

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

  const todayIso = localIsoToday()
  const [selectedDate, setSelectedDate] = useState<string>(todayIso)
  const [state, setState] = useState<SomaticState | null>(null)
  const [plan, setPlan] = useState<PlanPayload | null>(null)
  const [weekNumber, setWeekNumber] = useState<number>(1)
  const [historyDays, setHistoryDays] = useState<HistoryDaySummary[]>([])
  const [tab, setTab] = useState<Tab>('body')
  const [dark, setDark] = useState(false)
  const [fabOpen, setFabOpen] = useState(false)
  const [prefillFoodId, setPrefillFoodId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const clampDate = useCallback(
    (iso: string) => {
      if (iso < APP_LAUNCH_DATE) return APP_LAUNCH_DATE
      if (iso > todayIso) return todayIso
      return iso
    },
    [todayIso],
  )

  const openWeighPlate = useCallback((foodId: string) => {
    setPrefillFoodId(foodId)
    setFabOpen(true)
  }, [])

  const refreshHistory = useCallback(async () => {
    try {
      let hist: HistoryDaySummary[] | { days?: HistoryDaySummary[] }
      if (api && typeof api.get === 'function') {
        hist = await api.get<HistoryDaySummary[] | { days?: HistoryDaySummary[] }>(`${API_BASE}/history?days=90`)
      } else {
        const res = await fetch(`${API_BASE}/history?days=90`)
        if (!res.ok) return
        hist = (await res.json()) as HistoryDaySummary[] | { days?: HistoryDaySummary[] }
      }
      const list = Array.isArray(hist) ? hist : Array.isArray(hist?.days) ? hist.days : []
      setHistoryDays(list)
    } catch {
      // Non-blocking history summary refresh
    }
  }, [api])

  const refreshPlan = useCallback(
    async (wk: number = weekNumber, targetDate: string = selectedDate) => {
      try {
        const url = `${API_BASE}/plan?week=${wk}&date=${encodeURIComponent(targetDate)}`
        let json: PlanPayload
        if (api && typeof api.get === 'function') {
          json = await api.get<PlanPayload>(url)
        } else {
          const res = await fetch(url)
          if (!res.ok) return
          json = (await res.json()) as PlanPayload
        }
        setPlan(json)
      } catch {
        // Non-blocking plan refresh
      }
    },
    [api, selectedDate, weekNumber],
  )

  const refresh = useCallback(
    async (targetDate: string = selectedDate, attempt = 0) => {
      try {
        const url = `${API_BASE}/state?date=${encodeURIComponent(targetDate)}`
        let json: SomaticState
        if (api && typeof api.get === 'function') {
          json = await api.get<SomaticState>(url)
        } else {
          const res = await fetch(url)
          if (!res.ok) throw new Error(`HTTP ${res.status}`)
          json = (await res.json()) as SomaticState
        }
        setState(json)
        setError(null)
        const wk = json.profile?.protocol_week ?? weekNumber
        setWeekNumber(wk)
        refreshHistory()
        refreshPlan(wk, targetDate)
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Failed to load SOMATIC state'
        if (attempt < 5 && (msg.includes('502') || msg.includes('reachable backend'))) {
          setError('Starting SOMATIC backend…')
          setTimeout(() => refresh(targetDate, attempt + 1), 1500)
          return
        }
        setError(msg)
      }
    },
    [api, refreshHistory, refreshPlan, selectedDate, weekNumber],
  )

  useEffect(() => {
    refresh(selectedDate)
  }, [refresh, selectedDate])

  const postMutation = useCallback(
    async (endpoint: string, payload: Record<string, unknown>) => {
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        mutation_id: `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      }
      let json: SomaticState
      if (api && typeof api.post === 'function') {
        json = await api.post(`${API_BASE}/${endpoint}`, body)
      } else {
        const res = await fetch(`${API_BASE}/${endpoint}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        })
        if (!res.ok) throw new Error(`POST ${endpoint} failed (${res.status})`)
        json = (await res.json()) as SomaticState
      }
      setState(json)
      refreshHistory()
      refreshPlan(weekNumber, selectedDate)
    },
    [api, refreshHistory, refreshPlan, selectedDate, weekNumber],
  )

  const postPlanAction = useCallback(
    async (endpoint: string, payload: Record<string, unknown>) => {
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        week_number: payload.week_number ?? weekNumber,
        mutation_id: `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      }
      let json: { state?: SomaticState; plan?: PlanPayload } & Record<string, unknown>
      if (api && typeof api.post === 'function') {
        json = (await api.post(`${API_BASE}/${endpoint}`, body)) as unknown as {
          state?: SomaticState
          plan?: PlanPayload
        } & Record<string, unknown>
      } else {
        const res = await fetch(`${API_BASE}/${endpoint}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        })
        if (!res.ok) throw new Error(`POST ${endpoint} failed (${res.status})`)
        json = (await res.json()) as { state?: SomaticState; plan?: PlanPayload } & Record<string, unknown>
      }
      if (json.state) setState(json.state)
      if (json.plan) setPlan(json.plan)
      refreshHistory()
      return json
    },
    [api, refreshHistory, selectedDate, weekNumber],
  )

  const handleChangeWeek = useCallback(
    async (wk: number) => {
      setWeekNumber(wk)
      await refreshPlan(wk, selectedDate)
      try {
        await fetch(`${API_BASE}/profile`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ protocol_week: wk }),
        })
      } catch {
        // Non-blocking profile week persistence
      }
    },
    [refreshPlan, selectedDate],
  )

  const quickLogWalk = useCallback(async () => {
    await postMutation('habits', { commute_to_work: true })
    await postMutation('workout', {
      modality: 'zone2_mict',
      exercise_id: 'zone2_incline',
      target_muscles: ['calves', 'glutes', 'tibialis', 'hamstrings', 'quads'],
      duration_min: 38,
      met_value: 4.8,
      completed: true,
    })
  }, [postMutation])

  const themeVars = getSomaticThemeVars(dark)

  const latestMeas = state?.measurements[0]
  const habitToday = state?.habits_14d.find((h) => h.date === state.today) ?? state?.habits_14d[0]
  const waterMl = state ? state.water_today.reduce((sum, w) => sum + w.amount_ml, 0) : 0
  const kcalToday = state ? state.food_today.reduce((sum, f) => sum + f.total_kcal, 0) : 0
  const proteinToday = state ? state.food_today.reduce((sum, f) => sum + f.total_protein_g, 0) : 0
  const sfaToday = state ? state.food_today.reduce((sum, f) => sum + f.total_sfa_g, 0) : 0
  const solFiberToday = state ? state.food_today.reduce((sum, f) => sum + f.total_soluble_fiber_g, 0) : 0
  const targets = state?.diagnostics.targets ?? { kcal: 2670, protein_g: 215, sfa_cap_g: 15, soluble_fiber_g: 12 }

  const now = new Date()
  const hhmm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`
  const inEatingWindow = hhmm >= '11:30' && hhmm <= '19:30'

  const navItems: Array<{ id: Tab; label: string; Icon: React.ComponentType<{ size?: number }> }> = [
    { id: 'body', label: 'Body', Icon: BodyNavIcon },
    { id: 'plan', label: 'Plan', Icon: PlanNavIcon },
    { id: 'train', label: 'Train', Icon: TrainNavIcon },
    { id: 'signals', label: 'Signals', Icon: SignalsNavIcon },
    { id: 'mind', label: 'Mind', Icon: MindNavIcon },
  ]

  const workoutsToday = state ? state.workouts_14d.filter((w) => w.date === state.today) : []
  const canStepBack = selectedDate > APP_LAUNCH_DATE
  const canStepForward = selectedDate < todayIso

  return (
    <SomaticThemeContext.Provider value={dark}>
      <div style={themeVars} className="somatic-root">
        <style>{SOMATIC_CSS}</style>

        <div className="somatic-container">
          {/* Top Bar (Mobile + Desktop Nav) */}
          <header className="somatic-header">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flex: 1, minWidth: 0 }}>
              <div className="somatic-header-top">
                <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.12em', color: 'var(--s-muted)' }}>
                  Kirocrew // SOMATIC
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <button
                    type="button"
                    onClick={() => setFabOpen(true)}
                    className="somatic-btn-primary somatic-desktop-cta"
                    style={{ borderRadius: 999, padding: '8px 16px', minHeight: 38 }}
                  >
                    <CameraUploadIcon size={15} />
                    Quick Log
                  </button>
                  <button
                    type="button"
                    onClick={() => setDark(!dark)}
                    aria-label="Toggle Pearl or Night theme"
                    className="somatic-icon-btn"
                  >
                    {dark ? <SunThemeIcon size={16} /> : <MoonThemeIcon size={16} />}
                  </button>
                </div>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                  <span className="somatic-pill somatic-mono" style={{ fontSize: 10 }}>
                    {state?.diagnostics.effective_day_mode === 'med_survival'
                      ? 'MED Survival'
                      : `${state?.diagnostics.effective_day_mode === 'rest' ? 'Rest' : 'Train'} · ${targets.kcal.toLocaleString()} kcal`}
                  </span>
                  <span className={`somatic-pill somatic-mono ${inEatingWindow ? 'somatic-pill-sage' : ''}`} style={{ fontSize: 10 }}>
                    {inEatingWindow ? '16:8 Open (→19:30)' : '16:8 Fasted'}
                  </span>
                </div>

                {/* Historical Day Navigation Bar (DD Month YYYY, bounded >= 22 November 2026 & <= Today) */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                  <button
                    type="button"
                    disabled={!canStepBack}
                    onClick={() => setSelectedDate((d) => clampDate(shiftIsoDate(d, -1)))}
                    aria-label="Previous day"
                    className="somatic-chip"
                    style={{
                      minHeight: 28,
                      padding: '3px 7px',
                      color: 'var(--s-ink)',
                      opacity: canStepBack ? 1 : 0.35,
                      cursor: canStepBack ? 'pointer' : 'not-allowed',
                    }}
                  >
                    <ChevronLeftIcon size={13} />
                  </button>
                  <span className="somatic-pill somatic-mono" style={{ minHeight: 28, fontSize: 10, fontWeight: 600, padding: '3px 9px' }}>
                    <CalendarIcon size={11} />
                    {formatDisplayDate(selectedDate)}
                  </span>
                  <button
                    type="button"
                    disabled={!canStepForward}
                    onClick={() => setSelectedDate((d) => clampDate(shiftIsoDate(d, 1)))}
                    aria-label="Next day"
                    className="somatic-chip"
                    style={{
                      minHeight: 28,
                      padding: '3px 7px',
                      color: 'var(--s-ink)',
                      opacity: canStepForward ? 1 : 0.35,
                      cursor: canStepForward ? 'pointer' : 'not-allowed',
                    }}
                  >
                    <ChevronRightIcon size={13} />
                  </button>
                  {selectedDate !== todayIso && (
                    <button
                      type="button"
                      onClick={() => setSelectedDate(todayIso)}
                      className="somatic-chip somatic-chip-active"
                      style={{ minHeight: 28, fontSize: 10, padding: '3px 8px' }}
                    >
                      Today
                    </button>
                  )}
                </div>
              </div>
            </div>

            {/* Desktop Navigation Pills */}
            <div className="somatic-desktop-nav">
              {navItems.map(({ id, label, Icon }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => setTab(id)}
                  className="somatic-chip"
                  style={
                    tab === id
                      ? { background: 'var(--s-sage)', borderColor: 'var(--s-sage)', color: '#ffffff' }
                      : { border: 'none', background: 'transparent' }
                  }
                >
                  <Icon size={14} />
                  {label}
                </button>
              ))}
            </div>
          </header>

        {error && <div className="somatic-banner-rust" style={{ marginBottom: 12 }}>{error}</div>}

        {state && (
          <>
            {state.diagnostics.short_sleep_defense_active && (
              <div className="somatic-banner-amber" style={{ marginBottom: 14 }}>
                <strong>Short-Sleep Defense (&lt;6h):</strong> Calories locked at {targets.kcal} kcal · Kitchen close 19:30 · Anchor &gt;190g protein.
              </div>
            )}

            {tab === 'body' && (
              <div className="somatic-body-layout">
                <div className="somatic-card" style={{ borderRadius: 24 }}>
                  <SomaticFigureSvg
                    weightKg={latestMeas?.weight_kg ?? 104.0}
                    waistCm={latestMeas?.waist_cm ?? 101.0}
                    chestCm={latestMeas?.chest_cm ?? 110}
                    hipCm={latestMeas?.hip_cm ?? 106}
                    navyBfPct={latestMeas?.navy_bf_pct ?? 24.4}
                    dark={dark}
                    muscleStatus={state.diagnostics.muscle_activation_map ?? {}}
                    alerts={{
                      brainProcessingDeficit: Boolean(state.diagnostics.brain_deficit_active),
                      hydrationPct: state.diagnostics.hydration_pct ?? 0,
                      hydrationCritical: Boolean(state.diagnostics.hydration_critical),
                      sedentaryStagnation: Boolean(state.diagnostics.sedentary_stagnation),
                      stiffnessRisk: Boolean(state.diagnostics.stiffness_warning_active),
                    }}
                    missingBrainNutrients={state.diagnostics.missing_brain_nutrients ?? []}
                    nutrientGaps={state.diagnostics.nutrient_gaps ?? []}
                    onOpenWeighPlate={openWeighPlate}
                    onQuickLogWater={(ml, bev) => postMutation('water', { amount_ml: ml, beverage_type: bev })}
                    onQuickLogWalk={quickLogWalk}
                    onQuickLogStretch={() => postMutation('habits', { morning_stretch_done: 1 })}
                  />
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {/* Consolidated 5-Pill HUD */}
                  <div className="somatic-grid-2">
                  <button type="button" onClick={() => setFabOpen(true)} className="somatic-card-btn">
                    <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>Energy &amp; Protein</div>
                    <div className="somatic-mono" style={{ fontSize: 15, fontWeight: 600, marginTop: 4 }}>
                      {Math.round(kcalToday)} / {targets.kcal} kcal
                    </div>
                    <div className="somatic-mono" style={{ fontSize: 12, color: 'var(--s-sage)', marginTop: 3 }}>
                      {Math.round(proteinToday)} / {targets.protein_g} g P
                    </div>
                  </button>

                  <button type="button" onClick={() => setTab('signals')} className="somatic-card-btn">
                    <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>LIPOGAIN &amp; Fiber</div>
                    <div
                      className="somatic-mono"
                      style={{
                        fontSize: 15,
                        fontWeight: 600,
                        marginTop: 4,
                        color: sfaToday > 15 ? 'var(--s-rust)' : 'var(--s-ink)',
                      }}
                    >
                      SFA {sfaToday.toFixed(1)} / &lt;15 g
                    </div>
                    <div className="somatic-mono" style={{ fontSize: 12, color: 'var(--s-sage)', marginTop: 3 }}>
                      Sol. Fiber {solFiberToday.toFixed(1)} / 12 g
                    </div>
                  </button>

                  <button type="button" onClick={() => setFabOpen(true)} className="somatic-card-btn">
                    <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>Hydration (3.5–4.0 L)</div>
                    <div className="somatic-mono" style={{ fontSize: 15, fontWeight: 600, marginTop: 4 }}>
                      {(waterMl / 1000).toFixed(2)} / 3.75 L
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 3 }}>Tap to quick-log</div>
                  </button>

                  <button type="button" onClick={() => setTab('train')} className="somatic-card-btn">
                    <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>Weekly MET-Min</div>
                    <div className="somatic-mono" style={{ fontSize: 15, fontWeight: 600, marginTop: 4, color: 'var(--s-sage)' }}>
                      {state.diagnostics.weekly_met_min} / 1,100
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 3 }}>
                      {(state.diagnostics.commute_km ?? 0).toFixed(1)} km · {(habitToday?.steps_count ?? 0).toLocaleString()} steps
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => setTab('mind')}
                    className="somatic-card-btn"
                    style={{ gridColumn: '1 / -1', display: 'flex', alignItems: 'center', justifyContent: 'space-between', minHeight: 68 }}
                  >
                    <div>
                      <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>Emotional Pulse &amp; Sleep</div>
                      <div style={{ fontSize: 14, fontWeight: 600, marginTop: 3, textTransform: 'capitalize' }}>
                        {state.moods_14d[0]?.mood?.replace(/_/g, ' ') ?? 'Check in'} · {habitToday?.sleep_hours ?? 7.5}h sleep
                      </div>
                    </div>
                    <span className="somatic-mono" style={{ fontSize: 12, color: 'var(--s-sage)', fontWeight: 600 }}>Log →</span>
                  </button>
                  </div>

                  {/* Consolidated Daily Commute & Steps Check-In */}
                  <CommuteStepsCard
                    commuteToWork={Boolean(habitToday?.commute_to_work)}
                    commuteToHome={Boolean(habitToday?.commute_to_home)}
                    commuteKm={state.diagnostics.commute_km ?? 0}
                    stepsCount={habitToday?.steps_count ?? 0}
                    badgeText={`Target: ${targets.kcal.toLocaleString()} kcal`}
                    badgeStyle={{ color: 'var(--s-sage)' }}
                    footerNote={`${(state.diagnostics.commute_km ?? 0).toFixed(1)} km commute · ${(habitToday?.steps_count ?? 0).toLocaleString()} steps${state.diagnostics.targets.kcal_reason ? ` · ${state.diagnostics.targets.kcal_reason}` : ''}`}
                    onToggleCommute={async (patch) => {
                      await postMutation('habits', patch)
                    }}
                    onSaveSteps={async (steps) => {
                      await postMutation('habits', { steps_count: steps })
                    }}
                  />

                  {/* Logged Intake & Activity Review / Undo */}
                  <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <h3 className="somatic-serif" style={{ fontSize: 16, fontWeight: 600, margin: 0 }}>
                        Logged Today ({formatDisplayDate(state.today)})
                      </h3>
                      <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                        Review / Undo
                      </span>
                    </div>

                    {state.food_today.length === 0 && state.water_today.length === 0 && workoutsToday.length === 0 ? (
                      <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>
                        No food, drinks, or workouts logged yet on {formatDisplayDate(state.today)}.
                      </div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 240, overflowY: 'auto' }}>
                        {state.food_today.map((f) => {
                          const itemLabel =
                            f.items && f.items.length > 0
                              ? f.items.map((it) => `${it.grams ? `${it.grams}g ` : ''}${it.name}`).join(', ')
                              : f.meal_slot.replace('_', ' ')
                          return (
                            <div
                              key={f.id}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                gap: 8,
                                padding: '6px 9px',
                                borderRadius: 10,
                                border: '1px solid var(--s-border)',
                                background: 'var(--s-bg)',
                                fontSize: 11,
                              }}
                            >
                              <div style={{ minWidth: 0, flex: 1 }}>
                                <div style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                  {itemLabel}
                                </div>
                                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                                  {Math.round(f.total_kcal)} kcal · {Math.round(f.total_protein_g)}g P · SFA {f.total_sfa_g.toFixed(1)}g
                                </div>
                              </div>
                              <button
                                type="button"
                                onClick={() => postMutation('food/delete', { id: f.id })}
                                aria-label="Remove food entry"
                                className="somatic-icon-btn somatic-icon-btn-danger"
                                style={{ width: 32, height: 32 }}
                              >
                                <TrashIcon size={13} />
                              </button>
                            </div>
                          )
                        })}

                        {state.water_today.map((w) => (
                          <div
                            key={w.id}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              gap: 8,
                              padding: '6px 9px',
                              borderRadius: 10,
                              border: '1px solid var(--s-border)',
                              background: 'var(--s-bg)',
                              fontSize: 11,
                            }}
                          >
                            <span
                              className="somatic-mono"
                              style={{ minWidth: 0, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}
                            >
                              +{w.amount_ml} ml {w.beverage_type.replace(/_/g, ' ')}
                            </span>
                            <button
                              type="button"
                              onClick={() => postMutation('water/delete', { id: w.id })}
                              aria-label="Remove water entry"
                              className="somatic-icon-btn somatic-icon-btn-danger"
                              style={{ width: 32, height: 32 }}
                            >
                              <TrashIcon size={13} />
                            </button>
                          </div>
                        ))}

                        {workoutsToday.map((wk) => {
                          const ex0 = wk.exercises?.[0]
                          const label = ex0?.name
                            ? `${ex0.name} · ${ex0.sets ?? 3}×${ex0.reps ?? 8} @ ${ex0.weight_kg ?? 0}kg${ex0.rpe ? ` (RPE ${ex0.rpe})` : ''}`
                            : `Workout: ${wk.modality} · ${wk.duration_min}m`
                          return (
                            <div
                              key={wk.id}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                gap: 8,
                                padding: '6px 9px',
                                borderRadius: 10,
                                border: '1px solid var(--s-border)',
                                background: 'var(--s-bg)',
                                fontSize: 11,
                              }}
                            >
                              <span
                                className="somatic-mono"
                                style={{ minWidth: 0, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}
                              >
                                {label} (+{Math.round(wk.met_minutes)} MET-m)
                              </span>
                              <button
                                type="button"
                                onClick={() => postMutation('workout/delete', { id: wk.id })}
                                aria-label="Remove workout entry"
                                className="somatic-icon-btn somatic-icon-btn-danger"
                                style={{ width: 32, height: 32 }}
                              >
                                <TrashIcon size={13} />
                              </button>
                            </div>
                          )
                        })}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {tab === 'plan' && (
              <PlanView
                plan={plan}
                weekNumber={weekNumber}
                onChangeWeek={handleChangeWeek}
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
              />
            )}

            {tab === 'train' && (
              <TrainView
                state={state}
                onLogWorkout={(p) => postMutation('workout', p)}
                onLogStrength={(p) => postMutation('workout', { ...p, is_strength_log: true })}
                onToggleHabit={(p) => postMutation('habits', p)}
                onDeleteWorkout={(id) => postMutation('workout/delete', { id })}
              />
            )}

            {tab === 'signals' && (
              <SignalsView
                state={state}
                historyDays={historyDays}
                onSelectDate={(iso) => {
                  setSelectedDate(clampDate(iso))
                  setTab('body')
                }}
                onToggleHabit={(p) => postMutation('habits', p)}
                onLogMeasurement={(p) => postMutation('measurements', p)}
                onLogLab={(p) => postMutation('labs', p)}
                onOpenWeighPlate={openWeighPlate}
              />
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

      {/* Bottom 5-Slot Mobile Navigation + Centered Camera FAB (hidden on >=768px desktop) */}
      <nav className="somatic-mobile-bar">
        <div className="somatic-mobile-bar-inner">
          {navItems.slice(0, 2).map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`somatic-nav-item ${tab === id ? 'somatic-nav-item-active' : ''}`}
            >
              <Icon size={20} />
              {label}
            </button>
          ))}

          <button type="button" onClick={() => setFabOpen(true)} aria-label="Quick Capture" className="somatic-fab">
            <CameraUploadIcon size={22} />
          </button>

          {navItems.slice(2).map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`somatic-nav-item ${tab === id ? 'somatic-nav-item-active' : ''}`}
            >
              <Icon size={20} />
              {label}
            </button>
          ))}
        </div>
      </nav>

      <CameraQuickSheet
        open={fabOpen}
        initialFoodId={prefillFoodId}
        onClose={() => {
          setFabOpen(false)
          setPrefillFoodId(null)
        }}
        onLogWater={(ml, beverageType) => postMutation('water', { amount_ml: ml, beverage_type: beverageType })}
        onLogFood={(payload) => postMutation('food', payload)}
        onUploadLabel={(payload) => postMutation('labels/upload', payload)}
      />
    </div>
    </SomaticThemeContext.Provider>
  )
}
