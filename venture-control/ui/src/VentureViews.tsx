import { useCallback, useEffect, useState } from 'react'
import { useAppApi, useChatLauncher } from '@kirocrew/app-sdk'
import { Badge } from '@kirocrew/app-sdk/ui'
import { FILES_NOTE, VENTURES_PATH, ventureViewPath } from './business-views.mjs'

type AnyRow = Record<string, any>
const buttonClass = 'rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50 text-sm'
const miniButtonClass = 'rounded border border-border px-2 py-1 hover:bg-bg-hover text-xs'
const cardClass = 'rounded-lg border border-border p-4 space-y-2'

function useVentureFetch(path: string | null) {
  const api = useAppApi()
  const [data, setData] = useState<AnyRow | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [rev, setRev] = useState(0)
  const refresh = useCallback(() => setRev((v) => v + 1), [])

  useEffect(() => {
    if (!path) { setData(null); return }
    const abort = new AbortController()
    setLoading(true); setError(null)
    ;(async () => {
      try {
        const res = await api.raw(path, { method: 'GET', signal: abort.signal, cache: 'no-store' })
        const body = JSON.parse(await res.text() || '{}')
        if (!res.ok) throw new Error(body.reason || body.error || `HTTP ${res.status}`)
        if (!abort.signal.aborted) setData(body)
      } catch (e) {
        if (!abort.signal.aborted) setError(e instanceof Error ? e.message : 'Read failed')
      } finally {
        if (!abort.signal.aborted) setLoading(false)
      }
    })()
    return () => abort.abort()
  }, [api, path, rev])

  return { data, loading, error, refresh }
}

function VentureBar({ slug, onSelect, onSetup }: { slug: string; onSelect: (s: string) => void; onSetup: () => void }) {
  const { data, loading, error, refresh } = useVentureFetch(VENTURES_PATH)
  const ventures: AnyRow[] = data?.ventures || []

  useEffect(() => {
    if (ventures.length && !ventures.some((v) => v.slug === slug)) {
      onSelect(ventures[0].slug)
    }
  }, [ventures, slug, onSelect])

  return <div className="rounded-lg border border-border p-3 space-y-2">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div className="text-sm font-semibold">Ventures ({ventures.length})</div>
      <div className="flex gap-2">
        <button type="button" className={buttonClass} onClick={refresh}>Refresh</button>
        {data?.status === 'unconfigured' ? <button type="button" className={buttonClass} onClick={onSetup}>Workspace setup</button> : null}
      </div>
    </div>
    {loading ? <div role="status" aria-live="polite" className="text-xs text-muted">Reading ~/Business/Ventures/...</div> : null}
    {error ? <div role="status" aria-live="polite" className="text-xs text-danger">{error}</div> : null}
    {data?.reason ? <div role="status" aria-live="polite" className="text-xs text-muted">{data.reason}</div> : null}
    {data?.truncated ? <div role="status" className="text-xs text-muted">Showing first 100 items (list truncated).</div> : null}
    <div className="flex flex-wrap gap-2">
      {ventures.map((v) => (
        <button key={v.slug} type="button" onClick={() => onSelect(v.slug)}
          className={buttonClass + (v.slug === slug ? ' border-accent bg-bg-hover font-semibold text-accent' : '')}>
          {v.name || v.slug}
          {v.open_blockers ? <span className="ml-2 text-xs text-danger">({v.open_blockers} blockers)</span> : null}
          {v.pending_decisions ? <span className="ml-1 text-xs text-muted">· {v.pending_decisions} Q</span> : null}
        </button>
      ))}
    </div>
    <div className="text-xs text-muted">{FILES_NOTE}</div>
  </div>
}

