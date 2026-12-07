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
  assert.deepEqual(cells.map(({ props }) => props['data-date']), ['2026-11-01', '2026-11-03'])
  assert.equal(cells[1].props.x - cells[0].props.x, (Number(cells[0].props.width) + 4) * 2)
})

test('hydration levels distinguish the late bands near the 3750 ml daily target', () => {
  const totals = [0, 1, 1499, 1500, 2499, 2500, 3499, 3500, 3750]
  const days = totals.map((water_ml, index) => ({ date: `2026-11-${10 + index}`, water_ml })) as Parameters<typeof HydrationHeatmap>[0]['days']
  const cells = find(HydrationHeatmap({ days, onSelectDate: () => {} }), 'rect')
  assert.deepEqual(cells.map(({ props }) => props.fill),
    ['#e9eee8', '#c7ddce', '#c7ddce', '#91bea5', '#91bea5', '#599679', '#599679', '#306a50', '#306a50'])
  assert.equal(cells.at(-1)?.props['data-date'], '2026-11-18')
})

test('the calculator lifts canonical lab units and HOMA-IR without changing standalone units', () => {
  reset()
  const captured: unknown[] = []
  const component = () => HomaCalculator({ onChange: (values) => captured.push(values) })
  find(component(), 'input')[0].props.onChange({ target: { value: '5.5' } })
  rerender()
  find(component(), 'input')[1].props.onChange({ target: { value: '10' } })
  assert.deepEqual(captured.at(-1), {
    fasting_glucose_mg_dl: 5.5 * 18.0182,
    fasting_insulin_uiu_ml: 10,
    homa_ir: 2.45,
  })
})
