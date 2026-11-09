import test from 'node:test'
import assert from 'node:assert/strict'
import { normalizeAppProjection } from '../src/app-projection.mjs'

const declared = new Map([
  ['chief-of-staff', 'chief-of-staff'],
  ['research-opportunity-lead', 'research-opportunity'],
  ['finance-lead', 'finance'],
])
const base = {
  schema_version: 'kirocrew.app-agent-projection.v1', status: 'materialized', origin: 'materialized-app-agent-configs', observed_at: '2026-09-22T10:00:00Z', app: 'venture-control',
  team: { slot: 'app:venture-control', label: 'Venture agent projection', agents: [
    { id: 'app:venture-control:chief-of-staff', name: 'chief-of-staff', admission: 'materialized', state: 'unknown', boundary: 'internal', effect: 'unknown' },
    { id: 'app:venture-control:research-opportunity-lead', name: 'research-opportunity-lead', admission: 'materialized', state: 'unknown', boundary: 'internal', effect: 'unknown' },
    { id: 'app:venture-control:finance-lead', name: 'finance-lead', admission: 'materialized', state: 'unknown', boundary: 'internal', effect: 'unknown' },
  ] },
}

test('accepts only declared Venture materializations including integrated Research and Finance', () => {
  const result = normalizeAppProjection(base, declared)
  assert.equal(result.status, 'materialized')
  assert.deepEqual(result.agents.map((agent) => agent.department), ['chief-of-staff', 'research-opportunity', 'finance'])
})
test('empty is a successful, provenance-bearing projection', () => {
  const empty = structuredClone(base); empty.status = 'empty'; empty.team.agents = []
  assert.equal(normalizeAppProjection(empty, declared).agents.length, 0)
})
for (const mutate of [
  (value) => { value.app = 'learning-hub' },
  (value) => { value.team.slot = 'app:learning-hub' },
  (value) => { value.team.agents[0].id = 'app:learning-hub:chief-of-staff' },
  (value) => { value.team.agents.push({ id: 'app:venture-control:aws-operator-swe', name: 'aws-operator-swe', admission: 'materialized', state: 'unknown', boundary: 'internal', effect: 'unknown' }) },
  (value) => { value.team.agents[0].state = 'working' },
]) test('refuses cross-app, undeclared, or runtime-shaped data', () => {
  const invalid = structuredClone(base); mutate(invalid)
  assert.throws(() => normalizeAppProjection(invalid, declared))
})
