import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { normalizeWebActivity } from '../src/web-activity.mjs'
import {
  WEB_SWITCH_PATH, WEB_SWITCH_ROLES, WEB_SWITCH_SCOPE_NOTE, WEB_SWITCH_SESSION_NOTE, WEB_SWITCH_SOFT_LABEL,
  markWhileOff, normalizeWebSwitch, webOffIntervals, webSwitchAvailability, webSwitchBody, webSwitchFailure,
  webSwitchParse, webSwitchState, webWhileOffSummary,
} from '../src/web-switch.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')
const switchFixture = () => JSON.parse(read('ui/tests/fixtures/web-switch-state.json'))
const logFixture = () => JSON.parse(read('ui/tests/fixtures/sel-web-events.json'))

test('talks only to Venture\'s own owner-only route, for the three research roles', () => {
  assert.equal(WEB_SWITCH_PATH, '/api/apps/venture-control/web-switch')
  assert.deepEqual(WEB_SWITCH_ROLES, ['research-opportunity-lead', 'ux-researcher', 'apple-market-researcher'])
  assert.match(WEB_SWITCH_SCOPE_NOTE, /Owner only/)
  assert.match(WEB_SWITCH_SCOPE_NOTE, /only web_fetch and web_search/)
})

test('says plainly that a running session keeps its tools', () => {
  assert.equal(WEB_SWITCH_SESSION_NOTE, 'A running session keeps its tools until a new session starts.')
  assert.equal(WEB_SWITCH_SOFT_LABEL, 'soft: not enforced')
})

test('reads each role\'s state into a fixed label', () => {
  const state = normalizeWebSwitch(switchFixture())
  assert.equal(state.status, 'ok')
  assert.equal(state.available, false)
  assert.deepEqual(state.roles.map((row) => [row.role, row.web, row.label]), [
    ['research-opportunity-lead', true, 'Web on (as shipped)'],
    ['ux-researcher', false, 'Web off (soft: not enforced)'],
    ['apple-market-researcher', false, 'Web off (enforced: web tools removed)'],
  ])
  assert.equal(state.history.length, 4)
})

test('availability: enforced, or "not available on this KiroCrew" with the soft fallback named', () => {
  const soft = normalizeWebSwitch(switchFixture())
  assert.match(webSwitchAvailability(soft), /not available on this KiroCrew/)
  assert.match(webSwitchAvailability(soft), /soft: not enforced/)
  const enforced = normalizeWebSwitch({ ...switchFixture(), available: true, reason: '' })
  assert.match(webSwitchAvailability(enforced), /^Enforced:/)
  const odd = normalizeWebSwitch({ ...switchFixture(), reason: 'C:\\secret\\path' })
  assert.ok(!webSwitchAvailability(odd).includes('secret'), 'an unknown reason code is never echoed')
  assert.equal(webSwitchAvailability(webSwitchState('loading')), 'Reading the web switch...')
})

for (const bad of [null, undefined, 'x', [], {}, { schema: 'other' }, { ...JSON.parse('{}'), schema: 'venture.web-switch.v1', roles: 'x' }]) {
  test('a malformed switch answer reads as unavailable', () => {
    assert.equal(normalizeWebSwitch(bad).status, 'unavailable')
  })
}

test('a row for another agent, or a non-boolean state, makes the answer unavailable', () => {
  const extra = switchFixture()
  extra.roles.push({ role: 'frontend-engineer', web: true, mechanism: 'shipped', enforced: false, template_web: true, soft_prompt: false })
  assert.equal(normalizeWebSwitch(extra).status, 'unavailable')
  const wrong = switchFixture()
  wrong.roles[0].web = 'true'
  assert.equal(normalizeWebSwitch(wrong).status, 'unavailable')
})

test('the request body is exactly one role and on or off, or all off', () => {
  assert.deepEqual(webSwitchBody('ux-researcher', false), { role: 'ux-researcher', web: false })
  assert.deepEqual(webSwitchBody('apple-market-researcher', true), { role: 'apple-market-researcher', web: true })
  assert.deepEqual(webSwitchBody('all', false), { role: 'all', web: false })
  for (const [role, web] of [['all', true], ['UX-Researcher', false], ['frontend-engineer', false], ['../x', false], ['ux-researcher', 'false']]) {
    assert.throws(() => webSwitchBody(role, web), /web switch/, String(role))
  }
})

test('a failed read or write maps to a fixed state', () => {
  assert.equal(webSwitchFailure({ status: 404 }).status, 'not_available')
  assert.equal(webSwitchFailure(new Error('[app-sdk] App "venture-control" not permitted to access /api/apps/venture-control/web-switch')).status, 'not_available')
  assert.equal(webSwitchFailure({ status: 403 }).status, 'owner_required')
  assert.equal(webSwitchFailure({ status: 409 }).status, 'refused')
  assert.equal(webSwitchFailure({ status: 500, message: 'secret detail' }).status, 'unavailable')
  assert.ok(!webSwitchAvailability(webSwitchFailure({ status: 500, message: 'secret detail' })).includes('secret'))
})

