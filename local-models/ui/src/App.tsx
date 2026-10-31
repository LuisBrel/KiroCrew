import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, PageHeader } from '@kirocrew/app-sdk/ui'
import { Activity, Cpu, Play, RefreshCw, Square, Terminal } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { modelState, stateVariant, type LocalModel, type SupervisorStatus } from './state'

const API = '/apps/local-models/api'

function age(value?: number | null): string {
  if (!value) return 'not used this boot'
  const seconds = Math.max(0, Math.floor(Date.now() / 1000 - value))
  if (seconds < 60) return `${seconds}s ago`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  return `${Math.floor(seconds / 3600)}h ago`
}

export default function LocalModels() {
  const api = useAppApi()
  const [status, setStatus] = useState<SupervisorStatus | null>(null)
  const [doctor, setDoctor] = useState<any>(null)
  const [logs, setLogs] = useState<string[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')
  const [refreshing, setRefreshing] = useState(false)

  const refresh = useCallback(async () => {
    setRefreshing(true)
    try {
      const next = await api.get(`${API}/status`)
      setStatus(next)
      if (!error) setError('')
    } catch (cause: any) {
      setError(cause?.message || 'Local-model status is unavailable.')
    } finally {
      setRefreshing(false)
    }
  }, [api, error])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), 8_000)
    return () => window.clearInterval(timer)
  }, [refresh])

  const models = useMemo(
    () => Array.isArray(status?.advertised) ? status.advertised : [],
    [status],
  )

  const act = async (kind: 'ensure' | 'unload' | 'stop', model: string) => {
    setBusy(`${kind}:${model}`)
    setError('')
    try {
      await api.post(`${API}/${kind}`, kind === 'ensure'
        ? { model, wait: 240 }
        : { model })
    } catch (cause: any) {
      // A heavy model may still be starting or unloading after the bounded HTTP
      // request. The authoritative result is the next status poll.
      setError(cause?.message || `${kind} did not complete in the request window.`)
    } finally {
      setBusy('')
      await refresh()
    }
  }

  const runDoctor = async () => {
    setBusy('doctor')
    setError('')
    try {
      setDoctor(await api.get(`${API}/doctor`))
    } catch (cause: any) {
      setError(cause?.message || 'Diagnostics are unavailable.')
    } finally {
      setBusy('')
    }
  }

  const showLogs = async () => {
    setBusy('logs')
    setError('')
    try {
      const payload = await api.get(`${API}/logs?limit=120`)
      setLogs(Array.isArray(payload?.lines) ? payload.lines : [])
    } catch (cause: any) {
      setError(cause?.message || 'Supervisor logs are unavailable.')
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="mx-auto w-full max-w-6xl p-4 sm:p-6">
      <PageHeader
        title="Local Models"
        subtitle="Private Qwen-family lifecycle behind KiroCrew's configured ACP harness."
        actions={<div className="flex flex-wrap gap-2">
          <Btn onClick={() => void refresh()} disabled={refreshing}>
            <RefreshCw className="lucide-inline" size={14} />
            {refreshing ? 'Refreshing' : 'Refresh'}
          </Btn>
          <Btn
            onClick={() => void act('stop', 'all')}
            disabled={busy === 'stop:all'}
          >
            <Square className="lucide-inline" size={14} />
            {busy === 'stop:all' ? 'Stopping servers' : 'Stop all servers'}
          </Btn>
        </div>}
      />

      {error && (
        <div className="mb-4 rounded-lg border border-warn/40 bg-warn/10 px-3 py-2.5 text-sm text-text">
          {error}
        </div>
      )}

      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <Card>
          <div className="text-xs uppercase tracking-[0.12em] text-muted">Supervisor</div>
          <div className="mt-2 flex items-center gap-2">
            <Badge variant={status?.ok ? 'ok' : 'warn'}>{status?.ok ? 'reachable' : 'unknown'}</Badge>
            <span className="font-mono text-xs text-muted">127.0.0.1:8199</span>
          </div>
        </Card>
        <Card>
          <div className="text-xs uppercase tracking-[0.12em] text-muted">Loopback proxy</div>
          <div className="mt-2 truncate font-mono text-xs text-text">{status?.runtime?.proxy || 'unknown'}</div>
        </Card>
        <Card>
          <div className="text-xs uppercase tracking-[0.12em] text-muted">Memory policy</div>
          <div className="mt-2 text-sm text-text">
            max {status?.policy?.max_resident ?? 'unknown'} server owners
          </div>
          <div className="mt-1 text-xs text-muted">
            heavy models mutually exclusive
          </div>
        </Card>
      </div>

      <Card>
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Advertised routes</CardTitle>
            <p className="text-sm text-muted">Loading is on demand. Bolt, Lightning, and Solstice share one oMLX owner.</p>
          </div>
          <Badge variant="muted">{models.length} routes</Badge>
        </div>
        <div className="grid gap-3 lg:grid-cols-2">
          {models.map((model) => {
            const current = modelState(status, model)
            const actionBusy = busy === `ensure:${model.id}` || busy === `unload:${model.id}`
            const canUnload = current.loaded && current.activeRequests === 0
            return (
              <div key={model.id} className="rounded-xl border border-border bg-bg-hover/30 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <Cpu size={16} className="text-accent" />
                      <div className="font-semibold text-text-strong">{model.label}</div>
                    </div>
                    <div className="mt-1 break-all font-mono text-xs text-muted">{model.id}</div>
                  </div>
                  <Badge variant={stateVariant(current.state)}>{current.state}</Badge>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Port</div>
                    <div className="mt-1 text-text">{current.port || 'idle'}</div>
                  </div>
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Idle TTL</div>
                    <div className="mt-1 text-text">{current.ttl == null ? 'unknown' : current.ttl === 0 ? 'pinned' : `${current.ttl}s`}</div>
                  </div>
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Context</div>
                    <div className="mt-1 text-text">{Math.round(model.context / 1024)}k</div>
                  </div>
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Last use</div>
                    <div className="mt-1 text-text">{age(current.lastUsed)}</div>
                  </div>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Btn
                    primary
                    disabled={actionBusy || current.state === 'ready' || current.state === 'starting' || current.state === 'stopping'}
                    onClick={() => void act('ensure', model.id)}
                  >
                    <Play className="lucide-inline" size={14} />
                    {actionBusy || current.state === 'starting' ? 'Loading' : 'Load model'}
                  </Btn>
                  <Btn
                    disabled={actionBusy || !canUnload || current.state === 'stopping'}
                    onClick={() => void act('unload', model.id)}
                  >
                    <Square className="lucide-inline" size={14} />
                    {current.state === 'stopping' ? 'Unloading' : 'Unload model'}
                  </Btn>
                </div>
              </div>
            )
          })}
        </div>
      </Card>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <CardTitle>Diagnostics</CardTitle>
              <p className="text-sm text-muted">Checks paths and supervisor reachability without starting a heavy model.</p>
            </div>
            <Btn onClick={() => void runDoctor()} disabled={busy === 'doctor'}>
              <Activity className="lucide-inline" size={14} />
              {busy === 'doctor' ? 'Checking' : 'Run doctor'}
            </Btn>
          </div>
          {doctor?.checks?.length ? (
            <div className="divide-y divide-border rounded-lg border border-border">
              {doctor.checks.map((check: any) => (
                <div key={check.name} className="flex items-start justify-between gap-3 px-3 py-2.5">
                  <div>
                    <div className="text-sm font-medium">{check.name}</div>
                    <div className="mt-0.5 break-all text-xs text-muted">{check.detail}</div>
                  </div>
                  <Badge variant={check.ok ? 'ok' : 'warn'}>{check.ok ? 'pass' : 'check'}</Badge>
                </div>
              ))}
            </div>
          ) : <div className="text-sm text-muted">No diagnostic run yet.</div>}
        </Card>

        <Card>
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <CardTitle>Supervisor log</CardTitle>
              <p className="text-sm text-muted">Bounded tail with credential-shaped values redacted.</p>
            </div>
            <Btn onClick={() => void showLogs()} disabled={busy === 'logs'}>
              <Terminal className="lucide-inline" size={14} />
              {busy === 'logs' ? 'Reading' : 'Show logs'}
            </Btn>
          </div>
          {logs.length ? (
            <pre className="max-h-80 overflow-auto rounded-lg border border-border bg-black/30 p-3 font-mono text-xs leading-relaxed text-text">
              {logs.join('\n')}
            </pre>
          ) : <div className="text-sm text-muted">No log lines loaded.</div>}
        </Card>
      </div>
    </div>
  )
}
