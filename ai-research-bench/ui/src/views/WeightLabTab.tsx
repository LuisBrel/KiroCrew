import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useEffect, useRef, useState } from 'react'
import { API, fmtBytes, fmtNum, type PreflightResult, type Json, type SteeringResult, type StorageMode } from '../api'

interface Props {
  activeProject: string
  workerOnline: boolean
  onOpenStorage?: () => void
}

const COHORT_HINTS: Record<string, string> = {
  pure_svd: 'Builds a tapered, clipped update from the selected singular directions.',
  pure_dual: 'Builds a Procrustes-style rotation from the selected singular directions.',
  pure_graft: 'Tests a graft-style update in this tensor’s singular basis.',
  hybrid: 'Tests a tapered update with optional projection away from protected directions.',
}

export default function WeightLabTab({ activeProject, workerOnline, onOpenStorage }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [models, setModels] = useState<Json[]>([])
  const [project, setProject] = useState('')
  const [scope, setScope] = useState<'campaign' | 'shared'>('campaign')
  const [revision, setRevision] = useState(0)
  const [cohort, setCohort] = useState('pure_svd')
  const [layer, setLayer] = useState(7)
  const [moduleName, setModuleName] = useState('mlp.down_proj')
  const [alpha, setAlpha] = useState(0.0005)
  const [rank, setRank] = useState(16)
  const [nullspace, setNullspace] = useState(true)
  const [storageMode, setStorageMode] = useState<StorageMode>('bf16_residual')
  const [busyOp, setBusyOp] = useState<'preflight' | 'kernel' | null>(null)
  const busy = busyOp !== null
  const [preflight, setPreflight] = useState<PreflightResult | null>(null)
  const [result, setResult] = useState<SteeringResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let current = true
    setLoading(true)
    const query = scope === 'campaign' ? `?project=${encodeURIComponent(activeProject)}` : ''
    void apiRef.current.get<{ models: Json[] }>(`${API}/models${query}`).then(result => {
      if (!current) return
      setModels(result.models)
      setProject(value => result.models.some(model => model.resolved_path === value) ? value :
        result.models.find(model => model.weights_status === 'weights_ready')?.resolved_path ?? result.models[0]?.resolved_path ?? '')
      setError(null)
      setLoading(false)
    }, err => { if (current) { setError(err instanceof Error ? err.message : String(err)); setLoading(false) } })
    return () => { current = false }
  }, [scope, revision, activeProject])

  const selected = models.find(model => model.resolved_path === project)
  const weightsReady = selected?.weights_status === 'weights_ready'
  const maxLayer = selected?.num_hidden_layers == null ? undefined : Math.max(0, Number(selected.num_hidden_layers) - 1)
  const validLayer = Number.isInteger(layer) && layer >= 0 && (maxLayer === undefined || layer <= maxLayer)

  function changeScope(next: 'campaign' | 'shared') {
    if (scope === next) return
    setScope(next)
    setModels([])
    setProject('')
    setPreflight(null)
    setResult(null)
    setError(null)
  }

  async function runPreflight() {
    if (!selected || !weightsReady) return
    setBusyOp('preflight'); setError(null); setPreflight(null)
    try {
      setPreflight(await api.post<PreflightResult>(`${API}/preflight/safetensors`, { model_id: selected.id, model_path: selected.resolved_path }))
    } catch (err) { setError(err instanceof Error ? err.message : String(err)) } finally { setBusyOp(null) }
  }

  async function executeKernel() {
    if (!selected || !weightsReady || !preflight?.ok || !validLayer) return
    setBusyOp('kernel')
    setError(null)
    try {
      const res = await api.post<SteeringResult>(`${API}/mlx/spectrum`, {
        project: selected.id,
        project_id: scope === 'campaign' ? activeProject : undefined,
        model_path: selected.resolved_path,
        cohort,
        layer,
        module: moduleName,
        alpha,
        rank,
        nullspace,
        storage_mode: storageMode,
      })
      setResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
      setResult(null)
    } finally {
      setBusyOp(null)
    }
  }

  const headroom = preflight?.headroom_gb
  const estimate = preflight?.estimated_metal_gb ?? selected?.estimated_metal_gb
  const sv: number[] = result?.top_singular_values ?? []
  const maxSv = Math.max(...sv, 1e-6)

  return (
    <div className="bb-stack">
      <div className="bb-section-nav" role="group" aria-label="Weight Lab scope">
        <button type="button" aria-pressed={scope === 'campaign'} disabled={busy} onClick={() => changeScope('campaign')}>Campaign models</button>
        <button type="button" aria-pressed={scope === 'shared'} disabled={busy} onClick={() => changeScope('shared')}>Shared inventory</button>
      </div>

      <div className="bb-split">
        <Card>
          <CardTitle>Tensor experiment</CardTitle>
          <div className="bb-muted" style={{ marginBottom: 12 }}>
            Measures a selected tensor on Apple Silicon Metal.
          </div>
          <div style={{ display: 'grid', gap: 10 }}>
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Checkpoint
              <select className="bb-select" value={project} disabled={busy} onChange={(e) => { setProject(e.target.value); setPreflight(null); setResult(null); setError(null) }}>
                <option value="">{scope === 'campaign' ? 'Choose a campaign checkpoint' : 'Choose a shared checkpoint'}</option>
                {models.map((m) => <option key={m.resolved_path} value={m.resolved_path}>{m.id} · {m.source} · {m.weights_status}</option>)}
              </select>
            </label>
            {!weightsReady && <p className="bb-muted" role="status">{loading ? 'Checking local model inventory…' : selected ? 'This model entry is missing weight shards.' : scope === 'campaign' ? 'No checkpoint selected for this campaign. Link local weights or choose the shared inventory.' : 'Choose a local model with verified weight shards.'}</p>}
            <div className="bb-notice">Estimated Metal: {fmtNum(estimate, 2)} GB · Headroom: {fmtNum(headroom, 2)} GB <span className="bb-muted">(serialized weights baseline; excludes runtime overhead)</span>{estimate != null && headroom != null && estimate > headroom && <div className="bb-warning">Estimated footprint exceeds reported headroom.</div>}</div>
            <Btn disabled={busy || !workerOnline || !weightsReady} onClick={() => void runPreflight()}>Preflight Check</Btn>
            {preflight && <div className="bb-notice"><div className="bb-between"><Badge variant={preflight.ok ? 'ok' : 'warn'}>Preflight · {preflight.status ?? 'unknown'}</Badge>{!preflight.ok && onOpenStorage && <Btn onClick={onOpenStorage}>Open Storage &amp; Health</Btn>}</div>{!preflight.ok && <p className="bb-muted">Inspect the model shards and memory headroom before running a kernel.</p>}<pre className="bb-pre">{JSON.stringify(preflight, null, 2)}</pre></div>}
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Operator Cohort
              <select className="bb-select" value={cohort} onChange={(e) => setCohort(e.target.value)}>
                <option value="pure_svd">SVD windowing</option>
                <option value="pure_dual">Procrustes-style alignment</option>
                <option value="pure_graft">Graft-style update</option>
                <option value="hybrid">Hybrid nullspace</option>
              </select>
              <span className="bb-muted">{COHORT_HINTS[cohort]}</span>
            </label>
            <div className="bb-row">
              <label style={{ display: 'grid', gap: 4, fontSize: 12, flex: 1 }}>
                Layer
                <input
                  className="bb-input bb-mono"
                  type="number"
                  min={0}
                  max={maxLayer}
                  value={layer}
                  onChange={(e) => setLayer(Number(e.target.value) || 0)}
                />
              </label>
              <label style={{ display: 'grid', gap: 4, fontSize: 12, flex: 1 }}>
                Rank k
                <input
                  className="bb-input bb-mono"
                  type="number"
                  min={1}
                  max={64}
                  value={rank}
                  onChange={(e) => setRank(Number(e.target.value) || 1)}
                />
              </label>
            </div>
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Module
              <select className="bb-select" value={moduleName} onChange={(e) => setModuleName(e.target.value)}>
                <option value="mlp.down_proj">mlp.down_proj</option>
                <option value="self_attn.o_proj">self_attn.o_proj</option>
                <option value="mixer.shared_experts.down_proj">mixer.shared_experts.down_proj</option>
                <option value="mixer.o_proj">mixer.o_proj</option>
              </select>
            </label>
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Alpha ({alpha})
              <input
                type="range"
                min={0.0001}
                max={0.01}
                step={0.0001}
                value={alpha}
                onChange={(e) => setAlpha(Number(e.target.value))}
              />
              <div className="bb-row">
                <Btn onClick={() => setAlpha(0.0005)}>0.0005 Conservative</Btn>
                <Btn onClick={() => setAlpha(0.002)}>0.002 Balanced</Btn>
                <Btn onClick={() => setAlpha(0.008)}>0.008 Aggressive</Btn>
              </div>
            </label>
            <label className="bb-row" style={{ fontSize: 12 }}>
              <input type="checkbox" checked={nullspace} onChange={(e) => setNullspace(e.target.checked)} />
              Orthogonal Nullspace Projection
            </label>
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Storage Mode
              <select className="bb-select" value={storageMode} onChange={(e) => setStorageMode(e.target.value as StorageMode)}>
                <option value="bf16_residual">BF16 Residual Adapter (Recommended)</option>
                <option value="bf16_lowrank_residual">BF16 Low-Rank Residual (Compact)</option>
                <option value="baked_bf16">Baked BF16</option>
                <option value="requant_4bit">4-Bit Requantized</option>
              </select>
            </label>
            <Btn primary disabled={busy || !workerOnline || !weightsReady || !preflight?.ok || !validLayer} onClick={() => void executeKernel()}>
              {busyOp === 'kernel' ? 'Computing SVD…' : workerOnline ? 'Execute Physical MLX Kernel' : 'Start MLX Worker in Overview'}
            </Btn>
          </div>
        </Card>

        <Card>
          <CardTitle>Singular Spectrum &amp; Tensor Readout</CardTitle>
          {error && (
            <div
              style={{
                marginTop: 10,
                padding: 12,
                borderRadius: 10,
                background: 'var(--warn-subtle)',
                border: '1px solid var(--bb-warn)',
                display: 'grid',
                gap: 8,
              }}
            >
              <div className="bb-between">
                <Badge variant="warn">
                  {error.includes('409') || error.includes('kernel_busy') ? '409 · Resource busy' : error.includes('422') || error.includes('weights_unavailable') || error.includes('non_finite') ? '422 · Preflight or weights' : 'Request error'}
                </Badge>
                {onOpenStorage && <Btn onClick={onOpenStorage}>Open Storage &amp; Health</Btn>}
              </div>
              <div className="bb-mono" style={{ fontSize: 12 }}>{error}</div><div className="bb-muted">Check model shards and available memory; if a lease is blocking work, inspect its holder in Storage &amp; Health.</div>
            </div>
          )}
          {!result && !error && (
            <EmptyState
              title={workerOnline ? 'No tensor result yet' : 'MLX worker offline'}
              subtitle={workerOnline ? 'Select a checkpoint and finish preflight to run an experiment.' : 'Start the MLX Worker from Overview to slice tensors on Metal.'}
            />
          )}
          {result && (
            <div style={{ display: 'grid', gap: 12, marginTop: 10 }}>
              <div className="bb-row">
                <Badge variant="ok">{fmtNum(result.latency_ms, 2)} ms</Badge>
                <Badge variant="muted">Shape [{(result.tensor_shape || []).join(' × ')}]</Badge>
                <Badge variant="muted">‖ΔW‖_F {fmtNum(result.frobenius_norm, 6)}</Badge>
                <Badge variant="muted">Retained {fmtNum(result.retained_energy_pct, 2)}%</Badge>
                <Badge variant="muted">BF16 drift {result.bf16_drift_pct == null ? 'unknown' : `${fmtNum(result.bf16_drift_pct, 6)}%`}</Badge>
                <Badge variant="muted">Adapter overhead {result.adapter_overhead_kb == null ? 'unknown' : `${fmtNum(result.adapter_overhead_kb, 2)} KB`}</Badge>
                <Badge variant="muted">Compression ratio {result.compression_ratio == null ? 'unknown' : fmtNum(result.compression_ratio, 2)}</Badge>
                <Badge variant="muted">Signal survival cosine {fmtNum(result.signal_survival_cos, 6)}</Badge>
                <Badge variant="muted">Predicted anchor drift {fmtNum(result.predicted_anchor_drift_pct, 6)}%</Badge>
                {result.rank_preserved != null && (
                  <span
                    className="bb-mono"
                    style={{
                      fontSize: 11,
                      padding: '2px 8px',
                      borderRadius: 999,
                      border: '1px solid var(--bb-info)',
                      color: 'var(--bb-info)',
                    }}
                  >
                    Nullspace cutoff k_r={result.rank_preserved}
                  </span>
                )}
              </div>
              <div style={{ display: 'grid', gap: 6 }}>
                {sv.map((val, idx) => (
                  <div key={idx} className="bb-row" style={{ gap: 10 }}>
                    <span className="bb-mono" style={{ width: 34, fontSize: 11.5 }}>σ{idx + 1}</span>
                    <div className="bb-bar-track" style={{ flex: 1 }}>
                      <div className="bb-bar-fill" style={{ width: `${Math.max(4, (val / maxSv) * 100)}%` }} />
                    </div>
                    <span className="bb-mono" style={{ width: 72, textAlign: 'right', fontSize: 11.5 }}>
                      {val.toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
              <pre className="bb-pre">{JSON.stringify(result, null, 2)}</pre>
            </div>
          )}
        </Card>
      </div>
      <details className="bb-overview-disclosure">
        <summary>Model inventory <span>{models.length} found</span></summary>
        <div className="bb-disclosure-content">
      <Card>
        <div className="bb-between" style={{ marginBottom: 10 }}>
          <CardTitle>{scope === 'campaign' ? 'Campaign model inventory' : 'Shared model inventory'} ({models.length})</CardTitle>
          <Btn onClick={() => setRevision(value => value + 1)}>Refresh</Btn>
        </div>
        {models.length === 0 ? (
          <EmptyState title="No local model directories found" />
        ) : (
          <div className="bb-grid-2">
            {models.map((m) => (
              <div
                key={m.resolved_path}
                style={{
                  border: '1px solid var(--bb-border)',
                  borderRadius: 10,
                  padding: 12,
                  display: 'grid',
                  gap: 6,
                  minWidth: 0,
                  maxWidth: '100%',
                }}
              >
                <div className="bb-between">
                  <strong className="bb-path">{m.id}</strong>
                  <div className="bb-row">
                    <Badge variant="muted">{m.architecture ?? 'unknown'}</Badge>
                    <Badge variant="muted">{m.quantized == null ? 'quantization unknown' : m.quantized ? 'quantized' : 'unquantized'}</Badge>
                    <Badge variant={m.weights_status === 'weights_ready' ? 'ok' : 'warn'}>{m.weights_status}</Badge>
                  </div>
                </div>
                <div className="bb-mono bb-muted bb-path">
                  {m.source} · {m.model_type} · estimated Metal {fmtNum(m.estimated_metal_gb, 2)} GB · {m.num_hidden_layers ?? '?'}L · dim {m.hidden_size ?? '?'} · {fmtBytes(m.size_bytes)}
                </div>
                <div className="bb-mono bb-muted bb-path">{m.resolved_path}</div>
              </div>
            ))}
          </div>
        )}
      </Card>

        </div>
      </details>
    </div>
  )
}
