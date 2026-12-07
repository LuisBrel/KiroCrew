import React, { useRef, useState } from 'react'
import SomaticModal from './SomaticModal'

export interface IntervalTimerModalProps {
  open: boolean
  onClose: () => void
  title: React.ReactNode
  eyebrow?: string
  maxWidth?: number
  totalSeconds: number
  secondsLeft: number
  running: boolean
  centerLabel?: string
  statusLabel?: string
  accentColor?: string
  ringSize?: number
  strokeWidth?: number
  stepTitle?: string
  stepSubtitle?: string
  stepMeta?: string
  totalSteps?: number
  currentStepIndex?: number
  completedStepIndices?: number[]
  onJumpStep?: (index: number) => void
  visualSlot?: React.ReactNode
  nextStepPreview?: React.ReactNode
  controlsSlot?: React.ReactNode
  onToggleRunning: () => void
  primaryActionLabel?: string
  onPrevStep?: () => void
  prevDisabled?: boolean
  onNextStep?: () => void
  nextLabel?: string
  onFinishNow?: () => void | Promise<void>
  finishLabel?: string
  footerNote?: React.ReactNode
}

function formatClock(sec: number): string {
  const safe = Math.max(0, Math.round(sec))
  const m = Math.floor(safe / 60)
  const s = safe % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

export default function IntervalTimerModal({
  open,
  onClose,
  title,
  eyebrow,
  maxWidth = 480,
  totalSeconds,
  secondsLeft,
  running,
  centerLabel,
  statusLabel,
  accentColor = 'var(--s-sage)',
  ringSize = 148,
  strokeWidth = 10,
  stepTitle,
  stepSubtitle,
  stepMeta,
  totalSteps = 0,
  currentStepIndex = 0,
  completedStepIndices = [],
  onJumpStep,
  visualSlot,
  nextStepPreview,
  controlsSlot,
  onToggleRunning,
  primaryActionLabel,
  onPrevStep,
  prevDisabled = false,
  onNextStep,
  nextLabel = 'Next',
  onFinishNow,
  finishLabel = 'Mark Complete & Close',
  footerNote,
}: IntervalTimerModalProps) {
  const [finishBusy, setFinishBusy] = useState(false)
  const finishPending = useRef(false)
  const finish = async () => {
    if (finishPending.current || !onFinishNow) return
    finishPending.current = true
    setFinishBusy(true)
    try {
      await onFinishNow()
    } catch {
      // App displays the error and the timer remains open for retry.
    } finally {
      finishPending.current = false
      setFinishBusy(false)
    }
  }

  const safeTotal = Math.max(1, totalSeconds)
  const clampedLeft = Math.max(0, Math.min(safeTotal, secondsLeft))
  const progress = (safeTotal - clampedLeft) / safeTotal
  const radius = (ringSize - strokeWidth * 2) / 2
  const circumference = 2 * Math.PI * radius
  const dashOffset = circumference * (1 - progress)
  const completedSet = new Set(completedStepIndices)

  const resolvedCenter = centerLabel ?? formatClock(secondsLeft)
  const resolvedStatus = statusLabel ?? (clampedLeft === 0 ? 'DONE' : running ? 'ACTIVE' : 'PAUSED')
  const resolvedPrimaryLabel = primaryActionLabel ?? (running ? 'Pause' : 'Start')

  const modalFooter = (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        {onPrevStep && (
          <button
            type="button"
            disabled={prevDisabled || finishBusy}
            onClick={onPrevStep}
            className="somatic-btn-ghost"
            style={{ opacity: prevDisabled ? 0.45 : 1 }}
          >
            Prev
          </button>
        )}
        <button
          type="button"
          onClick={onToggleRunning}
          disabled={finishBusy || clampedLeft === 0}
          className="somatic-btn-primary"
          style={{ flex: 1, minWidth: 140 }}
        >
          {resolvedPrimaryLabel}
        </button>
        {onNextStep && (
          <button
            type="button"
            onClick={onNextStep}
            disabled={finishBusy}
            className="somatic-btn-ghost"
          >
            {nextLabel}
          </button>
        )}
      </div>
      {onFinishNow && (
        <button
          type="button"
          onClick={finish}
          disabled={finishBusy}
          className="somatic-btn-ghost"
          style={{ width: '100%' }}
        >
          {finishLabel}
        </button>
      )}
    </div>
  )

  return (
    <SomaticModal
      open={open}
      onClose={onClose}
      title={title}
      eyebrow={eyebrow}
      maxWidth={maxWidth}
      footer={modalFooter}
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {totalSteps > 1 && (
          <div style={{ display: 'flex', gap: 4 }}>
            {Array.from({ length: totalSteps }, (_, idx) => {
              const isCurrent = idx === currentStepIndex
              const isDone = completedSet.has(idx)
              return (
                <button
                  key={idx}
                  type="button"
                  onClick={onJumpStep ? () => onJumpStep(idx) : undefined}
                  aria-label={`Step ${idx + 1}`}
                  aria-current={isCurrent ? 'step' : undefined}
                  disabled={!onJumpStep || finishBusy}
                  style={{
                    flex: 1,
                    minHeight: 28,
                    background: 'transparent',
                    border: 'none',
                    padding: 0,
                    cursor: onJumpStep ? 'pointer' : 'default',
                  }}
                >
                  <span aria-hidden="true" style={{
                    display: 'block',
                    height: 8,
                    borderRadius: 99,
                    background: isCurrent ? accentColor : isDone ? 'var(--s-sage)' : 'var(--s-border)',
                  }} />
                </button>
              )
            })}
          </div>
        )}

        {visualSlot}

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 14,
            padding: 12,
            borderRadius: 14,
            border: '1px solid var(--s-border)',
            background: 'var(--s-bg)',
          }}
        >
          {/* High-contrast SVG Progress Ring */}
          <div
            style={{
              position: 'relative',
              width: ringSize,
              height: ringSize,
              flexShrink: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <svg
              width={ringSize}
              height={ringSize}
              viewBox={`0 0 ${ringSize} ${ringSize}`}
              aria-label={`Timer ${resolvedCenter} ${resolvedStatus}`}
              style={{ display: 'block' }}
            >
              {/* Subtle solid disc for high-contrast backdrop in both Pearl & Night modes */}
              <circle
                cx={ringSize / 2}
                cy={ringSize / 2}
                r={radius}
                fill="var(--s-surface)"
                stroke="var(--s-border)"
                strokeWidth={strokeWidth}
              />
              {/* Crisp high-contrast inner hairline border */}
              <circle
                cx={ringSize / 2}
                cy={ringSize / 2}
                r={Math.max(4, radius - strokeWidth / 2 - 2)}
                fill="none"
                stroke="var(--s-border)"
                strokeWidth={1}
                opacity={0.75}
              />
              {/* Active progress arc */}
              <circle
                cx={ringSize / 2}
                cy={ringSize / 2}
                r={radius}
                fill="none"
                stroke={accentColor}
                strokeWidth={strokeWidth}
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={dashOffset}
                transform={`rotate(-90 ${ringSize / 2} ${ringSize / 2})`}
                style={{ transition: 'stroke-dashoffset 0.25s linear, stroke 0.2s ease' }}
              />
            </svg>
            <div
              style={{
                position: 'absolute',
                inset: 0,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                pointerEvents: 'none',
                textAlign: 'center',
              }}
            >
              <div
                className="somatic-mono"
                style={{
                  fontSize: ringSize >= 140 ? 28 : 22,
                  fontWeight: 700,
                  lineHeight: 1.05,
                  color: 'var(--s-ink)',
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {resolvedCenter}
              </div>
              <div
                className="somatic-mono"
                style={{
                  marginTop: 4,
                  fontSize: 10,
                  fontWeight: 700,
                  letterSpacing: '0.08em',
                  textTransform: 'uppercase',
                  color: accentColor,
                }}
              >
                {resolvedStatus}
              </div>
            </div>
          </div>

          <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 4 }}>
            {stepTitle && (
              <div className="somatic-serif" style={{ fontSize: 16, fontWeight: 600, color: 'var(--s-ink)', lineHeight: 1.25 }}>
                {stepTitle}
              </div>
            )}
            {stepSubtitle && (
              <div style={{ fontSize: 12, color: 'var(--s-muted)', lineHeight: 1.4 }}>
                {stepSubtitle}
              </div>
            )}
            {stepMeta && (
              <div className="somatic-mono" style={{ fontSize: 11, color: accentColor, fontWeight: 700, marginTop: 2 }}>
                {stepMeta}
              </div>
            )}
            {controlsSlot}
          </div>
        </div>

        {nextStepPreview}
        {footerNote && (
          <div style={{ fontSize: 11, color: 'var(--s-muted)', lineHeight: 1.4 }}>{footerNote}</div>
        )}
      </div>
    </SomaticModal>
  )
}
