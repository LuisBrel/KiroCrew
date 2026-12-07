import React, { act } from 'react'
import HomaCalculator from '../src/components/HomaCalculator'
import HydrationHeatmap from '../src/components/HydrationHeatmap'
import { ChemicalExposure, MicronutrientInspector } from '../src/components/SignalsNutrition'
import SignalsView from '../src/components/SignalsView'
import type { HistoryDaySummary } from '../src/types'
import { button, changeValue, createDom, input, makeState } from './domHarness'

let dom: ReturnType<typeof createDom>
beforeEach(() => { dom = createDom() })
afterEach(() => { dom.close(); jest.useRealTimers() })

test('reading habit reflects its state and toggles on and off', async () => {
  const onToggleHabit = jest.fn().mockResolvedValue(undefined)
  const state = makeState()
  const props = { historyDays: [], onSelectDate: jest.fn(), onToggleHabit, onLogMeasurement: jest.fn(), onLogLab: jest.fn() }
  dom.render(<SignalsView state={state} {...props} />)
  expect(button(dom.container, /20 Pages Reading/).getAttribute('aria-pressed')).toBe('false')
  await act(async () => button(dom.container, /20 Pages Reading/).click())
  expect(onToggleHabit).toHaveBeenLastCalledWith({ reading_20_pages: true })
  const habit = { date: state.today, day_mode: 'standard', sleep_hours: 7.5, steps_count: 0,
    tva_vacuums_done: 0, etre_168_adhered: 0, caffeine_before_1400: 1,
    kitchen_closed_1930: 0, screens_off_2130: 0, epa_dha_2000mg: 0, reading_20_pages: 1 }
  dom.render(<SignalsView state={{ ...state, habits_14d: [habit] }} {...props} />)
  expect(button(dom.container, /20 Pages Reading/).getAttribute('aria-pressed')).toBe('true')
  await act(async () => button(dom.container, /20 Pages Reading/).click())
  expect(onToggleHabit).toHaveBeenLastCalledWith({ reading_20_pages: false })
})

test('standalone HOMA-IR defaults to mmol/L and clears an incomplete result', () => {
  dom.render(<HomaCalculator />)
  const glucose = input(dom.container, 'Fasting glucose (mmol/L)')
  const insulin = input(dom.container, 'Fasting insulin (µIU/mL)')
  expect(dom.container.textContent).toContain('HOMA-IR: —')
  changeValue(glucose, '5.4')
  changeValue(insulin, '10')
  expect(dom.container.textContent).toContain('HOMA-IR: 2.40')
  changeValue(glucose, '')
  expect(dom.container.textContent).toContain('HOMA-IR: —')
})

test('Signals sends converted glucose, insulin and HOMA with the selected lab phase', async () => {
  const onLogLab = jest.fn().mockResolvedValue(undefined)
  const state = makeState()
  const props = {
    historyDays: [], onSelectDate: jest.fn(), onToggleHabit: jest.fn(), onLogMeasurement: jest.fn(), onLogLab,
  }
  dom.render(<SignalsView state={state} {...props} />)
  changeValue(input(dom.container, 'Fasting glucose (mmol/L)'), '5.5')
  changeValue(input(dom.container, 'Fasting insulin (µIU/mL)'), '10')
  const unit = [...dom.container.querySelectorAll('select')].find((el) => el.options[0]?.value === 'mmol/L')!
  changeValue(unit, 'mg/dL')
  expect(Number(input(dom.container, 'Fasting glucose (mg/dL)').value)).toBeCloseTo(99.1001)
  expect(dom.container.textContent).toContain('HOMA-IR: 2.45')
  const phase = [...dom.container.querySelectorAll('select')].find((el) => el.options[0]?.value === 'baseline')!
  changeValue(phase, 'week_24')
  const alt = input(dom.container, 'ALT (U/L)')
  changeValue(alt, '-7')
  await act(async () => button(dom.container, /^Save Lab Snapshot/).click())
  expect(onLogLab).not.toHaveBeenCalled()
  changeValue(alt, '28')
  await act(async () => button(dom.container, /^Save Lab Snapshot/).click())
  const payload = onLogLab.mock.calls[0][0]
  expect(payload).toEqual({
    phase: 'week_24', fasting_glucose_mg_dl: 5.5 * 18.0182, fasting_insulin_uiu_ml: 10,
    homa_ir: 2.45, alt_u_l: 28, fasting_triglycerides_mg_dl: null, hba1c_pct: null,
  })
  dom.render(<SignalsView state={{ ...state, labs: [{ id: 'lab_1', date: state.today, ...payload }] }} {...props} />)
  expect(dom.container.textContent).toContain('Latest (week_24)')
  expect(dom.container.textContent).toContain('HOMA-IR 2.45')
})

