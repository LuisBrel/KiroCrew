import { useCallback, useEffect, useRef, useState } from 'react'
import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, PageHeader } from '@kirocrew/app-sdk/ui'
import ControlOverview, { TOTAL_AGENTS, readAgents } from './ControlOverview'
import { ApprovalsView, CalendarView, LibraryView, PipelineView, readView } from './BusinessViews'
import { VentureCommandView, VentureComputeView, VentureGrowthView } from './VentureViews'
import { artifactHref, failure, parseBody, readback, recordPath } from './native-records.mjs'
import { viewPath, viewText } from './business-views.mjs'

type Tab = 'overview' | 'command' | 'pipeline' | 'approvals' | 'calendar' | 'library' | 'growth' | 'compute' | 'research' | 'finance' | 'delivery' | 'setup'
type Row = Record<string, any>
type Result = { status: string; items: Row[] | null; origin?: string; observed_at?: string;
  reason?: string; error?: string; total?: number | null; truncated?: boolean; scope?: unknown }
type Read = { result: Result | null; error: string | null; loading: boolean; refresh: () => void }

const base = '/api/apps/venture-control'
const tabs: Array<{ id: Tab; label: string }> = [
  { id: 'overview', label: 'Overview & agents' },
  { id: 'command', label: 'Command' },
  { id: 'pipeline', label: 'Pipeline' },
  { id: 'approvals', label: 'Approvals' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'library', label: 'Library' },
  { id: 'growth', label: 'Growth' },
  { id: 'compute', label: 'Compute' },
  { id: 'research', label: 'Research' },
  { id: 'finance', label: 'Finance' },
  { id: 'delivery', label: 'Tasks & Artifacts' },
  { id: 'setup', label: 'Workspace setup' },
]
const inputClass = 'mt-1 rounded-lg border border-border bg-bg px-3 py-2 text-text w-full'
const buttonClass = 'rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50'
const KNOWLEDGE_PAGE = 50 // the records route reads Knowledge 50 items at a time

function when(value: unknown) {
  if (typeof value !== 'string' || !value) return 'unknown'
  const date = new Date(value)
  return Number.isFinite(date.getTime()) ? date.toLocaleString() : value
}
function hrefFor(slug: unknown) {
  try { return artifactHref(slug) } catch { return null }
}

function useRead(path: string | null): Read {
  const api = useAppApi(), generation = useRef(0)
  const [result, setResult] = useState<Result | null>(null), [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false), [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision((v) => v + 1), [])
  useEffect(() => {
    const id = ++generation.current, abort = new AbortController()
    setResult(null); setError(null); setLoading(Boolean(path))
    if (path) (async () => {
      try {
        const response = await api.raw(path, { method: 'GET', signal: abort.signal, cache: 'no-store' })
        const body = parseBody(response.status, await response.text())
        if (body && body.status === 'rejected') throw new Error(body.error || 'Request rejected')
        const value = readback(body) as Result
        if (id === generation.current && !abort.signal.aborted) setResult(value)
      } catch (e) {
        if (id === generation.current && !abort.signal.aborted) setError(e instanceof Error ? e.message : 'The read failed')
      } finally { if (id === generation.current && !abort.signal.aborted) setLoading(false) }
    })()
    return () => { ++generation.current; abort.abort() }
  }, [api, path, revision])
  return { result, error, loading, refresh }
}

function ReadStatus({ view, empty }: { view: Read; empty: string }) {
  const r = view.result
  let text: any = ''
  if (view.loading) text = 'Reading from KiroCrew…'
  else if (view.error) text = <span className="text-danger">Could not read: {view.error}</span>
  else if (r) {
    if (r.status === 'unavailable') text = <span className="text-danger">Not available: {r.error || 'KiroCrew did not answer'}</span>
    else if (r.status === 'unconfigured') text = r.reason || 'Not set up yet.'
    else if (r.status === 'empty') text = empty
    else {
      const shown = r.items?.length ?? 0
      text = typeof r.total === 'number' && r.total > shown ? `${r.total} in all, ${shown} shown here`
        : `${shown} found` + (r.truncated ? ', first page only' : '')
    }
  }
  return <div role="status" aria-live="polite" className="my-3 text-sm">
    {text}
    {r?.observed_at && !view.loading ? <div className="text-xs text-muted">Read at {when(r.observed_at)}</div> : null}
  </div>
}

