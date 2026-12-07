import { act, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import type { PlanPayload, SomaticState } from '../src/types'

export function createDom() {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true })
  const container = document.createElement('div')
  document.body.append(container)
  const root = createRoot(container)
  return {
    container,
    render(element: ReactNode) { act(() => root.render(element)) },
    close() { act(() => root.unmount()); container.remove() },
  }
}

export function button(container: ParentNode, label: string | RegExp): HTMLButtonElement {
  const match = [...container.querySelectorAll<HTMLButtonElement>('button')].find((element) => {
    const name = element.getAttribute('aria-label') ?? element.textContent?.trim() ?? ''
    return typeof label === 'string' ? name === label : label.test(name)
  })
  if (!match) throw new Error(`No button matches ${label}`)
  return match
}

export function input(container: ParentNode, label: string): HTMLInputElement {
  const match = [...container.querySelectorAll('label')]
    .find((element) => element.querySelector('span')?.textContent === label)?.querySelector('input')
  if (!match) throw new Error(`No input matches ${label}`)
  return match
}

export function changeValue(control: HTMLInputElement | HTMLSelectElement, value: string) {
  const prototype = control instanceof HTMLInputElement ? HTMLInputElement.prototype : HTMLSelectElement.prototype
  const setter = Object.getOwnPropertyDescriptor(prototype, 'value')?.set
  if (!setter) throw new Error('Input value setter is unavailable')
  act(() => {
    setter.call(control, value)
    control.dispatchEvent(new Event(control instanceof HTMLSelectElement ? 'change' : 'input', { bubbles: true }))
  })
}

export function makeState(today = '2026-11-29'): SomaticState {
  return {
    today,
    profile: {
      id: 'primary', age: 37, height_cm: 192, baseline_weight_kg: 104, target_weight_min_kg: 88,
      target_weight_max_kg: 90, baseline_waist_cm: 101, clinical_waist_threshold_cm: 96, goal_waist_cm: 88,
      bmr_floor_kcal: 2110, eating_window_start: '11:30', eating_window_end: '19:30',
      caffeine_cutoff: '14:00', screen_off_time: '21:30', sleep_target_start: '23:00',
      sleep_target_end: '07:00', diet_start_date: '2026-11-22', protocol_week: 1,
    },
    measurements: [], water_today: [], food_today: [], workouts_14d: [], habits_14d: [], moods_14d: [], labs: [],
    diagnostics: {
      effective_day_mode: 'rest', short_sleep_defense_active: false, short_sleep_7d_count: 0,
      med_survival_active: false, consecutive_depressed_days: 0, weekly_met_min: 0,
      targets: { kcal: 2300, protein_g: 205, carbs_g: 236, fat_g: 70, sfa_cap_g: 15, soluble_fiber_g: 12 },
      insights: [],
    },
  }
}

export function makePlan(date = '2026-11-29', week = 1): PlanPayload {
  return {
    date, week_number: week,
    intake_bars: [
      { key: 'kcal', label: 'Calories', target: 2300, eaten: 0, unit: 'kcal', pct: 0, delta: -2300, bound: 'target', status: 'under' },
      { key: 'carbs_g', label: 'Carbs', target: 236, eaten: 0, unit: 'g', pct: 0, delta: -236, bound: 'target', status: 'under' },
    ],
    audit: { nova_kcal_pct: {}, additives_tally: [], food_entries_audit: [] },
    days: [
      { day_of_week: 1, meals: [{ id: 1, week_number: week, day_of_week: 1, meal_slot: 'lunch', title: 'Monday meal', kcal: 120, protein_g: 10, sfa_g: 1, logged_today: false, items: [] }] },
      {
        day_of_week: 7,
        meals: [{
          id: 7, week_number: week, day_of_week: 7, meal_slot: 'lunch', title: 'Sunday meal',
          kcal: 120, protein_g: 10, sfa_g: 1, logged_today: true,
          items: [{ food_id: 'quinoa_cooked', name: 'Quinoa', planned_grams: 100, stock_grams: 100, in_stock: true }],
        }],
      },
    ],
    pantry: [{ food_id: 'quinoa_cooked', name: 'Quinoa', category: 'carb', default_store: 'Mercadona', stock_grams: 100, weekly_need_grams: 200, default_pack_grams: 250, approx_pack_price_eur: 2, nova_group: 1 }],
    shopping_list: {
      total_est_eur: 2, items_count: 1,
      items: [{ food_id: 'quinoa_cooked', name: 'Quinoa', store: 'Mercadona', category: 'carb', weekly_need_grams: 200, stock_grams: 100, deficit_grams: 100, packs_to_buy: 1, est_cost_eur: 2, reminder_text: 'Buy Quinoa' }],
    },
    reminders: { available: false, lists: [], default_list: 'Family Shopping' },
  }
}
