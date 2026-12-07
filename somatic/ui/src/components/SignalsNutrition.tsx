import React, { useMemo, useState } from 'react'
import { buildFoodDatabase, NutrientProfile } from '../nutritionDb'
import { NutrientCoverage, NutrientSource, SomaticState } from '../types'
import { getFoodIcon } from './SomaticIcons'

const CLUSTERS = [
  { id: 'all', label: 'Top Multi-Gap' }, { id: 'brain', label: 'Brain' },
  { id: 'electrolytes', label: 'Electrolytes' }, { id: 'muscle', label: 'Muscle' },
  { id: 'hepatic', label: 'Hepatic' },
] as const

type Cluster = typeof CLUSTERS[number]['id']

const madridDateTime = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', hourCycle: 'h23',
})

const TILES: Array<{ key: keyof NutrientProfile; label: string; target: number; unit: string }> = [
  { key: 'epa_dha_mg', label: 'EPA/DHA', target: 2000, unit: 'mg' },
  { key: 'choline_mg', label: 'Choline', target: 550, unit: 'mg' },
  { key: 'magnesium_mg', label: 'Magnesium', target: 420, unit: 'mg' },
  { key: 'folate_mcg', label: 'Folate B9', target: 400, unit: 'µg' },
  { key: 'vitamin_b12_mcg', label: 'Vitamin B12', target: 2.4, unit: 'µg' },
  { key: 'potassium_mg', label: 'Potassium', target: 3500, unit: 'mg' },
  { key: 'calcium_mg', label: 'Calcium', target: 1000, unit: 'mg' },
  { key: 'iron_mg', label: 'Iron', target: 11, unit: 'mg' },
  { key: 'zinc_mg', label: 'Zinc', target: 11, unit: 'mg' },
  { key: 'vitamin_c_mg', label: 'Vitamin C', target: 90, unit: 'mg' },
  { key: 'vitamin_d_mcg', label: 'Vitamin D', target: 15, unit: 'µg' },
  { key: 'selenium_mcg', label: 'Selenium', target: 55, unit: 'µg' },
]

function formatGrams(grams: number) {
  return grams >= 1000 ? `${(grams / 1000).toFixed(2)} kg` : `${grams.toLocaleString()} g`
}

function sourceScore(source: NutrientSource, food: NutrientProfile | undefined, gaps: NutrientCoverage[]) {
  const benefits = gaps.flatMap((gap) => {
    if (!(gap.target > 0)) return []
    const alt = gap.alternatives?.find((item) => item.food_id === source.food_id)
    const density = food?.[gap.key as keyof NutrientProfile]
    const pct = alt?.pct_target != null && alt.grams > 0
      ? Math.round(alt.pct_target * source.grams / alt.grams)
      : Math.round((density ?? 0) * source.grams / gap.target)
    return pct >= 5 ? [{ key: gap.key, label: gap.label, pct, closed: Math.min(pct, Math.max(0, 100 - gap.pct)) }] : []
  }).sort((a, b) => b.closed - a.closed)
  const euros = Number(source.spain_price_eur?.match(/[0-9]+(?:[.,][0-9]+)?/)?.[0].replace(',', '.')) || 3
  const time = source.prep_time?.match(/(\d+)\s*(s|m)/i)
  const minutes = time ? Number(time[1]) / (time[2].toLowerCase() === 's' ? 60 : 1) : 1
  const coverage = benefits.reduce((total, item) => total + item.closed, 0)
  return { benefits, score: coverage * Math.sqrt(benefits.length) / Math.sqrt(euros * (minutes + 2)) }
}

