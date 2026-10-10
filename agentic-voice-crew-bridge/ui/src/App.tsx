import { useAppApi, useAppEvents, useNavBadge, useNavigate } from '@kirocrew/app-sdk'
import {
  Badge,
  Btn,
  Card,
  CardTitle,
  EmptyState,
  Input,
  PageHeader,
  SegmentedControl,
  StatCard,
  Toggle,
} from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useState } from 'react'

// App SDK paths are relative to this app's reverse-proxy namespace. The host
// injects the app token and proxy signature; do not prefix with /api/apps/... .
const API = '/apps/agentic-voice-crew-bridge/api'
const OUTPUTS = ['computer', 'phone', 'both', 'silent'] as const
const ROLES = ['voice_command', 'task_summary', 'planning', 'background_monitor'] as const
const SELECT_CLASS = 'mt-1.5 w-full rounded-md border border-border bg-bg-elevated px-3 py-2 text-sm text-text outline-none focus-ring disabled:cursor-not-allowed disabled:opacity-40'

// Fallback instructions for a cloud speech profile that has never stored any.
// A save MUST NOT overwrite a persisted identity/instructions value with this:
// the xAI qualification receipt is bound to the exact
// (model, voice, instructions, allowToolProposals) tuple, so clobbering the
// stored text invalidates the receipt and fails the route closed until a fresh
// canary runs. The panel therefore re-sends the runtime's persisted value and
// only uses this constant when no stored value exists yet.
const FALLBACK_VOICE_PROFILE_INSTRUCTIONS = 'You are Luis’s Agentic Voice coordinator. Announce verified KiroCrew completion, pending, failure, and approval-required states. Never claim a tool ran before a receipt.'

const ROLE_LABEL: Record<string, string> = {
  voice_command: 'Voice command',
  task_summary: 'Task summary',
  planning: 'Planning',
  background_monitor: 'Background monitor',
}

type Config = any
type VoiceAgent = {
  id: string
  provider: string
  label: string
  model: string
  components?: Record<string, string>
  mode: string
  realtime: boolean | string
  toolCalling: string
  billing: Record<string, number | string | null>
  status: string
  notes: string
}
type Runtime = { slots: any[]; status: any; usage: any; voice: any; control: any; voiceRuntime: any }
type Activity = { event: string; at: string; data: any }
type View = 'overview' | 'agents' | 'routing' | 'limits' | 'activity'

type AgentRuntime = {
  available?: boolean
  agentId?: string
  requestedBackend?: string
  effectiveBackend?: string
  state?: string | null
  reason?: string | null
}

const PROFILE_STATUS_PRIORITY: Record<string, number> = { current: 4, composed: 3, candidate: 2, deprecated: 1 }

function providerLabel(provider: string): string {
  switch (provider.toLowerCase()) {
    case 'local': return 'Local'
    case 'openrouter': return 'OpenRouter'
    case 'grok':
    case 'xai': return 'Direct xAI'
    default: return provider || 'Unknown provider'
  }
}

function profileLabel(agent: VoiceAgent): string {
  const label = String(agent.label || agent.model || agent.id)
  const provider = providerLabel(agent.provider)
  return label.toLowerCase().startsWith(provider.toLowerCase()) ? label : `${provider} · ${label}`
}

function isDeepSeek(agent: VoiceAgent): boolean {
  return `${agent.label} ${agent.model}`.toLowerCase().includes('deepseek')
}

function profileKey(agent: VoiceAgent): string {
  const provider = String(agent.provider || 'unknown').trim().toLowerCase()
  const model = String(agent.model || '').trim().toLowerCase()
  return `${provider}::${model || `label:${String(agent.label || agent.id).trim().toLowerCase()}`}`
}

function collapseCatalog(profiles: VoiceAgent[]): { profiles: VoiceAgent[]; hiddenRows: number; hiddenDeepSeekRows: number } {
  const unique = new Map<string, VoiceAgent>()
  let hiddenRows = 0
  let hiddenDeepSeekRows = 0
  profiles.forEach((profile) => {
    const key = profileKey(profile)
    const existing = unique.get(key)
    if (!existing) {
      unique.set(key, profile)
      return
    }
    const candidatePriority = PROFILE_STATUS_PRIORITY[profile.status] || 0
    const existingPriority = PROFILE_STATUS_PRIORITY[existing.status] || 0
    if (candidatePriority > existingPriority) unique.set(key, profile)
    hiddenRows += 1
    if (isDeepSeek(profile) || isDeepSeek(existing)) hiddenDeepSeekRows += 1
  })
  return { profiles: Array.from(unique.values()), hiddenRows, hiddenDeepSeekRows }
}

export function runtimeStatus(health?: AgentRuntime): { label: string; detail: string; variant: 'ok' | 'warn' | 'muted' } {
  if (health?.available) return { label: 'Runtime ready', detail: health.effectiveBackend || health.requestedBackend || 'accepted backend readback', variant: 'ok' }
  switch (health?.state) {
    case 'pending_runtime_adapter': return { label: 'Pending runtime adapter', detail: health.reason || 'Provider is catalogued but not accepted by the current runtime.', variant: 'warn' }
    case 'qualification_pending': return { label: 'Qualification required', detail: health.reason || 'Authenticate this provider and complete its bounded realtime canary.', variant: 'warn' }
    case 'catalog_only': return { label: 'Catalog only', detail: health.reason || 'No accepted socket transport; this profile cannot be started.', variant: 'warn' }
    case 'unsupported_legacy_backend': return { label: 'Unsupported runtime', detail: health.reason || 'This deprecated backend is not silently substituted.', variant: 'warn' }
    case 'runtime_unavailable': return { label: 'Runtime unavailable', detail: health.reason || 'The bounded runtime health readback did not complete.', variant: 'warn' }
    case 'unknown_agent': return { label: 'Runtime not catalogued', detail: health.reason || 'No runtime mapping exists for this catalog profile.', variant: 'muted' }
    default: return { label: 'Runtime check unavailable', detail: 'No accepted runtime readback is available for this profile.', variant: 'muted' }
  }
}

