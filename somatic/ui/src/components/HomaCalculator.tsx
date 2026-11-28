import { useState } from 'react'

/** Glucose must be in mmol/L and insulin in µIU/mL for this equation. */
export function homaIr(glucose: string, insulin: string): string | null {
  if (!glucose.trim() || !insulin.trim()) return null
  const g = Number(glucose)
  const i = Number(insulin)
  if (!Number.isFinite(g) || !Number.isFinite(i) || g <= 0 || i <= 0) return null
  return ((g * i) / 22.5).toFixed(2)
}

export default function HomaCalculator() {
  const [glucose, setGlucose] = useState('')
  const [insulin, setInsulin] = useState('')
  const result = homaIr(glucose, insulin)
  return (
    <div>
      <div className="somatic-grid-2">
        <label className="somatic-field-grow">
          <span className="somatic-field-label">Fasting glucose (mmol/L)</span>
          <input type="number" min="0" step="any" value={glucose} onChange={(e) => setGlucose(e.target.value)} className="somatic-input somatic-mono" />
        </label>
        <label className="somatic-field-grow">
          <span className="somatic-field-label">Fasting insulin (µIU/mL)</span>
          <input type="number" min="0" step="any" value={insulin} onChange={(e) => setInsulin(e.target.value)} className="somatic-input somatic-mono" />
        </label>
      </div>
      <p aria-live="polite" className="somatic-mono">HOMA-IR: {result ?? '—'}</p>
    </div>
  )
}
