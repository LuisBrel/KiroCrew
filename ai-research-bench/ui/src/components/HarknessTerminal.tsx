import { useAppApi } from '@kirocrew/app-sdk'
import { FitAddon } from '@xterm/addon-fit'
import { Terminal } from '@xterm/xterm'
import xtermCss from '@xterm/xterm/css/xterm.css'
import { useEffect, useRef, useState } from 'react'
import { Keyboard, Play, Square, Terminal as TerminalIcon } from 'lucide-react'
import { API } from '../api'

const terminalRoute = `${API}/fusion/harkness/terminal`
const encoder = new TextEncoder()
const termThemes = {
  nocturne: { background: '#20251f', foreground: '#f4f4e9', cursor: '#a1b68f', selectionBackground: '#455446' },
  grimoire: { background: '#f7f6f2', foreground: '#242824', cursor: '#506344', selectionBackground: '#dce3d4' },
}

interface Exchange {
  open: boolean
  cursor: number
  output: string
  input_bytes_accepted: number
  history_trimmed: boolean
  exit_code: number | null
}

type Props = { theme: keyof typeof termThemes; available: boolean }

export default function HarknessTerminal({ theme, available }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const container = useRef<HTMLDivElement>(null)
  const controls = useRef<HTMLDivElement>(null)
  const terminal = useRef<Terminal | null>(null)
  const session = useRef('')
  const cursor = useRef(0)
  const input = useRef<string[]>([])
  const active = useRef(false)
  const timeout = useRef<number | undefined>(undefined)
  const [status, setStatus] = useState('')
  const [state, setState] = useState<'closed' | 'opening' | 'open' | 'closing'>('closed')

  function onData(text: string) {
    if (!session.current || input.current.length >= 48) return
    // Split at code-point boundaries to preserve multi-byte keyboard and paste input.
    let chunk = ''
    let size = 0
    for (const char of text) {
      const bytes = encoder.encode(char).length
      if (size + bytes > 4000) {
        input.current.push(chunk)
        chunk = ''
        size = 0
        if (input.current.length >= 48) break
      }
      chunk += char
      size += bytes
    }
    if (chunk) input.current.push(chunk)
  }

  useEffect(() => {
    if (!container.current) return
    active.current = true
    const term = new Terminal({
      allowProposedApi: false, cursorBlink: false, convertEol: false, disableStdin: true,
      fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace', fontSize: 12,
      scrollback: 1700, screenReaderMode: true, theme: termThemes[theme],
    })
    terminal.current = term
    const fit = new FitAddon()
    term.loadAddon(fit)
    term.open(container.current)
    const resize = new ResizeObserver(() => {
      if (!container.current?.clientWidth || !container.current.clientHeight) return
      const dims = fit.proposeDimensions()
      if (dims) term.resize(Math.max(24, Math.min(240, dims.cols)), Math.max(8, Math.min(100, dims.rows)))
    })
    resize.observe(container.current)
    term.attachCustomKeyEventHandler(event => {
      if (event.key !== 'Escape' || !event.shiftKey) return true
      event.preventDefault()
      if (event.type === 'keydown') controls.current?.querySelector('button')?.focus()
      return false
    })
    const data = term.onData(onData)
    const noClipboard = term.parser.registerOscHandler(52, () => true)
    return () => {
      active.current = false
      resize.disconnect()
      data.dispose()
      noClipboard.dispose()
      term.dispose()
      terminal.current = null
      const id = session.current
      session.current = ''
      input.current = []
      if (timeout.current !== undefined) window.clearTimeout(timeout.current)
      if (id) void apiRef.current.post(terminalRoute, { action: 'close', terminal_id: id }).catch(() => undefined)
    }
  }, [])

  useEffect(() => {
    if (terminal.current) terminal.current.options.theme = termThemes[theme]
  }, [theme])

  async function exchange(id: string) {
    if (!active.current || session.current !== id || !terminal.current) return
    const term = terminal.current
    const chunk = input.current.shift() || ''
    let delay = 230
    try {
      const next = await apiRef.current.post<Exchange>(terminalRoute, {
        action: 'exchange', terminal_id: id, cursor: cursor.current, input: chunk, cols: term.cols, rows: term.rows,
      })
      if (!active.current || session.current !== id) return
      if (next.history_trimmed) term.clear()
      if (next.output) term.write(Uint8Array.from(window.atob(next.output), character => character.charCodeAt(0)))
      cursor.current = next.cursor
      if (!next.open) {
        setStatus(next.exit_code === null ? 'Textual terminal closed.' : `Textual terminal exited with code ${next.exit_code}.`)
        term.options.disableStdin = true
        session.current = ''
        setState('closed')
        return
      }
      setStatus(chunk && next.input_bytes_accepted !== encoder.encode(chunk).length
        ? 'Part of the terminal input was not accepted. Check the screen before retrying.' : '')
    } catch (error) {
      if (!active.current || session.current !== id) return
      delay = 1400
      const message = error instanceof Error ? error.message : String(error)
      if (message.includes('closed')) {
        setStatus(message)
        term.options.disableStdin = true
        session.current = ''
        setState('closed')
        return
      }
      setStatus(chunk ? 'Connection lost while sending keyboard input. Check the terminal before retrying.' : 'Reconnecting to the terminal…')
    }
    timeout.current = window.setTimeout(() => void exchange(id), input.current.length ? 10 : delay)
  }

  async function start() {
    if (!terminal.current || state !== 'closed') return
    const term = terminal.current
    setState('opening')
    setStatus('Starting the Textual app…')
    try {
      const next = await apiRef.current.post<{ terminal_id: string }>(terminalRoute, {
        action: 'open', theme, cols: Math.max(24, term.cols), rows: Math.max(8, term.rows),
      })
      if (!active.current) {
        void apiRef.current.post(terminalRoute, { action: 'close', terminal_id: next.terminal_id }).catch(() => undefined)
        return
      }
      session.current = next.terminal_id
      cursor.current = 0
      input.current = []
      term.reset()
      term.options.disableStdin = false
      term.focus()
      setState('open')
      setStatus('')
      void exchange(next.terminal_id)
    } catch (error) {
      if (!active.current) return
      setState('closed')
      setStatus(error instanceof Error ? error.message : String(error))
    }
  }

  async function close() {
    const id = session.current
    session.current = ''
    input.current = []
    if (timeout.current !== undefined) window.clearTimeout(timeout.current)
    if (terminal.current) terminal.current.options.disableStdin = true
    if (!id) return
    setState('closing')
    try {
      await apiRef.current.post(terminalRoute, { action: 'close', terminal_id: id })
      if (active.current) setStatus('Textual terminal closed.')
    } catch (error) {
      if (active.current) setStatus(error instanceof Error ? error.message : 'The host could not confirm the terminal closed.')
    } finally {
      if (active.current) setState('closed')
    }
  }

  return (
    <section className="bb-hw-terminal" aria-label="Harkness Textual TUI">
      <style>{xtermCss}</style>
      <div className="bb-hw-toolbar bb-hw-terminal-bar" ref={controls}>
        <strong><TerminalIcon size={16} aria-hidden="true" />Textual terminal</strong>
        {state === 'open' ? <>
          <button type="button" className="bb-hw-text-button" onClick={() => onData('\u0003')}><Keyboard size={15} />Send Ctrl+C</button>
          <button type="button" className="bb-drawer-close" onClick={() => void close()}><Square size={13} />Stop terminal</button>
        </> : <button type="button" className="bb-send-btn primary" disabled={!available || state !== 'closed'} onClick={() => void start()}>
          <Play size={14} />{state === 'opening' ? 'Starting…' : state === 'closing' ? 'Stopping…' : 'Start terminal'}
        </button>}
      </div>
      <div className="bb-hw-terminal-screen">
        <div className="bb-hw-terminal-viewport" ref={container} onKeyDown={event => event.stopPropagation()} />
        {state === 'closed' && !status && <div className="bb-hw-terminal-empty">
          <TerminalIcon size={26} strokeWidth={1.5} aria-hidden="true" /><span>Terminal idle</span>
        </div>}
      </div>
      <p className="bb-hw-note" role="status">{status || (state === 'open'
        ? 'Shift+Esc returns to terminal controls.'
        : available ? 'Starts in Ask mode. Workspace actions require approval.' : 'Harkness is unavailable on the host.')}</p>
    </section>
  )
}
