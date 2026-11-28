import { useEffect, useState } from 'react'
import { HistoryDaySummary, SomaticState, formatDisplayDate } from '../types'
import HydrationHeatmap from './HydrationHeatmap'
import HomaCalculator from './HomaCalculator'
import { AlertBellIcon, CalendarIcon, CameraUploadIcon, CheckIcon } from './SomaticIcons'

interface Props {
  state: SomaticState
  historyDays: HistoryDaySummary[]
  onSelectDate: (isoDate: string) => void
  onToggleHabit: (patch: Record<string, unknown>) => Promise<void>
  onLogMeasurement: (payload: Record<string, unknown>) => Promise<void>
  onLogLab: (payload: Record<string, unknown>) => Promise<void>
  onOpenWeighPlate?: (foodId: string) => void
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
    day_mode: 'training',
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
  }

  const latestMeas = state.measurements[0]
  const [weightKg, setWeightKg] = useState(latestMeas?.weight_kg ?? 104.0)
  const [waistCm, setWaistCm] = useState(latestMeas?.waist_cm ?? 101.0)
  const [tension, setTension] = useState(latestMeas?.peritoneal_tension_score ?? 4)
  const [sleepInput, setSleepInput] = useState(habitToday.sleep_hours)
  const [stepsInput, setStepsInput] = useState(habitToday.steps_count)

  const [alt, setAlt] = useState('')
  const [tg, setTg] = useState('')
  const [hba1c, setHba1c] = useState('')
  const [gapClusterFilter, setGapClusterFilter] = useState<'all' | 'brain' | 'electrolytes' | 'muscle' | 'hepatic'>('all')

  useEffect(() => {
    setSleepInput(habitToday.sleep_hours)
    setStepsInput(habitToday.steps_count)
  }, [habitToday.sleep_hours, habitToday.steps_count, state.today])

  const habitItems = [
    { key: 'morning_stretch_done', label: 'Crocodile Stretch', val: habitToday.morning_stretch_done ?? 0 },
    { key: 'tva_vacuums_done', label: 'TVA Vacuums', val: habitToday.tva_vacuums_done },
    { key: 'commute_to_work', label: 'To Work (3.1 km)', val: habitToday.commute_to_work ?? 0 },
    { key: 'commute_to_home', label: 'To Home (3.1 km)', val: habitToday.commute_to_home ?? 0 },
    { key: 'etre_168_adhered', label: '16:8 eTRE', val: habitToday.etre_168_adhered },
    { key: 'caffeine_before_1400', label: 'Caffeine < 14:00', val: habitToday.caffeine_before_1400 },
    { key: 'kitchen_closed_1930', label: 'Kitchen Close 19:30', val: habitToday.kitchen_closed_1930 },
    { key: 'screens_off_2130', label: 'Screens Off 21:30', val: habitToday.screens_off_2130 },
    { key: 'epa_dha_2000mg', label: '2g EPA/DHA', val: habitToday.epa_dha_2000mg },
  ]

  const bannerClass = (sev: string) => {
    if (sev === 'warning') return 'somatic-banner-rust'
    if (sev === 'defense_active') return 'somatic-banner-amber'
    return 'somatic-banner-sage'
  }

  const microSpec = [
    { key: 'epa_dha_mg', label: 'EPA/DHA (Brain)', target: 2000, unit: 'mg' },
    { key: 'choline_mg', label: 'Choline (Brain)', target: 550, unit: 'mg' },
    { key: 'magnesium_mg', label: 'Magnesium (Brain/Muscle)', target: 420, unit: 'mg' },
    { key: 'folate_mcg', label: 'Folate B9 (Brain)', target: 400, unit: 'mcg' },
    { key: 'vitamin_b12_mcg', label: 'Vitamin B12 (Brain)', target: 2.4, unit: 'mcg' },
    { key: 'potassium_mg', label: 'Potassium (Hydration)', target: 3500, unit: 'mg' },
    { key: 'calcium_mg', label: 'Calcium (Electrolytes)', target: 1000, unit: 'mg' },
    { key: 'iron_mg', label: 'Iron (Oxygen)', target: 11, unit: 'mg' },
    { key: 'zinc_mg', label: 'Zinc (Recovery)', target: 11, unit: 'mg' },
    { key: 'vitamin_c_mg', label: 'Vitamin C', target: 90, unit: 'mg' },
    { key: 'vitamin_d_mcg', label: 'Vitamin D', target: 15, unit: 'mcg' },
    { key: 'selenium_mcg', label: 'Selenium (Hepatic)', target: 55, unit: 'mcg' },
  ]
  const microsToday = state.diagnostics.micronutrients_today ?? {}
  const gaps = state.diagnostics.nutrient_gaps ?? []
  const pendingLabels = state.pending_labels ?? []

  return (
    <div className="somatic-two-col" style={{ display: 'grid', gap: 16 }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {/* Diagnostic Engine Feed */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
            <h2 className="somatic-serif" style={{ fontSize: 19, fontWeight: 600, margin: 0 }}>
              What Is Working vs. Failing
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
                onClick={() => onToggleHabit({ sleep_hours: sleepInput })}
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
                onClick={() => onToggleHabit({ steps_count: stepsInput })}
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
                onClick={() => onToggleHabit({ [h.key]: !h.val })}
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
              {historyDays.map((d) => {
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
                          {d.morning_stretch_done ? 'Stretch ✓' : 'Stiff'}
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
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {/* Saved Custom Nutrition Label Photos Queue */}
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
                      src={`/apps/somatic/api/uploads/${lbl.filename}`}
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

        {/* Sunday Fasted Anthropometrics & Weight / Waist Trend */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>Weight &amp; L4-L5 Waist Trend</h3>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <span className="somatic-pill somatic-mono" style={{ fontSize: 10 }}>
                ΔStart {( (latestMeas?.weight_kg ?? 104) - state.profile.baseline_weight_kg ).toFixed(1)} kg
              </span>
              <span className="somatic-pill somatic-mono" style={{ fontSize: 10, color: 'var(--s-sage)', borderColor: 'var(--s-sage)' }}>
                Waist {( (latestMeas?.waist_cm ?? 101) - state.profile.baseline_waist_cm ).toFixed(1)} cm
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
              Waist ({(latestMeas?.waist_cm ?? 101).toFixed(1)} cm)
            </span>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <span style={{ width: 8, height: 8, borderRadius: 99, background: 'var(--s-muted)' }} />
              Weight ({(latestMeas?.weight_kg ?? 104).toFixed(1)} kg)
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
            onClick={() => onLogMeasurement({ weight_kg: weightKg, waist_cm: waistCm, peritoneal_tension_score: tension, is_fasted: true })}
            className="somatic-btn-primary"
            style={{ width: '100%' }}
          >
            Log Fasted Measurement
          </button>
        </div>

        {/* Day-to-Day Micronutrient & Mineral Matrix */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
            <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
              Daily Micronutrients, Brain &amp; Mineral Coverage
            </h3>
            {gaps.length > 0 && (
              <span
                className="somatic-pill somatic-mono"
                style={{
                  fontSize: 10,
                  color: (state.diagnostics.critical_nutrient_alarms?.length ?? 0) > 0 ? 'var(--s-rust)' : 'var(--s-amber)',
                  borderColor: (state.diagnostics.critical_nutrient_alarms?.length ?? 0) > 0 ? 'var(--s-rust)' : 'var(--s-amber)',
                }}
              >
                <AlertBellIcon size={12} />
                {gaps.length} Low
              </span>
            )}
          </div>

          {(state.diagnostics.critical_nutrient_alarms?.length ?? 0) > 0 && (
            <div className="somatic-banner-rust" style={{ fontSize: 11, padding: '8px 10px', display: 'flex', alignItems: 'center', gap: 8 }}>
              <AlertBellIcon size={15} />
              <span>
                <strong>Nutrient Alarm (&lt;40%):</strong>{' '}
                {gaps
                  .filter((g) => g.pct < 40)
                  .slice(0, 5)
                  .map((g) => `${g.label} (${Math.round(g.pct)}%)`)
                  .join(' · ')}
              </span>
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 8 }}>
            {microSpec.map((m) => {
              const val = Number(microsToday[m.key] ?? 0)
              const pct = Math.min(100, Math.round((val / m.target) * 100))
              const critical = pct < 40
              const low = pct < 60
              return (
                <div
                  key={m.key}
                  style={{
                    padding: 8,
                    borderRadius: 12,
                    border: `1px solid ${critical ? 'rgba(163, 68, 53, 0.45)' : 'var(--s-border)'}`,
                    background: 'var(--s-bg)',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }}>
                    <span style={{ fontWeight: 600 }}>{m.label}</span>
                    <span className="somatic-mono" style={{ color: critical ? 'var(--s-rust)' : low ? 'var(--s-amber)' : 'var(--s-sage)' }}>{pct}%</span>
                  </div>
                  <div style={{ height: 4, borderRadius: 99, background: 'var(--s-border)', marginTop: 5, overflow: 'hidden' }}>
                    <div style={{ width: `${pct}%`, height: '100%', background: critical ? 'var(--s-rust)' : low ? 'var(--s-amber)' : 'var(--s-sage)' }} />
                  </div>
                  <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 3 }}>
                    {val} / {m.target} {m.unit}
                  </div>
                </div>
              )
            })}
          </div>

          {gaps.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 4 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--s-amber)' }}>
                Easy, Fast &amp; Cheap Spain Sources for All {gaps.length} Lacking Nutrients:
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                {(
                  [
                    { id: 'all', label: `All (${gaps.length})` },
                    { id: 'brain', label: `Brain (${gaps.filter((g) => g.cluster === 'brain').length})` },
                    { id: 'electrolytes', label: `Electrolytes (${gaps.filter((g) => g.cluster === 'electrolytes').length})` },
                    { id: 'muscle', label: `Muscle (${gaps.filter((g) => g.cluster === 'muscle').length})` },
                    { id: 'hepatic', label: `Hepatic (${gaps.filter((g) => g.cluster === 'hepatic').length})` },
                  ] as const
                ).map((cf) => (
                  <button
                    key={cf.id}
                    type="button"
                    onClick={() => setGapClusterFilter(cf.id)}
                    className={`somatic-chip ${gapClusterFilter === cf.id ? 'somatic-chip-active' : ''}`}
                    style={{ fontSize: 10, minHeight: 36, padding: '2px 9px' }}
                  >
                    {cf.label}
                  </button>
                ))}
              </div>
              {gaps
                .filter((g) => gapClusterFilter === 'all' || g.cluster === gapClusterFilter)
                .map((g) => (
                  <div
                    key={g.key}
                    style={{
                      fontSize: 11,
                      padding: '9px 10px',
                      borderRadius: 12,
                      border: '1px solid rgba(196, 108, 39, 0.35)',
                      background: 'rgba(196, 108, 39, 0.06)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                      <strong>{g.label}</strong>
                      <span className="somatic-mono" style={{ fontSize: 10, color: g.pct < 40 ? 'var(--s-rust)' : 'var(--s-amber)' }}>
                        {g.value} / {g.target} {g.unit} ({Math.round(g.pct)}%)
                      </span>
                    </div>
                    {g.alternatives && g.alternatives.length > 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                        {g.alternatives.map((alt) => (
                          <div key={alt.food_id} className="somatic-alt-row">
                            <div style={{ minWidth: 0, flex: 1 }}>
                              <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                                <span>{alt.label}</span>
                                {alt.spain_price_eur && (
                                  <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-sage)', fontWeight: 600 }}>
                                    {alt.spain_price_eur}
                                  </span>
                                )}
                              </div>
                              <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 2 }}>
                                {alt.pct_target ? `${alt.pct_target}% Target` : alt.yield_text}
                                {alt.prep_time ? ` · ${alt.prep_time}` : ''}
                                {alt.source_type ? ` · ${alt.source_type}` : ''}
                              </div>
                            </div>
                            {onOpenWeighPlate && (
                              <button
                                type="button"
                                onClick={() => onOpenWeighPlate(alt.food_id)}
                                className="somatic-chip"
                                style={{
                                  fontSize: 10,
                                  minHeight: 36,
                                  padding: '3px 9px',
                                  color: 'var(--s-sage)',
                                  borderColor: 'var(--s-sage)',
                                  whiteSpace: 'nowrap',
                                  flexShrink: 0,
                                }}
                              >
                                Weigh →
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div style={{ color: 'var(--s-muted)', marginTop: 3 }}>Add {g.swap}</div>
                    )}
                  </div>
                ))}
            </div>
          )}
        </div>

        {/* Clinical Blood Panel */}
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>Clinical Blood Panel (Baseline / Wk 12)</h3>
          {state.labs.length > 0 && (() => {
            const baseline = state.labs[0]
            const latest = state.labs[state.labs.length - 1]
            return (
              <div className="somatic-mono" style={{ fontSize: 11, padding: '8px 10px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)', display: 'flex', flexWrap: 'wrap', gap: 10 }}>
                <span>Latest ({latest.phase}):</span>
                <span>ALT {latest.alt_u_l ?? '—'}{state.labs.length > 1 && latest.alt_u_l != null && baseline.alt_u_l != null ? ` (${latest.alt_u_l - baseline.alt_u_l >= 0 ? '+' : ''}${latest.alt_u_l - baseline.alt_u_l})` : ''}</span>
                <span>TG {latest.fasting_triglycerides_mg_dl ?? '—'}{state.labs.length > 1 && latest.fasting_triglycerides_mg_dl != null && baseline.fasting_triglycerides_mg_dl != null ? ` (${latest.fasting_triglycerides_mg_dl - baseline.fasting_triglycerides_mg_dl >= 0 ? '+' : ''}${latest.fasting_triglycerides_mg_dl - baseline.fasting_triglycerides_mg_dl})` : ''}</span>
                <span>HbA1c {latest.hba1c_pct ?? '—'}%</span>
              </div>
            )
          })()}
          <HomaCalculator />
          <div className="somatic-grid-3">
            <label className="somatic-field-grow">
              <span className="somatic-field-label">ALT (U/L)</span>
              <input placeholder="e.g. 32" value={alt} onChange={(e) => setAlt(e.target.value)} className="somatic-input somatic-mono" />
            </label>
            <label className="somatic-field-grow">
              <span className="somatic-field-label">Triglyc.</span>
              <input placeholder="e.g. 140" value={tg} onChange={(e) => setTg(e.target.value)} className="somatic-input somatic-mono" />
            </label>
            <label className="somatic-field-grow">
              <span className="somatic-field-label">HbA1c %</span>
              <input placeholder="e.g. 5.4" value={hba1c} onChange={(e) => setHba1c(e.target.value)} className="somatic-input somatic-mono" />
            </label>
          </div>
          <button
            type="button"
            onClick={() =>
              onLogLab({
                phase: state.labs.length === 0 ? 'baseline' : 'week_12',
                alt_u_l: alt ? Number(alt) : null,
                fasting_triglycerides_mg_dl: tg ? Number(tg) : null,
                hba1c_pct: hba1c ? Number(hba1c) : null,
              })
            }
            className="somatic-btn"
            style={{ width: '100%' }}
          >
            Save Lab Snapshot ({state.labs.length} recorded)
          </button>
        </div>
      </div>
    </div>
  )
}
