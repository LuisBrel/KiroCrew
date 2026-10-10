import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  WEB_ACTIVITY_PATH, WEB_ACTIVITY_SOURCE, WEB_MASK_NOTICE, WEB_ROLES, maskWebText, normalizeWebActivity,
  observedWebAnswers, webActivityFailure, webActivityState, webActivitySummary,
} from '../src/web-activity.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')
const fixture = () => JSON.parse(read('ui/tests/fixtures/sel-web-events.json'))
// Every credential-looking value planted in the fixture. None may survive into what is shown.
const SECRETS = ['abc123', 'hunter2', 'user:pass', 'XYZ987', 'QQ11', 'TT22', 'SESS44', 'SIG55', 'CODE66', 'CS77', 'AU88']

test('reads only KiroCrew\'s own owner-only security event log, newest 1000 events', () => {
  assert.equal(WEB_ACTIVITY_PATH, '/api/sel/events?limit=1000')
  assert.deepEqual(WEB_ROLES, ['research-opportunity-lead', 'ux-researcher', 'apple-market-researcher'])
  assert.match(WEB_ACTIVITY_SOURCE, /security event log/)
  assert.match(WEB_ACTIVITY_SOURCE, /owner only/)
})

test('keeps exactly the web calls of the three research roles, newest first', () => {
  const state = normalizeWebActivity(fixture())
  assert.equal(state.status, 'ok')
  assert.equal(state.scanned, 17)
  assert.deepEqual(state.rows.map((row) => row.id), ['e15', 'e14', 'e13', 'e12', 'e11', 'e08', 'e07', 'e06', 'e04', 'e01'])
  assert.deepEqual(state.counts, { total: 10, fetch: 6, search: 4, asked: 3, auto: 1, blocked: 3 })
  const byId = Object.fromEntries(state.rows.map((row) => [row.id, row]))
  assert.equal(byId.e11.agent, 'ux-researcher')                 // namespaced agent names are recognised
  assert.equal(byId.e08.agent, 'research-opportunity-lead')
  assert.equal(byId.e15.session, 'chat-1001')
  assert.equal(byId.e15.timeLabel, '2026-10-04 10:15:00 UTC')
  assert.deepEqual([byId.e15.tool, byId.e13.tool, byId.e08.tool, byId.e01.tool], ['web_fetch', 'web_search', 'web_search', 'web_fetch'])
  assert.deepEqual([byId.e15.status, byId.e14.status, byId.e13.status, byId.e12.status, byId.e11.status, byId.e01.status],
    ['ran without asking', 'called', 'you approved', 'refused', 'blocked by KiroCrew', 'blocked by a hook'])
})

test('shows the URL or the query, with every credential-looking value masked', () => {
  const byId = Object.fromEntries(normalizeWebActivity(fixture()).rows.map((row) => [row.id, row.target]))
  assert.equal(byId.e15, 'https://example.com/docs?token=***&page=2')
  assert.equal(byId.e12, 'https://***@example.com/a?api_key=***&sig=***&lang=en#access_token=***')
  assert.equal(byId.e11, 'https://example.com/report?session=***&Signature=***&code=***')
  assert.equal(byId.e06, 'https://example.com/refined?Auth=***')
  assert.equal(byId.e13, 'example widget pricing password=***')
  assert.equal(byId.e08, '"example market size" client_secret=***')
  assert.equal(byId.e01, 'web_fetch')
  const shown = JSON.stringify(normalizeWebActivity(fixture()))
  for (const secret of SECRETS) assert.ok(!shown.includes(secret), secret)
})

test('masking covers each named credential and URL userinfo, and leaves other values alone', () => {
  for (const name of ['token', 'key', 'secret', 'password', 'sig', 'signature', 'auth', 'code', 'session']) {
    assert.equal(maskWebText(`https://example.com/?${name}=v1&q=keep`), `https://example.com/?${name}=***&q=keep`, name)
    assert.equal(maskWebText(`find ${name.toUpperCase()}=v2 now`), `find ${name.toUpperCase()}=*** now`, name)
  }
  assert.equal(maskWebText('https://alice:pw@example.com/x'), 'https://***@example.com/x')
  assert.equal(maskWebText('https://alice@example.com/x'), 'https://***@example.com/x')
  assert.equal(maskWebText('https://example.com/a@b?page=3'), 'https://example.com/a@b?page=3')
  assert.equal(maskWebText(maskWebText('https://u:p@example.com/?token=t')), 'https://***@example.com/?token=***')
  assert.equal(maskWebText(null), '')
})

test('every row is plain text built from fixed labels; an unknown outcome code is never echoed', () => {
  const state = normalizeWebActivity(fixture())
  const other = state.rows.find((row) => row.id === 'e07')
  assert.equal(other.status, 'other')
  assert.ok(!JSON.stringify(state).includes('some_future_outcome_code'))
  for (const row of state.rows) {
    assert.deepEqual(Object.keys(row).sort(), ['agent', 'group', 'id', 'session', 'status', 'target', 'time', 'timeLabel', 'tool', 'variant'])
    for (const value of Object.values(row)) assert.equal(typeof value, 'string')
  }
})

for (const bad of [null, undefined, 'x', [], {}, { events: 'x' }, { events: {} }]) {
  test('a malformed log answer reads as unavailable, never as zero calls', () => {
    const state = normalizeWebActivity(bad)
    assert.equal(state.status, 'unavailable')
    assert.equal(webActivitySummary(state), 'KiroCrew\'s security event log could not be read just now.')
  })
}

