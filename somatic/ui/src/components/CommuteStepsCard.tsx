import React, { useEffect, useState } from 'react'
import { CheckIcon, FootstepsIcon } from './SomaticIcons'

interface Props {
  commuteToWork: boolean
  commuteToHome: boolean
  commuteKm: number
  stepsCount: number
  badgeText?: string
  badgeStyle?: React.CSSProperties
  footerNote?: string
  footerColor?: string
  onToggleCommute: (patch: { commute_to_work?: number; commute_to_home?: number }) => Promise<void>
  onSaveSteps: (steps: number) => Promise<void>
}

export default function CommuteStepsCard({
  commuteToWork,
  commuteToHome,
  commuteKm,
  stepsCount,
  badgeText,
  badgeStyle,
  footerNote,
  footerColor,
  onToggleCommute,
  onSaveSteps,
}: Props) {
  const [stepsDraft, setStepsDraft] = useState(stepsCount)
  useEffect(() => setStepsDraft(stepsCount), [stepsCount])

  return (
    <div className="somatic-card somatic-stack-sm">
      <div className="somatic-row-between">
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, minWidth: 0 }}>
          <FootstepsIcon size={15} />
          <h3 className="somatic-serif" style={{ fontSize: 16, fontWeight: 600, margin: 0 }}>
            Barcelona Commute &amp; Steps
          </h3>
        </div>
        {badgeText && (
          <span className="somatic-pill somatic-mono" style={{ fontSize: 10, ...badgeStyle }}>
            {badgeText}
          </span>
        )}
      </div>

      <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>
        Rosselló 300 ↔ Pallars 196 · 3.1 km / leg · <strong className="somatic-mono">{commuteKm.toFixed(1)} km</strong>
      </div>

      <div className="somatic-grid-2">
        <button
          type="button"
          onClick={() => onToggleCommute({ commute_to_work: commuteToWork ? 0 : 1 })}
          className={`somatic-btn somatic-btn-compact ${commuteToWork ? 'somatic-btn-active' : ''}`}
        >
          {commuteToWork && <CheckIcon size={13} />}
          <span>To Work · 3.1 km</span>
        </button>
        <button
          type="button"
          onClick={() => onToggleCommute({ commute_to_home: commuteToHome ? 0 : 1 })}
          className={`somatic-btn somatic-btn-compact ${commuteToHome ? 'somatic-btn-active' : ''}`}
        >
          {commuteToHome && <CheckIcon size={13} />}
          <span>To Home · 3.1 km</span>
        </button>
      </div>

      <div className="somatic-inline-input-row">
        <label className="somatic-field-grow">
          <span className="somatic-field-label">Total daily steps</span>
          <input
            type="number"
            inputMode="numeric"
            min={0}
            step={500}
            value={stepsDraft}
            onChange={(e) => setStepsDraft(Math.max(0, Number(e.target.value)))}
            className="somatic-input somatic-mono"
          />
        </label>
        <button
          type="button"
          onClick={() => onSaveSteps(stepsDraft)}
          className="somatic-btn-primary"
          style={{ minHeight: 42, padding: '0 16px', flexShrink: 0 }}
        >
          Save
        </button>
      </div>

      {footerNote && (
        <div
          className="somatic-mono"
          style={{ fontSize: 10, color: footerColor || 'var(--s-muted)', lineHeight: 1.4 }}
        >
          {footerNote}
        </div>
      )}
    </div>
  )
}
