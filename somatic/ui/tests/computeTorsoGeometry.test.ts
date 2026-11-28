import test from 'node:test'
import assert from 'node:assert/strict'
import { computeTorsoGeometry } from '../src/types'

test('computeTorsoGeometry baseline at 101 cm waist', () => {
  const g = computeTorsoGeometry(101)
  assert.equal(g.progress, 0)
  assert.equal(g.waistWidthCm, 34.94)
  assert.equal(g.waistDepthCm, 29.23)
  assert.equal(g.chestWidthCm, 37.95)
  assert.equal(g.hipWidthCm, 36.25)
})

test('computeTorsoGeometry goal waist at 88 cm', () => {
  const g = computeTorsoGeometry(88)
  assert.equal(g.progress, 1)
  assert.equal(g.waistWidthCm, 31.59)
  assert.equal(g.waistDepthCm, 24.19)
  assert.equal(g.chestWidthCm, 37.95)
  assert.equal(g.hipWidthCm, 36.25)
})

test('computeTorsoGeometry midpoint 94.5 cm preserves Ramanujan perimeter and monotonicity', () => {
  const start = computeTorsoGeometry(101)
  const mid = computeTorsoGeometry(94.5)
  const goal = computeTorsoGeometry(88)

  assert.equal(mid.progress, 0.5)
  assert.ok(mid.waistWidthCm < start.waistWidthCm && mid.waistWidthCm > goal.waistWidthCm)
  assert.ok(mid.waistDepthCm < start.waistDepthCm && mid.waistDepthCm > goal.waistDepthCm)

  const a = mid.waistWidthCm / 2
  const b = mid.waistDepthCm / 2
  const approxPerimeter = Math.PI * (3 * (a + b) - Math.sqrt((3 * a + b) * (a + 3 * b)))
  assert.ok(Math.abs(approxPerimeter - 94.5) < 0.15)
})

test('computeTorsoGeometry clamps progress for out-of-band waist values and scales custom chest/hip', () => {
  const highWaist = computeTorsoGeometry(120, 114, 100)
  assert.equal(highWaist.progress, 0)
  assert.equal(highWaist.chestWidthCm, 39.33)
  assert.equal(highWaist.hipWidthCm, 34.2)

  const lowWaist = computeTorsoGeometry(75)
  assert.equal(lowWaist.progress, 1)
  assert.ok(lowWaist.waistWidthCm < computeTorsoGeometry(88).waistWidthCm)
})
