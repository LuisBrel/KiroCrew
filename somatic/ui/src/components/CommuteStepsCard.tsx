import React, { useRef, useState } from 'react'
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
  const [stepsDraft, setStepsDraft] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const pending = useRef(false)
  const value = stepsDraft ?? String(stepsCount)
  const steps = Number(value)
  const valid = value.trim() !== '' && Number.isFinite(steps) && steps >= 0

  const run = async (action: () => Promise<void>) => {
    if (pending.current) return
    pending.current = true
    setSaving(true)
    try {
      await action()
    } catch {
      // App displays the error and the draft stays available.
    } finally {
      pending.current = false
      setSaving(false)
    }
  }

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
          disabled={saving}
          onClick={() => void run(() => onToggleCommute({ commute_to_work: commuteToWork ? 0 : 1 }))}
          className={`somatic-btn somatic-btn-compact ${commuteToWork ? 'somatic-btn-active' : ''}`}
        >
          {commuteToWork && <CheckIcon size={13} />}
          <span>To Work · 3.1 km</span>
        </button>
        <button
          type="button"
          disabled={saving}
          onClick={() => void run(() => onToggleCommute({ commute_to_home: commuteToHome ? 0 : 1 }))}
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
            step={1}
            value={value}
            disabled={saving}
            onChange={(e) => setStepsDraft(e.target.value)}
            className="somatic-input somatic-mono"
          />
        </label>
        <button
          type="button"
          disabled={saving || !valid}
          onClick={() => {
            if (!valid) return
            void run(async () => {
              await onSaveSteps(Math.round(steps))
              setStepsDraft(null)
            })
          }}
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