export function VentureCommandView({ slug, onSelect, onSetup }: { slug: string; onSelect: (s: string) => void; onSetup: () => void }) {
  const { openChat } = useChatLauncher()
  const path = slug ? ventureViewPath('command', slug) : null
  const { data, loading, error, refresh } = useVentureFetch(path)
  const v = data?.venture || {}
  const st = data?.latest_status || {}
  const apps: AnyRow[] = data?.apps || []
  const milestones: AnyRow[] = data?.milestones || []
  const blockers: AnyRow[] = data?.blockers || []
  const decisions: AnyRow[] = data?.decisions || []
  const ventureName = v.name || slug

  const openVentureConductor = (prompt: string) =>
    openChat({ agent: 'venture-control-conductor', folder: 'Venture/Conductor', prompt })
  const openConductorMode = (prompt: string) =>
    openChat({ agent: 'kirocrew-conductor', prompt })

  return <section aria-label="Venture command" className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xl font-semibold">Venture Command</h2>
      <div className="flex flex-wrap gap-2">
        <button type="button" className={buttonClass} onClick={() => openVentureConductor(
          `Review venture "${ventureName}" (~/Business/Ventures/${slug}/). Status: ${st.summary || v.summary || 'unknown'}. Help me resolve its ${blockers.length} blockers and ${decisions.filter((d) => d.status === 'waiting').length} waiting decisions.`
        )}>Ask Venture Conductor</button>
        <button type="button" className={buttonClass} onClick={() => openConductorMode(
          `Work on venture "${ventureName}" (~/Business/Ventures/${slug}/). Current status: ${st.summary || v.summary || 'unknown'}. Propose the next concrete steps across Venture and SWE and ask before any external or irreversible action.`
        )}>Open in Conductor Mode</button>
        <button type="button" className={buttonClass} onClick={refresh}>Reload</button>
      </div>
    </div>
    <VentureBar slug={slug} onSelect={onSelect} onSetup={onSetup} />
    {loading ? <div role="status" aria-live="polite" className="text-sm text-muted">Loading venture command...</div> : null}
    {error ? <div role="status" aria-live="polite" className="text-sm text-danger">{error}</div> : null}
    {data?.truncated ? <div role="status" className="text-xs text-muted">Showing first 100 items per list (truncated).</div> : null}
    {data && data.status === 'live' ? <div className="grid gap-4 md:grid-cols-2">
      <div className={cardClass}>
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">{ventureName}</h3>
          <Badge variant={v.status === 'active' ? 'ok' : 'muted'}>{v.status || 'unknown'}</Badge>
        </div>
        <p className="text-sm">{st.summary || v.summary || 'unknown'}</p>
        <div className="text-xs text-muted">Last updated: {st.last_updated || v.updated_at || 'unknown'}</div>
      </div>

      <div className={cardClass}>
        <h3 className="font-semibold">Pending Questions & Decisions ({decisions.filter((d) => d.status === 'waiting').length} waiting / {decisions.length} total)</h3>
        {decisions.length ? <ul className="space-y-2 text-sm">
          {decisions.map((d, i) => <li key={d.id || i} className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-1 last:border-0">
            <div>
              <Badge variant={d.status === 'waiting' ? 'warn' : 'ok'}>{d.status || 'unknown'}</Badge>{' '}
              <span>{d.question}</span>
            </div>
            <button type="button" className={miniButtonClass} onClick={() => openVentureConductor(
              `For venture "${ventureName}" (${slug}), help me decide on: "${d.question}". Update ~/Business/Ventures/${slug}/decisions.json once I confirm.`
            )}>Decide in chat</button>
          </li>)}
        </ul> : <div className="text-sm text-muted">No pending questions.</div>}
      </div>

      <div className={cardClass}>
        <h3 className="font-semibold">Apps & Projects ({apps.length})</h3>
        {apps.length ? <ul className="space-y-2 text-sm">
          {apps.map((a, i) => <li key={a.slug || i} className="rounded border border-border p-2 space-y-1">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium">{a.name || a.slug}</span>
              <div className="flex items-center gap-2">
                <Badge variant="muted">{a.stage || 'unknown'}</Badge>
                <button type="button" className={miniButtonClass} onClick={() => openConductorMode(
                  `Work on app "${a.name || a.slug}" (platform: ${a.platform || 'unknown'}, stage: ${a.stage || 'unknown'}) under venture "${ventureName}". Next step: ${a.next_step || 'review status'}.${a.blocker ? ' Blocker: ' + a.blocker : ''}`
                )}>Open in Conductor</button>
              </div>
            </div>
            <div className="text-xs text-muted">Platform: {a.platform || 'unknown'} · Next: {a.next_step || 'unknown'}</div>
            {a.privacy_manifest ? <div className="text-xs text-muted">PrivacyInfo: {a.privacy_manifest} · TestFlight: {a.testflight || 'unknown'}</div> : null}
            {a.blocker ? <div className="text-xs text-danger">Blocker: {a.blocker}</div> : null}
          </li>)}
        </ul> : <div className="text-sm text-muted">No app projects tracked in this venture yet.</div>}
      </div>

      <div className={cardClass}>
        <h3 className="font-semibold">Blockers & Missing Steps ({blockers.length})</h3>
        {blockers.length ? <ul className="space-y-2 text-sm">
          {blockers.map((b, i) => <li key={b.id || i} className="rounded border border-border p-2 space-y-1">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium">{b.title}</span>
              <div className="flex items-center gap-2">
                <Badge variant={b.severity === 'high' ? 'warn' : 'muted'}>{b.severity || 'unknown'}</Badge>
                <button type="button" className={miniButtonClass} onClick={() => openConductorMode(
                  `Help resolve blocker "${b.title}" for venture "${ventureName}" (${slug}).${Array.isArray(b.missing_steps) && b.missing_steps.length ? ' Missing steps: ' + b.missing_steps.join('; ') : ''}`
                )}>Resolve in chat</button>
              </div>
            </div>
            {Array.isArray(b.missing_steps) && b.missing_steps.length ? <ul className="list-disc pl-4 text-xs text-muted">
              {b.missing_steps.map((s: string, j: number) => <li key={j}>{s}</li>)}
            </ul> : null}
          </li>)}
        </ul> : <div className="text-sm text-muted">No blockers listed.</div>}
      </div>

      <div className={cardClass + ' md:col-span-2'} style={{ gridColumn: '1 / -1' }}>
        <h3 className="font-semibold">Milestones ({milestones.length})</h3>
        {milestones.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm">
          <thead><tr className="border-b border-border text-xs text-muted">
            <th className="p-2">Milestone</th><th className="p-2">Target</th><th className="p-2">Status</th><th className="p-2">Evidence</th>
          </tr></thead>
          <tbody>{milestones.map((m, i) => <tr key={m.id || i} className="border-b border-border">
            <td className="p-2">{m.title}</td>
            <td className="p-2 text-xs text-muted">{m.target || 'unknown'}</td>
            <td className="p-2"><Badge variant={m.status === 'done' ? 'ok' : 'muted'}>{m.status || 'unknown'}</Badge></td>
            <td className="p-2 text-xs text-muted">{m.evidence || '—'}</td>
          </tr>)}</tbody>
        </table></div> : <div className="text-sm text-muted">No milestones yet.</div>}
      </div>
    </div> : null}
  </section>
}

