import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, fmtBytes, fmtNum, type Json } from '../api'

interface Props {
  workerOnline: boolean
  onOpenStorage?: () => void
}

const COHORT_HINTS: Record<string, string> = {
  pure_svd: 'Truncates the plastic tail of the SVD spectrum with Smooth Tanh windowing.',
  pure_dual: 'Bilinear Procrustes (Q = U V^T) alignment across attention and MLP circuits.',
  pure_graft: '128-neuron Sinkhorn Optimal Transport skill graft onto the target basis.',
  hybrid: 'Nullspace-projected hybrid crossover preserving anchor orthogonal directions.',
}

export default function WeightLabTab({ workerOnline, onOpenStorage }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [models, setModels] = useState<Json[]>([])
  const [project, setProject] = useState('qwen2')
  const [cohort, setCohort] = useState('pure_svd')
  const [layer, setLayer] = useState(7)
  const [moduleName, setModuleName] = useState('mlp.down_proj')
  const [alpha, setAlpha] = useState(0.0005)
  const [rank, setRank] = useState(16)
  const [nullspace, setNullspace] = useState(true)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Json | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadModels = useCallback(async () => {
    try {
      const res = await apiRef.current.get(`${API}/models`)
      setModels(res?.models ?? [])
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }, [])

  useEffect(() => {
    void loadModels()
  }, [loadModels])

  async function executeKernel() {
    setBusy(true)
    setError(null)
    try {
      const res = await api.post(`${API}/mlx/spectrum`, {
        project,
        cohort,
        layer,
        module: moduleName,
        alpha,
        rank,
        nullspace,
      })
      setResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
      setResult(null)
    } finally {
      setBusy(false)
    }
  }

  const sv: number[] = result?.top_singular_values ?? []
  const maxSv = Math.max(...sv, 1e-6)

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <Card>
        <div className="bb-between" style={{ marginBottom: 10 }}>
          <CardTitle>Local Model Store Inventory ({models.length})</CardTitle>
          <Btn onClick={() => void loadModels()}>Refresh</Btn>
        </div>
        {models.length === 0 ? (
          <EmptyState title="No local model directories found" />
        ) : (
          <div className="bb-grid-2">
            {models.map((m) => (
              <div
                key={m.id}
                style={{
                  border: '1px solid var(--border, rgba(128,128,128,0.22))',
                  borderRadius: 10,
                  padding: 12,
                  display: 'grid',
                  gap: 6,
                }}
              >
                <div className="bb-between">
                  <strong>{m.id}</strong>
                  <Badge variant={m.weights_status === 'weights_ready' ? 'ok' : 'warn'}>
                    {m.weights_status}
                  </Badge>
                </div>
                <div className="bb-mono bb-muted">
                  {m.model_type} · {m.num_hidden_layers ?? '?'}L · dim {m.hidden_size ?? '?'} · {fmtBytes(m.size_bytes)}
                </div>
                <div className="bb-mono bb-muted">{m.resolved_path}</div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <div className="bb-split">
        <Card>
          <CardTitle>Physical Tensor Kernel Runner</CardTitle>
          <div className="bb-muted" style={{ marginBottom: 12 }}>
            Slices physical safetensors shards on Apple Silicon Metal. Returns HTTP 422 if weights are absent on disk.
          </div>
          <div style={{ display: 'grid', gap: 10 }}>
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Target Weight Source
              <select className="bb-select" value={project} onChange={(e) => setProject(e.target.value)}>
                <option value="qwen2">qwen2-0.5b-abliterated (Local BF16)</option>
                {models
                  .filter((m) => m.id !== 'qwen2-0.5b-abliterated')
                  .map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.id} ({m.weights_status})
                    </option>
                  ))}
                <option value="proto">Proto Nemotron 3.5</option>
                <option value="jimmy">Jimmy Gemma-4</option>
              </select>
            </label>
            <label style={{ display: 'grid', gap: 4, fontSize: 12 }}>
              Operator Cohort
              <select className="bb-select" value={cohort} onChange={(e) => setCohort(e.target.value)}>
                <option value="pure_svd">Cohort 1: Plastic Tail SVD</option>
                <option value="pure_dual">Cohort 2: Bilinear Procrustes</option>
                <option value="pure_graft">Cohort 3: Optimal Transport Graft</option>
                <option value="hybrid">Cohort 4: Hybrid Nullspace</option>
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
                  max={Math.max(0, Number(models.find((m) => project.includes(String(m.id).split('-')[0]))?.num_hidden_layers ?? 52) - 1)}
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
            <Btn primary disabled={busy || !workerOnline} onClick={() => void executeKernel()}>
              {busy ? 'Computing SVD…' : workerOnline ? 'Execute Physical MLX Kernel' : 'Start MLX Worker in Overview'}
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
                background: 'rgba(184, 98, 59, 0.08)',
                border: '1px solid #b8623b',
                display: 'grid',
                gap: 8,
              }}
            >
              <div className="bb-between">
                <Badge variant="warn">
                  {error.includes('kernel_busy') ? '409 kernel_busy' : error.includes('non_finite') ? '422 non_finite_weights' : '422 weights_unavailable'}
                </Badge>
                {onOpenStorage && <Btn onClick={onOpenStorage}>Open Storage &amp; Health</Btn>}
              </div>
              <div className="bb-mono" style={{ fontSize: 12 }}>{error}</div>
            </div>
          )}
          {!result && !error && (
            <EmptyState
              title={workerOnline ? 'Ready to slice physical weights' : 'MLX Worker offline'}
              description={workerOnline ? 'Run a kernel on qwen2-0.5b-abliterated or another local checkpoint.' : 'Start the MLX Worker from Overview to slice tensors on Metal.'}
            />
          )}
          {result && (
            <div style={{ display: 'grid', gap: 12, marginTop: 10 }}>
              <div className="bb-row">
                <Badge variant="ok">{fmtNum(result.latency_ms, 2)} ms</Badge>
                <Badge variant="muted">Shape [{(result.tensor_shape || []).join(' × ')}]</Badge>
                <Badge variant="muted">‖ΔW‖_F {fmtNum(result.frobenius_norm, 6)}</Badge>
                <Badge variant="muted">Retained {fmtNum(result.retained_energy_pct, 2)}%</Badge>
                <Badge variant="muted">Drift {fmtNum(result.predicted_anchor_drift_pct, 6)}%</Badge>
                {result.rank_preserved != null && (
                  <span
                    className="bb-mono"
                    style={{
                      fontSize: 11,
                      padding: '2px 8px',
                      borderRadius: 999,
                      border: '1px solid #4a6785',
                      color: '#4a6785',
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
    </div>
  )
}
