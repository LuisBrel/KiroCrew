import React, { act } from 'react'
import PlanView from '../src/components/PlanView'
import SomaticModal from '../src/components/SomaticModal'
import ToastBanner from '../src/components/ToastBanner'
import TrainView from '../src/components/TrainView'
import type { PlanPayload } from '../src/types'
import { button, changeValue, createDom, input, makeState } from './domHarness'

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

test('TrainView supports clearing/editing Weight, Sets, Reps with decimal comma and steppers', async () => {
  const onLogStrength = jest.fn().mockResolvedValue(undefined)
  const state = makeState('2026-11-30') // Monday -> Day 1
  dom.render(
    <TrainView
      state={state}
      onLogWorkout={jest.fn().mockResolvedValue(undefined)}
      onLogStrength={onLogStrength}
      onToggleHabit={jest.fn().mockResolvedValue(undefined)}
      onDeleteWorkout={jest.fn().mockResolvedValue(undefined)}
    />,
  )
  act(() => button(dom.container, /^Strength$/).click())

  const benchCard = dom.container.querySelector('#ex-day_1-bench_press')!
  expect(benchCard).toBeTruthy()
  const weightInput = input(benchCard, 'Weight (kg) · step ±2 kg')
  const setsInput = input(benchCard, 'Sets')
  const repsInput = input(benchCard, 'Reps')

  // Clearing to empty string on Backspace must not snap back
  changeValue(weightInput, '')
  expect(weightInput.value).toBe('')
  changeValue(weightInput, '44,5')
  expect(weightInput.value).toBe('44,5')

  changeValue(setsInput, '')
  expect(setsInput.value).toBe('')
  changeValue(setsInput, '3')

  changeValue(repsInput, '')
  expect(repsInput.value).toBe('')
  changeValue(repsInput, '9')

  // Stepper + increases weight by step (2 kg)
  act(() => button(benchCard, 'Increase Barbell Bench Press weight').click())
  expect(weightInput.value).toBe('46.5')

  await act(async () => button(benchCard, /Log 3×9 @ 46\.5kg/).click())
  expect(onLogStrength).toHaveBeenCalledWith(
    expect.objectContaining({
      exercise_id: 'bench_press',
      sets_completed: 3,
      reps: 9,
      weight_kg: 46.5,
    }),
  )
})

test('TrainView per-set editing updates payload and Add/Remove set works', async () => {
  const onLogStrength = jest.fn().mockResolvedValue(undefined)
  const state = makeState('2026-11-30')
  dom.render(
    <TrainView
      state={state}
      onLogWorkout={jest.fn().mockResolvedValue(undefined)}
      onLogStrength={onLogStrength}
      onToggleHabit={jest.fn().mockResolvedValue(undefined)}
      onDeleteWorkout={jest.fn().mockResolvedValue(undefined)}
    />,
  )
  act(() => button(dom.container, /^Strength$/).click())
  const benchCard = dom.container.querySelector('#ex-day_1-bench_press')!
  act(() => button(benchCard, /^Sets \(4\)/).click())

  const set2Weight = benchCard.querySelector<HTMLInputElement>('input[aria-label="Barbell Bench Press Set 2 weight"]')!
  const set2Reps = benchCard.querySelector<HTMLInputElement>('input[aria-label="Barbell Bench Press Set 2 reps"]')!
  changeValue(set2Weight, '48')
  changeValue(set2Reps, '7')
  act(() => button(benchCard, 'Remove set 4').click())

  await act(async () => button(benchCard, /Log 3 sets \(8\/7\/8\) @ 48kg/).click())
  expect(onLogStrength).toHaveBeenCalledWith(
    expect.objectContaining({
      exercise_id: 'bench_press',
      sets_completed: 3,
      weight_kg: 48,
      set_details: expect.arrayContaining([
        expect.objectContaining({ set: 2, weight_kg: 48, reps: 7 }),
      ]),
    }),
  )
})

