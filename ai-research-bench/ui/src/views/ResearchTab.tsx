import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, EmptyState } from '@kirocrew/app-sdk/ui'
import { useEffect, useRef, useState } from 'react'
import { API, awaitPipelineJob, type FusionDocument } from '../api'
import MarkdownReader from '../components/MarkdownReader'
import { RESEARCH_STYLES } from './researchStyles'

type Status = 'blocked' | 'measured' | 'planned'
type Filter = 'all' | Status

type Selector = { source: 'research_notes' | 'scorecards'; path: string }
type Evidence = { label: string; path: string; workspace_path: string; available: boolean; library?: Selector }
type Receipt = { receipt_id?: string; verdict?: string; n_samples?: number; git_sha?: string; timestamp_utc?: string }
type Direction = {
  id: string
  title: string
  track: 'Agent' | 'Weight' | 'Serving'
  status: Status
  scope: 'related' | 'shared' | 'other'
  question: string
  achievement: string
  blocker: string
  next_step: string
  checkpoint: string | null
  stages: Array<{ label: string; value: string }>
  evidence: Evidence[]
  receipts: Receipt[]
}
type NotebookState = {
  name: string
  url: string | null
  source_name: string
  documentation: 'ready' | 'stale' | 'missing'
  drive: 'synced' | 'pending' | 'unavailable'
  notebook: 'verified' | 'unverified' | 'unavailable'
  drive_updated_at: string | null
  notebook_verified_at: string | null
}
type ResearchResponse = {
  status: 'available' | 'unavailable'
  project: string | null
  reviewed_on: string | null
  directions: Direction[]
  notebook: NotebookState
}
type Props = {
  activeProject?: string
  onOpenLibrary?: () => void
  onOpenHarkness?: (draft: string) => void
}

const FILTERS: Array<{ id: Filter; label: string }> = [
  { id: 'all', label: 'All statuses' },
  { id: 'blocked', label: 'Blocked' },
  { id: 'measured', label: 'Measured' },
  { id: 'planned', label: 'Planned' },
]

const STATUS_LABELS: Record<Status, string> = { blocked: 'Blocked', measured: 'Measured', planned: 'Planned' }
const RECEIPT_LABELS: Record<string, string> = {
  PASS: 'Study passed its gate',
  QUARANTINED: 'Quarantined',
  REJECTED_UNDERPOWERED: 'Insufficient evidence',
  REJECTED_REGRESSION: 'Rejected for regression',
}