function ArtifactTable({ view, empty, onOpen }: { view: Read; empty: string; onOpen?: (slug: string) => void }) {
  const rows = view.result?.items || []
  return <>
    <ReadStatus view={view} empty={empty} />
    {rows.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm">
      <caption className="sr-only">Saved Artifacts</caption>
      <thead><tr className="border-b border-border text-xs text-muted">
        <th scope="col" className="p-2">Name</th><th scope="col" className="p-2">Version</th><th scope="col" className="p-2">Updated</th>
      </tr></thead>
      <tbody>{rows.map((row) => <tr key={row.slug} className="border-b border-border align-top">
        <td className="p-2">
          {hrefFor(row.slug) ? <a className="underline" href={hrefFor(row.slug)!}>{row.name || row.slug}</a> : <span>{row.name || row.slug}</span>}
          {onOpen && row.kind === 'json' ? <button type="button" className={buttonClass + ' ml-2'} onClick={() => onOpen(row.slug)}>Open scenario</button> : null}
          <div className="text-xs text-muted">{row.description || 'No description'}</div>
        </td>
        <td className="p-2">{row.version ?? 'unknown'}</td>
        <td className="whitespace-nowrap p-2">{when(row.updated_at)}</td>
      </tr>)}</tbody>
    </table></div> : null}
  </>
}

function Intro({ children }: { children: any }) {
  return <p className="max-w-3xl text-sm text-muted">{children}</p>
}

function Research() {
  const [slugText, setSlugText] = useState(''), [slug, setSlug] = useState(''), [slugNote, setSlugNote] = useState('')
  const [source, setSource] = useState(''), [page, setPage] = useState(1)
  const artifacts = useRead(recordPath('artifacts', { module: 'research', include_slug: slug }))
  const sources = useRead(recordPath('sources'))
  const knowledge = useRead(source ? recordPath('knowledge', { source_id: source, page: String(page) }) : null)
  const total = knowledge.result?.total
  const include = (e: any) => {
    e.preventDefault()
    const value = slugText.trim()
    if (value && !hrefFor(value)) { setSlugNote('That is not a valid Artifact name. Use lower-case letters, digits and dashes.'); return }
    setSlugNote(''); setSlug(value)
  }
  return <section aria-label="Research" className="space-y-5">
    <h2 className="text-xl font-semibold">Research</h2>
    <Intro>Venture's research roles write their reports as files in your Business folder. This list shows the research
      Artifacts saved in KiroCrew with the <code>venture:research</code> tag. On this KiroCrew agents cannot save Artifacts,
      so these are the ones you saved. A tag only sorts records; it gives no one access.</Intro>
    <form className="flex flex-wrap items-end gap-2" onSubmit={include}>
      <label className="min-w-48 flex-1 text-sm">Also show one Artifact by its exact name
        <input className={inputClass} value={slugText} onChange={(e) => setSlugText(e.target.value)} placeholder="for example market-scan-2026-11" maxLength={200} /></label>
      <button className={buttonClass} type="submit">Show it</button>
      <button className={buttonClass} type="button" onClick={artifacts.refresh}>Refresh</button>
    </form>
    {slugNote ? <p role="alert" className="text-sm text-danger">{slugNote}</p> : null}
    <ArtifactTable view={artifacts} empty="No research Artifacts are saved yet." />
    <hr className="border-border" />
    <h3 className="text-lg font-semibold">Knowledge sources</h3>
    <Intro>Pick one of your KiroCrew Knowledge sources to read its items here. You see what the owner sees: this does not
      show what an agent can find, and an item being in Knowledge does not mean anyone reviewed it.</Intro>
    <ReadStatus view={sources} empty="You have no Knowledge sources yet." />
    <label className="block max-w-xl text-sm">Source
      <select className={inputClass} value={source} onChange={(e) => { setSource(e.target.value); setPage(1) }}>
        <option value="">Choose a source</option>
        {sources.result?.items?.map((row) => <option value={row.id} key={row.id}>{row.name || row.id} ({row.source_type || 'unknown type'})</option>)}
      </select>
    </label>
    {source ? <>
      <ReadStatus view={knowledge} empty="This source has no items." />
      <div className="flex items-center gap-2 text-sm">
        <button type="button" className={buttonClass} disabled={page <= 1 || knowledge.loading} onClick={() => setPage((v) => v - 1)}>Previous page</button>
        <span>Page {page}{total != null ? ` of ${Math.max(1, Math.ceil(total / KNOWLEDGE_PAGE))}` : ''}</span>
        <button type="button" className={buttonClass} disabled={knowledge.loading || total == null || page * KNOWLEDGE_PAGE >= total} onClick={() => setPage((v) => v + 1)}>Next page</button>
      </div>
      <div className="space-y-3">{knowledge.result?.items?.map((row) => <article key={row.id} className="rounded-lg border border-border p-3">
        <h4 className="font-semibold">{row.title || row.id}</h4>
        <p className="whitespace-pre-wrap text-sm">{row.summary || 'No summary.'}</p>
        <div className="text-xs text-muted">Status: {row.status || 'unknown'}</div>
      </article>)}</div>
    </> : null}
  </section>
}

