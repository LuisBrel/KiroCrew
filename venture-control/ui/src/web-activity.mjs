/**
 * Web activity: every web_fetch and web_search call the three research roles made, read from
 * KiroCrew's own security event log (GET /api/sel/events, owner only in Core).
 *
 * Read only, and nothing is stored: each load reads the log again. Credential-looking values are
 * masked here, before anything is shown. A call title is model-authored text, so every field is
 * returned as a plain string and rendered as text; an unknown outcome code is never echoed.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
export const WEB_ACTIVITY_LIMIT = 1000
export const WEB_ACTIVITY_PATH = '/api/sel/events?limit=1000'
export const WEB_ROLES = ['research-opportunity-lead', 'ux-researcher', 'apple-market-researcher']
export const WEB_ACTIVITY_SOURCE = "Source: KiroCrew's own security event log (GET /api/sel/events, owner only), newest 1000 events. KiroCrew records each read of it."
export const WEB_MASK_NOTICE = 'Credential-looking values are masked before they are shown: any value whose name contains token, key, secret, password, sig, signature, auth, code or session, and any user:password@ in a URL. Venture stores none of this; it reads the log again on each load.'
const WEB_MASK = '***'
const WEB_TARGET_MAX = 300
const WEB_SESSION_MAX = 64
const WEB_EVENT_TYPES = new Set(['tool_invocation', 'tool_approval', 'tool_denial'])
const WEB_OUTCOMES = {
  invoked: ['called', 'call', 'muted'],
  refined: ['called (details)', 'call', 'muted'],
  auto_approved: ['ran without asking', 'auto', 'muted'],
  approved: ['you approved', 'asked', 'ok'],
  rejected: ['refused', 'asked', 'warn'],
  rejected_once: ['refused once', 'asked', 'warn'],
  denied: ['blocked by KiroCrew', 'blocked', 'warn'],
  hook_blocked: ['blocked by a hook', 'blocked', 'warn'],
  hook_error: ['blocked (hook error)', 'blocked', 'warn'],
}
const WEB_OTHER_OUTCOME = ['other', 'other', 'muted']
const WEB_URL_RE = /\b[a-z][a-z0-9+.-]*:\/\/[^\s"'<>`]+/i
const WEB_USERINFO_RE = /(\b[a-z][a-z0-9+.-]*:\/\/)[^\s\/?#@]+@/gi
const WEB_SECRET_PARAM_RE = /([?&#;\s]|^)([A-Za-z0-9_.\-\[\]]*?(?:token|key|secret|password|sig|signature|auth|code|session)[A-Za-z0-9_.\-\[\]]*)=([^&#;\s]*)/gi
const WEB_SEARCH_TITLE_RE = /\bweb[_\s-]?search\b|\bsearch(?:ing)?\s+(?:the\s+)?web\b/i
const WEB_SEARCH_PREFIX_RE = /^\s*(?:web[_\s-]?search|search(?:ing)?\s+(?:the\s+)?web)(?:\s+for)?\s*[:-]?\s*/i
const WEB_STATUS_TEXT = {
  loading: "Reading KiroCrew's security event log...",
  not_available: 'Web activity is not available on this KiroCrew.',
  owner_required: "Only the signed-in dashboard owner can read KiroCrew's security event log.",
  unavailable: "KiroCrew's security event log could not be read just now.",
}

/** Mask credential-looking values in a URL or free text. Idempotent. */
export function maskWebText(text) {
  if (typeof text !== 'string') return ''
  return text.replace(WEB_USERINFO_RE, '$1' + WEB_MASK + '@').replace(WEB_SECRET_PARAM_RE, '$1$2=' + WEB_MASK)
}

export function webActivityState(status) {
  return { status, scanned: 0, rows: [], counts: { total: 0, fetch: 0, search: 0, asked: 0, auto: 0, blocked: 0 } }
}

function webRoleOf(agent) {
  if (typeof agent !== 'string') return null
  const name = agent.replace(/^venture-control(?:\/|--)/, '')
  return WEB_ROLES.includes(name) ? name : null
}