function timestamp(value: string | null) {
  if (!value) return ''
  const time = new Date(value)
  return Number.isNaN(time.getTime()) ? '' : time.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export default function ResearchTab({ activeProject, onOpenLibrary, onOpenHarkness }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [loaded, setLoaded] = useState<ResearchResponse | null>(null)
  const [refresh, setRefresh] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [tabScope, setTabScope] = useState<'campaign' | 'all'>(activeProject ? 'campaign' : 'all')
  const [filter, setFilter] = useState<Filter>('all')
  const [chosen, setChosen] = useState<string | null>(null)
  const [document, setDocument] = useState<{ id: string; label: string; path?: string; truncated?: boolean; content?: string; error?: string } | null>(null)
  const [syncBusy, setSyncBusy] = useState(false)
  const [syncMessage, setSyncMessage] = useState<{ text: string; error: boolean } | null>(null)
  const syncRequest = useRef<AbortController | null>(null)
  useEffect(() => () => syncRequest.current?.abort(), [])
  const [notebookOverride, setNotebookOverride] = useState<NotebookState | null>(null)
  const documentRequest = useRef(0)
  const project = activeProject || null
  const data = loaded?.project === project ? loaded : null
  const notebook = notebookOverride ?? data?.notebook

  useEffect(() => {
    let live = true
    setError(null)
    setLoaded(null)
    setDocument(null)
    setChosen(null)
    ++documentRequest.current
    const params = project ? `?${new URLSearchParams({ project })}` : ''
    apiRef.current.get<ResearchResponse>(`${API}/research${params}`).then(
      value => { if (live) setLoaded(value) },
      () => { if (live) setError('The research catalog could not be loaded.') },
    )
    return () => { live = false }
  }, [project, refresh])

  const scoped = (data?.directions ?? []).filter(item => tabScope === 'all' || !project || item.scope === 'related')
  const visible = scoped.filter(item => filter === 'all' || item.status === filter)
  const selected = visible.find(item => item.id === chosen) ?? visible[0]
  const activeDocument = selected && document?.id === selected.id ? document : null

  const select = (id: string) => {
    setChosen(id)
    setDocument(null)
    ++documentRequest.current
  }

  async function preview(direction: Direction, evidence: Evidence) {
    if (!evidence.library) return
    const request = ++documentRequest.current
    setDocument({ id: direction.id, label: evidence.label })
    try {
      const params = new URLSearchParams({ source: evidence.library.source, rel_path: evidence.library.path })
      const result = await apiRef.current.get<FusionDocument>(`${API}/fusion/doc?${params}`)
      if (request === documentRequest.current) {
        setDocument({ id: direction.id, label: evidence.label, path: evidence.library.path, truncated: result.truncated, content: result.content ?? '', error: result.content == null ? 'Preview unavailable.' : undefined })
      }
    } catch {
      if (request === documentRequest.current) setDocument({ id: direction.id, label: evidence.label, error: 'The evidence file could not be opened.' })
    }
  }

  async function syncDrive() {
    if (syncRequest.current) return
    const request = new AbortController()
    syncRequest.current = request
    setSyncBusy(true)
    setSyncMessage(null)
    try {
      const initial = await apiRef.current.post<{ notebook?: NotebookState; message?: string }>(`${API}/research/notebook/sync`, { background: true })
      const result = await awaitPipelineJob(apiRef.current, initial, request.signal)
      if (result.notebook) setNotebookOverride(result.notebook)
      setSyncMessage({ text: result.message ?? 'Drive check completed.', error: false })
    } catch (error) {
      if (!request.signal.aborted) setSyncMessage({ text: error instanceof Error ? error.message : 'Drive synchronization failed.', error: true })
    } finally {
      syncRequest.current = null
      if (!request.signal.aborted) setSyncBusy(false)
    }
  }

  function discuss(direction: Direction) {
    const sources = direction.evidence.filter(item => item.available).map(item => `- ${item.workspace_path}`).join('\n')
    onOpenHarkness?.(`Help me plan the next experiment for ${direction.title}.\n\nResearch question: ${direction.question}\nObserved blocker: ${direction.blocker}\nProposed next experiment: ${direction.next_step}${sources ? `\n\nLocal evidence paths:\n${sources}` : ''}\n\nExplain how you would verify the target result and the retention anchors.`)
  }

  return (
    <div className="bb-research bb-stack">
      <style>{RESEARCH_STYLES}</style>
      <section aria-labelledby="bb-research-heading" className="bb-research-intro">
        <div>
          <h2 id="bb-research-heading">Research directions</h2>
          <p className="bb-muted">Evidence, blockers, and the next experiment.</p>
        </div>
        <div className="bb-row">
          {data?.reviewed_on && <span className="bb-muted">Reviewed <time dateTime={data.reviewed_on}>{data.reviewed_on}</time></span>}
          <button type="button" className="bb-research-button" disabled={!data && !error} onClick={() => { setNotebookOverride(null); setRefresh(value => value + 1) }}>Refresh evidence</button>
        </div>
      </section>
      {error ? (
        <Card><p role="alert">{error}</p><Btn onClick={() => setRefresh(value => value + 1)}>Retry</Btn></Card>
      ) : !data ? (
        <p role="status" className="bb-muted">Loading research directions…</p>
      ) : data.status === 'unavailable' ? (
        <EmptyState title="Research catalog unavailable" subtitle="Open the local Library to inspect the documents available on this installation." />
      ) : (
        <>
          <div className="bb-research-controls">
            {project && <div className="bb-section-nav" aria-label="Research scope" role="group">
              <button type="button" aria-pressed={tabScope === 'campaign'} onClick={() => setTabScope('campaign')}>This campaign</button>
              <button type="button" aria-pressed={tabScope === 'all'} onClick={() => setTabScope('all')}>All directions</button>
            </div>}
            <div className="bb-section-nav" aria-label="Research status" role="group">
              {FILTERS.map(item => <button key={item.id} type="button" aria-pressed={filter === item.id} onClick={() => setFilter(item.id)}>{item.label}</button>)}
            </div>
          </div>
          {selected ? (
            <div className="bb-research-layout">
              <ul className="bb-research-list" aria-label="Research directions">
                {visible.map(direction => <li key={direction.id}>
                  <button type="button" className="bb-research-item" aria-pressed={direction.id === selected.id} onClick={() => select(direction.id)}>
                    <strong>{direction.title}</strong>
                    <span className="bb-muted">{direction.track} · {STATUS_LABELS[direction.status]}</span>
                  </button>
                </li>)}
              </ul>
              <article className="bb-research-detail" aria-labelledby="bb-research-selected">
                <div className="bb-between">
                  <h3 id="bb-research-selected">{selected.title}</h3>
                  <Badge variant={selected.status === 'blocked' ? 'warn' : 'muted'}>{STATUS_LABELS[selected.status]}</Badge>
                </div>
                <p className="bb-muted">{[selected.scope === 'shared' ? 'Cross-campaign' : selected.track + ' research', selected.checkpoint].filter(Boolean).join(' · ')}</p>
                <p>{selected.question}</p>
                {selected.stages.length > 0 && <dl className="bb-research-phases bb-research-stages">
                  {selected.stages.map(stage => <div key={stage.label}><dt>{stage.label}</dt><dd>{stage.value}</dd></div>)}
                </dl>}
                <dl className="bb-research-findings">
                  <div><dt>Achievement</dt><dd>{selected.achievement}</dd></div>
                  <div><dt>Blocker</dt><dd>{selected.blocker}</dd></div>
                  <div><dt>Next experiment</dt><dd>{selected.next_step}</dd></div>
                </dl>
                {(selected.receipts.length > 0 || selected.evidence.length > 0) && <details className="bb-research-evidence" key={selected.id}>
                  <summary>Evidence and receipts</summary>
                  {selected.evidence.length > 0 && <ul className="bb-research-evidence-list">
                    {selected.evidence.map(evidence => <li key={evidence.path}>
                      {evidence.library ? <button type="button" className="bb-link bb-research-evidence-link" onClick={() => void preview(selected, evidence)}>{evidence.label}</button> : <span>{evidence.label}</span>}
                      <small className="bb-muted">{evidence.path}{!evidence.available ? ' · unavailable locally' : ''}</small>
                    </li>)}
                  </ul>}
                  {selected.receipts.map((receipt, index) => <p key={receipt.receipt_id ?? index} className="bb-research-receipt bb-muted">
                    {receipt.verdict ? RECEIPT_LABELS[receipt.verdict] ?? receipt.verdict : 'Receipt verdict unavailable'}
                    {typeof receipt.n_samples === 'number' ? ` · ${receipt.n_samples} recorded samples` : ''}
                    {receipt.git_sha ? ` · ${receipt.git_sha.slice(0, 10)}` : ''}
                    {receipt.timestamp_utc ? ` · ${timestamp(receipt.timestamp_utc)}` : ''}
                    {receipt.receipt_id && <small className="bb-research-receipt-id">Receipt {receipt.receipt_id}</small>}
                  </p>)}
                </details>}
                {activeDocument && <section className="bb-research-document" aria-label={activeDocument.label}>
                  <div className="bb-between"><strong>{activeDocument.label}</strong><button className="bb-research-button" type="button" onClick={() => { setDocument(null); ++documentRequest.current }}>Close evidence</button></div>
                  {activeDocument.error ? <p role="alert">{activeDocument.error}</p> : activeDocument.content === undefined ? <p role="status">Loading evidence…</p> : <MarkdownReader content={activeDocument.content} relPath={activeDocument.path} truncated={activeDocument.truncated} />}
                </section>}
                <div className="bb-row">
                  {onOpenHarkness && <Btn primary onClick={() => discuss(selected)}>Discuss in Harkness</Btn>}
                  {onOpenLibrary && <Btn onClick={onOpenLibrary}>Open Library</Btn>}
                </div>
              </article>
            </div>
          ) : (
            <Card>
              <EmptyState title="No directions in this view" subtitle="Choose another status or view the research portfolio." />
              <Btn onClick={() => { setTabScope('all'); setFilter('all') }}>Show all research</Btn>
            </Card>
          )}
        </>
      )}
      {notebook && <section className="bb-research-sync" aria-labelledby="bb-research-notebook">
        <div className="bb-between">
          <div><h3 id="bb-research-notebook">{notebook.name}</h3><p className="bb-muted">{notebook.source_name}</p></div>
          <div className="bb-row">
            <button type="button" className="bb-research-button" disabled={syncBusy || !notebook.url || notebook.documentation !== 'ready'} onClick={() => void syncDrive()}>{syncBusy ? 'Checking Drive…' : 'Sync Drive source'}</button>
            {notebook.url && <a className="bb-research-button" href={notebook.url} target="_blank" rel="noopener noreferrer">Open Notebook</a>}
          </div>
        </div>
        <dl className="bb-research-phases">
          <div><dt>Local documentation</dt><dd>{notebook.documentation === 'ready' ? 'Current revision' : notebook.documentation === 'stale' ? 'Document needs rendering' : 'Document unavailable'}</dd></div>
          <div><dt>Google Drive</dt><dd>{notebook.drive === 'synced' ? 'Current revision synchronized' : notebook.drive === 'pending' ? 'Sync pending' : 'Drive configuration unavailable'}</dd>{timestamp(notebook.drive_updated_at) && <small className="bb-muted">{timestamp(notebook.drive_updated_at)}</small>}</div>
          <div><dt>NotebookLM</dt><dd>{notebook.notebook === 'verified' ? 'Current revision verified' : notebook.notebook === 'unverified' ? 'Notebook revision unverified' : 'Notebook unavailable'}</dd>{timestamp(notebook.notebook_verified_at) && <small className="bb-muted">{timestamp(notebook.notebook_verified_at)}</small>}</div>
        </dl>
        {syncMessage && <p className={syncMessage.error ? 'bb-warning' : 'bb-muted'} role={syncMessage.error ? 'alert' : 'status'}>{syncMessage.text}</p>}
      </section>}
    </div>
  )
}