export function MicronutrientInspector({ state, onWeigh }: {
  state: SomaticState
  onWeigh?: (foodId: string, grams?: number) => void
}) {
  const [cluster, setCluster] = useState<Cluster>('all')
  const [nutrient, setNutrient] = useState<string | null>(null)
  const foods = useMemo(() => buildFoodDatabase(state.custom_foods), [state.custom_foods])
  const gaps = state.diagnostics.nutrient_gaps ?? []
  const coverage = state.diagnostics.nutrient_coverage ?? gaps
  const selected = coverage.find((item) => item.key === nutrient)
  const relevant = cluster === 'all' ? gaps : gaps.filter((gap) => gap.cluster === cluster)
  const { year, month, day, hour } = Object.fromEntries(madridDateTime.formatToParts(new Date()).map(({ type, value }) => [type, value]))
  const todayMadrid = `${year}-${month}-${day}`
  const candidates = new Map<string, NutrientSource>()
  for (const gap of relevant) {
    for (const source of gap.alternatives ?? []) {
      if (cluster === 'all' && foods.find((entry) => entry.id === source.food_id)?.category === 'supplements') continue
      const candidateKey = `${source.food_id}:${source.grams}`
      candidates.set(candidateKey, source)
    }
  }
  const ranked = [...candidates.values()].map((source) => ({
    source, ...sourceScore(source, foods.find((entry) => entry.id === source.food_id), relevant),
  })).sort((a, b) => b.score - a.score)
  const uniqueRanked = [...new Map(ranked.slice().reverse().map((item) => [item.source.food_id, item])).values()]
    .sort((a, b) => b.score - a.score)
  const sources = nutrient ? (selected?.alternatives ?? []).slice(0, 5).map((source) => ({ source, benefits: [] }))
    : uniqueRanked.slice(0, 6)
  const selectedLabel = selected?.label ?? TILES.find((item) => item.key === nutrient)?.label

  return (
    <section className="somatic-card somatic-signals-section" aria-label="Micronutrients and Spain sources">
      <h2 className="somatic-serif">Daily Micronutrients</h2>
      <div className="somatic-nutrient-matrix">
        {TILES.map((tile) => {
          const current = coverage.find((item) => item.key === tile.key)
          const value = current?.value ?? state.diagnostics.micronutrients_today?.[tile.key] ?? 0
          const target = current?.target ?? (tile.key === 'magnesium_mg' && state.diagnostics.short_sleep_defense_active ? 483 : tile.target)
          const pct = Math.max(0, Math.min(100, Math.round(value / target * 100)))
          return (
            <button key={tile.key} type="button" className="somatic-nutrient-tile" data-low={pct < 50 && (state.today < todayMadrid || Number(hour) >= 12)}
              aria-pressed={nutrient === tile.key} onClick={() => setNutrient(nutrient === tile.key ? null : tile.key)}>
              <strong>{tile.label}</strong>
              <span className="somatic-nutrient-value">{pct}%</span>
              <span className="somatic-meter" aria-hidden="true"><span style={{ width: `${pct}%` }} /></span>
              <small>{Number(value.toFixed(1))} / {target} {tile.unit}</small>
            </button>
          )
        })}
      </div>
      <div className="somatic-sources-inspector" aria-label="Spain Sources">
        <h3 className="somatic-serif">Spain Sources{selectedLabel ? ` · ${selectedLabel}` : ''}</h3>
        <div className="somatic-source-filters" aria-label="Spain source clusters">
          {CLUSTERS.map((option) => (
            <button key={option.id} type="button" aria-pressed={!nutrient && cluster === option.id}
              className={`somatic-chip ${!nutrient && cluster === option.id ? 'somatic-chip-active' : ''}`}
              onClick={() => { setNutrient(null); setCluster(option.id) }}>{option.label}</button>
          ))}
        </div>
        {sources.length ? (
          <div className="somatic-sources-grid">
            {sources.map(({ source, benefits }) => {
              const entry = foods.find((food) => food.id === source.food_id)
              const Icon = getFoodIcon(entry?.iconKey, entry?.category)
              return (
                <article className="somatic-source-card" key={`${source.food_id}:${source.grams}`}>
                  <span className="somatic-icon-tile"><Icon size={18} /></span>
                  <div className="somatic-source-copy">
                    <strong>{source.label}</strong>
                    <small>{[source.spain_price_eur, source.prep_time].filter(Boolean).join(' · ')}</small>
                    <div className="somatic-source-benefits">
                      {benefits.length
                        ? benefits.slice(0, 4).map((benefit) => <span key={benefit.key}>{benefit.pct}% {benefit.label}</span>)
                        : <span>{source.yield_text}</span>}
                    </div>
                  </div>
                  {onWeigh && <button type="button" className="somatic-log-pill somatic-log-pill-secondary" onClick={() => onWeigh(source.food_id, source.grams)} aria-label={`Weigh ${source.label}`}>Weigh →</button>}
                </article>
              )
            })}
          </div>
        ) : <p className="somatic-signals-empty">{nutrient ? 'No source options are available for this nutrient.' : 'No current gaps in this view.'}</p>}
      </div>
    </section>
  )
}

