import { useEffect, useRef, useState } from 'react'
import { Feedback, useResearch } from './harknessResearch'
import './knowledge-map.js'

type Node = { id: string; name: string; kind: string }
type Graph = { nodes: Node[]; edges: unknown[]; total_nodes: number }
type Matches = { matches: Node[]; total: number }
export default function KnowledgeMap({ revision }: { revision: number }) {
  const [focus, setFocus] = useState('')
  const [value, setValue] = useState('')
  const [query, setQuery] = useState('')
  const { data, error } = useResearch<Graph>(
    'knowledge-graph' + (focus ? '?focus=' + encodeURIComponent(focus) : ''),
    revision,
  )
  const found = useResearch<Matches>(
    query ? 'knowledge-graph?q=' + encodeURIComponent(query) : '',
    revision,
  )
  const host = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!data || !host.current) return
    const map = document.createElement(
      'harkness-knowledge-map',
    ) as HTMLElement & { model: Graph }
    map.model = data
    host.current.replaceChildren(map)
    return () => map.remove()
  }, [data])
  return (
    <section>
      <Feedback loading={!data} error={error} />
      {data && data.total_nodes > data.nodes.length && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            setQuery(value.trim())
          }}
        >
          <label className="bb-desk-field">
            Search the complete graph
            <input
              type="search"
              value={value}
              onChange={(e) => setValue(e.target.value)}
            />
          </label>
          <button className="bb-research-button" type="submit">
            Search
          </button>
          {found.data && found.data.total > found.data.matches.length && (
            <small>Showing the first {found.data.matches.length} of {found.data.total} matches. Refine your search to see others.</small>
          )}
          {found.error && <p role="alert">{found.error}</p>}
          {found.data &&
            (found.data.matches.length ? (
              found.data.matches.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => {
                    setFocus(n.id)
                    setQuery('')
                    setValue('')
                  }}
                >
                  {n.name} · {n.kind}
                </button>
              ))
            ) : (
              <small>No matches</small>
            ))}
        </form>
      )}
      <div ref={host} />
    </section>
  )
}
