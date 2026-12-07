/**
 * Venture's four views (0.17.0): pipeline board, approvals inbox, calendar and library viewer.
 * They read the person's Business folder through Venture's own owner-only routes
 * (GET /api/apps/venture-control/views/...), and the inbox sets the person's own "approved" or
 * "sent" mark (POST /api/apps/venture-control/views/approvals/mark). Nothing here sends anything.
 *
 * Every shown string is fixed here, except a refusal reason the route wrote for the owner
 * (status unconfigured, blocked or rejected), which is shown as text, never as markup.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
export const VIEWS_BASE = '/api/apps/venture-control/views'
export const VIEW_PATHS = {
  pipeline: VIEWS_BASE + '/pipeline',
  approvals: VIEWS_BASE + '/approvals',
  calendar: VIEWS_BASE + '/calendar',
  library: VIEWS_BASE + '/library',
}
export const DRAFT_PATH = VIEWS_BASE + '/approvals/draft'
export const MARK_PATH = VIEWS_BASE + '/approvals/mark'
export const SEND_NOTE = 'Venture sends nothing. Read the draft, mark it approved, send it yourself from your own e-mail, '
  + 'the platform\'s messages or the post, then mark it sent.'
export const FILES_NOTE = 'Read from the files in your Business folder each time you open or refresh this view; nothing is stored twice.'
export const CHANNELS = ['email', 'platform', 'post', 'phone', 'in-person']
export const CHANNEL_LABELS = { email: 'E-mail', platform: 'The platform\'s messages', post: 'Post', phone: 'Phone', 'in-person': 'In person' }
export const DRAFT_STATE_LABELS = {
  waiting: 'Waiting for you',
  approved: 'Approved, not sent yet',
  changed: 'Changed since you approved it: read it again',
  sent: 'Sent',
}
export const HEALTH_LABELS = {
  'link-broken': 'Link broken', changed: 'Page changed', 'never-checked': 'Never checked', 'check-due': 'Check due',
  pending: 'Pending', 'no-official': 'Explainer only', announced: 'Announced', ok: 'OK',
}
export const KIND_LABELS = { tax: 'Tax', 'follow-up': 'Follow-up', deadline: 'Deadline', deletion: 'Deletion' }
export const STAGE_LABELS = {
  found: 'Found', verified: 'Verified', checked: 'Checked', route_chosen: 'Route chosen', contacted: 'Contacted',
  replied: 'Replied', call: 'Call', proposal: 'Proposal', won: 'Won', lost: 'Lost',
  onboarded: 'Onboarded', delivered: 'Delivered', invoiced: 'Invoiced', paid: 'Paid',
}
export const EMPTY_TEXT = {
  pipeline: 'No leads or clients in the Business folder yet.',
  approvals: 'No drafts are waiting for you.',
  calendar: 'Nothing is due in this window.',
  library: 'No library entries were found.',
}
export const CALENDAR_WINDOWS = [30, 90, 180, 366]
const SCHEMA = 'venture.views.v1'
const REASON_STATES = ['unconfigured', 'blocked', 'rejected', 'unavailable']
const STATUS_TEXT = {
  loading: 'Reading your Business folder...',
  not_available: 'These views are not available on this install.',
  owner_required: 'Only the signed-in dashboard owner can open these views.',
  unavailable: 'The Business folder could not be read just now.',
  unconfigured: 'Set the work folder of the Venture chat folder to your Business folder, then refresh.',
  blocked: 'The Business folder cannot be read as it is set up.',
  rejected: 'That request was refused; nothing was changed.',
}
const LISTS = { pipeline: ['stages', 'clients', 'overdue'], approvals: ['drafts'], calendar: ['items'], library: ['entries'],
  draft: [], mark: [] }

export function viewState(status, extra) {
  return { status, reason: '', data: null, ...(extra || {}) }
}

/** The GET path of one view, with its only allowed query field. */
export function viewPath(view, fields) {
  if (!Object.prototype.hasOwnProperty.call(VIEW_PATHS, view)) throw new Error('views: unknown view')
  const q = new URLSearchParams()
  const f = fields || {}
  if (view === 'calendar' && f.days !== undefined) {
    if (!CALENDAR_WINDOWS.includes(f.days)) throw new Error('views: unknown calendar window')
    q.set('days', String(f.days))
  }
  if (view === 'approvals' && f.sent !== undefined) {
    if (typeof f.sent !== 'boolean') throw new Error('views: sent is true or false')
    q.set('sent', f.sent ? 'yes' : 'no')
  }
  const query = q.toString()
  return VIEW_PATHS[view] + (query ? '?' + query : '')
}

function safeRel(file) {
  return typeof file === 'string' && file.length > 3 && file.length <= 600 && file.endsWith('.md')
    && !file.startsWith('/') && !/[\\:\x00-\x1f]/.test(file) && file.split('/').every((p) => p && p !== '.' && p !== '..')
}

