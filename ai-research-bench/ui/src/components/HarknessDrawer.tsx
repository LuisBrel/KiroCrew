import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn } from '@kirocrew/app-sdk/ui'
import { useState } from 'react'
import { API, type Json } from '../api'

interface Props {
  open: boolean
  activeProject?: string
  onClose: () => void
}

const CLI_PRESETS = [
  { label: 'status', cmd: 'status' },
  { label: 'doctor', cmd: 'doctor' },
  { label: 'mlx status', cmd: 'mlx status' },
  { label: 'briefs', cmd: 'briefs' },
  { label: 'sync-check', cmd: 'sync-check' },
]

export default function HarknessDrawer({ open, activeProject, onClose }: Props) {
  const api = useAppApi()
  const [mode, setMode] = useState<'cli' | 'notebook'>('cli')
  const [command, setCommand] = useState('status')
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [output, setOutput] = useState<string>('Ready. Run a Harkness CLI command or ask the grounded AI Research Notebook.')
  const [citations, setCitations] = useState<string[]>([])

  if (!open) return null

  async function runCli(cmdOverride?: string) {
    const cmd = (cmdOverride ?? command).trim()
    if (!cmd) return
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
      setBusy(false)
    }
  }

  async function askNotebook() {
    const q = question.trim()
    if (!q) return
    setBusy(true)
    try {
      const res = await api.post<Json>(`${API}/fusion/pipeline/notebook/ask`, {
        question: q,
        experiment_id: activeProject,
      })
      setOutput(res.answer || res.error || 'No response from grounded notebook.')
      setCitations(Array.isArray(res.citations) ? res.citations : [])
    } catch (err) {
      setOutput(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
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
        <div style={{ fontSize: 12, opacity: 0.8 }}>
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
            placeholder="status | doctor | mlx status | run ..."
            value={command}
            onChange={(e) => setCommand(e.target.value)}
          />
          <Btn primary disabled={busy} onClick={() => void runCli()}>
            {busy ? 'Running…' : 'Run'}
          </Btn>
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
          <Btn primary disabled={busy} onClick={() => void askNotebook()}>
            {busy ? 'Asking…' : 'Ask'}
          </Btn>
        </form>
      )}
    </aside>
  )
}
