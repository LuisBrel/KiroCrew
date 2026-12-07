import { useEffect, useState } from 'react'
import { HistoryDaySummary, HomaValues, LabPhase, SomaticState, formatDisplayDate } from '../types'
import HydrationHeatmap from './HydrationHeatmap'
import HomaCalculator from './HomaCalculator'
import { ChemicalExposure, FoodFrequency, MicronutrientInspector } from './SignalsNutrition'
import { CalendarIcon, CameraUploadIcon, CheckIcon } from './SomaticIcons'

interface Props {
  state: SomaticState
  historyDays: HistoryDaySummary[]
  onSelectDate: (isoDate: string) => void
  onToggleHabit: (patch: Record<string, unknown>) => Promise<void>
  onLogMeasurement: (payload: Record<string, unknown>) => Promise<void>
  onLogLab: (payload: Record<string, unknown>) => Promise<void>
  onOpenWeighPlate?: (foodId: string, grams?: number) => void
}

function formatLabDelta(latest: number | null | undefined, baseline: number | null | undefined) {
  if (latest == null || baseline == null) return ''
  const delta = Number((latest - baseline).toFixed(1))
  return ` (${delta >= 0 ? '+' : ''}${delta})`
}

export default function SignalsView({
  state,
  historyDays,
  onSelectDate,
  onToggleHabit,
  onLogMeasurement,
  onLogLab,
  onOpenWeighPlate,
}: Props) {
  const habitToday = state.habits_14d.find((h) => h.date === state.today) || {
    date: state.today,
    day_mode: state.diagnostics.effective_day_mode,
    sleep_hours: 7.5,
    steps_count: 0,
    tva_vacuums_done: 0,
    etre_168_adhered: 0,
    caffeine_before_1400: 1,
    kitchen_closed_1930: 0,
    screens_off_2130: 0,
    epa_dha_2000mg: 0,
    morning_stretch_done: 0,
    commute_to_work: 0,
    commute_to_home: 0,
    reading_20_pages: 0,
  }

  const latestMeas = state.measurements[0]
  const latestWeight = latestMeas?.weight_kg ?? state.profile.baseline_weight_kg
  const latestWaist = latestMeas?.waist_cm ?? state.profile.baseline_waist_cm
  const [weightKg, setWeightKg] = useState(latestWeight)
  const [waistCm, setWaistCm] = useState(latestWaist)
  const [tension, setTension] = useState(latestMeas?.peritoneal_tension_score ?? 4)
  const [sleepInput, setSleepInput] = useState(habitToday.sleep_hours)
  const [stepsInput, setStepsInput] = useState(habitToday.steps_count)

  const [homaValues, setHomaValues] = useState<HomaValues>({
    fasting_glucose_mg_dl: null, fasting_insulin_uiu_ml: null, homa_ir: null,
  })
  const [labPhase, setLabPhase] = useState<LabPhase | null>(null)
  const phase = labPhase ?? (state.labs.length === 0 ? 'baseline' : 'week_12')
  const [alt, setAlt] = useState('')
  const [tg, setTg] = useState('')
  const [hba1c, setHba1c] = useState('')
  const [showAllHistory, setShowAllHistory] = useState(false)

  useEffect(() => {
    setSleepInput(habitToday.sleep_hours)
    setStepsInput(habitToday.steps_count)
  }, [habitToday.sleep_hours, habitToday.steps_count, state.today])

  useEffect(() => {
    setWeightKg(latestWeight)
    setWaistCm(latestWaist)
    setTension(latestMeas?.peritoneal_tension_score ?? 4)
  }, [latestMeas?.id, latestWeight, latestWaist, latestMeas?.peritoneal_tension_score])

  const habitItems = [
    { key: 'morning_stretch_done', label: 'Crocodile Stretch', val: habitToday.morning_stretch_done ?? 0 },
    { key: 'tva_vacuums_done', label: 'TVA Vacuums', val: habitToday.tva_vacuums_done },
    { key: 'commute_to_work', label: 'To Work (3.1 km)', val: habitToday.commute_to_work ?? 0 },
    { key: 'commute_to_home', label: 'To Home (3.1 km)', val: habitToday.commute_to_home ?? 0 },
    { key: 'etre_168_adhered', label: '16:8 eTRE', val: habitToday.etre_168_adhered },
    { key: 'caffeine_before_1400', label: 'Caffeine < 14:00', val: habitToday.caffeine_before_1400 },
    { key: 'kitchen_closed_1930', label: 'Kitchen Close 19:30', val: habitToday.kitchen_closed_1930 },
    { key: 'screens_off_2130', label: 'Screens Off 21:30', val: habitToday.screens_off_2130 },
    { key: 'reading_20_pages', label: '20 Pages Reading', val: habitToday.reading_20_pages ?? 0 },
    { key: 'epa_dha_2000mg', label: '2g EPA/DHA', val: habitToday.epa_dha_2000mg },
  ]

  const bannerClass = (sev: string) => {
    if (sev === 'warning') return 'somatic-banner-rust'
    if (sev === 'defense_active') return 'somatic-banner-amber'
    return 'somatic-banner-sage'
  }

  const pendingLabels = state.pending_labels ?? []

  return (
    <div className="somatic-signals-layout">
        {/* Complete Historical Day Log Timeline */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <CalendarIcon size={17} />
              <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                Complete Tracking History
              </h3>
            </div>
            <span className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-muted)' }}>
              {historyDays.length} days
            </span>
          </div>

          {historyDays.length === 0 ? (
            <p style={{ fontSize: 12, color: 'var(--s-muted)', margin: 0 }}>
              Historical summary appears here as daily logs accumulate.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 340, overflowY: 'auto' }}>
              {(showAllHistory ? historyDays : historyDays.slice(0, 7)).map((d) => {
                const isSelected = d.date === state.today
                return (
                  <button
                    key={d.date}
                    type="button"
                    onClick={() => onSelectDate(d.date)}
                    style={{
                      textAlign: 'left',
                      padding: 10,
                      borderRadius: 14,
                      border: `1px solid ${isSelected ? 'var(--s-sage)' : 'var(--s-border)'}`,
                      background: isSelected ? 'rgba(75, 99, 68, 0.12)' : 'var(--s-bg)',
                      color: 'var(--s-ink)',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                      <strong className="somatic-serif" style={{ fontSize: 13 }}>
                        {formatDisplayDate(d.date)}
                      </strong>
                      <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                        <span
                          className="somatic-pill somatic-mono"
                          style={{
                            fontSize: 9,
                            padding: '2px 7px',
                            color: d.morning_stretch_done ? 'var(--s-sage)' : 'var(--s-amber)',
                            borderColor: d.morning_stretch_done ? 'var(--s-sage)' : 'var(--s-amber)',
                          }}
                        >
                          {d.morning_stretch_done ? 'Stretch logged' : 'Stretch unlogged'}
                        </span>
                        {d.commute_km > 0 && (
                          <span className="somatic-pill somatic-pill-sage somatic-mono" style={{ fontSize: 9, padding: '2px 7px' }}>
                            {d.commute_km.toFixed(1)} km
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 4 }}>
                      {Math.round(d.kcal)} kcal · {Math.round(d.protein_g)}g P · {(d.water_ml / 1000).toFixed(2)}L · {d.steps.toLocaleString()} steps · {Math.round(d.met_min)} MET-m
                    </div>
                  </button>
                )
              })}
            </div>
          )}
          {historyDays.length > 7 && (
            <button type="button" className="somatic-btn-ghost somatic-history-toggle" aria-expanded={showAllHistory}
              onClick={() => setShowAllHistory((show) => !show)}>{showAllHistory ? 'Show fewer days' : 'Show all →'}</button>
          )}
        </div>

      <details className="somatic-progress-group"><summary>Weight and measurements</summary>
        {/* Sunday Fasted Anthropometrics & Weight / Waist Trend */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>Weight &amp; L4-L5 Waist Trend</h3>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <span className="somatic-pill somatic-mono" style={{ fontSize: 10 }}>
                ΔStart {(latestWeight - state.profile.baseline_weight_kg).toFixed(1)} kg
              </span>
              <span className="somatic-pill somatic-mono" style={{ fontSize: 10, color: 'var(--s-sage)', borderColor: 'var(--s-sage)' }}>
                Waist {(latestWaist - state.profile.baseline_waist_cm).toFixed(1)} cm
              </span>
            </div>
          </div>

          {(() => {
            const pts = [...state.measurements].reverse().slice(-12)
            const wMin = Math.min(86, ...pts.map((p) => p.waist_cm))
            const wMax = Math.max(103, ...pts.map((p) => p.waist_cm))
            const wtMin = Math.min(88, ...pts.map((p) => p.weight_kg))
            const wtMax = Math.max(106, ...pts.map((p) => p.weight_kg))
            const yWaist = (v: number) => 66 - ((v - wMin) / Math.max(1, wMax - wMin)) * 54
            const yWeight = (v: number) => 66 - ((v - wtMin) / Math.max(1, wtMax - wtMin)) * 54
            const xAt = (i: number) => (pts.length <= 1 ? 140 : 12 + (i / (pts.length - 1)) * 256)
            const waistPath = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${xAt(i).toFixed(1)},${yWaist(p.waist_cm).toFixed(1)}`).join(' ')
            const weightPath = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${xAt(i).toFixed(1)},${yWeight(p.weight_kg).toFixed(1)}`).join(' ')
            return (
              <svg viewBox="0 0 280 76" style={{ width: '100%', height: 76, display: 'block', background: 'var(--s-bg)', borderRadius: 12, border: '1px solid var(--s-border)' }}>
                <line x1={12} y1={yWaist(96)} x2={268} y2={yWaist(96)} stroke="#c46c27" strokeWidth={1} strokeDasharray="3 3" opacity={0.65} />
                <line x1={12} y1={yWaist(88)} x2={268} y2={yWaist(88)} stroke="#4b6344" strokeWidth={1} strokeDasharray="3 3" opacity={0.65} />
                {pts.length >= 2 && <path d={weightPath} fill="none" stroke="var(--s-muted)" strokeWidth={1.6} strokeLinecap="round" />}
                {pts.length >= 2 && <path d={waistPath} fill="none" stroke="var(--s-sage)" strokeWidth={2.2} strokeLinecap="round" />}
                {pts.map((p, i) => (
                  <g key={p.id}>
                    <circle cx={xAt(i)} cy={yWeight(p.weight_kg)} r={2.2} fill="var(--s-muted)" />
                    <circle cx={xAt(i)} cy={yWaist(p.waist_cm)} r={2.8} fill="var(--s-sage)" />
                  </g>
                ))}
                <text x={14} y={Math.max(10, yWaist(96) - 2)} fontSize={7} fill="#c46c27">96cm clinical</text>
                <text x={212} y={Math.min(72, yWaist(88) + 8)} fontSize={7} fill="#4b6344">88cm goal</text>
              </svg>
            )
          })()}

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, fontSize: 10, color: 'var(--s-muted)' }} className="somatic-mono">
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <span style={{ width: 8, height: 8, borderRadius: 99, background: 'var(--s-sage)' }} />
              Waist ({latestWaist.toFixed(1)} cm)
            </span>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <span style={{ width: 8, height: 8, borderRadius: 99, background: 'var(--s-muted)' }} />
              Weight ({latestWeight.toFixed(1)} kg)
            </span>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            <span className="somatic-pill somatic-mono" style={{ fontSize: 10 }}>
              7d Water: {(state.diagnostics.avg_water_7d_l ?? 0).toFixed(2)} L/d ({Math.round(state.diagnostics.late_water_pct ?? 0)}% &gt;18h)
            </span>
            <span className="somatic-pill somatic-mono" style={{ fontSize: 10 }}>
              Leptin Refeed: {state.diagnostics.days_until_leptin_refeed === 0 ? 'Active Window' : `in ${state.diagnostics.days_until_leptin_refeed ?? 42}d`}
            </span>
          </div>

          {state.diagnostics.hydration_blocks && (
            <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', display: 'flex', justifyContent: 'space-between', gap: 6, padding: '6px 9px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
              <span>AM &lt;12h: {(state.diagnostics.hydration_blocks.morning_ml / 1000).toFixed(2)}L</span>
              <span>PM 12–18h: {(state.diagnostics.hydration_blocks.afternoon_ml / 1000).toFixed(2)}L</span>
              <span>Eve &gt;18h: {(state.diagnostics.hydration_blocks.evening_ml / 1000).toFixed(2)}L</span>
            </div>
          )}

          <div className="somatic-grid-3">
            <label style={{ fontSize: 11 }}>
              <span style={{ color: 'var(--s-muted)' }}>Weight (kg)</span>
              <input type="number" step="0.1" value={weightKg} onChange={(e) => setWeightKg(Number(e.target.value))} className="somatic-input somatic-mono" style={{ marginTop: 4 }} />
            </label>
            <label style={{ fontSize: 11 }}>
              <span style={{ color: 'var(--s-muted)' }}>L4-L5 Waist (cm)</span>
              <input type="number" step="0.1" value={waistCm} onChange={(e) => setWaistCm(Number(e.target.value))} className="somatic-input somatic-mono" style={{ marginTop: 4 }} />
            </label>
            <label style={{ fontSize: 11 }}>
              <span style={{ color: 'var(--s-muted)' }}>Tension (1-5)</span>
              <input type="number" min={1} max={5} value={tension} onChange={(e) => setTension(Number(e.target.value))} className="somatic-input somatic-mono" style={{ marginTop: 4 }} />
            </label>
          </div>
          <button
            type="button"
            onClick={() => void onLogMeasurement({ weight_kg: weightKg, waist_cm: waistCm, peritoneal_tension_score: tension, is_fasted: true }).catch(() => {})}
            className="somatic-btn-primary"
            style={{ width: '100%' }}
          >
            Log Fasted Measurement
          </button>
        </div>

      </details>
      <details className="somatic-progress-group"><summary>Food and nutrients</summary>