export function VentureGrowthView({ slug, onSelect, onSetup }: { slug: string; onSelect: (s: string) => void; onSetup: () => void }) {
  const { openChat } = useChatLauncher()
  const path = slug ? ventureViewPath('growth', slug) : null
  const { data, loading, error, refresh } = useVentureFetch(path)
  const channels: AnyRow[] = data?.channels || []

  return <section aria-label="Growth and presence" className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xl font-semibold">Online Presence & Growth</h2>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="muted">Live telemetry: {data?.telemetry_status || 'unknown'}</Badge>
        <button type="button" className={buttonClass} onClick={() => openChat({
          agent: 'venture-control-conductor',
          folder: 'Venture/Conductor',
          prompt: `Review growth channels for venture "${slug}" (~/Business/Ventures/${slug}/growth.json) and draft the next high-leverage action for LinkedIn, Hugging Face, GitHub OSS, or luismachado.dev (drafts only; ask before anything public).`
        })}>Plan growth in chat</button>
        <button type="button" className={buttonClass} onClick={refresh}>Reload</button>
      </div>
    </div>
    <VentureBar slug={slug} onSelect={onSelect} onSetup={onSetup} />
    {loading ? <div role="status" aria-live="polite" className="text-sm text-muted">Loading growth channels...</div> : null}
    {error ? <div role="status" aria-live="polite" className="text-sm text-danger">{error}</div> : null}
    <div className="grid gap-4 md:grid-cols-2">
      {channels.map((c, i) => <div key={c.channel || i} className={cardClass}>
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">{c.channel}</h3>
          <Badge variant={c.status === 'active' ? 'ok' : 'muted'}>{c.status || 'unknown'}</Badge>
        </div>
        <p className="text-sm">{c.goal || 'unknown'}</p>
        <div className="text-xs text-muted">Snapshot: {c.metric || 'unknown'}</div>
        <div className="text-xs">Next: {c.next_action || 'unknown'}</div>
      </div>)}
    </div>
    {!loading && data && !channels.length ? <div role="status" className="text-sm text-muted">No growth channels configured for {slug}.</div> : null}
  </section>
}