const MONEY_FIELDS = [['opening_cash', 'Cash today'], ['monthly_revenue', 'Revenue per month'], ['monthly_cost', 'Costs per month']] as const

function ScenarioResult({ saved }: { saved: Row }) {
  const s = saved.scenario
  const link = hrefFor(saved.artifact?.slug)
  const cell = 'p-2 text-right tabular-nums'
  return <div className="space-y-3 overflow-x-auto rounded-lg border border-border p-4">
    <h3 className="font-semibold">{s.inputs.name}: forecast, not actuals</h3>
    <dl className="grid gap-3 text-sm sm:grid-cols-3">
      <div><dt className="text-xs text-muted">Net per month</dt><dd className="tabular-nums">{s.inputs.currency} {s.net_monthly}</dd></div>
      <div><dt className="text-xs text-muted">Runway</dt><dd>{s.runway_months != null ? `${s.runway_months} months` : 'Cash does not run out under these assumptions'}</dd></div>
      <div><dt className="text-xs text-muted">Saved as</dt><dd>{link ? <a className="underline" href={link}>{saved.artifact.slug}</a> : saved.artifact?.slug}, version {saved.artifact?.version}</dd></div>
    </dl>
    <p className="text-xs text-muted">How it is worked out: {s.formula}</p>
    <table className="w-full text-sm">
      <caption className="sr-only">Cash by month</caption>
      <thead><tr className="border-b border-border text-xs text-muted"><th scope="col" className="p-2 text-left">Month</th><th scope="col" className={cell}>Revenue</th><th scope="col" className={cell}>Costs</th><th scope="col" className={cell}>Cash</th></tr></thead>
      <tbody>{s.months.map((r: Row) => <tr key={r.month} className="border-b border-border"><td className="p-2">{r.month}</td><td className={cell}>{r.revenue}</td><td className={cell}>{r.cost}</td><td className={cell}>{r.cash}</td></tr>)}</tbody>
    </table>
    {s.limitations.map((x: string) => <p key={x} className="text-xs text-muted">{x}</p>)}
  </div>
}

function SubscriptionLedgerResult({ saved }: { saved: Row }) {
  const l = saved.ledger, cur = l.inputs.currency
  return <div className="space-y-3 rounded-lg border border-border p-4">
    <h3 className="font-semibold">{l.inputs.name}</h3>
    <p className="text-xs text-muted">{l.classification} · {l.active_count} active · {l.limited_count} limited · financial commitment authorized: no</p>
    <div className="grid gap-2 text-sm sm:grid-cols-4">
      <div className="rounded border border-border p-2"><div className="text-xs text-muted">Monthly actual</div><div className="font-semibold">{cur} {l.monthly_actual_total}</div></div>
      <div className="rounded border border-border p-2"><div className="text-xs text-muted">Monthly standard</div><div>{cur} {l.monthly_standard_total}</div></div>
      <div className="rounded border border-border p-2"><div className="text-xs text-muted">Monthly savings</div><div className="font-semibold">{cur} {l.monthly_savings}</div></div>
      <div className="rounded border border-border p-2"><div className="text-xs text-muted">Annual actual</div><div>{cur} {l.annual_actual_total}</div></div>
    </div>
    <table className="w-full border-collapse text-left text-xs">
      <thead><tr className="border-b border-border"><th className="p-2">Service</th><th className="p-2">Cycle</th><th className="p-2">Actual</th><th className="p-2">Monthly eq.</th><th className="p-2">Status</th><th className="p-2">Discount / limit</th><th className="p-2">Renewal</th></tr></thead>
      <tbody>{l.items.map((it: Row, i: number) => <tr key={i} className="border-b border-border"><td className="p-2 font-medium">{it.service}</td><td className="p-2">{it.billing_cycle}</td><td className="p-2">{cur} {it.actual_cost}</td><td className="p-2">{cur} {it.monthly_actual}</td><td className="p-2">{it.status}</td><td className="p-2">{it.discount_note}</td><td className="p-2">{it.renewal_date}</td></tr>)}</tbody>
    </table>
  </div>
}

