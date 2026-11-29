import { useAppApi, useChatLauncher } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, EmptyState, PageHeader, SegmentedControl } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, type FusionStatus, type OverviewPayload } from './api'
import { BENDER_CSS } from './benderStyles'
import HarknessDrawer from './components/HarknessDrawer'
import BenchmarksTab from './views/BenchmarksTab'
import LibraryTab from './views/LibraryTab'
import OverviewTab from './views/OverviewTab'
import StorageTab from './views/StorageTab'
import WeightLabTab from './views/WeightLabTab'

type Tab = 'overview' | 'benchmarks' | 'weightlab' | 'library' | 'storage'

export default function AIResearchBench() {
  const api = useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const { openChat } = useChatLauncher()
  const [tab, setTab] = useState<Tab>('overview')
  const [overview, setOverview] = useState<OverviewPayload | null>(null)
  const [fusion, setFusion] = useState<FusionStatus | null>(null)
  const [lastSynced, setLastSynced] = useState<string>('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [cliOpen, setCliOpen] = useState(false)
  const [healthOpen, setHealthOpen] = useState(false)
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

  const refresh = useCallback(async () => {
    try {
      const next = await apiRef.current.get<OverviewPayload>(`${API}/overview`)
      setOverview(next)
      try {
        setFusion(await apiRef.current.get<FusionStatus>(`${API}/fusion/status`))
      } catch {
        setFusion(null)
      }
      setLastSynced(new Date().toLocaleTimeString([], { hour12: false }))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh()
    }, 5000)
    return () => window.clearInterval(timer)
  }, [refresh])

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'j') {
        e.preventDefault()
        setCliOpen((v) => !v)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  async function selectProject(projectId: string) {
    setBusy('project')
    setError(null)
    try {
      await api.post(`${API}/select_project`, { project_id: projectId })
      await refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy('')
    }
  }

  async function workerAction(action: 'start' | 'stop') {
    setBusy(`worker:${action}`)
    setError(null)
    try {
      await api.post(`${API}/worker/${action}`, {})
      await refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy('')
    }
  }

  async function swarmAction(action: 'start' | 'stop') {
    setBusy(`swarm:${action}`)
    setError(null)
    try {
      await api.post(`${API}/swarm/${action}`, {})
      await refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy('')
    }
  }

  const workerOnline = overview?.worker?.state === 'online'
  const lockBusy = Boolean((overview?.worker as any)?.kernel_lock?.busy)
  const leaseLabel = fusion === null ? 'unknown' : fusion.metal_lease ? 'held' : 'idle'
  const studioStatus = fusion?.services?.harkness_studio?.status ?? 'unknown'
  const mlxDaemonStatus = fusion?.services?.mlx_daemon?.status ?? 'unknown'
  const omlxStatus = fusion?.local_models?.status ?? 'unknown'
  const subtitle = overview?.project?.name
    ? `Campaign: ${overview.project.name}`
    : 'Apple Silicon MLX Weight Surgery, Self-Improvement & Research Hub'

  return (
    <div className="bb-root" data-theme={theme}>
      <style>{BENDER_CSS}</style>
      <div className="bb-shell">
        <div className="bb-main">
          <PageHeader
            title="AI Research Bench"
            subtitle={subtitle}
            actions={
              <div className="bb-row">
                <button
                  type="button"
                  className={`bb-chip ${healthOpen ? 'active' : ''}`}
                  onClick={() => setHealthOpen((v) => !v)}
                  aria-expanded={healthOpen}
                >
                  {workerOnline ? 'MLX :8437 Ready' : 'Disk Mode'} · Metal {leaseLabel} {healthOpen ? '▴' : '▾'}
                </button>
                <Btn onClick={toggleTheme}>{theme === 'pearl' ? 'Night' : 'Pearl'}</Btn>
                <Btn onClick={() => void refresh()} disabled={!!busy}>
                  Refresh
                </Btn>
                <Btn onClick={() => setCliOpen((v) => !v)}>
                  {cliOpen ? 'Hide Harkness' : '✦ Harkness'}
                </Btn>
                <Btn
                  primary
                  onClick={() =>
                    openChat({
                      agent: 'ai-research-bench-conductor',
                      folder: 'AI-Research-Bench/Conductor',
                      prompt: 'Summarize the active AI Research Bench campaign, recent verified runs, and storage posture.',
                    })
                  }
                >
                  Ask Conductor
                </Btn>
              </div>
            }
          />

          {healthOpen && (
            <Card>
              <div className="bb-between" style={{ marginBottom: 8 }}>
                <strong>Platform Services &amp; Leases</strong>
                {lastSynced && <span className="bb-mono bb-muted">Synced {lastSynced}</span>}
              </div>
              <div className="bb-row">
                <Badge variant={workerOnline ? 'ok' : 'muted'}>MLX Worker :8437 · {overview?.worker?.state ?? 'unknown'}</Badge>
                <Badge variant={lockBusy ? 'warn' : 'muted'}>Kernel · {lockBusy ? 'busy' : 'idle'}</Badge>
                <Badge variant={fusion?.metal_lease ? 'warn' : fusion ? 'ok' : 'muted'}>Metal Lease · {leaseLabel}</Badge>
                <Badge variant={studioStatus === 'online' ? 'ok' : 'muted'}>Harkness :8420 · {studioStatus}</Badge>
                <Badge variant={omlxStatus === 'online' ? 'ok' : 'muted'}>oMLX :8199 · {omlxStatus}</Badge>
                <Badge variant={mlxDaemonStatus === 'online' ? 'ok' : mlxDaemonStatus === 'port_conflict' ? 'warn' : 'muted'}>
                  MLX Daemon :8000 · {mlxDaemonStatus === 'port_conflict' ? 'port in use (ComfyUI)' : mlxDaemonStatus}
                </Badge>
              </div>
            </Card>
          )}

          {error && (
            <Card>
              <Badge variant="warn">error</Badge> {error}
            </Card>
          )}

          <div className="bb-tabs-scroll">
            <SegmentedControl
              value={tab}
              onChange={(v) => setTab(v as Tab)}
              segments={[
                { key: 'overview', label: 'Overview & Pipelines' },
                { key: 'benchmarks', label: 'Benchmarks & Traces' },
                { key: 'weightlab', label: 'Weight Lab' },
                { key: 'library', label: 'Library & Reports' },
                { key: 'storage', label: 'Storage & Health' },
              ]}
            />
          </div>

          {!overview ? (
            <EmptyState
              title="Loading AI Research Bench workspace"
              description="Reading consolidated engine state via KiroCrew gateway."
            />
          ) : (
            <>
              {tab === 'overview' && (
                <OverviewTab
                  data={overview}
                  fusion={fusion}
                  busy={busy}
                  onSelectProject={(id) => void selectProject(id)}
                  onWorkerAction={(a) => void workerAction(a)}
                  onSwarmAction={(a) => void swarmAction(a)}
                />
              )}
              {tab === 'benchmarks' && (
                <BenchmarksTab activeProject={overview.active_project} workerOnline={workerOnline} />
              )}
              {tab === 'weightlab' && (
                <WeightLabTab workerOnline={workerOnline} onOpenStorage={() => setTab('storage')} />
              )}
              {tab === 'library' && <LibraryTab activeProject={overview.active_project} />}
              {tab === 'storage' && <StorageTab />}
            </>
          )}
        </div>

        <HarknessDrawer
          open={cliOpen}
          activeProject={overview?.active_project}
          onClose={() => setCliOpen(false)}
        />
      </div>
    </div>
  )
}
