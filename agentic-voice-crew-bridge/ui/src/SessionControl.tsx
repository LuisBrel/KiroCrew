import { useAppApi, useAppEvents, useNavigate } from '@kirocrew/app-sdk'
import React from 'react'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react'

const APP_API = '/apps/agentic-voice-crew-bridge/api'
const DEFAULT_LOOP_INSTRUCTION = 'Check this chat, summarize material progress, perform the single safest next step, and stop the loop if approval or clarification is required.'

type Session = { sessionKey: string; folderId?: string; folderName?: string; cwd: string }
type Props = { session: Session; onClose?: () => void }
type VoiceProfile = { id: string; label: string; provider: string; status: string; model: string }
type Loop = { id: string; active: boolean; message: string; idle_secs: number; max_cycles: number; max_runtime_secs?: number; cycle_count?: number }
type Tab = 'voice' | 'loops' | 'safety' | 'settings'
type OutputTarget = 'computer' | 'phone' | 'both' | 'silent'
type VoicePreferences = {
  outputTarget: OutputTarget
  quietHoursStart: string
  quietHoursEnd: string
  proactiveAnnouncements: boolean
}
type UsageTotals = { voiceMinutes: { today: number; week: number; month: number } }
type ActiveVoice = { sessionKey: string; generation: number; voiceSessionId: string | null }
type PendingToolProposal = {
  requestID: string
  approvalNonce: string
  function: 'mac_runtime_status' | 'search_local_files' | 'web_search'
  arguments: Record<string, unknown>
  expiresAt: string
}
type SpeechProfileRow = {
  providerID: string
  model: string
  voice: string
  voiceChoices: string[]
  instructions: string
  enabled: boolean
  cloudProcessingAcknowledged: boolean
  allowToolProposals: boolean
  credentialConfigured: boolean
  revision: string
}

const DEFAULT_VOICE_PREFERENCES: VoicePreferences = {
  outputTarget: 'computer',
  quietHoursStart: '22:00',
  quietHoursEnd: '07:00',
  proactiveAnnouncements: true,
}
const RECEIPT_EVENT_TYPES = new Set(['chat_done', 'approval'])
const SPOKEN_EVENT_DEDUPE_MS = 30_000
const PRIVATE_WEB_TOOLS = new Set(['mac_runtime_status', 'search_local_files', 'web_search'])

function slotKey(sessionKey: string): string {
  return sessionKey.startsWith('dashboard:') ? sessionKey.slice('dashboard:'.length) : sessionKey
}

function messageOf(error: unknown): string {
  const text = error instanceof Error ? error.message : String(error)
  try {
    const value = JSON.parse(text.replace(/^API \d+:\s*/, ''))
    return String(value.reason || value.error || text)
  } catch {
    return text
  }
}

export function formatUsageMinutes(value: unknown): string {
  const minutes = typeof value === 'number' && Number.isFinite(value) ? Math.max(0, value) : null
  if (minutes == null) return '—'
  if (minutes * 60 < 59.5) return `${Math.round(minutes * 60)}s`
  if (minutes < 59.5) return `${Math.round(minutes)}m`
  const hours = Math.floor(minutes / 60)
  const remainder = Math.round(minutes - hours * 60)
  return remainder > 0 ? `${hours}h ${remainder}m` : `${hours}h`
}

function resampleToPcm16(input: Float32Array, sourceRate: number, targetRate: number): ArrayBuffer {
  const ratio = sourceRate / targetRate
  const length = Math.max(1, Math.round(input.length / ratio))
  const output = new ArrayBuffer(length * 2)
  const view = new DataView(output)
  for (let index = 0; index < length; index += 1) {
    const start = Math.floor(index * ratio)
    const end = Math.min(input.length, Math.max(start + 1, Math.floor((index + 1) * ratio)))
    let sum = 0
    for (let cursor = start; cursor < end; cursor += 1) sum += input[cursor]
    const sample = Math.max(-1, Math.min(1, sum / Math.max(1, end - start)))
    view.setInt16(index * 2, sample < 0 ? sample * 32768 : sample * 32767, true)
  }
  return output
}