function webToolOf(title, kind) {
  const k = typeof kind === 'string' ? kind.trim().toLowerCase() : ''
  if (WEB_SEARCH_TITLE_RE.test(title)) return 'web_search'
  if (/\bweb[_\s-]?fetch\b/i.test(title) || k === 'fetch' || /\bhttps?:\/\//i.test(title)) return 'web_fetch'
  return null
}

function webTargetOf(title, tool) {
  const masked = maskWebText(title.slice(0, 2000))
  const url = masked.match(WEB_URL_RE)
  let target = url ? url[0] : tool === 'web_search' ? masked.replace(WEB_SEARCH_PREFIX_RE, '') : masked
  target = target.trim() || masked.trim()
  return target.length > WEB_TARGET_MAX ? target.slice(0, WEB_TARGET_MAX - 3) + '...' : target
}

function webTimeLabel(value) {
  if (typeof value !== 'string') return 'time unknown'
  const m = value.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]00:00)$/)
  return m ? m[1] + ' ' + m[2] + ' UTC' : value.slice(0, 40)
}

function webClip(value, max) {
  const text = typeof value === 'string' ? value : ''
  return text.length > max ? text.slice(0, max - 3) + '...' : text
}

/** Parse Core's /api/sel/events answer into the rows the view shows. Malformed reads as unavailable. */
export function normalizeWebActivity(payload) {
  const root = payload !== null && typeof payload === 'object' && !Array.isArray(payload) ? payload : null
  if (!root || !Array.isArray(root.events)) return webActivityState('unavailable')
  const state = webActivityState('ok')
  state.scanned = root.events.length
  root.events.forEach((event, index) => {
    if (!event || typeof event !== 'object' || !WEB_EVENT_TYPES.has(event.event_type)) return
    if (typeof event.operation !== 'string') return
    const agent = webRoleOf(event.agent)
    const tool = agent ? webToolOf(event.operation, event.tool_kind) : null
    if (!tool) return
    const known = Object.prototype.hasOwnProperty.call(WEB_OUTCOMES, event.outcome)
    const [status, group, variant] = known ? WEB_OUTCOMES[event.outcome] : WEB_OTHER_OUTCOME
    state.rows.push({
      id: typeof event.event_id === 'string' && event.event_id ? webClip(event.event_id, 64) : 'row-' + index,
      time: typeof event.timestamp === 'string' ? webClip(event.timestamp, 40) : '',
      timeLabel: webTimeLabel(event.timestamp),
      agent,
      session: webClip(maskWebText(typeof event.caller_identity === 'string' ? event.caller_identity : ''), WEB_SESSION_MAX),
      tool,
      target: webTargetOf(event.operation, tool),
      status,
      group,
      variant,
    })
  })
  const counts = state.counts
  for (const row of state.rows) {
    counts.total += 1
    if (row.tool === 'web_fetch') counts.fetch += 1
    else counts.search += 1
    if (row.group === 'asked') counts.asked += 1
    if (row.group === 'auto') counts.auto += 1
    if (row.group === 'blocked') counts.blocked += 1
  }
  if (!state.rows.length) state.status = 'empty'
  return state
}

/** Map a failed read to a fixed state; the error text itself is never shown. */
export function webActivityFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return webActivityState('not_available')
  if (status === 401 || status === 403) return webActivityState('owner_required')
  return webActivityState('unavailable')
}

export function webActivitySummary(state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unavailable'
  if (status === 'ok') {
    const c = state.counts
    return c.total + ' web calls by the research roles in the last ' + state.scanned + ' KiroCrew log events: fetch ' + c.fetch
      + ', search ' + c.search + '; asked ' + c.asked + ', ran without asking ' + c.auto + ', blocked ' + c.blocked + '.'
  }
  if (status === 'empty') return 'No web calls by the three research roles in the last ' + state.scanned + ' KiroCrew log events.'
  return Object.prototype.hasOwnProperty.call(WEB_STATUS_TEXT, status) ? WEB_STATUS_TEXT[status] : WEB_STATUS_TEXT.unavailable
}

/** What observed calls show per kind: asked first (yes), ran without asking (no), or both (unknown). */
export function observedWebAnswers(state) {
  const out = { fetch: null, search: null }
  if (!state || state.status !== 'ok' || !Array.isArray(state.rows)) return out
  for (const [kind, tool] of [['fetch', 'web_fetch'], ['search', 'web_search']]) {
    const rows = state.rows.filter((row) => row.tool === tool)
    const asked = rows.filter((row) => row.group === 'asked').length
    const auto = rows.filter((row) => row.group === 'auto').length
    if (asked || auto) out[kind] = { asks: asked && auto ? 'unknown' : asked ? 'yes' : 'no', asked, auto }
  }
  return out
}
