import { Badge, Btn, Card, CardTitle, EmptyState, StatCard } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useAppApi } from '@kirocrew/app-sdk'
import { API, fmtNum, fmtPct, type FusionAdapters, type FusionStatus, type OverviewPayload } from '../api'

interface Props {
  fusion: FusionStatus | null
  data: OverviewPayload
  busy: string
  onSelectProject: (id: string) => void
  onWorkerAction: (action: 'start' | 'stop') => void
  onSwarmAction: (action: 'start' | 'stop') => void
}

export default function OverviewTab({ data, fusion, busy, onSelectProject, onWorkerAction, onSwarmAction }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [adapters, setAdapters] = useState<FusionAdapters | null>(null)
  const loadAdapters = useCallback(async () => {
    try { setAdapters(await apiRef.current.get<FusionAdapters>(`${API}/fusion/adapters`)) } catch { setAdapters(null) }
  }, [])
  useEffect(() => { void loadAdapters() }, [loadAdapters])
  const [showLogs, setShowLogs] = useState(false)
  const [showQuarantine, setShowQuarantine] = useState(false)
  const [showAllRuns, setShowAllRuns] = useState(false)
  const [pipeBusy, setPipeBusy] = useState('')
  const [pipeResult, setPipeResult] = useState<string | null>(null)
  const [exportTarget, setExportTarget] = useState<'hf' | 'paper' | 'linkedin'>('hf')

  async function runPipeline(action: string, path: string, payload: Record<string, unknown> = {}) {
    setPipeBusy(action)
    setPipeResult(null)
    try {
      const res = await apiRef.current.post<Record<string, any>>(`${API}${path}`, {
        experiment_id: data.active_project,
        ...payload,
      })
      setPipeResult(res.message || JSON.stringify(res).slice(0, 260))
    } catch (err) {
      setPipeResult(`Pipeline error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setPipeBusy('')
    }
  }
  const swarm = data.live_swarm
  const workerOnline = data.worker.state === 'online'

  const genVal =
    swarm.current_generation != null && swarm.total_generations != null
      ? `${swarm.current_generation} / ${swarm.total_generations}`
      : `${data.generations.length} logged`

  const tokVal =
    swarm.tokens_processed != null
      ? `${Number(swarm.tokens_processed).toLocaleString()} (${fmtNum(swarm.tokens_per_second)} tok/s)`
      : 'unknown'

  const hwVal =
    swarm.m4_max_watts != null || swarm.peak_memory_mb != null
      ? `${fmtNum(swarm.m4_max_watts)} W · ${swarm.peak_memory_mb != null ? (swarm.peak_memory_mb / 1024).toFixed(1) : 'unknown'} GB`
      : 'unknown'

  return (
    <div className="bb-stack">
      <div className="bb-grid-2">
        <Card>
          <CardTitle>Unified Platform Co-Residency</CardTitle>
          <div className="bb-status-grid">
            {[['Harkness Studio', 'harkness_studio', 8420], ['MLX Daemon', 'mlx_daemon', 8000]].map(([label, key, port]) => <div className="bb-between" key={String(key)}><span>{label} · :{port}</span><Badge variant={fusion?.services?.[String(key)]?.status === 'online' ? 'ok' : 'muted'}>{fusion?.services?.[String(key)]?.status ?? 'unknown'}</Badge></div>)}
            <div className="bb-between"><span>OMLX · :8199</span><span><Badge variant={fusion?.local_models?.status === 'online' ? 'ok' : 'muted'}>{fusion?.local_models?.status ?? 'unknown'}</Badge> <span className="bb-muted">· {fusion?.local_models?.resident_routes == null ? 'unknown routes' : `${fusion.local_models.resident_routes.length} ${fusion.local_models.resident_routes.length === 1 ? 'route' : 'routes'}`} · {fusion?.local_models?.total_resident_gb == null ? 'unknown' : `${fmtNum(fusion.local_models.total_resident_gb)} GB`}</span></span></div>
            <div className="bb-between"><span>MLX Worker · :{data.worker.port}</span><Badge variant={workerOnline ? 'ok' : 'muted'}>{data.worker.state}</Badge></div>
            <div className="bb-between"><span className="bb-mono">metal_lease.json</span><Badge variant={fusion?.metal_lease ? 'warn' : fusion ? 'ok' : 'muted'}>{fusion === null ? 'unknown' : fusion.metal_lease ? 'held' : 'idle'}</Badge></div>
          </div>
          <div style={{ marginTop: 12 }}><a className="bb-link" href="/apps/local-models">Open Local Models ↗</a></div>
        </Card>
        <Card>
          <div className="bb-between"><CardTitle>Adapter Promotion Pipeline</CardTitle><Btn onClick={() => void loadAdapters()}>Refresh</Btn></div>
          <div className="bb-pipeline">
            <div className="bb-pipeline-stage">
              <strong>_staging</strong>
              <div className="bb-mono bb-muted">
                {adapters?.staging == null ? 'unknown' : adapters.staging.length ? `${adapters.staging.length} staged` : 'empty'}
              </div>
            </div>
            <div className="bb-pipeline-stage">
              <strong>ACTIVE</strong>
              <div className="bb-mono bb-muted">
                {adapters?.active == null ? 'none' : typeof adapters.active === 'object' ? ((adapters.active as any).adapter_name || 'active') : String(adapters.active)}
              </div>
            </div>
            <div className="bb-pipeline-stage">
              <strong>_quarantine</strong>
              <div className="bb-row">
                <span className="bb-mono bb-muted">
                  {adapters?.quarantine == null ? 'unknown' : `${adapters.quarantine.length} quarantined`}
                </span>
                {Array.isArray(adapters?.quarantine) && adapters.quarantine.length > 0 && (
                  <button type="button" className="bb-chip" onClick={() => setShowQuarantine((v) => !v)}>
                    {showQuarantine ? 'Hide' : 'List'}
                  </button>
                )}
              </div>
            </div>
          </div>
          {showQuarantine && Array.isArray(adapters?.quarantine) && (
            <div className="bb-notice bb-mono bb-muted" style={{ marginTop: 8 }}>
              {adapters.quarantine.join(' · ')}
            </div>
          )}
          {adapters?.serving_candidate && (
            <div style={{ marginTop: 10, display: 'grid', gap: 4 }}>
              <div className="bb-row">
                <Badge variant="ok">Serving Candidate Ready</Badge>
                <span className="bb-mono bb-muted" style={{ fontSize: 12 }}>
                  {adapters.serving_candidate.adapter_name ?? 'unknown'} · {adapters.serving_candidate.base_model ?? 'unknown'}
                </span>
              </div>
            </div>
          )}
        </Card>
      </div>
      <Card>
        <div className="bb-between">
          <div>
            <CardTitle>End-to-End Research &amp; Publishing Pipeline</CardTitle>
            <div className="bb-muted">
              Automates briefs, NotebookLM &amp; Drive sync, heavy-file GDrive offload (&gt;50 MB), Gemini Neon High audit packs, and HF / Paper / LinkedIn staging.
            </div>
          </div>
          <div className="bb-row">
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('briefs', '/fusion/pipeline/briefs')}>
              {pipeBusy === 'briefs' ? 'Generating…' : 'Generate Briefs'}
            </Btn>
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('sync', '/fusion/pipeline/notebook/sync')}>
              {pipeBusy === 'sync' ? 'Syncing…' : 'Sync NotebookLM'}
            </Btn>
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('offload', '/fusion/pipeline/offload', { dry_run: true })}>
              {pipeBusy === 'offload' ? 'Scanning…' : 'Scan Heavy Files'}
            </Btn>
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('audit', '/fusion/pipeline/audit')}>
              {pipeBusy === 'audit' ? 'Building…' : 'Gemini Review Pack'}
            </Btn>
            <select
              className="bb-select"
              aria-label="Export target"
              value={exportTarget}
              onChange={(e) => setExportTarget(e.target.value as 'hf' | 'paper' | 'linkedin')}
            >
              <option value="hf">Hugging Face Card</option>
              <option value="paper">Academic Paper (LaTeX)</option>
              <option value="linkedin">LinkedIn Editorial Pack</option>
            </select>
            <Btn primary disabled={!!pipeBusy} onClick={() => void runPipeline('export', '/fusion/pipeline/export', { target: exportTarget })}>
              {pipeBusy === 'export' ? 'Staging…' : 'Stage Export'}
            </Btn>
          </div>
        </div>
        {pipeResult && (
          <div className="bb-notice" style={{ marginTop: 10 }}>
            {pipeResult}
          </div>
        )}
      </Card>

      <Card>
        <div className="bb-between">
          <div>
            <CardTitle>Campaign &amp; MLX Worker Controls</CardTitle>
            <div className="bb-muted">
              Architecture: {(data.project as any)?.base_architecture || 'unknown'} · Disk views run offline; start MLX Worker (:{data.worker.port}) for live Metal kernels &amp; swarm runs.
            </div>
          </div>
          <div className="bb-row">
            <select
              className="bb-select"
              aria-label="Select campaign project"
              value={data.active_project}
              onChange={(e) => onSelectProject(e.target.value)}
              disabled={!!busy}
            >
              {data.projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.scorecards_count} scorecards)
                </option>
              ))}
            </select>
            {workerOnline ? (
              <Btn disabled={!!busy} onClick={() => onWorkerAction('stop')}>
                {busy === 'worker:stop' ? 'Stopping…' : 'Stop MLX Worker'}
              </Btn>
            ) : (
              <Btn primary disabled={!!busy || !data.worker.mlx_python_exists} onClick={() => onWorkerAction('start')}>
                {busy === 'worker:start' ? 'Starting…' : 'Start MLX Worker'}
              </Btn>
            )}
            {workerOnline && (
              swarm.is_running ? (
                <Btn disabled={!!busy} onClick={() => onSwarmAction('stop')}>Stop Swarm</Btn>
              ) : (
                <Btn disabled={!!busy} onClick={() => onSwarmAction('start')}>Launch Swarm</Btn>
              )
            )}
          </div>
        </div>
      </Card>

      <div className="bb-grid-4">
        <StatCard label="Generations" value={genVal} accent />
        <StatCard label="MLX Worker" value={`${data.worker.state} · :${data.worker.port}`} />
        <StatCard label="Swarm Telemetry" value={swarm.telemetry_available ? tokVal : 'unknown'} />
        <StatCard label="Silicon / Runs" value={`${hwVal} · ${data.runs_count} runs`} />
      </div>

      <Card>
        <div className="bb-between" style={{ marginBottom: 10 }}>
          <div>
            <CardTitle>Iteration &amp; Promotion Ledger</CardTitle>
            <div className="bb-muted">
              Disk-verified scorecards from outputs/{data.active_project}/02_findings_and_evaluations/ · Gate: promoted vs retained (0.0% regression)
            </div>
          </div>
          <Badge variant="muted">{data.generations.length} generations</Badge>
        </div>
        {data.generations.length === 0 ? (
          <EmptyState title="No generation scorecards found" description="Select another campaign or run an evaluation." />
        ) : (
          <div className="bb-table-wrap">
            <table className="bb-table">
              <thead>
                <tr>
                  <th>Gen</th>
                  <th>Suite</th>
                  <th>Candidate</th>
                  <th>Cohort</th>
                  <th>Base → Champ</th>
                  <th>Gate</th>
                </tr>
              </thead>
              <tbody>
                {data.generations.map((g) => (
                  <tr key={String(g.generation)}>
                    <td className="bb-mono">Gen {g.generation}</td>
                    <td className="bb-mono">{String(g.target_suite).toUpperCase()}</td>
                    <td>{g.winning_candidate}</td>
                    <td className="bb-mono">{g.winning_cohort}</td>
                    <td className="bb-mono">{fmtPct(g.baseline_score)} → {fmtPct(g.champion_score)}</td>
                    <td>
                      <Badge variant={g.promoted ? 'ok' : 'muted'}>
                        {g.promoted ? 'promoted' : 'retained'}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <div className="bb-grid-2">
        <Card>
          <div className="bb-between" style={{ marginBottom: 10 }}>
            <CardTitle>Verified Flight Runs ({data.runs_count})</CardTitle>
            {data.recent_runs.length > 5 && (
              <Btn onClick={() => setShowAllRuns((v) => !v)}>
                {showAllRuns ? 'Top 5' : `Show all (${data.recent_runs.length})`}
              </Btn>
            )}
          </div>
          {data.recent_runs.length === 0 ? (
            <EmptyState title="No recorded flight runs" />
          ) : (
            <div className="bb-table-wrap">
              <table className="bb-table">
                <thead>
                  <tr>
                    <th>Run</th>
                    <th>Type</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(showAllRuns ? data.recent_runs : data.recent_runs.slice(0, 5)).map((r) => (
                    <tr key={String(r.run_id)}>
                      <td>
                        <div>{r.name || r.run_id}</div>
                        <div className="bb-mono bb-muted">{r.run_id}</div>
                      </td>
                      <td className="bb-mono">{r.type || 'unknown'}</td>
                      <td>
                        <Badge variant={r.status === 'COMPLETED' || r.status === 'PROMOTED' ? 'ok' : 'muted'}>
                          {r.status || 'unknown'}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card>
          <div className="bb-between" style={{ marginBottom: 10 }}>
            <CardTitle>Live Activity Log</CardTitle>
            <Btn onClick={() => setShowLogs((v) => !v)}>{showLogs ? 'Hide' : 'Show'}</Btn>
          </div>
          {showLogs && (
            <pre className="bb-pre">
              {data.logs.length > 0 ? data.logs.slice(-40).join('\n') : 'No active log lines recorded.'}
            </pre>
          )}
        </Card>
      </div>
    </div>
  )
}