function slotId(slot: any): string {
  return String(slot?.id || slot?.key || slot?.slotKey || '')
}

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value))
}

function setAt(config: Config, path: string[], value: any): Config {
  const next = clone(config)
  let cursor = next
  path.slice(0, -1).forEach((key) => { cursor = cursor[key] })
  cursor[path[path.length - 1]] = value
  return next
}

function shortJson(value: any): string {
  try {
    return JSON.stringify(value).slice(0, 220)
  } catch {
    return ''
  }
}

function activitySummary(event: string, data: any): string {
  const value = data && typeof data === 'object' ? data : {}
  const subject = String(value.title || value.task || value.summary || value.message || value.slot || '').trim()
  const tool = String(value.toolName || value.tool || value.name || '').trim()
  const decision = String(value.decision || value.status || '').trim()
  switch (event) {
    case 'chat_done': return subject ? `Chat finished · ${subject}` : 'Chat finished with a KiroCrew receipt.'
    case 'chat_error': return subject ? `Chat failed · ${subject}` : 'Chat failed; review the KiroCrew error receipt.'
    case 'chat_status': return decision ? `Chat status · ${decision}` : 'Chat status updated; work remains pending.'
    case 'tool_call': return tool ? `Tool requested · ${tool}` : 'Tool call requested; approval may be required.'
    case 'tool_result': return tool ? `Tool receipt received · ${tool}` : 'Tool execution receipt received.'
    case 'approval': return subject ? `Approval required · ${subject}` : 'Approval required before execution.'
    case 'approval_resolved': return decision ? `Approval resolved · ${decision}` : 'Approval decision received.'
    case 'task_update': return subject ? `Task pending/update · ${subject}` : 'Task is pending or has an updated status.'
    case 'task_complete': return subject ? `Task completed · ${subject}` : 'Task completed with a KiroCrew receipt.'
    case 'subagent_done': return subject ? `Subagent finished · ${subject}` : 'Subagent finished with a receipt.'
    case 'voice_complete': return 'Voice response completed.'
    case 'voice_error': return subject ? `Voice failed · ${subject}` : 'Voice response failed; no success is claimed.'
    case 'proactive_notification': return subject ? `Proactive notification · ${subject}` : 'Proactive notification received.'
    case 'session_summary': return subject ? `Session summary · ${subject}` : 'Session summary received.'
    case 'message_sent': return subject ? `Command sent · ${subject}` : 'Command accepted by KiroCrew.'
    default: return subject || event.split('_').join(' ')
  }
}

