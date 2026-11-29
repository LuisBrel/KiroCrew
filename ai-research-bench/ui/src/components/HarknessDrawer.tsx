import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { API, type Json } from '../api'
import MarkdownRenderer from './MarkdownRenderer'

interface Props {
  open: boolean
  activeProject?: string
  onClose: () => void
}

type DrawerMode = 'chat' | 'cli' | 'notebook'
type EffortLevel = 'low' | 'medium' | 'high'
type AgentMode = 'ask' | 'plan' | 'act' | 'auto'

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
  citations?: string[]
}

const SLASH_COMMANDS = [
  { cmd: '/help', desc: 'Show all Harkness slash commands', autoRun: true },
  { cmd: '/doctor', desc: 'Host RAM, SSD, model & endpoint diagnostics', autoRun: true },
  { cmd: '/mlx list', desc: 'List local MLX models', autoRun: true },
  { cmd: '/mlx memory', desc: 'Show 128 GB unified memory breakdown', autoRun: true },
  { cmd: '/mlx slots', desc: 'Inspect active MLX KV cache slots', autoRun: true },
  { cmd: '/briefs', desc: 'Regenerate research briefs from receipts', autoRun: true },
  { cmd: '/sync-check', desc: 'Dry-run Google Drive & NotebookLM sync', autoRun: true },
  { cmd: '/plan ', desc: 'Read-only architectural plan prompt', autoRun: false },
  { cmd: '/act ', desc: 'Actionable implementation steps prompt', autoRun: false },
  { cmd: '/ask ', desc: 'Direct natural-language query', autoRun: false },
]

const CLI_PRESETS = [
  { label: '/doctor', cmd: '/doctor' },
  { label: '/mlx memory', cmd: '/mlx memory' },
  { label: '/mlx list', cmd: '/mlx list' },
  { label: '/briefs', cmd: '/briefs' },
  { label: '/sync-check', cmd: '/sync-check' },
]

const CHAT_STARTERS = [
  '/help',
  'Summarize active campaign & latest receipts',
  'What are our open research blockers?',
]