const EMPTY_SUB_ITEM = { service: '', billing_cycle: 'monthly', standard_cost: '0.00', actual_cost: '0.00', status: 'active', discount_note: '', renewal_date: '' }
const STARTER_SUB_ITEMS = [
  { service: 'AWS Route 53 Hosted Zone (luismachado.dev)', billing_cycle: 'monthly', standard_cost: '0.50', actual_cost: '0.50', status: 'active', discount_note: 'fixed DNS zone', renewal_date: 'monthly' },
  { service: 'AWS Route 53 Domain (luismachado.dev)', billing_cycle: 'annual', standard_cost: '17.00', actual_cost: '17.00', status: 'active', discount_note: 'auto-renew', renewal_date: '2027-12-03' },
  { service: 'Google AI / Gemini Student Deal', billing_cycle: 'monthly', standard_cost: '19.99', actual_cost: '0.00', status: 'active', discount_note: 'student discount (verify expiry)', renewal_date: 'unknown' },
  { service: 'Limited AI / IDE Subscription', billing_cycle: 'monthly', standard_cost: '0.00', actual_cost: '0.00', status: 'limited', discount_note: 'limited tier — enter actual price', renewal_date: 'unknown' },
]

function Finance() {
  const api = useAppApi(), mounted = useRef(true), operation = useRef(0)
  const records = useRead(recordPath('artifacts', { module: 'finance' }))
  const [fields, setFields] = useState({ name: '', currency: '', opening_cash: '', monthly_revenue: '', monthly_cost: '', months: 12, assumptions: '', sources: '' })
  const [subName, setSubName] = useState(''), [subCurrency, setSubCurrency] = useState('USD'), [subNotes, setSubNotes] = useState('')
  const [subItems, setSubItems] = useState<Array<typeof EMPTY_SUB_ITEM>>([{ ...EMPTY_SUB_ITEM }])
  const [pending, setPending] = useState(false), [notice, setNotice] = useState(''), [scenario, setScenario] = useState<Row | null>(null), [ledger, setLedger] = useState<Row | null>(null)
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; ++operation.current } }, [])
  const change = (key: string, value: string | number) => setFields((v) => ({ ...v, [key]: value }))
  const lines = (text: string) => text.split('\n').map((x) => x.trim()).filter(Boolean)
  const updateSubItem = (idx: number, key: string, value: string) => setSubItems((list) => list.map((it, i) => i === idx ? { ...it, [key]: value } : it))
  const loadStarter = () => {
    setSubName('Infra & Subscriptions Ledger'); setSubCurrency('USD')
    setSubNotes('Owner-entered draft; verify actual billing amounts in AWS & provider consoles.')
    setSubItems(STARTER_SUB_ITEMS.map((x) => ({ ...x })))
  }
  const submit = async (e: any) => {
    e.preventDefault(); if (pending) return
    const op = ++operation.current
    setPending(true); setNotice(''); setScenario(null); setLedger(null)
    try {
      const payload = { ...fields, currency: fields.currency.toUpperCase(), assumptions: lines(fields.assumptions), sources: lines(fields.sources) }
      const response = await api.raw(base + '/records/finance/scenarios', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      const saved = parseBody(response.status, await response.text())
      const problem = failure(response.ok, response.status, saved, 'saved-and-read-back')
      if (mounted.current && op === operation.current) {
        if (problem) setNotice('Not saved: ' + problem)
        else { setScenario(saved); setNotice('Saved and read back: ' + saved.artifact.slug); records.refresh() }
      }
    } catch (e) {
      if (mounted.current && op === operation.current) setNotice('Not confirmed: ' + (e instanceof Error ? e.message : 'the save failed') + '. Check KiroCrew\'s Artifacts before you save again.')
    } finally { if (mounted.current && op === operation.current) setPending(false) }
  }
  const submitSubscriptions = async (e: any) => {
    e.preventDefault(); if (pending) return
    const op = ++operation.current
    setPending(true); setNotice(''); setScenario(null); setLedger(null)
    try {
      const payload = { name: subName, currency: subCurrency.toUpperCase(), items: subItems, notes: lines(subNotes) }
      const response = await api.raw(base + '/records/finance/subscriptions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      const saved = parseBody(response.status, await response.text())
      const problem = failure(response.ok, response.status, saved, 'saved-and-read-back')
      if (mounted.current && op === operation.current) {
        if (problem) setNotice('Not saved: ' + problem)
        else { setLedger(saved); setNotice('Saved and read back: ' + saved.artifact.slug); records.refresh() }
      }
    } catch (e) {
      if (mounted.current && op === operation.current) setNotice('Not confirmed: ' + (e instanceof Error ? e.message : 'the save failed'))
    } finally { if (mounted.current && op === operation.current) setPending(false) }
  }
  const inspect = async (slug: string) => {
    if (pending) return
    const op = ++operation.current
    setNotice('Reading the latest version…'); setScenario(null); setLedger(null)
    try {
      const endpoint = slug.startsWith('venture-finance-subs-') ? '/records/finance/subscriptions/' : '/records/finance/scenarios/'
      const r = await api.raw(base + endpoint + encodeURIComponent(slug), { method: 'GET' })
      const value = parseBody(r.status, await r.text())
      const problem = failure(r.ok, r.status, value, 'live')
      if (mounted.current && op === operation.current) {
        if (problem) setNotice('Not read: ' + problem)
        else {
          if (value?.ledger) setLedger(value); else setScenario(value)
          setNotice('Showing Artifact ' + slug)
        }
      }
    } catch (e) {
      if (mounted.current && op === operation.current) setNotice(e instanceof Error ? e.message : 'The read failed')
    }
  }
  return <section aria-label="Finance" className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xl font-semibold">Finance, costs &amp; subscriptions</h2>
      <button type="button" className={buttonClass} onClick={records.refresh}>Refresh</button>
    </div>
    <Intro>Cash-flow forecasts and recurring cost ledgers saved here are kept as versioned KiroCrew Artifacts. They are owner-entered
      records, not live bank feeds. Venture never connects to a bank, and never buys or pays for anything.</Intro>
    <ArtifactTable view={records} empty="No finance artifacts are saved yet." onOpen={inspect} />
    <details className="rounded-lg border border-border p-4">
      <summary className="cursor-pointer font-semibold">Recurring costs &amp; subscriptions ledger</summary>
      <form onSubmit={submitSubscriptions} className="mt-4 space-y-3">
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm flex-1 min-w-48">Ledger name<input required maxLength={160} className={inputClass} value={subName} onChange={(e) => setSubName(e.target.value)} /></label>
          <label className="text-sm w-28">Currency<input required pattern="[A-Za-z]{3}" maxLength={3} className={inputClass} value={subCurrency} onChange={(e) => setSubCurrency(e.target.value)} /></label>
          <button type="button" className={buttonClass} onClick={loadStarter}>Load starter draft</button>
        </div>
        {subItems.map((it, idx) => <div key={idx} className="grid gap-2 rounded border border-border p-3 sm:grid-cols-4">
          <label className="text-xs sm:col-span-2">Service / domain<input required maxLength={160} className={inputClass} value={it.service} onChange={(e) => updateSubItem(idx, 'service', e.target.value)} /></label>
          <label className="text-xs">Cycle<select className={inputClass} value={it.billing_cycle} onChange={(e) => updateSubItem(idx, 'billing_cycle', e.target.value)}><option value="monthly">monthly</option><option value="annual">annual</option></select></label>
          <label className="text-xs">Status<select className={inputClass} value={it.status} onChange={(e) => updateSubItem(idx, 'status', e.target.value)}><option value="active">active</option><option value="limited">limited</option><option value="paused">paused</option></select></label>
          <label className="text-xs">Standard price<input required inputMode="decimal" pattern="(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?" className={inputClass} value={it.standard_cost} onChange={(e) => updateSubItem(idx, 'standard_cost', e.target.value)} /></label>
          <label className="text-xs">Your actual cost<input required inputMode="decimal" pattern="(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?" className={inputClass} value={it.actual_cost} onChange={(e) => updateSubItem(idx, 'actual_cost', e.target.value)} /></label>
          <label className="text-xs">Discount / limit note<input maxLength={300} className={inputClass} value={it.discount_note} onChange={(e) => updateSubItem(idx, 'discount_note', e.target.value)} /></label>
          <label className="text-xs">Renewal / expiry<input maxLength={64} className={inputClass} value={it.renewal_date} onChange={(e) => updateSubItem(idx, 'renewal_date', e.target.value)} /></label>
        </div>)}
        <div className="flex flex-wrap gap-2">
          <button type="button" className={buttonClass} onClick={() => setSubItems((l) => [...l, { ...EMPTY_SUB_ITEM }])}>Add item</button>
          <button disabled={pending} className={buttonClass} type="submit">{pending ? 'Saving…' : 'Save cost ledger'}</button>
        </div>
        <label className="block text-xs">Notes, one per line<textarea rows={2} maxLength={5000} className={inputClass} value={subNotes} onChange={(e) => setSubNotes(e.target.value)} /></label>
      </form>
    </details>
    <details className="rounded-lg border border-border p-4">
      <summary className="cursor-pointer font-semibold">New cash-flow scenario</summary>
      <form onSubmit={submit} className="mt-4 grid gap-3 sm:grid-cols-2">
        <label className="text-sm">Scenario name<input required maxLength={160} className={inputClass} value={fields.name} onChange={(e) => change('name', e.target.value)} /></label>
        <label className="text-sm">Currency, as a 3-letter code (for example EUR)<input required pattern="[A-Za-z]{3}" maxLength={3} className={inputClass} value={fields.currency} onChange={(e) => change('currency', e.target.value)} /></label>
        {MONEY_FIELDS.map(([key, label]) => <label key={key} className="text-sm">{label}<input required inputMode="decimal" pattern="(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?" title="A number with up to two decimals, for example 1500 or 1500.50" className={inputClass} value={fields[key]} onChange={(e) => change(key, e.target.value)} /></label>)}
        <label className="text-sm">Months to forecast (1 to 120)<input required type="number" min={1} max={120} className={inputClass} value={fields.months} onChange={(e) => change('months', Number(e.target.value))} /></label>
        <label className="text-sm">Assumptions, one per line<textarea required maxLength={20000} rows={4} className={inputClass} value={fields.assumptions} onChange={(e) => change('assumptions', e.target.value)} /></label>
        <label className="text-sm">Sources, one per line (write "owner estimate" where you are guessing)<textarea required maxLength={20000} rows={4} className={inputClass} value={fields.sources} onChange={(e) => change('sources', e.target.value)} /></label>
        <p className="text-xs text-muted sm:col-span-2">Saved as a JSON Artifact with your inputs and the month-by-month result. It is not marked verified and is not published to Knowledge.</p>
        <div className="sm:col-span-2"><button disabled={pending} className={buttonClass} type="submit">{pending ? 'Saving and reading back…' : 'Save scenario'}</button></div>
      </form>
    </details>
    <p role="status" aria-live="polite" className="text-sm">{notice}</p>
    {scenario?.scenario ? <ScenarioResult saved={scenario} /> : null}
    {ledger?.ledger ? <SubscriptionLedgerResult saved={ledger} /> : null}
  </section>
}

function Delivery() {
  const [draft, setDraft] = useState(''), [lane, setLane] = useState('')
  const tasks = useRead(lane ? recordPath('tasks', { lane }) : null)
  const artifacts = useRead(recordPath('artifacts', { module: 'all', session: lane }))
  return <section aria-label="Tasks and Artifacts" className="space-y-4">
    <h2 className="text-xl font-semibold">Tasks & Artifacts</h2>
    <Intro>KiroCrew keeps task runs and Artifacts in its own Tasks & Artifacts tab; this tab only reads them. On this KiroCrew,
      Venture agents cannot start task runs or save Artifacts: they write files in your Business folder, and you start runs
      and save Artifacts yourself.</Intro>
    <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); setLane(draft.trim()) }}>
      <label className="min-w-48 flex-1 text-sm">Lane or session id
        <input className={inputClass} value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={256} aria-describedby="venture-lane-hint" /></label>
      <button className={buttonClass} type="submit">Show tasks</button>
      {lane ? <button className={buttonClass} type="button" onClick={() => { setDraft(''); setLane('') }}>Clear</button> : null}
    </form>
    <p id="venture-lane-hint" className="text-xs text-muted">Copy it from KiroCrew's Tasks & Artifacts tab. A child run can have a different lane from the session that saved its Artifacts.</p>
    {lane ? <>
      <ReadStatus view={tasks} empty="No tasks in this lane." />
      <div className="space-y-2">{tasks.result?.items?.map((r, i) => <div className="rounded-lg border border-border p-3 text-sm" key={r.task_id || r.id || i}>
        <div className="flex flex-wrap items-center gap-2"><strong className="break-all">{r.task_id || r.id}</strong><Badge variant="muted">{r.state ?? 'unknown'}</Badge></div>
        {r.wait_reason ? <p className="mt-1">{r.wait_reason}</p> : null}
        <div className="mt-1 text-xs text-muted">Lane {r.lane} · {r.kind}</div>
      </div>)}</div>
    </> : null}
    <h3 className="text-lg font-semibold">Venture Artifacts{lane ? ' from this session' : ''}</h3>
    <ArtifactTable view={artifacts} empty={lane ? 'No Venture Artifacts from this session.' : 'No Venture Artifacts are saved yet.'} />
  </section>
}

