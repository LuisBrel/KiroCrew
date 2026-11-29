import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useRef, useState } from 'react'
import { API, type Json } from '../api'

interface Props {
  open: boolean
  activeProject?: string
  onClose: () => void
}

type DrawerMode = 'chat' | 'cli' | 'notebook'

interface FeedMessage {
  role: 'user' | 'assistant'
  meta: string
  text: string
  citations?: string[]
}

const CLI_PRESETS = [
  { label: 'doctor', cmd: 'doctor' },
  { label: 'mlx list', cmd: 'mlx list' },
  { label: 'mlx memory', cmd: 'mlx memory' },
  { label: 'mlx slots', cmd: 'mlx slots' },
  { label: 'briefs', cmd: 'briefs' },
  { label: 'sync-check', cmd: 'sync-check' },
]

const CHAT_STARTERS = [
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
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const inFlightRef = useRef(false)
  const feedEndRef = useRef<HTMLDivElement | null>(null)
  const [messages, setMessages] = useState<FeedMessage[]>([
    {
      role: 'assistant',
      meta: 'Harkness · Nocturne',
      text: 'Connected via server-side host auth (no token prompt needed). Chat in natural language, run CLI diagnostics, or ask your grounded AI Research Notebook.',
    },
  ])

  useEffect(() => {
    if (!open) return
    void apiRef.current
      .get<Json>(`${API}/fusion/harkness/studio_state`)
      .then((res) => setStudioOnline(Boolean(res?.studio_online)))
      .catch(() => setStudioOnline(false))
  }, [open])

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

  if (!open) return null

  async function dispatch(textOverride?: string, forcedMode?: DrawerMode) {
    const activeMode = forcedMode ?? mode
    const raw = (textOverride ?? input).trim()
    if (!raw || inFlightRef.current) return
    inFlightRef.current = true
    setBusy(true)
    if (!textOverride) setInput('')

    setMessages((prev) => [...prev, { role: 'user', meta: activeMode.toUpperCase(), text: raw }])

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
          command: activeMode === 'cli' ? raw : '',
          prompt: activeMode === 'chat' ? raw : '',
          experiment_id: activeProject,
        })
        const tag = res.routed_as === 'cli' ? `CLI · exit ${res.returncode ?? 0}` : `Harkness · exit ${res.returncode ?? 0}`
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            meta: tag,
            text: res.output || res.error || '(no output)',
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

  return (
    <>
      <div className="bb-drawer-backdrop" onClick={onClose} aria-hidden="true" />
      <aside className="bb-cli-drawer" data-hd-theme={hdTheme} aria-label="Harkness Nocturne & CLI Drawer">
        <div className="bb-between">
          <div>
            <strong className="bb-serif" style={{ fontSize: 16 }}>
              ✦ Harkness {studioOnline ? '· Online' : ''}
            </strong>
            <div className="bb-muted">{activeProject ? `Campaign: ${activeProject}` : 'Monorepo workspace'}</div>
          </div>
          <div className="bb-row">
            {(['chat', 'cli', 'notebook'] as const).map((m) => (
              <button
                key={m}
                type="button"
                className="bb-chip"
                onClick={() => setMode(m)}
                aria-pressed={mode === m}
                style={
                  mode === m
                    ? { background: 'var(--hd-accent)', color: 'var(--hd-accent-ink)', borderColor: 'var(--hd-accent)' }
                    : undefined
                }
              >
                {m === 'chat' ? 'Chat' : m === 'cli' ? 'CLI' : 'Notebook'}
              </button>
            ))}
            <button
              type="button"
              className="bb-drawer-close"
              onClick={() => setHdTheme((t) => (t === 'nocturne' ? 'grimoire' : 'nocturne'))}
              title="Toggle Nocturne / Grimoire theme"
            >
              {hdTheme === 'nocturne' ? 'Grimoire' : 'Nocturne'}
            </button>
            <button type="button" className="bb-drawer-close" onClick={onClose}>
              Close
            </button>
          </div>
        </div>

        {mode === 'cli' ? (
          <div className="bb-preset-rail">
            {CLI_PRESETS.map((p) => (
              <button
                key={p.cmd}
                type="button"
                className="bb-chip"
                disabled={busy}
                onClick={() => void dispatch(p.cmd, 'cli')}
              >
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
          <div className="bb-muted">
            Grounded Q&amp;A over <strong>AI Research (Gemini Hub)</strong> &amp; local verified receipts.
          </div>
        )}

        <div className="bb-chat-feed" role="log" aria-live="polite">
          {messages.map((m, idx) => (
            <div key={idx} className={`bb-msg ${m.role}`}>
              <div className="bb-msg-meta">{m.meta}</div>
              <div>{m.text}</div>
              {m.citations && m.citations.length > 0 && (
                <div style={{ marginTop: 8, paddingTop: 6, borderTop: '1px solid var(--hd-border)', fontSize: 11.5 }}>
                  <strong>Sources:</strong> {m.citations.join(' · ')}
                </div>
              )}
            </div>
          ))}
          <div ref={feedEndRef} />
        </div>

        <form
          className="bb-row"
          onSubmit={(e) => {
            e.preventDefault()
            void dispatch()
          }}
        >
          <input
            className={`bb-input ${mode === 'cli' ? 'bb-mono' : ''}`}
            placeholder={
              mode === 'chat'
                ? 'Chat with Harkness…'
                : mode === 'cli'
                  ? 'doctor | mlx memory | or ask anything…'
                  : 'Ask grounded AI Research Notebook…'
            }
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="bb-send-btn primary" disabled={busy || !input.trim()}>
            {busy ? 'Sending…' : mode === 'cli' ? 'Run' : 'Send'}
          </button>
        </form>
      </aside>
    </>
  )
}
