import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  CHANNELS, DRAFT_PATH, MARK_PATH, VIEW_PATHS, byDate, draftPath, healthVariant, linkHref, markBody, normalizeView,
  parseView, summaryLine, viewFailure, viewPath, viewText,
} from '../src/business-views.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')
const sha = 'a'.repeat(64)
const envelope = (view, extra) => ({ schema: 'venture.views.v1', view, status: 'live', sends: false, observed_at: '2026-11-08T06:00:00Z', ...extra })

test('every view path sits under the one declared views prefix', () => {
  const api = JSON.parse(read('app.json')).permissions.api
  assert.ok(api.includes('/api/apps/venture-control/views'))
  for (const path of [...Object.values(VIEW_PATHS), DRAFT_PATH, MARK_PATH]) assert.ok(path.startsWith('/api/apps/venture-control/views/'), path)
})

test('view paths carry only their own query field', () => {
  assert.equal(viewPath('pipeline'), '/api/apps/venture-control/views/pipeline')
  assert.equal(viewPath('calendar', { days: 30 }), '/api/apps/venture-control/views/calendar?days=30')
  assert.equal(viewPath('approvals', { sent: true }), '/api/apps/venture-control/views/approvals?sent=yes')
  assert.throws(() => viewPath('send'))
  assert.throws(() => viewPath('calendar', { days: 5 }))
  assert.throws(() => viewPath('approvals', { sent: 'yes' }))
})

test('a draft path is relative, a .md file and encoded', () => {
  assert.equal(draftPath('Clients/acme/03-communication/2026-11-08_status_v1.md'),
    '/api/apps/venture-control/views/approvals/draft?file=Clients%2Facme%2F03-communication%2F2026-11-08_status_v1.md')
  for (const bad of ['../x.md', '/x.md', 'C:/x.md', 'a\\b.md', 'a/./b.md', 'x.txt', '', null]) assert.throws(() => draftPath(bad), String(bad))
})

test('a mark body has exactly the keys the route accepts', () => {
  assert.deepEqual(markBody('a/b.md', sha, 'approved'), { file: 'a/b.md', sha256: sha, mark: 'approved' })
  assert.deepEqual(markBody('a/b.md', sha, 'sent', 'post'), { file: 'a/b.md', sha256: sha, mark: 'sent', channel: 'post' })
  assert.throws(() => markBody('a/b.md', sha, 'sent'))
  assert.throws(() => markBody('a/b.md', sha, 'send', 'email'))
  assert.throws(() => markBody('a/b.md', 'x', 'approved'))
  assert.deepEqual(CHANNELS, ['email', 'platform', 'post', 'phone', 'in-person'])
})

test('nothing in the views offers a send action', () => {
  const src = read('ui/src/business-views.mjs') + read('ui/src/BusinessViews.tsx')
  assert.ok(!/\/send\b|mailto:|sendMail|smtp/i.test(src))
  assert.ok(src.includes('Venture sends nothing.'))
})

test('a well-formed answer passes; a malformed one reads as unavailable, never empty', () => {
  const ok = envelope('pipeline', { stages: [], clients: [], overdue: [] })
  assert.equal(normalizeView('pipeline', ok).status, 'live')
  for (const bad of [null, [], {}, { ...ok, schema: 'x' }, { ...ok, view: 'calendar' }, { ...ok, sends: true },
    { ...ok, stages: null }, { ...ok, status: 'done' }]) assert.equal(normalizeView('pipeline', bad).status, 'unavailable')
  assert.equal(normalizeView('draft', envelope('draft', { text: 'x' })).status, 'unavailable')
  assert.equal(normalizeView('mark', envelope('mark', { status: 'marked', sent_by_venture: true })).status, 'unavailable')
  assert.equal(normalizeView('mark', envelope('mark', { status: 'marked', sent_by_venture: false })).status, 'marked')
})

test('a refusal keeps the owner text the route wrote, as text', () => {
  const state = normalizeView('calendar', { schema: 'venture.views.v1', view: 'calendar', status: 'unconfigured', sends: false, reason: 'Set the work folder.' })
  assert.equal(state.status, 'unconfigured')
  assert.equal(viewText('calendar', state), 'Set the work folder.')
  assert.equal(viewText('calendar', { status: 'blocked', reason: '' }), 'The Business folder cannot be read as it is set up.')
  assert.equal(viewText('approvals', { status: 'empty' }), 'No drafts are waiting for you.')
})

test('a failed request maps to a fixed state', () => {
  assert.equal(viewFailure({ status: 404 }).status, 'not_available')
  assert.equal(viewFailure({ status: 403 }).status, 'owner_required')
  assert.equal(viewFailure(new Error('boom')).status, 'unavailable')
  assert.equal(parseView('Forbidden'), null)
})

test('library links open only over http or https', () => {
  assert.equal(linkHref('https://www.gesetze-im-internet.de/uwg_2004/__7.html'), 'https://www.gesetze-im-internet.de/uwg_2004/__7.html')
  for (const bad of ['javascript:alert(1)', 'file:///c:/x', 'https://x" onmouseover="y', 'ftp://x', '', null]) assert.equal(linkHref(bad), null, String(bad))
  assert.equal(healthVariant('ok'), 'ok')
  assert.equal(healthVariant('check-due'), 'warn')
})

test('calendar items group by date in order', () => {
  const groups = byDate([{ date: '2026-11-01', what: 'a' }, { date: '2026-11-01', what: 'b' }, { date: '2026-11-02', what: 'c' }, null])
  assert.deepEqual(groups.map((g) => [g.date, g.items.length]), [['2026-11-01', 2], ['2026-11-02', 1]])
})

test('summary lines count what is open', () => {
  assert.equal(summaryLine('pipeline', { stages: [{ leads: [1, 2] }, { leads: [3] }], clients: [1], overdue: [] }), '3 leads, 1 clients, 0 overdue')
  assert.equal(summaryLine('approvals', { counts: { waiting: 2, changed: 1, approved: 0 } }), '2 waiting, 1 changed since approval, 0 approved and not sent')
  assert.equal(summaryLine('library', { entries: [1, 2], health_counts: { ok: 1, 'check-due': 1 } }), '2 entries, 1 need a look')
})

test('the views module stays ASCII', () => {
  const src = read('ui/src/business-views.mjs')
  assert.ok(/^[\x00-\x7f]*$/.test(src))
})
