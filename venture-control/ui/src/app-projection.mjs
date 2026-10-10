/**
 * Parse the narrow response returned by Venture's own authenticated backend.
 *
 * This is intentionally not a generic team parser. Core's app projection is a
 * materialization readback only: it proves neither a run nor tool access.
 */
const APP = 'venture-control'
const SCHEMA = 'kirocrew.app-agent-projection.v1'
const NAME = /^[a-z0-9][a-z0-9-]{0,127}$/

function object(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? value : null
}

export function normalizeAppProjection(payload, declaredDepartments) {
  const root = object(payload)
  if (!root || root.schema_version !== SCHEMA || root.app !== APP) throw new Error('Invalid app projection')
  if (root.status !== 'materialized' && root.status !== 'empty') throw new Error('Invalid projection status')
  if (root.origin !== 'materialized-app-agent-configs' || typeof root.observed_at !== 'string' || !Number.isFinite(Date.parse(root.observed_at))) throw new Error('Missing projection provenance')
  const team = object(root.team)
  if (!team || team.slot !== `app:${APP}` || typeof team.label !== 'string' || !Array.isArray(team.agents)) throw new Error('Invalid app projection team')
  const seen = new Set()
  const agents = team.agents.map((row) => {
    const agent = object(row)
    if (!agent || typeof agent.name !== 'string' || !NAME.test(agent.name) || seen.has(agent.name)) throw new Error('Invalid projected agent')
    if (agent.id !== `app:${APP}:${agent.name}` || agent.admission !== 'materialized' || agent.state !== 'unknown' || agent.boundary !== 'internal' || agent.effect !== 'unknown') throw new Error('Invalid projected agent state')
    const department = declaredDepartments.get(agent.name)
    if (typeof department !== 'string' || !department) throw new Error('Undeclared projected agent')
    seen.add(agent.name)
    return { id: agent.id, name: agent.name, department, admission: agent.admission, state: agent.state, boundary: agent.boundary, effect: agent.effect }
  })
  if ((root.status === 'empty') !== (agents.length === 0)) throw new Error('Contradictory projection status')
  return { status: root.status, origin: root.origin, observedAt: root.observed_at, agents }
}
