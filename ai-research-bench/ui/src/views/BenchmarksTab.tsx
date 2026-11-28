import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, fmtPct, type FusionReceipts, type Json } from '../api'

interface Props {
  activeProject: string
  workerOnline: boolean
}

type SubView = 'matrix' | 'runner' | 'traces'

export default function BenchmarksTab({ activeProject, workerOnline }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [track, setTrack] = useState('all')
  const [offset, setOffset] = useState(0)
  const [ledger, setLedger] = useState<FusionReceipts | null>(null)
  const [ledgerError, setLedgerError] = useState<string | null>(null)
  const [sub, setSub] = useState<SubView>('matrix')
  const [comparison, setComparison] = useState<Json | null>(null)
  const [suites, setSuites] = useState<Json[]>([])
  const [traces, setTraces] = useState<Json[]>([])
  const [pelican, setPelican] = useState<Json | null>(null)
  const [suite, setSuite] = useState('gsm8k')
  const [candidate, setCandidate] = useState(activeProject || 'qwen2-0.5b-abliterated')
  const [limit, setLimit] = useState(10)

  useEffect(() => {
    if (activeProject) setCandidate(activeProject)
  }, [activeProject])
  const [liveEval, setLiveEval] = useState(false)
  const [running, setRunning] = useState(false)
  const [runResult, setRunResult] = useState<Json | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const client = apiRef.current
      const [comp, s15, tr, pel] = await Promise.all([
        client.get(`${API}/benchmarks/comparison?project=${encodeURIComponent(activeProject)}`),
        client.get(`${API}/benchmarks/15`),
        client.get(`${API}/benchmarks/traces?limit=30`),
        client.get(`${API}/pelican`),
      ])
      setComparison(comp)
      setSuites(s15?.suites ?? [])
      setTraces(tr?.traces ?? [])
      setPelican(pel)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }, [activeProject])

  useEffect(() => {
    void load()
  }, [load])

  useEffect(() => {
    let current = true
    const query = new URLSearchParams({ limit: '20', offset: String(offset) })
    if (track !== 'all') query.set('track', track)
    setLedger(null)
    apiRef.current.get<FusionReceipts>(`${API}/fusion/receipts?${query}`).then((data) => {
      if (current) { setLedger(data); setLedgerError(null) }
    }).catch((err) => { if (current) { setLedger(null); setLedgerError(err instanceof Error ? err.message : String(err)) } })
    return () => { current = false }
  }, [track, offset])

  async function runFlight() {
    setRunning(true)
    setError(null)
    try {
      const res = await api.post(`${API}/benchmarks/run`, {
        suite,
        candidate,
        limit,
        live: liveEval && workerOnline,
      })
      setRunResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setRunning(false)
    }
  }

  const rows: Json[] = comparison?.rows ?? []
  const pelicanModels: Json[] = pelican?.models ?? []

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <Card>
        <div className="bb-between"><div><CardTitle>Evaluation Receipt Ledger</CardTitle><div className="bb-muted bb-mono">eval_receipt_v1.jsonl · paired McNemar gate · n=150</div></div><SegmentedControl value={track} onChange={(v) => { setTrack(v); setOffset(0) }} segments={[{ key: 'all', label: 'All' }, { key: 'agent', label: 'Agent Track' }, { key: 'weight', label: 'Weight Track' }]} /></div>
        {ledgerError ? <p className="bb-muted">Ledger unavailable: {ledgerError}</p> : !ledger ? <p className="bb-muted">Loading ledger…</p> : ledger.status !== 'available' ? <p className="bb-muted">Ledger status: {ledger.status}</p> : ledger.receipts.length === 0 ? <EmptyState title="No receipts found" /> : <div className="bb-table-wrap"><table className="bb-table"><thead><tr><th>Receipt</th><th>Track</th><th>McNemar Gate · n=150</th><th>Provenance</th></tr></thead><tbody>{ledger.receipts.map((r, i) => <tr key={offset + i}><td>{String(r.run_id ?? r.id ?? r.timestamp ?? `Receipt ${offset + i + 1}`)}</td><td><Badge variant="muted">{String(r.track ?? 'unknown')}</Badge></td><td><Badge variant="muted">{String(r.mcnemar_verdict ?? r.mcnemar_gate ?? 'unknown')} · n={String(r.n ?? r.sample_size ?? 'unknown')}</Badge></td><td><details><summary>View provenance</summary><div className="bb-mono">git_sha: {String(r.git_sha ?? 'unknown')}<br />occamy_verdict: {String(r.occamy_verdict ?? 'unknown')}</div></details></td></tr>)}</tbody></table></div>}
        {ledger?.status === 'available' && <div className="bb-between bb-pagination"><span className="bb-muted">{ledger.total ? `${offset + 1}–${Math.min(offset + ledger.receipts.length, ledger.total)} of ${ledger.total}` : '0 receipts'}</span><div className="bb-row"><Btn disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 20))}>Previous</Btn><Btn disabled={offset + 20 >= ledger.total} onClick={() => setOffset(offset + 20)}>Next</Btn></div></div>}
      </Card>
      <div className="bb-between">
        <SegmentedControl
          value={sub}
          onChange={(v) => setSub(v as SubView)}
          segments={[
            { key: 'matrix', label: 'Scorecard Matrix' },
            { key: 'runner', label: `Suite Runner (${suites.length})` },
            { key: 'traces', label: `Traces (${traces.length}) & Pelican` },
          ]}
        />
        <Btn onClick={() => void load()}>Refresh</Btn>
      </div>

      {error && (
        <Card>
          <Badge variant="warn">error</Badge> {error}
        </Card>
      )}

      {sub === 'matrix' && (
        <Card>
          <div className="bb-between" style={{ marginBottom: 10 }}>
            <div>
              <CardTitle>Scorecard Matrix · {activeProject}</CardTitle>
              <div className="bb-muted">
                n/suite: {comparison?.n_per_suite ?? 'unknown'} · Baseline: {comparison?.has_baseline ? 'Same-Class Present' : 'absent'} · Head-to-Head: {comparison?.has_head_to_head ? 'present' : 'absent'}
              </div>
            </div>
          </div>
          {rows.length === 0 ? (
            <EmptyState title="No comparison scorecard on disk for this project" />
          ) : (
            <div className="bb-table-wrap">
              <table className="bb-table">
                <thead>
                  <tr>
                    <th>Suite</th>
                    <th>Category</th>
                    <th>Base</th>
                    <th>Champion</th>
                    <th>Delta</th>
                    <th>McNemar Gate</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.suite}>
                      <td>{r.suite}</td>
                      <td className="bb-mono">{r.category}</td>
                      <td className="bb-mono">{fmtPct(r.base)}</td>
                      <td className="bb-mono">{fmtPct(r.champion)}</td>
                      <td className="bb-mono">
                        {r.delta != null ? `${Number(r.delta) >= 0 ? '+' : ''}${Number(r.delta).toFixed(1)}%` : 'unknown'}
                      </td>
                      <td className="bb-mono">
                        <Badge variant={r.mcnemar_p != null && Number(r.mcnemar_p) < 0.05 ? 'ok' : 'muted'}>
                          {r.mcnemar_p != null ? `p=${Number(r.mcnemar_p).toFixed(4)}` : 'untested'}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {sub === 'runner' && (
        <div className="bb-split">
          <Card>
            <CardTitle>Ground-Truth Flight Runner</CardTitle>
            <div className="bb-muted" style={{ marginBottom: 12 }}>
              Requires the MLX Worker online. Uncached suites return explicit cache_miss (zero synthetic samples).
            </div>
            <div style={{ display: 'grid', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
                Candidate
                <select className="bb-select" value={candidate} onChange={(e) => setCandidate(e.target.value)}>
                  <option value={activeProject}>{activeProject} (active campaign)</option>
                  <option value="qwen2-0.5b-abliterated">qwen2-0.5b-abliterated</option>
                  <option value="gemma4_base">gemma4_base</option>
                </select>
              </label>
              <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
                Benchmark Suite
                <select className="bb-select" value={suite} onChange={(e) => setSuite(e.target.value)}>
                  {suites.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.category})
                    </option>
                  ))}
                </select>
              </label>
              <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
                Sample Limit
                <input
                  className="bb-input bb-mono"
                  type="number"
                  min={1}
                  max={200}
                  value={limit}
                  onChange={(e) => setLimit(Number(e.target.value) || 10)}
                />
              </label>
              <label className="bb-row" style={{ fontSize: 12 }}>
                <input
                  type="checkbox"
                  checked={liveEval}
                  disabled={!workerOnline}
                  onChange={(e) => setLiveEval(e.target.checked)}
                />
                Run live on MLX worker (requires online) {!workerOnline ? '— worker offline' : ''}
              </label>
              <Btn primary disabled={running || !workerOnline} onClick={() => void runFlight()}>
                {running ? 'Evaluating…' : workerOnline ? 'Run Verification Flight' : 'Start MLX Worker in Overview'}
              </Btn>
            </div>
            {runResult && (
              <div style={{ marginTop: 12 }}>
                <Badge variant={runResult.status === 'ok' ? 'ok' : 'warn'}>{runResult.status}</Badge>
                <div className="bb-mono" style={{ marginTop: 6, fontSize: 12 }}>
                  {runResult.status === 'ok'
                    ? `${fmtPct(runResult.accuracy)} (${runResult.passed_samples}/${runResult.evaluated_samples})${runResult.latency_ms != null ? ` · ${runResult.latency_ms} ms` : ''}${runResult.source ? ` · ${runResult.source}` : ''}`
                    : runResult.message || runResult.error || 'No cached samples'}
                </div>
              </div>
            )}
          </Card>

          <Card>
            <CardTitle>15 Integrated Evaluation Suites</CardTitle>
            <div className="bb-grid-4" style={{ marginTop: 10 }}>
              {suites.map((s) => (
                <div
                  key={s.id}
                  style={{
                    border: '1px solid var(--border, rgba(128,128,128,0.22))',
                    borderRadius: 10,
                    padding: 10,
                    display: 'grid',
                    gap: 4,
                  }}
                >
                  <div className="bb-between">
                    <strong style={{ fontSize: 13 }}>{s.name}</strong>
                    <Badge variant="muted">{s.default_samples}n</Badge>
                  </div>
                  <div className="bb-muted">{s.category}</div>
                  <Btn onClick={() => setSuite(s.id)}>Select</Btn>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {sub === 'traces' && (
        <div className="bb-grid-2">
          <Card>
            <CardTitle>Raw .jsonl Evaluation Traces ({traces.length})</CardTitle>
            {traces.length === 0 ? (
              <EmptyState title="No .jsonl sample traces found" />
            ) : (
              <div className="bb-table-wrap" style={{ marginTop: 10 }}>
                <table className="bb-table">
                  <thead>
                    <tr>
                      <th>Suite</th>
                      <th>Prompt</th>
                      <th>Expected</th>
                      <th>Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {traces.slice(0, 25).map((t, i) => (
                      <tr key={i}>
                        <td className="bb-mono">{t.suite || 'unknown'}</td>
                        <td>{String(t.prompt || '').slice(0, 90)}</td>
                        <td className="bb-mono">{String(t.expected || '').slice(0, 30)}</td>
                        <td>
                          <Badge variant={t.passed ? 'ok' : 'warn'}>{t.passed ? 'PASS' : 'FAIL'}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          <Card>
            <CardTitle>Pelican Spatial Geometry Showcase</CardTitle>
            {pelicanModels.length === 0 ? (
              <EmptyState title="No Pelican showcase reports found" />
            ) : (
              <div className="bb-table-wrap" style={{ marginTop: 10 }}>
                <table className="bb-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Structural</th>
                      <th>Perceptual</th>
                      <th>Rigor</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pelicanModels.map((m, i) => (
                      <tr key={i}>
                        <td>{m.model || m.model_name || `Model ${i + 1}`}</td>
                        <td className="bb-mono">{m.structural_score ?? 'unknown'}</td>
                        <td className="bb-mono">{m.perceptual_score ?? 'unknown'}</td>
                        <td className="bb-mono">{m.visual_rigor_score ?? 'unknown'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