function isIOSBrowser(): boolean {
  const agent = navigator.userAgent || ''
  return /iPad|iPhone|iPod/.test(agent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
}

function clockMinutes(value: unknown): number | null {
  if (typeof value !== 'string' || !/^\d{2}:\d{2}$/.test(value)) return null
  const [hours, minutes] = value.split(':').map(Number)
  return hours <= 23 && minutes <= 59 ? hours * 60 + minutes : null
}

export function isQuietHours(preferences: VoicePreferences, now = new Date()): boolean {
  const start = clockMinutes(preferences.quietHoursStart)
  const end = clockMinutes(preferences.quietHoursEnd)
  if (start == null || end == null || start === end) return false
  const current = now.getHours() * 60 + now.getMinutes()
  return start < end ? current >= start && current < end : current >= start || current < end
}

export function receiptAnnouncement(eventType: string): string | null {
  switch (eventType) {
    // KiroCrew's chat_done is a lifecycle-unblock event and is also emitted
    // after errors/stops. Keep the spoken status deliberately neutral.
    case 'chat_done': return 'KiroCrew reports that this chat stopped. Review its result or error receipt.'
    case 'approval': return 'KiroCrew requires approval. Review the exact action in KiroCrew. Speech cannot approve it.'
    default: return null
  }
}

function eventSessionKey(event: unknown): string {
  if (!event || typeof event !== 'object') return ''
  const value = event as Record<string, unknown>
  for (const key of ['sessionKey', 'session_key', 'slotKey', 'slot_key', 'slot']) {
    if (typeof value[key] === 'string' && value[key].length <= 300) return value[key] as string
  }
  return ''
}

function eventFingerprint(eventType: string, event: unknown): string {
  if (!event || typeof event !== 'object') return `${eventType}:unidentified`
  const value = event as Record<string, unknown>
  for (const key of ['eventId', 'event_id', 'receiptId', 'receipt_id', 'approvalId', 'approval_id', 'request_id']) {
    if (typeof value[key] === 'string' || typeof value[key] === 'number') return `${eventType}:${String(value[key]).slice(0, 160)}`
  }
  return `${eventType}:${eventSessionKey(event) || 'unidentified'}`
}

function outputAllowsCurrentBrowser(target: OutputTarget, isPhone: boolean): boolean {
  if (target === 'silent') return false
  return target === 'both' || target === (isPhone ? 'phone' : 'computer')
}

const PLAYBACK_RATE_KEY = 'kirocrew.voice.playbackRate'
const PLAYBACK_RATES = [0.75, 0.85, 1, 1.15, 1.3, 1.5]

export function loadPlaybackRate(): number {
  try {
    const value = Number(window.localStorage.getItem(PLAYBACK_RATE_KEY))
    return PLAYBACK_RATES.includes(value) ? value : 1
  } catch {
    return 1
  }
}

export function formatElapsed(seconds: number): string {
  const total = Math.max(0, Math.floor(Number.isFinite(seconds) ? seconds : 0))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const secs = total % 60
  const mm = String(minutes).padStart(2, '0')
  const ss = String(secs).padStart(2, '0')
  return hours > 0 ? `${hours}:${mm}:${ss}` : `${mm}:${ss}`
}

function isLoopbackHostname(hostname: string): boolean {
  const normalized = hostname.replace(/^\[|\]$/g, '').toLowerCase()
  return normalized === 'localhost' || normalized === '::1' || /^127(?:\.\d{1,3}){3}$/.test(normalized)
}

function websocketAuthority(hostname: string): string {
  return hostname.includes(':') && !hostname.startsWith('[') ? `[${hostname}]` : hostname
}

function trustedTailnetHost(value: unknown): string | null {
  if (typeof value !== 'string') return null
  if (value !== value.trim() || value !== value.toLowerCase()) return null
  return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+\.ts\.net$/.test(value)
    ? value
    : null
}

function matchesTrustedTailnetHost(hostname: string, trustedHost: string | null): boolean {
  return trustedHost !== null && hostname.replace(/\.$/, '').toLowerCase() === trustedHost
}

function declaredSampleRate(value: unknown, field: string): number {
  if (!Number.isInteger(value) || Number(value) < 8000 || Number(value) > 96000) {
    throw new Error(`Voice runtime did not declare a valid ${field}.`)
  }
  return Number(value)
}

function decodeBase64Pcm(value: unknown): ArrayBuffer | null {
  if (typeof value !== 'string' || value.length === 0 || value.length > 4 * 1024 * 1024) return null
  try {
    const binary = atob(value)
    if (binary.length === 0 || binary.length % 2 !== 0) return null
    const output = new Uint8Array(binary.length)
    for (let index = 0; index < binary.length; index += 1) output[index] = binary.charCodeAt(index)
    return output.buffer
  } catch {
    return null
  }
}

export function resolveVoiceWebSocketUrl(configured: string, trustedHostValue: unknown, page = window.location): string {
  let runtime: URL
  try {
    runtime = new URL(configured)
  } catch {
    throw new Error('Voice runtime returned an invalid WebSocket URL.')
  }
  if (runtime.username || runtime.password || runtime.pathname !== '/ws') {
    throw new Error('Voice runtime returned an unsafe WebSocket URL.')
  }

  const runtimeIsLoopback = isLoopbackHostname(runtime.hostname)
  const pageIsLoopback = isLoopbackHostname(page.hostname)
  const trustedHost = trustedTailnetHost(trustedHostValue)
  if (runtimeIsLoopback) {
    if (pageIsLoopback && (runtime.protocol === 'ws:' || runtime.protocol === 'wss:')) return runtime.toString()
    if (!matchesTrustedTailnetHost(page.hostname, trustedHost)) throw new Error('Voice runtime requires the administrator-trusted Tailnet device.')
    // The admission query is signed by VoiceService. Preserve it exactly while
    // replacing only the unreachable local endpoint with the Tailnet endpoint.
    return `wss://${websocketAuthority(page.hostname)}:8443/ws${runtime.search}`
  }
  if (runtime.protocol !== 'wss:' || runtime.port !== '8443' || !matchesTrustedTailnetHost(runtime.hostname, trustedHost)) {
    throw new Error('Remote voice runtime must use the administrator-trusted Tailnet device.')
  }
  return runtime.toString()
}

export function privateVoiceHttpOrigin(webSocketUrl: string, trustedHostValue: unknown): string {
  let runtime: URL
  try {
    runtime = new URL(webSocketUrl)
  } catch {
    throw new Error('Voice tool approval requires a valid private voice socket.')
  }
  const hostname = runtime.hostname.toLowerCase()
  if (runtime.protocol !== 'wss:' || runtime.port !== '8443' || !matchesTrustedTailnetHost(hostname, trustedTailnetHost(trustedHostValue))) {
    throw new Error('Voice tool approval requires the private Tailnet KiroCrew URL.')
  }
  return `https://${websocketAuthority(hostname)}:8443`
}

function boundedToolProposal(value: any): PendingToolProposal | null {
  if (!value || value.type !== 'tool_proposal' || value.readOnly !== true || value.approvalMode !== 'allow_once') return null
  if (typeof value.function !== 'string' || !PRIVATE_WEB_TOOLS.has(value.function)) return null
  if (typeof value.requestID !== 'string' || !/^[0-9a-f-]{20,64}$/i.test(value.requestID)) return null
  if (typeof value.approvalNonce !== 'string' || value.approvalNonce.length < 32 || value.approvalNonce.length > 128) return null
  if (!value.arguments || typeof value.arguments !== 'object' || Array.isArray(value.arguments)) return null
  if (typeof value.expiresAt !== 'string' || !Number.isFinite(Date.parse(value.expiresAt)) || Date.parse(value.expiresAt) <= Date.now()) return null
  if (JSON.stringify(value.arguments).length > 2_000) return null
  return {
    requestID: value.requestID,
    approvalNonce: value.approvalNonce,
    function: value.function,
    arguments: value.arguments,
    expiresAt: value.expiresAt,
  }
}

function voiceSessionIdOf(admitted: any): string | null {
  const value = admitted?.session?.voiceSessionId
  return typeof value === 'string' && value.length > 0 && value.length <= 300 ? value : null
}

// ---------------------------------------------------------------------------
// Live voice session (module scope)
//
// The live session deliberately OUTLIVES the React control that started it:
// closing the panel, clicking elsewhere in the chat, switching chats, or
// backgrounding the device must not stop a call. Only an explicit Stop, the
// idle limit, the hard limit, or a real connection failure ends it. The
// machinery therefore lives at module scope (one instance per loaded bundle)
// and every mounted control renders from `liveState`.
// ---------------------------------------------------------------------------

type LiveState = {
  voiceState: string
  voiceDetail: string
  busy: boolean
  error: string
  usage: UsageTotals | null
  sessionSeconds: number | null
  pendingTool: PendingToolProposal | null
  sessionKey: string
  approvalMode: ApprovalMode
}

let liveState: LiveState = {
  voiceState: 'stopped',
  voiceDetail: 'Wanda is off.',
  busy: false,
  error: '',
  usage: null,
  sessionSeconds: null,
  pendingTool: null,
  sessionKey: '',
  approvalMode: 'ask',
}

const liveListeners = new Set<() => void>()

function patchLive(patch: Partial<LiveState>): void {
  liveState = { ...liveState, ...patch }
  liveListeners.forEach(listener => listener())
}

const setVoiceState = (value: string) => patchLive({ voiceState: value })
const setVoiceDetail = (value: string) => patchLive({ voiceDetail: value })
const setBusy = (value: boolean) => patchLive({ busy: value })
const setError = (value: string) => patchLive({ error: value })
const setUsage = (value: UsageTotals | null) => patchLive({ usage: value })
const setSessionSeconds = (value: number | null) => patchLive({ sessionSeconds: value })
const setPendingTool = (value: PendingToolProposal | null) => patchLive({ pendingTool: value })

function useLiveState(): LiveState {
  return useSyncExternalStore(
    listener => {
      liveListeners.add(listener)
      return () => { liveListeners.delete(listener) }
    },
    () => liveState,
  )
}

const apiRef: { current: any } = { current: null }
const sessionKeyRef: { current: string } = { current: '' }
const socketRef: { current: WebSocket | null } = { current: null }
const streamRef: { current: MediaStream | null } = { current: null }
const audioRef: { current: AudioContext | null } = { current: null }
const processorRef: { current: ScriptProcessorNode | null } = { current: null }
const hardTimerRef: { current: number | null } = { current: null }
const idleTimerRef: { current: number | null } = { current: null }
const elapsedIntervalRef: { current: number | null } = { current: null }
const sessionOpenedAtRef: { current: number | null } = { current: null }
const playbackRateRef: { current: number } = { current: 1 }
const playbackAtRef: { current: number } = { current: 0 }
const heardSpeechRef: { current: boolean } = { current: false }
const quietMsRef: { current: number } = { current: 0 }
const voiceGenerationRef: { current: number } = { current: 0 }
const activeVoiceRef: { current: ActiveVoice | null } = { current: null }
const voicePreferencesRef: { current: VoicePreferences } = { current: DEFAULT_VOICE_PREFERENCES }
const inputSampleRateRef: { current: number } = { current: 16000 }
const outputSampleRateRef: { current: number } = { current: 16000 }
const trustedTailnetHostRef: { current: string | null } = { current: null }
const spokenEventAtRef: { current: Map<string, number> } = { current: new Map() }
const backgroundRef: { current: boolean } = { current: false }


type WakeLockSentinelLike = {
  release?: () => Promise<void>
  released?: boolean
  addEventListener?: (type: string, listener: () => void) => void
}

let wakeLockSentinel: WakeLockSentinelLike | null = null

async function acquireScreenWakeLock(): Promise<void> {
  // Keep the phone screen awake while she is on, so a call is not ended by the
  // device's own auto-lock. A manual lock still suspends the tab (iOS limit);
  // the runtime idle limit and the signed hard deadline remain the backstops.
  try {
    const wakeLock = (navigator as { wakeLock?: { request?: (type: string) => Promise<WakeLockSentinelLike> } }).wakeLock
    if (!wakeLock || typeof wakeLock.request !== 'function') return
    if (wakeLockSentinel && wakeLockSentinel.released !== true) return
    const sentinel = await wakeLock.request('screen')
    wakeLockSentinel = sentinel
    sentinel?.addEventListener?.('release', () => { if (wakeLockSentinel === sentinel) wakeLockSentinel = null })
  } catch { /* unsupported or refused; the signed server deadline still applies */ }
}

async function releaseScreenWakeLock(): Promise<void> {
  const sentinel = wakeLockSentinel
  wakeLockSentinel = null
  try { await sentinel?.release?.() } catch { /* already released */ }
}

// Approval modes for the read-only requests her runtime offers. The reviewed
// set is read-only and every request is cryptographically one-shot, so these
// modes only decide WHO presses the button - never what can be requested.
type ApprovalMode = 'ask' | 'trust' | 'yolo'

const APPROVAL_MODE_KEY = 'kirocrew.voice.approvalMode'

const APPROVAL_MODE_HINT: Record<ApprovalMode, string> = {
  ask: 'Ask - every request shows the one-shot review card (default).',
  trust: 'Trust - read-only requests are auto-approved until this call ends.',
  yolo: 'YOLO - read-only requests are auto-approved and the mode stays on for future calls.',
}

function loadStoredApprovalMode(): ApprovalMode {
  try {
    const stored = window.localStorage.getItem(APPROVAL_MODE_KEY)
    if (stored === 'ask' || stored === 'trust' || stored === 'yolo') return stored
  } catch { /* storage unavailable */ }
  return 'ask'
}

let storedApprovalMode: ApprovalMode = 'ask'
let trustThisSession = false

function refreshApprovalMode(): void {
  patchLive({ approvalMode: trustThisSession ? 'trust' : storedApprovalMode })
}

function selectApprovalMode(mode: ApprovalMode): void {
  if (mode === 'trust') {
    trustThisSession = true
  } else {
    trustThisSession = false
    storedApprovalMode = mode
    try { window.localStorage.setItem(APPROVAL_MODE_KEY, mode) } catch { /* storage unavailable */ }
  }
  refreshApprovalMode()
}

async function submitToolDecision(proposal: PendingToolProposal, decision: 'allow_once' | 'decline'): Promise<void> {
  const endpoint = `${privateVoiceHttpOrigin(socketRef.current?.url || '', trustedTailnetHostRef.current)}/api/private/v1/tool-proposals/${encodeURIComponent(proposal.requestID)}/decision`
  const response = await fetch(endpoint, {
    method: 'POST',
    mode: 'cors',
    credentials: 'omit',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify({ approvalNonce: proposal.approvalNonce, decision }),
  })
  const value = await response.json().catch(() => ({}))
  if (!response.ok || value.accepted !== true) throw new Error('the exact approval was rejected or expired')
}

async function autoDecideToolProposal(proposal: PendingToolProposal): Promise<void> {
  try {
    await submitToolDecision(proposal, 'allow_once')
    // The verified outcome still arrives through the runtime as a tool_result.
  } catch (nextError) {
    // Fail back to the human card instead of losing the request.
    setError(`Auto-approval failed for the read-only request: ${messageOf(nextError)}`)
    setPendingTool(proposal)
    setVoiceDetail('Review the exact read-only request below. Voice cannot approve it for you.')
  }
}

// Test hook: hard-reset the module-scope session between test cases. Not used
// by the product UI.
export function resetLiveVoiceSession(): void {
  if (hardTimerRef.current != null) window.clearTimeout(hardTimerRef.current)
  if (idleTimerRef.current != null) window.clearTimeout(idleTimerRef.current)
  if (elapsedIntervalRef.current != null) window.clearInterval(elapsedIntervalRef.current)
  hardTimerRef.current = null
  idleTimerRef.current = null
  elapsedIntervalRef.current = null
  sessionOpenedAtRef.current = null
  const socket = socketRef.current
  socketRef.current = null
  if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1000, 'test reset')
  processorRef.current?.disconnect()
  processorRef.current = null
  streamRef.current?.getTracks().forEach(track => track.stop())
  streamRef.current = null
  void audioRef.current?.close().catch(() => undefined)
  audioRef.current = null
  activeVoiceRef.current = null
  voiceGenerationRef.current += 1
  storedApprovalMode = 'ask'
  trustThisSession = false
  void releaseScreenWakeLock()
  patchLive({ voiceState: 'stopped', voiceDetail: 'Wanda is off.', busy: false, error: '', usage: null, sessionSeconds: null, pendingTool: null, sessionKey: '', approvalMode: 'ask' })
}