export default function AgenticVoiceCrewBridge() {
  const api = useAppApi()
  const setBadge = useNavBadge()
  const navigate = useNavigate()
  const [config, setConfig] = useState<Config | null>(null)
  const [runtime, setRuntime] = useState<Runtime>({ slots: [], status: null, usage: null, voice: null, control: null, voiceRuntime: null })
  const [voiceAgents, setVoiceAgents] = useState<VoiceAgent[]>([])
  const [agentRuntime, setAgentRuntime] = useState<Record<string, AgentRuntime>>({})
  const [catalogSummary, setCatalogSummary] = useState({ hiddenRows: 0, hiddenDeepSeekRows: 0 })
  const [activity, setActivity] = useState<Activity[]>([])
  const [view, setView] = useState<View>('overview')
  const [selectedSlot, setSelectedSlot] = useState('')
  const [draft, setDraft] = useState('')
  const [message, setMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [cloudProvider, setCloudProvider] = useState<'xai' | 'openrouter'>('xai')
  const [cloudModel, setCloudModel] = useState('grok-voice-think-fast-2.0')
  const [cloudVoice, setCloudVoice] = useState('eve')
  const [cloudKey, setCloudKey] = useState('')
  const [cloudAcknowledged, setCloudAcknowledged] = useState(false)
  const [cloudEnabled, setCloudEnabled] = useState(false)
  const [cloudTools, setCloudTools] = useState(false)
  const [credentialSaving, setCredentialSaving] = useState(false)

  const pushActivity = useCallback((event: string, data: any) => {
    setActivity((previous) => [
      { event, at: new Date().toLocaleTimeString(), data },
      ...previous,
    ].slice(0, 16))
  }, [])

  const refresh = useCallback(async () => {
    setRefreshing(true)
    setMessage('')
    try {
      const configResponse = await api.get(`${API}/config`)
      const nextConfig = configResponse.config || configResponse
      setConfig(nextConfig)
      if (!String(nextConfig?.integration?.trustedTailnetHost || '').trim()) void detectTailnetHost()
      const results = await Promise.allSettled([
        api.get('/api/chat/slots'),
        api.get('/api/status'),
        api.get(`${API}/usage`),
        api.get(`${API}/voice/health`),
        api.get(`${API}/voice-agents`),
        api.get(`${API}/voice/control`),
        api.get(`${API}/voice/runtime-health?agentId=${encodeURIComponent(nextConfig?.voice?.defaultAgentId || '')}`),
      ])
      const slots = results[0].status === 'fulfilled' ? results[0].value : []
      const status = results[1].status === 'fulfilled' ? results[1].value : null
      const usage = results[2].status === 'fulfilled' ? results[2].value : null
      const voice = results[3].status === 'fulfilled' ? results[3].value : null
      const agents = results[4].status === 'fulfilled' ? results[4].value : null
      const control = results[5].status === 'fulfilled' ? results[5].value : null
      const voiceRuntime = results[6].status === 'fulfilled' ? results[6].value : null
      const catalog = collapseCatalog(Array.isArray(agents?.profiles) ? agents.profiles : [])
      const runtimeChecks = await Promise.allSettled(catalog.profiles.map((agent) => (
        api.get(`${API}/voice/runtime-health?agentId=${encodeURIComponent(agent.id)}`)
      )))
      const runtimeByAgent: Record<string, AgentRuntime> = {}
      runtimeChecks.forEach((result, index) => {
        if (result.status === 'fulfilled') runtimeByAgent[catalog.profiles[index].id] = result.value
      })
      setVoiceAgents(catalog.profiles)
      setAgentRuntime(runtimeByAgent)
      setCatalogSummary({ hiddenRows: catalog.hiddenRows, hiddenDeepSeekRows: catalog.hiddenDeepSeekRows })
      setRuntime({ slots: Array.isArray(slots) ? slots : [], status, usage, voice, control, voiceRuntime })
      if (!selectedSlot && Array.isArray(slots) && slots.length > 0) setSelectedSlot(slotId(slots[0]))
      if (results.some((result) => result.status === 'rejected') || runtimeChecks.some((result) => result.status === 'rejected')) {
        setMessage('Some runtime readbacks are unavailable; unknown values remain unknown.')
      }
    } catch (error: any) {
      setMessage(error?.message || 'Could not load the bridge configuration.')
    } finally {
      setRefreshing(false)
    }
  }, [api, selectedSlot])

  useEffect(() => { refresh() }, [refresh])

  // Subscribe only to event names the gateway's scope gate recognises. 'slots' and
  // 'slot_patch' are not among them (the slot frames are Tier-1 and delivered by
  // scope, not by name), and subscribing to them logged "not recognized by the
  // gateway's scope gate" on every load. The slot list is instead refreshed from
  // the recognised per-slot activity events, which is when it can actually change.
  useAppEvents('chat_done', (data: any) => { pushActivity('chat_done', data); refresh() })
  useAppEvents('chat_status', (data: any) => { pushActivity('chat_status', data); refresh() })
  useAppEvents('tool_call', (data: any) => { pushActivity('tool_call', data) })
  useAppEvents('tool_result', (data: any) => { pushActivity('tool_result', data) })
  useAppEvents('approval', (data: any) => { pushActivity('approval', data) })
  useAppEvents('approval_resolved', (data: any) => { pushActivity('approval_resolved', data) })
  useAppEvents('subagent_done', (data: any) => { pushActivity('subagent_done', data) })
  useAppEvents('voice_complete', (data: any) => { pushActivity('voice_complete', data) })
  useAppEvents('voice_error', (data: any) => { pushActivity('voice_error', data) })
  useAppEvents('session_summary', (data: any) => { pushActivity('session_summary', data) })

  useEffect(() => {
    const pending = activity.filter((item) => item.event === 'approval').length
    setBadge(pending)
  }, [activity, setBadge])

  const activeSlots = runtime.slots.filter((slot) => slot?.running).length
  const selected = runtime.slots.find((slot) => slotId(slot) === selectedSlot)
  const selectedVoiceAgent = voiceAgents.find((agent) => agent.id === config?.voice?.defaultAgentId)
  const cloudProfiles = voiceAgents.filter((agent) => cloudProvider === 'xai' ? agent.provider === 'grok' || agent.provider === 'xai' : agent.provider === 'openrouter')
  const cloudAgent = (cloudProvider === 'openrouter' ? cloudProfiles.find((agent) => agent.id === 'openrouter-grok-voice-pipeline') : undefined) || cloudProfiles.find((agent) => agent.status === 'current') || cloudProfiles[0]
  const cloudRuntime = cloudAgent ? runtimeStatus(agentRuntime[cloudAgent.id]) : null

  const saveConfig = async (next: Config) => {
    setSaving(true)
    setMessage('')
    try {
      const response = await api.put(`${API}/config`, next)
      setConfig(response.config || next)
      setMessage('Policy saved. Runtime/provider acceptance is still a separate check.')
    } catch (error: any) {
      setMessage(error?.message || 'Could not save policy.')
    } finally {
      setSaving(false)
    }
  }

  const detectTailnetHost = async () => {
    // Hands-free path: the page itself already lives on the secure origin when
    // the owner is on the phone, and the backend reads KiroCrew's own
    // dashboard URL otherwise. Nothing is guessed.
    const pageHost = window.location.hostname
    const looksLocal = !pageHost || pageHost === 'localhost' || pageHost === '127.0.0.1' || pageHost === '::1'
    if (!looksLocal) {
      update(['integration', 'trustedTailnetHost'], pageHost)
      setMessage(`Detected ${pageHost} from this page. Review it, then Save output policy.`)
      return
    }
    try {
      const value = await api.get(`${API}/integration/tailnet-suggest`)
      const host = String(value?.host || '')
      if (!host) {
        setMessage('No Tailnet host could be detected from the KiroCrew dashboard URL. Enter it manually.')
        return
      }
      update(['integration', 'trustedTailnetHost'], host)
      setMessage(`Detected Tailnet host ${host} from the KiroCrew dashboard URL. Review it, then Save output policy.`)
    } catch (error: any) {
      setMessage(error?.message || 'Tailnet detection is unavailable until the app backend restarts.')
    }
  }

  const update = (path: string[], value: any) => {
    if (!config) return
    setConfig(setAt(config, path, value))
  }

  const sendToSelectedSlot = async () => {
    if (!config || !selectedSlot || !draft.trim()) return
    const agentId = config.voice.roleAgents.voice_command
    const route = voiceAgents.find((agent) => agent.id === agentId)
    if (!route) {
      setMessage('The selected voice agent is not in the app catalog.')
      return
    }
    if (!window.confirm(`Send this message to ${selected?.name || selectedSlot}?\n\n${draft.trim()}`)) return
    setMessage('Checking and reserving policy budget…')
    try {
      const reservation = await api.post(`${API}/policy/reserve`, {
        operation: 'voice',
        provider: route.provider,
        requestedMinutes: Math.min(config.caps.maxTurnMinutes, 1),
        toolCalls: 0,
      })
      if (!reservation.allowed) {
        setMessage(`Blocked by policy: ${reservation.reason}`)
        return
      }
      try {
        // POST /api/chat streams SSE. The App SDK intentionally exposes JSON
        // helpers only, so a successful HTTP submission may surface as a JSON
        // parse error after the Gateway has accepted the stream. Completion is
        // confirmed separately through useAppEvents('chat_done').
        try {
          await api.post('/api/chat', { slot: selectedSlot, message: draft.trim() })
        } catch (error: any) {
          const detail = String(error?.message || error || '')
          if (!detail.includes('Unexpected token') && !detail.includes('Unexpected end')) throw error
        }
      } catch (error) {
        if (reservation.reservationId) await api.post(`${API}/policy/release`, { reservationId: reservation.reservationId })
        throw error
      }
      pushActivity('message_sent', { slot: selectedSlot, voiceAgent: route.id, provider: route.provider, model: route.model })
      setDraft('')
      setMessage('Voice command accepted by KiroCrew. One app-admitted voice minute was reserved; wait for a verified completion receipt.')
      await refresh()
    } catch (error: any) {
      setMessage(error?.message || 'The message was not sent.')
    }
  }

  const voiceAgentLabel = (agentId: string) => voiceAgents.find((agent) => agent.id === agentId)?.label || 'Unknown voice agent'

  const saveCloudVoiceProfile = async () => {
    if (!cloudKey.trim()) {
      setMessage(`Enter the ${cloudProvider === 'xai' ? 'xAI' : 'OpenRouter'} key for this one-time write-only handoff. The app will clear the field after submission.`)
      return
    }
    const rows = runtime.control?.speechProviders?.providers
    const current = Array.isArray(rows) ? rows.find((row: any) => row?.providerID === cloudProvider) : null
    const operationID = typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function' ? crypto.randomUUID() : `${Date.now()}-voice-profile`
    setCredentialSaving(true)
    setMessage(`Forwarding the ${cloudProvider === 'xai' ? 'xAI' : 'OpenRouter'} credential through the authenticated write-only gateway…`)
    try {
      await api.put(`${API}/voice/providers/${cloudProvider}`, {
        operationID,
        expectedRevision: current?.revision || 'unconfigured',
        model: cloudProvider === 'openrouter' ? 'x-ai/grok-4.6' : cloudModel,
        voice: cloudVoice,
        // Re-send the currently persisted instructions so a save never clobbers
        // the stored identity (and never invalidates the qualification receipt by
        // silently reverting to a hardcoded string). Only fall back to the named
        // constant when the profile has no stored instructions yet.
        instructions: typeof current?.instructions === 'string' && current.instructions.trim() ? current.instructions : FALLBACK_VOICE_PROFILE_INSTRUCTIONS,
        enabled: cloudEnabled,
        cloudProcessingAcknowledged: cloudAcknowledged,
        allowToolProposals: cloudProvider === 'openrouter' ? false : cloudTools,
        apiKey: cloudKey,
      })
      setCloudKey('')
      setMessage(`${cloudProvider === 'xai' ? 'xAI' : 'OpenRouter'} profile submitted to Agentic Voice’s owner-private speech store. Runtime health still decides whether a metered call may start.`)
      await refresh()
    } catch (error: any) {
      setCloudKey('')
      setMessage(error?.message || `The secure ${cloudProvider === 'xai' ? 'xAI' : 'OpenRouter'} profile handoff was not accepted.`)
    } finally {
      setCredentialSaving(false)
    }
  }

  if (!config) {
    return (
      <div className="flex h-full min-h-0 flex-col bg-bg text-text">
        <PageHeader title="Wanda" subtitle="Loading policy and runtime readback…" />
        <div className="px-4 py-6 text-sm text-muted md:px-6">{message || 'Loading…'}</div>
      </div>
    )
  }

  return (
    <div className="flex h-full min-h-0 flex-col bg-bg text-text">
      <PageHeader
        title="Wanda"
        subtitle="Receipt-bound voice control for KiroCrew"
        actions={<Btn primary onClick={refresh} disabled={refreshing}>{refreshing ? 'Refreshing…' : 'Refresh runtime'}</Btn>}
      />
      <div className="flex-1 min-h-0 overflow-y-auto px-4 pb-10 md:px-6">
        <div className="mb-5 rounded-xl border border-border bg-bg-hover/40 p-3 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <span className={'h-2.5 w-2.5 shrink-0 rounded-full ' + (runtime.voiceRuntime?.available ? 'bg-ok' : 'bg-warn')} />
              <div className="min-w-0">
                <div className="text-xs font-semibold uppercase tracking-[0.12em] text-text-strong">
                  {runtime.voiceRuntime?.available ? 'Selected voice runtime ready' : 'Voice runtime not accepted'}
                </div>
                <div className="mt-0.5 truncate text-[11px] text-muted">
                  {runtime.voiceRuntime?.available
                    ? runtime.voiceRuntime.effectiveBackend || runtime.voiceRuntime.requestedBackend || 'backend unknown'
                    : runtime.voiceRuntime?.reason || 'Runtime readback unavailable'}
                </div>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={runtime.control?.connected ? 'ok' : 'muted'}>{runtime.control?.connected ? 'control authenticated' : 'control offline'}</Badge>
              <Badge variant="muted">{runtime.usage?.source || 'usage unknown'}</Badge>
            </div>
          </div>
        </div>

        {message && <div className="mb-5 rounded-lg border border-border bg-bg-hover px-3 py-2 text-sm text-text">{message}</div>}

        <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-6">
          <StatCard label="Active slots" value={activeSlots} accent />
          <StatCard label="Visible slots" value={runtime.slots.length} />
          <StatCard label="Voice agents" value={voiceAgents.length || 'unknown'} />
          <StatCard label="Voice minutes" value={runtime.usage?.admitted?.voiceMinutes ?? 'unknown'} />
          <StatCard label="Voice control" value={runtime.voice?.connected ? 'connected' : 'offline'} />
          <StatCard label="Selected runtime" value={runtime.voiceRuntime?.available ? 'ready' : runtime.voiceRuntime?.state || 'unknown'} />
        </div>

        <div className="mb-5 overflow-x-auto pb-1">
          <SegmentedControl
            segments={[
              { key: 'overview', label: 'Overview' },
              { key: 'agents', label: 'Voice agents', count: voiceAgents.length },
              { key: 'routing', label: 'Routing' },
              { key: 'limits', label: 'Limits' },
              { key: 'activity', label: 'Activity', count: activity.length },
            ]}
            value={view}
            onChange={(value) => setView(value as View)}
          />
        </div>

        {view === 'overview' && (
          <div className="grid gap-5 xl:grid-cols-[minmax(0,1.15fr)_minmax(320px,.85fr)]">
            <div className="space-y-5">
              <Card>
                <div className="mb-4">
                  <CardTitle>Voice output</CardTitle>
                  <p className="text-[12px] text-muted">Choose where verified announcements play. Phone and multi-output routes remain policy until the physical gateway is accepted.</p>
                </div>
                <div className="grid gap-3 md:grid-cols-2">
                  <label className="text-sm font-medium">Output target
                    <select className={SELECT_CLASS} value={config.voice.outputTarget} onChange={(event) => update(['voice', 'outputTarget'], event.target.value)}>
                      {OUTPUTS.map((target) => <option key={target} value={target}>{target}</option>)}
                    </select>
                  </label>
                  <div className="flex items-center justify-between gap-4 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5">
                    <div><div className="text-sm font-medium">Proactive announcements</div><div className="mt-0.5 text-[11px] text-muted">Speak only receipt-backed task changes.</div></div>
                    <Toggle checked={config.voice.proactiveAnnouncements} onChange={(checked) => update(['voice', 'proactiveAnnouncements'], checked)} label="Proactive announcements" />
                  </div>
                  <label className="text-sm font-medium">Quiet hours start<Input className="mt-1.5 w-full" value={config.voice.quietHoursStart} onChange={(event) => update(['voice', 'quietHoursStart'], event.target.value)} /></label>
                  <label className="text-sm font-medium">Quiet hours end<Input className="mt-1.5 w-full" value={config.voice.quietHoursEnd} onChange={(event) => update(['voice', 'quietHoursEnd'], event.target.value)} /></label>
                  <label className="text-sm font-medium md:col-span-2">Agentic Voice control URL<Input className="mt-1.5 w-full font-mono text-[12px]" value={config.integration.agenticVoiceControlUrl} onChange={(event) => update(['integration', 'agenticVoiceControlUrl'], event.target.value)} /></label>
                  <label className="text-sm font-medium">Runtime health URL<Input className="mt-1.5 w-full font-mono text-[12px]" value={config.integration.voiceRuntimeHealthUrl} onChange={(event) => update(['integration', 'voiceRuntimeHealthUrl'], event.target.value)} /></label>
                  <label className="text-sm font-medium">Runtime WebSocket URL<Input className="mt-1.5 w-full font-mono text-[12px]" value={config.integration.voiceRuntimeWebSocketUrl} onChange={(event) => update(['integration', 'voiceRuntimeWebSocketUrl'], event.target.value)} /></label>
                  <label className="text-sm font-medium md:col-span-2">Trusted Tailnet host
                    <div className="mt-1.5 flex items-center gap-2">
                      <Input className="w-full font-mono text-[12px]" value={config.integration.trustedTailnetHost} placeholder="studio.example.ts.net" onChange={(event) => update(['integration', 'trustedTailnetHost'], event.target.value)} />
                      <Btn onClick={() => void detectTailnetHost()} disabled={saving || refreshing}>Detect</Btn>
                    </div>
                  </label>
                  <p className="text-[11px] text-muted md:col-span-2">Leave the trusted host empty for local-only use. Phone access accepts only this exact lowercase MagicDNS host over TLS.</p>
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
                  <span className="text-[11px] text-muted">Control: {runtime.voice?.connected ? (runtime.voice.state || 'ready') + ' · ' + (runtime.voice.backend || 'backend unknown') : runtime.voice?.reason || 'unknown'}</span>
                  <Btn primary onClick={() => saveConfig(config)} disabled={saving}>{saving ? 'Saving…' : 'Save output policy'}</Btn>
                </div>
              </Card>

              <Card>
                <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
                  <div><CardTitle>Live KiroCrew control</CardTitle><p className="text-[12px] text-muted">Send a confirmed command to one visible KiroCrew slot. KiroCrew keeps approval and execution authority.</p></div>
                  <Badge variant={selected?.running ? 'warn' : selected ? 'ok' : 'muted'}>{selected?.running ? 'running' : selected ? 'idle' : 'no slot'}</Badge>
                </div>
                <label className="text-sm font-medium">Target slot
                  <select className={SELECT_CLASS} value={selectedSlot} onChange={(event) => setSelectedSlot(event.target.value)}>
                    <option value="">Select an owned slot</option>
                    {runtime.slots.map((slot) => <option key={slotId(slot)} value={slotId(slot)}>{slot.name || slot.title || slotId(slot)}</option>)}
                  </select>
                </label>
                <div className="mt-2 text-[11px] text-muted">Voice route: {voiceAgentLabel(config.voice.roleAgents.voice_command)}</div>
                <label className="mt-4 block text-sm font-medium">Confirmed voice command
                  <textarea className="mt-1.5 min-h-[96px] w-full resize-y rounded-md border border-border bg-bg-elevated px-3 py-2 text-sm text-text outline-none focus-ring" value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="This action passes the app policy gate and asks for confirmation." />
                </label>
                <div className="mt-3"><Btn primary onClick={sendToSelectedSlot} disabled={!selectedSlot || !draft.trim()}>Send after confirmation</Btn></div>
              </Card>
            </div>

            <Card>
              <div className="mb-4">
                <CardTitle>Cloud voice credential handoff</CardTitle>
                <p className="text-[12px] text-muted">The credential is forwarded once through the authenticated local control plane. This app does not store, return, or log it. Do not enter a real key in the standalone preview.</p>
              </div>
              <div className="space-y-3">
                <label className="text-sm font-medium">Provider
                  <select className={SELECT_CLASS} value={cloudProvider} onChange={(event) => setCloudProvider(event.target.value as 'xai' | 'openrouter')}>
                    <option value="xai">Direct xAI · runtime readback required</option>
                    <option value="openrouter">OpenRouter · committed-turn Grok voice</option>
                  </select>
                </label>
                <div className="rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">{cloudProvider === 'xai' ? 'xAI runtime state' : 'OpenRouter runtime state'}</span>
                    {cloudRuntime && <Badge variant={cloudRuntime.variant}>{cloudRuntime.label}</Badge>}
                  </div>
                  <p className="mt-1 text-[11px] text-muted">{cloudRuntime?.detail || 'No matching provider profile is present in the current catalog.'}</p>
                </div>
                <label className="text-sm font-medium">Voice model
                  <select className={SELECT_CLASS} value={cloudProvider === 'openrouter' ? 'x-ai/grok-4.6' : cloudModel} onChange={(event) => setCloudModel(event.target.value)} disabled={cloudProvider === 'openrouter'}>
                    {cloudProvider === 'openrouter' ? <option value="x-ai/grok-4.6">x-ai/grok-4.6 · fixed STT → agent → TTS route</option> : <>
                      <option value="grok-voice-think-fast-2.0">grok-voice-think-fast-2.0 · current</option>
                      <option value="grok-voice-think-fast-1.0">grok-voice-think-fast-1.0 · deprecated</option>
                    </>}
                  </select>
                </label>
                <label className="text-sm font-medium">Voice
                  <select className={SELECT_CLASS} value={cloudVoice} onChange={(event) => setCloudVoice(event.target.value)}>
                    {['eve', 'ara', 'rex', 'sal', 'leo'].map((voice) => <option key={voice} value={voice}>{voice}</option>)}
                  </select>
                </label>
                <label className="text-sm font-medium">API key · write-only<Input className="mt-1.5 w-full" type="password" autoComplete="off" value={cloudKey} onChange={(event) => setCloudKey(event.target.value)} placeholder={runtime.control?.connected ? 'One-time owner handoff' : 'Authenticate Agentic Voice first'} disabled={runtime.control?.connected !== true} /></label>
                <div className="flex items-center justify-between gap-3 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5">
                  <span className="text-[12px] text-text">Metered cloud processing acknowledged</span>
                  <Toggle checked={cloudAcknowledged} onChange={setCloudAcknowledged} label="Metered cloud processing acknowledged" />
                </div>
                <div className="flex items-center justify-between gap-3 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5">
                  <span className="text-[12px] text-text">Enable after save</span>
                  <Toggle checked={cloudEnabled} onChange={setCloudEnabled} label="Enable provider after save" />
                </div>
                <div className="flex items-center justify-between gap-3 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5">
                  <span className="text-[12px] text-text">Allow tool proposals</span>
                  <Toggle checked={cloudProvider === 'openrouter' ? false : cloudTools} onChange={setCloudTools} label="Allow voice tool proposals" disabled={cloudProvider === 'openrouter'} />
                </div>
              </div>
              <div className="mt-4 border-t border-border pt-4">
                <Btn primary onClick={saveCloudVoiceProfile} disabled={credentialSaving || runtime.control?.connected !== true}>{credentialSaving ? 'Handing off securely…' : 'Save through Agentic Voice'}</Btn>
                <p className="mt-3 text-[11px] text-muted">Control plane: {runtime.control?.connected ? 'authenticated; storage acceptance still required before paid use' : runtime.control?.reason || 'unknown'}.</p>
              </div>
            </Card>

            <Card>
              <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
                <div>
                  <CardTitle>KiroCrew Secrets</CardTitle>
                  <p className="text-[12px] text-muted">KiroCrew provides an encrypted, owner-only vault at Settings → Secrets. Use it for KiroCrew and MCP credentials.</p>
                </div>
                <Badge variant="ok">host vault</Badge>
              </div>
              <div className="rounded-lg border border-border bg-bg-hover/40 px-3 py-3 text-[12px] text-text">
                <div className="font-medium text-text-strong">Voice keys are kept separate for now.</div>
                <p className="mt-1 text-muted">App Kit apps cannot read KiroCrew secret values, so this bridge will not copy a <span className="font-mono text-[11px]">secret://…</span> reference into Agentic Voice or claim that it activates a provider. xAI and OpenRouter use Agentic Voice’s authenticated owner-private speech store; runtime qualification and exact route health still gate every metered call.</p>
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <Btn onClick={() => navigate('/settings/secrets')}>Open KiroCrew Secrets</Btn>
                <span className="text-[11px] text-muted">Managing a vault entry alone does not enable voice calling.</span>
              </div>
            </Card>
          </div>
        )}

        {view === 'agents' && (
          <Card>
            <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
              <div><CardTitle>Voice-agent profiles</CardTitle><p className="text-[12px] text-muted">Catalogued voice routes only. Provider identity and bounded runtime readback are shown separately; a listed profile is not proof that its provider is live.</p></div>
              <Badge variant="muted">{voiceAgents.length} profiles</Badge>
            </div>
            {catalogSummary.hiddenRows > 0 && <div className="mb-4 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5 text-[11px] text-muted">
              <span className="font-medium text-text">{catalogSummary.hiddenRows} duplicate catalog {catalogSummary.hiddenRows === 1 ? 'row' : 'rows'} collapsed.</span>{' '}
              {catalogSummary.hiddenDeepSeekRows > 0 ? `${catalogSummary.hiddenDeepSeekRows} deprecated/duplicate DeepSeek ${catalogSummary.hiddenDeepSeekRows === 1 ? 'row is' : 'rows are'} hidden so it is not presented as a separate model option.` : 'Rows with the same provider and model are not presented as separate options.'}
            </div>}
            <div className="grid gap-3 md:grid-cols-2">
              {voiceAgents.map((agent) => {
                const health = runtimeStatus(agentRuntime[agent.id])
                return <div key={agent.id} className="rounded-xl border border-border bg-bg-hover/30 p-3.5">
                  <div className="flex items-start justify-between gap-3"><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><Badge variant="muted">{providerLabel(agent.provider)}</Badge><div className="text-sm font-semibold text-text-strong">{profileLabel(agent)}</div></div><div className="mt-1 truncate font-mono text-[10px] text-muted">{agent.model}</div></div><Badge variant={agent.status === 'deprecated' ? 'warn' : agent.status === 'current' ? 'ok' : 'muted'}>{agent.status}</Badge></div>
                  <div className="mt-3 rounded-lg border border-border bg-bg-hover/60 p-2.5"><div className="flex flex-wrap items-center justify-between gap-2"><span className="uppercase tracking-[0.1em] text-muted">Runtime</span><Badge variant={health.variant}>{health.label}</Badge></div><div className="mt-1 text-[11px] text-muted">{health.detail}</div></div>
                  <div className="mt-2 grid grid-cols-2 gap-2 text-[11px]"><div className="rounded-lg bg-bg-hover/60 p-2.5"><div className="uppercase tracking-[0.1em] text-muted">Mode</div><div className="mt-1 text-text">{agent.mode}</div></div><div className="rounded-lg bg-bg-hover/60 p-2.5"><div className="uppercase tracking-[0.1em] text-muted">Tool route</div><div className="mt-1 text-text">{agent.toolCalling}</div></div></div>
                  <p className="mt-3 text-[11px] leading-relaxed text-muted">{agent.components ? 'STT ' + agent.components.stt + ' · Agent ' + agent.components.agent + ' · TTS ' + agent.components.tts : agent.notes}</p>
                  <p className="mt-2 text-[11px] text-muted">Billing: {agent.billing.unit === 'audio_minute' ? '$' + agent.billing.rateUsd + '/audio minute' : agent.billing.unit === 'local' ? 'local · provider cost unavailable' : 'provider receipt required'}</p>
                </div>
              })}
            </div>
            <div className="mt-5 border-t border-border pt-4">
              <label className="text-sm font-medium">Default voice agent
                <select className={SELECT_CLASS} value={config.voice.defaultAgentId} onChange={(event) => update(['voice', 'defaultAgentId'], event.target.value)}>
                  {voiceAgents.map((agent) => <option key={agent.id} value={agent.id} disabled={agent.status !== 'current' && agent.status !== 'composed'}>{profileLabel(agent)}{agent.status === 'current' || agent.status === 'composed' ? '' : ` · ${agent.status}`}</option>)}
                </select>
              </label>
              <p className="mt-2 text-[11px] text-muted">Selected default: {selectedVoiceAgent?.label || 'unknown'}.</p>
            </div>
          </Card>
        )}

        {view === 'routing' && (
          <Card>
            <div className="mb-4"><CardTitle>Voice-agent routing</CardTitle><p className="text-[12px] text-muted">Choose the provider-qualified voice profile for each app-owned role. Deprecated profiles remain visible for existing configuration but cannot be newly selected; runtime state is shown on the profile card.</p></div>
            <div className="divide-y divide-border rounded-lg border border-border">
              {ROLES.map((role) => {
                const agentId = config.voice.roleAgents[role]
                return <div key={role} className="grid gap-2 px-3 py-3 md:grid-cols-[minmax(150px,.7fr)_minmax(260px,1.3fr)] md:items-center">
                  <div><div className="text-sm font-medium">{ROLE_LABEL[role]}</div><div className="mt-0.5 text-[11px] text-muted">{voiceAgentLabel(agentId)}</div></div>
                  <select className={SELECT_CLASS} value={agentId} onChange={(event) => update(['voice', 'roleAgents', role], event.target.value)}>
                    {voiceAgents.map((agent) => <option key={agent.id} value={agent.id} disabled={agent.status !== 'current' && agent.status !== 'composed'}>{profileLabel(agent)}{agent.status === 'current' || agent.status === 'composed' ? '' : ` · ${agent.status}`}</option>)}
                  </select>
                </div>
              })}
            </div>
            <div className="mt-4"><Btn primary onClick={() => saveConfig(config)} disabled={saving}>{saving ? 'Saving…' : 'Save voice routing'}</Btn></div>
          </Card>
        )}

        {view === 'limits' && (
          <Card>
            <div className="mb-4"><CardTitle>Limits and fail-closed rules</CardTitle><p className="text-[12px] text-muted">These limits gate actions admitted through this app. They do not cap work started from another KiroCrew surface.</p></div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {([
                ['voiceMinutesPerDay', 'Voice minutes/day'],
                ['agentMinutesPerDay', 'Agent minutes/day'],
                ['maxTurnMinutes', 'Maximum turn minutes'],
                ['maxTotalMinutesPerDay', 'Total minutes/day'],
                ['cloudUsdPerDay', 'Cloud USD/day'],
                ['maxToolCallsPerTurn', 'Tool calls/turn'],
              ] as const).map(([key, label]) => <label key={key} className="rounded-lg border border-border bg-bg-hover/30 p-3 text-sm font-medium">{label}<Input className="mt-2 w-full" type="number" min="0" value={config.caps[key]} onChange={(event) => update(['caps', key], Number(event.target.value))} /></label>)}
            </div>
            <div className="mt-4 flex items-center justify-between gap-4 rounded-lg border border-border bg-bg-hover/40 px-3 py-3">
              <div><div className="text-sm font-medium">Require authoritative cloud usage</div><div className="mt-0.5 text-[11px] text-muted">Refuse cloud actions when provider billing receipts are unavailable.</div></div>
              <Toggle checked={config.caps.requireAuthoritativeCloudUsage} onChange={(checked) => update(['caps', 'requireAuthoritativeCloudUsage'], checked)} label="Require authoritative cloud usage" />
            </div>
            <div className="mt-4"><Btn primary onClick={() => saveConfig(config)} disabled={saving}>{saving ? 'Saving…' : 'Save limits'}</Btn></div>
          </Card>
        )}

        {view === 'activity' && (
          <Card>
            <div className="mb-4 flex items-start justify-between gap-3"><div><CardTitle>Receipt activity</CardTitle><p className="text-[12px] text-muted">Verified KiroCrew events observed during this app session.</p></div><Badge variant="muted">{activity.length} events</Badge></div>
            {activity.length === 0
              ? <EmptyState icon="◌" title="No verified events observed" subtitle="Completed work, failures, approvals, and tool receipts will appear here when KiroCrew emits them." />
              : <div className="divide-y divide-border rounded-lg border border-border">{activity.map((item, index) => <div key={item.at + '-' + index} className="grid gap-1 px-3 py-3 text-sm md:grid-cols-[90px_150px_1fr]"><span className="font-mono text-[11px] text-muted">{item.at}</span><span className="font-medium">{item.event}</span><span className="truncate text-[12px] text-muted" title={shortJson(item.data)}>{activitySummary(item.event, item.data)}</span></div>)}</div>}
            <p className="mt-3 text-[11px] text-muted">Voice summaries are generated from receipts, never from guessed slot state.</p>
          </Card>
        )}
      </div>
    </div>
  )
}
