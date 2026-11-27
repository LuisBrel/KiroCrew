import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { API, fmtBytes, type Json } from '../api'

type KindFilter = 'all' | 'research_note' | 'report' | 'output' | 'papers'

export default function LibraryTab() {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [kind, setKind] = useState<KindFilter>('all')
  const [query, setQuery] = useState('')
  const [items, setItems] = useState<Json[]>([])
  const [papers, setPapers] = useState<Json[]>([])
  const [selected, setSelected] = useState<Json | null>(null)
  const [docContent, setDocContent] = useState<string | null>(null)
  const [loadingDoc, setLoadingDoc] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const res = await apiRef.current.get(`${API}/library`)
      setItems(res?.items ?? [])
      setPapers(res?.papers ?? [])
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase()
    return items.filter((item) => {
      if (kind !== 'all' && kind !== 'papers' && item.kind !== kind) return false
      if (q && !String(item.title).toLowerCase().includes(q) && !String(item.category).toLowerCase().includes(q)) {
        return false
      }
      return true
    })
  }, [items, kind, query])

  const filteredPapers = useMemo(() => {
    const q = query.trim().toLowerCase()
    return papers.filter((p) => {
      if (!q) return true
      return String(p.title).toLowerCase().includes(q) || String(p.family).toLowerCase().includes(q)
    })
  }, [papers, query])

  async function inspect(item: Json) {
    setSelected(item)
    setLoadingDoc(true)
    setDocContent(null)
    try {
      const res = await api.get(`${API}/reports/content?path=${encodeURIComponent(item.rel_path)}`)
      setDocContent(res?.content ?? res?.note ?? JSON.stringify(res, null, 2))
    } catch (err) {
      setDocContent(err instanceof Error ? err.message : String(err))
    } finally {
      setLoadingDoc(false)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <div className="bb-between">
        <SegmentedControl
          value={kind}
          onChange={(v) => setKind(v as KindFilter)}
          segments={[
            { key: 'all', label: `All (${items.length})` },
            { key: 'research_note', label: 'Research Notes' },
            { key: 'report', label: 'Reports' },
            { key: 'output', label: 'Outputs' },
            { key: 'papers', label: `Papers (${papers.length})` },
          ]}
        />
        <div className="bb-row">
          <input
            className="bb-input"
            placeholder="Filter artifacts or papers…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Btn onClick={() => void load()}>Refresh</Btn>
        </div>
      </div>

      {error && (
        <Card>
          <Badge variant="warn">error</Badge> {error}
        </Card>
      )}

      {kind === 'papers' ? (
        <Card>
          <CardTitle>Landmark Weight-Space &amp; Architecture Papers ({filteredPapers.length})</CardTitle>
          <div className="bb-table-wrap" style={{ marginTop: 10 }}>
            <table className="bb-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Family</th>
                  <th>Year</th>
                  <th>Local PDF</th>
                </tr>
              </thead>
              <tbody>
                {filteredPapers.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div><strong>{p.title}</strong></div>
                      <div className="bb-muted">{p.authors}</div>
                    </td>
                    <td className="bb-mono">{p.family}</td>
                    <td className="bb-mono">{p.year ?? '—'}</td>
                    <td>
                      <Badge variant={p.on_disk ? 'ok' : 'muted'}>
                        {p.on_disk ? fmtBytes(p.size_bytes) : 'indexed'}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        <div className="bb-split">
          <Card>
            <CardTitle>Artifacts ({filteredItems.length})</CardTitle>
            <div style={{ maxHeight: 520, overflowY: 'auto', marginTop: 8 }}>
              {filteredItems.map((item) => (
                <button
                  type="button"
                  key={item.id}
                  className={`bb-list-item ${selected?.id === item.id ? 'active' : ''}`}
                  onClick={() => void inspect(item)}
                >
                  <div style={{ minWidth: 0 }}>
                    <div className="bb-muted bb-mono">{item.category} · {item.type}</div>
                    <div style={{ fontSize: 13, fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {item.title}
                    </div>
                  </div>
                  <div className="bb-row">
                    <Badge variant={/output|NEXT_RESEARCH|EMPIRICAL|DEEP_RESEARCH|report/i.test(String(item.rel_path || item.kind)) ? 'warn' : 'muted'}>
                      {/output|NEXT_RESEARCH|EMPIRICAL|DEEP_RESEARCH|report/i.test(String(item.rel_path || item.kind)) ? 'Internal Only' : 'Public-Safe'}
                    </Badge>
                    <Badge variant="muted">{fmtBytes(item.size_bytes)}</Badge>
                  </div>
                </button>
              ))}
            </div>
          </Card>

          <Card>
            <CardTitle>{selected ? selected.title : 'Artifact Inspector'}</CardTitle>
            {selected && <div className="bb-mono bb-muted" style={{ marginBottom: 8 }}>{selected.rel_path}</div>}
            {!selected ? (
              <EmptyState title="Select a report or research note" description="Consolidated engine research notes, papers, and generation scorecards appear here." />
            ) : loadingDoc ? (
              <div className="bb-muted">Loading artifact…</div>
            ) : (
              <pre className="bb-pre" style={{ maxHeight: 500 }}>{docContent}</pre>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
