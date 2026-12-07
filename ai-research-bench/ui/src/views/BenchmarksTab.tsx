import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useEffect, useRef, useState } from 'react'
import { API, campaignScore, fmtPct, receiptTitle, receiptTrack, receiptVerdict, type CampaignComparison, type FusionReceipt, type FusionReceipts, type Json } from '../api'

interface Props {
  activeProject: string
  campaignName?: string
  workerOnline: boolean
}

type SubView = 'matrix' | 'runner' | 'traces'
const RECEIPT_TRACKS = [
  { key: 'all', label: 'All tracks' }, { key: 'agent_track', label: 'Agent' }, { key: 'weight_track', label: 'Weight' },
] as const
const BENCHMARK_VIEWS: ReadonlyArray<{ key: SubView; label: string }> = [
  { key: 'matrix', label: 'Scorecards' }, { key: 'runner', label: 'Suite runner' }, { key: 'traces', label: 'Traces' },
]

function Verdict({ receipt }: { receipt: FusionReceipt }) {
  const outcome = receipt.verdict ?? receipt.mcnemar_verdict ?? receipt.mcnemar_gate
  return <Badge variant={outcome === 'PASS' ? 'ok' : 'muted'}>{receiptVerdict(outcome)}</Badge>
}

function Provenance({ receipt }: { receipt: FusionReceipt }) {
  return <details>
    <summary>Provenance</summary>
    <div className="bb-mono bb-path">Commit {String(receipt.git_sha ?? 'unknown')}<br />Review {String(receipt.occamy_verdict ?? 'unknown')}</div>
    {typeof receipt.candidate_id === 'string' && <p className="bb-mono bb-path">{receipt.candidate_id}</p>}
    {typeof receipt.reason === 'string' && <p>{receipt.reason}</p>}
  </details>
}

function samples(receipt: FusionReceipt): string {
  return String(receipt.n_samples ?? receipt.n ?? receipt.sample_size ?? 'Unknown')
}

