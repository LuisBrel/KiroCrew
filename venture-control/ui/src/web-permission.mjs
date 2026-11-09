/**
 * "KiroCrew asks before each web call: yes / no / unknown", per kind.
 *
 * Parses Venture's owner-only probe route. Anything malformed reads as unknown, never as
 * yes or no. Reason codes are mapped to fixed text; an unrecognised code is never echoed.
 */
export const WEB_PERMISSION_PATH = '/api/apps/venture-control/permission-probe'
const SCHEMA = 'venture.web-permission-probe.v1'
const KINDS = ['fetch', 'search']
const ANSWERS = new Set(['yes', 'no', 'unknown'])
const REASONS = {
  kind_auto_approved: 'KiroCrew lists this kind as read-only, so it runs without asking',
  kind_asks: 'not on KiroCrew’s read-only list and no auto-approve rule is set, so KiroCrew asks',
  rules_present: 'auto-approve rules are set, and Venture cannot tell if one covers this call',
  subagent_auto_approve_on: 'subagent tools are set to auto-approve',
  rules_unavailable: 'KiroCrew’s live auto-approve rules could not be read',
  rules_malformed: 'KiroCrew’s auto-approve rules were not in a readable form',
  kinds_unavailable: 'KiroCrew’s read-only kind list was not found',
  kinds_malformed: 'KiroCrew’s read-only kind list was not in a readable form',
  kind_unproven: "KiroCrew does not document which kind a web search call carries, so whether it asks depends on that kind or, with none, on the call's title",
  observed_mixed: 'observed calls both asked first and ran without asking',
  settings_observed_disagree: "KiroCrew's settings and the observed calls disagree",
}
const UNREAD = 'Venture could not read an answer'

function unknownAnswer() {
  return { fetch: { asks: 'unknown', reason: '' }, search: { asks: 'unknown', reason: '' }, observedAt: null }
}

export function normalizeWebPermission(payload) {
  const root = payload !== null && typeof payload === 'object' && !Array.isArray(payload) ? payload : null
  if (!root || root.schema !== SCHEMA || root.app !== 'venture-control' || !Array.isArray(root.kinds)) return unknownAnswer()
  const result = unknownAnswer()
  for (const kind of KINDS) {
    const rows = root.kinds.filter((row) => row && typeof row === 'object' && row.kind === kind)
    if (rows.length !== 1 || !ANSWERS.has(rows[0].asks)) return unknownAnswer()
    result[kind] = { asks: rows[0].asks, reason: typeof rows[0].reason === 'string' ? rows[0].reason : '' }
  }
  result.observedAt = typeof root.observed_at === 'string' ? root.observed_at : null
  return result
}

export function webPermissionLine(state) {
  const shown = (kind) => state[kind].asks + (state[kind].source === 'observed' ? ' (observed)' : '')
  return `KiroCrew asks before each web call: fetch ${shown('fetch')} · search ${shown('search')}`
}

function callCount(n) {
  const count = Number.isInteger(n) && n > 0 ? n : 0
  return count + (count === 1 ? ' call' : ' calls')
}

/**
 * Fold in what observed calls did (from the Web activity log). Observed evidence answers only
 * an "unknown"; where settings already say yes or no and the calls disagree, the answer becomes
 * unknown rather than either side silently winning. Anything malformed is ignored.
 */
export function withObservedWebCalls(state, observed) {
  const result = { ...state }
  for (const kind of KINDS) {
    const base = state[kind]
    const seen = observed !== null && typeof observed === 'object' ? observed[kind] : null
    if (!seen || typeof seen !== 'object' || !ANSWERS.has(seen.asks)) {
      result[kind] = { ...base }
    } else if (base.asks === 'unknown') {
      const reason = seen.asks === 'yes' ? 'observed_asked' : seen.asks === 'no' ? 'observed_auto' : 'observed_mixed'
      result[kind] = { asks: seen.asks, reason, source: 'observed', asked: seen.asked, auto: seen.auto }
    } else if (seen.asks === base.asks) {
      result[kind] = { ...base }
    } else {
      result[kind] = { asks: 'unknown', reason: 'settings_observed_disagree', source: 'observed' }
    }
  }
  return result
}

export function webPermissionTooltip(state) {
  const why = (kind) => {
    const { reason } = state[kind]
    if (reason === 'observed_asked') return 'observed ' + callCount(state[kind].asked) + ' that asked first'
    if (reason === 'observed_auto') return 'observed ' + callCount(state[kind].auto) + ' that ran without asking'
    return Object.prototype.hasOwnProperty.call(REASONS, reason) ? REASONS[reason] : UNREAD
  }
  return 'Read from KiroCrew’s own permission settings each time this page loads (its read-only call kinds and its auto-approve rules); Venture never calls the permission gate. '
    + `Fetch: ${why('fetch')}. Search: ${why('search')}. `
    + 'Answers marked (observed) come from the web calls listed under Web activity, not from settings. '
    + 'Not covered: a chat in trust or YOLO mode can still skip the prompt, and the kind KiroCrew gives a web search call is not proven.'
}
