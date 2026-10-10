/**
 * Web switch: the owner turns web_fetch and web_search on or off for each of the three research
 * roles, or turns all web off. Venture's own owner-only route does the work
 * (GET/POST /api/apps/venture-control/web-switch); this file reads its answer, builds the request
 * and marks Web activity rows made while a role was switched off, from the toggle history.
 *
 * Every shown string is fixed here; a reason code from the route is mapped, never echoed.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
export const WEB_SWITCH_PATH = '/api/apps/venture-control/web-switch'
export const WEB_SWITCH_ROLES = ['research-opportunity-lead', 'ux-researcher', 'apple-market-researcher']
export const WEB_SWITCH_SESSION_NOTE = 'A running session keeps its tools until a new session starts.'
export const WEB_SWITCH_SOFT_LABEL = 'soft: not enforced'
export const WEB_SWITCH_SCOPE_NOTE = 'Owner only. The switch adds or removes only web_fetch and web_search on these three roles; it changes no other tool, agent or app.'
const WEB_SWITCH_SCHEMA = 'venture.web-switch.v1'
const WEB_SWITCH_MECHANISMS = ['templates', 'soft', 'shipped']
const WEB_SWITCH_ENFORCED_TEXT = 'Enforced: Venture removes the web tools from the role\'s installed template and KiroCrew rebuilds the agent.'
const WEB_SWITCH_FALLBACK_TEXT = 'Enforced switch not available on this KiroCrew, so turning web off is ' + WEB_SWITCH_SOFT_LABEL
  + ': the role gets a prompt that tells it not to use the web, and the web tools stay mounted. KiroCrew applies it when it next rebuilds Venture\'s agents.'
const WEB_SWITCH_STATUS_TEXT = {
  loading: 'Reading the web switch...',
  not_available: 'The web switch is not available on this KiroCrew.',
  owner_required: 'Only the signed-in dashboard owner can use the web switch.',
  refused: 'The web switch refused the change; nothing was changed.',
  unavailable: 'The web switch could not be read just now.',
}
const WEB_SWITCH_TIME_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$/

export function webSwitchState(status) {
  return { status, available: false, reason: '', roles: [], history: [] }
}

function webSwitchLabel(row) {
  if (row.web) return row.mechanism === 'shipped' ? 'Web on (as shipped)' : 'Web on'
  if (row.enforced) return 'Web off (enforced: web tools removed)'
  if (row.mechanism === 'soft') return 'Web off (' + WEB_SWITCH_SOFT_LABEL + ')'
  return 'Web off (not in force yet)'
}

/** Parse the route's answer. Anything malformed reads as unavailable, never as "web on". */
export function normalizeWebSwitch(payload) {
  const root = payload !== null && typeof payload === 'object' && !Array.isArray(payload) ? payload : null
  if (!root || root.schema !== WEB_SWITCH_SCHEMA || !Array.isArray(root.roles) || !Array.isArray(root.history)) return webSwitchState('unavailable')
  const roles = []
  for (const row of root.roles) {
    if (!row || typeof row !== 'object' || !WEB_SWITCH_ROLES.includes(row.role)) return webSwitchState('unavailable')
    if (typeof row.web !== 'boolean' || typeof row.enforced !== 'boolean' || typeof row.soft_prompt !== 'boolean') return webSwitchState('unavailable')
    if (!WEB_SWITCH_MECHANISMS.includes(row.mechanism)) return webSwitchState('unavailable')
    const clean = { role: row.role, web: row.web, mechanism: row.mechanism, enforced: row.enforced, soft: row.soft_prompt }
    roles.push({ ...clean, label: webSwitchLabel(clean) })
  }
  if (roles.length !== WEB_SWITCH_ROLES.length || new Set(roles.map((row) => row.role)).size !== roles.length) return webSwitchState('unavailable')
  const history = root.history.filter((entry) => entry && typeof entry === 'object' && WEB_SWITCH_ROLES.includes(entry.role)
    && typeof entry.at === 'string' && (entry.web === 'on' || entry.web === 'off') && WEB_SWITCH_MECHANISMS.includes(entry.mechanism))
    .map((entry) => ({ at: entry.at, role: entry.role, web: entry.web, mechanism: entry.mechanism }))
  return { status: 'ok', available: root.available === true, reason: root.available === true ? '' : 'fallback', roles, history }
}

