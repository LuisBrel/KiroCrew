import { Activity, BookOpen, ChevronDown, FlaskConical, HardDrive, Layers3, LayoutDashboard, Moon, PanelRightClose, PanelRightOpen, RefreshCw, Sun } from 'lucide-react'
import { useAppApi } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, EmptyState } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, lifecycleLabels, type CampaignLifecycle, type Json, type FusionStatus, type OverviewPayload } from './api'
import { BENDER_CSS } from './benderStyles'
import { CAMPAIGN_CSS } from './campaignStyles'
import CampaignSwitcher from './components/CampaignSwitcher'
import AssistantDrawer, { type AssistantProvider } from './components/AssistantDrawer'
import BenchmarksTab from './views/BenchmarksTab'
import LibraryTab from './views/LibraryTab'
import OverviewTab from './views/OverviewTab'
import HarknessResearchTab from './views/HarknessResearchTab'
import ResearchTab from './views/ResearchTab'
import StorageTab from './views/StorageTab'
import WeightLabTab from './views/WeightLabTab'

const SECTIONS = [
  { label: 'Workspace', icon: LayoutDashboard, views: ['overview', 'research', 'harkness'] },
  { label: 'Experiments', icon: FlaskConical, views: ['benchmarks', 'weightlab'] },
  { label: 'Library', icon: BookOpen, views: ['library'] },
  { label: 'Storage', icon: HardDrive, views: ['storage'] },
] as const
type Tab = typeof SECTIONS[number]['views'][number]
const VIEW_LABELS: Record<Tab, string> = {
  overview: 'Overview', research: 'Research directions', harkness: 'Harkness research', benchmarks: 'Benchmarks',
  weightlab: 'Weight Lab', library: 'Library', storage: 'Storage',
}

