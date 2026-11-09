import test from 'node:test'; import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { parseBody, failure } from '../src/native-records.mjs'

const root = new URL('../../', import.meta.url)
const read = (path) => readFileSync(new URL(path, root), 'utf8')

test('plain-text owner refusals are reported as text, not a JSON parse error', () => {
  assert.throws(() => parseBody(403, 'Venture is disabled'), /HTTP 403: Venture is disabled/)
  assert.throws(() => parseBody(503, ''), /HTTP 503: empty response/)
  assert.deepEqual(parseBody(200, '{"status":"live"}'), { status: 'live' })
})

test('a failed scenario read is never reported as a success', () => {
  assert.equal(failure(false, 503, { status: 'unavailable', error: 'stored scenario derivation differs: months' }, 'live'),
    'stored scenario derivation differs: months')
  assert.equal(failure(true, 200, { status: 'unavailable' }, 'live'), 'HTTP 200')
  assert.equal(failure(true, 200, { status: 'live' }, 'live'), null)
})

test('a rejected save shows the server reason, not a property-access error', () => {
  assert.equal(failure(false, 400, { status: 'rejected', error: 'supply 1–20 explicit assumptions' }, 'saved-and-read-back'),
    'supply 1–20 explicit assumptions')
  assert.equal(failure(true, 201, { status: 'saved-and-read-back', artifact: { slug: 'x' } }, 'saved-and-read-back'), null)
})

test('the built bundle carries the same fixes as the source (no esbuild drift)', () => {
  const dist = read('ui/dist/index.mjs')
  for (const marker of ['function parseBody(', 'function failure(', 'parseBody(response.status, await response.text())',
    'failure(response.ok, response.status, saved, "saved-and-read-back")', 'failure(r.ok, r.status, value, "live")',
    'const unknown = readback2 === "unavailable" || readback2 === "connecting"']) assert.ok(dist.includes(marker), marker)
  assert.ok(!dist.includes('await response.json()') && !dist.includes('await r.json()'))
  assert.ok(!dist.includes('readback2 === "unavailable" ? "unknown"'))
  const src = read('ui/src/ControlOverview.tsx')
  assert.ok(!src.includes("readback === 'unavailable' ? 'unknown'"))
  // App renders the one page header; the Overview tab must not add a second one.
  assert.ok(!/\bPageHeader\b/.test(src) && !dist.includes('jsx(PageHeader, { title: "Venture", subtitle: "One package \\xB7 app-scoped'))
})

test('the bundle embeds every shipped agent, so a materialized one is never "undeclared"', () => {
  const manifest = JSON.parse(read('app.json'))
  const index = JSON.parse(read('company/suite-display-index.v2.json'))
  const dist = read('ui/dist/index.mjs')
  const embedded = [...dist.matchAll(/^\s+agentId: "([a-z0-9-]+)",$/gm)].map((m) => m[1])
  const shipped = manifest.agents.map((path) => JSON.parse(read(path)).name)
  assert.deepEqual(new Set(embedded), new Set(shipped))
  assert.deepEqual(embedded, index.agents.map((row) => row.agentId))
  const sha = [...dist.matchAll(/sourceSha256: "([0-9a-f]{64})"/g)].map((m) => m[1])
  assert.deepEqual(sha, index.agents.map((row) => row.sourceSha256))
})
