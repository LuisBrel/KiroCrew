/**
 * "Apple team: present / not present / unknown", read from KiroCrew Core's own agent list.
 *
 * Native Apple engineering belongs to the Apple team of the software-engineering-control app: its
 * conductor software-engineering-lead-swe and its seven -ap agents. GET /api/agents/installed is
 * Core's installed-agent list (the one session_create resolves an agent name against). Core writes
 * an app's agent as <app>--<agent>.json and keeps the agent's declared name, so "present" needs the
 * conductor and all seven -ap agents, each with its exact declared name in that app's own file.
 * A clean list without the conductor, or without one of the seven (that app's Apple group is off),
 * is "not present"; anything else is "unknown". Unknown is handled like not present: real Apple
 * build, test and release work stays a plan in Venture. Signing, notarization, App Store submission
 * and TestFlight distribution stay the person's in every state; that team only prepares them.
 * Only fixed text is shown: no other agent's name, file or description leaves this module.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
export const APPLE_TEAM_PATH = '/api/agents/installed'
export const APPLE_APP = 'software-engineering-control'
export const APPLE_CONDUCTOR = 'software-engineering-lead-swe'
export const APPLE_AGENTS = Object.freeze(['architect-ap', 'platform-engineer-ap', 'backend-engineer-ap', 'designer-ap',
  'builder-ap', 'reviewer-ap', 'product-release-ap'])
const APPLE_LABELS = { present: 'present', absent: 'not present' }
const APPLE_REASONS = {
  listed: "KiroCrew lists the Apple team's conductor and all seven -ap agents",
  not_listed: "KiroCrew's agent list has no Apple team conductor",
  agents_missing: "KiroCrew lists the Apple team's conductor but not all seven -ap agents, so its Apple group is off",
  not_app_owned: "an agent with an Apple team name exists, but KiroCrew does not show it as that app's own",
  unreadable: "KiroCrew's agent list was not in a readable form",
  surface_missing: "this KiroCrew does not offer its agent list to Venture",
  unavailable: "KiroCrew's agent list could not be read just now",
  loading: "reading KiroCrew's agent list",
}

export function appleTeamState(status, reason, conductor) {
  const known = status === 'present' || status === 'absent'
  return { status: known ? status : 'unknown', reason: typeof reason === 'string' ? reason : status, conductor: status === 'present' ? conductor : null }
}

/** 'own' when a row with this declared name sits in the Apple app's own file, 'other' when only elsewhere, 'none' when absent. */
function appleTeamStanding(payload, name) {
  const named = payload.filter((row) => row.name === name)
  if (!named.length) return 'none'
  return named.some((row) => row.filename === APPLE_APP + '--' + name + '.json') ? 'own' : 'other'
}

/** Parse Core's GET /api/agents/installed answer. Anything that is not a clean list is unknown. */
export function normalizeAppleTeam(payload) {
  if (!Array.isArray(payload)) return appleTeamState('unknown', 'unreadable')
  if (!payload.every((row) => row !== null && typeof row === 'object' && !Array.isArray(row))) return appleTeamState('unknown', 'unreadable')
  const lead = appleTeamStanding(payload, APPLE_CONDUCTOR)
  if (lead === 'none') return appleTeamState('absent', 'not_listed')
  if (lead === 'other') return appleTeamState('unknown', 'not_app_owned')
  const agents = APPLE_AGENTS.map((name) => appleTeamStanding(payload, name))
  if (agents.includes('other')) return appleTeamState('unknown', 'not_app_owned')
  if (agents.includes('none')) return appleTeamState('absent', 'agents_missing')
  return appleTeamState('present', 'listed', APPLE_CONDUCTOR)
}

/** Map a failed read to a fixed state; the error text itself is never shown. */
export function appleTeamFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return appleTeamState('unknown', 'surface_missing')
  return appleTeamState('unknown', 'unavailable')
}

/** "handoff" only for a present Apple team with its exact conductor name; everything else plans. */
export function appleTeamRoute(state) {
  return state && state.status === 'present' && state.conductor === APPLE_CONDUCTOR ? 'handoff' : 'plan'
}

export function appleTeamLine(state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unknown'
  const label = Object.prototype.hasOwnProperty.call(APPLE_LABELS, status) ? APPLE_LABELS[status] : 'unknown'
  const work = appleTeamRoute(state) === 'handoff'
    ? 'Apple build, test and release preparation goes to ' + APPLE_CONDUCTOR
    : 'Apple build, test and release work stays a plan in Venture'
  return 'Apple team: ' + label + ' \u00b7 ' + work
}

export function appleTeamTooltip(state) {
  const reason = state && Object.prototype.hasOwnProperty.call(APPLE_REASONS, state.reason) ? APPLE_REASONS[state.reason] : APPLE_REASONS.unavailable
  const next = appleTeamRoute(state) === 'handoff'
    ? 'The Venture conductor proposes the hand-off to ' + APPLE_CONDUCTOR + ' and asks Luis before every start; signing and submission stay his.'
    : "Venture's Apple roles keep it as a written plan; unknown counts as not present."
  return 'Read from KiroCrew\'s own agent list (GET /api/agents/installed) each time this page loads: ' + reason + '. ' + next
}
