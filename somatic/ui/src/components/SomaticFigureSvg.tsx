import React, { useRef, useState } from 'react'
import { SomaticBodyMap } from './somatic/SomaticBodyMap'
import {
  ANGLE_LABELS,
  MUSCLE_LABELS,
  MuscleStatusMap,
  MuscleZoneId,
  PhysiologicalAlerts,
  TURNTABLE_ANGLES,
  TurntableAngle,
} from './somatic/somaticTypes'

export interface NutrientGapItem {
  key: string
  label: string
  cluster: string
  value: number
  target: number
  unit: string
  pct: number
  swap: string
  alternatives?: Array<{
    food_id: string
    label: string
    grams: number
    yield_text: string
    tag: string
    prep_time?: string
    cost_tier?: string
    spain_price_eur?: string
    pct_target?: number
    source_type?: string
  }>
}

interface Props {
  weightKg: number
  waistCm: number
  chestCm?: number
  hipCm?: number
  navyBfPct?: number
  dark: boolean
  muscleStatus?: MuscleStatusMap
  alerts?: PhysiologicalAlerts
  missingBrainNutrients?: string[]
  nutrientGaps?: NutrientGapItem[]
  onOpenWeighPlate?: (foodId: string) => void
  onQuickLogWater?: (amountMl: number, beverageType: string) => Promise<void>
  onQuickLogWalk?: () => Promise<void>
  onQuickLogStretch?: () => Promise<void>
}

