import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { API, fmtBytes, type FusionDocument, type FusionVault, type Json, type VaultItem } from '../api'

const sources = [
  ['all', 'All'], ['platform_atlas', 'Platform Atlas'], ['harkness_notebook', 'Harkness Notebooks 00–16'],
  ['research_notes', 'Research Notes'], ['briefs', 'Auto-Briefs'], ['scorecards', 'Scorecards'], ['papers', 'Papers'],
] as const

type Item = VaultItem & { legacy?: boolean }

export default function LibraryTab() {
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
  const load = useCallback(async () => {
    const [vault, legacy] = await Promise.allSettled([
      apiRef.current.get<FusionVault>(`${API}/fusion/vault`),
      apiRef.current.get<Json>(`${API}/library`),
    ])
    const documents: Item[] = vault.status === 'fulfilled' ? vault.value.items ?? [] : []
    const scorecards: Item[] = legacy.status === 'fulfilled' ? (legacy.value.items ?? []).filter((item: Json) => /scorecard/i.test(String(item.rel_path))).map((item: Json) => ({ ...item, source: 'scorecards', visibility: 'Internal Only', legacy: true })) : []
    setItems([...documents, ...scorecards])
    setError([vault.status === 'rejected' ? 'Federated vault unavailable' : '', legacy.status === 'rejected' ? 'Scorecards unavailable' : ''].filter(Boolean).join(' · ') || null)
  }, [])
  useEffect(() => { void load() }, [load])
  const filtered = useMemo(() => items.filter((item) => (source === 'all' || item.source === source) && `${item.title} ${item.rel_path} ${item.source}`.toLowerCase().includes(query.trim().toLowerCase())), [items, source, query])
  async function inspect(item: Item, redacted = publicSafePreview) {
    const id = ++requestId.current
    setSelected(item); setLoading(true); setContent(null)
    try {
      let preview: string
      if (item.legacy && !redacted) {
        const res = await api.get<Json>(`${API}/reports/content?path=${encodeURIComponent(item.rel_path)}`)
        preview = res.content ?? res.note ?? 'Content unavailable'
      } else {
        const params = new URLSearchParams({ source: item.source, rel_path: item.rel_path })
        if (redacted) params.set('redacted', '1')
        const res = await api.get<FusionDocument>(`${API}/fusion/doc?${params}`)
        if (redacted && (res.redacted !== true || res.redacted_preview !== true)) {
          throw new Error('Public-safe preview unavailable.')
        }
        preview = res.content === null ? 'PDF indexed on disk. Text preview unavailable.' : res.content + (res.truncated ? '\n\n[Preview truncated]' : '')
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
  return <div className="bb-stack">
    <div className="bb-between"><div className="bb-row">{sources.map(([key, label]) => <button type="button" key={key} className={`bb-chip ${source === key ? 'active' : ''}`} aria-pressed={source === key} onClick={() => setSource(key)}>{label}</button>)}</div><div className="bb-row"><input className="bb-input" aria-label="Search library" placeholder="Search all sources…" value={query} onChange={(e) => setQuery(e.target.value)} /><Btn onClick={() => void load()}>Refresh</Btn></div></div>
    {error && <Card><Badge variant="warn">unavailable</Badge> {error}</Card>}
    <div className="bb-split"><Card><CardTitle>Documents ({filtered.length})</CardTitle><div className="bb-document-list">{filtered.map((item) => <button type="button" key={item.id} className={`bb-list-item ${selected?.id === item.id ? 'active' : ''}`} onClick={() => void inspect(item)}><div><div className="bb-mono bb-muted">{sources.find(([key]) => key === item.source)?.[1] ?? item.source} · {item.type}</div><strong>{item.title}</strong></div><div className="bb-row"><Badge variant={item.visibility === 'Public-Safe' ? 'ok' : 'warn'}>{item.visibility}</Badge><Badge variant="muted">{fmtBytes(item.size_bytes)}</Badge></div></button>)}</div>{filtered.length === 0 && <EmptyState title="No matching documents" />}</Card>
    <Card>
      <div className="bb-between">
        <CardTitle>{selected?.title ?? 'Document Reader'}</CardTitle>
        <button type="button" className={`bb-chip ${publicSafePreview ? 'active' : ''}`} aria-pressed={publicSafePreview} onClick={togglePreview}>Public-Safe Preview</button>
      </div>
      {selected && <div className="bb-mono bb-muted">{selected.rel_path}</div>}
      {!selected ? <EmptyState title="Select a document" /> : loading ? <p className="bb-muted">Loading document…</p> : <pre className="bb-pre">{content}</pre>}
    </Card></div>
  </div>
}