export function draftPath(file) {
  if (!safeRel(file)) throw new Error('views: invalid draft path')
  return DRAFT_PATH + '?file=' + encodeURIComponent(file)
}

/** The POST body for a mark: exactly these keys, nothing the route would refuse. */
export function markBody(file, sha256, mark, channel) {
  if (!safeRel(file)) throw new Error('views: invalid draft path')
  if (typeof sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(sha256)) throw new Error('views: invalid draft fingerprint')
  if (mark === 'approved') return { file, sha256, mark }
  if (mark !== 'sent') throw new Error('views: the mark is approved or sent')
  if (!CHANNELS.includes(channel)) throw new Error('views: say how it was sent')
  return { file, sha256, mark, channel }
}

export function parseView(text) {
  try {
    return typeof text === 'string' && text ? JSON.parse(text) : null
  } catch {
    return null
  }
}

/** Check a route answer; anything malformed reads as unavailable, never as an empty success. */
export function normalizeView(view, payload) {
  const root = payload !== null && typeof payload === 'object' && !Array.isArray(payload) ? payload : null
  if (!root || root.schema !== SCHEMA || root.view !== view || root.sends !== false) return viewState('unavailable')
  if (REASON_STATES.includes(root.status)) {
    return viewState(root.status, { reason: typeof root.reason === 'string' ? root.reason.slice(0, 400) : '' })
  }
  const ok = view === 'mark' ? root.status === 'marked' : ['live', 'empty'].includes(root.status)
  if (!ok || !Object.prototype.hasOwnProperty.call(LISTS, view)) return viewState('unavailable')
  for (const key of LISTS[view]) if (!Array.isArray(root[key])) return viewState('unavailable')
  if (view === 'draft' && (typeof root.text !== 'string' || typeof root.sha256 !== 'string')) return viewState('unavailable')
  if (view === 'mark' && root.sent_by_venture !== false) return viewState('unavailable')
  return { status: root.status, reason: '', data: root }
}

/** Map a failed request with no usable answer to a fixed state. */
export function viewFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return viewState('not_available')
  if (status === 401 || status === 403) return viewState('owner_required')
  return viewState('unavailable')
}

export function viewText(view, state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unavailable'
  if (status === 'empty') return EMPTY_TEXT[view] || ''
  if (status === 'live') return ''
  if (REASON_STATES.includes(status) && state.reason) return state.reason
  return Object.prototype.hasOwnProperty.call(STATUS_TEXT, status) ? STATUS_TEXT[status] : STATUS_TEXT.unavailable
}

/** A library link the browser may open: http or https only, never a script or file URL. */
export function linkHref(url) {
  return typeof url === 'string' && url.length <= 500 && /^https?:\/\/[^\s"'<>\\]+$/.test(url) ? url : null
}

export function healthVariant(health) {
  if (health === 'ok') return 'ok'
  if (health === 'announced' || health === 'no-official') return 'muted'
  return 'warn'
}

/** Calendar items grouped by date, in date order, as the route sorted them. */
export function byDate(items) {
  const groups = []
  for (const item of Array.isArray(items) ? items : []) {
    if (!item || typeof item.date !== 'string') continue
    const last = groups[groups.length - 1]
    if (last && last.date === item.date) last.items.push(item)
    else groups.push({ date: item.date, items: [item] })
  }
  return groups
}

/** One line on what is open, for the head of each view. */
export function summaryLine(view, data) {
  if (!data || typeof data !== 'object') return ''
  if (view === 'pipeline') {
    const leads = (data.stages || []).reduce((n, s) => n + (Array.isArray(s.leads) ? s.leads.length : 0), 0)
    return leads + ' leads, ' + (data.clients || []).length + ' clients, ' + (data.overdue || []).length + ' overdue'
  }
  if (view === 'approvals') {
    const c = data.counts || {}
    return (c.waiting || 0) + ' waiting, ' + (c.changed || 0) + ' changed since approval, ' + (c.approved || 0) + ' approved and not sent'
  }
  if (view === 'calendar') return (data.items || []).length + ' dates in the next ' + data.days + ' days, ' + (data.overdue || 0) + ' overdue, ' + (data.later || 0) + ' later'
  if (view === 'library') {
    const c = data.health_counts || {}
    const warn = Object.keys(c).filter((k) => healthVariant(k) === 'warn').reduce((n, k) => n + c[k], 0)
    return (data.entries || []).length + ' entries, ' + warn + ' need a look'
  }
  return ''
}

export const VENTURES_PATH = VIEWS_BASE + '/ventures'
export const VENTURE_SUBVIEWS = ['command', 'growth', 'compute']

export function ventureViewPath(subview, slug) {
  if (!VENTURE_SUBVIEWS.includes(subview)) throw new Error('views: unknown venture subview')
  if (typeof slug !== 'string' || !/^[a-z0-9][a-z0-9-]{0,39}$/.test(slug)) throw new Error('views: invalid venture slug')
  return VENTURES_PATH + '/' + subview + '?venture=' + encodeURIComponent(slug)
}
