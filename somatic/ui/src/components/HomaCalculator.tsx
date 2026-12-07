import { useState } from 'react'
import type { HomaValues } from '../types'

const GLUCOSE_MG_DL_PER_MMOL_L = 18.0182

/** Glucose must be in mmol/L and insulin in µIU/mL for this equation. */
export function homaIr(glucose: string, insulin: string): string | null {
  if (!glucose.trim() || !insulin.trim()) return null
  const g = Number(glucose)
  const i = Number(insulin)
  if (!Number.isFinite(g) || !Number.isFinite(i) || g <= 0 || i <= 0) return null
  const value = (g * i) / 22.5
  return Number.isFinite(value) ? value.toFixed(2) : null
}

export default function HomaCalculator({ onChange }: { onChange?: (values: HomaValues) => void } = {}) {
  const [glucose, setGlucose] = useState('')
  const [insulin, setInsulin] = useState('')
  const [unit, setUnit] = useState<'mmol/L' | 'mg/dL'>('mmol/L')
  const inMmol = unit === 'mmol/L'
  const glucoseMgDl = (value: string) => Number(value) * (inMmol ? GLUCOSE_MG_DL_PER_MMOL_L : 1)
  const loggedResult = (glucoseValue: string, insulinValue: string) => {
    const mg = glucoseMgDl(glucoseValue)
    const i = Number(insulinValue)
    if (!Number.isFinite(mg) || !Number.isFinite(i) || mg <= 0 || i <= 0) return null
    const calculated = mg * i / 405
    return Number.isFinite(calculated) ? calculated.toFixed(2) : null
  }
  const result = onChange ? loggedResult(glucose, insulin) : homaIr(glucose, insulin)

  function emit(nextGlucose: string, nextInsulin: string) {
    const mg = glucoseMgDl(nextGlucose)
    const ins = Number(nextInsulin)
    const homa = loggedResult(nextGlucose, nextInsulin)
    onChange?.({
      fasting_glucose_mg_dl: Number.isFinite(mg) && mg > 0 ? mg : null,
      fasting_insulin_uiu_ml: Number.isFinite(ins) && ins > 0 ? ins : null,
      homa_ir: homa === null ? null : Number(homa),
    })
  }
  return (
    <div>
      <div className="somatic-grid-2">
        <label className="somatic-field-grow">
          <span className="somatic-field-label">Fasting glucose ({unit})</span>
          <input type="number" min="0.001" max={inMmol ? 1000 / GLUCOSE_MG_DL_PER_MMOL_L : 1000} step="any" value={glucose} onChange={(e) => { setGlucose(e.target.value); emit(e.target.value, insulin) }} className="somatic-input somatic-mono" />
        </label>
        <label className="somatic-field-grow">
          <span className="somatic-field-label">Fasting insulin (µIU/mL)</span>
          <input type="number" min="0.001" max={1000} step="any" value={insulin} onChange={(e) => { setInsulin(e.target.value); emit(glucose, e.target.value) }} className="somatic-input somatic-mono" />
        </label>
      </div>
      {onChange && (
        <label>
          <span className="somatic-field-label">Glucose unit</span>
          <select className="somatic-select" value={unit} onChange={(e) => {
            const nextUnit = e.target.value === 'mg/dL' ? 'mg/dL' : 'mmol/L'
            if (nextUnit === unit) return
            setUnit(nextUnit)
            const factor = inMmol ? GLUCOSE_MG_DL_PER_MMOL_L : 1 / GLUCOSE_MG_DL_PER_MMOL_L
            if (glucose) setGlucose(String(Number((Number(glucose) * factor).toPrecision(12))))
          }}>
            <option value="mmol/L">mmol/L</option>
            <option value="mg/dL">mg/dL</option>
          </select>
        </label>
      )}
      <p aria-live="polite" className="somatic-mono">HOMA-IR: {result ?? '—'}</p>
    </div>
  )
}