export default function BenchmarksTab({ activeProject, campaignName, workerOnline }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [track, setTrack] = useState('all')
  const [allCampaigns, setAllCampaigns] = useState(false)
  const [offset, setOffset] = useState(0)
  const [ledger, setLedger] = useState<FusionReceipts | null>(null)
  const [ledgerError, setLedgerError] = useState<string | null>(null)
  const [revision, setRevision] = useState(0)
  const [sub, setSub] = useState<SubView>('matrix')
  const [comparison, setComparison] = useState<CampaignComparison | null>(null)
  const [suites, setSuites] = useState<Json[]>([])
  const [traces, setTraces] = useState<Json[]>([])
  const [pelican, setPelican] = useState<Json | null>(null)
  const [model, setModel] = useState<Json | null>(null)
  const [suite, setSuite] = useState('gsm8k')
  const [limit, setLimit] = useState(10)
  const [liveEval, setLiveEval] = useState(false)
  const [running, setRunning] = useState(false)
  const [runResult, setRunResult] = useState<Json | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let current = true
    setLoading(true)
    const client = apiRef.current
    const scope = `project=${encodeURIComponent(activeProject)}`
    void Promise.allSettled([
      client.get<CampaignComparison>(`${API}/benchmarks/comparison?${scope}`),
      client.get<{ suites: Json[] }>(`${API}/benchmarks/15`),
      client.get<{ traces: Json[] }>(`${API}/benchmarks/traces?${scope}&limit=30`),
      client.get<Json>(`${API}/pelican`),
      client.get<{ models: Json[] }>(`${API}/models?${scope}`),
    ]).then(([scores, catalog, traceResult, showcase, inventory]) => {
      if (!current) return
      setComparison(scores.status === 'fulfilled' ? scores.value : null)
      setSuites(catalog.status === 'fulfilled' ? catalog.value.suites : [])
      setTraces(traceResult.status === 'fulfilled' ? traceResult.value.traces : [])
      setPelican(showcase.status === 'fulfilled' ? showcase.value : null)
      setModel(inventory.status === 'fulfilled' ? inventory.value.models.find(row => row.weights_status === 'weights_ready') ?? null : null)
      const failed = [scores, catalog, traceResult, inventory].some(result => result.status === 'rejected')
      setLoadError(failed ? 'Some campaign benchmark data could not be loaded.' : null)
      setLoading(false)
    })
    return () => { current = false }
  }, [activeProject, revision])

  useEffect(() => {
    let current = true
    const query = new URLSearchParams({ limit: '20', offset: String(offset), order: 'latest' })
    if (!allCampaigns) query.set('project', activeProject)
    if (track !== 'all') query.set('track', track)
    setLedger(null)
    setLedgerError(null)
    void apiRef.current.get<FusionReceipts>(`${API}/fusion/receipts?${query}`).then(
      data => { if (current) setLedger(data) },
      err => { if (current) setLedgerError(err instanceof Error ? err.message : String(err)) },
    )
    return () => { current = false }
  }, [track, offset, revision, activeProject, allCampaigns])

  async function runFlight() {
    setRunning(true)
    setError(null)
    setRunResult(null)
    try {
      const res = await api.post(`${API}/benchmarks/run`, { project_id: activeProject, suite, limit, live: liveEval })
      setRunResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setRunning(false)
    }
  }

  const rows = comparison?.rows ?? []
  const pelicanModels: Json[] = pelican?.models ?? []

  return (
    <div className="bb-stack">
      <div className="bb-between">
        <nav className="bb-section-nav" aria-label="Benchmark views">
          {BENCHMARK_VIEWS.map(({ key, label }) => (
            <button type="button" key={key} aria-current={sub === key ? 'page' : undefined} onClick={() => setSub(key)}>{label}</button>
          ))}
        </nav>
        <Btn onClick={() => setRevision(value => value + 1)}>Refresh benchmarks</Btn>
      </div>
      {loadError && <p className="bb-muted" role="status">{loadError}</p>}

      {sub === 'matrix' && <Card>
        <CardTitle>Campaign scorecards</CardTitle>
        {comparison?.source && <p className="bb-muted">Source {comparison.source}{comparison.n_per_suite ? ` · ${comparison.n_per_suite} samples per suite` : ''}</p>}
        {loading && !comparison ? <p role="status">Loading campaign scores…</p>
          : !comparison ? <EmptyState title="Campaign scores unavailable" />
          : rows.length === 0 ? <EmptyState title="No comparison scores recorded for this campaign" /> : <>
          <div className="bb-table-wrap bb-campaign-receipt-table">
            <table className="bb-table">
              <thead><tr><th>Suite</th><th>Base</th><th>Candidate</th><th>Samples</th><th>Change</th></tr></thead>
              <tbody>{rows.map(row => <tr key={row.suite}>
                <td>{row.suite}{row.grade_note && <div className="bb-muted">{row.grade_note}</div>}</td>
                <td>{campaignScore(row.base)}</td><td>{campaignScore(row.champion)}</td>
                <td>{row.samples ?? comparison?.n_per_suite ?? '—'}</td>
                <td>{typeof row.delta === 'number' ? `${row.delta > 0 ? '+' : ''}${row.delta.toFixed(1)} pp` : '—'}</td>
              </tr>)}</tbody>
            </table>
          </div>
          <ul className="bb-campaign-receipt-list">{rows.map(row => <li key={row.suite}>
            <strong>{row.suite}</strong>
            {row.grade_note ? <span className="bb-muted">{row.grade_note}</span>
              : <div className="bb-row"><span>Base {campaignScore(row.base)}</span><span>Candidate {campaignScore(row.champion)}</span></div>}
            <span className="bb-muted">{row.samples ?? comparison?.n_per_suite ?? 'Unknown'} samples</span>
          </li>)}</ul>
        </>}
      </Card>}

      {sub === 'runner' && <div className="bb-split">
        <Card>
          <CardTitle>Run a benchmark</CardTitle>
          <p className="bb-muted">{campaignName ?? activeProject}{model?.id ? ` · ${model.id}` : ''}</p>
          <div className="bb-stack">
            <label className="bb-stack">Benchmark suite
              <select className="bb-select" value={suite} onChange={event => setSuite(event.target.value)}>
                {suites.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
              </select>
            </label>
            <label className="bb-stack">Sample limit
              <input className="bb-input" type="number" min={1} max={200} value={limit} onChange={event => setLimit(Number(event.target.value) || 10)} />
            </label>
            <label className="bb-row">
              <input type="checkbox" checked={liveEval} disabled={!workerOnline || !model} onChange={event => setLiveEval(event.target.checked)} />
              Run live{!model ? ' · no compatible checkpoint' : !workerOnline ? ' · worker offline' : ''}
            </label>
            <Btn primary disabled={running || !workerOnline || !suites.length || !Number.isInteger(limit) || limit < 1 || limit > 200 || (liveEval && !model)} onClick={() => void runFlight()}>
              {running ? 'Evaluating…' : liveEval ? 'Run live benchmark' : 'Read cached benchmark'}
            </Btn>
            {error && <p role="alert">{error}</p>}
            {runResult && <p role="status">{runResult.status === 'ok'
              ? `${fmtPct(runResult.accuracy)} (${runResult.passed_samples}/${runResult.evaluated_samples}) · ${runResult.source ?? 'source unavailable'}`
              : runResult.message || runResult.error || runResult.status}</p>}
          </div>
        </Card>
        <Card>
          <CardTitle>Shared suite catalog</CardTitle>
          <ul className="bb-stack" style={{ paddingInlineStart: 18 }}>
            {suites.map(row => <li key={row.id}><button type="button" className={`bb-chip${suite === row.id ? ' active' : ''}`} aria-pressed={suite === row.id} onClick={() => setSuite(row.id)}>{row.name}</button></li>)}
          </ul>
        </Card>
      </div>}

      {sub === 'traces' && <div className="bb-grid-2">
        <Card>
          <CardTitle>Campaign traces</CardTitle>
          {loading && !traces.length ? <p role="status">Loading campaign traces…</p>
            : !traces.length ? <EmptyState title="No sample traces recorded for this campaign" /> : <div className="bb-stack">
            {traces.slice(0, 25).map((trace, index) => {
              const passed = trace.passed ?? trace.is_correct ?? trace.is_passed
              const expected = trace.expected ?? trace.reference_answer ?? trace.target
              return <details key={index}>
                <summary>{trace.suite || 'Unknown suite'} · {typeof passed === 'boolean' ? (passed ? 'Passed' : 'Failed') : 'Outcome unrecorded'}</summary>
                <p className="bb-path">{String(trace.prompt || '').slice(0, 240)}</p>
                {expected != null && <p className="bb-path">Expected {String(expected).slice(0, 160)}</p>}
              </details>
            })}
          </div>}
        </Card>
        <Card>
          <CardTitle>Shared Pelican showcase</CardTitle>
          {!pelicanModels.length ? <EmptyState title="No showcase reports recorded" /> : <div className="bb-stack">
            {pelicanModels.map((row, index) => <div key={index} className="bb-path">
              <strong>{row.model || row.model_name || `Model ${index + 1}`}</strong>
              <div className="bb-muted">Structural {row.structural_score ?? '—'} · Perceptual {row.perceptual_score ?? '—'} · Rigor {row.visual_rigor_score ?? '—'}</div>
            </div>)}
          </div>}
        </Card>
      </div>}

      <Card>
        <div className="bb-between">
          <CardTitle>{allCampaigns ? 'Shared evaluation receipts' : 'Campaign and related model receipts'}</CardTitle>
          <div className="bb-row">
            <button type="button" className={`bb-chip${allCampaigns ? ' active' : ''}`} aria-pressed={allCampaigns}
              onClick={() => { setAllCampaigns(value => !value); setOffset(0) }}>All campaigns</button>
            <div className="bb-section-nav" role="group" aria-label="Receipt track">
              {RECEIPT_TRACKS.map(({ key, label }) => (
                <button type="button" key={key} aria-pressed={track === key} onClick={() => { setTrack(key); setOffset(0) }}>{label}</button>
              ))}
            </div>
          </div>
        </div>
        {ledgerError ? <p className="bb-muted" role="status">Could not load receipts. {ledgerError}</p>
          : !ledger ? <p className="bb-muted" role="status">Loading receipts…</p>
          : ledger.status !== 'available' ? <p className="bb-muted">Receipt ledger unavailable.</p>
          : ledger.receipts.length === 0 ? <EmptyState title="No receipts match these filters" />
          : <>
            <div className="bb-table-wrap bb-campaign-receipt-table">
              <table className="bb-table">
                <thead><tr><th>Evaluation</th><th>Track</th><th>Outcome</th><th>Samples</th><th>Evidence</th></tr></thead>
                <tbody>{ledger.receipts.map((receipt, index) => (
                  <tr key={String(receipt.receipt_id ?? offset + index)}>
                    <td>{receiptTitle(receipt, `Receipt ${offset + index + 1}`)}
                      {receipt.campaign_match === 'model' && <div className="bb-muted">Related model</div>}
                    </td>
                    <td>{receiptTrack(receipt.track)}</td><td><Verdict receipt={receipt} /></td><td>{samples(receipt)}</td>
                    <td><Provenance receipt={receipt} /></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
            <ul className="bb-campaign-receipt-list">{ledger.receipts.map((receipt, index) => (
              <li key={String(receipt.receipt_id ?? offset + index)}>
                <strong>{receiptTitle(receipt, `Receipt ${offset + index + 1}`)}</strong>
                <div className="bb-row"><Verdict receipt={receipt} /><span>{samples(receipt)} samples</span></div>
                <div className="bb-muted">{receiptTrack(receipt.track)}{receipt.campaign_match === 'model' ? ' · Related model' : ''}</div>
                <Provenance receipt={receipt} />
              </li>
            ))}</ul>
          </>}
        {ledger?.status === 'available' && ledger.total > 0 && (
          <div className="bb-between bb-pagination">
            <span className="bb-muted">{offset + 1}–{Math.min(offset + ledger.receipts.length, ledger.total)} of {Math.min(ledger.total, 1000)}{ledger.total > 1000 ? ' most recent' : ''}</span>
            <div className="bb-row">
              <Btn disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 20))}>Previous</Btn>
              <Btn disabled={offset + 20 >= Math.min(ledger.total, 1000)} onClick={() => setOffset(offset + 20)}>Next</Btn>
            </div>
          </div>
        )}
      </Card>
    </div>
  )
}