export default function SomaticFigureSvg({
  weightKg,
  waistCm,
  chestCm = 110,
  hipCm = 106,
  navyBfPct = 24.4,
  dark,
  muscleStatus = {},
  alerts = {
    brainProcessingDeficit: false,
    hydrationPct: 60,
    hydrationCritical: false,
    sedentaryStagnation: false,
    stiffnessRisk: false,
  },
  missingBrainNutrients = [],
  nutrientGaps = [],
  onOpenWeighPlate,
  onQuickLogWater,
  onQuickLogWalk,
  onQuickLogStretch,
}: Props) {
  const [angleIdx, setAngleIdx] = useState(0)
  const [hasRotated, setHasRotated] = useState(false)
  const [isDragging, setIsDragging] = useState(false)
  const [styleMode, setStyleMode] = useState<'line' | 'silhouette'>('silhouette')
  const [showGhost, setShowGhost] = useState(true)
  const [showVat, setShowVat] = useState(true)
  const [showUnworkedGaps, setShowUnworkedGaps] = useState(false)
  const [selectedMuscle, setSelectedMuscle] = useState<MuscleZoneId | null>(null)
  const [activeAlert, setActiveAlert] = useState<'brain' | 'hydration' | 'movement' | 'stiffness' | null>(null)
  const [expandedGaps, setExpandedGaps] = useState<Record<string, boolean>>({})
  const [projWeek, setProjWeek] = useState(0)

  const dragStartXRef = useRef<number | null>(null)
  const dragStartYRef = useRef<number | null>(null)
  const lastStepXRef = useRef<number>(0)
  const wasDraggedRef = useRef<boolean>(false)

  const angle: TurntableAngle = TURNTABLE_ANGLES[angleIdx]
  const effectiveWaist = Number((waistCm - (waistCm - 88) * (projWeek / 24)).toFixed(1))
  const effectiveWeight = Number((weightKg - (weightKg - 89) * (projWeek / 24)).toFixed(1))
  const selectedState = selectedMuscle ? muscleStatus[selectedMuscle] ?? 'neutral' : null

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    dragStartXRef.current = e.clientX
    dragStartYRef.current = e.clientY
    lastStepXRef.current = e.clientX
    wasDraggedRef.current = false
    setIsDragging(true)
    try {
      e.currentTarget.setPointerCapture(e.pointerId)
    } catch {
      // Ignore if pointer capture unavailable
    }
  }

  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (dragStartXRef.current === null || dragStartYRef.current === null) return
    const totalDx = e.clientX - dragStartXRef.current
    const totalDy = e.clientY - dragStartYRef.current
    if (!wasDraggedRef.current && Math.abs(totalDx) > 8 && Math.abs(totalDx) >= Math.abs(totalDy)) {
      wasDraggedRef.current = true
    }
    const stepDx = e.clientX - lastStepXRef.current
    const stepPx = 32
    if (Math.abs(stepDx) >= stepPx) {
      const steps = Math.trunc(stepDx / stepPx)
      lastStepXRef.current += steps * stepPx
      setAngleIdx((prev) => (prev + steps + TURNTABLE_ANGLES.length * 4) % TURNTABLE_ANGLES.length)
      setHasRotated(true)
    }
  }

  const onPointerEnd = (e: React.PointerEvent<HTMLDivElement>) => {
    dragStartXRef.current = null
    dragStartYRef.current = null
    setIsDragging(false)
    try {
      e.currentTarget.releasePointerCapture(e.pointerId)
    } catch {
      // Ignore
    }
  }

  const brainGaps = nutrientGaps.filter((g) => g.cluster === 'brain')
  const potassiumGap = nutrientGaps.find((g) => g.key === 'potassium_mg')

  // Orbit dot position on elliptical ring (rx=46, ry=10)
  const rad = ((angle - 90) * Math.PI) / 180
  const orbitX = 60 + 46 * Math.cos(rad)
  const orbitY = 14 + 9 * Math.sin(rad)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
      {/* Minimal Overlay Toggles (4-column segmented bar, zero orphan wrap on 375px) */}
      <div className="somatic-seg-4" style={{ marginBottom: 8 }}>
        <button
          type="button"
          onClick={() => setStyleMode(styleMode === 'line' ? 'silhouette' : 'line')}
          className="somatic-seg-btn"
          style={{ color: 'var(--s-ink)' }}
        >
          {styleMode === 'line' ? 'Line' : 'Solid'}
        </button>
        <button
          type="button"
          onClick={() => setShowGhost(!showGhost)}
          className={`somatic-seg-btn ${showGhost ? 'somatic-seg-btn-active' : ''}`}
        >
          Goal
        </button>
        <button
          type="button"
          onClick={() => setShowVat(!showVat)}
          className="somatic-seg-btn"
          style={
            showVat
              ? { borderColor: '#c46c27', background: 'rgba(196, 108, 39, 0.14)', color: '#c46c27' }
              : undefined
          }
        >
          VAT
        </button>
        <button
          type="button"
          onClick={() => setShowUnworkedGaps(!showUnworkedGaps)}
          className="somatic-seg-btn"
          style={
            showUnworkedGaps
              ? { borderColor: '#d97706', background: 'rgba(217, 119, 6, 0.14)', color: '#d97706' }
              : undefined
          }
        >
          Gaps
        </button>
      </div>

      {/* Interactive Physiological Deficit Badges (Single-line on 375px) */}
      {(alerts.brainProcessingDeficit || alerts.hydrationCritical || alerts.sedentaryStagnation || alerts.stiffnessRisk) && (
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 5, marginBottom: 6 }}>
          {alerts.brainProcessingDeficit && (
            <button
              type="button"
              onClick={() => setActiveAlert((p) => (p === 'brain' ? null : 'brain'))}
              className="somatic-pill"
              style={{
                borderColor: '#ef4444',
                background: activeAlert === 'brain' ? 'rgba(239, 68, 68, 0.22)' : 'rgba(239, 68, 68, 0.10)',
                color: '#dc2626',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Brain Gap · Fix ↓
            </button>
          )}
          {alerts.hydrationCritical && (
            <button
              type="button"
              onClick={() => setActiveAlert((p) => (p === 'hydration' ? null : 'hydration'))}
              className="somatic-pill"
              style={{
                borderColor: '#f59e0b',
                background: activeAlert === 'hydration' ? 'rgba(245, 158, 11, 0.24)' : 'rgba(245, 158, 11, 0.12)',
                color: '#d97706',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Hydration ({Math.round(alerts.hydrationPct)}%) · Fix ↓
            </button>
          )}
          {alerts.sedentaryStagnation && (
            <button
              type="button"
              onClick={() => setActiveAlert((p) => (p === 'movement' ? null : 'movement'))}
              className="somatic-pill"
              style={{
                borderColor: '#b45309',
                background: activeAlert === 'movement' ? 'rgba(180, 83, 9, 0.24)' : 'rgba(180, 83, 9, 0.12)',
                color: '#b45309',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Low Steps · Fix ↓
            </button>
          )}
          {alerts.stiffnessRisk && (
            <button
              type="button"
              onClick={() => setActiveAlert((p) => (p === 'stiffness' ? null : 'stiffness'))}
              className="somatic-pill"
              style={{
                borderColor: '#d97706',
                background: activeAlert === 'stiffness' ? 'rgba(217, 119, 6, 0.24)' : 'rgba(217, 119, 6, 0.12)',
                color: '#d97706',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Stretch Due · Fix ↓
            </button>
          )}
        </div>
      )}

      {/* Expandable Inline Deficit Reference Card (Read-Only Comparison + Optional Weigh Trigger) */}
      {activeAlert === 'brain' && (
        <div className="somatic-banner-rust" style={{ width: '100%', marginBottom: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
            <strong>Brain Processing Gaps — Easy &amp; Fast Sources</strong>
            <button type="button" onClick={() => setActiveAlert(null)} style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'inherit', fontWeight: 700, fontSize: 16 }}>×</button>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 340, overflowY: 'auto', paddingRight: 2 }}>
            {(brainGaps.length > 0 ? brainGaps : [{
              key: 'epa_dha_mg', label: 'EPA/DHA Omega-3', value: 0, target: 2000, unit: 'mg', cluster: 'brain', pct: 0, swap: 'Wild Salmon',
              alternatives: [
                { food_id: 'salmon_wild_cooked', label: 'Wild Salmon (150g)', grams: 150, yield_text: '2,760 mg EPA/DHA', tag: 'Best Whole Food', spain_price_eur: '~€2.85', prep_time: '12m pan' },
                { food_id: 'eggs_whole_cooked', label: '2 Whole Eggs (120g)', grams: 120, yield_text: '353 mg Choline', tag: 'Fridge', spain_price_eur: '~€0.45', prep_time: '4 min' },
              ],
            }]).map((g) => {
              const allAlts = g.alternatives ?? []
              const showAll = Boolean(expandedGaps[g.key])
              const visibleAlts = showAll ? allAlts : allAlts.slice(0, 3)
              return (
                <div key={g.key} style={{ fontSize: 11 }}>
                  <div style={{ fontWeight: 600 }}>{g.label} ({g.value}/{g.target} {g.unit} · {Math.round(g.pct)}%)</div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 5, marginTop: 4 }}>
                    {visibleAlts.map((alt) => (
                      <div
                        key={alt.food_id}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 8,
                          padding: '6px 9px',
                          borderRadius: 10,
                          background: 'var(--s-bg)',
                          border: '1px solid var(--s-border)',
                        }}
                      >
                        <div style={{ minWidth: 0, flex: 1 }}>
                          <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                            <span>{alt.label}</span>
                            {alt.spain_price_eur && (
                              <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-sage)', fontWeight: 600 }}>
                                {alt.spain_price_eur}
                              </span>
                            )}
                          </div>
                          <div style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 2 }}>
                            {alt.yield_text}{alt.prep_time ? ` · ${alt.prep_time}` : ''}
                          </div>
                        </div>
                        {onOpenWeighPlate && (
                          <button
                            type="button"
                            onClick={() => onOpenWeighPlate(alt.food_id)}
                            className="somatic-chip"
                            style={{
                              fontSize: 10,
                              minHeight: 28,
                              padding: '4px 10px',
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
                    {allAlts.length > 3 && (
                      <button
                        type="button"
                        onClick={() => setExpandedGaps((prev) => ({ ...prev, [g.key]: !showAll }))}
                        style={{
                          alignSelf: 'flex-start',
                          border: 'none',
                          background: 'transparent',
                          padding: '2px 0',
                          fontSize: 10,
                          fontWeight: 600,
                          color: 'var(--s-sage)',
                          cursor: 'pointer',
                        }}
                      >
                        {showAll ? 'Show fewer options' : `+ Show all ${allAlts.length} options`}
                      </button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {activeAlert === 'hydration' && (
        <div className="somatic-banner-amber" style={{ width: '100%', marginBottom: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
            <strong>Hydration &amp; Electrolyte Rescue ({Math.round(alerts.hydrationPct)}% of 3.75 L)</strong>
            <button type="button" onClick={() => setActiveAlert(null)} style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'inherit', fontWeight: 700, fontSize: 16 }}>×</button>
          </div>
          <p style={{ margin: '0 0 8px', fontSize: 11 }}>
            Hypohydration contracts plasma volume and slows neural conduction. Front-load water + potassium now:
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginBottom: 6 }}>
            {onQuickLogWater && (
              <>
                <button type="button" onClick={() => onQuickLogWater(500, 'water')} className="somatic-chip" style={{ fontSize: 11, color: 'var(--s-ink)', borderColor: 'var(--s-sage)' }}>
                  <strong>+500 ml</strong> Water
                </button>
                <button type="button" onClick={() => onQuickLogWater(300, 'green_tea')} className="somatic-chip" style={{ fontSize: 11, color: 'var(--s-ink)', borderColor: 'var(--s-sage)' }}>
                  <strong>+300 ml</strong> Green Tea
                </button>
              </>
            )}
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
            {(potassiumGap?.alternatives ?? [{ food_id: 'potato_oven_190c', label: 'Oven Baby Potatoes (250g)', grams: 250, yield_text: '1,338 mg K', tag: 'Fridge', spain_price_eur: '~€0.50', prep_time: '18m oven' }]).slice(0, 4).map((alt) => (
              <div
                key={alt.food_id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 8,
                  fontSize: 11,
                  padding: '6px 9px',
                  borderRadius: 10,
                  background: 'var(--s-bg)',
                  border: '1px solid var(--s-border)',
                }}
              >
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                    <span>{alt.label}</span>
                    {alt.spain_price_eur && (
                      <span className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-sage)' }}>{alt.spain_price_eur}</span>
                    )}
                  </div>
                  <div style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 2 }}>{alt.yield_text}</div>
                </div>
                {onOpenWeighPlate && (
                  <button
                    type="button"
                    onClick={() => onOpenWeighPlate(alt.food_id)}
                    className="somatic-chip"
                    style={{
                      fontSize: 10,
                      minHeight: 28,
                      padding: '4px 10px',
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
        </div>
      )}

      {activeAlert === 'movement' && (
        <div className="somatic-banner-amber" style={{ width: '100%', marginBottom: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
            <strong>Low Movement Rescue · Barcelona Commute</strong>
            <button type="button" onClick={() => setActiveAlert(null)} style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'inherit', fontWeight: 700 }}>×</button>
          </div>
          <p style={{ margin: '0 0 8px', fontSize: 11 }}>
            Low steps downregulate muscle LPL lipid clearance. Walk your Barcelona commute route (3.1 km each way · ~4,000 steps):
          </p>
          {onQuickLogWalk && (
            <button type="button" onClick={onQuickLogWalk} className="somatic-btn-primary" style={{ fontSize: 12, minHeight: 36, width: '100%' }}>
              Log Commute Walk (3.1 km)
            </button>
          )}
        </div>
      )}

      {activeAlert === 'stiffness' && (
        <div className="somatic-banner-amber" style={{ width: '100%', marginBottom: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
            <strong>Morning Mobility Rescue · Cervical, Lumbar &amp; Hip Stiffness</strong>
            <button type="button" onClick={() => setActiveAlert(null)} style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'inherit', fontWeight: 700 }}>×</button>
          </div>
          <p style={{ margin: '0 0 8px', fontSize: 11 }}>
            Your 12-step crocodile morning stretch hasn&apos;t been logged today, leaving cervical neck, lower back, and hip flexors tight. Complete the routine in Train or mark done below:
          </p>
          {onQuickLogStretch && (
            <button type="button" onClick={onQuickLogStretch} className="somatic-btn-primary" style={{ fontSize: 12, minHeight: 36, width: '100%' }}>
              Mark 12-Step Stretch Done
            </button>
          )}
        </div>
      )}

      {/* Touch-Drag / Mouse-Drag 360° Turntable Stage */}
      <div
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
        style={{
          width: '100%',
          maxWidth: 280,
          touchAction: 'pan-y',
          cursor: isDragging ? 'grabbing' : 'grab',
          userSelect: 'none',
        }}
      >
        <SomaticBodyMap
          angle={angle}
          styleMode={styleMode}
          dark={dark}
          anthropometrics={{
            weightKg: effectiveWeight,
            waistCm: effectiveWaist,
            chestCm,
            hipCm,
          }}
          showGoalGhost={showGhost}
          showUnworkedGaps={showUnworkedGaps}
          showVatFocus={showVat}
          muscleStatus={muscleStatus}
          selectedMuscle={selectedMuscle}
          onSelectMuscle={(zone) => {
            if (wasDraggedRef.current) return
            setSelectedMuscle((prev) => (prev === zone ? null : zone))
          }}
          alerts={alerts}
        />
      </div>

      {/* Minimal Elliptical 360° Turntable Orbit Indicator */}
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', marginTop: -8 }}>
        <svg viewBox="0 0 120 26" style={{ width: 120, height: 24 }}>
          <ellipse cx="60" cy="14" rx="46" ry="9" fill="none" stroke="var(--s-border)" strokeWidth="1.2" strokeDasharray="3 2" />
          <circle cx={orbitX} cy={orbitY} r="4" fill="var(--s-sage)" />
        </svg>
        <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: -2 }}>
          {ANGLE_LABELS[angle]} {!hasRotated ? '· ← Drag body to rotate →' : ''}
        </div>
      </div>

      {/* Interactive Muscle Callout Pill */}
      {selectedMuscle && (
        <div
          className="somatic-pill"
          style={{
            marginTop: 8,
            padding: '6px 12px',
            borderColor: selectedState === 'worked_today' ? '#4ade80' : selectedState === 'unworked' ? '#d97706' : 'var(--s-border)',
          }}
        >
          <strong>{MUSCLE_LABELS[selectedMuscle]}:</strong>
          <span>
            {selectedState === 'worked_today'
              ? 'Activated Today'
              : selectedState === 'worked_week'
                ? 'Worked This Week'
                : selectedState === 'unworked'
                  ? 'Not Worked (7d Gap)'
                  : 'Baseline'}
          </span>
        </div>
      )}

      {/* Live 4-Column Telemetry Strip (Zero orphan middot wrap on 375px) */}
      <div className="somatic-seg-4" style={{ marginTop: 10 }}>
        <div style={{ textAlign: 'center', padding: '5px 4px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
          <div style={{ fontSize: 9, color: 'var(--s-muted)', textTransform: 'uppercase' }}>Weight</div>
          <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700 }}>{effectiveWeight} kg</div>
        </div>
        <div style={{ textAlign: 'center', padding: '5px 4px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
          <div style={{ fontSize: 9, color: 'var(--s-muted)', textTransform: 'uppercase' }}>Waist</div>
          <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700 }}>{effectiveWaist} cm</div>
        </div>
        <div style={{ textAlign: 'center', padding: '5px 4px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
          <div style={{ fontSize: 9, color: 'var(--s-muted)', textTransform: 'uppercase' }}>WHtR</div>
          <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700 }}>{(effectiveWaist / 192).toFixed(3)}</div>
        </div>
        <div style={{ textAlign: 'center', padding: '5px 4px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
          <div style={{ fontSize: 9, color: 'var(--s-muted)', textTransform: 'uppercase' }}>Est. BF</div>
          <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700 }}>~{navyBfPct}%</div>
        </div>
      </div>

      {/* 24-Week Projection Scrubber */}
      <div style={{ width: '100%', maxWidth: 260, marginTop: 10 }}>
        <div
          className="somatic-mono"
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            fontSize: 11,
            color: 'var(--s-muted)',
            marginBottom: 4,
          }}
        >
          <span>Wk 0</span>
          <span style={{ color: 'var(--s-sage)', fontWeight: 600 }}>
            {projWeek === 0 ? 'Current' : `Projected Wk ${projWeek}`}
          </span>
          <span>Wk 24</span>
        </div>
        <input
          type="range"
          min={0}
          max={24}
          value={projWeek}
          onChange={(e) => setProjWeek(Number(e.target.value))}
          style={{ width: '100%', accentColor: '#4b6344' }}
        />
      </div>
    </div>
  )
}