test('Signals refreshes measurements by ID and reflects the short-sleep magnesium target', () => {
  const state = makeState()
  const props = {
    historyDays: [], onSelectDate: jest.fn(), onToggleHabit: jest.fn(), onLogMeasurement: jest.fn(), onLogLab: jest.fn(),
  }
  dom.render(<SignalsView state={state} {...props} />)
  expect(dom.container.textContent).toContain('0 / 420 mg')
  changeValue(input(dom.container, 'Weight (kg)'), '73.5')
  dom.render(<SignalsView {...props} state={{
    ...state,
    diagnostics: { ...state.diagnostics, short_sleep_defense_active: true },
    measurements: [{ id: 'new', date: state.today, weight_kg: 99.7, waist_cm: 97, peritoneal_tension_score: 3, whtr: 0.5, is_fasted: 1 }],
  }} />)
  expect(input(dom.container, 'Weight (kg)').value).toBe('99.7')
  expect(input(dom.container, 'L4-L5 Waist (cm)').value).toBe('97')
  expect(input(dom.container, 'Tension (1-5)').value).toBe('3')
  expect(dom.container.textContent).toContain('0 / 483 mg')
})

test('hydration heatmap buckets intake around the 3.75 L target and accepts keyboard and pointer', () => {
  const selectDate = jest.fn()
  const intake = [0, 1, 1499, 1500, 2499, 2500, 3499, 3500, 3750]
  const days = intake.map((water_ml, index) => ({ date: `2026-11-${10 + index}`, water_ml })) as HistoryDaySummary[]
  dom.render(<HydrationHeatmap days={[...days].reverse()} onSelectDate={selectDate} />)
  const cells = [...dom.container.querySelectorAll<SVGRectElement>('rect[role="button"]')]
  expect(cells.map((el) => el.dataset.date)).toEqual(days.map((day) => day.date))
  expect(cells.map((el) => el.getAttribute('fill'))).toEqual([
    '#e9eee8', '#c7ddce', '#c7ddce', '#91bea5', '#91bea5', '#599679', '#599679', '#306a50', '#306a50',
  ])
  expect(cells[8].getAttribute('aria-label')).toBe('2026-11-18: 3750 ml')
  act(() => cells[0].dispatchEvent(new MouseEvent('click', { bubbles: true })))
  act(() => cells[8].dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })))
  expect(selectDate.mock.calls).toEqual([['2026-11-10'], ['2026-11-18']])
  dom.render(<HydrationHeatmap days={[]} onSelectDate={selectDate} />)
  expect(dom.container.textContent).toContain('No daily hydration data yet.')
})

test('SignalsView renders Top Multi-Gap, Food Frequency & Diversity, and Chemical/NOVA Exposure', () => {
  const state = makeState()
  dom.render(
    <SignalsView
      state={state}
      historyDays={[]}
      onSelectDate={jest.fn()}
      onToggleHabit={jest.fn().mockResolvedValue(undefined)}
      onLogMeasurement={jest.fn().mockResolvedValue(undefined)}
      onLogLab={jest.fn().mockResolvedValue(undefined)}
    />,
  )
  expect(dom.container.textContent).toContain('Top Multi-Gap')
  expect(dom.container.textContent).toContain('Food Frequency & Diversity')
  expect(dom.container.textContent).toContain('Chemical, Additive & NOVA Exposure')
})