export default function HarknessDrawer({ open, activeProject, onClose }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [mode, setMode] = useState<DrawerMode>('chat')
  const [hdTheme, setHdTheme] = useState<'nocturne' | 'grimoire'>('nocturne')
  const [studioOnline, setStudioOnline] = useState<boolean | null>(null)
  const [omlxOnline, setOmlxOnline] = useState<boolean | null>(null)
  const [models, setModels] = useState<string[]>([])
  const [model, setModel] = useState<string>('')
  const [effort, setEffort] = useState<EffortLevel>('medium')
  const [agentMode, setAgentMode] = useState<AgentMode>('ask')
  const [sessions, setSessions] = useState<Json[]>([])
  const [activeSessionId, setActiveSessionId] = useState<string>('')
  const [lastTelemetry, setLastTelemetry] = useState<string>('Ready')
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const inFlightRef = useRef(false)
  const feedEndRef = useRef<HTMLDivElement | null>(null)
  const [messages, setMessages] = useState<FeedMessage[]>([
    {
      role: 'assistant',
      meta: 'Harkness · TUI/Studio Parity',
      text: 'Connected via host auth (no token prompt). Select **Model**, **Effort**, and **Mode** above, type `/` for **slash commands**, or query your grounded **Notebook**.',
    },
  ])

  useEffect(() => {
    if (!open) return
    void apiRef.current
      .get<Json>(`${API}/fusion/harkness/sessions`)
      .then((res) => {
        setStudioOnline(Boolean(res?.studio_online))
        setOmlxOnline(Boolean(res?.omlx_online))
        if (Array.isArray(res?.models) && res.models.length > 0) {
          setModels(res.models)
          if (!model) setModel(String(res.default_model || res.models[0]))
        }
        setSessions(Array.isArray(res?.sessions) ? res.sessions : [])
        if (res?.active_session_id && !activeSessionId) setActiveSessionId(String(res.active_session_id))
      })
      .catch(() => setStudioOnline(false))
  }, [open, activeSessionId, model])

  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, open])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  const slashMatches = useMemo(() => {
    const trimmed = input.trimStart()
    if (!trimmed.startsWith('/')) return []
    const q = trimmed.toLowerCase()
    return SLASH_COMMANDS.filter((c) => c.cmd.toLowerCase().startsWith(q) || q === '/')
  }, [input])

  if (!open) return null

  async function newSession() {
    try {
      const res = await api.post<Json>(`${API}/fusion/harkness/sessions`, {})
      const sid = res?.session?.id
      if (sid) {
        setActiveSessionId(String(sid))
        setSessions((prev) => [res.session, ...prev])
        setMessages([{ role: 'assistant', meta: `Session ${String(sid).slice(0, 8)}`, text: 'Started a fresh Harkness session.' }])
      }
    } catch {
      // ignore if studio offline
    }
  }

  async function dispatch(textOverride?: string, forcedMode?: DrawerMode) {
    const activeMode = forcedMode ?? mode
    const raw = (textOverride ?? input).trim()
    if (!raw || inFlightRef.current) return
    inFlightRef.current = true
    setBusy(true)
    if (!textOverride) setInput('')

    setMessages((prev) => [...prev, { role: 'user', meta: `${activeMode.toUpperCase()} · ${agentMode}/${effort}`, text: raw }])

    try {
      if (activeMode === 'notebook') {
        const res = await api.post<Json>(`${API}/fusion/pipeline/notebook/ask`, {
          question: raw,
          experiment_id: activeProject,
        })
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            meta: `NotebookLM · ${res.mode || 'grounded'}`,
            text: res.answer || res.error || 'No response from grounded notebook.',
            citations: Array.isArray(res.citations) ? res.citations : [],
          },
        ])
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
        setLastTelemetry([res.model || model || 'local', res.effort || effort, res.agent_mode || agentMode, tok, dur].filter(Boolean).join(' · '))
        const tag =
          res.routed_as === 'slash_help'
            ? 'Harkness · Slash Help'
            : res.routed_as === 'omlx_chat'
              ? `Harkness · ${res.model || model} (${res.effort || effort})`
              : `CLI · exit ${res.returncode ?? 0}${dur ? ` · ${dur}` : ''}`
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            meta: tag,
            text: res.output || res.error || '(no output)',
            reasoning: res.reasoning || null,
            tool_calls: Array.isArray(res.tool_calls) ? res.tool_calls : undefined,
          },
        ])
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          meta: 'Error',
          text: err instanceof Error ? err.message : String(err),
        },
      ])
    } finally {
      inFlightRef.current = false
      setBusy(false)
    }
  }

  const selectStyle = {
    padding: '4px 6px',
    borderRadius: 6,
    border: '1px solid var(--hd-border)',
    background: 'var(--hd-card)',
    color: 'var(--hd-text)',
    fontSize: 11,
    minWidth: 0,
    maxWidth: '100%',
  } as const

  const drawerNode = (
    <>
      <div className="bb-drawer-backdrop" onClick={onClose} aria-hidden="true" />
      <aside className="bb-cli-drawer" data-hd-theme={hdTheme} aria-label="Harkness TUI & Studio Drawer">
        <div style={{ display: 'grid', gap: 6 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <div style={{ minWidth: 0 }}>
              <strong style={{ fontFamily: 'Georgia, serif', fontSize: 15 }}>
                ✦ Harkness {studioOnline ? '· Studio' : ''} {omlxOnline ? '· MLX' : ''}
              </strong>
              <div style={{ fontSize: 11, color: 'var(--hd-muted)' }}>
                {activeProject ? `Campaign: ${activeProject}` : 'Workspace'} · {sessions.length} sessions
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexShrink: 0 }}>
              <button type="button" className="bb-drawer-close" onClick={() => void newSession()}>
                + New
              </button>
              <button
                type="button"
                className="bb-drawer-close"
                onClick={() => setHdTheme((t) => (t === 'nocturne' ? 'grimoire' : 'nocturne'))}
              >
                {hdTheme === 'nocturne' ? 'Grimoire' : 'Nocturne'}
              </button>
              <button type="button" className="bb-drawer-close" onClick={onClose}>
                Close
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.4fr) auto auto', gap: 6 }}>
            <select aria-label="Model" style={selectStyle} value={model} onChange={(e) => setModel(e.target.value)}>
              {models.length === 0 ? <option value="">auto-select</option> : models.map((m) => <option key={m} value={m}>{m}</option>)}
            </select>
            <select aria-label="Effort" style={selectStyle} value={effort} onChange={(e) => setEffort(e.target.value as EffortLevel)}>
              <option value="low">Effort: Low</option>
              <option value="medium">Effort: Med</option>
              <option value="high">Effort: High</option>
            </select>
            <select aria-label="Agent Mode" style={selectStyle} value={agentMode} onChange={(e) => setAgentMode(e.target.value as AgentMode)}>
              <option value="ask">ask</option>
              <option value="plan">plan</option>
              <option value="act">act</option>
              <option value="auto">auto</option>
            </select>
          </div>

          <div style={{ display: 'flex', gap: 6 }}>
            {(['chat', 'cli', 'notebook'] as const).map((m) => (
              <button
                key={m}
                type="button"
                className="bb-chip"
                onClick={() => setMode(m)}
                aria-pressed={mode === m}
                style={{
                  flex: 1,
                  textAlign: 'center',
                  ...(mode === m
                    ? { background: 'var(--hd-accent)', color: 'var(--hd-accent-ink)', borderColor: 'var(--hd-accent)' }
                    : {}),
                }}
              >
                {m === 'chat' ? 'Chat' : m === 'cli' ? 'CLI' : 'Notebook'}
              </button>
            ))}
          </div>
        </div>

        {mode === 'cli' ? (
          <div className="bb-preset-rail">
            {CLI_PRESETS.map((p) => (
              <button key={p.cmd} type="button" className="bb-chip" disabled={busy} onClick={() => void dispatch(p.cmd, 'cli')}>
                {p.label}
              </button>
            ))}
          </div>
        ) : mode === 'chat' ? (
          <div className="bb-preset-rail">
            {CHAT_STARTERS.map((s) => (
              <button key={s} type="button" className="bb-chip" disabled={busy} onClick={() => void dispatch(s, 'chat')}>
                {s}
              </button>
            ))}
          </div>
        ) : (
          <div style={{ fontSize: 12, color: 'var(--hd-muted)' }}>
            Grounded Q&amp;A over <strong>AI Research (Gemini Hub)</strong> &amp; local verified receipts.
          </div>
        )}

        <div className="bb-chat-feed" role="log" aria-live="polite">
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
              {m.citations && m.citations.length > 0 && (
                <div style={{ marginTop: 8, paddingTop: 6, borderTop: '1px solid var(--hd-border)', fontSize: 11.5 }}>
                  <strong>Sources:</strong> {m.citations.join(' · ')}
                </div>
              )}
            </div>
          ))}
          <div ref={feedEndRef} />
        </div>

        <div style={{ display: 'grid', gap: 6 }}>
          {slashMatches.length > 0 && (
            <div className="bb-slash-menu" role="listbox" aria-label="Harkness Slash Commands">
              {slashMatches.map((item) => (
                <button
                  key={item.cmd}
                  type="button"
                  className="bb-slash-item"
                  onClick={() => {
                    if (item.autoRun) {
                      setInput('')
                      void dispatch(item.cmd, 'cli')
                    } else {
                      setInput(item.cmd)
                    }
                  }}
                >
                  <strong style={{ fontFamily: 'ui-monospace, monospace' }}>{item.cmd.trim()}</strong>
                  <span style={{ color: 'var(--hd-muted)' }}>{item.desc}</span>
                </button>
              ))}
            </div>
          )}

          <form
            style={{ display: 'flex', gap: 8, alignItems: 'center' }}
            onSubmit={(e) => {
              e.preventDefault()
              void dispatch()
            }}
          >
            <input
              className={`bb-input ${mode === 'cli' ? 'bb-mono' : ''}`}
              style={{ flex: 1, minWidth: 0, padding: '8px 10px', borderRadius: 8, border: '1px solid var(--hd-border)', background: 'var(--hd-card)', color: 'var(--hd-text)' }}
              placeholder={
                mode === 'chat'
                  ? 'Type / for slash commands, or chat naturally…'
                  : mode === 'cli'
                    ? '/doctor | /mlx memory | /briefs…'
                    : 'Ask grounded AI Research Notebook…'
              }
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button type="submit" className="bb-send-btn primary" disabled={busy || !input.trim()}>
              {busy ? 'Sending…' : mode === 'cli' ? 'Run' : 'Send'}
            </button>
          </form>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10.5, color: 'var(--hd-muted)', fontFamily: 'ui-monospace, monospace' }}>
          <span>{lastTelemetry}</span>
          <span>:8420 {studioOnline ? 'up' : 'down'} · :8199 {omlxOnline ? 'up' : 'down'}</span>
        </div>
      </aside>
    </>
  )

  return typeof document !== 'undefined' ? createPortal(drawerNode, document.body) : drawerNode
}
