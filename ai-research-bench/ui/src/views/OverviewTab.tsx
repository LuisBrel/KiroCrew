import { Activity, ArrowUpRight, Boxes, ChartNoAxesCombined, CloudUpload, Cpu, FileDown, FilePenLine, FolderSearch, GitPullRequest, Play, Square } from 'lucide-react'
import { Badge, Btn, Card, CardTitle, EmptyState, StatCard } from '@kirocrew/app-sdk/ui'
import { useEffect, useRef, useState } from 'react'
import { useAppApi } from '@kirocrew/app-sdk'
import { API, awaitPipelineJob, fmtNum, fmtPct, receiptTitle, receiptTrack, receiptVerdict, type FusionAdapters, type FusionReceipts, type FusionStatus, type OverviewPayload } from '../api'

interface Props {
  fusion: FusionStatus | null
  data: OverviewPayload
  busy: string
  refreshKey: number
  lastSynced: string
  workerStopBlocked?: boolean
  onWorkerAction: (action: 'start' | 'stop') => void
  onSwarmAction: (action: 'start' | 'stop') => void
  onOpenBenchmarks: () => void
}

export default function OverviewTab({ data, fusion, busy, refreshKey, lastSynced, workerStopBlocked, onWorkerAction, onSwarmAction, onOpenBenchmarks }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [adapters, setAdapters] = useState<FusionAdapters | null>(null)
  const [receipts, setReceipts] = useState<FusionReceipts | null>()
  useEffect(() => {
    let cancelled = false
    const api = apiRef.current
    void Promise.allSettled([
      api.get<FusionAdapters>(`${API}/fusion/adapters?project=${encodeURIComponent(data.active_project)}`),
      api.get<FusionReceipts>(`${API}/fusion/receipts?order=latest&limit=3&project=${encodeURIComponent(data.active_project)}`),
    ]).then(([adapterResult, receiptResult]) => {
      if (cancelled) return
      setAdapters(adapterResult.status === 'fulfilled' ? adapterResult.value : null)
      setReceipts(receiptResult.status === 'fulfilled' ? receiptResult.value : null)
    })
    return () => { cancelled = true }
  }, [refreshKey, data.active_project])
  const [showQuarantine, setShowQuarantine] = useState(false)
  const [showAllRuns, setShowAllRuns] = useState(false)
  const [pipeBusy, setPipeBusy] = useState('')
  const [pipeResult, setPipeResult] = useState<{ message: string; error?: boolean; result?: Record<string, any> } | null>(null)
  const [exportTarget, setExportTarget] = useState<'hf' | 'paper' | 'linkedin'>('hf')
  const pipelineRequest = useRef<AbortController | null>(null)
  useEffect(() => () => pipelineRequest.current?.abort(), [])

  async function runPipeline(action: string, path: string, payload: Record<string, unknown> = {}) {
    if (pipelineRequest.current) return
    const request = new AbortController()
    pipelineRequest.current = request
    setPipeBusy(action)
    setPipeResult(null)
    try {
      const res = await apiRef.current.post<Record<string, any>>(`${API}${path}`, {
        experiment_id: data.active_project,
        project: data.active_project,
        ...((action === 'sync' || action === 'briefs') ? { background: true } : {}),
        ...payload,
      })
      const result = await awaitPipelineJob(apiRef.current, res, request.signal)
      setPipeResult({ message: result.message || 'The server confirmed completion.', result })
    } catch (err) {
      if (!request.signal.aborted) setPipeResult({ message: err instanceof Error ? err.message : String(err), error: true })
    } finally {
      pipelineRequest.current = null
      if (!request.signal.aborted) setPipeBusy('')
    }
  }
  const swarm = data.live_swarm
  const workerOnline = data.worker.state === 'online'
  const project = data.project
  const pauseLaunch = Boolean(project?.lifecycle_status && project.lifecycle_status !== 'active')
  const workerStarting = data.worker.state === 'starting'
  const swarmRunningElsewhere = data.worker.swarm_running === true && !swarm.is_running
  const workerTracked = data.worker.managed === true
  const canRequestStop = workerOnline || workerTracked
  const swarmStopping = swarm.status === 'STOPPING'
  const swarmManagedElsewhere = swarm.is_running && swarm.managed === false
  const workerReason = workerStarting ? 'Worker startup is in progress.'
    : workerOnline && data.worker.managed === false ? 'This worker is managed outside Research Bench. Stop it in its launcher.'
    : workerStopBlocked ? 'A shared job or resource lease is using this worker.'
    : !workerOnline && workerTracked ? 'The tracked worker is unresponsive. You can stop its process.'
    : !workerOnline && !data.worker.mlx_python_exists ? 'Configure the MLX Python interpreter to start the worker.' : ''
  const launchReason = pauseLaunch ? 'Restore active status in Manage to launch a new swarm.'
    : swarmRunningElsewhere ? 'Another campaign is using the worker.'
    : !workerOnline ? 'Start the shared MLX worker to launch a swarm.' : ''
  const swarmLabel = swarmStopping ? 'Swarm stopping' : swarm.is_running ? 'Swarm running' : swarm.status === 'COMPLETED' ? 'Swarm completed'
    : swarm.status === 'STOPPED' ? 'Swarm stopped' : swarm.status === 'FAILED' ? 'Swarm failed'
      : swarm.status === 'STARTING' ? 'Swarm starting' : 'Swarm status unknown'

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
      <div className="bb-grid-2 bb-operator-grid">
      <Card>
        <div className="bb-between">
          <div>
            <CardTitle><Activity size={17} aria-hidden="true" />Campaign activity</CardTitle>
            <div className="bb-row bb-overview-state">
              <Badge variant={swarm.is_running ? 'ok' : swarm.status === 'FAILED' ? 'warn' : 'muted'}>{swarmLabel}</Badge>
              {project && <Badge variant="muted">{project.scorecards_count} evaluation files</Badge>}
            </div>
            {project && (project.checkpoint_path || project.base_architecture || project.model_ids.length > 0) && (
              <details className="bb-checkpoint">
                <summary>Checkpoint details</summary>
                {project.checkpoint_path && <p className="bb-mono bb-path">{project.checkpoint_path}</p>}
                {project.base_architecture && <p>{project.base_architecture}</p>}
                {project.parameters && <p>{project.parameters}</p>}
                {project.model_ids.length > 0 && <p>{project.model_ids.join(' · ')}</p>}
              </details>
            )}
            {project?.swarm_supported && launchReason && !swarm.is_running && <p className="bb-muted">{launchReason}</p>}
            {swarmManagedElsewhere && <p className="bb-muted">This swarm was launched outside Research Bench. Stop it in its launcher.</p>}
            {!project?.swarm_supported && !swarm.is_running && <p className="bb-muted">No local swarm checkpoint is linked to this campaign.</p>}
          </div>
          <div className="bb-row">
            {swarm.is_running || swarmStopping ? <Btn disabled={!!busy || !workerOnline || swarmStopping || swarmManagedElsewhere} onClick={() => onSwarmAction('stop')}><Square size={14} aria-hidden="true" />{busy === 'swarm:stop' || swarmStopping ? 'Stopping…' : 'Stop swarm'}</Btn>
              : project?.swarm_supported && <Btn primary disabled={!!busy || !workerOnline || pauseLaunch || swarmRunningElsewhere || swarm.status === 'STARTING'} onClick={() => onSwarmAction('start')}><Play size={14} aria-hidden="true" />{busy === 'swarm:start' || swarm.status === 'STARTING' ? 'Starting…' : 'Launch swarm'}</Btn>}
          </div>
        </div>
      </Card>
      <Card>
        <div className="bb-between">
          <div>
            <CardTitle><Cpu size={17} aria-hidden="true" />Shared worker</CardTitle>
            <div className="bb-row bb-overview-state">
              <Badge variant={workerOnline ? 'ok' : 'muted'}>MLX worker {data.worker.state}</Badge>
              <Badge variant={fusion?.local_models?.status === 'online' ? 'ok' : 'muted'}>oMLX {fusion?.local_models?.status ?? 'unknown'}</Badge>
              {lastSynced && <span className="bb-muted bb-mono">Checked {lastSynced}</span>}
            </div>
            {workerReason && <p className="bb-muted">{workerReason}</p>}
          </div>
          <div className="bb-row">
            {canRequestStop ? (
              <Btn disabled={!!busy || !!workerStopBlocked || data.worker.managed === false} onClick={() => onWorkerAction('stop')}>
                <Square size={14} aria-hidden="true" />{busy === 'worker:stop' ? 'Stopping…' : 'Stop MLX Worker'}
              </Btn>
            ) : (
              <Btn primary disabled={!!busy || workerStarting || !data.worker.mlx_python_exists} onClick={() => onWorkerAction('start')}>
                <Play size={14} aria-hidden="true" />{busy === 'worker:start' || workerStarting ? 'Starting…' : 'Start MLX Worker'}
              </Btn>
            )}
          </div>
        </div>
      </Card>
      </div>


      <Card>
        <div className="bb-between">
          <CardTitle><ChartNoAxesCombined size={17} aria-hidden="true" />Evaluation receipts</CardTitle>
          <Btn onClick={onOpenBenchmarks}>Open benchmarks <ArrowUpRight size={14} aria-hidden="true" /></Btn>
        </div>
        {receipts === null || (receipts && receipts.status !== 'available') ? <p className="bb-muted">Receipt ledger unavailable.</p>
          : receipts === undefined ? <p className="bb-muted" role="status">Loading recent receipts…</p>
          : receipts.receipts.length === 0 ? <p className="bb-muted">No receipts are linked to this campaign or its models.</p>
          : <ul className="bb-overview-receipts">{receipts.receipts.map((receipt, index) => (
            <li key={String(receipt.receipt_id || index)}>
              <div className="bb-between">
                <strong title={typeof receipt.candidate_id === 'string' ? receipt.candidate_id : undefined}>{receiptTitle(receipt)}</strong>
                {typeof receipt.verdict === 'string' && <span title={receipt.verdict}><Badge variant={receipt.verdict === 'PASS' ? 'ok' : 'warn'}>{receiptVerdict(receipt.verdict)}</Badge></span>}
              </div>
              <div className="bb-muted bb-mono">{[
                receiptTrack(receipt.track),
                receipt.campaign_match === 'model' ? 'Related model' : 'Campaign',
                typeof receipt.n_samples === 'number' ? `n=${receipt.n_samples}` : null,
                typeof receipt.git_sha === 'string' ? receipt.git_sha.slice(0, 9) : null,
              ].filter(Boolean).join(' · ')}</div>
              {typeof receipt.reason === 'string' && <div className="bb-muted bb-receipt-reason">{receipt.reason}</div>}
            </li>
          ))}</ul>}
      </Card>
      <Card>
        <CardTitle><Boxes size={17} aria-hidden="true" />Campaign adapters</CardTitle>
        <div className="bb-pipeline">
          <div className="bb-pipeline-stage">
            <strong>Staging</strong>
            <div className="bb-mono bb-muted">
              {adapters?.staging == null ? 'unknown' : adapters.staging.length ? `${adapters.staging.length} staged` : 'empty'}
            </div>
          </div>
          <div className="bb-pipeline-stage">
            <strong>Promoted locally</strong>
            <div className="bb-mono bb-muted">
              {adapters == null ? 'Unknown' : adapters.active == null ? 'No active adapter' : typeof adapters.active === 'object' && 'adapter_name' in adapters.active ? String(adapters.active.adapter_name) : typeof adapters.active === 'string' ? adapters.active : 'Active adapter'}
            </div>
          </div>
          <div className="bb-pipeline-stage">
            <strong>Quarantine</strong>
            <div className="bb-row">
              <span className="bb-mono bb-muted">
                {adapters?.quarantine == null ? 'unknown' : `${adapters.quarantine.length} quarantined`}
              </span>
              {Array.isArray(adapters?.quarantine) && adapters.quarantine.length > 0 && (
                <button type="button" className="bb-chip" aria-expanded={showQuarantine} onClick={() => setShowQuarantine((v) => !v)}>
                  {showQuarantine ? 'Hide adapters' : 'Show adapters'}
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
              <Badge variant={adapters.serving_candidate.omlx_registered ? 'ok' : 'warn'}>
                {adapters.serving_candidate.omlx_registration?.state === 'incompatible' ? 'Incompatible with base model'
                  : adapters.serving_candidate.omlx_registered === true ? 'oMLX registration reported'
                  : adapters.serving_candidate.omlx_registered === false ? 'Not registered in oMLX' : 'oMLX registration unknown'}
              </Badge>
              <span className="bb-mono bb-muted" style={{ fontSize: 12 }}>
                {adapters.serving_candidate.adapter_name ?? 'unknown'} · {adapters.serving_candidate.base_model ?? 'unknown'}
              </span>
            </div>
            {adapters.serving_candidate.sha256 && (
              <div className="bb-muted">
                Recorded adapter SHA-256{' '}
                <code className="bb-mono" style={{ overflowWrap: 'anywhere' }}>{adapters.serving_candidate.sha256}</code>
              </div>
            )}
            <div className="bb-muted">Live oMLX adapter digest unavailable</div>
            {adapters.serving_candidate.omlx_registration?.state === 'incompatible' && adapters.serving_candidate.omlx_registration.detail && (
              <div className="bb-muted">{adapters.serving_candidate.omlx_registration.detail}</div>
            )}
          </div>
        )}
      </Card>
      <details className="bb-overview-disclosure">
        <summary>Pipeline tools <span>Drafts, Drive sources and maintenance</span></summary>
        <div className="bb-stack bb-disclosure-content">
          <div className="bb-row">
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('briefs', '/fusion/pipeline/briefs')}>
              <FilePenLine size={15} aria-hidden="true" />{pipeBusy === 'briefs' ? 'Generating…' : 'Generate Briefs'}
            </Btn>
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('sync', '/fusion/pipeline/notebook/sync')}>
              <CloudUpload size={15} aria-hidden="true" />{pipeBusy === 'sync' ? 'Syncing…' : 'Sync Drive sources'}
            </Btn>
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('offload', '/fusion/pipeline/offload', { dry_run: true })}>
              <FolderSearch size={15} aria-hidden="true" />{pipeBusy === 'offload' ? 'Scanning…' : 'Scan for large files'}
            </Btn>
            <Btn disabled={!!pipeBusy} onClick={() => void runPipeline('audit', '/fusion/pipeline/audit')}>
              <GitPullRequest size={15} aria-hidden="true" />{pipeBusy === 'audit' ? 'Building…' : 'Build review pack'}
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
              <FileDown size={15} aria-hidden="true" />{pipeBusy === 'export' ? 'Staging…' : 'Stage draft'}
            </Btn>
          </div>
          {pipeResult && <div className="bb-feedback" role={pipeResult.error ? 'alert' : 'status'}>
            <div>{pipeResult.message}</div>
            {pipeResult.result?.staged_path && <code>{pipeResult.result.staged_path}</code>}
            {pipeResult.result?.output && <details><summary>Generator output</summary><pre className="bb-pre">{pipeResult.result.output}</pre></details>}
            {pipeResult.result?.candidates?.length > 0 && <details><summary>Scan results ({pipeResult.result?.candidates.length} shown)</summary>
              <ul>{pipeResult.result?.candidates.map((file: { name: string; dir: string; size_mb: number }, i: number) => <li key={i}>{file.dir}/{file.name} · {file.size_mb} MB</li>)}</ul>
            </details>}
          </div>}
        </div>
      </details>

      <div className="bb-grid-4">
        <StatCard label="Generations" value={genVal} accent />
        <StatCard label="Recorded flights" value={String(data.runs_count)} />
        <StatCard label="Swarm tokens" value={swarm.telemetry_available ? tokVal : 'unknown'} />
        <StatCard label="Swarm hardware" value={hwVal} />
      </div>

      <Card>
        <div className="bb-between" style={{ marginBottom: 10 }}>
          <div>
            <CardTitle>Iteration &amp; Promotion Ledger</CardTitle>
            <div className="bb-muted">
              Campaign scorecards and promotion decisions.
            </div>
          </div>
          <Badge variant="muted">{data.generations.length} generations</Badge>
        </div>
        {data.generations.length === 0 ? (
          <EmptyState title="No generation scorecards found" subtitle="Select another campaign or run an evaluation." />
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
                        {g.promoted ? 'Promoted' : g.verdict ? String(g.verdict).replace(/_/g, ' ') : 'Not recorded'}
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
            <CardTitle>Recorded campaign and model flights ({data.runs_count})</CardTitle>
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
                        {r.campaign_match === 'model' && <div className="bb-muted">Related model</div>}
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

        <details className="bb-overview-disclosure">
          <summary>Activity log</summary>
          <div className="bb-disclosure-content">
            <pre className="bb-pre">
              {data.logs.length > 0 ? data.logs.slice(-40).join('\n') : 'No active log lines recorded.'}
            </pre>
          </div>
        </details>
      </div>
    </div>
  )
}
