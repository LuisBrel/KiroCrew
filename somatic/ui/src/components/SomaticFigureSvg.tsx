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

interface Props {
  weightKg: number
  waistCm: number
  heightCm: number
  neckCm: number
  goalWaistCm: number
  targetWeightKg: number
  chestCm?: number
  hipCm?: number
  navyBfPct?: number
  dark: boolean
  muscleStatus?: MuscleStatusMap
  alerts?: PhysiologicalAlerts

}

export default function SomaticFigureSvg({
  weightKg,
  waistCm,
  heightCm,
  neckCm,
  goalWaistCm,
  targetWeightKg,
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
}: Props) {
  const [angleIdx, setAngleIdx] = useState(0)
  const [hasRotated, setHasRotated] = useState(false)
  const [isDragging, setIsDragging] = useState(false)
  const [styleMode, setStyleMode] = useState<'line' | 'silhouette'>('silhouette')
  const [showGhost, setShowGhost] = useState(false)
  const [showVat, setShowVat] = useState(false)
  const [showUnworkedGaps, setShowUnworkedGaps] = useState(false)
  const [selectedMuscle, setSelectedMuscle] = useState<MuscleZoneId | null>(null)
  const [projWeek, setProjWeek] = useState(0)

  const dragStartXRef = useRef<number | null>(null)
  const dragStartYRef = useRef<number | null>(null)
  const lastStepXRef = useRef<number>(0)
  const wasDraggedRef = useRef<boolean>(false)

  const angle: TurntableAngle = TURNTABLE_ANGLES[angleIdx]
  const effectiveWaist = Number((waistCm - Math.max(0, waistCm - goalWaistCm) * (projWeek / 24)).toFixed(1))
  const effectiveWeight = Number((weightKg - Math.max(0, weightKg - targetWeightKg) * (projWeek / 24)).toFixed(1))
  const bodyFat = 495 / (1.0324 - 0.19077 * Math.log10(Math.max(1, effectiveWaist - neckCm)) + 0.15456 * Math.log10(heightCm)) - 450
  const effectiveBf = projWeek === 0 ? navyBfPct : Number(Math.max(4, Math.min(55, bodyFat)).toFixed(1))
  const rotate = (steps: number) => {
    const count = TURNTABLE_ANGLES.length
    setAngleIdx((previous) => ((previous + steps) % count + count) % count)
    setHasRotated(true)
  }
  const selectedState = selectedMuscle ? muscleStatus[selectedMuscle] ?? 'neutral' : null

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    dragStartXRef.current = e.clientX
    dragStartYRef.current = e.clientY
    lastStepXRef.current = e.clientX
    wasDraggedRef.current = false

  }

  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (dragStartXRef.current === null || dragStartYRef.current === null) return
    const totalDx = e.clientX - dragStartXRef.current
    const totalDy = e.clientY - dragStartYRef.current
    if (!wasDraggedRef.current) {
      if (Math.abs(totalDx) <= 8 || Math.abs(totalDx) < Math.abs(totalDy)) return
      wasDraggedRef.current = true
      setIsDragging(true)
      try { e.currentTarget.setPointerCapture(e.pointerId) } catch { /* Pointer capture is optional. */ }
    }
    const stepDx = e.clientX - lastStepXRef.current
    const stepPx = 32
    if (Math.abs(stepDx) >= stepPx) {
      const steps = Math.trunc(stepDx / stepPx)
      lastStepXRef.current += steps * stepPx
      rotate(steps)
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
          aria-pressed={showGhost}
          onClick={() => setShowGhost(!showGhost)}
          className={`somatic-seg-btn ${showGhost ? 'somatic-seg-btn-active' : ''}`}
        >
          Goal
        </button>
        <button
          type="button"
          aria-pressed={showVat}
          onClick={() => setShowVat(!showVat)}
          className="somatic-seg-btn"
          style={
            showVat
              ? { borderColor: '#c46c27', background: 'rgba(196, 108, 39, 0.14)', color: '#c46c27' }
              : undefined
          }
        >
          Waist
        </button>
        <button
          type="button"
          aria-pressed={showUnworkedGaps}
          onClick={() => setShowUnworkedGaps(!showUnworkedGaps)}
          className="somatic-seg-btn"
          style={
            showUnworkedGaps
              ? { borderColor: '#d97706', background: 'rgba(217, 119, 6, 0.14)', color: '#d97706' }
              : undefined
          }
        >
          Untrained
        </button>
      </div>

      {/* Touch-Drag / Mouse-Drag 360° Turntable Stage */}
      <div
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
        onPointerLeave={(event) => {
          if (!isDragging) onPointerEnd(event)
        }}
        onClickCapture={(event) => {
          if (event.detail > 0 && wasDraggedRef.current) event.stopPropagation()
        }}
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
          goalAnthropometrics={{ weightKg: targetWeightKg, waistCm: goalWaistCm, chestCm, hipCm }}
          showGoalGhost={showGhost}
          showUnworkedGaps={showUnworkedGaps}
          showVatFocus={showVat}
          muscleStatus={muscleStatus}
          selectedMuscle={selectedMuscle}
          onSelectMuscle={(zone) => {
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
        <div className="somatic-row-between" style={{ gap: 8 }}>
          <button type="button" className="somatic-chip" aria-label="Rotate left" onClick={() => rotate(-1)}>‹</button>
          <span aria-live="polite" className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
            {ANGLE_LABELS[angle]} {!hasRotated ? '· Drag to rotate' : ''}
          </span>
          <button type="button" className="somatic-chip" aria-label="Rotate right" onClick={() => rotate(1)}>›</button>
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
              ? 'Training logged'
              : selectedState === 'worked_week'
                ? 'Worked This Week'
                : selectedState === 'unworked'
                  ? 'No training logged in 7 days'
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
          <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700 }}>{(effectiveWaist / heightCm).toFixed(3)}</div>
        </div>
        <div style={{ textAlign: 'center', padding: '5px 4px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)' }}>
          <div style={{ fontSize: 9, color: 'var(--s-muted)', textTransform: 'uppercase' }}>Est. BF</div>
          <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700 }}>~{effectiveBf}%</div>
        </div>
      </div>

      <p className="somatic-help">Slide to compare your starting size with your goal. The intermediate sizes are illustrations.</p>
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
          <span>Start</span>
          <span style={{ color: 'var(--s-sage)', fontWeight: 600 }}>
            {projWeek === 0 ? 'Current' : `Goal preview · week ${projWeek}`}
          </span>
          <span>Goal</span>
        </div>
        <input
          aria-label="Illustrative goal preview, weeks" type="range"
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