export default function AIResearchBench() {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const assistantButton = useRef<HTMLButtonElement>(null)
  const [tab, setTab] = useState<Tab>('overview')
  const section = SECTIONS.find(item => item.views.some(view => view === tab))!
  const [overview, setOverview] = useState<OverviewPayload | null>(null)
  const [fusion, setFusion] = useState<FusionStatus | null>(null)
  const [lastSynced, setLastSynced] = useState<string>('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [actionNotice, setActionNotice] = useState('')
  const [actionError, setActionError] = useState<string | null>(null)
  const [overviewRefresh, setOverviewRefresh] = useState(0)
  const refreshVersion = useRef(0)
  const refreshing = useRef(false)
  const selecting = useRef(false)
  const [cliOpen, setCliOpen] = useState(false)
  const [provider, setProvider] = useState<AssistantProvider>('harkness')
  const [notebookOpen, setNotebookOpen] = useState(false)
  const [draftRequest, setDraftRequest] = useState<{ id: number; text: string }>()
  const [healthOpen, setHealthOpen] = useState(false)
  const closeHarkness = useCallback(() => { setCliOpen(false); assistantButton.current?.focus() }, [])
  const openHarknessDraft = useCallback((text: string) => {
    setProvider('harkness')
    setNotebookOpen(false)
    setDraftRequest(previous => ({ id: (previous?.id ?? 0) + 1, text }))
    setCliOpen(true)
  }, [])
  const [theme, setTheme] = useState<'pearl' | 'night'>(() => {
    try {
      return localStorage.getItem('arb_theme') === 'night' ? 'night' : 'pearl'
    } catch {
      return 'pearl'
    }
  })

  function toggleTheme() {
    setTheme((prev) => {
      const next = prev === 'pearl' ? 'night' : 'pearl'
      try {
        localStorage.setItem('arb_theme', next)
      } catch {
        // ignore storage restrictions
      }
      return next
    })
  }

  const refresh = useCallback(async (project?: string) => {
    const version = ++refreshVersion.current
    refreshing.current = true
    const api = apiRef.current
    const [next, services] = await Promise.allSettled([
      api.get<OverviewPayload>(`${API}/overview${project ? `?project=${encodeURIComponent(project)}` : ''}`),
      api.get<FusionStatus>(`${API}/fusion/status`),
    ])
    if (version !== refreshVersion.current) return
    refreshing.current = false
    setFusion(services.status === 'fulfilled' ? services.value : null)
    if (next.status === 'fulfilled') {
      setOverview(next.value)
      setLastSynced(new Date().toLocaleTimeString([], { hour12: false }))
      setError(null)
      return true
    } else {
      setError(next.reason instanceof Error ? next.reason.message : String(next.reason))
      return false
    }
  }, [])

  useEffect(() => {
    void refresh()
    const refreshWhenVisible = () => { if (!document.hidden && !refreshing.current && !selecting.current) void refresh() }
    const timer = window.setInterval(refreshWhenVisible, 5000)
    document.addEventListener('visibilitychange', refreshWhenVisible)
    return () => {
      window.clearInterval(timer)
      document.removeEventListener('visibilitychange', refreshWhenVisible)
      refreshVersion.current++
      refreshing.current = false
    }
  }, [refresh])

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'j') {
        if (e.target instanceof Element && e.target !== document.body && !e.target.closest('.bb-root')) return
        e.preventDefault()
        e.stopImmediatePropagation()
        if (cliOpen) closeHarkness()
        else setCliOpen(true)
      }
    }
    window.addEventListener('keydown', onKey, true)
    return () => window.removeEventListener('keydown', onKey, true)
  }, [cliOpen, closeHarkness])

  async function selectProject(projectId: string) {
    if (selecting.current || projectId === overview?.active_project) return
    selecting.current = true
    refreshVersion.current++
    refreshing.current = false
    setBusy('project')
    setActionError(null)
    setActionNotice('')
    try {
      const selected = await api.post<{ active_project: string }>(`${API}/projects/select`, { project_id: projectId })
      if (selected.active_project !== projectId) throw new Error('The requested campaign could not be selected.')
      if (await refresh(projectId)) setOverviewRefresh(value => value + 1)
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err))
    } finally {
      selecting.current = false
      setBusy('')
    }
  }

  async function controlAction(resource: 'worker' | 'swarm', action: 'start' | 'stop') {
    if (busy || (resource === 'worker' && action === 'stop' && workerStopBlocked)) return
    const project = overview?.active_project
    if (resource === 'swarm' && !project) return
    setBusy(`${resource}:${action}`)
    setActionError(null)
    setActionNotice('')
    try {
      const result = await api.post<Json>(`${API}/${resource}/${action}`, resource === 'swarm' ? { project_id: project } : {})
      if (result?.ok === false || result?.error) throw new Error(result.error || result.message || result.status)
      const status = result?.message || result?.status?.replace(/_/g, ' ')
      if (!status) throw new Error('The operation returned no status. Refresh the workspace to check its state.')
      setActionNotice(`${resource === 'worker' ? 'MLX worker' : 'Campaign swarm'} · ${status}${result.pid ? ` · PID ${result.pid}` : ''}`)
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err))
    } finally {
      await refresh(project)
      setBusy('')
    }
  }

  async function updateLifecycle(status: CampaignLifecycle) {
    const project = overview?.active_project
    if (!project || busy) return
    setBusy('lifecycle')
    setActionError(null)
    setActionNotice('')
    try {
      const result = await api.post<Json>(`${API}/projects/lifecycle`, { project, status })
      if (result?.ok !== true || result.project !== project || result.lifecycle_status !== status) throw new Error(result?.error || 'The campaign update was not confirmed.')
      setActionNotice(`${overview.project?.name || project} · ${lifecycleLabels[status]}`)
      await refresh(project)
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err))
    } finally { setBusy('') }
  }

  const workerOnline = overview?.worker?.state === 'online'
  const lockBusy = overview?.worker.kernel_lock?.busy
  const workerStopBlocked = Boolean(lockBusy || fusion?.metal_lease || overview?.worker.swarm_running || overview?.live_swarm.is_running)
  const leaseLabel = fusion === null ? 'unknown' : fusion.metal_lease ? 'held' : 'idle'
  const studioStatus = fusion?.services?.harkness_studio?.status ?? 'unknown'
  const harknessEnabled = fusion?.harkness_workbench_enabled !== false
  const activeProvider = provider.startsWith('harkness') && !harknessEnabled ? 'antigravity' : provider
  const mlxDaemonStatus = fusion?.services?.mlx_daemon?.status ?? 'unknown'
  const omlxStatus = fusion?.local_models?.status ?? 'unknown'

  return (
    <div className="bb-root" data-theme={theme}>
      <style>{BENDER_CSS + CAMPAIGN_CSS}</style>
      <div className="bb-shell" data-assistant-open={cliOpen}>
        <div className="bb-main">
          <header className="bb-app-header">
            <div className="bb-brand"><span className="bb-app-mark"><Layers3 size={23} strokeWidth={1.6} aria-hidden="true" /></span><h1>AI Research Bench</h1></div>
            <div className="bb-row bb-header-tools">
              <div className="bb-utility-group" role="group" aria-label="Workspace tools">
                <button type="button" className="bb-tool" aria-label="Services" title="Platform services and leases" aria-controls="bb-platform-health" aria-expanded={healthOpen} onClick={() => setHealthOpen(v => !v)}>
                  <Activity size={16} aria-hidden="true" /><span className="bb-services-label">Services</span><ChevronDown size={12} aria-hidden="true" />
                </button>
                <button type="button" className="bb-tool bb-icon-tool" aria-label={theme === 'pearl' ? 'Switch to Night theme' : 'Switch to Pearl theme'} title={theme === 'pearl' ? 'Switch to Night theme' : 'Switch to Pearl theme'} onClick={toggleTheme}>
                  {theme === 'pearl' ? <Moon size={16} /> : <Sun size={16} />}
                </button>
                <button type="button" className="bb-tool bb-icon-tool" aria-label="Refresh workspace" title="Refresh workspace" disabled={!!busy} onClick={() => { setOverviewRefresh(value => value + 1); void refresh() }}>
                  <RefreshCw size={16} aria-hidden="true" />
                </button>
              </div>
              <button type="button" ref={assistantButton} className="bb-tool bb-primary-tool" aria-controls="bb-assistant-panel" aria-expanded={cliOpen} title="Toggle assistant panel (⌘/Ctrl J)" onClick={() => setCliOpen(v => !v)}>
                {cliOpen ? <PanelRightClose size={16} aria-hidden="true" /> : <PanelRightOpen size={16} aria-hidden="true" />}Assistant
              </button>
            </div>
          </header>

          {healthOpen && (
            <section id="bb-platform-health" aria-label="Platform services and leases"><Card>
              <div className="bb-between" style={{ marginBottom: 8 }}>
                <strong>Platform Services &amp; Leases</strong>
                {lastSynced && <span className="bb-mono bb-muted">Synced {lastSynced}</span>}
              </div>
              <div className="bb-row">
                <Badge variant={workerOnline ? 'ok' : 'muted'}>MLX Worker :8437 · {overview?.worker?.state ?? 'unknown'}</Badge>
                <Badge variant={lockBusy ? 'warn' : 'muted'}>Kernel · {lockBusy == null ? 'unknown' : lockBusy ? 'busy' : 'idle'}</Badge>
                <Badge variant={fusion?.metal_lease ? 'warn' : fusion ? 'ok' : 'muted'}>Metal Lease · {leaseLabel}</Badge>
                {harknessEnabled && <Badge variant={studioStatus === 'online' ? 'ok' : 'muted'}>Harkness :8420 · {studioStatus}</Badge>}
                <Badge variant={omlxStatus === 'online' ? 'ok' : 'muted'}>oMLX :8199 · {omlxStatus}</Badge>
                <Badge variant={mlxDaemonStatus === 'online' ? 'ok' : mlxDaemonStatus === 'port_conflict' ? 'warn' : 'muted'}>
                  MLX Daemon :8000 · {mlxDaemonStatus === 'port_conflict' ? 'port in use by another service' : mlxDaemonStatus}
                </Badge>
              </div>
            </Card></section>
          )}

          {overview && error && (
            <Card>
              <div role="status"><strong>Showing last loaded workspace.</strong> {error}</div>
            </Card>
          )}
          {actionNotice && <div className="bb-feedback bb-between"><span role="status">{actionNotice}</span><Btn onClick={() => setActionNotice('')}>Dismiss</Btn></div>}
          {actionError && <Card><div className="bb-between" role="alert"><span>{actionError}</span><Btn onClick={() => setActionError(null)}>Dismiss</Btn></div></Card>}

          {overview && overview.projects.length > 0 && (
            <CampaignSwitcher active={overview.active_project} projects={overview.projects} switching={busy === 'project'}
              disabled={!!busy} onLifecycle={status => void updateLifecycle(status)} onSelect={id => void selectProject(id)} />
          )}

          <div className="bb-workspace-bar">
            <nav className="bb-workspace-nav" aria-label="Research Bench sections">
              {SECTIONS.map(item => <button type="button" key={item.label} aria-current={section === item ? 'page' : undefined} onClick={() => { if (section !== item) setTab(item.views[0]) }}>
                <item.icon size={17} aria-hidden="true" />{item.label}
              </button>)}
            </nav>
            {section.views.length > 1 && <nav className="bb-view-nav" aria-label={section.label + ' views'}>
              {section.views.map(view => <button type="button" key={view} aria-current={tab === view ? 'page' : undefined} onClick={() => setTab(view)}>{VIEW_LABELS[view]}</button>)}
            </nav>}
          </div>

          {!overview && error ? (
            <Card>
              <EmptyState title="Research Bench is unavailable" subtitle={error} />
              <Btn onClick={() => void refresh()}>Retry</Btn>
            </Card>
          ) : !overview ? (
            <EmptyState
              title="Loading AI Research Bench workspace"
              subtitle="Reading campaign and service status."
            />
          ) : (
            <div className="bb-tab-panel" key={`${tab}:${tab === 'storage' ? 'shared' : overview.active_project}`} aria-busy={busy === 'project' || undefined}>
              {tab === 'overview' && (
                <OverviewTab
                  data={overview}
                  fusion={fusion}
                  busy={busy}
                  refreshKey={overviewRefresh}
                  lastSynced={lastSynced}
                  workerStopBlocked={workerStopBlocked}
                  onWorkerAction={(a) => void controlAction('worker', a)}
                  onSwarmAction={(a) => void controlAction('swarm', a)}
                  onOpenBenchmarks={() => setTab('benchmarks')}
                />
              )}
              {tab === 'benchmarks' && (
                <BenchmarksTab activeProject={overview.active_project} campaignName={overview.project?.name} workerOnline={workerOnline} />
              )}
              {tab === 'harkness' && <HarknessResearchTab enabled={harknessEnabled} discuss={harknessEnabled ? openHarknessDraft : undefined}/>}
              {tab === 'research' && (
                <ResearchTab activeProject={overview.active_project} onOpenLibrary={() => setTab('library')} onOpenHarkness={harknessEnabled ? openHarknessDraft : undefined} />
              )}
              {tab === 'weightlab' && (
                <WeightLabTab activeProject={overview.active_project} workerOnline={workerOnline} onOpenStorage={() => setTab('storage')} />
              )}
              {tab === 'library' && <LibraryTab activeProject={overview.active_project} />}
              {tab === 'storage' && <StorageTab />}
            </div>
          )}
        </div>

        <AssistantDrawer
          campaignName={overview?.project?.name}
          provider={activeProvider} selectProvider={next => { setProvider(next); setNotebookOpen(false) }}
          harknessEnabled={harknessEnabled}
          notebookOpen={notebookOpen}
          onToggleNotebook={() => setNotebookOpen(current => !current)}
          open={cliOpen}
          draftRequest={draftRequest}
          activeProject={overview?.active_project}
          theme={theme}
          onToggleTheme={toggleTheme}
          onClose={closeHarkness}
        />
      </div>
    </div>
  )
}
