import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import {
  ArrowUp, Check, ClipboardList, Command, ExternalLink, FileText,
  FlaskConical, FolderGit2, History, ListChecks, MessageSquare, Plus,
  RefreshCw, RotateCcw, Slash, Square, Terminal as TerminalIcon, X,
} from 'lucide-react'
import { API, type Json } from '../api'
import MarkdownRenderer from './MarkdownRenderer'
import HarknessTerminal from './HarknessTerminal'

interface Props {
  open: boolean
  obscured?: boolean
  activeProject?: string
  theme: 'pearl' | 'night'
  provider: 'harkness' | 'harkness-antigravity' | 'antigravity'
  draftRequest?: { id: number; text: string }
}

type DrawerMode = 'chat' | 'cli' | 'terminal'
type FeedKey = DrawerMode
interface ModelEffort { levels: string[]; default: string }
type AgentMode = 'ask' | 'plan' | 'act' | 'auto' | 'learn'
type DraftKey = Exclude<FeedKey, 'chat'> | AgentMode

interface ToolCallCard {
  id?: string
  name: string
  status: string
  returncode?: number
  duration_ms?: number
  output?: string
}

interface FeedMessage {
  role: 'user' | 'assistant'
  meta: string
  text: string
  reasoning?: string | null
  tool_calls?: ToolCallCard[]
}

interface ModelGroup { label: string; models: string[] }

function localModelGroups(groups: unknown, models: string[]): ModelGroup[] {
  const remaining = new Set(models)
  const result: ModelGroup[] = []
  if (Array.isArray(groups)) {
    for (const group of groups) {
      if (typeof group?.label !== 'string' || !Array.isArray(group.models)) continue
      const ids = group.models.filter((id: unknown): id is string => typeof id === 'string' && remaining.delete(id))
      if (ids.length) result.push({ label: group.label, models: ids })
    }
  }
  if (remaining.size) result.push({ label: 'Local models', models: [...remaining] })
  return result
}

interface StudioSession {
  session_id: string
  title: string
  running?: boolean
}

interface StudioTurn {
  role: 'user' | 'assistant' | 'tool'
  text: string
}

interface StudioRun { run_id: string; prompt: string }

interface StudioApproval {
  approval_id: string
  tool_name: string
  summary: string
  resolving?: boolean
  preview_diffs?: { path: string; diff_lines?: string[] }[]
}

interface StudioSessionState {
  turns: StudioTurn[]
  session: StudioSession
  active_run: StudioRun | null
  after_seq: number
  pending_approvals?: StudioApproval[]
}

interface StudioEvent {
  seq: number
  run_id: string
  type: string
  delta?: string
  tool?: string
  ok?: boolean
  output?: string
  error?: string
}

interface StudioEvents {
  events: StudioEvent[]
  cursor: number
  has_more: boolean
  history_trimmed: boolean
  active_run: StudioRun | null
}

const HARKNESS_ROUTE = `${API}/fusion/harkness`
function modelName(id: string) { return id.replace(/^local:[0-9]+:|^antigravity:/, '') }

const AGY_EFFORTS = ['low', 'medium', 'high', 'xhigh'] as const
const EFFORT_NAMES: Record<string, string> = { off: 'Off', low: 'Low', medium: 'Medium', high: 'High', max: 'Max', xhigh: 'Extra high' }

function agyFamily(id: string) { return modelName(id).replace(/-(low|medium|high|xhigh)$/, '') }
function agyEffort(id: string) { return modelName(id).match(/-(low|medium|high|xhigh)$/)?.[1] }
function familyLabel(id: string) {
  return id.replace(/(claude-(?:opus|sonnet|haiku))-(\d+)-(\d+)/, '$1-$2.$3')
    .split('-').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')
}

function sessionRoute(sessionId: string, suffix = '') {
  return `${HARKNESS_ROUTE}/sessions/${encodeURIComponent(sessionId)}${suffix}`
}

function sessionMessages(turns: StudioTurn[], assistant: string): FeedMessage[] {
  return turns.map(turn => ({
    role: turn.role === 'user' ? 'user' : 'assistant',
    meta: turn.role === 'user' ? 'You' : turn.role === 'tool' ? 'Studio tool' : assistant,
    text: turn.text,
  }))
}

const SLASH_COMMANDS = [
  { cmd: '/help', desc: 'Show all Harkness slash commands', autoRun: true },
  { cmd: '/doctor', desc: 'Host RAM, SSD, model & endpoint diagnostics', autoRun: true },
  { cmd: '/mlx list', desc: 'List local MLX models', autoRun: true },
  { cmd: '/mlx memory', desc: 'Show the host’s unified memory breakdown', autoRun: true },
  { cmd: '/mlx slots', desc: 'Inspect active MLX KV cache slots', autoRun: true },
  { cmd: '/briefs', desc: 'Regenerate research briefs from receipts', autoRun: true },
  { cmd: '/sync-check', desc: 'Dry-run Google Drive & NotebookLM sync', autoRun: true },
  { cmd: '/plan ', desc: 'Read-only architectural plan prompt', autoRun: false },
  { cmd: '/act ', desc: 'Run workspace tools with approval', autoRun: false },
  { cmd: '/auto ', desc: 'Run the autonomous agent with approvals', autoRun: false },
  { cmd: '/learn ', desc: 'Run with Harkness learning and approvals', autoRun: false },
  { cmd: '/ask ', desc: 'Direct natural-language query', autoRun: false },
]

const CLI_PRESETS = [
  { label: '/doctor', cmd: '/doctor' },
  { label: '/mlx memory', cmd: '/mlx memory' },
  { label: '/mlx list', cmd: '/mlx list' },
  { label: '/briefs', cmd: '/briefs' },
  { label: '/sync-check', cmd: '/sync-check' },
]

