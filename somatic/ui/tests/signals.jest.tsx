import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import HomaCalculator from '../src/components/HomaCalculator'
import HydrationHeatmap from '../src/components/HydrationHeatmap'
import type { HistoryDaySummary } from '../src/types'

let container: HTMLDivElement
let root: Root

beforeAll(() => {
  ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true
})

beforeEach(() => {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
})

function changeNumber(input: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set
  if (!setter) throw new Error('HTMLInputElement value setter is unavailable')
  act(() => {
    setter.call(input, value)
    input.dispatchEvent(new Event('input', { bubbles: true }))
  })
}

test('HOMA-IR reacts to numeric inputs and clears an incomplete result', () => {
  act(() => root.render(<HomaCalculator />))
  const inputs = container.querySelectorAll<HTMLInputElement>('input[type="number"]')
  expect(inputs).toHaveLength(2)
  expect(container.textContent).toContain('HOMA-IR: —')
  changeNumber(inputs[0], '5.4')
  changeNumber(inputs[1], '10')
  expect(container.textContent).toContain('HOMA-IR: 2.40')
  changeNumber(inputs[0], '')
  expect(container.textContent).toContain('HOMA-IR: —')
})

test('hydration heatmap displays daily intake and responds to pointer and keyboard', () => {
  const selectDate = jest.fn()
  const days = [
    { date: '2026-11-03', water_ml: 2000 },
    { date: '2026-11-01', water_ml: 400 },
  ] as HistoryDaySummary[]
  act(() => root.render(<HydrationHeatmap days={days} onSelectDate={selectDate} />))
  const cells = container.querySelectorAll<SVGRectElement>('rect[role="button"]')
  expect(cells).toHaveLength(2)
  expect(cells[0].getAttribute('aria-label')).toBe('2026-11-01: 400 ml')
  expect(cells[0].getAttribute('fill')).not.toBe(cells[1].getAttribute('fill'))
  expect(cells[1].getAttribute('x')).toBe('60')
  act(() => { cells[0].dispatchEvent(new MouseEvent('click', { bubbles: true })) })
  act(() => { cells[1].dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })) })
  expect(selectDate.mock.calls).toEqual([['2026-11-01'], ['2026-11-03']])
  act(() => root.render(<HydrationHeatmap days={[]} onSelectDate={selectDate} />))
  expect(container.textContent).toContain('No daily hydration data yet.')
})