type Check = { state: 'done' | 'todo' | 'unknown' | 'loading' | 'manual'; text: string }
const CHECK_BADGE: Record<Check['state'], [string, string]> = {
  done: ['ok', 'Done'], todo: ['warn', 'To do'], unknown: ['muted', 'Not known'], loading: ['muted', 'Checking'], manual: ['muted', 'You do this'],
}
const checking: Check = { state: 'loading', text: 'Checking…' }

function useSetupChecks() {
  const api = useAppApi()
  const [agents, setAgents] = useState<Check>(checking), [folder, setFolder] = useState<Check>(checking)
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    let live = true
    setAgents(checking); setFolder(checking)
    readAgents(api).then(
      (result) => {
        if (!live) return
        const n = result.agents.length
        setAgents({ state: n === TOTAL_AGENTS ? 'done' : 'todo', text: `KiroCrew has set up ${n} of ${TOTAL_AGENTS} Venture agents.` })
      },
      () => { if (live) setAgents({ state: 'unknown', text: 'The agent list could not be read just now.' }) },
    )
    void readView(api, 'pipeline', viewPath('pipeline')).then((state) => {
      if (!live) return
      if (state.status === 'live' || state.status === 'empty') setFolder({ state: 'done', text: 'Venture can read your Business folder.' })
      else setFolder({ state: state.status === 'unconfigured' || state.status === 'blocked' ? 'todo' : 'unknown', text: viewText('pipeline', state) })
    })
    return () => { live = false }
  }, [api, revision])
  return { agents, folder, refresh: () => setRevision((v) => v + 1) }
}

