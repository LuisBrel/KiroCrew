import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, PageHeader } from '@kirocrew/app-sdk/ui'
import { Activity, CheckCircle2, Clock3, Cpu, Play, RefreshCw, Square, Terminal } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { modelState, stateVariant, type LocalModel, type SupervisorStatus } from './state'

const API = '/apps/local-models/api'

function formatContext(context: number): string {
  const short = context >= 1_048_576
    ? `${(context / 1_048_576).toFixed(context % 1_048_576 === 0 ? 0 : 1)}M`
    : context % 1024 === 0
      ? `${context / 1024}k`
      : `${Math.round(context / 1000)}k`
  return `${context.toLocaleString()} (${short})`
}

function age(value?: number | null): string {
  if (!value) return 'not used this boot'
  const seconds = Math.max(0, Math.floor(Date.now() / 1000 - value))
  if (seconds < 60) return `${seconds}s ago`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  return `${Math.floor(seconds / 3600)}h ago`
}

function gigabytes(value?: number | null): string {
  if (value == null) return 'unknown'
  return `${(value / 1_000_000_000).toFixed(value >= 10_000_000_000 ? 0 : 1)} GB`
}

type Operation = {
  kind: 'ensure' | 'unload' | 'stop' | 'ttl'
  model: string
  ok: boolean
  verified: boolean
  detail: string
}

function validTTL(raw: string): number | null {
  const value = Number(raw)
  if (!Number.isFinite(value)) return null
  if (value === 0) return value
  return value >= 30 && value <= 86_400 ? value : null
}