test('a plain-text refusal body reads as null, not as a parse error', () => {
  assert.equal(webSwitchParse('authenticated native owner required'), null)
  assert.equal(webSwitchParse(''), null)
  assert.equal(webSwitchParse(null), null)
  assert.deepEqual(webSwitchParse('{"status":"refused"}'), { status: 'refused' })
})

test('off intervals come from the toggle history, an open one runs to now', () => {
  const intervals = webOffIntervals(switchFixture().history)
  assert.deepEqual(intervals['apple-market-researcher'], [{ from: Date.UTC(2026, 9, 4, 10, 3), to: null, mechanism: 'templates' }])
  assert.deepEqual(intervals['ux-researcher'], [
    { from: Date.UTC(2026, 9, 4, 10, 10), to: Date.UTC(2026, 9, 4, 10, 14, 30), mechanism: 'soft' },
    { from: Date.UTC(2026, 9, 4, 10, 15, 30), to: null, mechanism: 'soft' },
  ])
  assert.deepEqual(intervals['research-opportunity-lead'], [])
  assert.deepEqual(webOffIntervals([{ at: '2026-10-04T10:00:00Z', role: 'ux-researcher', web: 'on', mechanism: 'soft' }])['ux-researcher'], [])
  assert.deepEqual(webOffIntervals('x')['ux-researcher'], [])
})

test('the Web activity view marks every call made while that role was switched off', () => {
  const marked = markWhileOff(normalizeWebActivity(logFixture()), switchFixture().history)
  const byId = Object.fromEntries(marked.rows.map((row) => [row.id, row.whileOff]))
  assert.deepEqual(byId, {
    e15: '', e14: 'called while web was off (soft: not enforced)', e13: '', e12: 'called while web was off (enforced: a session started before the switch)',
    e11: 'called while web was off (soft: not enforced)', e08: '', e07: '', e06: '',
    e04: 'called while web was off (enforced: a session started before the switch)', e01: '',
  })
  assert.equal(marked.counts.whileOff, 4)
  assert.equal(webWhileOffSummary(marked), '4 of these calls were made while that role\'s web was switched off.')
  assert.equal(webWhileOffSummary(markWhileOff(normalizeWebActivity(logFixture()), [])), '')
})

test('marking leaves an unread or empty log as it was', () => {
  for (const status of ['unavailable', 'empty', 'loading']) {
    const state = { status, scanned: 0, rows: [], counts: { total: 0 } }
    const marked = markWhileOff(state, switchFixture().history)
    assert.equal(marked.status, status)
    assert.equal(marked.counts.whileOff, 0)
  }
})

test('the built bundle carries the module and the switch (no esbuild drift)', () => {
  const dist = read('ui/dist/index.mjs')
  const module = read('ui/src/web-switch.mjs')
  assert.ok(dist.includes('// src/web-switch.mjs\n'), 'module block')
  for (const [, name] of module.matchAll(/^(?:export )?function (\w+)\(/gm)) assert.ok(dist.includes(`function ${name}(`), name)
  for (const text of [WEB_SWITCH_PATH, WEB_SWITCH_SESSION_NOTE, WEB_SWITCH_SCOPE_NOTE, 'Turn all web off', 'Web off (enforced: web tools removed)',
    'called while web was off (enforced: a session started before the switch)']) assert.ok(dist.includes(text), text)
  for (const marker of ['api.get(WEB_SWITCH_PATH)', 'setWebSwitch(normalizeWebSwitch(value))', 'setWebSwitch(webSwitchFailure(error))',
    'markWhileOff(webActivity, webSwitch.history)', 'children: WEB_SWITCH_SESSION_NOTE', 'children: WEB_SWITCH_SCOPE_NOTE',
    'body: JSON.stringify(webSwitchBody(role, web))', 'toggleWeb("all", false)', 'webMarked.rows.map',
    'webSwitchParse(await response.text())']) assert.ok(dist.includes(marker), marker)
  const src = read('ui/src/ControlOverview.tsx')
  for (const marker of ["from './web-switch.mjs'", 'api.get(WEB_SWITCH_PATH)', '{WEB_SWITCH_SESSION_NOTE}', '{WEB_SWITCH_SCOPE_NOTE}',
    'markWhileOff(webActivity, webSwitch.history)', "toggleWeb('all', false)", 'body: JSON.stringify(webSwitchBody(role, web))',
    'webMarked.rows.map']) assert.ok(src.includes(marker), marker)
  assert.ok(!/[^\x00-\x7f]/.test(module), 'module stays ASCII so its text reads the same in the bundle')
})
