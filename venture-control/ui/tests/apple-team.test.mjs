import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  APPLE_APP, APPLE_CONDUCTOR, APPLE_TEAM_PATH, appleTeamFailure, appleTeamLine, appleTeamRoute, appleTeamState,
  appleTeamTooltip, normalizeAppleTeam,
} from '../src/apple-team.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')

// Fakes shaped like Core's GET /api/agents/installed rows (agent_discovery.AgentInfo.to_dict).
const row = (name, filename, extra = {}) => ({ name, filename, description: 'd', model: 'auto', skills: [], mcp_servers: [], source: 'package', package: '', scope: 'global', kirocrew_owned: false, forked_from: '', private_to: '', ...extra })
const OWN_FILE = 'apple-engineering-control--apple-engineering-control-conductor.json'
const others = [row('kirocrew', 'kirocrew.json', { source: 'kirocrew' }), row('chief-of-staff', 'venture-control--chief-of-staff.json')]

test('reads Core\'s own installed-agent list and names the Apple conductor exactly', () => {
  assert.equal(APPLE_TEAM_PATH, '/api/agents/installed')
  assert.equal(APPLE_APP, 'apple-engineering-control')
  assert.equal(APPLE_CONDUCTOR, 'apple-engineering-control-conductor')
})

test('present: the conductor\'s declared name in the Apple app\'s own file -> hand-off', () => {
  const state = normalizeAppleTeam([...others, row(APPLE_CONDUCTOR, OWN_FILE), row('ios-engineer-ap', 'apple-engineering-control--ios-engineer-ap.json')])
  assert.equal(state.status, 'present')
  assert.equal(state.conductor, APPLE_CONDUCTOR)
  assert.equal(appleTeamRoute(state), 'handoff')
  assert.match(appleTeamLine(state), /^Apple team app: present\b/)
  assert.ok(appleTeamLine(state).includes(APPLE_CONDUCTOR))
  assert.ok(appleTeamTooltip(state).includes('asks Luis'))
})

test('absent: a clean list without it -> not present -> plan', () => {
  for (const payload of [others, []]) {
    const state = normalizeAppleTeam(payload)
    assert.equal(state.status, 'absent')
    assert.equal(appleTeamRoute(state), 'plan')
    assert.match(appleTeamLine(state), /^Apple team app: not present\b/)
    assert.ok(appleTeamLine(state).includes('stays a plan in Venture'))
    assert.equal(state.conductor, null)
  }
})

test('surface missing or refused -> unknown -> plan', () => {
  const failures = [
    { status: 404 }, { status: 405 }, { status: 401 }, { status: 403 }, { status: 500 }, { status: 503 },
    new Error('[app-sdk] App "venture-control" not permitted to access /api/agents/installed. Declared: []'),
    new Error('network down'), null, undefined, 'x',
  ]
  for (const error of failures) {
    const state = appleTeamFailure(error)
    assert.equal(state.status, 'unknown', String(error && error.status))
    assert.equal(appleTeamRoute(state), 'plan')
    assert.match(appleTeamLine(state), /^Apple team app: unknown\b/)
    assert.ok(appleTeamLine(state).includes('stays a plan in Venture'))
  }
  assert.equal(appleTeamFailure({ status: 404 }).reason, 'surface_missing')
  assert.equal(appleTeamFailure(new Error('[app-sdk] App "venture-control" not permitted to access /api/agents/installed. Declared: []')).reason, 'surface_missing')
})

test('anything that is not a clean list reads as unknown, never as present', () => {
  const bad = [null, undefined, {}, { agents: [] }, 'text', 3, [null], [row(APPLE_CONDUCTOR, OWN_FILE), 'x'], [[]]]
  for (const payload of bad) {
    const state = normalizeAppleTeam(payload)
    assert.equal(state.status, 'unknown', JSON.stringify(payload))
    assert.equal(appleTeamRoute(state), 'plan')
  }
})

test('the name alone is not enough: a namesake outside the Apple app\'s file is unknown', () => {
  for (const filename of ['apple-engineering-control-conductor.json', 'local-apple-engineering-control-conductor.json',
    'venture-control--apple-engineering-control-conductor.json', OWN_FILE.toUpperCase(), '', 7]) {
    const state = normalizeAppleTeam([...others, row(APPLE_CONDUCTOR, filename)])
    assert.equal(state.status, 'unknown', String(filename))
    assert.equal(state.reason, 'not_app_owned')
    assert.equal(appleTeamRoute(state), 'plan')
  }
  // A file of the Apple app whose declared name differs is not the conductor either.
  assert.equal(normalizeAppleTeam([row('Apple-Engineering-Control-Conductor', OWN_FILE)]).status, 'absent')
})

test('loading is unknown and plans; an unrecognised state never hands off', () => {
  assert.equal(appleTeamRoute(appleTeamState('loading')), 'plan')
  assert.match(appleTeamLine(appleTeamState('loading')), /^Apple team app: unknown\b/)
  // A hand-off needs both the present status and the exact conductor name; anything less plans.
  for (const state of [null, undefined, {}, { status: 'present' }, { status: 'present', conductor: 'other' },
    { status: 'yes', conductor: APPLE_CONDUCTOR }, { status: 'absent', conductor: APPLE_CONDUCTOR }]) {
    assert.equal(appleTeamRoute(state), 'plan', JSON.stringify(state))
  }
})

test('only fixed text is shown: no other agent\'s name, file or description leaks', () => {
  const secret = row('private-agent', 'private-agent.json', { description: 'SECRET-DESCRIPTION' })
  for (const payload of [[secret], [secret, row(APPLE_CONDUCTOR, OWN_FILE)], [secret, row(APPLE_CONDUCTOR, 'evil.json')]]) {
    const state = normalizeAppleTeam(payload)
    for (const text of [appleTeamLine(state), appleTeamTooltip(state)]) {
      assert.ok(!text.includes('SECRET') && !text.includes('private-agent') && !text.includes('evil'), text)
    }
  }
  assert.ok(!appleTeamTooltip(appleTeamFailure(new Error('<script>x</script>'))).includes('<script>'))
})

test('the built bundle carries the module and the page line (no esbuild drift)', () => {
  const dist = read('ui/dist/index.mjs')
  const module = read('ui/src/apple-team.mjs')
  assert.ok(dist.includes('// src/apple-team.mjs\n'), 'module block')
  for (const [, name] of module.matchAll(/^(?:export )?function (\w+)\(/gm)) assert.ok(dist.includes(`function ${name}(`), name)
  for (const marker of ['api.get(APPLE_TEAM_PATH)', 'appleTeamLine(appleTeam)', 'appleTeamTooltip(appleTeam)',
    'setAppleTeam(appleTeamFailure(error))', "const APPLE_TEAM_PATH = '/api/agents/installed'"]) assert.ok(dist.includes(marker), marker)
  const overview = read('ui/src/ControlOverview.tsx')
  for (const marker of ['api.get(APPLE_TEAM_PATH)', 'appleTeamLine(appleTeam)', 'appleTeamTooltip(appleTeam)']) assert.ok(overview.includes(marker), marker)
})