function Step({ n, title, check, children }: { n: number; title: string; check: Check; children: any }) {
  const [variant, label] = CHECK_BADGE[check.state]
  return <li className="rounded-lg border border-border p-4">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h3 className="font-semibold">{n}. {title}</h3>
      <Badge variant={variant}>{label}</Badge>
    </div>
    {check.state !== 'manual' ? <p className="mt-1 text-sm" role="status">{check.text}</p> : null}
    <div className="mt-2 space-y-2 text-sm text-muted">{children}</div>
  </li>
}

function Setup() {
  const { agents, folder, refresh } = useSetupChecks()
  const manual: Check = { state: 'manual', text: '' }
  return <section aria-label="Workspace setup" className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xl font-semibold">Workspace setup</h2>
      <button type="button" className={buttonClass} onClick={refresh}>Check again</button>
    </div>
    <Intro>First use, in order. The checks only read; nothing on this tab changes anything until you apply the folder plan yourself.</Intro>
    <ol className="space-y-3">
      <Step n={1} title="Agents" check={agents}>
        <p>Enabling the app does not register its agents. Register each one with <code>kirocrew agent create --name &lt;agent&gt; --kiro-agent &lt;agent&gt;</code>, then check <code>kirocrew agent list</code>. The Team view on the first tab shows which roles KiroCrew has set up.</p>
      </Step>
      <Step n={2} title="Folder plan" check={manual}>
        <p>The folder setup page reuses folders you already have and adds Venture and Venture/Conductor where they are missing. It keeps your existing folders, names and chat history, and moves nothing you did not pick. Read the plan, then apply it.</p>
        <a className={buttonClass + ' inline-block text-text'} href={base + '/workspace'} target="_blank" rel="noopener noreferrer">Open folder setup (new tab)</a>
      </Step>
      <Step n={3} title="Business folder" check={folder}>
        <p>Make a folder for your business files, outside every code repository. In KiroCrew's chat folders, set it as the work folder of the Venture folder. The Pipeline, Approvals, Calendar and Library tabs read it; it needs the folder plan from step 2.</p>
      </Step>
      <Step n={4} title="Talk to the conductor" check={manual}>
        <p>Open a normal chat in the Venture/Conductor folder and ask for company setup. The conductor suggests starting <code>operations-admin-lead</code> in Venture/Company for the company-setup checklist, which asks its questions once.</p>
      </Step>
      <Step n={5} title="Reviews before real use" check={manual}>
        <p>Before the first real client message, contract or invoice, have a lawyer, a native speaker and an adviser check the drafts listed in the release notes (<code>docs/RELEASE_STATUS.md</code>).</p>
      </Step>
    </ol>
  </section>
}