/** Map a failed read or write to a fixed state; the error text itself is never shown. */
export function webSwitchFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return webSwitchState('not_available')
  if (status === 401 || status === 403) return webSwitchState('owner_required')
  if (status === 409) return webSwitchState('refused')
  return webSwitchState('unavailable')
}

export function webSwitchAvailability(state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unavailable'
  if (status === 'ok') return state.available ? WEB_SWITCH_ENFORCED_TEXT : WEB_SWITCH_FALLBACK_TEXT
  return Object.prototype.hasOwnProperty.call(WEB_SWITCH_STATUS_TEXT, status) ? WEB_SWITCH_STATUS_TEXT[status] : WEB_SWITCH_STATUS_TEXT.unavailable
}

/** The POST body: one research role on or off, or every role off. */
export function webSwitchBody(role, web) {
  if (typeof web !== 'boolean') throw new Error('web switch: web must be true or false')
  if (role === 'all') {
    if (web) throw new Error('web switch: only "turn all web off" is offered')
    return { role: 'all', web: false }
  }
  if (!WEB_SWITCH_ROLES.includes(role)) throw new Error('web switch: unknown role')
  return { role, web }
}

/** The route's answer from its body text; a plain-text refusal reads as null, never as a parse error. */
export function webSwitchParse(text) {
  try {
    return typeof text === 'string' && text ? JSON.parse(text) : null
  } catch {
    return null
  }
}

function webSwitchTime(value) {
  const m = typeof value === 'string' ? value.match(WEB_SWITCH_TIME_RE) : null
  if (!m) return NaN
  const ms = m[7] ? Number((m[7] + '00').slice(0, 3)) : 0
  let at = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6]), ms)
  if (m[8] !== 'Z') {
    const sign = m[8][0] === '-' ? -1 : 1
    at -= sign * (Number(m[8].slice(1, 3)) * 60 + Number(m[8].slice(4, 6))) * 60000
  }
  return at
}

/** Per role, the times web was switched off: [{ from, to, mechanism }], to = null while still off. */
export function webOffIntervals(history) {
  const out = Object.fromEntries(WEB_SWITCH_ROLES.map((role) => [role, []]))
  if (!Array.isArray(history)) return out
  for (const entry of history) {
    if (!entry || !WEB_SWITCH_ROLES.includes(entry.role)) continue
    const at = webSwitchTime(entry.at)
    if (Number.isNaN(at)) continue
    const list = out[entry.role]
    const open = list.length && list[list.length - 1].to === null ? list[list.length - 1] : null
    if (entry.web === 'off' && !open) list.push({ from: at, to: null, mechanism: entry.mechanism })
    if (entry.web === 'on' && open) open.to = at
  }
  return out
}

/** Web activity rows, each with whileOff: '' or why the call came while that role was off. */
export function markWhileOff(activity, history) {
  const state = activity && typeof activity === 'object' ? activity : { status: 'unavailable', rows: [], counts: {} }
  const intervals = webOffIntervals(history)
  let whileOff = 0
  const rows = (Array.isArray(state.rows) ? state.rows : []).map((row) => {
    const at = webSwitchTime(row.time)
    const hit = Number.isNaN(at) ? null : (intervals[row.agent] || []).find((span) => at >= span.from && (span.to === null || at < span.to))
    if (hit) whileOff += 1
    const label = !hit ? '' : hit.mechanism === 'soft' ? 'called while web was off (' + WEB_SWITCH_SOFT_LABEL + ')'
      : 'called while web was off (enforced: a session started before the switch)'
    return { ...row, whileOff: label }
  })
  return { ...state, rows, counts: { ...(state.counts || {}), whileOff } }
}

export function webWhileOffSummary(marked) {
  const n = marked && marked.counts && typeof marked.counts.whileOff === 'number' ? marked.counts.whileOff : 0
  return n ? n + ' of these calls were made while that role\'s web was switched off.' : ''
}
