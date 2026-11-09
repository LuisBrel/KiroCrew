import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  APPLE_AGENTS, APPLE_APP, APPLE_CONDUCTOR, APPLE_TEAM_PATH, appleTeamFailure, appleTeamLine, appleTeamRoute, appleTeamState,
  appleTeamTooltip, normalizeAppleTeam,
} from '../src/apple-team.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')

// Fakes shaped like Core's GET /api/agents/installed rows (agent_discovery.AgentInfo.to_dict).
const row = (name, filename, extra = {}) => ({ name, filename, description: 'd', model: 'auto', skills: [], mcp_servers: [], source: 'package', package: '', scope: 'global', kirocrew_owned: false, forked_from: '', private_to: '', ...extra })
const own = (name) => row(name, `software-engineering-control--${name}.json`)
const OWN_FILE = 'software-engineering-control--software-engineering-lead-swe.json'
const SEVEN = ['architect-ap', 'platform-engineer-ap', 'backend-engineer-ap', 'designer-ap', 'builder-ap', 'reviewer-ap', 'product-release-ap']
const others = [row('kirocrew', 'kirocrew.json', { source: 'kirocrew' }), row('chief-of-staff', 'venture-control--chief-of-staff.json'),
  own('code-reviewer-swe')]
const team = () => [own(APPLE_CONDUCTOR), ...SEVEN.map(own)]

test('reads Core\'s own installed-agent list and names the Apple team exactly', () => {
  assert.equal(APPLE_TEAM_PATH, '/api/agents/installed')
  assert.equal(APPLE_APP, 'software-engineering-control')
  assert.equal(APPLE_CONDUCTOR, 'software-engineering-lead-swe')
  assert.deepEqual([...APPLE_AGENTS], SEVEN)
  assert.ok(Object.isFrozen(APPLE_AGENTS))
})

test('present: the conductor and all seven -ap agents in that app\'s own files -> hand-off to the conductor', () => {
  const state = normalizeAppleTeam([...others, ...team()])
  assert.equal(state.status, 'present')
  assert.equal(state.conductor, APPLE_CONDUCTOR)
  assert.equal(appleTeamRoute(state), 'handoff')
  assert.match(appleTeamLine(state), /^Apple team: present\b/)
  assert.ok(appleTeamLine(state).includes(APPLE_CONDUCTOR))
  assert.ok(appleTeamTooltip(state).includes('asks Luis'))
  assert.ok(appleTeamTooltip(state).includes('signing and submission stay his'))
})

test('absent: a clean list without the conductor -> not present -> plan', () => {
  for (const payload of [others, [], SEVEN.map(own)]) {
    const state = normalizeAppleTeam(payload)
    assert.equal(state.status, 'absent')
    assert.equal(state.reason, 'not_listed')
    assert.equal(appleTeamRoute(state), 'plan')
    assert.match(appleTeamLine(state), /^Apple team: not present\b/)
    assert.ok(appleTeamLine(state).includes('stays a plan in Venture'))
    assert.equal(state.conductor, null)
  }
})

test('the conductor without all seven -ap agents (Apple group off) -> not present -> plan', () => {
  for (const missing of SEVEN) {
    const state = normalizeAppleTeam([...others, ...team().filter((r) => r.name !== missing)])
    assert.equal(state.status, 'absent', missing)
    assert.equal(state.reason, 'agents_missing', missing)
    assert.equal(appleTeamRoute(state), 'plan', missing)
    assert.ok(appleTeamTooltip(state).includes('Apple group is off'), missing)
  }
  const leadOnly = normalizeAppleTeam([...others, own(APPLE_CONDUCTOR)])
  assert.equal(leadOnly.status, 'absent')
  assert.equal(appleTeamRoute(leadOnly), 'plan')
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
    assert.match(appleTeamLine(state), /^Apple team: unknown\b/)
    assert.ok(appleTeamLine(state).includes('stays a plan in Venture'))
  }
  assert.equal(appleTeamFailure({ status: 404 }).reason, 'surface_missing')
  assert.equal(appleTeamFailure(new Error('[app-sdk] App "venture-control" not permitted to access /api/agents/installed. Declared: []')).reason, 'surface_missing')
})