export default function App() {
  const [tab, setTab] = useState<Tab>('overview')
  const [ventureSlug, setVentureSlug] = useState<string>('client-services')
  const buttons = useRef<Record<string, HTMLButtonElement | null>>({})
  const openSetup = useCallback(() => setTab('setup'), [])
  const onKey = (event: any) => {
    const index = tabs.findIndex((t) => t.id === tab)
    const next = event.key === 'ArrowRight' ? (index + 1) % tabs.length : event.key === 'ArrowLeft' ? (index - 1 + tabs.length) % tabs.length
      : event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : -1
    if (next < 0) return
    event.preventDefault()
    setTab(tabs[next].id)
    buttons.current[tabs[next].id]?.focus()
  }
  const panel = tab === 'command' ? <VentureCommandView slug={ventureSlug} onSelect={setVentureSlug} onSetup={openSetup} />
    : tab === 'growth' ? <VentureGrowthView slug={ventureSlug} onSelect={setVentureSlug} onSetup={openSetup} />
    : tab === 'compute' ? <VentureComputeView slug={ventureSlug} onSelect={setVentureSlug} onSetup={openSetup} />
    : tab === 'pipeline' ? <PipelineView onSetup={openSetup} /> : tab === 'approvals' ? <ApprovalsView onSetup={openSetup} />
    : tab === 'calendar' ? <CalendarView onSetup={openSetup} /> : tab === 'library' ? <LibraryView onSetup={openSetup} />
    : tab === 'research' ? <Research /> : tab === 'finance' ? <Finance /> : tab === 'delivery' ? <Delivery /> : <Setup />
  return <div className="flex h-full min-h-0 flex-col bg-bg text-text">
    <PageHeader title="Venture" subtitle="Your company: leads, drafts, deadlines, research, money and the team" />
    <div role="tablist" aria-label="Venture sections" onKeyDown={onKey} className="flex flex-wrap gap-2 border-b border-border px-4 pb-3">
      {tabs.map((t) => <button key={t.id} type="button" role="tab" id={'venture-tab-' + t.id} aria-selected={tab === t.id} aria-controls="venture-panel"
        tabIndex={tab === t.id ? 0 : -1} ref={(node) => { buttons.current[t.id] = node }} onClick={() => setTab(t.id)}
        className={buttonClass + (tab === t.id ? ' border-accent bg-bg-hover font-semibold text-accent' : '')}>{t.label}</button>)}
    </div>
    <div id="venture-panel" role="tabpanel" tabIndex={0} aria-labelledby={'venture-tab-' + tab} className="flex-1 min-h-0 overflow-auto">
      {tab === 'overview' ? <ControlOverview /> : <div className="p-4 sm:p-6">{panel}</div>}
    </div>
  </div>
}
