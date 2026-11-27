import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, fmtBytes, type Json } from '../api'

export default function StorageTab() {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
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