const MODE_LABELS = { chat: 'Workbench', terminal: 'Terminal', cli: 'Commands' } as const
const VIEW_ICONS = { chat: MessageSquare, terminal: TerminalIcon, cli: Slash }
const CHAT_MODES = { ask: 'Ask', plan: 'Plan', act: 'Act', auto: 'Auto', learn: 'Learn' } as const
const WORKSPACE_ACTIONS = [
  { label: 'Run tests', icon: ListChecks, mode: 'act', text: 'Find the test command most relevant to this campaign or task. Propose and execute the focused tests with my approval. Report the actual command, exit status, and any failures.' },
  { label: 'Update documentation', icon: FileText, mode: 'act', text: 'Inspect the current docs and repository evidence for this campaign. Propose and make focused updates to the appropriate local documentation with my approval. Verify source references.' },
  { label: 'Review research evidence', icon: FlaskConical, mode: 'plan', text: 'Inspect the campaign evidence folder and local benchmark reports. Summarize verified findings, unresolved blockers, and the next experiment. Give the exact evidence paths and commands.' },
] as const

export default function HarknessDrawer({ open, obscured = false, activeProject, theme, provider, draftRequest }: Props) {
  const visible = open && !obscured
  const isAgy = provider === 'antigravity'
  const cloudWorkspace = provider === 'harkness-antigravity'
  const cloudModel = isAgy || cloudWorkspace
  const assistant = isAgy ? 'Antigravity CLI' : cloudWorkspace ? 'Harkness with Antigravity' : 'Harkness'
  const selectedSessionKey = 'research-bench.' + provider + '.last-session'
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [mode, setMode] = useState<DrawerMode>('chat')
  const hdTheme = theme === 'pearl' ? 'grimoire' : 'nocturne'
  const [studioOnline, setStudioOnline] = useState<boolean | null>(null)
  const [omlxOnline, setOmlxOnline] = useState<boolean | null>(null)
  const [modelGroups, setModelGroups] = useState<ModelGroup[]>([])
  const [loadingServices, setLoadingServices] = useState(true)
  const [serviceRevision, setServiceRevision] = useState(0)
  const [terminalAvailable, setTerminalAvailable] = useState(false)
  const modelKey = 'research-bench.' + provider + '.model'
  const [model, setModel] = useState<string>(() => {
    try { return window.localStorage.getItem(modelKey) || '' } catch { return '' }
  })
  function chooseModel(id: string) {
    setModel(id)
    try { window.localStorage.setItem(modelKey, id) } catch { /* Optional preference. */ }
  }
  const [modelEfforts, setModelEfforts] = useState<Record<string, ModelEffort>>({})
  const [effortChoices, setEffortChoices] = useState<Record<string, string>>(() => {
    try {
      const parsed = JSON.parse(window.localStorage.getItem('research-bench.harkness.model-efforts') || '{}')
      return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed : {}
    } catch { return {} }
  })
  const localEffort = modelEfforts[model]
  const effort = localEffort?.levels.includes(effortChoices[model]) ? effortChoices[model] : localEffort?.default
  const [agentMode, setAgentMode] = useState<AgentMode>('ask')
  const [sessions, setSessions] = useState<StudioSession[]>([])
  const [activeSessionId, setActiveSessionId] = useState<string>('')
  const [workspace, setWorkspace] = useState('')
  const [studioUrl, setStudioUrl] = useState('')
  const [studioError, setStudioError] = useState('')
  const [workbenchReady, setWorkbenchReady] = useState(false)
  const [researchWorkspace, setResearchWorkspace] = useState(false)
  const [nativeTuiAvailable, setNativeTuiAvailable] = useState(false)
  const [terminalNotice, setTerminalNotice] = useState('')
  const [terminalBusy, setTerminalBusy] = useState(false)
  const [activeRun, setActiveRun] = useState<StudioRun | null>(null)
  const [pendingApprovals, setPendingApprovals] = useState<StudioApproval[]>([])
  const [liveReply, setLiveReply] = useState('')
  const [activity, setActivity] = useState<StudioEvent[]>([])
  const [syncRevision, setSyncRevision] = useState(0)
  const [telemetry, setTelemetry] = useState<Partial<Record<FeedKey, string>>>({})
  const [drafts, setDrafts] = useState<Partial<Record<DraftKey, string>>>({})
  const feedKey = mode
  const draftKey = mode === 'chat' ? agentMode : mode
  const input = drafts[draftKey] ?? ''
  const [slashDismissed, setSlashDismissed] = useState(false)
  const [selectedSlash, setSelectedSlash] = useState(-1)
  const [busyMode, setBusyMode] = useState<DrawerMode | null>(null)
  const busy = busyMode !== null || (mode === 'chat' && (loadingServices || (studioOnline === true && activeRun !== null)))
  const composerDisabled = busy || (mode === 'chat' && (studioOnline !== true || !model || pendingApprovals.length > 0))
  const promptHistory = useRef<Partial<Record<FeedKey, string[]>>>({})
  const historyPosition = useRef<number | null>(null)
  const promptDraft = useRef('')
  const inFlightRef = useRef(false)
  const inputRef = useRef<HTMLTextAreaElement | null>(null)
  const selectedSessionRef = useRef('')
  const seenDraftRef = useRef<number | null>(null)
  const sequenceRef = useRef(0)
  const syncRevisionRef = useRef(0)
  const slashId = useId()
  const feedRef = useRef<HTMLDivElement>(null)
  const followFeed = useRef(true)
  const [feeds, setFeeds] = useState<Partial<Record<FeedKey, FeedMessage[]>>>({})
  const messages = feeds[feedKey] ?? []
  const canOpenStudio = typeof window !== 'undefined' && ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)

  useEffect(() => {
    if (!visible) return
    let cancelled = false
    setLoadingServices(true)
    void apiRef.current
      .get<Json>(`${API}/fusion/harkness/sessions`)
      .then(async (res) => {
        if (cancelled) return
        const source = isAgy ? res.antigravity : cloudWorkspace ? res.cloud_workbench : res
        const online = cloudModel ? source?.available === true : res.studio_online === true
        setStudioOnline(online)
        setOmlxOnline(isAgy ? null : res.omlx_online === true)
        const catalog = cloudModel ? source?.models : res.studio_models
        const available = Array.isArray(catalog) ? catalog.filter((id): id is string => typeof id === 'string') : []
        const preferred = cloudModel ? source?.default_model : res.studio_default_model
        setModelEfforts(res.model_efforts ?? {})
        setModelGroups(localModelGroups(cloudModel ? [] : res.studio_model_groups, available))
        setModel(current => available.includes(current) ? current : (available.includes(preferred) ? preferred : available[0] ?? ''))
        setWorkspace([res.workspace_name, res.git_branch].filter(Boolean).join(' · '))
        setStudioUrl(typeof res.studio_url === 'string' ? res.studio_url : '')
        setStudioError(online ? available.length ? '' : 'No registered models are available.'
          : String(source?.error || assistant + ' is unavailable.'))
        setWorkbenchReady(!isAgy && res.workbench_ready === true)
        if (isAgy || res.workbench_ready !== true) setAgentMode(current => current === 'plan' ? 'plan' : 'ask')
        setResearchWorkspace(!isAgy && res.research_workspace === true)
        setNativeTuiAvailable(!cloudModel && res.native_tui_available === true)
        setTerminalAvailable(!cloudModel && (res.terminal_available ?? res.native_tui_available) === true)
        const entries: StudioSession[] = Array.isArray(source?.sessions) ? source.sessions : []
        setSessions(entries)
        let previous = selectedSessionRef.current
        try { previous ||= window.localStorage.getItem(selectedSessionKey) || '' } catch { /* Session storage is optional. */ }
        const restoreId = entries.some(session => session.session_id === previous) ? previous : source?.active_session_id
        if (entries.some(session => session.session_id === restoreId) && typeof restoreId === 'string' && restoreId) {
          try {
            const session = await readSession(restoreId)
            if (!cancelled && !inFlightRef.current) showSession(session, true)
          } catch {
            if (!cancelled) setStudioError('Could not reopen the saved conversation. Select it again to retry.')
          }
        } else if (online) {
          selectSession('')
          setActiveRun(null)
          setPendingApprovals([])
          setLiveReply('')
          setActivity([])
          setFeeds(previous => ({ ...previous, chat: [] }))
          setModeTelemetry('chat', '')
        }
      })
      .catch(() => {
        if (cancelled) return
        setStudioOnline(false)
        setOmlxOnline(null)
        setWorkbenchReady(false)
        setResearchWorkspace(false)
        setNativeTuiAvailable(false)
        setTerminalAvailable(false)
        setWorkspace('')
        setModelGroups([])
        setModel('')
        setAgentMode(current => current === 'plan' ? 'plan' : 'ask')
        setStudioError('Could not reach ' + assistant + '.')
      })
      .finally(() => { if (!cancelled) setLoadingServices(false) })
    return () => { cancelled = true }
  }, [visible, serviceRevision, provider])

  useEffect(() => {
    historyPosition.current = null
  }, [feedKey])

  useEffect(() => {
    if (!visible || !draftRequest || draftRequest.id === seenDraftRef.current) return
    seenDraftRef.current = draftRequest.id
    setMode('chat')
    setAgentMode('plan')
    updateInput(draftRequest.text.slice(0, 4000), 'plan')
    inputRef.current?.focus()
  }, [visible, draftRequest])

  useEffect(() => {
    if (visible && followFeed.current && feedRef.current) feedRef.current.scrollTop = feedRef.current.scrollHeight
  }, [messages, visible, activeRun, liveReply])

  const slashMatches = useMemo(() => {
    const trimmed = input.trimStart()
    if (isAgy || mode === 'terminal' || slashDismissed || !trimmed.startsWith('/')) return []
    const q = trimmed.toLowerCase()
    return SLASH_COMMANDS.filter(c => (!cloudWorkspace || Object.keys(CHAT_MODES).some(id => c.cmd === '/'+id)) && (mode !== 'cli' || c.autoRun) && c.cmd.toLowerCase().startsWith(q))
  }, [input, mode, slashDismissed])

  useEffect(() => {
    if (selectedSlash >= 0) document.getElementById(`${slashId}-${selectedSlash}`)?.scrollIntoView({ block: 'nearest' })
  }, [selectedSlash, slashId])

  useEffect(() => {
    if (!visible || !studioOnline || !activeSessionId || !activeRun) return
    const sessionId = activeSessionId
    const runId = activeRun.run_id
    let cancelled = false
    let timer: number | undefined
    const poll = async () => {
      try {
        if (isAgy || workbenchReady) {
          const response = await apiRef.current.get<StudioEvents>(sessionRoute(sessionId, `/events?after_seq=${sequenceRef.current}`))
          if (cancelled || selectedSessionRef.current !== sessionId || syncRevisionRef.current !== syncRevision) return
          sequenceRef.current = response.cursor
          const runEvents = response.events.filter(event => event.run_id === runId)
          const delta = runEvents.filter(event => event.type === 'text.delta').map(event => event.delta ?? '').join('')
          if (delta) setLiveReply(previous => (previous + delta).slice(-16000))
          const actions = runEvents.filter(event => event.type.startsWith('tool.') || event.type.startsWith('approval.'))
          if (actions.length) setActivity(previous => [...previous, ...actions].slice(-60))
          const failed = runEvents.find(event => event.type === 'run.error')
          if (failed) setStudioError(failed.error || 'Harkness reported a run failure.')
          if (response.active_run?.run_id === runId || response.has_more) {
            timer = window.setTimeout(poll, response.has_more ? 20 : 950)
            return
          }
        }
        const session = await readSession(sessionId)
        if (cancelled || selectedSessionRef.current !== sessionId || syncRevisionRef.current !== syncRevision) return
        if (session.active_run) {
          if (session.active_run.run_id !== runId) showSession(session, true)
          else timer = window.setTimeout(poll, 950)
          return
        }
        showSession(session)
      } catch {
        if (cancelled) return
        setModeTelemetry('chat', 'Reconnecting to the saved run…')
        timer = window.setTimeout(poll, 2200)
      }
    }
    void poll()
    return () => {
      cancelled = true
      if (timer !== undefined) window.clearTimeout(timer)
    }
  }, [visible, studioOnline, activeSessionId, activeRun?.run_id, workbenchReady, syncRevision])

  if (!open) return null

  function appendMessage(target: FeedKey, message: FeedMessage) {
    setFeeds(previous => ({ ...previous, [target]: [...(previous[target] ?? []), message] }))
  }

  function setModeTelemetry(target: FeedKey, value: string) {
    setTelemetry(previous => ({ ...previous, [target]: value }))
  }

  function selectSession(sessionId: string) {
    selectedSessionRef.current = sessionId
    setActiveSessionId(sessionId)
    try { window.localStorage.setItem(selectedSessionKey, sessionId) } catch { /* Session storage is optional. */ }
  }

  function showSession(res: StudioSessionState, resetActivity = false) {
    syncRevisionRef.current += 1
    setSyncRevision(syncRevisionRef.current)
    selectSession(res.session.session_id)
    sequenceRef.current = res.after_seq
    setActiveRun(res.active_run)
    setPendingApprovals(res.pending_approvals ?? [])
    setLiveReply('')
    if (resetActivity || res.active_run) setActivity([])
    if (resetActivity) followFeed.current = true
    setFeeds(previous => ({ ...previous, chat: sessionMessages(res.turns, assistant) }))
    setSessions(previous => [res.session, ...previous.filter(session => session.session_id !== res.session.session_id)])
    promptHistory.current.chat = res.turns.filter(turn => turn.role === 'user').slice(-50).map(turn => turn.text)
    setModeTelemetry('chat', res.active_run ? '' : 'Saved in Studio')
  }

  async function createSession() {
    const res = await api.post<{ session: StudioSession }>(`${HARKNESS_ROUTE}/sessions`, { provider })
    const entry = res.session
    if (!entry?.session_id) throw new Error('Studio did not return a conversation.')
    showSession({ session: entry, turns: [], active_run: null, after_seq: 0 }, true)
    return entry.session_id
  }

  async function changeSession(sessionId: string) {
    if (inFlightRef.current) return
    inFlightRef.current = true
    setBusyMode('chat')
    setStudioError('')
    inputRef.current?.focus()
    try {
      if (sessionId) {
        const res = await readSession(sessionId)
        showSession(res, true)
      } else {
        await createSession()
      }
      setModeTelemetry('chat', '')
      inputRef.current?.focus()
    } catch (error) {
      setStudioError(error instanceof Error ? error.message : String(error))
    } finally {
      inFlightRef.current = false
      setBusyMode(null)
    }
  }

  function readSession(sessionId: string) {
    return apiRef.current.get<StudioSessionState>(sessionRoute(sessionId))
  }

  function resetComposerNavigation() {
    setSlashDismissed(false)
    setSelectedSlash(-1)
    historyPosition.current = null
  }

  function updateInput(value: string, target = draftKey) {
    setDrafts(previous => ({ ...previous, [target]: value }))
    resetComposerNavigation()
  }

  async function chatInStudio(prompt: string, selectedMode: AgentMode) {
    const sessionId = activeSessionId || await createSession()
    const result = await api.post<{ run_id: string }>(sessionRoute(sessionId, '/messages'), {
      prompt, model, provider, agent_mode: selectedMode, ...(!isAgy && { effort, experiment_id: activeProject }),
    })
    if (!result.run_id) throw new Error('Studio did not confirm a run. Reload the conversation to check its status.')
    setLiveReply('')
    setActivity([])
    setModeTelemetry('chat', '')
    setActiveRun({ run_id: result.run_id, prompt })
  }

  async function studioAction(action: 'cancel' | 'compact' | 'retry' | 'refresh' | 'approve' | 'reject', approvalId?: string) {
    if (!activeSessionId || inFlightRef.current) return
    inFlightRef.current = true
    setBusyMode('chat')
    setStudioError('')
    try {
      if (action === 'refresh') {
        showSession(await readSession(activeSessionId))
        return
      }
      const isDecision = action === 'approve' || action === 'reject'
      const suffix = isDecision ? `/approvals/${encodeURIComponent(approvalId ?? '')}` : `/${action}`
      const payload = isDecision ? { decision: action } : action === 'retry' ? { provider, model, ...(!isAgy && { effort }), agent_mode: agentMode } : { provider }
      const result = await api.post<{ run_id?: string; cancelled?: boolean }>(sessionRoute(activeSessionId, suffix), payload)
      if (result.run_id) {
        setActivity([])
        setModeTelemetry('chat', '')
        setLiveReply('')
        setPendingApprovals([])
        setActiveRun({ run_id: result.run_id, prompt: isDecision ? `Tool decision: ${action}` : 'Retrying the last turn' })
      } else if (result.cancelled) {
        setModeTelemetry('chat', 'Cancellation requested')
      } else {
        showSession(await readSession(activeSessionId))
      }
    } catch (error) {
      setStudioError(error instanceof Error ? error.message : String(error))
    } finally {
      inFlightRef.current = false
      setBusyMode(null)
    }
  }

  async function openTextual() {
    setTerminalBusy(true)
    setTerminalNotice('')
    try {
      const result = await api.post<{ workspace_name: string }>(`${HARKNESS_ROUTE}/tui`, { theme: hdTheme })
      setTerminalNotice(`Terminal launch requested for ${result.workspace_name}.`)
    } catch (error) {
      setTerminalNotice(error instanceof Error ? error.message : String(error))
    } finally {
      setTerminalBusy(false)
    }
  }

  async function dispatch(textOverride?: string, forcedMode?: DrawerMode) {
    const activeMode = forcedMode ?? mode
    if (activeMode === 'terminal') return
    const targetFeed = activeMode
    const activeDraft = activeMode === 'chat' ? agentMode : activeMode
    const raw = (textOverride ?? drafts[activeDraft] ?? '').trim()
    if (!raw || inFlightRef.current || (activeMode === 'chat' && (loadingServices || !studioOnline || !model || activeRun !== null || pendingApprovals.length > 0))) return
    followFeed.current = true
    inFlightRef.current = true
    setBusyMode(activeMode)
    if (!textOverride) updateInput('', activeDraft)
    promptHistory.current[targetFeed] = [...(promptHistory.current[targetFeed] ?? []).slice(-49), raw]
    if (activeMode === 'chat' && studioOnline) setStudioError('')

    const slash = !isAgy && raw.match(/^\/(ask|plan|act|auto|learn)(?:\s+|$)(.*)$/is)
    const useStudio = activeMode === 'chat' && studioOnline && (cloudModel || !raw.startsWith('/') || Boolean(slash))
    if (!useStudio) appendMessage(targetFeed, { role: 'user', meta: 'You', text: raw })

    try {
      if (useStudio) {
        if (!model) throw new Error('No registered local Studio model is available. Refresh services to check again.')
        const text = slash ? slash[2].trim() : raw
        if (!text) throw new Error('Enter a prompt after the slash command.')
        await chatInStudio(text, slash ? slash[1].toLowerCase() as AgentMode : agentMode)
      } else {
        const res = await api.post<Json>(`${API}/fusion/harkness/command`, {
          mode: activeMode,
          command: activeMode === 'cli' || raw.startsWith('/') ? raw : '',
          prompt: activeMode === 'chat' && !raw.startsWith('/') ? raw : '',
          experiment_id: activeProject,
          model: model || undefined,
          effort,
          agent_mode: agentMode,
          session_id: activeSessionId || undefined,
        })
        const dur = res.duration_ms != null ? `${res.duration_ms}ms` : ''
        const tok = res.usage?.total_tokens ? `${res.usage.total_tokens} tok` : ''
        setModeTelemetry(targetFeed, [res.model, tok, dur].filter(Boolean).join(' · '))
        const tag =
          res.routed_as === 'slash_help'
            ? 'Harkness · Slash Help'
            : res.routed_as === 'omlx_chat'
              ? `Harkness · ${res.model || model} (${res.effort || effort})`
              : `CLI · exit ${res.returncode ?? 0}${dur ? ` · ${dur}` : ''}`
        appendMessage(targetFeed, {
            role: 'assistant',
            meta: tag,
            text: res.output || res.error || '(no output)',
            reasoning: res.reasoning || null,
            tool_calls: Array.isArray(res.tool_calls) ? res.tool_calls : undefined,
        })
      }
    } catch (err) {
      if (useStudio) {
        setStudioError(err instanceof Error ? err.message : String(err))
        if (!textOverride) updateInput(raw, activeDraft)
        try {
          if (selectedSessionRef.current) showSession(await readSession(selectedSessionRef.current))
        } catch { /* A failed submission is never replayed automatically. */ }
        return
      }
      appendMessage(targetFeed, {
          role: 'assistant',
          meta: 'Error',
          text: err instanceof Error ? err.message : String(err),
      })
      if (!textOverride) updateInput(raw, activeDraft)
    } finally {
      inFlightRef.current = false
      setBusyMode(null)
    }
  }

  function chooseSlash(index: number) {
    const item = slashMatches[index]
    if (!item) return
    updateInput(item.autoRun ? '' : item.cmd)
    setSlashDismissed(true)
    if (item.autoRun) void dispatch(item.cmd)
    inputRef.current?.focus()
  }

  function onComposerKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    const { key } = event
    if (event.nativeEvent.isComposing) return
    if (slashMatches.length) {
      if (key === 'Escape') {
        event.preventDefault()
        event.stopPropagation()
        setSlashDismissed(true)
        setSelectedSlash(-1)
        return
      } else if (key === 'ArrowDown' || key === 'ArrowUp') {
        event.preventDefault()
        const length = slashMatches.length
        setSelectedSlash(previous => previous < 0 ? (key === 'ArrowDown' ? 0 : length - 1) :
          (previous + (key === 'ArrowDown' ? 1 : -1) + length) % length)
        return
      } else if (key === 'Enter' && !event.shiftKey && selectedSlash >= 0) {
        event.preventDefault()
        chooseSlash(selectedSlash)
        return
      }
    }
    if (key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      if (!composerDisabled) void dispatch()
      return
    }
    const history = promptHistory.current[feedKey] ?? []
    if ((key !== 'ArrowUp' && key !== 'ArrowDown') || !history.length) return
    if (historyPosition.current === null && (key === 'ArrowDown' || input)) return
    event.preventDefault()
    const length = history.length
    if (historyPosition.current === null) promptDraft.current = input
    const next = Math.max(0, Math.min(length, (historyPosition.current ?? length) + (key === 'ArrowUp' ? -1 : 1)))
    historyPosition.current = next === length ? null : next
    setSlashDismissed(true)
    const previousPrompt = historyPosition.current === null ? promptDraft.current : history[next]
    setDrafts(previous => ({ ...previous, [draftKey]: previousPrompt }))
  }

  const EmptyIcon = VIEW_ICONS[mode]
  const showRun = mode === 'chat' && studioOnline && activeRun
  const showActions = mode === 'chat' && workbenchReady && !activeRun && !pendingApprovals.length
  const agyModels = cloudModel ? modelGroups.flatMap(group => group.models) : []
  const families = [...new Set(agyModels.map(agyFamily))]
  const family = agyFamily(model)
  const variants = agyModels.filter(id => agyFamily(id) === family)
  const efforts = AGY_EFFORTS.filter(level => variants.some(id => agyEffort(id) === level))
  function changeFamily(key: string) {
    const choices = agyModels.filter(id => agyFamily(id) === key)
    const currentEffort = agyEffort(model)
    const preference = AGY_EFFORTS.slice(0, AGY_EFFORTS.findIndex(level => level === currentEffort) + 1).reverse()
    const next = preference.map(level => choices.find(id => agyEffort(id) === level)).find(Boolean) ?? choices[0]
    if (next) chooseModel(next)
  }

  function workspaceActions() {
    return <div className="bb-hw-shortcuts">
      {WORKSPACE_ACTIONS.map(({ label, icon: Icon, mode: target, text }) =>
        <button key={label} type="button" className="bb-hw-shortcut" disabled={busy} onClick={() => {
          setAgentMode(target)
          updateInput(text, target)
          inputRef.current?.focus()
        }}><Icon aria-hidden="true" size={16} />{label}</button>)}
    </div>
  }

  return (
      <section className="bb-hw-body" hidden={obscured} data-mode={mode} aria-label={assistant + ' workbench'}>
        {cloudWorkspace && <p className="bb-hw-scope">This cloud model receives the conversation, project context and requested tool results. Harkness handles workspace tools and approvals.</p>}
        <header className="bb-drawer-header">
          {!isAgy && workspace && <div className="bb-hw-workspace" title={workspace}><FolderGit2 size={12} />{workspace}</div>}
          {!cloudModel && <div className="bb-drawer-modes" role="group" aria-label="Harkness views">
            {(['chat', 'terminal', 'cli'] as const).map(target => {
              const Icon = VIEW_ICONS[target]
              return <button key={target} type="button" className="bb-hw-tab" aria-pressed={mode === target} onClick={() => {
                setMode(target)
                followFeed.current = true
                resetComposerNavigation()
              }}><Icon aria-hidden="true" size={16} /><span>{MODE_LABELS[target]}</span></button>
            })}
          </div>}
          {mode === 'chat' && studioOnline && (
            <div className="bb-drawer-session">
              <History aria-hidden="true" size={15} />
              <select aria-label="Conversation" value={activeSessionId} disabled={busy} onChange={event => void changeSession(event.target.value)}>
                <option value="" disabled>Choose a conversation</option>
                {sessions.map(session => <option key={session.session_id} value={session.session_id}>{session.title}{session.running ? ' · Running' : ''}</option>)}
              </select>
              <button type="button" className="bb-hw-icon" title="New session" aria-label="New session" disabled={busy} onClick={() => void changeSession('')}><Plus size={17} /></button>
              {activeSessionId && <button type="button" className="bb-hw-icon" title="Refresh conversation" aria-label="Refresh conversation" disabled={busyMode !== null || loadingServices}
                onClick={() => void studioAction('refresh')}><RefreshCw size={15} /></button>}
              {activeSessionId && <>
                {!isAgy && <button type="button" className="bb-hw-icon" aria-label="Compact context" title="Compact context"
                  disabled={busy || Boolean(pendingApprovals.length)} onClick={() => void studioAction('compact')}><ClipboardList size={15} /></button>}
                <button type="button" className="bb-hw-icon" aria-label="Retry last turn" title="Retry last turn"
                  disabled={busy || !model || Boolean(pendingApprovals.length) || !messages.some(m => m.role === 'user')}
                  onClick={() => void studioAction('retry')}><RotateCcw size={15} /></button>
              </>}
            </div>
          )}
        </header>

        {mode === 'terminal' ? <HarknessTerminal theme={hdTheme} available={terminalAvailable} /> : <div className="bb-chat-feed" ref={feedRef}
          onScroll={event => { const el = event.currentTarget; followFeed.current = el.scrollHeight - el.scrollTop - el.clientHeight < 60 }}
          role="log" aria-label={MODE_LABELS[mode]} aria-live="polite" aria-busy={busyMode === mode || Boolean(showRun)}>
          {messages.length === 0 && !showRun && (
            <div className="bb-drawer-empty">
              <span className="bb-hw-view-icon" aria-hidden="true"><EmptyIcon size={26} strokeWidth={1.5} /></span>
              <h3>{mode === 'chat' ? isAgy ? 'Ask Antigravity' : 'Start a work session' : 'Run a Harkness command'}</h3>
              <p>{mode === 'chat' ? isAgy ? 'Send a question or plan to Antigravity CLI. This conversation is sent with your message.' : 'Ask about the workspace or continue a saved conversation.'
                : 'Choose a command or enter one below.'}</p>
              {showActions && workspaceActions()}
              {mode === 'chat' && !isAgy && <button type="button" className="bb-hw-text-button" onClick={() => { updateInput('/'); inputRef.current?.focus() }}>
                <Command size={15} aria-hidden="true" />Browse commands</button>}
              {mode === 'cli' && <div className="bb-hw-shortcuts">
                {CLI_PRESETS.map(item => <button key={item.cmd} type="button" className="bb-hw-shortcut bb-mono" disabled={busy} onClick={() => void dispatch(item.cmd, 'cli')}>{item.label}</button>)}
              </div>}
            </div>
          )}
          {messages.length > 0 && showActions && <details className="bb-hw-tools">
            <summary>Workspace actions</summary>{workspaceActions()}
          </details>}
          {messages.map((m, idx) => (
            <div key={idx} className={`bb-msg ${m.role}`}>
              <div className="bb-msg-meta">{m.meta}</div>
              {m.reasoning && (
                <details style={{ marginBottom: 6, fontSize: 11.5, color: 'var(--hd-muted)' }}>
                  <summary style={{ cursor: 'pointer' }}>Thinking trace</summary>
                  <div style={{ marginTop: 4, whiteSpace: 'pre-wrap' }}>{m.reasoning}</div>
                </details>
              )}
              {m.tool_calls && m.tool_calls.length > 0 && (
                <div style={{ display: 'grid', gap: 4, marginBottom: 6 }}>
                  {m.tool_calls.map((tc, ti) => (
                    <details key={tc.id || ti} style={{ border: '1px solid var(--hd-border)', borderRadius: 7, padding: '4px 8px', fontSize: 11 }}>
                      <summary style={{ cursor: 'pointer', fontFamily: 'ui-monospace, monospace' }}>
                        {tc.status === 'ok' ? '✓' : '✗'} {tc.name} {tc.duration_ms != null ? `(${tc.duration_ms}ms)` : ''}
                      </summary>
                      {tc.output && (
                        <pre style={{ margin: '6px 0 0', overflowX: 'auto', fontSize: 11, whiteSpace: 'pre-wrap' }}>{tc.output}</pre>
                      )}
                    </details>
                  ))}
                </div>
              )}
              {m.role === 'assistant' ? <MarkdownRenderer text={m.text} /> : <div>{m.text}</div>}
            </div>
          ))}
          {mode === 'chat' && studioOnline && activity.length > 0 && (
            <details className="bb-hw-tools" open={Boolean(activeRun) || undefined}>
              <summary>Run activity <span>{activity.length}</span></summary>
              <ol className="bb-hw-activity">
                {activity.map(event => <li key={event.seq}>
                  <strong>{event.type === 'tool.call' ? 'Requested' : event.type === 'tool.result' ? event.ok ? 'Completed' : 'Failed' : 'Approval'}{event.tool ? ` · ${event.tool}` : ''}</strong>
                  {(event.output || event.error) && <pre>{event.error || event.output}</pre>}
                </li>)}
              </ol>
            </details>
          )}
          {showRun && activeRun && (
            <div className="bb-hw-run">
              <div className="bb-hw-toolbar"><strong className="bb-hw-run-title"><span className="bb-hw-dot" />Running in {isAgy ? assistant : 'Studio'}</strong></div>
              <p>{activeRun.prompt}</p>
              {liveReply && <MarkdownRenderer text={liveReply} />}
            </div>
          )}
          {mode === 'chat' && studioOnline && pendingApprovals.map(approval => (
            <section className="bb-hw-approval" key={approval.approval_id} aria-label="Harkness approval request">
              <strong>Approve workspace action</strong>
              <pre>{approval.summary || approval.tool_name}</pre>
              {approval.preview_diffs?.map(diff => <details key={diff.path}><summary>{diff.path}</summary><pre>{(diff.diff_lines ?? []).join('\n')}</pre></details>)}
              <div className="bb-hw-toolbar">
                <button type="button" className="bb-send-btn primary" disabled={busyMode !== null || loadingServices || !workbenchReady || approval.resolving}
                  onClick={() => void studioAction('approve', approval.approval_id)}><Check size={14} />Approve</button>
                <button type="button" className="bb-drawer-close" disabled={busyMode !== null || loadingServices || !workbenchReady || approval.resolving}
                  onClick={() => void studioAction('reject', approval.approval_id)}><X size={14} />Reject</button>
              </div>
            </section>
          ))}
        </div>}

        {mode !== 'terminal' && <div className="bb-drawer-composer">
          {mode === 'chat' && studioError && <div className="bb-hw-notice" role="status"><span>{studioError}</span>
            <button type="button" className="bb-hw-icon" title="Refresh services" aria-label="Refresh services" disabled={busyMode !== null || loadingServices} onClick={() => setServiceRevision(r => r + 1)}><RefreshCw size={15} /></button>
          </div>}
          {slashMatches.length > 0 && (
            <div className="bb-slash-menu" id={slashId} role="listbox" aria-label="Harkness slash commands">
              {slashMatches.map((item, index) => (
                <button
                  key={item.cmd}
                  id={`${slashId}-${index}`}
                  type="button"
                  role="option"
                  tabIndex={-1}
                  aria-selected={index === selectedSlash}
                  className="bb-slash-item"
                  onMouseDown={event => event.preventDefault()}
                  onClick={() => chooseSlash(index)}
                >
                  <strong style={{ fontFamily: 'ui-monospace, monospace' }}>{item.cmd.trim()}</strong>
                  <span style={{ color: 'var(--hd-muted)' }}>{item.desc}</span>
                </button>
              ))}
            </div>
          )}

          {mode === 'chat' && studioOnline && workbenchReady && activeProject && <p className="bb-hw-context" title={activeProject}>
            <FolderGit2 size={12} aria-hidden="true" />{researchWorkspace ? `Campaign · ${activeProject}` : 'Research files are outside this Studio workspace.'}
          </p>}
          <form
            onSubmit={(e) => {
              e.preventDefault()
              inputRef.current?.focus()
              void dispatch()
            }}
          >
            <textarea
              ref={inputRef}
              className={`bb-input ${mode === 'cli' ? 'bb-mono' : ''}`}
              placeholder={
                mode === 'chat'
                  ? isAgy ? 'Ask Antigravity…' : 'Give Harkness a task…'
                  : 'Enter a command…'
              }
              aria-label={mode === 'cli' ? 'Harkness command' : assistant + ' message'}
              aria-autocomplete={isAgy ? undefined : 'list'}
              aria-controls={slashMatches.length ? slashId : undefined}
              aria-activedescendant={selectedSlash >= 0 && slashMatches.length ? `${slashId}-${selectedSlash}` : undefined}
              autoComplete="off"
              rows={1}
              maxLength={4000}
              value={input}
              onKeyDown={onComposerKey}
              onChange={(e) => updateInput(e.target.value)}
            />
            <div className="bb-hw-composer-bar">
              {mode === 'chat' && <div className="bb-hw-controls">
                <label className="bb-hw-model">Model
                  <select title={model ? modelName(model) : undefined} value={cloudModel ? family : model} disabled={busy || !model}
                    onChange={event => cloudModel ? changeFamily(event.target.value) : chooseModel(event.target.value)}>
                    {!model && <option value="">{loadingServices ? 'Loading…' : 'Unavailable'}</option>}
                    {cloudModel ? families.map(id => <option key={id} value={id}>{familyLabel(id)}</option>)
                      : modelGroups.map(group => <optgroup key={group.label} label={group.label}>
                        {group.models.map(id => <option key={id} value={id}>{modelName(id)}</option>)}
                      </optgroup>)}
                  </select>
                </label>
                {(cloudModel ? efforts.length > 0 : Boolean(localEffort)) && <label>Effort
                  <select value={cloudModel ? agyEffort(model) : effort} disabled={busy || !model} onChange={event => {
                    const value = event.target.value
                    if (!cloudModel) {
                      const next = { ...effortChoices, [model]: value }
                      setEffortChoices(next)
                      try { window.localStorage.setItem('research-bench.harkness.model-efforts', JSON.stringify(next)) } catch { /* Optional preference. */ }
                    } else {
                      const id = variants.find(candidate => agyEffort(candidate) === value)
                      if (id) chooseModel(id)
                    }
                  }}>
                    {(cloudModel ? efforts : localEffort?.levels ?? []).map(id => <option key={id} value={id}>{EFFORT_NAMES[id]}</option>)}
                  </select>
                </label>}
                <label>Mode
                  <select value={agentMode} disabled={busy} onChange={event => {
                    setAgentMode(event.target.value as AgentMode)
                    resetComposerNavigation()
                  }}>
                    {Object.entries(CHAT_MODES).filter(([id]) => !isAgy || id === 'ask' || id === 'plan').map(([id, label]) =>
                      <option key={id} value={id} disabled={!workbenchReady && !['ask', 'plan'].includes(id)}>{label}</option>)}
                  </select>
                </label>
              </div>}
              {showRun ? <button type="button" className="bb-send-btn primary bb-hw-send" aria-label="Stop run" title="Stop run" disabled={busyMode !== null}
                onClick={() => void studioAction('cancel')}><Square size={15} fill="currentColor" /></button>
                : <button type="submit" className="bb-send-btn primary bb-hw-send" aria-label={mode === 'cli' ? 'Run command' : 'Send message'}
                  title={mode === 'cli' ? 'Run command' : 'Send message'} disabled={composerDisabled || !input.trim()}><ArrowUp size={19} /></button>}
            </div>
          </form>
        </div>}

        <footer className="bb-drawer-footer">
          <span className="bb-hw-receipt" aria-live="polite">{busyMode ? `Working in ${MODE_LABELS[busyMode]}…`
            : showRun ? telemetry.chat === 'Cancellation requested' ? telemetry.chat : 'Run in progress'
            : telemetry[feedKey] || ''}</span>
          {isAgy ? <span className="bb-hw-health" data-online={studioOnline}><i />{studioOnline === null ? 'Checking CLI…' : studioOnline ? 'Antigravity CLI available' : 'Antigravity CLI unavailable'}</span> : <span className="bb-hw-services">
            <span className="bb-hw-health" data-online={studioOnline}><i aria-hidden="true" />
              {canOpenStudio && studioOnline && studioUrl ? <a href={studioUrl} target="_blank" rel="noreferrer" aria-label="Open Studio" title="Open Studio">Studio <ExternalLink size={11} /></a> : `Studio ${studioOnline === null ? 'checking' : studioOnline ? 'online' : 'offline'}`}
            </span>
            <span className="bb-hw-health" data-online={omlxOnline}><i aria-hidden="true" />MLX {omlxOnline === null ? 'unknown' : omlxOnline ? 'online' : 'offline'}</span>
            {canOpenStudio && nativeTuiAvailable && <button type="button" className="bb-hw-icon" title="Open in macOS Terminal" aria-label="Open in macOS Terminal" disabled={terminalBusy}
              onClick={() => void openTextual()}><TerminalIcon size={15} /></button>}
          </span>}
          {terminalNotice && <span className="bb-hw-note" role="status">{terminalNotice}</span>}
        </footer>
      </section>
  )
}