test('TrainView renders progress bars, recorded vs unrecorded state, Edit and Remove', async () => {
  const onLogStrength = jest.fn().mockResolvedValue(undefined)
  const onDeleteWorkout = jest.fn().mockResolvedValue(undefined)
  const state = makeState('2026-11-30')
  state.strength_progress = {
    last_by_exercise: {
      bench_press: {
        id: 'str_today_1',
        date: '2026-11-30',
        workout_day: 'day_1',
        exercise_id: 'bench_press',
        exercise_name: 'Barbell Bench Press',
        sets_completed: 4,
        reps: 9,
        weight_kg: 44,
        rpe: 8,
        set_details: [{ set: 1, weight_kg: 44, reps: 9, done: true }],
      },
    },
    prev_by_exercise: {
      bench_press: {
        id: 'str_prev_1',
        date: '2026-11-27',
        workout_day: 'day_3',
        exercise_id: 'bench_press',
        exercise_name: 'Barbell Bench Press',
        sets_completed: 4,
        reps: 8,
        weight_kg: 42,
        rpe: 8,
        set_details: [],
      },
    },
    pr_by_exercise: {},
    today_logs: [
      {
        id: 'str_today_1',
        date: '2026-11-30',
        workout_day: 'day_1',
        exercise_id: 'bench_press',
        exercise_name: 'Barbell Bench Press',
        sets_completed: 4,
        reps: 9,
        weight_kg: 44,
        rpe: 8,
        set_details: [
          { set: 1, weight_kg: 44, reps: 9, done: true },
          { set: 2, weight_kg: 44, reps: 9, done: true },
          { set: 3, weight_kg: 44, reps: 9, done: true },
          { set: 4, weight_kg: 44, reps: 9, done: true },
        ],
      },
    ],
    today_logged_ids: ['bench_press'],
    goals: {
      bench_press: { start_kg: 42, home_cap_kg: 50, target_kg: 100, current_kg: 44, pct: 3.4, absolute_pct: 44, home_cap_reached: false },
      db_bicep_curl: { start_kg: 10, target_kg: 25, current_kg: 10, pct: 0, absolute_pct: 40 },
    },
  }

  dom.render(
    <TrainView
      state={state}
      onLogWorkout={jest.fn().mockResolvedValue(undefined)}
      onLogStrength={onLogStrength}
      onToggleHabit={jest.fn().mockResolvedValue(undefined)}
      onDeleteWorkout={onDeleteWorkout}
    />,
  )
  act(() => button(dom.container, /^Strength$/).click())

  const dayBar = dom.container.querySelector('[aria-label="Day 1 · Mon workout progress"]')
  expect(dayBar?.getAttribute('aria-valuenow')).toBe('4')
  expect(dayBar?.getAttribute('aria-valuemax')).toBe('20')

  const benchCard = dom.container.querySelector('#ex-day_1-bench_press')!
  expect(benchCard.textContent).toContain('Complete · 4/4')
  expect(benchCard.textContent).toContain('Recorded today')
  expect(benchCard.textContent).toContain('Prev (27 November 2026)')

  const rowCard = dom.container.querySelector('#ex-day_1-single_arm_db_row')!
  expect(rowCard.textContent).toContain('Not recorded')

  // In-place Edit
  act(() => button(benchCard, 'Edit Barbell Bench Press entry').click())
  expect(benchCard.textContent).toContain('Editing recorded entry')
  await act(async () => button(benchCard, /Save changes/).click())
  expect(onLogStrength).toHaveBeenCalledWith(
    expect.objectContaining({
      entry_id: 'str_today_1',
      exercise_id: 'bench_press',
    }),
  )

  // Two-tap Remove
  act(() => button(benchCard, 'Remove Barbell Bench Press entry').click())
  await act(async () => button(benchCard, 'Confirm').click())
  expect(onDeleteWorkout).toHaveBeenCalledWith('str_today_1')

  // Mobility progress bars
  act(() => button(dom.container, /^Mobility$/).click())
  expect(dom.container.querySelector('[aria-label="Daily mobility routine progress"]')).toBeTruthy()
  expect(dom.container.querySelector('[aria-label="Morning stretch steps progress"]')).toBeTruthy()

  // Cross-day isolation: bench_press logged on day_1 must not mark day_3 complete
  act(() => button(dom.container, /^Strength$/).click())
  act(() => button(dom.container, /Day 3 · Fri/).click())
  const day3Bar = dom.container.querySelector('[aria-label="Day 3 · Fri workout progress"]')
  expect(day3Bar?.getAttribute('aria-valuenow')).toBe('0')
  const day3Bench = dom.container.querySelector('#ex-day_3-bench_press')!
  expect(day3Bench.textContent).toContain('Not recorded')
})

test('TrainView rejects out-of-range sets input without calling onLogStrength', async () => {
  const onLogStrength = jest.fn().mockResolvedValue(undefined)
  const state = makeState('2026-11-30')
  dom.render(
    <TrainView
      state={state}
      onLogWorkout={jest.fn().mockResolvedValue(undefined)}
      onLogStrength={onLogStrength}
      onToggleHabit={jest.fn().mockResolvedValue(undefined)}
      onDeleteWorkout={jest.fn().mockResolvedValue(undefined)}
    />,
  )
  act(() => button(dom.container, /^Strength$/).click())
  const benchCard = dom.container.querySelector('#ex-day_1-bench_press')!
  const setsInput = input(benchCard, 'Sets')
  changeValue(setsInput, '12')
  await act(async () => button(benchCard, /Log /).click())
  expect(onLogStrength).not.toHaveBeenCalled()
  expect(benchCard.textContent).toContain('Enter valid weight')
})

test('ToastBanner renders opaque confirmation with Undo and Dismiss actions', () => {
  const onUndo = jest.fn()
  const onDismiss = jest.fn()
  dom.render(
    <ToastBanner
      notice={{
        id: 1,
        title: 'Recorded Barbell Bench Press',
        detail: '4×9 @ 44 kg · RPE 8 · 30 November 2026',
        tone: 'sage',
        undo: { label: 'Undo', endpoint: 'workout/delete', payload: { id: 'str_1' } },
      }}
      onUndo={onUndo}
      onDismiss={onDismiss}
    />,
  )
  const toast = dom.container.querySelector('[role="status"]')!
  expect(toast.className).toContain('somatic-toast-sage')
  expect(toast.textContent).toContain('Recorded Barbell Bench Press')
  expect(toast.textContent).toContain('4×9 @ 44 kg · RPE 8')
  act(() => button(toast, 'Undo').click())
  expect(onUndo).toHaveBeenCalledWith({ label: 'Undo', endpoint: 'workout/delete', payload: { id: 'str_1' } })
  act(() => button(toast, 'Dismiss notification').click())
  expect(onDismiss).toHaveBeenCalledTimes(1)
})