<MicronutrientInspector state={state} onWeigh={onOpenWeighPlate} /><FoodFrequency state={state} /><ChemicalExposure state={state} />        {/* Saved Custom Nutrition Label Photos Queue */}
        {pendingLabels.length > 0 && (
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <CameraUploadIcon size={17} />
                <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                  Saved Label Photos ({pendingLabels.length})
                </h3>
              </div>
              <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>Stored on disk</span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {pendingLabels.slice(0, 8).map((lbl) => (
                <div
                  key={lbl.id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 10,
                    padding: 8,
                    borderRadius: 12,
                    border: '1px solid var(--s-border)',
                    background: 'var(--s-bg)',
                  }}
                >
                  {lbl.filename ? (
                    <img
                      src={`/apps/somatic/api/uploads/${encodeURIComponent(lbl.filename)}`}
                      alt={lbl.food_name}
                      style={{ width: 48, height: 48, objectFit: 'cover', borderRadius: 8, flexShrink: 0 }}
                    />
                  ) : null}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 12, fontWeight: 600 }}>{lbl.food_name}</div>
                    <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 2 }}>
                      {lbl.grams ? `${lbl.grams}g · ` : ''}
                      {formatDisplayDate(lbl.date)} · {lbl.status.replace('_', ' ')}
                    </div>
                    {lbl.notes && <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 2 }}>{lbl.notes}</div>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      </details>
      <details className="somatic-progress-group"><summary>Hydration and habits</summary>
        {/* Daily Habits + Sleep/Steps (Full-width rows on mobile so inputs are never squashed) */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>Daily Protocol Habits</h3>
          <div className="somatic-grid-responsive-2">
            <div className="somatic-inline-input-row">
              <label className="somatic-field-grow">
                <span className="somatic-field-label">Last Night Sleep (h)</span>
                <input
                  type="number"
                  inputMode="decimal"
                  step="0.5"
                  value={sleepInput}
                  onChange={(e) => setSleepInput(Number(e.target.value))}
                  className="somatic-input somatic-mono"
                />
              </label>
              <button
                type="button"
                onClick={() => void onToggleHabit({ sleep_hours: sleepInput }).catch(() => {})}
                className="somatic-btn-primary"
                style={{ minHeight: 42, padding: '0 14px', flexShrink: 0 }}
              >
                Save
              </button>
            </div>
            <div className="somatic-inline-input-row">
              <label className="somatic-field-grow">
                <span className="somatic-field-label">Daily Steps (10k goal)</span>
                <input
                  type="number"
                  inputMode="numeric"
                  step="500"
                  value={stepsInput}
                  onChange={(e) => setStepsInput(Number(e.target.value))}
                  className="somatic-input somatic-mono"
                />
              </label>
              <button
                type="button"
                onClick={() => void onToggleHabit({ steps_count: stepsInput }).catch(() => {})}
                className="somatic-btn-primary"
                style={{ minHeight: 42, padding: '0 14px', flexShrink: 0 }}
              >
                Save
              </button>
            </div>
          </div>

          <div className="somatic-grid-2">
            {habitItems.map((h) => (
              <button
                key={h.key}
                type="button"
                aria-pressed={Boolean(h.val)}
                onClick={() => void onToggleHabit({ [h.key]: !h.val }).catch(() => {})}
                className={`somatic-btn somatic-btn-compact ${h.val ? 'somatic-btn-active' : ''}`}
                style={{ justifyContent: 'flex-start' }}
              >
                <span
                  style={{
                    width: 17,
                    height: 17,
                    borderRadius: 999,
                    border: '1px solid var(--s-border)',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    background: h.val ? 'var(--s-sage)' : 'transparent',
                    color: '#ffffff',
                    flexShrink: 0,
                  }}
                >
                  {h.val ? <CheckIcon size={11} /> : null}
                </span>
                <span style={{ textAlign: 'left', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {h.label}
                </span>
              </button>
            ))}
          </div>
        </div>
<HydrationHeatmap days={historyDays} onSelectDate={onSelectDate} />
      </details>
      <details className="somatic-progress-group"><summary>Lab results</summary>
        {/* Clinical Blood Panel */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>Clinical Blood Panel</h3>
          {state.labs.length > 0 && (() => {
            const baseline = state.labs.length > 1 ? state.labs[0] : undefined
            const latest = state.labs[state.labs.length - 1]
            return (
              <div className="somatic-mono" style={{ fontSize: 11, padding: '8px 10px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)', display: 'flex', flexWrap: 'wrap', gap: 10 }}>
                <span>Latest ({latest.phase}):</span>
                <span>ALT {latest.alt_u_l ?? '—'}{formatLabDelta(latest.alt_u_l, baseline?.alt_u_l)}</span>
                <span>TG {latest.fasting_triglycerides_mg_dl ?? '—'}{formatLabDelta(latest.fasting_triglycerides_mg_dl, baseline?.fasting_triglycerides_mg_dl)}</span>
                <span>HbA1c {latest.hba1c_pct ?? '—'}%</span>
                <span>HOMA-IR {latest.homa_ir ?? '—'}</span>
              </div>
            )
          })()}
          <form onSubmit={(event) => {
            event.preventDefault()
            if (!event.currentTarget.checkValidity()) return
            void onLogLab({
              phase,
              alt_u_l: alt ? Number(alt) : null,
              fasting_triglycerides_mg_dl: tg ? Number(tg) : null,
              hba1c_pct: hba1c ? Number(hba1c) : null,
              ...homaValues,
            }).catch(() => { /* App renders the mutation error. */ })
          }} style={{ display: 'grid', gap: 10 }}>
          <label className="somatic-field-grow">
            <span className="somatic-field-label">Lab phase</span>
            <select className="somatic-select" value={phase} onChange={(e) => setLabPhase(e.target.value as LabPhase)}>
              <option value="baseline">Baseline</option>
              <option value="week_12">Week 12</option>
              <option value="week_24">Week 24</option>
            </select>
          </label>
          <HomaCalculator onChange={setHomaValues} />
          <div className="somatic-grid-3">
            <label className="somatic-field-grow">
              <span className="somatic-field-label">ALT (U/L)</span>
              <input type="number" min="0" max="5000" step="any" placeholder="e.g. 32" value={alt} onChange={(e) => setAlt(e.target.value)} className="somatic-input somatic-mono" />
            </label>
            <label className="somatic-field-grow">
              <span className="somatic-field-label">Triglyc.</span>
              <input type="number" min="0" max="5000" step="any" placeholder="e.g. 140" value={tg} onChange={(e) => setTg(e.target.value)} className="somatic-input somatic-mono" />
            </label>
            <label className="somatic-field-grow">
              <span className="somatic-field-label">HbA1c %</span>
              <input type="number" min="0" max="25" step="any" placeholder="e.g. 5.4" value={hba1c} onChange={(e) => setHba1c(e.target.value)} className="somatic-input somatic-mono" />
            </label>
          </div>
          <button
            type="submit"
            className="somatic-btn"
            style={{ width: '100%' }}
          >
            Save Lab Snapshot ({state.labs.length} recorded)
          </button>
          </form>
        </div>

      </details>
      <details className="somatic-progress-group"><summary>Diary insights</summary>
        {/* Diagnostic Engine Feed */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
            <h2 className="somatic-serif" style={{ fontSize: 19, fontWeight: 600, margin: 0 }}>
              Insights from your diary
            </h2>
            <span className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-muted)' }}>
              {formatDisplayDate(state.today)}
            </span>
          </div>
          {state.diagnostics.insights.length === 0 ? (
            <div className="somatic-banner-sage">
              All clinical guardrails are nominal on {formatDisplayDate(state.today)}. Keep executing steady protein, hydration, and 16:8 timing.
            </div>
          ) : (
            state.diagnostics.insights.map((ins) => (
              <div key={ins.id} className={bannerClass(ins.severity)}>
                <div style={{ fontWeight: 600 }}>{ins.title}</div>
                <p style={{ margin: '4px 0 0', color: 'var(--s-muted)', lineHeight: 1.5 }}>{ins.message}</p>
              </div>
            ))
          )}
        </div>
      </details>
    </div>
  )
}