export function VentureComputeView({ slug, onSelect, onSetup }: { slug: string; onSelect: (s: string) => void; onSetup: () => void }) {
  const { openChat } = useChatLauncher()
  const path = slug ? ventureViewPath('compute', slug) : null
  const { data, loading, error, refresh } = useVentureFetch(path)
  const local = data?.local || {}
  const cloud: AnyRow[] = data?.cloud || []

  return <section aria-label="Compute and quotas" className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xl font-semibold">Compute & Quota Budgets</h2>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="muted">Live host telemetry: {data?.telemetry_status || 'unknown'}</Badge>
        <button type="button" className={buttonClass} onClick={() => openChat({
          agent: 'kirocrew-conductor',
          prompt: `Review compute & quota allocation for venture "${slug}" (~/Business/Ventures/${slug}/compute-budget.json) and suggest which tasks should run on local oMLX vs cloud IDE quotas.`
        })}>Optimize in Conductor</button>
        <button type="button" className={buttonClass} onClick={refresh}>Reload</button>
      </div>
    </div>
    <VentureBar slug={slug} onSelect={onSelect} onSetup={onSetup} />
    {loading ? <div role="status" aria-live="polite" className="text-sm text-muted">Loading compute budgets...</div> : null}
    {error ? <div role="status" aria-live="polite" className="text-sm text-danger">{error}</div> : null}
    {data ? <div className="grid gap-4 md:grid-cols-2">
      <div className={cardClass}>
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Local Compute ({data.period || 'unknown'})</h3>
          <Badge variant="muted">Budget file</Badge>
        </div>
        <div className="text-sm">Provider: {local.provider || 'unknown'}</div>
        <div className="text-sm">Budgeted hours: {local.allocated_hours ?? 'unknown'}</div>
        <div className="text-xs text-muted">Live host telemetry: {data.telemetry_status || 'unknown'}</div>
        {local.note ? <div className="text-xs text-muted">{local.note}</div> : null}
      </div>
      <div className={cardClass}>
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Cloud / IDE Quotas ({data.period || 'unknown'})</h3>
          <Badge variant="muted">Budget file</Badge>
        </div>
        {cloud.length ? <ul className="space-y-2 text-sm">
          {cloud.map((c, i) => <li key={c.provider || i} className="border-b border-border pb-1 last:border-0">
            <div className="font-medium">{c.provider}: {c.allocated ?? 'unknown'} {c.unit || ''} (budgeted)</div>
            <div className="text-xs text-muted">Live telemetry: {data.telemetry_status || 'unknown'}{c.note ? ' · ' + c.note : ''}</div>
          </li>)}
        </ul> : <div role="status" className="text-sm text-muted">No cloud quotas configured.</div>}
      </div>
    </div> : null}
  </section>
}
