import { useAppApi, useChatLauncher } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, EmptyState, PageHeader, SegmentedControl } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { API, type FusionStatus, type OverviewPayload } from './api'
import { BENDER_CSS } from './benderStyles'
import BenchmarksTab from './views/BenchmarksTab'
import LibraryTab from './views/LibraryTab'
import OverviewTab from './views/OverviewTab'
import StorageTab from './views/StorageTab'
import WeightLabTab from './views/WeightLabTab'

type Tab = 'overview' | 'benchmarks' | 'weightlab' | 'library' | 'storage'

export default function BenderBench() {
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

  const refresh = useCallback(async () => {
    try {
      const next = await apiRef.current.get<OverviewPayload>(`${API}/overview`)
      setOverview(next)
      try { setFusion(await apiRef.current.get<FusionStatus>(`${API}/fusion/status`)) } catch { setFusion(null) }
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
  const lockOp = (overview?.worker as any)?.kernel_lock?.op

  return (
    <div className="bb-root">
      <style>{BENDER_CSS}</style>
      <PageHeader
        title={`AI Research Bench${overview?.project?.name ? ` · ${overview.project.name}` : ''}`}
        subtitle="Apple Silicon MLX Weight-Space Programming, 15-Suite Ground-Truth Evaluator & Dossier Vault"
        actions={
          <div className="bb-row">
            <Badge variant={workerOnline ? 'ok' : 'muted'}>
              {workerOnline ? `MLX Worker :${overview?.worker?.port}` : 'MLX Worker offline (disk mode)'}
            </Badge>
            <Badge variant={lockBusy ? 'warn' : 'muted'}>
              {lockBusy ? `Kernel Busy · ${lockOp || 'op'}` : 'Kernel Idle'}
            </Badge>
            <Badge variant={fusion?.metal_lease ? 'warn' : 'muted'}>Metal Lease · {fusion?.metal_lease ? 'held' : 'unknown'}</Badge>
            <Badge variant={fusion?.services?.harkness_studio?.status === 'online' ? 'ok' : 'muted'}>Harkness :8420 · {fusion?.services?.harkness_studio?.status ?? 'unknown'}</Badge>
            <a className="bb-link" href="http://127.0.0.1:8420" target="_blank" rel="noopener noreferrer">Open Harkness Studio ↗</a>
            {lastSynced && <span className="bb-mono bb-muted">Synced {lastSynced}</span>}
            <Btn onClick={() => void refresh()} disabled={!!busy}>Refresh</Btn>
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

      {error && (
        <Card>
          <Badge variant="warn">error</Badge> {error}
        </Card>
      )}

      <SegmentedControl
        value={tab}
        onChange={(v) => setTab(v as Tab)}
        segments={[
          { key: 'overview', label: 'Overview & Swarm' },
          { key: 'benchmarks', label: 'Benchmarks & Traces' },
          { key: 'weightlab', label: 'Weight Lab' },
          { key: 'library', label: 'Library & Reports' },
          { key: 'storage', label: 'Storage & Health' },
        ]}
      />

      {!overview ? (
        <EmptyState title="Loading Bender-Bench workspace" description="Reading consolidated engine state via KiroCrew gateway." />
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
          {tab === 'benchmarks' && <BenchmarksTab activeProject={overview.active_project} workerOnline={workerOnline} />}
          {tab === 'weightlab' && <WeightLabTab workerOnline={workerOnline} onOpenStorage={() => setTab('storage')} />}
          {tab === 'library' && <LibraryTab />}
          {tab === 'storage' && <StorageTab />}
        </>
      )}
    </div>
  )
}
