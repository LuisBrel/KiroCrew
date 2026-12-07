import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, fmtBytes, fmtNum, type FusionStatus, type HarnessStorage, type LeaseReleaseResult, type UnloadIdleResult, type Json } from '../api'

interface DriveBackups { backups: Array<{ name: string; path: string }>; at_limit: boolean }
interface BackupResult {
  state: 'metadata_ready' | 'restoring' | 'restored' | 'already_restored' | 'failed'
  message: string
  target?: string
  metadata?: { size_bytes?: number }
  restore_available?: boolean
  restore_issue?: string | null
}

const BYTES_PER_GIB = 1024 ** 3

export default function StorageTab() {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [fusion, setFusion] = useState<FusionStatus | null>(null)
  const [harness, setHarness] = useState<HarnessStorage | null>(null)
  const [leaseMessage, setLeaseMessage] = useState<string | null>(null)
  const [unloadResult, setUnloadResult] = useState<UnloadIdleResult | null>(null)
  const [unloadError, setUnloadError] = useState<string | null>(null)
  const [breakdown, setBreakdown] = useState<Json | null>(null)
  const [diag, setDiag] = useState<Json | null>(null)
  const [dryRunResult, setDryRunResult] = useState<Json | null>(null)
  const [busy, setBusy] = useState(false)
  const [confirmAction, setConfirmAction] = useState<'unload' | 'lease' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [driveBackups, setDriveBackups] = useState<DriveBackups | null>()
  const [backupPath, setBackupPath] = useState('')
  const [backupResult, setBackupResult] = useState<BackupResult | null>(null)
  const [backupError, setBackupError] = useState('')
  const [backupBusy, setBackupBusy] = useState<'inspect' | 'restore' | null>(null)
  const [confirmRestore, setConfirmRestore] = useState(false)
  const restoreButton = useRef<HTMLButtonElement>(null)
  const backupStatus = useRef<HTMLDivElement>(null)
  const backupAlert = useRef<HTMLParagraphElement>(null)

  const load = useCallback(async () => {
    const client = apiRef.current
    const [st, dg, fs, hs] = await Promise.allSettled([
      client.get(`${API}/storage/breakdown`),
      client.get(`${API}/diagnostics`),
      client.get<FusionStatus>(`${API}/fusion/status`),
      client.get<HarnessStorage>(`${API}/fusion/harness_storage`),
    ])
    setBreakdown(st.status === 'fulfilled' ? st.value : null)
    setDiag(dg.status === 'fulfilled' ? dg.value : null)
    setFusion(fs.status === 'fulfilled' ? fs.value : null)
    setHarness(hs.status === 'fulfilled' ? hs.value : null)
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const restoring = backupResult?.state === 'restoring'
  useEffect(() => {
    if (!restoring) return
    let active = true
    let timer: number
    async function check() {
      try {
        const status = await apiRef.current.get<BackupResult>(`${API}/fusion/pipeline/restore-status?path=${encodeURIComponent(backupPath)}`)
        if (!active) return
        if (status.state === 'restoring') {
          timer = window.setTimeout(check, 2500)
        } else {
          setBackupResult(status.state === 'failed' ? null : status)
          if (status.state === 'failed') setBackupError(status.message)
          else void load()
        }
      } catch (err) {
        if (!active) return
        setBackupResult(null)
        setBackupError(err instanceof Error ? err.message : String(err))
      }
    }
    timer = window.setTimeout(check, 2500)
    return () => { active = false; window.clearTimeout(timer) }
  }, [backupPath, load, restoring])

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
    setConfirmAction(null)
    setBusy(true); setLeaseMessage(null)
    try {
      const res = await api.post<LeaseReleaseResult>(`${API}/fusion/lease/release`, { confirm_stale: true })
      setLeaseMessage(res.status)
      await load()
    } catch (err) { setLeaseMessage(err instanceof Error ? err.message : String(err)) } finally { setBusy(false) }
  }

  async function unloadIdle() {
    setConfirmAction(null)
    setBusy(true); setUnloadResult(null); setUnloadError(null)
    try {
      const res = await api.post<UnloadIdleResult>(`${API}/fusion/local_models/unload_idle`, { confirm_idle: true })
      setUnloadResult(res)
      await load()
    } catch (err) { setUnloadError(err instanceof Error ? err.message : String(err)) } finally { setBusy(false) }
  }

  async function loadDriveBackups() {
    try {
      setDriveBackups(await api.get<DriveBackups>(`${API}/fusion/pipeline/backups`))
    } catch {
      setDriveBackups(null)
    }
  }

  function startRestore() {
    setConfirmRestore(true)
    requestAnimationFrame(() => restoreButton.current?.focus())
  }

  async function handleBackup(restore: boolean) {
    setBackupBusy(restore ? 'restore' : 'inspect')
    setBackupError('')
    try {
      const result = await api.post<BackupResult>(`${API}/fusion/pipeline/hydrate`, { tombstone_path: backupPath, restore })
      setBackupResult(result)
      if (restore) {
        setConfirmRestore(false)
        if (result.state !== 'restoring') void load()
      }
      requestAnimationFrame(() => backupStatus.current?.focus())
    } catch (err) {
      setBackupError(err instanceof Error ? err.message : String(err))
      requestAnimationFrame(() => backupAlert.current?.focus())
    } finally {
      setBackupBusy(null)
    }
  }

  const detail = diag?.worker?.state === 'online' ? diag.worker.detail : null
  const active = typeof detail?.mlx_active_gb === 'number' ? detail.mlx_active_gb : null
  const residentBytes = fusion?.local_models?.status === 'online' ? fusion.local_models.total_resident_bytes : null
  const resident = typeof residentBytes === 'number' ? residentBytes / BYTES_PER_GIB : null
  const hostMemory = typeof diag?.host_memory_bytes === 'number' && diag.host_memory_bytes > 0 ? diag.host_memory_bytes / BYTES_PER_GIB : null
  const memoryReadings = [{ label: 'MLX worker', value: active }, { label: 'Local Models', value: resident }]
  const routes = fusion?.local_models?.resident_routes
  const dirs: Json[] = breakdown?.directories ?? []
  const totalBytes = Number(breakdown?.total_bytes || 0) || 1
  const canRestore = backupResult?.state === 'metadata_ready' && backupResult.restore_available === true

  return (
    <div className="bb-stack">
      {error && (
        <Card>
          <div role="alert" className="bb-warning">{error}</div>
        </Card>
      )}
      <section className="bb-stack" aria-labelledby="bb-storage-maintenance">
        <div>
          <h2 className="bb-storage-heading" id="bb-storage-maintenance">Backups and cleanup</h2>
          <p className="bb-muted bb-storage-scope">Storage and maintenance are shared across campaigns.</p>
        </div>
        <details className="bb-overview-disclosure" onToggle={event => {
          if (event.currentTarget.open && driveBackups === undefined) void loadDriveBackups()
        }}>
          <summary>Drive backups <span>Inspect or restore offloaded artifacts</span></summary>
          <div className="bb-stack bb-disclosure-content">
            {driveBackups === undefined ? <p role="status" className="bb-muted">Looking for local backup records…</p>
              : driveBackups === null ? <div className="bb-row"><span>Backup records are unavailable.</span><Btn onClick={() => void loadDriveBackups()}>Retry</Btn></div>
              : driveBackups.backups.length === 0 ? <p className="bb-muted">No local Drive backup records found.</p>
              : <>
                <div className="bb-row">
                  <select className="bb-select" aria-label="Backup to inspect" disabled={backupBusy !== null || restoring} value={backupPath} onChange={event => {
                    setBackupPath(event.target.value)
                    setBackupResult(null)
                    setBackupError('')
                    setConfirmRestore(false)
                  }}>
                    <option value="" disabled>Choose a backup</option>
                    {driveBackups.backups.map(backup => <option value={backup.path} key={backup.path}>{backup.name}</option>)}
                  </select>
                  <Btn disabled={backupBusy !== null || restoring || !backupPath} onClick={() => void handleBackup(false)}>{backupBusy === 'inspect' ? 'Checking…' : 'Inspect record'}</Btn>
                </div>
                {driveBackups.at_limit && <p className="bb-muted">Showing up to 50 local backup records.</p>}
                {backupResult && (
                  <div ref={backupStatus} tabIndex={-1} role="status" className="bb-storage-feedback">
                    <strong>{backupResult.message}</strong>
                    {typeof backupResult.metadata?.size_bytes === 'number' && backupResult.metadata.size_bytes >= 0 && <div>{fmtBytes(backupResult.metadata.size_bytes)}</div>}
                    {backupResult.target && <div className="bb-mono bb-storage-path" title={backupResult.target}>{backupResult.target}</div>}
                    {backupResult.restore_issue && <p className="bb-muted">{backupResult.restore_issue}</p>}
                  </div>
                )}
                {canRestore && (confirmRestore ? (
                  <div className="bb-row" role="group" aria-label="Confirm backup restoration">
                    <button className="bb-storage-primary" ref={restoreButton} disabled={backupBusy !== null} onClick={() => void handleBackup(true)}>{backupBusy === 'restore' ? 'Restoring…' : 'Confirm restore'}</button>
                    <Btn disabled={backupBusy !== null} onClick={() => {
                      setConfirmRestore(false)
                      requestAnimationFrame(() => backupStatus.current?.focus())
                    }}>Cancel</Btn>
                    <span className="bb-muted">Drive bytes are checked before writing. A matching local file is verified in place. A different file at the destination blocks restoration.</span>
                  </div>
                ) : <div><Btn primary disabled={backupBusy !== null} onClick={startRestore}>Restore from Drive…</Btn></div>)}
                {backupError && <p ref={backupAlert} tabIndex={-1} role="alert" className="bb-warning">{backupError}</p>}
              </>}
          </div>
        </details>
        <Card>
          <CardTitle>Clear caches and temporary files</CardTitle>
          <div className="bb-muted" style={{ margin: '6px 0 12px' }}>
            Temporary folders with model artifacts or Drive backup records are kept.
          </div>
          <div className="bb-row">
            <Btn disabled={busy} onClick={() => void runPrune(true)}>Preview cleanup</Btn>
            <Btn
              primary
              disabled={busy || !dryRunResult || dryRunResult.count === 0 || !dryRunResult.dry_run}
              onClick={() => void runPrune(false)}
            >
              Clear caches and temp files
            </Btn>
          </div>
          {dryRunResult && (
            <div className="bb-mono" style={{ marginTop: 10, fontSize: 12 }}>
              {dryRunResult.dry_run ? 'Preview: ' : 'Pruned: '}
              {dryRunResult.dry_run ? `${dryRunResult.count} items (${fmtBytes(dryRunResult.reclaimable_bytes)})`
                : `${dryRunResult.removed_count ?? 0} of ${dryRunResult.count} items`}
              {dryRunResult.protected?.length > 0 && <div>{dryRunResult.protected.length} protected paths kept.</div>}
              {dryRunResult.errors?.length > 0 && <div role="alert">Some paths could not be removed.</div>}
            </div>
          )}
        </Card>
      </section>
      <details className="bb-overview-disclosure">
        <summary>Storage usage <span>Research and Harkness files</span></summary>
        <div className="bb-disclosure-content bb-grid-2">
          <Card>
            <div className="bb-between" style={{ marginBottom: 10 }}>
              <div>
                <CardTitle>Research files</CardTitle>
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
          <Card><CardTitle>Harkness files</CardTitle>{!harness ? <EmptyState title="Harness storage unavailable" /> : <div className="bb-table-wrap"><table className="bb-table"><thead><tr><th>Entry</th><th>Status</th><th>Entries</th><th>Size</th></tr></thead><tbody>{harness.entries.map((entry) => <tr key={entry.name}><td className="bb-mono">{entry.name}</td><td>{entry.status}</td><td>{entry.entry_count ?? 'unknown'}</td><td>{fmtBytes(entry.size_bytes)}</td></tr>)}</tbody></table></div>}</Card>
        </div>
      </details>
      <details className="bb-overview-disclosure">
        <summary>System diagnostics <span>Memory, models, and Metal lease</span></summary>
        <div className="bb-disclosure-content bb-stack">
          <div className="bb-grid-2">
            <Card>
              <CardTitle>Unified memory</CardTitle>
              <p className="bb-muted bb-storage-scope">Host capacity {hostMemory == null ? 'unavailable' : `${fmtNum(hostMemory, 1)} GiB`}. Readings cover the listed services.</p>
              {memoryReadings.map(({ label, value }) => (
                <div key={label} className="bb-memory-reading">
                  <div className="bb-between"><span>{label}</span><strong>{value == null ? 'Unavailable' : `${fmtNum(value, 2)} GiB`}</strong></div>
                  {hostMemory != null && value != null && (
                    <div className="bb-memory" aria-hidden="true"><div className="bb-memory-fill" style={{ width: `${Math.min(100, Math.max(0, value / hostMemory * 100))}%` }} /></div>
                  )}
                </div>
              ))}
              <div className="bb-mono bb-muted">Worker PID {diag?.worker?.pid ?? 'unknown'} · Cache {fmtNum(detail?.mlx_cache_gb, 2)} GiB · Peak {fmtNum(detail?.mlx_peak_gb, 2)} GiB · RSS {fmtNum(detail?.process_rss_mb, 1)} MiB</div>
              <div style={{ marginTop: 12 }}><strong>Loaded models</strong>{routes == null ? <div className="bb-muted">unknown</div> : routes.length === 0 ? <div className="bb-muted">No models loaded</div> : <div className="bb-table-wrap"><table className="bb-table"><thead><tr><th>Route</th><th>Size</th><th>Active requests</th></tr></thead><tbody>{routes.map((route) => <tr key={route.id}><td className="bb-mono">{route.id}</td><td>{route.size_gb == null ? 'unknown' : `${fmtNum(route.size_gb, 2)} GB`}</td><td>{route.active_requests ?? 'unknown'}</td></tr>)}</tbody></table></div>}</div>
              <div className="bb-row" style={{ marginTop: 12 }}>
                <a className="bb-link" href="/apps/local-models">Open Local Models ↗</a>
                {confirmAction === 'unload' ? (
                  <>
                    <Btn primary disabled={busy} onClick={() => void unloadIdle()}>Confirm Unload</Btn>
                    <Btn disabled={busy} onClick={() => setConfirmAction(null)}>Cancel</Btn>
                  </>
                ) : (
                  <Btn disabled={busy} onClick={() => setConfirmAction('unload')}>Unload idle models…</Btn>
                )}
              </div>
              {unloadResult && <div role="status" className="bb-muted" style={{ marginTop: 10 }}>{unloadResult.ok ? 'Unload request completed.' : 'Unload request reported errors.'} Unloaded: {unloadResult.unloaded.length ? unloadResult.unloaded.join(', ') : 'none'} · Skipped busy: {unloadResult.skipped_busy.length ? unloadResult.skipped_busy.join(', ') : 'none'}{unloadResult.errors.length > 0 && <> · Errors: {JSON.stringify(unloadResult.errors)}</>}</div>}
              {unloadError && <div role="alert" className="bb-warning" style={{ marginTop: 10 }}>{unloadError}</div>}
            </Card>
            <Card>
              <div className="bb-between">
                <CardTitle>Metal lease</CardTitle>
                {confirmAction === 'lease' ? (
                  <div className="bb-row">
                    <Btn primary disabled={busy} onClick={() => void releaseLease()}>Confirm Release</Btn>
                    <Btn disabled={busy} onClick={() => setConfirmAction(null)}>Cancel</Btn>
                  </div>
                ) : (
                  <Btn disabled={busy || !fusion?.metal_lease} onClick={() => setConfirmAction('lease')}>Release stale lease…</Btn>
                )}
              </div>
              <div className="bb-muted">The gateway verifies staleness before release.</div>
              <pre className="bb-pre">{fusion === null ? 'unknown' : fusion.metal_lease ? JSON.stringify(fusion.metal_lease, null, 2) : 'idle (no active lease)'}</pre>
              {leaseMessage && <div role="status" className="bb-muted">{leaseMessage}</div>}
            </Card>
          </div>
          <Card>
            <CardTitle>Runtime diagnostics</CardTitle>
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
      </details>
    </div>
  )
}