test('anything that is not a clean list reads as unknown, never as present', () => {
  const bad = [null, undefined, {}, { agents: [] }, 'text', 3, [null], [...team(), 'x'], [[]]]
  for (const payload of bad) {
    const state = normalizeAppleTeam(payload)
    assert.equal(state.status, 'unknown', JSON.stringify(payload))
    assert.equal(appleTeamRoute(state), 'plan')
  }
})

test('the name alone is not enough: a namesake outside that app\'s own file is unknown', () => {
  for (const filename of ['software-engineering-lead-swe.json', 'local-software-engineering-lead-swe.json',
    'venture-control--software-engineering-lead-swe.json', OWN_FILE.toUpperCase(), '', 7]) {
    const state = normalizeAppleTeam([...others, row(APPLE_CONDUCTOR, filename), ...SEVEN.map(own)])
    assert.equal(state.status, 'unknown', String(filename))
    assert.equal(state.reason, 'not_app_owned')
    assert.equal(appleTeamRoute(state), 'plan')
  }
  // The same holds for every -ap agent: a copy in another file is not that app's own.
  for (const name of SEVEN) {
    const swapped = team().map((r) => (r.name === name ? row(name, `venture-control--${name}.json`) : r))
    const state = normalizeAppleTeam([...others, ...swapped])
    assert.equal(state.status, 'unknown', name)
    assert.equal(state.reason, 'not_app_owned', name)
    assert.equal(appleTeamRoute(state), 'plan', name)
  }
  // A file of that app whose declared name differs is not the conductor either.
  assert.equal(normalizeAppleTeam([row('Software-Engineering-Lead-Swe', OWN_FILE), ...SEVEN.map(own)]).status, 'absent')
  // The retired Apple app's conductor no longer counts.
  const retired = row('apple-engineering-control-conductor', 'apple-engineering-control--apple-engineering-control-conductor.json')
  assert.equal(normalizeAppleTeam([...others, retired]).status, 'absent')
})

test('loading is unknown and plans; an unrecognised state never hands off', () => {
  assert.equal(appleTeamRoute(appleTeamState('loading')), 'plan')
  assert.match(appleTeamLine(appleTeamState('loading')), /^Apple team: unknown\b/)
  // A hand-off needs both the present status and the exact conductor name; anything less plans.
  for (const state of [null, undefined, {}, { status: 'present' }, { status: 'present', conductor: 'other' },
    { status: 'yes', conductor: APPLE_CONDUCTOR }, { status: 'absent', conductor: APPLE_CONDUCTOR }]) {
    assert.equal(appleTeamRoute(state), 'plan', JSON.stringify(state))
  }
})

test('only fixed text is shown: no other agent\'s name, file or description leaks', () => {
  const secret = row('private-agent', 'private-agent.json', { description: 'SECRET-DESCRIPTION' })
  for (const payload of [[secret], [secret, ...team()], [secret, row(APPLE_CONDUCTOR, 'evil.json'), ...SEVEN.map(own)]]) {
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
    'setAppleTeam(appleTeamFailure(error))']) assert.ok(dist.includes(marker), marker)
  // esbuild may rewrite const as var and change the quotes, so match the value, not the spelling.
  for (const [name, value] of [['APPLE_TEAM_PATH', '/api/agents/installed'], ['APPLE_APP', 'software-engineering-control'],
    ['APPLE_CONDUCTOR', 'software-engineering-lead-swe']]) {
    assert.match(dist, new RegExp(`(?:const|var|let) ${name} = ["']${value.replace(/[/.-]/g, '\\$&')}["']`), name)
  }
  assert.ok(!dist.includes('apple-engineering-control'), 'the retired Apple app is gone from the bundle')
  const overview = read('ui/src/ControlOverview.tsx')
  for (const marker of ['api.get(APPLE_TEAM_PATH)', 'appleTeamLine(appleTeam)', 'appleTeamTooltip(appleTeam)']) assert.ok(overview.includes(marker), marker)
})