export function FoodFrequency({ state }: { state: SomaticState }) {
  const [windowDays, setWindowDays] = useState<7 | 30>(7)
  const frequency = state.exposure?.food_frequency
  const foods = useMemo(() => buildFoodDatabase(state.custom_foods), [state.custom_foods])
  const sorted = (frequency?.top_foods ?? []).filter((food) => food[`count_${windowDays}d`] > 0)
    .sort((a, b) => b[`days_${windowDays}d`] - a[`days_${windowDays}d`] ||
      b[`count_${windowDays}d`] - a[`count_${windowDays}d`] || a.name.localeCompare(b.name))
  const first = sorted[0]
  const categoryTotals = new Map<string, number>()
  for (const item of frequency?.top_foods ?? []) {
    categoryTotals.set(item.category, (categoryTotals.get(item.category) ?? 0) + item.total_grams_7d)
  }
  const rotation = (frequency?.top_foods ?? []).find((item) => ['protein', 'carb'].includes(item.category)
    && item.count_7d >= 2 && item.total_grams_7d > 0.7 * (categoryTotals.get(item.category) ?? 0))
  return (
    <section className="somatic-card somatic-signals-section" aria-label="Food Frequency & Diversity">
      <div className="somatic-label-header">
        <h3 className="somatic-serif">Food Frequency &amp; Diversity</h3>
        <div className="somatic-inline-options" aria-label="Food frequency window">
          {([7, 30] as const).map((days) => <button key={days} type="button" aria-pressed={windowDays === days} onClick={() => setWindowDays(days)}>{days}d</button>)}
        </div>
      </div>
      {first && frequency ? (
        <>
          <p className="somatic-signals-empty"><strong>{frequency[`diversity_${windowDays}d`]}</strong> unique foods · {first.name} led on {first[`days_${windowDays}d`]} of {windowDays} days</p>
          <ol className="somatic-frequency-list">
            {sorted.slice(0, 8).map((food) => {
              const entry = foods.find((item) => item.id === food.food_id)
              const Icon = getFoodIcon(entry?.iconKey ?? (food.food_id.startsWith('once_') ? 'label_scan' : undefined), entry?.category ?? food.category)
              const days = food[`days_${windowDays}d`]
              return (
                <li key={food.food_id}>
                  <span className="somatic-icon-tile"><Icon size={17} /></span>
                  <div className="somatic-frequency-copy"><strong>{food.name}</strong><span className="somatic-meter" aria-hidden="true"><span style={{ width: `${days / windowDays * 100}%` }} /></span></div>
                  <span className="somatic-food-density">{days}d · {formatGrams(food[`total_grams_${windowDays}d`])}</span>
                </li>
              )
            })}
          </ol>
          {rotation && <p className="somatic-signals-empty">{rotation.name} accounts for over 70% of logged {rotation.category === 'protein' ? 'protein foods' : 'tubers and grains'} by weight this week.</p>}
        </>
      ) : <p className="somatic-signals-empty">{frequency ? 'No foods logged in this window.' : 'Frequency data unavailable.'}</p>}
    </section>
  )
}

const NOVA_GROUPS = [1, 2, 3, 4] as const
const LEDGER_GROUPS = [
  { label: 'Sweeteners', match: /sweeten/i },
  { label: 'Emulsifiers / Gums', match: /emuls|gum|thicken|stabili/i },
  { label: 'Preservatives / Colors', match: /preserv|colo[u]?r/i },
  { label: 'Other additives', match: /.*/i },
]

