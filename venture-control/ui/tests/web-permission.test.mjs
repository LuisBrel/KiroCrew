import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { WEB_PERMISSION_PATH, normalizeWebPermission, webPermissionLine, webPermissionTooltip, withObservedWebCalls } from '../src/web-permission.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')
const payload = (fetch, search, extra = {}) => ({
  schema: 'venture.web-permission-probe.v1', app: 'venture-control', observed_at: '2026-10-04T10:00:00Z', source: 'x',
  kinds: [{ kind: 'fetch', tool: 'web_fetch', asks: fetch[0], reason: fetch[1] }, { kind: 'search', tool: 'web_search', asks: search[0], reason: search[1] }],
  ...extra,
})

test('reads the owner-only probe route in Venture\'s own namespace', () => {
  assert.equal(WEB_PERMISSION_PATH, '/api/apps/venture-control/permission-probe')
})

test('shows yes / no per kind exactly as the backend answered', () => {
  const state = normalizeWebPermission(payload(['no', 'kind_auto_approved'], ['yes', 'kind_asks']))
  assert.equal(webPermissionLine(state), 'KiroCrew asks before each web call: fetch no · search yes')
  assert.equal(state.fetch.asks, 'no')
  assert.equal(state.search.asks, 'yes')
})

for (const bad of [null, undefined, 'yes', [], {}, payload(['maybe', 'x'], ['yes', 'kind_asks']),
  payload(['no', 'x'], ['yes', 'x'], { app: 'learning-hub' }), payload(['no', 'x'], ['yes', 'x'], { schema: 'other' }),
  { ...payload(['no', 'x'], ['yes', 'x']), kinds: [{ kind: 'fetch', asks: 'no', reason: 'x' }] }]) {
  test('anything malformed reads as unknown, never as yes or no', () => {
    const state = normalizeWebPermission(bad)
    assert.equal(webPermissionLine(state), 'KiroCrew asks before each web call: fetch unknown · search unknown')
  })
}

test('the tooltip says where the answer came from and what it does not cover', () => {
  const tip = webPermissionTooltip(normalizeWebPermission(payload(['no', 'kind_auto_approved'], ['unknown', 'rules_present'])))
  assert.match(tip, /KiroCrew’s own permission settings/)
  assert.match(tip, /never calls/)
  assert.match(tip, /Fetch: .*read-only/)
  assert.match(tip, /Search: .*auto-approve rules are set/)
  assert.match(tip, /trust or YOLO/)
  assert.ok(!tip.includes('rules_present') && !tip.includes('kind_auto_approved'))
})

test('an unknown reason code is shown as plain text, not echoed', () => {
  const tip = webPermissionTooltip(normalizeWebPermission(payload(['unknown', '<b>raw</b>'], ['yes', 'kind_asks'])))
  assert.ok(!tip.includes('<b>raw</b>'))
})

test('web search is unknown from settings because the kind of its call is not documented', () => {
  const state = normalizeWebPermission(payload(['no', 'kind_auto_approved'], ['unknown', 'kind_unproven']))
  assert.equal(webPermissionLine(state), 'KiroCrew asks before each web call: fetch no · search unknown')
  assert.match(webPermissionTooltip(state), /Search: KiroCrew does not document which kind a web search call carries/)
})

test('observed calls answer an unknown, are marked observed, and never silently override settings', () => {
  const base = normalizeWebPermission(payload(['no', 'kind_auto_approved'], ['unknown', 'kind_unproven']))
  const state = withObservedWebCalls(base, { fetch: { asks: 'no', asked: 0, auto: 2 }, search: { asks: 'yes', asked: 3, auto: 0 } })
  assert.equal(webPermissionLine(state), 'KiroCrew asks before each web call: fetch no · search yes (observed)')
  assert.match(webPermissionTooltip(state), /Search: observed 3 calls that asked first/)
  assert.match(webPermissionTooltip(state), /Fetch: KiroCrew lists this kind as read-only/)
  const auto = withObservedWebCalls(base, { fetch: null, search: { asks: 'no', asked: 0, auto: 1 } })
  assert.equal(webPermissionLine(auto), 'KiroCrew asks before each web call: fetch no · search no (observed)')
  assert.match(webPermissionTooltip(auto), /Search: observed 1 call that ran without asking/)
  // Settings say "no", but a call was seen asking: the two disagree, so the answer is unknown.
  const clash = withObservedWebCalls(base, { fetch: { asks: 'yes', asked: 1, auto: 0 }, search: null })
  assert.equal(webPermissionLine(clash), 'KiroCrew asks before each web call: fetch unknown (observed) · search unknown')
  assert.match(webPermissionTooltip(clash), /Fetch: KiroCrew's settings and the observed calls disagree/)
  const mixed = withObservedWebCalls(base, { fetch: null, search: { asks: 'unknown', asked: 1, auto: 1 } })
  assert.equal(webPermissionLine(mixed), 'KiroCrew asks before each web call: fetch no · search unknown (observed)')
  assert.match(webPermissionTooltip(mixed), /Search: observed calls both asked first and ran without asking/)
  assert.equal(webPermissionLine(withObservedWebCalls(base, null)), webPermissionLine(base))
  assert.equal(webPermissionLine(withObservedWebCalls(base, { fetch: { asks: 'maybe' }, search: 'x' })), webPermissionLine(base))
  assert.match(webPermissionTooltip(state), /marked \(observed\) come from the web calls listed under Web activity/)
})

test('the built bundle carries the probe line and its source (no esbuild drift)', () => {
  const dist = read('ui/dist/index.mjs')
  for (const marker of ['// src/web-permission.mjs', 'function normalizeWebPermission(', 'function webPermissionLine(',
    'function webPermissionTooltip(', 'function withObservedWebCalls(', '"/api/apps/venture-control/permission-probe"',
    'api.get(WEB_PERMISSION_PATH)', 'title: webPermissionTooltip(webAnswer)', 'webPermissionLine(webAnswer)',
    'kind_unproven: "KiroCrew does not document which kind a web search call carries']) assert.ok(dist.includes(marker), marker)
  const src = read('ui/src/ControlOverview.tsx')
  for (const marker of ["from './web-permission.mjs'", 'api.get(WEB_PERMISSION_PATH)', 'title={webPermissionTooltip(webAnswer)}',
    '{webPermissionLine(webAnswer)}']) assert.ok(src.includes(marker), marker)
  // The bundle's copy of the module says the same words as the source.
  const module = read('ui/src/web-permission.mjs')
  for (const phrase of ['KiroCrew asks before each web call: ', 'KiroCrew’s own permission settings', 'trust or YOLO',
    'KiroCrew does not document which kind a web search call carries', "KiroCrew's settings and the observed calls disagree",
    'come from the web calls listed under Web activity']) {
    assert.ok(module.includes(phrase), 'src: ' + phrase)
    assert.ok(dist.includes(phrase) || dist.includes(phrase.replace('’', '\\u2019')), 'dist: ' + phrase)
  }
})
