import { Archive, ArchiveRestore, ChevronDown, Columns2, FolderOpen, PauseCircle, SlidersHorizontal } from 'lucide-react'
import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn } from '@kirocrew/app-sdk/ui'
import { useEffect, useRef, useState } from 'react'
import { API, campaignScore, lifecycleLabels, type CampaignLifecycle, type CampaignComparison, type ProjectSummary } from '../api'

const COMPARE_KEY = 'arb_compare_campaigns'
const COMPARE_LIMIT = 4

interface ComparedCampaign { profile: ProjectSummary; comparison: CampaignComparison }

interface Props {
  active: string
  projects: ProjectSummary[]
  switching: boolean
  disabled: boolean
  onLifecycle: (status: CampaignLifecycle) => void
  onSelect: (id: string) => void
}

function readComparison(): string[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(COMPARE_KEY) || '[]')
    return Array.isArray(saved) ? [...new Set(saved.filter((item): item is string => typeof item === 'string'))].slice(0, COMPARE_LIMIT) : []
  } catch {
    return []
  }
}

export default function CampaignSwitcher({ active, projects, switching, disabled, onSelect, onLifecycle }: Props) {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState(readComparison)
  const [comparing, setComparing] = useState(false)
  const [retry, setRetry] = useState(0)
  const [manage, setManage] = useState(false)
  const [comparison, setComparison] = useState<{ key: string; data?: ComparedCampaign[]; error?: string }>()
  const picker = useRef<HTMLDetailsElement>(null)
  const search = useRef<HTMLInputElement>(null)
  const summary = useRef<HTMLElement>(null)
  const activeCampaign = projects.find(project => project.id === active)
  const selectedIds = selected.filter(id => projects.some(project => project.id === id))
  const comparisonQuery = new URLSearchParams(selectedIds.map(id => ['project', id])).toString()
  const filter = query.trim().toLowerCase()
  const matches = projects.filter(project => `${project.name} ${project.id}`.toLowerCase().includes(filter))

  const groups = [
    { label: 'Current campaigns', projects: matches.filter(project => !project.lifecycle_status || project.lifecycle_status === 'active') },
    { label: 'Campaign history', projects: matches.filter(project => project.lifecycle_status && project.lifecycle_status !== 'active') },
  ]

  useEffect(() => {
    if (!comparing || !comparisonQuery || selectedIds.length < 2) return
    let alive = true
    void apiRef.current.get<{ campaigns: ComparedCampaign[] }>(`${API}/projects/compare?${comparisonQuery}`).then(
      result => { if (alive) setComparison({ key: comparisonQuery, data: result.campaigns }) },
      err => { if (alive) setComparison({ key: comparisonQuery, error: err instanceof Error ? err.message : String(err) }) },
    )
    return () => { alive = false }
  }, [comparing, comparisonQuery, selectedIds.length, retry])

  function toggleComparison(id: string) {
    setSelected(current => {
      const available = current.filter(value => projects.some(project => project.id === value))
      const next = available.includes(id) ? available.filter(value => value !== id) : [...available, id].slice(0, COMPARE_LIMIT)
      try { localStorage.setItem(COMPARE_KEY, JSON.stringify(next)) } catch { /* optional preference */ }
      return next
    })
  }

  function closePicker() {
    if (picker.current) picker.current.open = false
    summary.current?.focus()
  }

  return (
    <section className="bb-campaign" aria-label="Campaign workspace">
      <div className="bb-campaign-heading">
        <details ref={picker} className="bb-campaign-picker" onToggle={event => {
          if (event.currentTarget.open) search.current?.focus()
        }} onKeyDown={event => { if (event.key === 'Escape' && picker.current?.open) closePicker() }}>
          <summary ref={summary}>
            <span className="bb-campaign-title"><FolderOpen size={22} strokeWidth={1.6} aria-hidden="true" /><span>
              <span className="bb-campaign-label">Research campaign</span>
              <strong>{activeCampaign?.name || 'Choose a campaign'}</strong>
            </span></span>
            <span className="bb-campaign-trigger">{switching ? 'Switching…' : 'Switch campaign'} <ChevronDown size={15} aria-hidden="true"/></span>
          </summary>
          <div className="bb-campaign-menu">
            <div className="bb-between">
              <input ref={search} className="bb-input" type="search" placeholder="Search campaigns…" aria-label="Search campaigns" value={query} onChange={event => setQuery(event.target.value)} />
              <span className="bb-muted">Select a campaign to open it. Check up to {COMPARE_LIMIT} to compare.</span>
            </div>
            {matches.length ? groups.filter(group => group.projects.length > 0).map(group => <section key={group.label}>
              {groups[1].projects.length > 0 && <h3 className="bb-campaign-group-title">{group.label}</h3>}
              <ul className="bb-campaign-choices" aria-label={group.label}>
              {group.projects.map(project => (
                <li key={project.id}>
                  <button className="bb-campaign-option" type="button" aria-current={active === project.id ? 'true' : undefined}
                    disabled={disabled || active === project.id} onClick={() => { onSelect(project.id); setQuery(''); closePicker() }}>
                    <strong>{project.name}</strong>
                    {project.lifecycle_status && project.lifecycle_status !== 'active' && <span>{lifecycleLabels[project.lifecycle_status]}</span>}
                    <span className="bb-muted">{active === project.id ? 'Current campaign' : `${project.scorecards_count} evaluation files`}</span>
                  </button>
                  <label className="bb-campaign-check">
                    <input type="checkbox" aria-label={`Compare ${project.name}`} value={project.id} checked={selectedIds.includes(project.id)}
                      disabled={selectedIds.length >= COMPARE_LIMIT && !selectedIds.includes(project.id)} onChange={() => toggleComparison(project.id)} />
                    <span>Compare</span>
                  </label>
                </li>
              ))}
            </ul></section>) : <p className="bb-muted">No campaigns match your search.</p>}
          </div>
        </details>
        <Btn onClick={() => {
          if (selectedIds.length < 2 && picker.current) { picker.current.open = true; search.current?.focus(); return }
          setComparing(value => !value)
        }}>
          <Columns2 size={15} aria-hidden="true" />
          {comparing && selectedIds.length >= 2 ? 'Hide comparison' : 'Compare campaigns'}{selectedIds.length ? ` (${selectedIds.length})` : ''}
        </Btn>
        <button type="button" className="bb-tool" disabled={!activeCampaign} aria-expanded={manage} onClick={() => setManage(v => !v)}><SlidersHorizontal size={15} aria-hidden="true" />Manage</button>
      </div>
      {activeCampaign?.lifecycle_status && activeCampaign.lifecycle_status !== 'active' && !manage && <p className="bb-feedback">{lifecycleLabels[activeCampaign.lifecycle_status]} · Historical evidence is available.</p>}
      {manage && activeCampaign && <section className="bb-manage" aria-label="Campaign lifecycle">
        <div><h3>{activeCampaign.name}</h3><span className="bb-muted">{activeCampaign.lifecycle_status ? lifecycleLabels[activeCampaign.lifecycle_status] : 'Lifecycle unavailable'}{activeCampaign.status_updated_at ? ' · ' + new Date(activeCampaign.status_updated_at).toLocaleString() : ''}</span></div>
        <p>Deprecating or requesting an archive pauses new swarm launches. You can still read this campaign’s files and restore its active status.</p>
        <div className="bb-row">
          {activeCampaign.lifecycle_status !== 'deprecated' && <Btn disabled={disabled || !activeCampaign.lifecycle_status} onClick={() => onLifecycle('deprecated')}><PauseCircle size={15} aria-hidden="true" />Deprecate</Btn>}
          {activeCampaign.lifecycle_status !== 'archive_requested' && <Btn disabled={disabled || !activeCampaign.lifecycle_status} onClick={() => onLifecycle('archive_requested')}><Archive size={15} aria-hidden="true" />Request archive</Btn>}
          {activeCampaign.lifecycle_status !== 'active' && <Btn disabled={disabled || !activeCampaign.lifecycle_status} onClick={() => onLifecycle('active')}><ArchiveRestore size={15} aria-hidden="true" />Restore active status</Btn>}
        </div>
      </section>}
      {comparing && selectedIds.length >= 2 && (
        <section className="bb-campaign-comparison" aria-label="Campaign comparison">
          {comparison?.key !== comparisonQuery ? <p role="status">Loading campaign comparison…</p>
            : comparison.error ? <div role="alert">{comparison.error} <Btn onClick={() => { setComparison(undefined); setRetry(value => value + 1) }}>Retry comparison</Btn></div>
            : (comparison.data ?? []).map(({ profile, comparison: scores }) => (
                <article className="bb-campaign-compare-card" key={profile.id}>
                  <h3>{profile.name}</h3>
                  <div className="bb-row">
                    <Badge variant="muted">{profile.generation_count} generations</Badge>
                    <Badge variant="muted">{profile.scorecards_count} evaluation files</Badge>
                  </div>
                  {profile.model_ids.length > 0 && <p className="bb-muted">{profile.model_ids.join(' · ')}</p>}
                  {scores.rows.length ? <details>
                    <summary>Scores ({scores.rows.length})</summary>
                    <dl>
                      {scores.rows.map(row => <div key={row.suite}>
                        <dt>{row.suite}</dt><dd>{row.grade_note || `${campaignScore(row.base)} → ${campaignScore(row.champion)}`}</dd>
                      </div>)}
                    </dl>
                    <span className="bb-muted">{scores.source}</span>
                  </details> : <p className="bb-muted">No comparison scores recorded.</p>}
                </article>
              ))}
        </section>
      )}
    </section>
  )
}
