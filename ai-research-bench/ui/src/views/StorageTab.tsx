import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, fmtBytes, fmtNum, type FusionStatus, type HarnessStorage, type LeaseReleaseResult, type Json } from '../api'

export default function StorageTab() {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [fusion, setFusion] = useState<FusionStatus | null>(null)
  const [harness, setHarness] = useState<HarnessStorage | null>(null)
  const [leaseMessage, setLeaseMessage] = useState<string | null>(null)
  const [breakdown, setBreakdown] = useState<Json | null>(null)
  const [diag, setDiag] = useState<Json | null>(null)
  const [dryRunResult, setDryRunResult] = useState<Json | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const client = apiRef.current
      const [st, dg] = await Promise.all([
        client.get(`${API}/storage/breakdown`),
        client.get(`${API}/diagnostics`),
      ])
      const [fs, hs] = await Promise.allSettled([client.get<FusionStatus>(`${API}/fusion/status`), client.get<HarnessStorage>(`${API}/fusion/harness_storage`)])
      setFusion(fs.status === 'fulfilled' ? fs.value : null)
      setHarness(hs.status === 'fulfilled' ? hs.value : null)
      setBreakdown(st)
      setDiag(dg)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function runPrune(dryRun: boolean) {
    setBusy(true)
    setError(null)
    try {
      const res = await api.post(`${API}/storage/prune`, { targets: ['caches', 'tmp'], dry_run: dryRun })
      setDryRunResult(res)
      if (!dryRun) await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  async function releaseLease() {
    if (!window.confirm('Request release of this stale Metal lease? The gateway will verify that release is safe.')) return
    setBusy(true); setLeaseMessage(null)
    try {
      const res = await api.post<LeaseReleaseResult>(`${API}/fusion/lease/release`, { confirm_stale: true })
      setLeaseMessage(res.status)
      await load()
    } catch (err) { setLeaseMessage(err instanceof Error ? err.message : String(err)) } finally { setBusy(false) }
  }

  const detail = diag?.worker?.state === 'online' ? diag.worker.detail : null
  const active = typeof detail?.mlx_active_gb === 'number' ? detail.mlx_active_gb : null
  const dirs: Json[] = breakdown?.directories ?? []
  const totalBytes = Number(breakdown?.total_bytes || 0) || 1

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      {error && (
        <Card>
          <Badge variant="warn">error</Badge> {error}
        </Card>
      )}

      <div className="bb-grid-2">
        <Card><CardTitle>128 GB Unified Memory Co-Residency</CardTitle><div className="bb-muted">Plane 2 active Metal memory shown against 128 GB. Other processes and available headroom are unknown.</div><div className="bb-memory" role="img" aria-label={`Plane 2 active ${active == null ? 'unknown' : `${active} GB`} out of 128 GB`}><div className="bb-memory-fill" style={{ width: `${active == null ? 0 : Math.min(100, Math.max(0, active / 128 * 100))}%` }} /></div><div className="bb-mono bb-muted">Plane 2 PID {diag?.worker?.pid ?? 'unknown'} · Active {fmtNum(active, 2)} GB · Cache {fmtNum(detail?.mlx_cache_gb, 2)} GB · Peak {fmtNum(detail?.mlx_peak_gb, 2)} GB · RSS {fmtNum(detail?.process_rss_mb, 1)} MB</div></Card>
        <Card><div className="bb-between"><CardTitle>metal_lease.json Inspector</CardTitle><Btn disabled={busy || !fusion?.metal_lease} onClick={() => void releaseLease()}>Release Stale Lease…</Btn></div><div className="bb-muted">The gateway verifies staleness before release.</div><pre className="bb-pre">{fusion?.metal_lease ? JSON.stringify(fusion.metal_lease, null, 2) : 'unknown'}</pre>{leaseMessage && <div role="status" className="bb-muted">{leaseMessage}</div>}</Card>
      </div>
      <div className="bb-grid-2">
        <Card><CardTitle>~/.harness/ Storage · Read Only</CardTitle>{!harness ? <EmptyState title="Harness storage unavailable" /> : <div className="bb-table-wrap"><table className="bb-table"><thead><tr><th>Entry</th><th>Status</th><th>Entries</th><th>Size</th></tr></thead><tbody>{harness.entries.map((entry) => <tr key={entry.name}><td className="bb-mono">{entry.name}</td><td>{entry.status}</td><td>{entry.entry_count ?? 'unknown'}</td><td>{fmtBytes(entry.size_bytes)}</td></tr>)}</tbody></table></div>}</Card>

        <Card>
          <div className="bb-between" style={{ marginBottom: 10 }}>
            <div>
              <CardTitle>Engine Disk Footprint</CardTitle>
              <div className="bb-mono bb-muted">Total: {fmtBytes(breakdown?.total_bytes)}</div>
            </div>
            <Btn onClick={() => void load()}>Refresh</Btn>
          </div>
          {dirs.length === 0 ? (
            <EmptyState title="Storage breakdown unavailable" />
          ) : (
            <div style={{ display: 'grid', gap: 8 }}>
              {dirs.map((d) => (
                <div key={d.name} style={{ display: 'grid', gap: 4 }}>
                  <div className="bb-between" style={{ fontSize: 12 }}>
                    <span className="bb-mono">
                      {d.name}/ {d.is_symlink ? '(symlink)' : ''}
                    </span>
                    <span className="bb-mono">{fmtBytes(d.size_bytes)}</span>
                  </div>
                  <div className="bb-bar-track">
                    <div
                      className="bb-bar-fill"
                      style={{ width: `${Math.max(2, (Number(d.size_bytes || 0) / totalBytes) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <div style={{ display: 'grid', gap: 14 }}>
          <Card>
            <CardTitle>Safe Prune (Caches &amp; Temp Only)</CardTitle>
            <div className="bb-muted" style={{ margin: '6px 0 12px' }}>
              Targets __pycache__, .pytest_cache, and outputs/tmp*. Never deletes models, papers, ledger, or docs.
            </div>
            <div className="bb-row">
              <Btn disabled={busy} onClick={() => void runPrune(true)}>Preview Dry-Run</Btn>
              <Btn
                primary
                disabled={busy || !dryRunResult || dryRunResult.count === 0 || !dryRunResult.dry_run}
                onClick={() => void runPrune(false)}
              >
                Confirm Prune
              </Btn>
            </div>
            {dryRunResult && (
              <div className="bb-mono" style={{ marginTop: 10, fontSize: 12 }}>
                {dryRunResult.dry_run ? 'Preview: ' : 'Pruned: '}
                {dryRunResult.count} items ({fmtBytes(dryRunResult.reclaimable_bytes)})
              </div>
            )}
          </Card>

          <Card>
            <CardTitle>Runtime Diagnostics</CardTitle>
            {!diag ? (
              <EmptyState title="Diagnostics unavailable" />
            ) : (
              <div style={{ display: 'grid', gap: 6, marginTop: 8, fontSize: 12 }}>
                <div><strong>Engine root:</strong> <span className="bb-mono">{diag.engine_root}</span> ({diag.engine_root_exists ? 'ok' : 'missing'})</div>
                <div><strong>MLX Python:</strong> <span className="bb-mono">{diag.mlx_python || 'unknown'}</span> ({diag.mlx_python_exists ? 'ok' : 'missing'})</div>
                <div><strong>Worker target:</strong> <span className="bb-mono">{diag.worker_host}:{diag.worker_port}</span> ({diag.worker?.state || 'unknown'}{diag.worker?.pid ? ` · PID ${diag.worker.pid}` : ''})</div>
                {diag.worker?.state === 'online' && diag.worker?.detail && (
                  <div className="bb-mono bb-muted">
                    MLX Active: {diag.worker.detail.mlx_active_gb ?? 'unknown'} GB · Cache: {diag.worker.detail.mlx_cache_gb ?? 'unknown'} GB · Peak: {diag.worker.detail.mlx_peak_gb ?? 'unknown'} GB · RSS: {diag.worker.detail.process_rss_mb ?? 'unknown'} MB
                  </div>
                )}
                <div><strong>Config source:</strong> <span className="bb-mono">{diag.config_source}</span></div>
                <div className="bb-muted">Precedence: env vars &gt; data/config.json &gt; ~/.config/bender-bench/config.json &gt; bundled ./engine</div>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  )
}
