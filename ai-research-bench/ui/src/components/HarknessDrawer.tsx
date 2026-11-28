import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn } from '@kirocrew/app-sdk/ui'
import { useRef, useState } from 'react'
import { API, type Json } from '../api'

interface Props {
  open: boolean
  activeProject?: string
  onClose: () => void
}

const CLI_PRESETS = [
  { label: 'doctor', cmd: 'doctor' },
  { label: 'mlx list', cmd: 'mlx list' },
  { label: 'mlx memory', cmd: 'mlx memory' },
  { label: 'mlx slots', cmd: 'mlx slots' },
  { label: 'briefs', cmd: 'briefs' },
  { label: 'sync-check', cmd: 'sync-check' },
]

export default function HarknessDrawer({ open, activeProject, onClose }: Props) {
  const api = useAppApi()
  const [mode, setMode] = useState<'cli' | 'notebook'>('cli')
  const [command, setCommand] = useState('doctor')
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const inFlightRef = useRef(false)
  const [output, setOutput] = useState<string>('Ready. Run a Harkness CLI command (e.g. doctor, mlx memory, -p "...") or ask the grounded AI Research Notebook.')
  const [citations, setCitations] = useState<string[]>([])

  if (!open) return null

  async function runCli(cmdOverride?: string) {
    const cmd = (cmdOverride ?? command).trim()
    if (!cmd || inFlightRef.current) return
    inFlightRef.current = true
    setBusy(true)
    setCitations([])
    try {
      const res = await api.post<Json>(`${API}/fusion/harkness/command`, {
        command: cmd,
        experiment_id: activeProject,
      })
      const header = `$ harkness ${cmd} (exit ${res.returncode ?? 0})\n`
      setOutput(header + (res.output || res.error || '(no output)'))
    } catch (err) {
      setOutput(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      inFlightRef.current = false
      setBusy(false)
    }
  }

  async function askNotebook() {
    const q = question.trim()
    if (!q || inFlightRef.current) return
    inFlightRef.current = true
    setBusy(true)
    setCitations([])
    try {
      const res = await api.post<Json>(`${API}/fusion/pipeline/notebook/ask`, {
        question: q,
        experiment_id: activeProject,
      })
      setOutput(res.answer || res.error || 'No response from grounded notebook.')
      setCitations(Array.isArray(res.citations) ? res.citations : [])
    } catch (err) {
      setCitations([])
      setOutput(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      inFlightRef.current = false
      setBusy(false)
    }
  }

  return (
    <aside className="bb-cli-drawer" aria-label="Harkness CLI & NotebookLM Panel">
      <div className="bb-between">
        <div className="bb-row">
          <strong>Harkness Side Panel</strong>
          <Badge variant="ok">{mode === 'cli' ? 'CLI' : 'NotebookLM'}</Badge>
        </div>
        <div className="bb-row">
          <button
            type="button"
            className={`bb-chip ${mode === 'cli' ? 'active' : ''}`}
            onClick={() => setMode('cli')}
          >
            Harkness CLI
          </button>
          <button
            type="button"
            className={`bb-chip ${mode === 'notebook' ? 'active' : ''}`}
            onClick={() => setMode('notebook')}
          >
            Ask Notebook
          </button>
          <Btn onClick={onClose}>Close</Btn>
        </div>
      </div>

      {mode === 'cli' ? (
        <div className="bb-chip-rail">
          {CLI_PRESETS.map((p) => (
            <button
              key={p.cmd}
              type="button"
              className="bb-chip"
              disabled={busy}
              onClick={() => {
                setCommand(p.cmd)
                void runCli(p.cmd)
              }}
            >
              {p.label}
            </button>
          ))}
        </div>
      ) : (
        <div style={{ fontSize: 12, opacity: 0.85 }}>
          Grounded Q&amp;A over <strong>AI Research (Gemini Hub)</strong> + local Vault &amp; receipts.
        </div>
      )}

      <div className="bb-cli-output">
        {output}
        {citations.length > 0 && (
          <div style={{ marginTop: 10, paddingTop: 8, borderTop: '1px solid rgba(255,255,255,0.12)' }}>
            <strong>Grounded Sources:</strong>
            <ul style={{ margin: '4px 0 0', paddingLeft: 16 }}>
              {citations.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {mode === 'cli' ? (
        <form
          className="bb-row"
          onSubmit={(e) => {
            e.preventDefault()
            void runCli()
          }}
        >
          <input
            className="bb-input bb-mono"
            style={{ background: '#161a15', color: '#f4f4e9' }}
            placeholder='doctor | mlx memory | -p "summarize status"'
            value={command}
            onChange={(e) => setCommand(e.target.value)}
          />
          <button type="submit" className="bb-chip active" disabled={busy || !command.trim()}>
            {busy ? 'Running…' : 'Run'}
          </button>
        </form>
      ) : (
        <form
          className="bb-row"
          onSubmit={(e) => {
            e.preventDefault()
            void askNotebook()
          }}
        >
          <input
            className="bb-input"
            style={{ background: '#161a15', color: '#f4f4e9' }}
            placeholder="Ask grounded AI Research Notebook…"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button type="submit" className="bb-chip active" disabled={busy || !question.trim()}>
            {busy ? 'Asking…' : 'Ask'}
          </button>
        </form>
      )}
    </aside>
  )
}
