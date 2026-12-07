import React, { act } from 'react'
import PlanView from '../src/components/PlanView'
import SomaticModal from '../src/components/SomaticModal'
import TrainView from '../src/components/TrainView'
import type { PlanPayload } from '../src/types'
import { button, createDom, makeState } from './domHarness'

let dom: ReturnType<typeof createDom>
beforeEach(() => { dom = createDom() })
afterEach(() => { dom.close(); jest.restoreAllMocks() })

function makePlan(): PlanPayload {
  return {
    week_number: 1,
    date: '2026-11-29',
    intake_bars: [],
    audit: {
      total_sugar_g: 10,
      added_sugar_g: 0,
      sodium_mg: 1200,
      sfa_g: 8,
      soluble_fiber_g: 14,
      nova_breakdown: { nova_1: 100, nova_2: 0, nova_3: 0, nova_4: 0 },
      additives: [],
      flagged_items: [],
    },
    days: [
      {
        day_of_week: 7,
        day_name: 'Sun',
        meals: [
          {
            id: 42,
            week_number: 1,
            day_of_week: 7,
            meal_slot: 'lunch',
            title: 'Wild Salmon + Quinoa',
            logged: false,
            kcal: 640,
            protein_g: 48,
            carbs_g: 52,
            fat_g: 24,
            sfa_g: 4.1,
            fiber_g: 8,
            soluble_fiber_g: 2.5,
            sugar_g: 2,
            sodium_mg: 310,
            nova_group: 1,
            items: [{ food_id: 'salmon_wild_cooked', name: 'Wild Salmon Fillet (Cooked)', planned_grams: 180, kcal: 328 }],
          },
        ],
      },
    ],
    pantry: [],
    shopping_list: { week_number: 1, total_items: 0, items_count: 0, by_store: {}, items: [] },
    reminders: { available: false, lists: [] },
  }
}

test('SomaticModal keeps scroll lock intact when parent re-renders with a new onClose', () => {
  dom.render(<SomaticModal open title="Timer" onClose={() => {}}><p>Tick 1</p></SomaticModal>)
  expect(document.body.style.overflow).toBe('hidden')
  const secondClose = jest.fn()
  dom.render(<SomaticModal open title="Timer" onClose={secondClose}><p>Tick 2</p></SomaticModal>)
  expect(document.body.style.overflow).toBe('hidden')
  expect(dom.container.textContent).toContain('Tick 2')
  act(() => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })))
  expect(secondClose).toHaveBeenCalledTimes(1)
})

test('TrainView renders strength program and opens Guided Stretch modal', () => {
  const state = makeState()
  dom.render(
    <TrainView
      state={state}
      onLogWorkout={jest.fn().mockResolvedValue(undefined)}
      onLogStrength={jest.fn().mockResolvedValue(undefined)}
      onToggleHabit={jest.fn().mockResolvedValue(undefined)}
      onDeleteWorkout={jest.fn().mockResolvedValue(undefined)}
    />,
  )
  expect(button(dom.container, 'Save activity')).toBeTruthy()
  act(() => button(dom.container, /^Strength$/).click())
  expect(dom.container.textContent).toContain('Day 1')
  act(() => button(dom.container, /^Mobility$/).click())
  act(() => button(dom.container, /Start Guided Stretch/i).click())
  expect(dom.container.querySelector('[role="dialog"]')?.textContent).toContain('Guided')
})

test('PlanView selects Sunday and triggers 1-tap Log & Deduct', async () => {
  const onLogPlannedMeal = jest.fn().mockResolvedValue(undefined)
  dom.render(
    <PlanView
      plan={makePlan()}
      weekNumber={1}
      onChangeWeek={jest.fn()}
      onLogPlannedMeal={onLogPlannedMeal}
      onUpdatePlannedMeal={jest.fn().mockResolvedValue(undefined)}
      onRestockPantry={jest.fn().mockResolvedValue(undefined)}
      onExportReminders={jest.fn().mockResolvedValue({ ok: true })}
    />,
  )
  act(() => button(dom.container, /^Meals$/).click())
  act(() => button(dom.container, /^Sun$/).click())
  expect(dom.container.textContent).toContain('Wild Salmon + Quinoa')
  await act(async () => button(dom.container, /Log meal ·/i).click())
  expect(onLogPlannedMeal).toHaveBeenCalledWith(42)
})
