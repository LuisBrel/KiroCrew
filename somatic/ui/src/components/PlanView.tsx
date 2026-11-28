import { useEffect, useState } from 'react'
import { PlanMealEntry, PlanPayload, formatDisplayDate } from '../types'
import SomaticModal from './SomaticModal'
import {
  BellExportIcon,
  CheckIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  FlaskAuditIcon,
  MinusIcon,
  PantryBoxIcon,
  PlanNavIcon,
  PlusIcon,
  ShoppingBagIcon,
} from './SomaticIcons'

interface Props {
  plan: PlanPayload | null
  weekNumber: number
  onChangeWeek: (wk: number) => void
  onLogPlannedMeal: (mealEntryId: number) => Promise<void>
  onUpdatePlannedMeal: (
    mealEntryId: number,
    items: Array<{ food_id: string; planned_grams: number }>,
    applyFuture: boolean,
  ) => Promise<void>
  onRestockPantry: (
    items: Array<Record<string, unknown>>,
    mode?: 'add' | 'set',
  ) => Promise<void>
  onExportReminders: (listName: string) => Promise<{
    exported: boolean
    list_name?: string
    created_count?: number
    skipped_count?: number
    error?: string
    fallback_text?: string
  }>
  effectiveDayMode?: string
  baseDayMode?: string
  daysUntilLeptinRefeed?: number
  dietStartDate?: string
  onSetDayMode?: (mode: 'training' | 'rest' | 'leptin_refeed') => Promise<void>
}

interface RefeedCycleRow {
  cycle: number
  protocolWeek: number
  dayStartOffset: number
  dayEndOffset: number
  startDate: string
  endDate: string
  status: 'Completed' | 'Active' | 'Upcoming'
}

const REFEED_TARGETS = {
  kcal: 3000,
  protein_g: 205,
  carbs_g: 380,
  fat_g: 72,
  training_kcal: 2670,
  training_carbs_g: 282,
  rest_kcal: 2400,
  rest_carbs_g: 236,
} as const

