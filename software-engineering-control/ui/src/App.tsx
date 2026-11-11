import { useMemo, useState } from 'react'
import { AGENTS, SKILLS } from './generated'

const basename = (p: string) => p.split('/').pop()?.replace(/\.json$/, '') ?? p

export default function SoftwareEngineeringControl() {
  const [query, setQuery] = useState('')
  const agents = useMemo(() => AGENTS.filter(a => a.toLowerCase().includes(query.toLowerCase())), [query])
  const roleCount = AGENTS.filter(a => /-swe\.json$/.test(a)).length

  return (
    <div style={{ padding: 24, fontFamily: 'Arial, Helvetica, sans-serif', color: '#242824', background: '#f7f6f2', minHeight: '100%' }}>
      <header style={{ marginBottom: 20 }}>
        <h1 style={{ margin: 0, fontFamily: 'Georgia, serif', fontSize: 28 }}>Software Engineering Control</h1>
        <p style={{ margin: '6px 0 0', color: '#656b63', fontSize: 14 }}>
          {roleCount} engineering roles · {AGENTS.length} agents · {SKILLS.length} skills. This pack ships no
          dashboard of its own, so this page lists what it registers with Kiro Crew.
        </p>
      </header>

      <input
        value={query}
        onChange={e => setQuery(e.target.value)}
        placeholder="Filter agents…"
        aria-label="Filter agents"
        style={{ width: '100%', maxWidth: 420, padding: '10px 14px', borderRadius: 99, border: '1px solid #dadcd3', background: '#fff', fontSize: 14 }}
      />

      <section style={{ display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', marginTop: 20 }}>
        {agents.map(agent => (
          <article key={agent} style={{ background: '#fff', border: '1px solid #dadcd3', borderRadius: 12, padding: 14 }}>
            <div style={{ fontFamily: 'monospace', fontSize: 12, color: '#506344' }}>{basename(agent)}</div>
            <div style={{ marginTop: 6, fontSize: 13, color: '#656b63', wordBreak: 'break-all' }}>{agent}</div>
          </article>
        ))}
      </section>

      {agents.length === 0 && (
        <p style={{ marginTop: 20, color: '#656b63' }}>No agents match “{query}”.</p>
      )}
    </div>
  )
}