test('a readable log with no research-role web call says so, with how far back it looked', () => {
  const state = normalizeWebActivity({ events: [{ event_type: 'api_access', agent: 'kirocrew', operation: 'x' }] })
  assert.equal(state.status, 'empty')
  assert.equal(webActivitySummary(state), 'No web calls by the three research roles in the last 1 KiroCrew log events.')
})

test('the summary counts what was read', () => {
  assert.equal(webActivitySummary(normalizeWebActivity(fixture())),
    '10 web calls by the research roles in the last 17 KiroCrew log events: fetch 6, search 4; asked 3, ran without asking 1, blocked 3.')
  assert.equal(webActivitySummary(webActivityState('loading')), 'Reading KiroCrew\'s security event log...')
})

test('a KiroCrew without the log route, or an SDK that refuses it, shows "not available on this KiroCrew"', () => {
  for (const error of [{ status: 404 }, { status: 405 }, new Error('[app-sdk] App "venture-control" not permitted to access /api/sel/events. Declared: []')]) {
    const state = webActivityFailure(error)
    assert.equal(state.status, 'not_available')
    assert.equal(webActivitySummary(state), 'Web activity is not available on this KiroCrew.')
  }
  assert.equal(webActivityFailure({ status: 403 }).status, 'owner_required')
  assert.equal(webActivityFailure({ status: 401 }).status, 'owner_required')
  assert.match(webActivitySummary(webActivityFailure({ status: 403 })), /signed-in dashboard owner/)
  assert.equal(webActivityFailure({ status: 500, message: 'secret detail' }).status, 'unavailable')
  assert.ok(!webActivitySummary(webActivityFailure({ status: 500, message: 'secret detail' })).includes('secret detail'))
})

test('observed answers come only from decision rows, and mixed evidence stays unknown', () => {
  assert.deepEqual(observedWebAnswers(normalizeWebActivity(fixture())), {
    fetch: { asks: 'unknown', asked: 1, auto: 1 },
    search: { asks: 'yes', asked: 2, auto: 0 },
  })
  const auto = normalizeWebActivity({ events: [{ event_id: 'a', event_type: 'tool_invocation', agent: 'ux-researcher', operation: 'Fetching https://example.com/', tool_kind: 'fetch', outcome: 'auto_approved' }] })
  assert.deepEqual(observedWebAnswers(auto), { fetch: { asks: 'no', asked: 0, auto: 1 }, search: null })
  const calls = normalizeWebActivity({ events: [{ event_id: 'b', event_type: 'tool_invocation', agent: 'ux-researcher', operation: 'Fetching https://example.com/', tool_kind: 'fetch', outcome: 'invoked' }] })
  assert.deepEqual(observedWebAnswers(calls), { fetch: null, search: null })
  assert.deepEqual(observedWebAnswers(webActivityState('unavailable')), { fetch: null, search: null })
})

test('the masking notice names every masked value and says Venture stores nothing', () => {
  for (const name of ['token', 'key', 'secret', 'password', 'sig', 'signature', 'auth', 'code', 'session', 'user:password@']) {
    assert.ok(WEB_MASK_NOTICE.includes(name), name)
  }
  assert.match(WEB_MASK_NOTICE, /stores none of this/)
})

test('the built bundle carries the module and the Web activity view (no esbuild drift)', () => {
  const dist = read('ui/dist/index.mjs')
  const module = read('ui/src/web-activity.mjs')
  assert.ok(dist.includes('// src/web-activity.mjs\n'), 'module block')
  // What survives a real esbuild rebuild: function names, regex literals and string contents.
  for (const [, name] of module.matchAll(/^(?:export )?function (\w+)\(/gm)) assert.ok(dist.includes(`function ${name}(`), name)
  for (const [, regex] of module.matchAll(/^const WEB_\w+_RE = (\/.+\/[gimsuy]*)$/gm)) assert.ok(dist.includes(regex), regex)
  for (const text of [WEB_ACTIVITY_PATH, WEB_ACTIVITY_SOURCE, WEB_MASK_NOTICE, 'ran without asking', 'blocked by KiroCrew',
    'Web activity is not available on this KiroCrew.']) assert.ok(dist.includes(text), text)
  for (const marker of ['api.get(WEB_ACTIVITY_PATH)', 'setWebActivity(normalizeWebActivity(value))', 'setWebActivity(webActivityFailure(error))',
    'withObservedWebCalls(webPermission, observedWebAnswers(webActivity))', 'view === "web" &&', 'children: WEB_MASK_NOTICE',
    'children: WEB_ACTIVITY_SOURCE', '{ key: "web", label: `Web activity \\xB7 ${webCount}` }']) assert.ok(dist.includes(marker), marker)
  const src = read('ui/src/ControlOverview.tsx')
  for (const marker of ["from './web-activity.mjs'", 'api.get(WEB_ACTIVITY_PATH)', "view === 'web' &&", '{WEB_MASK_NOTICE}',
    '{WEB_ACTIVITY_SOURCE}', 'withObservedWebCalls(webPermission, observedWebAnswers(webActivity))']) assert.ok(src.includes(marker), marker)
  assert.ok(!/[^\x00-\x7f]/.test(module), 'module stays ASCII so its text reads the same in the bundle')
})