export default function VoiceOrchestratorControl({ session }: Props) {
  const api = useAppApi()
  const navigate = useNavigate()
  const slot = useMemo(() => slotKey(session.sessionKey), [session.sessionKey])
  const [tab, setTab] = useState<Tab>('voice')
  const [profiles, setProfiles] = useState<VoiceProfile[]>([])
  const [agentId, setAgentId] = useState('xai-grok-voice-think-fast-2')
  const [maxMinutes, setMaxMinutes] = useState(10)
  const [idleSeconds, setIdleSeconds] = useState(45)
  const live = useLiveState()
  const voiceState = live.voiceState
  const voiceDetail = live.voiceDetail
  const [loopInstruction, setLoopInstruction] = useState(DEFAULT_LOOP_INSTRUCTION)
  const [intervalSeconds, setIntervalSeconds] = useState(60)
  const [maxCycles, setMaxCycles] = useState(6)
  const [maxRuntimeMinutes, setMaxRuntimeMinutes] = useState(60)
  const [loop, setLoop] = useState<Loop | null>(null)
  const busy = live.busy
  const error = live.error
  const usage = live.usage
  const sessionSeconds = live.sessionSeconds
  const [playbackRate, setPlaybackRate] = useState<number>(() => loadPlaybackRate())
  const [voiceProfile, setVoiceProfile] = useState<SpeechProfileRow | null>(null)
  const [draftVoice, setDraftVoice] = useState('')
  const [draftTools, setDraftTools] = useState(false)
  const [profileSaving, setProfileSaving] = useState(false)
  const [profileMessage, setProfileMessage] = useState('')
  const [qualification, setQualification] = useState('')
  const [phoneCheck, setPhoneCheck] = useState('Not checked in this browser.')
  const pendingTool = live.pendingTool
  const initiallyBackground = document.visibilityState !== 'visible'
  const [isBackground, setIsBackground] = useState(initiallyBackground)
  const loadGenerationRef = useRef(0)
  const iOSBrowser = useMemo(() => isIOSBrowser(), [])

  useEffect(() => {
    apiRef.current = api
  }, [api])

  useEffect(() => {
    storedApprovalMode = loadStoredApprovalMode()
    refreshApprovalMode()
  }, [])


  const xaiAgentId = useMemo(() => profiles.find(entry => entry.provider === 'grok' || entry.provider === 'xai')?.id || '', [profiles])

  const load = useCallback(async () => {
    const generation = loadGenerationRef.current + 1
    const requestedSessionKey = sessionKeyRef.current
    loadGenerationRef.current = generation
    setError('')
    try {
      const [catalog, loopValue, configValue, usageValue] = await Promise.all([
        apiRef.current.get<any>(`${APP_API}/voice-agents`),
        apiRef.current.get<any>(`/api/autonudge/slot/${encodeURIComponent(slot)}`),
        apiRef.current.get<any>(`${APP_API}/config`),
        apiRef.current.get<any>(`${APP_API}/usage`).catch(() => null),
      ])
      if (loadGenerationRef.current !== generation || sessionKeyRef.current !== requestedSessionKey) return
      if (usageValue?.totals?.voiceMinutes) setUsage({ voiceMinutes: usageValue.totals.voiceMinutes })
      const rows = Array.isArray(catalog?.profiles) ? catalog.profiles : []
      // Expose only routes with a concrete Agentic Voice transport. GPT Audio
      // Mini remains catalogued for future work; the Grok composed route is the
      // reviewed committed-turn OpenRouter transport.
      setProfiles(rows.filter((row: VoiceProfile) => row.status !== 'deprecated' && (row.provider !== 'openrouter' || row.id === 'openrouter-grok-voice-pipeline')))
      const configured = String(configValue?.config?.voice?.defaultAgentId || '')
      if (rows.some((row: VoiceProfile) => row.id === configured && row.status !== 'deprecated')) setAgentId(configured)
      const current = loopValue?.loop || null
      setLoop(current)
      if (current) {
        setLoopInstruction(current.message || DEFAULT_LOOP_INSTRUCTION)
        setIntervalSeconds(current.idle_secs || 60)
        setMaxCycles(current.max_cycles || 6)
        setMaxRuntimeMinutes(Math.max(1, Math.round((current.max_runtime_secs || 3600) / 60)))
      }
      const voice = configValue?.config?.voice || {}
      const outputTarget = voice.outputTarget
      voicePreferencesRef.current = {
        outputTarget: outputTarget === 'phone' || outputTarget === 'both' || outputTarget === 'silent' ? outputTarget : 'computer',
        quietHoursStart: typeof voice.quietHoursStart === 'string' ? voice.quietHoursStart : DEFAULT_VOICE_PREFERENCES.quietHoursStart,
        quietHoursEnd: typeof voice.quietHoursEnd === 'string' ? voice.quietHoursEnd : DEFAULT_VOICE_PREFERENCES.quietHoursEnd,
        proactiveAnnouncements: voice.proactiveAnnouncements !== false,
      }
    } catch (nextError) {
      if (loadGenerationRef.current === generation && sessionKeyRef.current === requestedSessionKey) setError(messageOf(nextError))
    }
  }, [slot])

  const refreshUsage = useCallback(async () => {
    // Informational only: a failed counter read must never disturb the panel.
    try {
      const value = await apiRef.current.get<any>(`${APP_API}/usage`)
      if (value?.totals?.voiceMinutes) setUsage({ voiceMinutes: value.totals.voiceMinutes })
    } catch { /* keep the last known numbers */ }
  }, [])

  const loadVoiceProfile = useCallback(async () => {
    try {
      const value = await apiRef.current.get<any>(`${APP_API}/voice/control`)
      const rows = Array.isArray(value?.speechProviders?.providers) ? value.speechProviders.providers : []
      const row = rows.find((item: any) => item?.providerID === 'xai') || null
      setVoiceProfile(row)
      if (row) {
        setDraftVoice(typeof row.voice === 'string' ? row.voice : '')
        setDraftTools(row.allowToolProposals === true)
      }
    } catch { /* keep the last known profile — a save needs the live revision */ }
  }, [])

  const refreshQualification = useCallback(async (selectedAgentId: string) => {
    if (!selectedAgentId) return
    try {
      const value = await apiRef.current.get<any>(`${APP_API}/voice/runtime-health?agentId=${encodeURIComponent(selectedAgentId)}`)
      if (value?.available) setQualification('qualified')
      else if (value) setQualification(String(value.qualificationReason || value.state || 'not qualified').replace(/_/g, ' '))
    } catch { /* advisory only */ }
  }, [])

  const saveVoiceProfile = useCallback(async () => {
    const current = voiceProfile
    if (!current || profileSaving) return
    const voice = draftVoice || current.voice
    const changed = voice !== current.voice || draftTools !== current.allowToolProposals
    setProfileSaving(true)
    setProfileMessage('')
    try {
      const operationID = typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? crypto.randomUUID()
        : `voice-profile-${Date.now()}`
      const result = await apiRef.current.put(`${APP_API}/voice/providers/xai`, {
        operationID,
        expectedRevision: current.revision || 'unconfigured',
        model: current.model,
        voice,
        instructions: current.instructions ?? '',
        enabled: current.enabled === true,
        cloudProcessingAcknowledged: current.cloudProcessingAcknowledged === true,
        allowToolProposals: draftTools,
      })
      if (result && result.ok === false) throw new Error(result.reason || 'The speech profile was not saved.')
      setProfileMessage(changed
        ? 'Saved. Voice stays paused until one requalification canary runs in Agentic Voice → Speech Providers → xAI.'
        : 'Saved — profile unchanged.')
      await loadVoiceProfile()
      void refreshQualification(xaiAgentId)
    } catch (nextError) {
      setProfileMessage(messageOf(nextError))
    } finally {
      setProfileSaving(false)
    }
  }, [draftTools, draftVoice, loadVoiceProfile, profileSaving, refreshQualification, voiceProfile, xaiAgentId])

  useEffect(() => { void load() }, [load])

  useEffect(() => { playbackRateRef.current = playbackRate }, [playbackRate])

  useEffect(() => { void loadVoiceProfile() }, [loadVoiceProfile])
  useEffect(() => { void refreshQualification(xaiAgentId) }, [refreshQualification, xaiAgentId])

  const setPlaybackRateValue = useCallback((value: number) => {
    const next = PLAYBACK_RATES.includes(value) ? value : 1
    setPlaybackRate(next)
    try { window.localStorage.setItem(PLAYBACK_RATE_KEY, String(next)) } catch { /* storage unavailable */ }
  }, [])

  const clearTimers = useCallback(() => {
    if (hardTimerRef.current != null) window.clearTimeout(hardTimerRef.current)
    if (idleTimerRef.current != null) window.clearTimeout(idleTimerRef.current)
    hardTimerRef.current = null
    idleTimerRef.current = null
  }, [])

  const stopVoiceForSession = useCallback(async (sessionKey: string, reason = 'Voice stopped.', reportFailure = true) => {
    void releaseScreenWakeLock()
    if (trustThisSession) {
      // Trust is deliberately scoped to one call; it never rides into the next.
      trustThisSession = false
      refreshApprovalMode()
    }
    const ownedVoice = activeVoiceRef.current
    const voiceSessionId = ownedVoice?.sessionKey === sessionKey ? ownedVoice.voiceSessionId : null
    const generation = voiceGenerationRef.current + 1
    voiceGenerationRef.current = generation
    activeVoiceRef.current = { sessionKey, generation, voiceSessionId }
    clearTimers()
    const socket = socketRef.current
    socketRef.current = null
    if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1000, 'user stop')
    processorRef.current?.disconnect()
    processorRef.current = null
    streamRef.current?.getTracks().forEach(track => track.stop())
    streamRef.current = null
    if (audioRef.current) await audioRef.current.close().catch(() => undefined)
    audioRef.current = null
    playbackAtRef.current = 0
    setBusy(false)
    setVoiceState('stopped')
    setVoiceDetail(reason)
    if (elapsedIntervalRef.current != null) window.clearInterval(elapsedIntervalRef.current)
    elapsedIntervalRef.current = null
    sessionOpenedAtRef.current = null
    setSessionSeconds(null)
    setPendingTool(null)
    if (!voiceSessionId) {
      void refreshUsage()
      return
    }
    try {
      const result = await apiRef.current.post<any>(`${APP_API}/session-control/stop`, { sessionKey, voiceSessionId })
      if (voiceGenerationRef.current !== generation || sessionKeyRef.current !== sessionKey) return
      if (result?.ok !== true) throw new Error(String(result?.reason || 'backend did not confirm the stop'))
      if (result.stopped && result.reservationDisposition === 'already-expired-or-finalized') {
        setVoiceDetail(`${reason} The admission reservation had already expired or been finalized.`)
      }
    } catch (nextError) {
      if (reportFailure && voiceGenerationRef.current === generation && sessionKeyRef.current === sessionKey) {
        setVoiceState('uncertain')
        setError(`Local audio stopped, but backend release is unconfirmed: ${messageOf(nextError)}`)
      }
    } finally {
      void refreshUsage()
    }
  }, [clearTimers, refreshUsage])

  const stopVoice = useCallback((reason = 'Voice stopped.', reportFailure = true) => (
    stopVoiceForSession(activeVoiceRef.current?.sessionKey || sessionKeyRef.current, reason, reportFailure)
  ), [stopVoiceForSession])

  useEffect(() => {
    const updateVisibility = () => {
      const next = document.visibilityState !== 'visible'
      backgroundRef.current = next
      setIsBackground(next)
      if (next) return
      // Returning to the foreground: re-acquire the screen wake lock, and end a
      // session whose socket died while this device was away (iOS suspends
      // background tabs; the signed server deadline is the final backstop).
      void acquireScreenWakeLock()
      const socket = socketRef.current
      if (socket && socket.readyState > WebSocket.OPEN && liveState.voiceState !== 'stopped') {
        void stopVoiceForSession(activeVoiceRef.current?.sessionKey || sessionKeyRef.current, 'Voice connection ended while this device was away.', false)
      }
    }
    updateVisibility()
    document.addEventListener('visibilitychange', updateVisibility)
    return () => document.removeEventListener('visibilitychange', updateVisibility)
  }, [stopVoiceForSession])

  // Backgrounding deliberately does NOT stop the call: iOS suspends the tab
  // (and its microphone) on its own, the runtime's idle limit ends a truly
  // silent session, the screen wake lock keeps the phone awake while she is
  // on, and the signed hard deadline caps the rest.

  useLayoutEffect(() => {
    const previousSessionKey = sessionKeyRef.current
    if (previousSessionKey === session.sessionKey) return
    loadGenerationRef.current += 1
    // The live session outlives the chat switch: it stays owned by the chat it
    // started in; only this review UI follows the chat.
    sessionKeyRef.current = session.sessionKey
  }, [session.sessionKey])

  // Closing this control, clicking elsewhere in the chat, switching chats or
  // backgrounding the device must NOT stop a call: the live session lives at
  // module scope and keeps running until an explicit Stop, the idle limit, the
  // hard limit, or a real connection failure. This control only renders it.

  const resetIdle = useCallback(() => {
    if (idleTimerRef.current != null) window.clearTimeout(idleTimerRef.current)
    idleTimerRef.current = window.setTimeout(() => { void stopVoice('Voice stopped after the idle limit.') }, idleSeconds * 1000)
  }, [idleSeconds, stopVoice])

  const enqueueReceiptAnnouncement = useCallback((eventType: string, event: unknown) => {
    if (!RECEIPT_EVENT_TYPES.has(eventType)) return
    const announcement = receiptAnnouncement(eventType)
    const sessionKey = sessionKeyRef.current
    const owner = activeVoiceRef.current
    const socket = socketRef.current
    const preferences = voicePreferencesRef.current
    const eventKey = eventSessionKey(event)
    if (!announcement || !eventKey || slotKey(eventKey) !== slotKey(sessionKey)) return
    if (!owner || owner.sessionKey !== sessionKey || owner.generation !== voiceGenerationRef.current) return
    if (!socket || socket.readyState !== WebSocket.OPEN) return
    if (iOSBrowser && backgroundRef.current) return
    if (!preferences.proactiveAnnouncements || isQuietHours(preferences)) return
    if (!outputAllowsCurrentBrowser(preferences.outputTarget, iOSBrowser)) return

    const now = Date.now()
    const fingerprint = eventFingerprint(eventType, event)
    const lastAnnouncedAt = spokenEventAtRef.current.get(fingerprint) || 0
    if (now - lastAnnouncedAt < SPOKEN_EVENT_DEDUPE_MS) return
    spokenEventAtRef.current.set(fingerprint, now)
    if (spokenEventAtRef.current.size > 64) {
      for (const [key, at] of spokenEventAtRef.current) {
        if (now - at > SPOKEN_EVENT_DEDUPE_MS) spokenEventAtRef.current.delete(key)
      }
    }

    // This is a receipt-only, bounded status message. It contains no event text,
    // tool arguments, approval token, or instruction and cannot express an action.
    socket.send(JSON.stringify({
      type: 'input_text',
      text: announcement,
    }))
    // The composed OpenRouter adapter starts a bounded proactive turn only
    // after response.create. Keep this separate from input_text so it cannot
    // accidentally become an instruction or an approval.
    socket.send(JSON.stringify({ type: 'response.create' }))
  }, [iOSBrowser])

  useAppEvents('chat_done', (event: unknown) => enqueueReceiptAnnouncement('chat_done', event))
  useAppEvents('approval', (event: unknown) => enqueueReceiptAnnouncement('approval', event))

  const playPcm = useCallback((buffer: ArrayBuffer, sampleRate = outputSampleRateRef.current) => {
    const context = audioRef.current
    if (!context || buffer.byteLength < 2 || buffer.byteLength % 2 !== 0) return
    const values = new Int16Array(buffer)
    const audio = context.createBuffer(1, values.length, sampleRate)
    const channel = audio.getChannelData(0)
    for (let index = 0; index < values.length; index += 1) channel[index] = values[index] / 32768
    const source = context.createBufferSource()
    source.buffer = audio
    source.playbackRate.value = playbackRateRef.current
    source.connect(context.destination)
    const now = context.currentTime
    playbackAtRef.current = Math.max(playbackAtRef.current, now + 0.03)
    source.start(playbackAtRef.current)
    playbackAtRef.current += audio.duration
    resetIdle()
  }, [resetIdle])

  async function startVoice() {
    const sessionKey = sessionKeyRef.current
    const owner = activeVoiceRef.current
    if (owner && liveState.voiceState !== 'stopped' && owner.sessionKey && owner.sessionKey !== sessionKey) {
      setError('Wanda is already on in another chat. Stop her there first — she keeps running until you do.')
      return
    }
    const generation = voiceGenerationRef.current + 1
    voiceGenerationRef.current = generation
    activeVoiceRef.current = { sessionKey, generation, voiceSessionId: null }
    setBusy(true)
    setError('')
    setVoiceState('checking')
    setVoiceDetail('Checking the selected runtime…')
    try {
      const origin = window.location.origin
      if (window.isSecureContext === false || !navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
        throw new Error(`Voice needs the microphone, and this browser grants it only on a secure page. This tab is ${origin}. Re-open KiroCrew over its secure link (https, or localhost) and tap again.`)
      }
      // Resolve the microphone permission BEFORE the admission is created:
      // iOS shows its prompt on the first tap, and a prompt left on screen can
      // outlive the short-lived admission ticket.
      let media: MediaStream
      try {
        media = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        })
      } catch (microphoneError) {
        const name = microphoneError instanceof Error ? microphoneError.name : 'Error'
        const detail = microphoneError instanceof Error ? microphoneError.message : String(microphoneError)
        throw new Error(`Microphone unavailable (${name}: ${detail}). Page ${origin} · secure context ${window.isSecureContext}. Allow microphone access for this site in the browser, then tap again.`)
      }
      if (voiceGenerationRef.current !== generation) {
        media.getTracks().forEach(track => track.stop())
        return
      }
      streamRef.current = media
      void acquireScreenWakeLock()
      const context = new AudioContext({ latencyHint: 'interactive' })
      audioRef.current = context
      await context.resume()
      if (voiceGenerationRef.current !== generation) {
        media.getTracks().forEach(track => track.stop())
        await context.close().catch(() => undefined)
        if (streamRef.current === media) streamRef.current = null
        if (audioRef.current === context) audioRef.current = null
        return
      }

      const admitted = await apiRef.current.post<any>(`${APP_API}/session-control/start`, {
        sessionKey, agentId, maxMinutes, idleSeconds,
      })
      const voiceSessionId = voiceSessionIdOf(admitted)
      if (voiceGenerationRef.current !== generation) {
        // A later start/stop owns this chat now. Release only the admission this
        // stale response created; never issue an unscoped stop for the chat.
        if (voiceSessionId) {
          await apiRef.current.post(`${APP_API}/session-control/stop`, { sessionKey, voiceSessionId }).catch(() => undefined)
        }
        media.getTracks().forEach(track => track.stop())
        await context.close().catch(() => undefined)
        if (streamRef.current === media) streamRef.current = null
        if (audioRef.current === context) audioRef.current = null
        return
      }
      activeVoiceRef.current = { sessionKey, generation, voiceSessionId }
      patchLive({ sessionKey })
      void refreshUsage()
      const wire = admitted?.wire
      inputSampleRateRef.current = declaredSampleRate(wire?.inputSampleRate, 'input sample rate')
      outputSampleRateRef.current = declaredSampleRate(wire?.outputSampleRate, 'output sample rate')
      trustedTailnetHostRef.current = trustedTailnetHost(wire?.trustedTailnetHost)
      const webSocketUrl = resolveVoiceWebSocketUrl(
        String(admitted?.webSocketUrl || ''),
        trustedTailnetHostRef.current,
      )
      const admittedExpiry = Number(admitted?.session?.expiresAt) * 1000
      const hardDelay = Number.isFinite(admittedExpiry)
        ? Math.max(0, Math.min(maxMinutes * 60_000, admittedExpiry - Date.now()))
        : maxMinutes * 60_000
      hardTimerRef.current = window.setTimeout(() => {
        if (voiceGenerationRef.current === generation) {
          void stopVoiceForSession(sessionKey, 'Voice stopped at the hard session limit.')
        }
      }, hardDelay)
      const socketStartedAt = Date.now()
      const socket = new WebSocket(webSocketUrl)
      socket.binaryType = 'arraybuffer'
      socketRef.current = socket
      heardSpeechRef.current = false
      quietMsRef.current = 0

      socket.onopen = () => {
        if (voiceGenerationRef.current !== generation) {
          socket.close(1000, 'start cancelled')
          return
        }
        void acquireScreenWakeLock()
        setVoiceState('active')
        setVoiceDetail('Listening · stop is always available.')
        sessionOpenedAtRef.current = Date.now()
        setSessionSeconds(0)
        if (elapsedIntervalRef.current != null) window.clearInterval(elapsedIntervalRef.current)
        elapsedIntervalRef.current = window.setInterval(() => {
          if (sessionOpenedAtRef.current != null) {
            setSessionSeconds(Math.max(0, Math.floor((Date.now() - sessionOpenedAtRef.current) / 1000)))
          }
        }, 1000)
        resetIdle()
        const source = context.createMediaStreamSource(media)
        const processor = context.createScriptProcessor(2048, 1, 1)
        const sink = context.createGain()
        sink.gain.value = 0
        source.connect(processor)
        processor.connect(sink)
        sink.connect(context.destination)
        processorRef.current = processor
        processor.onaudioprocess = event => {
          if (socket.readyState !== WebSocket.OPEN) return
          const input = event.inputBuffer.getChannelData(0)
          let energy = 0
          for (let index = 0; index < input.length; index += 1) energy += input[index] * input[index]
          const rms = Math.sqrt(energy / Math.max(1, input.length))
          const durationMs = input.length / context.sampleRate * 1000
          if (rms > 0.018) {
            heardSpeechRef.current = true
            quietMsRef.current = 0
            resetIdle()
          } else if (heardSpeechRef.current) {
            quietMsRef.current += durationMs
          }
          socket.send(resampleToPcm16(input, context.sampleRate, inputSampleRateRef.current))
          if (heardSpeechRef.current && quietMsRef.current >= 750) {
            socket.send(JSON.stringify({ type: 'input_audio_buffer.commit', pad_partial: true }))
            heardSpeechRef.current = false
            quietMsRef.current = 0
          }
        }
      }
      socket.onmessage = event => {
        if (voiceGenerationRef.current !== generation) return
        if (event.data instanceof ArrayBuffer) return playPcm(event.data)
        if (event.data instanceof Blob) return void event.data.arrayBuffer().then(buffer => {
          if (voiceGenerationRef.current === generation && socketRef.current === socket) playPcm(buffer)
        })
        try {
          const value = JSON.parse(String(event.data))
          if (value.type === 'error') {
            const message = String(value.message || value.code || 'Voice runtime error')
            // A barge-in cancel can reach the provider just after a response
            // completed; the provider answers "no active response found". That
            // race is benign (nothing failed, nothing leaked) and must not read
            // as a session error.
            if (/no active response found/i.test(message)) {
              setVoiceDetail('Barge-in raced a finished response (harmless).')
            } else {
              setError(message)
            }
          } else if (value.type === 'state') {
            const state = String(value.state || '')
            setVoiceDetail(state === 'ready' ? 'Listening · runtime ready.' : `Runtime · ${state}`)
          } else if (value.type === 'response.output_audio.delta') {
            let sampleRate: number
            try {
              sampleRate = declaredSampleRate(value.sample_rate ?? value.sampleRate ?? outputSampleRateRef.current, 'output sample rate')
            } catch {
              setError('Voice runtime sent an invalid output sample rate. Playback was stopped for safety.')
              return void stopVoiceForSession(sessionKey, 'Voice stopped because output audio was invalid.')
            }
            const pcm = decodeBase64Pcm(value.delta)
            if (!pcm) {
              setError('Voice runtime sent invalid PCM audio. Playback was stopped for safety.')
              return void stopVoiceForSession(sessionKey, 'Voice stopped because output audio was invalid.')
            }
            playPcm(pcm, sampleRate)
          } else if (value.type === 'tool_proposal') {
            const proposal = boundedToolProposal(value)
            if (proposal) {
              if (liveState.approvalMode !== 'ask') {
                setVoiceDetail(`Auto-approved read-only request · ${proposal.function} (${liveState.approvalMode} mode).`)
                void autoDecideToolProposal(proposal)
              } else {
                setPendingTool(proposal)
                setVoiceDetail('Review the exact read-only request below. Voice cannot approve it for you.')
              }
            } else {
              setError('Voice proposed an unsupported or invalid tool request. Nothing was approved.')
            }
          } else if (value.type === 'tool_result') {
            setPendingTool(null)
            setVoiceDetail(`Tool request · ${String(value.status || 'finished')}`)
          }
        } catch { /* binary/text transcript variants are optional */ }
      }
      socket.onerror = () => {
        if (voiceGenerationRef.current !== generation) return
        let target = 'the voice runtime'
        try {
          const parsed = new URL(webSocketUrl)
          target = `${parsed.hostname}:${parsed.port || (parsed.protocol === 'wss:' ? '443' : '80')}`
        } catch { /* keep the generic label */ }
        const elapsed = Math.max(0, Date.now() - socketStartedAt)
        setError(`The voice socket could not connect (${target}, ${elapsed}ms, handshake ${socket.readyState === WebSocket.OPEN ? 'open' : 'not completed'}). Check Agentic Voice and its Tailnet URL.`)
      }
      socket.onclose = () => {
        if (voiceGenerationRef.current === generation && socketRef.current === socket) {
          void stopVoiceForSession(sessionKey, 'Voice connection ended.')
        }
      }
    } catch (nextError) {
      if (voiceGenerationRef.current === generation) {
        setError(messageOf(nextError))
        await stopVoiceForSession(sessionKey, 'Voice did not start.')
      }
    } finally {
      // busy is module-wide live state: clear it even if the chat changed meanwhile.
      if (voiceGenerationRef.current === generation) setBusy(false)
    }
  }

  async function decideToolProposal(decision: 'allow_once' | 'decline') {
    const proposal = pendingTool
    if (!proposal) return
    setBusy(true)
    setError('')
    try {
      await submitToolDecision(proposal, decision)
      setPendingTool(null)
      setVoiceDetail(decision === 'allow_once'
        ? 'Allowed once. Waiting for the verified tool receipt and spoken result.'
        : 'Declined. The tool was not run.')
    } catch (nextError) {
      setError(`Tool decision failed: ${messageOf(nextError)}`)
    } finally {
      setBusy(false)
    }
  }

  async function addOrSaveLoop() {
    setBusy(true)
    setError('')
    try {
      const body = {
        message: loopInstruction.trim(),
        idle_secs: intervalSeconds,
        max_cycles: maxCycles,
        max_runtime_secs: maxRuntimeMinutes * 60,
      }
      const value = loop
        ? await api.patch<any>(`/api/autonudge/${encodeURIComponent(loop.id)}`, { ...body, active: loop.active })
        : await api.post<any>('/api/autonudge', { ...body, slot_key: slot, active: true })
      setLoop(value.loop)
    } catch (nextError) {
      setError(messageOf(nextError))
    } finally {
      setBusy(false)
    }
  }

  async function setLoopActive(active: boolean) {
    if (!loop) return
    setBusy(true)
    setError('')
    try {
      const value = await api.patch<any>(`/api/autonudge/${encodeURIComponent(loop.id)}`, { active })
      setLoop(value.loop)
    } catch (nextError) {
      setError(messageOf(nextError))
    } finally {
      setBusy(false)
    }
  }

  async function clearLoop() {
    if (!loop) return
    setBusy(true)
    setError('')
    try {
      await api.del(`/api/autonudge/${encodeURIComponent(loop.id)}`)
      setLoop(null)
    } catch (nextError) {
      setError(messageOf(nextError))
    } finally {
      setBusy(false)
    }
  }

  async function testPhonePath() {
    setBusy(true)
    setError('')
    try {
      const value = await api.get<any>('/api/health')
      setPhoneCheck(value?.ok === false ? 'Gateway answered, but reported unhealthy.' : `This browser reached ${window.location.host}.`)
    } catch (nextError) {
      setPhoneCheck('This browser could not reach the authenticated KiroCrew health route.')
      setError(messageOf(nextError))
    } finally {
      setBusy(false)
    }
  }

  const field = 'w-full rounded-md border border-border bg-bg px-2 py-1.5 text-[12px] text-text outline-none focus:border-accent'
  const button = 'rounded-md border border-border px-2.5 py-1.5 text-[11px] font-medium disabled:opacity-40'
  const phoneReadiness = iOSBrowser && (voiceState !== 'active' || isBackground)
    ? isBackground
      ? 'Phone is notification-ready. An active call keeps running while this tab is away — iOS may suspend the microphone on its own, so keep the screen on for a continuous call.'
      : 'Phone is ready for tap-to-speak. Start voice yourself; this control never opens the microphone autonomously.'
    : ''

  return <div className="w-[340px] max-w-full max-h-[min(72vh,620px)] overflow-y-auto bg-bg-elevated p-3 text-text">
    <div className="flex items-center justify-between gap-2">
      <div><div className="text-[13px] font-semibold">Wanda</div><div className="text-[10px] text-muted truncate max-w-[245px]">{session.folderName || slot}</div></div>
      <span className={`text-[10px] ${voiceState === 'active' ? 'text-ok' : 'text-muted'}`}>{voiceState}{voiceState === 'active' && sessionSeconds != null ? ` · ${formatElapsed(sessionSeconds)}` : ''}</span>
    </div>
    <div className="mt-2 grid grid-cols-4 gap-1 rounded-md bg-bg p-1">
      {(['voice', 'loops', 'safety', 'settings'] as Tab[]).map(item => <button key={item} className={`rounded px-2 py-1 text-[11px] capitalize ${tab === item ? 'bg-bg-elevated text-text shadow-sm' : 'text-muted'}`} onClick={() => setTab(item)}>{item}</button>)}
    </div>

    {tab === 'voice' && <div className="mt-3 space-y-3">
      <label className="block text-[11px] text-muted">Voice route<select className={field} value={agentId} disabled={voiceState === 'active'} onChange={event => setAgentId(event.target.value)}>{profiles.map(profile => <option key={profile.id} value={profile.id}>{profile.label}</option>)}</select></label>
      <div className="grid grid-cols-2 gap-2">
        <label className="text-[11px] text-muted">Hard limit (min)<input className={field} type="number" min={1} max={30} value={maxMinutes} onChange={event => setMaxMinutes(Math.max(1, Math.min(30, Number(event.target.value) || 1)))} /></label>
        <label className="text-[11px] text-muted">Idle stop (sec)<input className={field} type="number" min={10} max={300} value={idleSeconds} onChange={event => setIdleSeconds(Math.max(10, Math.min(300, Number(event.target.value) || 10)))} /></label>
      </div>
      <div className="rounded-md border border-border bg-bg p-2 text-[11px] text-muted">{voiceDetail}</div>
      {pendingTool && <div className="rounded-md border border-accent/40 bg-bg p-2 text-[11px]">
        <div className="font-medium text-text">Read-only request · {pendingTool.function}</div>
        <code className="mt-1 block max-h-20 overflow-auto whitespace-pre-wrap break-all text-[10px] text-muted">{JSON.stringify(pendingTool.arguments)}</code>
        <div className="mt-2 flex gap-2">
          <button className={`${button} border-accent bg-accent text-white`} disabled={busy} onClick={() => void decideToolProposal('allow_once')}>Allow once</button>
          <button className={`${button} border-danger text-danger`} disabled={busy} onClick={() => void decideToolProposal('decline')}>Decline</button>
        </div>
      </div>}
      {phoneReadiness && <div className="rounded-md border border-border bg-bg p-2 text-[11px] text-muted">{phoneReadiness}</div>}
      <div className="flex gap-2">
        {voiceState === 'active' ? <button className={`${button} border-danger text-danger`} disabled={busy} onClick={() => void stopVoice()}>Stop voice</button> : <button className={`${button} border-accent bg-accent text-white`} disabled={busy || !session.sessionKey} onClick={() => void startVoice()}>{iOSBrowser ? 'Tap to speak' : 'Start voice'}</button>}
        <button className={button} disabled={busy} onClick={() => void load()}>Refresh</button>
      </div>
      {usage && <div className="text-right text-[10px] tabular-nums text-muted">{`Voice · today ${formatUsageMinutes(usage.voiceMinutes.today)} · 7d ${formatUsageMinutes(usage.voiceMinutes.week)} · 30d ${formatUsageMinutes(usage.voiceMinutes.month)}`}</div>}
    </div>}

    {tab === 'loops' && <div className="mt-3 space-y-3">
      <label className="block text-[11px] text-muted">Loop instruction<textarea className={`${field} min-h-[92px] resize-y`} maxLength={4000} value={loopInstruction} onChange={event => setLoopInstruction(event.target.value)} /></label>
      <div className="grid grid-cols-3 gap-2">
        <label className="text-[10px] text-muted">Idle sec<input className={field} type="number" min={30} max={86400} value={intervalSeconds} onChange={event => setIntervalSeconds(Math.max(30, Math.min(86400, Number(event.target.value) || 60)))} /></label>
        <label className="text-[10px] text-muted">Cycles<input className={field} type="number" min={1} max={100} value={maxCycles} onChange={event => setMaxCycles(Math.max(1, Math.min(100, Number(event.target.value) || 1)))} /></label>
        <label className="text-[10px] text-muted">Runtime min<input className={field} type="number" min={1} max={180} value={maxRuntimeMinutes} onChange={event => setMaxRuntimeMinutes(Math.max(1, Math.min(180, Number(event.target.value) || 1)))} /></label>
      </div>
      <div className="rounded-md border border-border bg-bg p-2 text-[11px] text-muted">{loop ? `${loop.active ? 'Running' : 'Stopped'} · cycle ${loop.cycle_count || 0}/${loop.max_cycles || '∞'}` : 'No loop · KiroCrew native auto-nudge remains off.'}</div>
      <div className="flex flex-wrap gap-2">
        <button className={`${button} border-accent bg-accent text-white`} disabled={busy || !loopInstruction.trim()} onClick={() => void addOrSaveLoop()}>{loop ? 'Save changes' : 'Add & start'}</button>
        {loop && <button className={button} disabled={busy} onClick={() => void setLoopActive(!loop.active)}>{loop.active ? 'Stop' : 'Start'}</button>}
        {loop && <button className={`${button} border-danger text-danger`} disabled={busy} onClick={() => void clearLoop()}>Clear</button>}
      </div>
    </div>}

    {tab === 'safety' && <div className="mt-3 space-y-2 text-[11px] text-muted">
      <div className="rounded-md border border-border bg-bg p-2"><strong className="text-text">Bounded by default.</strong><br />Wanda stops on idle, the hard limit, a lost connection, or the Stop button — closing this panel, clicking around the chat, switching chats or backgrounding the device does not stop her. Loops use KiroCrew's native cadence, cycle, and wall-clock caps. Her screen wake lock keeps the phone awake while she is on.</div>
      <div className="rounded-md border border-border bg-bg p-2"><strong className="text-text">No autonomous approvals.</strong><br />Voice may propose tools, but execution remains behind Agentic Voice/KiroCrew exact Allow once or Decline gates.</div>
      <div className="rounded-md border border-border bg-bg p-2"><strong className="text-text">Phone access.</strong><br />Use a fresh KiroCrew mobile link on the same Tailnet. A working health page proves routing; microphone use still requires Safari permission. On iPhone, set Settings → Safari → Microphone to Allow once (or aA → Website Settings → Microphone) so she stops asking every time; adding KiroCrew to the Home Screen keeps that grant.</div>
      <div className="flex items-center gap-2"><button className={button} disabled={busy} onClick={() => void testPhonePath()}>Test this browser</button><span className="text-[10px]">{phoneCheck}</span></div>
      <code className="block break-all rounded bg-bg p-2 text-[10px]">{session.cwd || 'No workspace path reported'}</code>
    </div>}

    {tab === 'settings' && <div className="mt-3 space-y-2 text-[11px] text-muted">
      <div className="rounded-md border border-border bg-bg p-2">
        <div className="flex items-center justify-between gap-2">
          <span><strong className="text-text">Playback speed.</strong><br />Wanda's voice only; pitch shifts slightly. Applies from the next audio frame.</span>
          <select aria-label="Playback speed" className={field} value={playbackRate} onChange={event => setPlaybackRateValue(Number(event.target.value))}>
            {PLAYBACK_RATES.map(rate => <option key={rate} value={rate}>{rate}×</option>)}
          </select>
        </div>
      </div>
      <div className="rounded-md border border-border bg-bg p-2">
        <strong className="text-text">Voice &amp; tools.</strong><br />The xAI route's own profile: choose one of its built-in voices and whether reviewed tools may be offered for one-shot approval. Saving re-qualifies the route (one short metered canary in Agentic Voice).
        {voiceProfile
          ? <div className="mt-2 space-y-2">
              <label className="flex items-center justify-between gap-2"><span>Voice</span>
                <select aria-label="Voice" className={field} value={draftVoice} onChange={event => setDraftVoice(event.target.value)}>
                  {(voiceProfile.voiceChoices || []).map(choice => <option key={choice} value={choice}>{choice}</option>)}
                </select>
              </label>
              <label className="flex items-center justify-between gap-2"><span>Offer tools (one-shot approval)</span>
                <input aria-label="Tool proposals" type="checkbox" checked={draftTools} onChange={event => setDraftTools(event.target.checked)} />
              </label>
              <div className="flex flex-wrap items-center gap-2">
                <button className={button} disabled={profileSaving || (draftVoice === voiceProfile.voice && draftTools === voiceProfile.allowToolProposals)} onClick={() => void saveVoiceProfile()}>{profileSaving ? 'Saving…' : 'Save voice settings'}</button>
                <button className={button} onClick={() => { try { navigate('/apps/agentic-voice-crew-bridge') } catch { /* navigation unavailable in this host */ } }}>Open full settings</button>
              </div>
              <div className="text-[10px]">Route xAI · {qualification || 'state unknown'}{voiceProfile.credentialConfigured === false ? ' · no saved credential' : ''}</div>
            </div>
          : <div className="mt-1 text-[10px]">Loading the xAI speech profile…</div>}
        {profileMessage && <div className="mt-1 text-[10px] text-text">{profileMessage}</div>}
      </div>
      <div className="rounded-md border border-border bg-bg p-2">
        <strong className="text-text">Permission mode.</strong><br />What happens to the reviewed read-only requests her runtime offers. She can never execute anything herself - the model only proposes.
        <div className="mt-2 flex flex-wrap items-center gap-1">
          {(['ask', 'trust', 'yolo'] as ApprovalMode[]).map(mode => (
            <button key={mode} aria-pressed={live.approvalMode === mode} className={`${button} capitalize ${live.approvalMode === mode ? 'border-accent bg-accent text-white' : ''}`} onClick={() => selectApprovalMode(mode)}>{mode}</button>
          ))}
        </div>
        <div className="mt-1 text-[10px]">{APPROVAL_MODE_HINT[live.approvalMode]}</div>
      </div>
      <div className="rounded-md border border-border bg-bg p-2"><strong className="text-text">Always true.</strong><br />Every request is one-shot and the reviewed set is read-only. Approvals are exact; nothing else can be requested.</div>
    </div>}

    {error && <div role="alert" className="mt-3 rounded-md border border-danger/40 bg-danger/10 p-2 text-[11px] text-danger">{error}</div>}
  </div>
}
