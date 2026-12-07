import assert from 'node:assert/strict'
import fs from 'node:fs'
import test from 'node:test'
import { VENTURES_PATH, ventureViewPath } from '../src/business-views.mjs'

test('ventureViewPath validates subviews and slugs', () => {
  assert.equal(VENTURES_PATH, '/api/apps/venture-control/views/ventures')
  assert.equal(
    ventureViewPath('command', 'ios-apps'),
    '/api/apps/venture-control/views/ventures/command?venture=ios-apps',
  )
  assert.equal(
    ventureViewPath('growth', 'online-presence'),
    '/api/apps/venture-control/views/ventures/growth?venture=online-presence',
  )
  assert.equal(
    ventureViewPath('compute', 'client-services'),
    '/api/apps/venture-control/views/ventures/compute?venture=client-services',
  )
  assert.throws(() => ventureViewPath('bad', 'ios-apps'))
  assert.throws(() => ventureViewPath('command', '../etc'))
})

test('built UI bundle includes Venture Command, Growth, and Compute views', () => {
  const bundle = fs.readFileSync(new URL('../dist/index.mjs', import.meta.url), 'utf8')
  assert.match(bundle, /Venture Command/)
  assert.match(bundle, /Online Presence & Growth/)
  assert.match(bundle, /Compute & Quota Budgets/)
})
