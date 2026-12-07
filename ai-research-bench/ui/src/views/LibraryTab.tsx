import { ArrowLeft, BookOpen, Braces, FileText, RefreshCw, ShieldCheck } from 'lucide-react'
import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { API, fmtBytes, type FusionDocument, type FusionVault, type Json, type VaultItem } from '../api'
import MarkdownReader from '../components/MarkdownReader'

const SOURCE_LABELS: Record<string, string> = {
  all: 'All',
  platform_atlas: 'Platform Atlas',
  harkness_notebook: 'Harness Notebooks',
  research_notes: 'Research Notes',
  briefs: 'Auto-Briefs',
  scorecards: 'Scorecards',
  campaign_files: 'Campaign files',
  papers: 'Papers',
}

type Item = VaultItem & { legacy?: boolean }

export default function LibraryTab({ activeProject }: { activeProject?: string }) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const requestId = useRef(0)
  const listRequestId = useRef(0)
  const [scope, setScope] = useState<'campaign' | 'shared'>(activeProject ? 'campaign' : 'shared')
  const [source, setSource] = useState<string>('all')
  const [query, setQuery] = useState('')
  const [items, setItems] = useState<Item[]>([])
  const [selected, setSelected] = useState<Item | null>(null)
  const [publicSafePreview, setPublicSafePreview] = useState(false)
  const [content, setContent] = useState<string | null>(null)
  const [truncated, setTruncated] = useState(false)
  const [readError, setReadError] = useState('')
  const [readNote, setReadNote] = useState('')
  const [loading, setLoading] = useState(false)
  const [listing, setListing] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [pipelineBusy, setPipelineBusy] = useState('')
  const [pipelineNotice, setPipelineNotice] = useState<{ message: string; error: boolean } | null>(null)

  const load = useCallback(async () => {
    const id = ++listRequestId.current
    setListing(true)
    if (scope === 'campaign' && activeProject) {
      try {
        const res = await apiRef.current.get<{ items: Json[] }>(`${API}/library?project=${encodeURIComponent(activeProject)}`)
        if (id !== listRequestId.current) return
        setItems(res.items.map(item => ({ ...item, source: /scorecard|paired_behavior/i.test(String(item.rel_path)) ? 'scorecards' : 'campaign_files',
          visibility: 'Internal Only', legacy: true } as Item)))
        setError(null)
      } catch (err) {
        if (id === listRequestId.current) setError(err instanceof Error ? err.message : 'Campaign library unavailable')
      } finally {
        if (id === listRequestId.current) setListing(false)
      }
      return
    }
    const [vault, legacy] = await Promise.allSettled([
      apiRef.current.get<FusionVault>(`${API}/fusion/vault`),
      apiRef.current.get<Json>(`${API}/library`),
    ])
    if (id !== listRequestId.current) return
    setListing(false)
    const documents: Item[] = vault.status === 'fulfilled' ? vault.value.items ?? [] : []
    const scorecards: Item[] =
      legacy.status === 'fulfilled'
        ? (legacy.value.items ?? [])
            .filter((item: Json) => /scorecard/i.test(String(item.rel_path)) && item.kind !== 'output')
            .map((item: Json) => ({
              ...item,
              id: item.id || `legacy:${item.rel_path}`,
              source: 'scorecards',
              visibility: 'Internal Only',
              legacy: true,
            }))
        : []
    setItems([...documents, ...scorecards])
    setError(
      [
        vault.status === 'rejected' ? 'Federated vault unavailable' : '',
        legacy.status === 'rejected' ? 'Scorecards unavailable' : '',
      ]
        .filter(Boolean)
        .join(' · ') || null,
    )
  }, [scope, activeProject])

  useEffect(() => {
    void load()
    return () => { listRequestId.current++; requestId.current++ }
  }, [load])

  function changeScope(next: 'campaign' | 'shared') {
    if (next === scope) return
    setScope(next)
    setSource('all')
    setSelected(null)
    setContent(null)
    setItems([])
    setError(null)
    setPipelineNotice(null)
  }

  const availableSources = useMemo(() => {
    const keys = new Set<string>(['all'])
    for (const it of items) keys.add(it.source)
    return Array.from(keys).map((k) => [k, SOURCE_LABELS[k] ?? k] as const)
  }, [items])

  const filtered = useMemo(
    () =>
      items.filter(
        (item) =>
          (source === 'all' || item.source === source) &&
          `${item.title} ${item.rel_path} ${item.source}`.toLowerCase().includes(query.trim().toLowerCase()),
      ),
    [items, source, query],
  )

  async function inspect(item: Item, redacted = publicSafePreview) {
    const id = ++requestId.current
    setSelected(item)
    setLoading(true)
    setContent(null)
    setReadError('')
    setReadNote('')
    setPipelineNotice(null)
    try {
      const params = item.legacy
        ? new URLSearchParams({ path: item.rel_path })
        : new URLSearchParams({ source: item.source, rel_path: item.rel_path })
      if (item.legacy && scope === 'campaign' && activeProject) params.set('project', activeProject)
      if (redacted) params.set('redacted', '1')
      const route = item.legacy ? 'reports/content' : 'fusion/doc'
      const result = await api.get<FusionDocument & { note?: string }>(`${API}/${route}?${params}`)
      if (redacted && (result.redacted !== true || result.redacted_preview !== true)) throw new Error('Public-safe preview unavailable.')
      if (id !== requestId.current) return
      setTruncated(result.truncated === true)
      if (typeof result.content === 'string') setContent(result.content)
      else if (result.content === null) setReadNote(result.note || 'This binary file has no text preview.')
      else throw new Error('The server returned no document content.')
    } catch (err) {
      if (id === requestId.current) setReadError(err instanceof Error ? err.message : String(err))
    } finally {
      if (id === requestId.current) setLoading(false)
    }
  }

  function togglePreview() {
    const redacted = !publicSafePreview
    setPublicSafePreview(redacted)
    if (selected) void inspect(selected, redacted)
  }

  async function stageExport(target: 'hf' | 'paper' | 'linkedin') {
    if (!selected || pipelineBusy) return
    const request = requestId.current
    setPipelineBusy(`export-${target}`)
    setPipelineNotice(null)
    try {
      const res = await api.post<Json>(`${API}/fusion/pipeline/export`, {
        target,
        experiment_id: activeProject,
        rel_path: selected.rel_path,
        source: selected.legacy ? undefined : selected.source,
        project: scope === 'campaign' ? activeProject : undefined,
      })
      if (res.ok !== true || !res.staged_path) throw new Error(res.error || res.message || 'The server did not confirm a staged draft.')
      if (request === requestId.current) setPipelineNotice({ error: false, message: `Draft staged locally · ${res.staged_path}` })
    } catch (err) {
      if (request === requestId.current) setPipelineNotice({ error: true, message: err instanceof Error ? err.message : String(err) })
    } finally {
      setPipelineBusy('')
    }
  }

  return (
    <div className="bb-stack">
      <div className="bb-section-nav" role="group" aria-label="Library scope">
        <button type="button" aria-pressed={scope === 'campaign'} disabled={!activeProject} onClick={() => changeScope('campaign')}>Campaign library</button>
        <button type="button" aria-pressed={scope === 'shared'} onClick={() => changeScope('shared')}>Shared library</button>
      </div>
      <div className="bb-between">
        <div className="bb-chip-rail">
          {availableSources.map(([key, label]) => (
            <button
              type="button"
              key={key}
              className={`bb-chip ${source === key ? 'active' : ''}`}
              aria-pressed={source === key}
              onClick={() => setSource(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="bb-row">
          <input
            className="bb-input"
            aria-label="Search library"
            placeholder={scope === 'campaign' ? 'Search campaign files…' : 'Search shared sources…'}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Btn disabled={listing} onClick={() => void load()}><RefreshCw size={15} aria-hidden="true" />Refresh list</Btn>
        </div>
      </div>

      {error && (
        <Card>
          <Badge variant="warn">unavailable</Badge> {error}
        </Card>
      )}
      <div className="bb-split">
        <div className={selected ? 'bb-hide-mobile' : ''}>
          <Card>
            <CardTitle>Documents ({filtered.length})</CardTitle>
            <div className="bb-document-list">
              {filtered.map((item) => (
                <button
                  type="button"
                  key={item.id}
                  className={`bb-list-item bb-library-item ${selected?.id === item.id ? 'active' : ''}`}
                  onClick={() => void inspect(item)}
                >
                  <div style={{ minWidth: 0 }}>
                    <div className="bb-file-meta bb-muted">
                      {/^jsonl?$/i.test(item.type) ? <Braces size={14} aria-hidden="true" /> : <FileText size={14} aria-hidden="true" />} {SOURCE_LABELS[item.source] ?? item.source} · {item.type}
                    </div>
                    <strong style={{ overflowWrap: 'anywhere' }}>{item.title}</strong>
                  </div>
                  <div className="bb-row">
                    <Badge variant={item.visibility === 'Public-Safe' ? 'ok' : 'warn'}>{item.visibility}</Badge>
                    <Badge variant="muted">{fmtBytes(item.size_bytes)}</Badge>
                  </div>
                </button>
              ))}
            </div>
            {filtered.length === 0 && (listing ? <p role="status">Loading library…</p>
              : !error && <EmptyState title={scope === 'campaign' ? 'No matching campaign files' : 'No matching shared documents'} />)}
          </Card>
        </div>

        <Card>
          <div className="bb-between" style={{ marginBottom: 8 }}>
            <div className="bb-row">
              {selected && (
                <span className="bb-mobile-only">
                  <Btn onClick={() => setSelected(null)}><ArrowLeft size={15} aria-hidden="true" /> Documents ({filtered.length})</Btn>
                </span>
              )}
              <CardTitle>{selected?.title ?? 'Document Reader'}</CardTitle>
            </div>
            <button
              type="button"
              className={`bb-chip ${publicSafePreview ? 'active' : ''}`}
              aria-pressed={publicSafePreview}
              disabled={!selected} onClick={togglePreview}
            >
              <ShieldCheck size={15} aria-hidden="true" /> Redact preview
            </button>
          </div>

          {selected && (
            <div className="bb-mono bb-muted" style={{ marginBottom: 8, overflowWrap: 'anywhere' }}>
              {selected.rel_path}
            </div>
          )}

          {!selected ? (
            <div className="bb-library-empty"><BookOpen size={26} aria-hidden="true"/><EmptyState title="Select a document" subtitle="Choose a file to read its contents." /></div>
          ) : loading ? (
            <p className="bb-muted" role="status">Loading document…</p>
          ) : readError ? (
            <div className="bb-feedback" role="alert">{readError} <Btn onClick={() => void inspect(selected)}>Retry preview</Btn></div>
          ) : readNote ? <p role="status">{readNote}</p> : (
            <MarkdownReader key={selected.id}
              content={content ?? ''}
              relPath={selected.rel_path}
              publicSafe={publicSafePreview}
              truncated={truncated}
              onStageExport={(t) => void stageExport(t)}
              pipelineBusy={pipelineBusy}
            />
          )}
          {pipelineNotice && <p className="bb-feedback" role={pipelineNotice.error ? 'alert' : 'status'}>{pipelineNotice.message}</p>}
        </Card>
      </div>
    </div>
  )
}