function addDaysIso(isoDate: string, deltaDays: number): string {
  const d = new Date(`${isoDate}T12:00:00`)
  if (Number.isNaN(d.getTime())) return isoDate
  d.setDate(d.getDate() + deltaDays)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function computeRefeedCycles(dietStartIso: string, referenceIso: string): RefeedCycleRow[] {
  const rows: RefeedCycleRow[] = []
  for (let cycle = 1; cycle <= 4; cycle += 1) {
    const dayStartOffset = cycle * 42
    const dayEndOffset = dayStartOffset + 4
    const startDate = addDaysIso(dietStartIso, dayStartOffset)
    const endDate = addDaysIso(dietStartIso, dayEndOffset)
    let status: RefeedCycleRow['status'] = 'Upcoming'
    if (referenceIso > endDate) status = 'Completed'
    else if (referenceIso >= startDate && referenceIso <= endDate) status = 'Active'
    rows.push({
      cycle,
      protocolWeek: cycle * 6 + 1,
      dayStartOffset,
      dayEndOffset,
      startDate,
      endDate,
      status,
    })
  }
  return rows
}

const DAY_NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

const NOVA_LABELS: Record<string, { label: string; color: string }> = {
  '1': { label: 'NOVA 1 · Unprocessed', color: '#4b6344' },
  '2': { label: 'NOVA 2 · Culinary', color: '#63725b' },
  '3': { label: 'NOVA 3 · Processed', color: '#c46c27' },
  '4': { label: 'NOVA 4 · Ultra-Processed', color: '#a34435' },
}

function isoWeekday(isoDate: string): number {
  const d = new Date(`${isoDate}T12:00:00`)
  if (Number.isNaN(d.getTime())) return 1
  const js = d.getDay() // 0=Sun..6=Sat
  return js === 0 ? 7 : js
}

export default function PlanView({
  plan,
  weekNumber,
  onChangeWeek,
  onLogPlannedMeal,
  onUpdatePlannedMeal,
  onRestockPantry,
  onExportReminders,
  effectiveDayMode,
  baseDayMode,
  daysUntilLeptinRefeed,
  dietStartDate,
  onSetDayMode,
}: Props) {
  const [subTab, setSubTab] = useState<'intake' | 'meals' | 'pantry' | 'audit'>('intake')
  const [selectedDay, setSelectedDay] = useState<number>(() => (plan ? isoWeekday(plan.date) : 1))
  const [editingMealId, setEditingMealId] = useState<number | null>(null)
  const [editItems, setEditItems] = useState<Array<{ food_id: string; name: string; planned_grams: number }>>([])
  const [applyFuture, setApplyFuture] = useState(false)
  const [busyId, setBusyId] = useState<string | null>(null)

  // Reminders & Restock state
  const [selectedList, setSelectedList] = useState<string>('Family Shopping')
  const [reminderMsg, setReminderMsg] = useState<{ ok: boolean; text: string; fallback?: string } | null>(null)
  const [pantryFilter, setPantryFilter] = useState<'all' | 'needed'>('all')
  const [newItemName, setNewItemName] = useState('')
  const [newItemGrams, setNewItemGrams] = useState('500')
  const [newItemStore, setNewItemStore] = useState('Mercadona')
  const [newItemPrice, setNewItemPrice] = useState('2.50')

  useEffect(() => {
    if (plan?.reminders?.default_list) {
      setSelectedList((prev) =>
        plan.reminders.lists.includes(prev) ? prev : plan.reminders.default_list,
      )
    }
  }, [plan?.reminders?.default_list, plan?.reminders?.lists])

  if (!plan) {
    return (
      <div className="somatic-card" style={{ fontSize: 13, color: 'var(--s-muted)' }}>
        Loading Week {weekNumber} Plan, Pantry &amp; Audit…
      </div>
    )
  }

  const dayObj = plan.days.find((d) => d.day_of_week === selectedDay) ?? plan.days[0]
  const mealsForDay = dayObj?.meals ?? []

  const startEditMeal = (m: PlanMealEntry) => {
    setEditingMealId(m.id)
    setEditItems(m.items.map((it) => ({ food_id: it.food_id, name: it.name, planned_grams: it.planned_grams })))
    setApplyFuture(false)
  }

  const saveEditMeal = async () => {
    if (editingMealId === null) return
    setBusyId(`edit_${editingMealId}`)
    try {
      await onUpdatePlannedMeal(
        editingMealId,
        editItems.map((it) => ({ food_id: it.food_id, planned_grams: it.planned_grams })),
        applyFuture,
      )
      setEditingMealId(null)
    } finally {
      setBusyId(null)
    }
  }

  const handleExportReminders = async () => {
    setBusyId('reminders')
    setReminderMsg(null)
    try {
      const res = await onExportReminders(selectedList)
      if (res.exported) {
        setReminderMsg({
          ok: true,
          text: `Sent to "${res.list_name}": ${res.created_count ?? 0} added, ${res.skipped_count ?? 0} duplicates skipped.`,
        })
      } else {
        setReminderMsg({
          ok: false,
          text: res.error || 'Could not export to Apple Reminders.',
          fallback: res.fallback_text,
        })
      }
    } finally {
      setBusyId(null)
    }
  }

  const handleAddCustomRestock = async () => {
    const clean = newItemName.trim()
    if (!clean) return
    setBusyId('custom_restock')
    try {
      await onRestockPantry(
        [
          {
            name: clean,
            grams: Math.max(1, Number(newItemGrams) || 500),
            store: newItemStore,
            price_eur: Number(newItemPrice) || 2.5,
          },
        ],
        'add',
      )
      setNewItemName('')
    } finally {
      setBusyId(null)
    }
  }

  const shoppingByStore = plan.shopping_list.items.reduce<Record<string, typeof plan.shopping_list.items>>(
    (acc, item) => {
      if (!acc[item.store]) acc[item.store] = []
      acc[item.store].push(item)
      return acc
    },
    {},
  )

  const filteredPantry =
    pantryFilter === 'needed'
      ? plan.pantry.filter((p) => p.weekly_need_grams > 0)
      : plan.pantry

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      {/* Week Controller + Subview Switcher */}
      <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <PlanNavIcon size={18} />
            <div>
              <h2 className="somatic-serif" style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>
                Plan, Pantry &amp; Ingredient Control
              </h2>
              <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                {formatDisplayDate(plan.date)} · Protocol Week {weekNumber} of 24
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <button
              type="button"
              disabled={weekNumber <= 1}
              onClick={() => onChangeWeek(Math.max(1, weekNumber - 1))}
              aria-label="Previous week"
              className="somatic-chip"
              style={{ minHeight: 36, padding: '3px 8px', color: 'var(--s-ink)', opacity: weekNumber <= 1 ? 0.35 : 1 }}
            >
              <ChevronLeftIcon size={13} />
            </button>
            <select
              value={weekNumber}
              onChange={(e) => onChangeWeek(Number(e.target.value))}
              aria-label="Select protocol week"
              className="somatic-select somatic-mono"
              style={{ width: 108, minHeight: 36, padding: '5px 26px 5px 10px' }}
            >
              {Array.from({ length: 24 }, (_, idx) => idx + 1).map((w) => (
                <option key={w} value={w}>
                  Week {w}
                </option>
              ))}
            </select>
            <button
              type="button"
              disabled={weekNumber >= 24}
              onClick={() => onChangeWeek(Math.min(24, weekNumber + 1))}
              aria-label="Next week"
              className="somatic-chip"
              style={{ minHeight: 36, padding: '3px 8px', color: 'var(--s-ink)', opacity: weekNumber >= 24 ? 0.35 : 1 }}
            >
              <ChevronRightIcon size={13} />
            </button>
          </div>
        </div>

        {/* 4-Column Single-Row Segmented Subviews (Zero wrapping on 375px) */}
        <div className="somatic-seg-4">
          {(
            [
              { id: 'intake', label: 'Intake' },
              { id: 'meals', label: 'Meals' },
              { id: 'pantry', label: `Pantry (${plan.shopping_list.items_count})` },
              { id: 'audit', label: 'Audit' },
            ] as const
          ).map(({ id, label }) => (
            <button
              key={id}
              type="button"
              onClick={() => setSubTab(id)}
              className={`somatic-seg-btn ${subTab === id ? 'somatic-seg-btn-active' : ''}`}
            >
              <span>{label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* SUBVIEW 1: DAILY INTAKE % PROGRESS BARS */}
      {subTab === 'intake' && (
        <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
              Daily Targets &amp; Caps (% Coverage)
            </h3>
            <span className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-muted)' }}>
              {formatDisplayDate(plan.date)}
            </span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 10 }}>
            {plan.intake_bars.map((bar) => {
              const barColor =
                bar.status === 'over'
                  ? 'var(--s-rust)'
                  : bar.status === 'warn' || bar.status === 'under'
                    ? 'var(--s-amber)'
                    : 'var(--s-sage)'
              const deltaText =
                bar.delta > 0
                  ? `+${bar.delta} ${bar.unit} over`
                  : `${Math.abs(bar.delta)} ${bar.unit} left`
              return (
                <div
                  key={bar.key}
                  style={{
                    padding: 10,
                    borderRadius: 14,
                    border: '1px solid var(--s-border)',
                    background: 'var(--s-bg)',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', fontSize: 12 }}>
                    <span style={{ fontWeight: 600 }}>{bar.label}</span>
                    <span className="somatic-mono" style={{ fontWeight: 700, color: barColor }}>
                      {bar.pct}%
                    </span>
                  </div>
                  <div style={{ height: 7, borderRadius: 99, background: 'var(--s-surface)', marginTop: 6, overflow: 'hidden', border: '1px solid var(--s-border)' }}>
                    <div
                      style={{
                        width: `${Math.min(100, bar.pct)}%`,
                        height: '100%',
                        background: barColor,
                        transition: 'width 200ms ease',
                      }}
                    />
                  </div>
                  <div className="somatic-mono" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--s-muted)', marginTop: 5 }}>
                    <span>
                      {bar.eaten} / {bar.target} {bar.unit}
                    </span>
                    <span style={{ color: bar.delta > 0 && bar.bound === 'max' ? 'var(--s-rust)' : 'var(--s-muted)' }}>
                      {deltaText}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {subTab === 'intake' && (() => {
        const refStart = dietStartDate || plan.date
        const refeedCycles = computeRefeedCycles(refStart, plan.date)
        const isRefeedActive = effectiveDayMode === 'leptin_refeed' || baseDayMode === 'leptin_refeed'
        const activeMode = baseDayMode || effectiveDayMode || 'training'
        const daysRemaining = typeof daysUntilLeptinRefeed === 'number' ? daysUntilLeptinRefeed : 42
        const trainCarbBump = REFEED_TARGETS.carbs_g - REFEED_TARGETS.training_carbs_g
        const trainKcalBump = REFEED_TARGETS.kcal - REFEED_TARGETS.training_kcal
        const restCarbBump = REFEED_TARGETS.carbs_g - REFEED_TARGETS.rest_carbs_g
        const restKcalBump = REFEED_TARGETS.kcal - REFEED_TARGETS.rest_kcal

        return (
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 8 }}>
              <div>
                <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--s-muted)' }}>
                  6-Week Metabolic Reset (Every 42 Days · 5-Day Window)
                </div>
                <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: '2px 0 0' }}>
                  Leptin Refeed Scheduler &amp; Maintenance Carb Bump
                </h3>
              </div>
              <span
                className={`somatic-pill somatic-mono ${isRefeedActive ? 'somatic-pill-sage' : ''}`}
                style={{ fontSize: 11, fontWeight: 600 }}
              >
                {isRefeedActive ? 'Active Refeed Window · 3,000 kcal' : `Next Auto-Refeed in ${daysRemaining}d`}
              </span>
            </div>

            {/* Maintenance Carb Bump Display */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 10 }}>
              <div style={{ padding: 10, borderRadius: 14, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', textTransform: 'uppercase' }}>
                  Maintenance Refeed Target
                </div>
                <div className="somatic-mono" style={{ fontSize: 16, fontWeight: 700, color: 'var(--s-sage)', marginTop: 3 }}>
                  {REFEED_TARGETS.kcal.toLocaleString()} kcal · {REFEED_TARGETS.carbs_g}g Carbs
                </div>
                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 3 }}>
                  {REFEED_TARGETS.protein_g}g Protein · {REFEED_TARGETS.fat_g}g Fat (low-fat leptin restore)
                </div>
              </div>

              <div style={{ padding: 10, borderRadius: 14, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', textTransform: 'uppercase' }}>
                  Carb Bump vs Training Day
                </div>
                <div className="somatic-mono" style={{ fontSize: 16, fontWeight: 700, color: 'var(--s-ink)', marginTop: 3 }}>
                  +{trainCarbBump}g Carbs (+{trainKcalBump} kcal)
                </div>
                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 3 }}>
                  From {REFEED_TARGETS.training_carbs_g}g C / {REFEED_TARGETS.training_kcal.toLocaleString()} kcal → {REFEED_TARGETS.carbs_g}g C
                </div>
              </div>

              <div style={{ padding: 10, borderRadius: 14, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', textTransform: 'uppercase' }}>
                  Carb Bump vs Rest Day
                </div>
                <div className="somatic-mono" style={{ fontSize: 16, fontWeight: 700, color: 'var(--s-ink)', marginTop: 3 }}>
                  +{restCarbBump}g Carbs (+{restKcalBump} kcal)
                </div>
                <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 3 }}>
                  From {REFEED_TARGETS.rest_carbs_g}g C / {REFEED_TARGETS.rest_kcal.toLocaleString()} kcal → {REFEED_TARGETS.carbs_g}g C
                </div>
              </div>
            </div>

            {onSetDayMode && (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
                <span className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-muted)' }}>
                  Today Day Mode Override ({formatDisplayDate(plan.date)}):
                </span>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {(
                    [
                      { id: 'training', label: 'Training (282g C)' },
                      { id: 'rest', label: 'Rest (236g C)' },
                      { id: 'leptin_refeed', label: 'Leptin Refeed (380g C)' },
                    ] as const
                  ).map(({ id, label }) => {
                    const selected = activeMode === id
                    return (
                      <button
                        key={id}
                        type="button"
                        disabled={busyId === 'day_mode'}
                        onClick={async () => {
                          setBusyId('day_mode')
                          try {
                            await onSetDayMode(id)
                          } finally {
                            setBusyId(null)
                          }
                        }}
                        className={`somatic-chip ${selected ? 'somatic-chip-active' : ''}`}
                        style={{ minHeight: 36, fontSize: 11 }}
                      >
                        {label}
                      </button>
                    )
                  })}
                </div>
              </div>
            )}

            {/* 6-Week Refeed Schedule Table */}
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                <thead>
                  <tr className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)', textAlign: 'left', borderBottom: '1px solid var(--s-border)' }}>
                    <th style={{ padding: '6px 8px' }}>Cycle</th>
                    <th style={{ padding: '6px 8px' }}>Day Window</th>
                    <th style={{ padding: '6px 8px' }}>Dates</th>
                    <th style={{ padding: '6px 8px' }}>Target &amp; Carb Bump</th>
                    <th style={{ padding: '6px 8px' }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {refeedCycles.map((row) => {
                    const badgeStyle =
                      row.status === 'Active'
                        ? { background: 'rgba(75, 99, 68, 0.16)', color: 'var(--s-sage)', borderColor: 'rgba(75, 99, 68, 0.4)' }
                        : row.status === 'Completed'
                          ? { opacity: 0.72 }
                          : {}
                    return (
                      <tr key={row.cycle} style={{ borderBottom: '1px solid var(--s-border)' }}>
                        <td className="somatic-mono" style={{ padding: '8px', fontWeight: 600 }}>
                          Cycle {row.cycle} (Wk {row.protocolWeek})
                        </td>
                        <td className="somatic-mono" style={{ padding: '8px', color: 'var(--s-muted)' }}>
                          Days {row.dayStartOffset}–{row.dayEndOffset}
                        </td>
                        <td className="somatic-mono" style={{ padding: '8px' }}>
                          {formatDisplayDate(row.startDate)} → {formatDisplayDate(row.endDate)}
                        </td>
                        <td className="somatic-mono" style={{ padding: '8px' }}>
                          {REFEED_TARGETS.kcal.toLocaleString()} kcal · {REFEED_TARGETS.carbs_g}g C (+{trainCarbBump}g / +{restCarbBump}g)
                        </td>
                        <td style={{ padding: '8px' }}>
                          <span className="somatic-pill somatic-mono" style={{ fontSize: 10, ...badgeStyle }}>
                            {row.status}
                          </span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )
      })()}

      {/* SUBVIEW 2: WEEK N MON-SUN MEAL PLAN */}
      {subTab === 'meals' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="somatic-seg-7">
            {DAY_NAMES.map((name, idx) => {
              const dow = idx + 1
              return (
                <button
                  key={name}
                  type="button"
                  onClick={() => setSelectedDay(dow)}
                  className={`somatic-seg-btn ${selectedDay === dow ? 'somatic-seg-btn-active' : ''}`}
                  style={{ padding: '4px 0', fontSize: 11 }}
                >
                  {name}
                </button>
              )
            })}
          </div>

          {mealsForDay.map((m) => (
            <div key={m.id} className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div>
                <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', color: 'var(--s-muted)' }}>
                  {DAY_NAMES[selectedDay - 1]} · {m.meal_slot}
                </div>
                <h3 className="somatic-serif" style={{ fontSize: 16, fontWeight: 600, margin: '2px 0 0' }}>
                  {m.title}
                </h3>
                <div className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-sage)', marginTop: 3 }}>
                  {m.kcal} kcal · {m.protein_g}g P · {m.sfa_g}g SFA
                </div>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                {m.items.map((it) => (
                  <span
                    key={it.food_id}
                    className="somatic-pill somatic-mono"
                    style={{
                      fontSize: 10,
                      borderColor: it.in_stock ? 'rgba(75, 99, 68, 0.35)' : 'rgba(196, 108, 39, 0.5)',
                      color: it.in_stock ? 'var(--s-ink)' : 'var(--s-amber)',
                    }}
                  >
                    {it.planned_grams}g {it.name} ({it.in_stock ? `${it.stock_grams}g left` : 'Buy'})
                  </span>
                ))}
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: 8, paddingTop: 4, borderTop: '1px solid var(--s-border)' }}>
                <button
                  type="button"
                  onClick={() => startEditMeal(m)}
                  className="somatic-btn somatic-btn-compact"
                >
                  Edit Grams
                </button>
                <button
                  type="button"
                  disabled={busyId === `log_${m.id}`}
                  onClick={async () => {
                    setBusyId(`log_${m.id}`)
                    try {
                      await onLogPlannedMeal(m.id)
                    } finally {
                      setBusyId(null)
                    }
                  }}
                  className={m.logged_today ? 'somatic-btn somatic-btn-compact' : 'somatic-btn-primary somatic-btn-compact'}
                  style={m.logged_today ? { borderColor: 'var(--s-sage)', color: 'var(--s-sage)' } : undefined}
                >
                  {m.logged_today ? (
                    <>
                      <CheckIcon size={13} />
                      <span>Logged Today</span>
                    </>
                  ) : (
                    <span>Log &amp; Deduct Pantry</span>
                  )}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Portaled Meal Editor Modal */}
      <SomaticModal
        open={editingMealId !== null}
        onClose={() => setEditingMealId(null)}
        eyebrow={`Week ${weekNumber} · ${DAY_NAMES[selectedDay - 1]}`}
        title="Edit Planned Meal Grams"
        footer={
          <button
            type="button"
            disabled={editingMealId !== null && busyId === `edit_${editingMealId}`}
            onClick={saveEditMeal}
            className="somatic-btn-primary"
            style={{ width: '100%' }}
          >
            {editingMealId !== null && busyId === `edit_${editingMealId}` ? 'Saving…' : 'Save Meal Changes'}
          </button>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {editItems.map((it, idx) => (
            <div key={`${it.food_id}_${idx}`} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
              <span style={{ fontSize: 13, fontWeight: 500, flex: 1, minWidth: 0 }}>{it.name}</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                <input
                  type="number"
                  inputMode="decimal"
                  step="any"
                  min={0}
                  value={it.planned_grams}
                  onChange={(e) => {
                    const v = Math.max(0, Number(e.target.value))
                    setEditItems((prev) => prev.map((x, i) => (i === idx ? { ...x, planned_grams: v } : x)))
                  }}
                  className="somatic-input somatic-mono"
                  style={{ width: 92 }}
                />
                <span className="somatic-mono" style={{ fontSize: 12, color: 'var(--s-muted)' }}>g</span>
              </div>
            </div>
          ))}
          {weekNumber < 24 && (
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: 'var(--s-muted)', marginTop: 4 }}>
              <input
                type="checkbox"
                checked={applyFuture}
                onChange={(e) => setApplyFuture(e.target.checked)}
              />
              <span>Apply this change to Weeks {weekNumber + 1}–24 as well</span>
            </label>
          )}
        </div>
      </SomaticModal>

      {/* SUBVIEW 3: PANTRY INVENTORY & AUTOMATIC SHOPPING LIST + APPLE REMINDERS */}
      {subTab === 'pantry' && (
        <div className="somatic-two-col" style={{ display: 'grid', gap: 14 }}>
          {/* Shopping List + Apple Reminders Export */}
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <ShoppingBagIcon size={17} />
                <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                  Week {weekNumber} Shopping List
                </h3>
              </div>
              <span className="somatic-mono" style={{ fontSize: 13, fontWeight: 700, color: 'var(--s-sage)' }}>
                ~€{plan.shopping_list.total_est_eur.toFixed(2)}
              </span>
            </div>

            {/* Export to Apple Reminders */}
            <div className="somatic-grid-responsive-2" style={{ gap: 8 }}>
              <select
                value={selectedList}
                onChange={(e) => setSelectedList(e.target.value)}
                aria-label="Apple Reminders list"
                className="somatic-select"
              >
                {(plan.reminders.lists.length > 0 ? plan.reminders.lists : ['Family Shopping', 'Reminders']).map((ln) => (
                  <option key={ln} value={ln}>
                    Reminders: {ln}
                  </option>
                ))}
              </select>
              <button
                type="button"
                disabled={busyId === 'reminders' || plan.shopping_list.items.length === 0}
                onClick={handleExportReminders}
                className="somatic-btn-primary"
                style={{ whiteSpace: 'nowrap' }}
              >
                <BellExportIcon size={14} />
                <span>{busyId === 'reminders' ? 'Sending…' : 'Send to Reminders'}</span>
              </button>
            </div>

            {reminderMsg && (
              <div className={reminderMsg.ok ? 'somatic-banner-sage' : 'somatic-banner-amber'} style={{ fontSize: 11, padding: '8px 10px' }}>
                <div>{reminderMsg.text}</div>
                {reminderMsg.fallback && (
                  <pre style={{ margin: '6px 0 0', fontSize: 10, whiteSpace: 'pre-wrap' }}>{reminderMsg.fallback}</pre>
                )}
              </div>
            )}

            {plan.shopping_list.items.length === 0 ? (
              <div className="somatic-banner-sage" style={{ fontSize: 12 }}>
                Your pantry covers all items in Week {weekNumber}! Nothing needed right now.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 420, overflowY: 'auto' }}>
                {Object.entries(shoppingByStore).map(([store, items]) => (
                  <div key={store} style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                    <div className="somatic-mono" style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-sage)' }}>
                      {store} ({items.length})
                    </div>
                    {items.map((it) => (
                      <div
                        key={it.food_id}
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
                          <div style={{ fontWeight: 600 }}>{it.name}</div>
                          <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                            Need {it.deficit_grams}g ({it.packs_to_buy} pack) · Have {it.stock_grams}g
                          </div>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                          <span className="somatic-mono" style={{ fontWeight: 600 }}>~€{it.est_cost_eur.toFixed(2)}</span>
                          <button
                            type="button"
                            onClick={() =>
                              onRestockPantry([{ food_id: it.food_id, grams: it.deficit_grams, store: it.store }], 'add')
                            }
                            className="somatic-chip"
                            style={{ fontSize: 10, minHeight: 36, padding: '2px 7px', color: 'var(--s-sage)', borderColor: 'var(--s-sage)' }}
                          >
                            Bought
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Live Pantry Stock + Add Bought Groceries */}
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <PantryBoxIcon size={17} />
                <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                  Live Pantry Stock
                </h3>
              </div>
              <div style={{ display: 'flex', gap: 4 }}>
                <button
                  type="button"
                  onClick={() => setPantryFilter('all')}
                  className={`somatic-chip ${pantryFilter === 'all' ? 'somatic-chip-active' : ''}`}
                  style={{ fontSize: 10, minHeight: 36, padding: '2px 8px' }}
                >
                  All
                </button>
                <button
                  type="button"
                  onClick={() => setPantryFilter('needed')}
                  className={`somatic-chip ${pantryFilter === 'needed' ? 'somatic-chip-active' : ''}`}
                  style={{ fontSize: 10, minHeight: 36, padding: '2px 8px' }}
                >
                  In Plan
                </button>
              </div>
            </div>

            {/* Quick Add Bought Item (Zoom-safe 2-col layout) */}
            <div style={{ padding: 10, borderRadius: 12, border: '1px solid var(--s-border)', background: 'var(--s-bg)', display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ fontSize: 11, fontWeight: 600 }}>Quick Add Bought Grocery</div>
              <input
                type="text"
                placeholder="Product name (e.g. Chicken Breast)"
                value={newItemName}
                onChange={(e) => setNewItemName(e.target.value)}
                className="somatic-input"
              />
              <div className="somatic-grid-2">
                <input
                  type="number"
                  inputMode="numeric"
                  placeholder="Grams"
                  value={newItemGrams}
                  onChange={(e) => setNewItemGrams(e.target.value)}
                  className="somatic-input somatic-mono"
                />
                <input
                  type="number"
                  inputMode="decimal"
                  step="0.1"
                  placeholder="Price (€)"
                  value={newItemPrice}
                  onChange={(e) => setNewItemPrice(e.target.value)}
                  className="somatic-input somatic-mono"
                />
              </div>
              <div className="somatic-grid-2">
                <select value={newItemStore} onChange={(e) => setNewItemStore(e.target.value)} className="somatic-select">
                  <option value="Mercadona">Mercadona</option>
                  <option value="Lidl">Lidl</option>
                  <option value="Rossmann">Rossmann</option>
                  <option value="Carrefour">Carrefour</option>
                </select>
                <button
                  type="button"
                  disabled={!newItemName.trim() || busyId === 'custom_restock'}
                  onClick={handleAddCustomRestock}
                  className="somatic-btn-primary"
                >
                  + Restock
                </button>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 340, overflowY: 'auto' }}>
              {filteredPantry.map((p) => (
                <div
                  key={p.food_id}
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
                    <div style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{p.name}</div>
                    <div className="somatic-mono" style={{ fontSize: 10, color: p.stock_grams < p.weekly_need_grams ? 'var(--s-amber)' : 'var(--s-muted)' }}>
                      Stock: <strong>{p.stock_grams}g</strong> · Wk need: {p.weekly_need_grams}g · {p.default_store}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexShrink: 0 }}>
                    <button
                      type="button"
                      onClick={() =>
                        onRestockPantry([{ food_id: p.food_id, grams: Math.max(0, p.stock_grams - 100) }], 'set')
                      }
                      aria-label={`Decrease ${p.name}`}
                      className="somatic-chip"
                      style={{ minHeight: 36, padding: '2px 6px', color: 'var(--s-ink)' }}
                    >
                      <MinusIcon size={11} />
                    </button>
                    <button
                      type="button"
                      onClick={() => onRestockPantry([{ food_id: p.food_id, grams: p.default_pack_grams }], 'add')}
                      aria-label={`Add pack of ${p.name}`}
                      className="somatic-chip"
                      style={{ minHeight: 36, padding: '2px 7px', color: 'var(--s-sage)', borderColor: 'var(--s-sage)', fontSize: 10 }}
                    >
                      <PlusIcon size={11} />
                      Pack
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* SUBVIEW 4: INGREDIENTS, SUGARS, SODIUM & NOVA ADDITIVES AUDIT */}
      {subTab === 'audit' && (
        <div className="somatic-two-col" style={{ display: 'grid', gap: 14 }}>
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <FlaskAuditIcon size={17} />
              <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
                NOVA Processing &amp; Additives Audit
              </h3>
            </div>

            {/* NOVA Share Bars */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {(['1', '2', '3', '4'] as const).map((grp) => {
                const pct = plan.audit.nova_kcal_pct[grp] ?? 0
                const meta = NOVA_LABELS[grp]
                return (
                  <div key={grp} style={{ fontSize: 11 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
                      <span>{meta.label}</span>
                      <span className="somatic-mono" style={{ fontWeight: 600 }}>{pct}%</span>
                    </div>
                    <div style={{ height: 6, borderRadius: 99, background: 'var(--s-bg)', overflow: 'hidden', border: '1px solid var(--s-border)' }}>
                      <div style={{ width: `${pct}%`, height: '100%', background: meta.color }} />
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Detected E-Numbers / Additives Today */}
            <div>
              <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                Additives / Chemicals Consumed Today ({plan.audit.additives_tally.length})
              </div>
              {plan.audit.additives_tally.length === 0 ? (
                <div className="somatic-banner-sage" style={{ fontSize: 11 }}>
                  Zero synthetic preservatives, emulsifiers, or artificial sweeteners logged today.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {plan.audit.additives_tally.map((a) => (
                    <div
                      key={a.code}
                      style={{
                        padding: '7px 10px',
                        borderRadius: 10,
                        border: `1px solid ${a.risk === 'moderate' ? 'rgba(196, 108, 39, 0.45)' : 'var(--s-border)'}`,
                        background: 'var(--s-bg)',
                        fontSize: 11,
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <strong>{a.code} · {a.name}</strong>
                        <span className="somatic-mono" style={{ fontSize: 10, color: a.risk === 'moderate' ? 'var(--s-amber)' : 'var(--s-muted)' }}>
                          {a.risk} · {a.count}×
                        </span>
                      </div>
                      {a.sources && a.sources.length > 0 && (
                        <div style={{ fontSize: 10, color: 'var(--s-muted)', marginTop: 2 }}>
                          From: {a.sources.join(', ')}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Per-Food Ingredient, Sugar & Sodium Breakdown */}
          <div className="somatic-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h3 className="somatic-serif" style={{ fontSize: 17, fontWeight: 600, margin: 0 }}>
              Per-Food Ingredients &amp; Sugar Breakdown
            </h3>
            {plan.audit.food_entries_audit.length === 0 ? (
              <p style={{ fontSize: 12, color: 'var(--s-muted)', margin: 0 }}>
                Log any food or planned meal to inspect exact ingredients, natural vs. added sugar, sodium, and NOVA score.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 440, overflowY: 'auto' }}>
                {plan.audit.food_entries_audit.map((item, idx) => (
                  <div
                    key={`${item.food_name}-${idx}`}
                    style={{
                      padding: 10,
                      borderRadius: 12,
                      border: '1px solid var(--s-border)',
                      background: 'var(--s-bg)',
                      fontSize: 11,
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 4,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                      <strong>{item.grams}g {item.food_name}</strong>
                      <span
                        className="somatic-pill somatic-mono"
                        style={{
                          fontSize: 9,
                          padding: '2px 7px',
                          borderColor: NOVA_LABELS[String(item.nova_group)]?.color,
                          color: NOVA_LABELS[String(item.nova_group)]?.color,
                        }}
                      >
                        NOVA {item.nova_group}
                      </span>
                    </div>
                    <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                      {item.kcal} kcal · Sugar {item.sugar_g}g (Added {item.added_sugar_g}g) · Na {item.sodium_mg}mg
                    </div>
                    {item.natural_sugar_note && (
                      <div style={{ fontSize: 10, color: 'var(--s-sage)' }}>{item.natural_sugar_note}</div>
                    )}
                    <div style={{ fontSize: 10, color: 'var(--s-muted)', lineHeight: 1.4 }}>
                      <strong>Ingredients:</strong> {item.ingredients_text}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