export default function LocalModels() {
  const api = useAppApi()
  const [status, setStatus] = useState<SupervisorStatus | null>(null)
  const [doctor, setDoctor] = useState<any>(null)
  const [logs, setLogs] = useState<string[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')
  const [refreshing, setRefreshing] = useState(false)
  const [lastOperation, setLastOperation] = useState<Operation | null>(null)
  const [ttlDrafts, setTtlDrafts] = useState<Record<string, string>>({})
  const [ttlDirty, setTtlDirty] = useState<Set<string>>(new Set())

  const refresh = useCallback(async (showSpinner = false) => {
    if (showSpinner) setRefreshing(true)
    try {
      const next = await api.get(`${API}/status`)
      setStatus(next)
      setError('')
      return next as SupervisorStatus
    } catch (cause: any) {
      setError(cause?.message || 'Local-model status is unavailable.')
      return null
    } finally {
      if (showSpinner) setRefreshing(false)
    }
  }, [api])

  useEffect(() => {
    void refresh(true)
    const timer = window.setInterval(() => void refresh(false), 8_000)
    return () => window.clearInterval(timer)
  }, [refresh])

  useEffect(() => {
    const controls = status?.ttl_controls || {}
    setTtlDrafts(previous => {
      const next = { ...previous }
      for (const [owner, control] of Object.entries(controls)) {
        if (!ttlDirty.has(owner)) next[owner] = String(control.seconds ?? 0)
      }
      return next
    })
  }, [status?.ttl_controls, ttlDirty])

  const models = useMemo(
    () => Array.isArray(status?.advertised) ? status.advertised : [],
    [status],
  )
  const ttlControls = useMemo(
    () => Object.entries(status?.ttl_controls || {}),
    [status?.ttl_controls],
  )
  const loadedModels = useMemo(() => {
    const residents = Array.isArray(status?.capacity?.residents) ? status.capacity.residents : []
    const residentById = new Map(residents.map((resident) => [resident.id, resident]))
    const items = models
      .map((model) => {
        const current = modelState(status, model)
        const route = status?.routes?.[model.id]
        const resident = residentById.get(model.id)
        const isActive =
          current.loaded ||
          resident != null ||
          current.state === 'ready' ||
          current.state === 'starting' ||
          current.state === 'stopping'
        if (!isActive) return null
        const activeRequests = resident?.active_requests ?? current.activeRequests
        return {
          id: model.id,
          label: model.label,
          state: current.state,
          port: current.port,
          sizeBytes: route?.actual_size_bytes ?? route?.estimated_size_bytes ?? resident?.size_bytes ?? null,
          activeRequests,
          lastUsed: current.lastUsed ?? resident?.last_used ?? null,
          canUnload: current.loaded && activeRequests === 0,
        }
      })
      .filter((item): item is NonNullable<typeof item> => item !== null)
    const seen = new Set(items.map((item) => item.id))
    for (const resident of residents) {
      if (seen.has(resident.id)) continue
      const route = status?.routes?.[resident.id]
      items.push({
        id: resident.id,
        label: resident.id,
        state: resident.is_loading ? 'starting' : (route?.state || 'ready'),
        port: route?.port || 0,
        sizeBytes: route?.actual_size_bytes ?? resident.size_bytes ?? route?.estimated_size_bytes ?? null,
        activeRequests: resident.active_requests,
        lastUsed: route?.last_used ?? resident.last_used ?? null,
        canUnload: !resident.is_loading && resident.active_requests === 0,
      })
    }
    return items
  }, [models, status])
  const anyBusy = busy !== ''

  const act = async (kind: 'ensure' | 'unload' | 'stop', model: string) => {
    if (anyBusy) return
    setBusy(`${kind}:${model}`)
    setError('')
    setLastOperation(null)
    let requestOk = false
    try {
      await api.post(`${API}/${kind}`, kind === 'ensure'
        ? { model, wait: 240 }
        : { model })
      requestOk = true
    } catch (cause: any) {
      setError(cause?.message || `${kind} did not complete in the request window.`)
    }
    const observed = await refresh(false)
    if (kind === 'stop') {
      const verified = !!observed && models.every(item => !modelState(observed, item).loaded)
      setLastOperation({
        kind,
        model: 'all servers',
        ok: requestOk,
        verified,
        detail: verified ? 'No advertised model route remains loaded.' : 'A model route still reports loaded.',
      })
    } else {
      const item = models.find(candidate => candidate.id === model)
      const observedState = observed && item ? modelState(observed, item) : null
      const expectedLoaded = kind === 'ensure'
      const verified = !!observedState && observedState.loaded === expectedLoaded
      setLastOperation({
        kind,
        model,
        ok: requestOk,
        verified,
        detail: observedState
          ? `Observed ${observedState.state}${observedState.activeRequests ? ` with ${observedState.activeRequests} active request(s)` : ''}.`
          : 'The authoritative route state was unavailable.',
      })
    }
    setBusy('')
  }

  const saveTTL = async (owner: string) => {
    if (anyBusy) return
    const seconds = validTTL(ttlDrafts[owner] ?? '')
    if (seconds == null) {
      setError('Idle unload must be 0 (pinned) or between 30 and 86400 seconds.')
      return
    }
    setBusy(`ttl:${owner}`)
    setError('')
    setLastOperation(null)
    try {
      const result = await api.post(`${API}/config/idle-ttl`, { owner, seconds })
      setStatus(previous => previous ? {
        ...previous,
        ttl_controls: result?.ttl_controls ?? previous.ttl_controls,
      } : previous)
      setTtlDirty(previous => {
        const next = new Set(previous)
        next.delete(owner)
        return next
      })
      setLastOperation({
        kind: 'ttl',
        model: status?.ttl_controls?.[owner]?.label || owner,
        ok: true,
        verified: result?.seconds === seconds,
        detail: result?.seconds === seconds
          ? `Idle unload set to ${seconds === 0 ? 'manual only' : `${seconds}s`}.`
          : 'The supervisor accepted the request without echoing the saved interval.',
      })
    } catch (cause: any) {
      setError(cause?.message || 'Idle policy did not save.')
      setLastOperation({
        kind: 'ttl',
        model: status?.ttl_controls?.[owner]?.label || owner,
        ok: false,
        verified: false,
        detail: 'The existing idle policy remains in force.',
      })
    } finally {
      setBusy('')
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
          <Btn onClick={() => void refresh(true)} disabled={refreshing || anyBusy}>
            <RefreshCw className="lucide-inline" size={14} />
            {refreshing ? 'Refreshing' : 'Refresh'}
          </Btn>
          <Btn
            onClick={() => void act('stop', 'all')}
            disabled={anyBusy || refreshing}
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

      {lastOperation && (
        <div
          role="status"
          aria-live="polite"
          className="mb-4 flex items-start gap-2 rounded-lg border border-border bg-bg-hover/30 px-3 py-2.5 text-sm text-text"
        >
          {lastOperation.verified
            ? <CheckCircle2 className="mt-0.5 shrink-0 text-[var(--ok)]" size={16} />
            : <Clock3 className="mt-0.5 shrink-0 text-warn" size={16} />}
          <div>
            <div className="font-medium">
              {lastOperation.kind === 'ensure' ? 'Load' : lastOperation.kind === 'unload' ? 'Unload' : lastOperation.kind === 'stop' ? 'Stop all' : 'Idle policy'} · {lastOperation.model}
            </div>
            <div className="mt-0.5 text-muted">
              {lastOperation.verified ? 'Verified against current runtime state.' : lastOperation.ok ? 'Accepted; final state not verified yet.' : 'Request failed.'} {lastOperation.detail}
            </div>
          </div>
        </div>
      )}

      <div className="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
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
          <div className="text-xs uppercase tracking-[0.12em] text-muted">oMLX route capacity</div>
          <div className="mt-2 text-sm text-text">
            {status?.capacity?.resident_route_count ?? 0} / {status?.capacity?.max_resident_routes ?? status?.policy?.omlx_max_resident_routes ?? 'unknown'} routes
          </div>
          <div className="mt-1 text-xs text-muted">
            {gigabytes(status?.capacity?.resident_bytes)} resident of {gigabytes(
              status?.capacity?.max_bytes ?? status?.policy?.omlx_route_memory_budget_bytes,
            )}
          </div>
          <div className="mt-1 text-xs text-muted">Exclusive owners are tracked on their route cards.</div>
        </Card>
        <Card>
          <div className="text-xs uppercase tracking-[0.12em] text-muted">Admissions</div>
          <div className="mt-2 flex items-center gap-2">
            <Badge variant={
              status?.capacity?.state === 'waiting' ? 'warn'
                : status?.capacity?.state === 'full' ? 'warn' : 'ok'
            }>
              {status?.capacity?.state ?? 'unknown'}
            </Badge>
            <span className="text-sm text-text">
              {status?.capacity?.active_requests ?? 0} active
            </span>
          </div>
          <div className="mt-1 text-xs text-muted">
            {status?.capacity?.queued_admissions ?? 0} queued · {status?.capacity?.remaining_route_slots ?? 0} route slot(s) free
          </div>
        </Card>
      </div>

      <Card className="mb-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle className="mb-0">Currently loaded in memory</CardTitle>
            <div className="mt-1 text-xs text-muted">
              {loadedModels.length} model(s) active · {status?.capacity?.resident_bytes != null ? gigabytes(status.capacity.resident_bytes) : '0 GB'} total resident RAM
            </div>
          </div>
          {loadedModels.length > 0 && (
            <Btn
              disabled={anyBusy || refreshing}
              onClick={() => void act('stop', 'all')}
            >
              <Square className="lucide-inline" size={14} />
              {busy === 'stop:all' ? 'Unloading all' : 'Unload all'}
            </Btn>
          )}
        </div>
        {loadedModels.length === 0 ? (
          <div className="rounded-xl border border-border bg-bg-hover/30 px-4 py-3 text-sm text-muted">
            No local models currently loaded in memory.
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {loadedModels.map((item) => {
              const itemBusy = busy === `unload:${item.id}`
              return (
                <div key={item.id} className="flex flex-col justify-between gap-3 rounded-xl border border-border bg-bg-hover/30 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <Cpu size={16} className="text-accent" />
                        <div className="font-semibold text-text-strong">{item.label}</div>
                      </div>
                      <div className="mt-1 break-all font-mono text-xs text-muted">{item.id}</div>
                    </div>
                    <Badge variant={stateVariant(item.state)}>{item.state}</Badge>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="rounded-lg bg-bg-hover/60 p-2.5">
                      <div className="uppercase tracking-[0.1em] text-muted">Memory</div>
                      <div className="mt-1 text-text">{item.sizeBytes != null ? gigabytes(item.sizeBytes) : '—'}</div>
                    </div>
                    <div className="rounded-lg bg-bg-hover/60 p-2.5">
                      <div className="uppercase tracking-[0.1em] text-muted">Port</div>
                      <div className="mt-1 text-text">{item.port || '—'}</div>
                    </div>
                    <div className="rounded-lg bg-bg-hover/60 p-2.5">
                      <div className="uppercase tracking-[0.1em] text-muted">Active requests</div>
                      <div className="mt-1 text-text">{item.activeRequests}</div>
                    </div>
                    <div className="rounded-lg bg-bg-hover/60 p-2.5">
                      <div className="uppercase tracking-[0.1em] text-muted">Last use</div>
                      <div className="mt-1 text-text">{age(item.lastUsed)}</div>
                    </div>
                  </div>
                  <div className="flex items-center justify-end">
                    <Btn
                      disabled={anyBusy || refreshing || !item.canUnload || item.state === 'stopping'}
                      onClick={() => void act('unload', item.id)}
                    >
                      <Square className="lucide-inline" size={14} />
                      {itemBusy || item.state === 'stopping' ? 'Unloading' : 'Unload'}
                    </Btn>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </Card>

      {(() => {
        const refusals = Object.entries(status?.models || {}).filter(([, m]) => m.last_error)
        const full = status?.capacity?.state === 'full'
        if (!refusals.length && !full) return null
        return (
          <Card>
            <div className="mb-3">
              <CardTitle>Why a load was refused</CardTitle>
              {full && (
                <p className="mt-1 text-sm text-muted">
                  oMLX capacity is full ({status?.capacity?.resident_route_count ?? 0}/
                  {status?.capacity?.max_resident_routes ?? 0} routes). An exclusive model must wait for the
                  resident route to finish and go idle — active requests are never interrupted.
                </p>
              )}
            </div>
            <ul className="space-y-2 text-sm">
              {refusals.map(([name, m]) => (
                <li key={name} className="rounded-lg border border-warn/40 bg-warn/10 px-3 py-2">
                  <span className="font-mono text-xs text-text-strong">{name}</span>
                  <div className="mt-1 text-muted">{m.last_error}</div>
                </li>
              ))}
            </ul>
          </Card>
        )
      })()}

      {ttlControls.length > 0 && (
        <Card>
          <div className="mb-4">
            <CardTitle>Idle unload policy</CardTitle>
            <p className="text-sm text-muted">
              Unload weight after this many idle seconds. Active proxy requests are never interrupted. Zero keeps the route loaded until a manual unload.
            </p>
          </div>
          <div className="grid gap-3 lg:grid-cols-3">
            {ttlControls.map(([owner, control]) => {
              const draft = ttlDrafts[owner] ?? String(control.seconds ?? 0)
              const dirty = ttlDirty.has(owner)
              const thisBusy = busy === `ttl:${owner}`
              return (
                <div key={owner} className="rounded-xl border border-border bg-bg-hover/30 p-4">
                  <div className="text-sm font-semibold text-text-strong">{control.label || owner}</div>
                  <div className="mt-1 break-all font-mono text-xs text-muted">{(control.models || []).join(' · ')}</div>
                  <label className="mt-3 block text-xs text-muted">
                    Idle seconds
                    <input
                      aria-label={`${control.label || owner} idle unload seconds`}
                      className="mt-1 w-full rounded-md border border-border bg-bg px-2.5 py-2 font-mono text-sm text-text outline-none focus:border-accent"
                      inputMode="numeric"
                      value={draft}
                      disabled={anyBusy}
                      onChange={event => {
                        setTtlDrafts(previous => ({ ...previous, [owner]: event.target.value }))
                        setTtlDirty(previous => new Set(previous).add(owner))
                      }}
                    />
                  </label>
                  <div className="mt-3 flex items-center justify-between gap-2">
                    <span className="text-xs text-muted">{validTTL(draft) == null ? '0 or 30–86400' : dirty ? 'Unsaved change' : 'Saved'}</span>
                    <Btn
                      primary={dirty}
                      disabled={anyBusy || !dirty || validTTL(draft) == null}
                      onClick={() => void saveTTL(owner)}
                    >
                      {thisBusy ? 'Saving' : 'Save'}
                    </Btn>
                  </div>
                </div>
              )
            })}
          </div>
        </Card>
      )}

      <Card>
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Advertised routes</CardTitle>
            <p className="text-sm text-muted">Loading is on demand. Solstice, Occamy, Inkling 2 Mini, and Tiel-Coder share one oMLX owner. Same-model chats run concurrently; a new model waits for route capacity instead of interrupting active work.</p>
          </div>
          <Badge variant="muted">{models.length} routes</Badge>
        </div>
        <div className="grid gap-3 lg:grid-cols-2">
          {models.map((model) => {
            const current = modelState(status, model)
            const route = status?.routes?.[model.id]
            const sizeBytes = route?.actual_size_bytes ?? route?.estimated_size_bytes ?? null
            const thisBusy = busy === `ensure:${model.id}` || busy === `unload:${model.id}`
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
                    <div className="mt-1 text-text">{formatContext(model.context)}</div>
                  </div>
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Last use</div>
                    <div className="mt-1 text-text">{age(current.lastUsed)}</div>
                  </div>
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Active requests</div>
                    <div className="mt-1 text-text">{current.activeRequests}</div>
                  </div>
                  <div className="rounded-lg bg-bg-hover/60 p-2.5">
                    <div className="uppercase tracking-[0.1em] text-muted">Owner</div>
                    <div className="mt-1 text-text">{current.state === 'unloaded' ? 'idle route' : 'listening'}</div>
                  </div>
                  <div className="col-span-2 flex items-center justify-between rounded-lg bg-bg-hover/60 p-2.5">
                    <span className="uppercase tracking-[0.1em] text-muted">Memory footprint</span>
                    <span className="font-mono text-text">{sizeBytes != null ? gigabytes(sizeBytes) : 'idle'}</span>
                  </div>
                </div>
                {!!current.capacityWaiting && (
                  <div className="mt-3 rounded-lg border border-warn/40 bg-warn/10 p-2.5 text-xs text-text">
                    Waiting for capacity: {current.capacityWaiting}
                  </div>
                )}
                {!!current.lastError && (
                  <div className="mt-3 break-words rounded-lg border border-warn/40 bg-warn/10 p-2.5 text-xs text-text">
                    Owner last error: {current.lastError}
                  </div>
                )}
                <div className="mt-3 flex flex-wrap gap-2">
                  <Btn
                    primary
                    disabled={anyBusy || refreshing || current.state === 'ready' || current.state === 'starting' || current.state === 'stopping'}
                    onClick={() => void act('ensure', model.id)}
                  >
                    <Play className="lucide-inline" size={14} />
                    {thisBusy || current.state === 'starting' ? 'Loading' : 'Load model'}
                  </Btn>
                  <Btn
                    disabled={anyBusy || refreshing || !canUnload || current.state === 'stopping'}
                    onClick={() => void act('unload', model.id)}
                  >
                    <Square className="lucide-inline" size={14} />
                    {thisBusy || current.state === 'stopping' ? 'Unloading' : 'Unload model'}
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
            <Btn onClick={() => void runDoctor()} disabled={anyBusy || refreshing}>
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
            <Btn onClick={() => void showLogs()} disabled={anyBusy || refreshing}>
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
