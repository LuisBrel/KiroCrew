import assert from 'node:assert/strict'
import test from 'node:test'
import HomaCalculator, { homaIr } from '../src/components/HomaCalculator'
import HydrationHeatmap from '../src/components/HydrationHeatmap'
import { reset, rerender } from './reactStub'

type Element = { type: string; props: Record<string, any> }
function find(element: any, type: string): Element[] {
  if (!element || typeof element !== 'object') return []
  const children = element.props?.children
  return [...(element.type === type ? [element] : []), ...[children].flat(Infinity).flatMap((child) => find(child, type))]
}

test('HOMA-IR inputs update the displayed result and reject incomplete or invalid input', () => {
  reset()
  let tree = HomaCalculator()
  let inputs = find(tree, 'input')
  assert.equal(inputs.length, 2)
  inputs[0].props.onChange({ target: { value: '5.4' } })
  inputs[1].props.onChange({ target: { value: '10' } })
  rerender()
  tree = HomaCalculator()
  assert.deepEqual(find(tree, 'p')[0].props.children, ['HOMA-IR: ', '2.40'])
  assert.equal(homaIr('', '10'), null)
  assert.equal(homaIr('-1', '10'), null)
  assert.equal(homaIr('5', 'Infinity'), null)
})

test('hydration grid renders real daily totals and supports mouse and keyboard selection', () => {
  let selected = ''
  const days = [{ date: '2026-11-02', water_ml: 2000 }, { date: '2026-11-01', water_ml: 400 }] as Parameters<typeof HydrationHeatmap>[0]['days']
  const tree = HydrationHeatmap({ days, onSelectDate: (date) => { selected = date } })
  const cells = find(tree, 'rect')
  assert.equal(cells.length, 2)
  assert.equal(cells[0].props['aria-label'], '2026-11-01: 400 ml')
  assert.notEqual(cells[0].props.fill, cells[1].props.fill)
  cells[0].props.onClick()
  assert.equal(selected, '2026-11-01')
  let prevented = false
  cells[1].props.onKeyDown({ key: 'Enter', preventDefault: () => { prevented = true } })
  assert.equal(selected, '2026-11-02')
  assert.equal(prevented, true)
  assert.equal(find(HydrationHeatmap({ days: [], onSelectDate: () => {} }), 'rect').length, 0)
})


test('hydration grid preserves missing dates and bounds long history', () => {
  const days = [
    { date: '2025-01-01', water_ml: 100 },
    { date: '2026-11-01', water_ml: 400 },
    { date: '2026-11-03', water_ml: 2000 },
  ] as Parameters<typeof HydrationHeatmap>[0]['days']
  const tree = HydrationHeatmap({ days, onSelectDate: () => {} })
  const cells = find(tree, 'rect')
  assert.equal(cells.length, 2)
  assert.equal(cells[0].props.x, 0)
  assert.equal(cells[1].props.x, 60)
  assert.equal(find(tree, 'svg')[0].props.viewBox, '0 0 210 30')
})
