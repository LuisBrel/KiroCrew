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
  papers: 'Papers',
}

type Item = VaultItem & { legacy?: boolean }

export default function LibraryTab({ activeProject }: { activeProject?: string }) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const requestId = useRef(0)
  const [source, setSource] = useState<string>('all')
  const [query, setQuery] = useState('')
  const [items, setItems] = useState<Item[]>([])
  const [selected, setSelected] = useState<Item | null>(null)
  const [publicSafePreview, setPublicSafePreview] = useState(false)
  const [content, setContent] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pipelineBusy, setPipelineBusy] = useState('')
  const [pipelineNotice, setPipelineNotice] = useState<string | null>(null)

  const load = useCallback(async () => {
    const [vault, legacy] = await Promise.allSettled([
      apiRef.current.get<FusionVault>(`${API}/fusion/vault`),
      apiRef.current.get<Json>(`${API}/library`),
    ])
    const documents: Item[] = vault.status === 'fulfilled' ? vault.value.items ?? [] : []
    const scorecards: Item[] =
      legacy.status === 'fulfilled'
        ? (legacy.value.items ?? [])
            .filter((item: Json) => /scorecard/i.test(String(item.rel_path)))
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
  }, [])

  useEffect(() => {
    void load()
  }, [load])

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
    try {
      let preview: string
      if (item.legacy) {
        const res = await api.get<Json>(`${API}/reports/content?path=${encodeURIComponent(item.rel_path)}`)
        const rawText = res.content ?? res.note ?? 'Content unavailable'
        preview = redacted
          ? rawText.replace(/\/Users\/[^\s`'"]+/g, '~/<workspace>').replace(/\b(?:100|192\.168)\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b/g, '[REDACTED]')
          : rawText
      } else {
        const params = new URLSearchParams({ source: item.source, rel_path: item.rel_path })
        if (redacted) params.set('redacted', '1')
        const res = await api.get<FusionDocument>(`${API}/fusion/doc?${params}`)
        if (redacted && (res.redacted !== true || res.redacted_preview !== true)) {
          throw new Error('Public-safe preview unavailable.')
        }
        preview =
          res.content === null
            ? 'PDF indexed on disk. Text preview unavailable.'
            : res.content + (res.truncated ? '\n\n[Preview truncated]' : '')
      }
      if (id === requestId.current) setContent(preview)
    } catch (err) {
      if (id === requestId.current) {
        setContent(redacted ? 'Public-safe preview unavailable.' : err instanceof Error ? err.message : String(err))
      }
    } finally {
      if (id === requestId.current) setLoading(false)
    }
  }

  function togglePreview() {
    const redacted = !publicSafePreview
    setPublicSafePreview(redacted)
    if (selected) void inspect(selected, redacted)
  }

  async function syncNotebook() {
    setPipelineBusy('notebook-sync')
    setPipelineNotice(null)
    try {
      const res = await api.post<Json>(`${API}/fusion/pipeline/notebook/sync`, {
        experiment_id: activeProject,
      })
      setPipelineNotice(res.message || 'Synced primary NotebookLM & Drive corpus.')
    } catch (err) {
      setPipelineNotice(`Sync error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setPipelineBusy('')
    }
  }

  async function stageExport(target: 'hf' | 'paper' | 'linkedin') {
    setPipelineBusy(`export-${target}`)
    setPipelineNotice(null)
    try {
      const res = await api.post<Json>(`${API}/fusion/pipeline/export`, {
        target,
        experiment_id: activeProject,
        rel_path: selected?.rel_path,
      })
      setPipelineNotice(res.message || `Staged ${target.toUpperCase()} bundle at ${res.staged_path ?? 'staging'}.`)
    } catch (err) {
      setPipelineNotice(`Export error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setPipelineBusy('')
    }
  }

  return (
    <div className="bb-stack">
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
            placeholder="Search all sources…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Btn onClick={() => void load()}>Refresh</Btn>
        </div>
      </div>

      {error && (
        <Card>
          <Badge variant="warn">unavailable</Badge> {error}
        </Card>
      )}
      {pipelineNotice && (
        <Card>
          <Badge variant={/error/i.test(pipelineNotice) ? 'warn' : 'ok'}>pipeline</Badge> {pipelineNotice}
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
                  className={`bb-list-item ${selected?.id === item.id ? 'active' : ''}`}
                  onClick={() => void inspect(item)}
                >
                  <div style={{ minWidth: 0 }}>
                    <div className="bb-mono bb-muted">
                      {SOURCE_LABELS[item.source] ?? item.source} · {item.type}
                    </div>
                    <strong style={{ overflowWrap: 'anywhere' }}>{item.title}</strong>
                  </div>
                  <div className="bb-row" style={{ flexShrink: 0 }}>
                    <Badge variant={item.visibility === 'Public-Safe' ? 'ok' : 'warn'}>{item.visibility}</Badge>
                    <Badge variant="muted">{fmtBytes(item.size_bytes)}</Badge>
                  </div>
                </button>
              ))}
            </div>
            {filtered.length === 0 && <EmptyState title="No matching documents" />}
          </Card>
        </div>

        <Card>
          <div className="bb-between" style={{ marginBottom: 8 }}>
            <div className="bb-row">
              {selected && (
                <span className="bb-mobile-only">
                  <Btn onClick={() => setSelected(null)}>← Documents ({filtered.length})</Btn>
                </span>
              )}
              <CardTitle>{selected?.title ?? 'Document Reader'}</CardTitle>
            </div>
            <button
              type="button"
              className={`bb-chip ${publicSafePreview ? 'active' : ''}`}
              aria-pressed={publicSafePreview}
              onClick={togglePreview}
            >
              Public-Safe Preview
            </button>
          </div>

          {selected && (
            <div className="bb-mono bb-muted" style={{ marginBottom: 8, overflowWrap: 'anywhere' }}>
              {selected.rel_path}
            </div>
          )}

          {!selected ? (
            <EmptyState title="Select a document" description="Choose any note, brief, scorecard, or atlas entry to view formatted Markdown." />
          ) : loading ? (
            <p className="bb-muted">Loading document…</p>
          ) : (
            <MarkdownReader
              content={content ?? ''}
              relPath={selected.rel_path}
              publicSafe={publicSafePreview || selected.visibility === 'Public-Safe'}
              onSyncNotebook={() => void syncNotebook()}
              onStageExport={(t) => void stageExport(t)}
              pipelineBusy={pipelineBusy}
            />
          )}
        </Card>
      </div>
    </div>
  )
}
