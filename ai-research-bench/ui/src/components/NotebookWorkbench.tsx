import { useAppApi } from '@kirocrew/app-sdk'
import { ArrowUp, BookOpen, ExternalLink } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { API } from '../api'
import { renderMarkdownBlocks } from './MarkdownReader'

const route = `${API}/fusion/pipeline/notebook`
interface Source { title: string; excerpt: string; rel_path?: string }
interface NotebookAnswer { answer?: string; error?: string; mode?: string; citations?: string[]; sources?: Source[] }
interface NotebookStatus { notebook?: { url?: string; drive?: string; notebook?: string }; local_models_available?: boolean }
interface Exchange { question: string; answer?: NotebookAnswer }
interface Thread { draft: string; exchanges: Exchange[] }
const emptyThread: Thread = { draft: '', exchanges: [] }

export default function NotebookWorkbench({ visible, activeProject }: { visible: boolean; activeProject?: string }) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const scope = `campaign:${activeProject ?? ''}`
  const [threads, setThreads] = useState<Record<string, Thread>>({})
  const thread = threads[scope] ?? emptyThread
  const pending = useRef(new Set<string>())
  const [status, setStatus] = useState<NotebookStatus>()
  const [statusError, setStatusError] = useState('')
  const historyPosition = useRef<number | null>(null)
  const draftBeforeHistory = useRef('')
  const feed = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const follow = useRef(true)
  const busy = thread.exchanges.some(exchange => !exchange.answer)

  useEffect(() => {
    if (!visible) return
    let active = true
    setStatus(undefined)
    setStatusError('')
    void apiRef.current.get<NotebookStatus>(route)
      .then(result => { if (active) setStatus(result) })
      .catch(error => { if (active) setStatusError(error instanceof Error ? error.message : String(error)) })
    return () => { active = false }
  }, [visible])

  useEffect(() => {
    historyPosition.current = null
    follow.current = true
  }, [scope])

  useEffect(() => {
    if (visible && follow.current && feed.current) feed.current.scrollTop = feed.current.scrollHeight
  }, [visible, thread.exchanges])

  function setDraft(draft: string) {
    setThreads(previous => ({ ...previous, [scope]: { ...previous[scope] ?? emptyThread, draft } }))
  }

  async function ask() {
    const question = thread.draft.trim()
    if (!visible || !activeProject || !question || pending.current.has(scope)) return
    historyPosition.current = null
    follow.current = true
    pending.current.add(scope)
    setThreads(previous => ({
      ...previous,
      [scope]: { draft: '', exchanges: [...(previous[scope]?.exchanges ?? []), { question }] },
    }))
    let answer: NotebookAnswer
    try {
      answer = await apiRef.current.post<NotebookAnswer>(`${route}/ask`, { question, experiment_id: activeProject })
        ?? { error: 'The notebook returned no answer.' }
    } catch (error) {
      answer = { error: error instanceof Error ? error.message : String(error) }
    } finally {
      pending.current.delete(scope)
    }
    setThreads(previous => {
      const current = previous[scope]
      return {
        ...previous,
        [scope]: { ...current, exchanges: [...current.exchanges.slice(0, -1), { question, answer }] },
      }
    })
  }

  function recall(previous: boolean) {
    const exchanges = thread.exchanges
    if (!exchanges.length || (!previous && historyPosition.current === null)) return
    if (historyPosition.current === null) draftBeforeHistory.current = thread.draft
    const index = Math.max(0, Math.min(exchanges.length, (historyPosition.current ?? exchanges.length) + (previous ? -1 : 1)))
    historyPosition.current = index === exchanges.length ? null : index
    setDraft(index === exchanges.length ? draftBeforeHistory.current : exchanges[index].question)
  }

  const notebook = status?.notebook
  return <section id="bb-research-notebook" className="bb-hw-body bb-notebook-workbench" hidden={!visible} aria-label="Research notebook">
    <div className="bb-chat-feed" ref={feed} role="log" aria-label="Notebook answers" aria-live="polite" aria-busy={busy}
      onScroll={event => {
        const element = event.currentTarget
        follow.current = element.scrollHeight - element.scrollTop - element.clientHeight < 60
      }}>
      {!thread.exchanges.length && <div className="bb-drawer-empty">
        <span className="bb-hw-view-icon" aria-hidden="true"><BookOpen size={26} strokeWidth={1.5} /></span>
        <h3>Research notebook</h3>
        <p>{activeProject ? 'Ask about this campaign’s local documents and inspect the sources used in the answer.' : 'Select a campaign to search its research documents.'}</p>
      </div>}
      {thread.exchanges.map(({ question, answer }, index) => {
        const sources = Array.isArray(answer?.sources)
          ? answer.sources.filter(source => typeof source?.title === 'string' && typeof source.excerpt === 'string') : []
        const citations = Array.isArray(answer?.citations) ? answer.citations.filter(citation => typeof citation === 'string') : []
        return <div key={index} className="bb-notebook-exchange">
          <div className="bb-msg user"><div className="bb-msg-meta">You</div><div>{question}</div></div>
          {answer && <div className="bb-msg assistant">
            <div className="bb-msg-meta">{answer.error ? 'Notebook' : answer.mode === 'grounded-local-hub' ? 'Local model · grounded answer' : 'Local source index'}</div>
            <div className="bb-md-surface bb-notebook-answer">{renderMarkdownBlocks(answer.answer || answer.error || 'No answer was returned.')}</div>
            {Boolean(sources.length || citations.length) && <div className="bb-notebook-sources" aria-label="Answer sources">
              <strong>Sources</strong>
              {sources.length ? sources.map((source, sourceIndex) => <details key={sourceIndex} className="bb-hw-tools">
                <summary>{source.title}</summary>
                {source.rel_path && <small>{source.rel_path}</small>}
                <div className="bb-md-surface bb-notebook-answer">{renderMarkdownBlocks(source.excerpt)}</div>
              </details>) : <ul>{citations.map((citation, citationIndex) => <li key={citationIndex}>{citation}</li>)}</ul>}
            </div>}
          </div>}
        </div>
      })}
    </div>
    <div className="bb-drawer-composer">
      <form onSubmit={event => { event.preventDefault(); input.current?.focus(); void ask() }}>
        <textarea className="bb-input" ref={input} aria-label="Notebook question" placeholder="Ask the notebook…" maxLength={4000}
          autoComplete="off" rows={1} value={thread.draft} onChange={event => {
            historyPosition.current = null
            setDraft(event.target.value)
          }} onKeyDown={event => {
            if (event.nativeEvent.isComposing || event.shiftKey) return
            if (event.key === 'Enter') { event.preventDefault(); void ask() }
            if ((event.key === 'ArrowUp' && event.currentTarget.selectionStart === 0)
              || (event.key === 'ArrowDown' && event.currentTarget.selectionEnd === thread.draft.length && historyPosition.current !== null)) {
              if (!thread.exchanges.length) return
              event.preventDefault()
              recall(event.key === 'ArrowUp')
            }
          }} />
        <div className="bb-hw-composer-bar">
          <button type="submit" className="bb-send-btn primary bb-hw-send" aria-label="Ask notebook" title="Ask notebook"
            disabled={!activeProject || busy || !thread.draft.trim()}><ArrowUp size={19} aria-hidden="true" /></button>
        </div>
      </form>
    </div>
    <footer className="bb-drawer-footer">
      <span className="bb-hw-receipt" role="status">{busy ? 'Searching campaign sources…' : ''}</span>
      <span className="bb-hw-services">
        <span>{statusError || (status ? status.local_models_available ? 'Local model available' : 'Local source index' : 'Checking local sources…')}</span>
        {notebook?.drive === 'synced' && <span>Drive source synced</span>}
        {notebook?.notebook === 'verified' && <span>NotebookLM import verified</span>}
        {notebook?.notebook === 'unverified' && <span>NotebookLM import unverified</span>}
        {notebook?.url && /^https:\/\/notebook(?:lm)?\.google\.com\//.test(notebook.url) && <a className="bb-hw-text-button" href={notebook.url} target="_blank" rel="noreferrer">Open NotebookLM <ExternalLink size={12} aria-hidden="true" /></a>}
      </span>
    </footer>
  </section>
}