export function ChemicalExposure({ state }: { state: SomaticState }) {
  const [selected, setSelected] = useState<string | null>(null)
  const [windowDays, setWindowDays] = useState<7 | 30>(7)
  const chemical = state.exposure?.chemical_exposure
  const ledger = chemical?.additives.filter((item) => item[`count_${windowDays}d`] > 0) ?? []
  const focus = ledger.find((item) => item.code === selected)
  const sourceCounts = focus?.[`sources_${windowDays}d`]
  const sourceText = sourceCounts
    ? Object.entries(sourceCounts).map(([name, count]) => `${name} (×${count})`).join(', ')
    : focus?.source_foods.join(', ')
  const nova = chemical?.nova_7d_kcal_pct
  const activeGroups = nova ? NOVA_GROUPS.filter((group) => nova[`nova_${group}`] > 0) : []
  const unknown = chemical?.unclassified_7d_kcal_pct ?? 0
  return (
    <section className="somatic-card somatic-signals-section" aria-label="Chemical, Additive & NOVA Exposure">
      <h3 className="somatic-serif">Chemical, Additive &amp; NOVA Exposure</h3>
      {chemical && nova ? (
        <>
          <div className="somatic-nova-heading">NOVA · 7d share of logged kcal</div>
          {activeGroups.length > 0 || unknown > 0 ? (
            <>
              <div className="somatic-nova-bar" aria-hidden="true">
                {activeGroups.map((group) => <span key={group} data-nova={group} style={{ flexGrow: nova[`nova_${group}`] }} />)}
                {unknown > 0 && <span data-nova={0} style={{ flexGrow: unknown }} />}
              </div>
              <div className="somatic-nova-legend">
                {NOVA_GROUPS.map((group) => <span key={group}><i data-nova={group} />NOVA {group} · {nova[`nova_${group}`]}%</span>)}
                {unknown > 0 && <span><i data-nova={0} />Unknown · {unknown}%</span>}
              </div>
            </>
          ) : <p className="somatic-signals-empty">No calories logged this week.</p>}
          <div className="somatic-label-header">
            <strong>Additive ledger</strong>
            <div className="somatic-inline-options" aria-label="Additive exposure window">
              {([7, 30] as const).map((days) => <button key={days} type="button" aria-pressed={windowDays === days} onClick={() => {
                setWindowDays(days); setSelected(null)
              }}>{days}d</button>)}
            </div>
          </div>
          {LEDGER_GROUPS.map(({ label, match }, index) => {
            const entries = ledger.filter((item) => {
              const category = item.category ?? 'other'
              return match.test(category) && !LEDGER_GROUPS.slice(0, index).some((group) => group.match.test(category))
            })
            return entries.length > 0 && (
              <div className="somatic-ledger-group" key={label}>
                <small>{label} · {entries.reduce((count, item) => count + item[`count_${windowDays}d`], 0)}</small>
                <div className="somatic-additive-chips">
                  {entries.map((item) => <button key={item.code} type="button" className={`somatic-chip ${selected === item.code ? 'somatic-chip-active' : ''}`}
                    aria-pressed={selected === item.code} onClick={() => setSelected(selected === item.code ? null : item.code)}>{item.code} ×{item[`count_${windowDays}d`]}</button>)}
                </div>
              </div>
            )
          })}
          {focus && <p className="somatic-ledger-source" role="status"><strong>{focus.name}</strong> · {sourceText ? `Sources: ${sourceText}` : 'Source unavailable in the original log.'}</p>}
          {!ledger.length && <p className="somatic-signals-empty">No additives recorded in this window.</p>}
          <p className="somatic-signals-empty"><strong>{chemical.additive_free_days_7d}/{chemical.logged_days_7d}</strong> logged days without recorded additives in the last 7 days · {chemical.additive_free_streak}d streak</p>
        </>
      ) : <p className="somatic-signals-empty">Exposure data unavailable.</p>}
    </section>
  )
}