test('low micronutrients flag past Madrid dates before noon and round the displayed amount', () => {
  jest.useFakeTimers().setSystemTime(new Date('2026-11-29T08:00:00Z'))
  const state = makeState('2026-11-28')
  state.diagnostics.micronutrients_today = { magnesium_mg: 101.233333333 }
  const magnesiumTile = () => button(dom.container, /^Magnesium/)
  dom.render(<MicronutrientInspector state={state} />)
  expect(magnesiumTile().dataset.low).toBe('true')
  expect(magnesiumTile().textContent).toContain('101.2 / 420 mg')
  dom.render(<MicronutrientInspector state={{ ...state, today: '2026-11-29' }} />)
  expect(magnesiumTile().dataset.low).toBe('false')
  jest.setSystemTime(new Date('2026-11-29T11:00:00Z'))
  dom.render(<MicronutrientInspector state={{ ...state, today: '2026-11-29' }} />)
  expect(magnesiumTile().dataset.low).toBe('true')
})

test('chemical exposure places mixed-case categories and renders only nonzero NOVA segments', () => {
  const state = makeState()
  state.exposure = {
    food_frequency: { diversity_7d: 0, diversity_30d: 0, top_foods: [] },
    chemical_exposure: {
      nova_7d_kcal_pct: { nova_1: 0, nova_2: 0, nova_3: 80, nova_4: 0 },
      unclassified_7d_kcal_pct: 20, additive_free_days_7d: 0, additive_free_streak: 0, logged_days_7d: 1,
      additives: [{ code: 'E322', name: 'Soy lecithin', category: 'Emulsifier', count_7d: 1, count_30d: 1, source_foods: ['Chocolate'] }],
    },
  }
  dom.render(<ChemicalExposure state={state} />)
  expect([...dom.container.querySelectorAll<HTMLElement>('.somatic-nova-bar span')].map((segment) => segment.dataset.nova)).toEqual(['3', '0'])
  expect(dom.container.textContent).toContain('Emulsifiers / Gums · 1')
})

test('Signals uses profile baselines, rounds lab changes, and encodes photo filenames', () => {
  const state = makeState()
  state.profile.baseline_weight_kg = 92.3
  state.profile.baseline_waist_cm = 97.5
  const emptyLab = { fasting_glucose_mg_dl: null, fasting_insulin_uiu_ml: null, homa_ir: null, hba1c_pct: null }
  state.labs = [
    { ...emptyLab, id: 'baseline', date: '2026-11-27', phase: 'baseline', alt_u_l: 10.1, fasting_triglycerides_mg_dl: 91.3 },
    { ...emptyLab, id: 'later', date: '2026-11-29', phase: 'week_12', alt_u_l: 10.3, fasting_triglycerides_mg_dl: 91.1 },
  ]
  state.pending_labels = [{
    id: 'test-label', food_name: 'Label', filename: 'a b#?.jpg',
    date: state.today, status: 'pending_review', created_at: state.today,
  }]
  dom.render(<SignalsView state={state} historyDays={[]} onSelectDate={jest.fn()}
    onToggleHabit={jest.fn()} onLogMeasurement={jest.fn()} onLogLab={jest.fn()} />)
  expect(dom.container.textContent).toContain('ΔStart 0.0 kg')
  expect(dom.container.textContent).toContain('Waist 0.0 cm')
  expect(dom.container.textContent).toContain('Waist (97.5 cm)')
  expect(dom.container.textContent).toContain('Weight (92.3 kg)')
  expect(dom.container.textContent).toContain('ALT 10.3 (+0.2)')
  expect(dom.container.textContent).toContain('TG 91.1 (-0.2)')
  expect(dom.container.querySelector('img[alt="Label"]')?.getAttribute('src')).toBe('/apps/somatic/api/uploads/a%20b%23%3F.jpg')
})
