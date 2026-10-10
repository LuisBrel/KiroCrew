import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useAppApi, useAppInfo, useChatLauncher } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl, StatCard } from '@kirocrew/app-sdk/ui'
import suiteOperatingIndex from '../../company/suite-display-index.v2.json'
import { normalizeAppProjection } from './app-projection.mjs'
import { WEB_PERMISSION_PATH, normalizeWebPermission, webPermissionLine, webPermissionTooltip, withObservedWebCalls } from './web-permission.mjs'
import { WEB_ACTIVITY_PATH, WEB_ACTIVITY_SOURCE, WEB_MASK_NOTICE, normalizeWebActivity, observedWebAnswers, webActivityFailure, webActivityState, webActivitySummary } from './web-activity.mjs'
import { APPLE_TEAM_PATH, appleTeamFailure, appleTeamLine, appleTeamState, appleTeamTooltip, normalizeAppleTeam } from './apple-team.mjs'
import { WEB_SWITCH_PATH, WEB_SWITCH_SCOPE_NOTE, WEB_SWITCH_SESSION_NOTE, markWhileOff, normalizeWebSwitch, webSwitchAvailability, webSwitchBody, webSwitchFailure, webSwitchParse, webSwitchState, webWhileOffSummary } from './web-switch.mjs'

type View = 'company' | 'agents' | 'blueprints' | 'web'
type Readback = 'connecting' | 'materialized' | 'empty' | 'unavailable'

interface DeclaredAgent { agentId: string; departmentId: string; app: string }
interface SuiteOperatingIndex { status: string; agents: DeclaredAgent[] }
interface Department { id: string; name: string; color: string; purpose: string }
interface ProjectedAgent { id: string; name: string; department: string; admission: string; state: string; boundary: string; effect: string }

const suiteIndex = suiteOperatingIndex as unknown as SuiteOperatingIndex
const departments: Department[] = [
  { id: 'chief-of-staff', name: 'Control', color: 'bg-violet-500', purpose: 'Coordinator folder default' },
  { id: 'research-opportunity', name: 'Research', color: 'bg-cyan-500', purpose: 'Integrated Venture module' },
  { id: 'content-production', name: 'Content production', color: 'bg-amber-400', purpose: 'Venture-owned production roles' },
  { id: 'growth-marketing', name: 'Growth & Content', color: 'bg-emerald-400', purpose: 'Venture-owned growth roles' },
  { id: 'finance', name: 'Finance', color: 'bg-rose-400', purpose: 'Integrated Venture module' },
  { id: 'engineering-platform', name: 'Web & AWS Engineering', color: 'bg-blue-500', purpose: 'Venture-owned engineering roles' },
  { id: 'product-design', name: 'Product & Design', color: 'bg-indigo-400', purpose: 'Venture-owned product, research and design roles' },
  { id: 'apple-platform', name: 'Apple platform', color: 'bg-indigo-400', purpose: 'Venture-owned Apple-platform planning roles' },
  { id: 'apple-ecosystem', name: 'Apple ecosystem', color: 'bg-fuchsia-400', purpose: 'Venture-owned ecosystem roles' },
  { id: 'business-clients', name: 'Business & Clients', color: 'bg-amber-400', purpose: 'Venture-owned business roles' },
  { id: 'sales', name: 'Sales', color: 'bg-amber-400', purpose: 'Venture-owned sales roles' },
  { id: 'customer-success', name: 'Customer Success', color: 'bg-emerald-400', purpose: 'Venture-owned support and account roles' },
  { id: 'legal-contracts', name: 'Legal & Contracts', color: 'bg-violet-500', purpose: 'Drafts for Founder or lawyer review' },
  { id: 'operations-admin', name: 'Operations & Admin', color: 'bg-blue-500', purpose: 'Tools, access, insurance and company deadlines' },
  { id: 'people-contractors', name: 'People & Contractors', color: 'bg-emerald-400', purpose: 'Contractor briefs, onboarding and offboarding' },
  { id: 'data-metrics', name: 'Data & Metrics', color: 'bg-cyan-500', purpose: 'Company KPIs and the monthly metrics snapshot' },
  { id: 'library', name: 'Library', color: 'bg-fuchsia-400', purpose: 'Research records and evidence' },
  { id: 'unassigned', name: 'Other Venture roles', color: 'bg-slate-400', purpose: 'Declared package role without a map card' },
]
const departmentForAgent = new Map(
  suiteIndex.agents.filter((agent) => agent.app === 'venture-control').map((agent) => [agent.agentId, agent.departmentId || 'unassigned']),
)

function initials(name: string) { return name.split('-').map((part) => part[0]).join('').slice(0, 3).toUpperCase() }
function time(value: string | null) { return value ? new Date(value).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : 'time unknown' }

export default function ControlOverview() {
  const api = useAppApi()
  const info = useAppInfo()
  const { openChat } = useChatLauncher()
  const generation = useRef(0)
  const [view, setView] = useState<View>('company')
  const [readback, setReadback] = useState<Readback>('connecting')
  const [agents, setAgents] = useState<ProjectedAgent[]>([])
  const [observedAt, setObservedAt] = useState<string | null>(null)
  const [note, setNote] = useState('Reading this app’s materialized agent projection')
  const [webPermission, setWebPermission] = useState(() => normalizeWebPermission(null))
  const [webActivity, setWebActivity] = useState(() => webActivityState('loading'))
  const [webSwitch, setWebSwitch] = useState(() => webSwitchState('loading'))
  const [switchBusy, setSwitchBusy] = useState(false)
  const [switchNotice, setSwitchNotice] = useState('')
  const [appleTeam, setAppleTeam] = useState(() => appleTeamState('loading'))

  const load = useCallback(async () => {
    const token = ++generation.current
    setReadback('connecting')
    setNote('Reading this app’s materialized agent projection')
    // Read on its own: a missing projection must not hide the web-call answer, nor the reverse.
    setWebPermission(normalizeWebPermission(null))
    void api.get(WEB_PERMISSION_PATH).then(
      (value) => { if (token === generation.current) setWebPermission(normalizeWebPermission(value)) },
      () => { if (token === generation.current) setWebPermission(normalizeWebPermission(null)) },
    )
    // KiroCrew's own owner-only security event log; read again on every load, never stored.
    setWebActivity(webActivityState('loading'))
    void api.get(WEB_ACTIVITY_PATH).then(
      (value) => { if (token === generation.current) setWebActivity(normalizeWebActivity(value)) },
      (error) => { if (token === generation.current) setWebActivity(webActivityFailure(error)) },
    )
    // Venture's own owner-only web switch for the three research roles, with its toggle history.
    setWebSwitch(webSwitchState('loading'))
    void api.get(WEB_SWITCH_PATH).then(
      (value) => { if (token === generation.current) setWebSwitch(normalizeWebSwitch(value)) },
      (error) => { if (token === generation.current) setWebSwitch(webSwitchFailure(error)) },
    )
    // KiroCrew Core's own installed-agent list: is the Apple team app's conductor there? Read again on every load.
    setAppleTeam(appleTeamState('loading'))
    void api.get(APPLE_TEAM_PATH).then(
      (value) => { if (token === generation.current) setAppleTeam(normalizeAppleTeam(value)) },
      (error) => { if (token === generation.current) setAppleTeam(appleTeamFailure(error)) },
    )
    try {
      const result = normalizeAppProjection(await api.get('/apps/venture-control/api/projection'), departmentForAgent)
      if (token !== generation.current) return
      setAgents(result.agents)
      setObservedAt(result.observedAt)
      setReadback(result.status)
      setNote(result.status === 'empty' ? 'No Venture agents are currently materialized.' : 'Materialized app-agent configuration observed; runtime execution remains unknown.')
    } catch {
      if (token !== generation.current) return
      setAgents([])
      setObservedAt(null)
      setReadback('unavailable')
      setNote('Venture app-agent projection is unavailable. This does not mean that zero agents are admitted.')
    }
  }, [api])

  useEffect(() => { void load(); return () => { ++generation.current } }, [load])

  const toggleWeb = useCallback(async (role: string, web: boolean) => {
    setSwitchBusy(true)
    setSwitchNotice('')
    try {
      const response = await api.raw(WEB_SWITCH_PATH, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(webSwitchBody(role, web)) })
      const value = webSwitchParse(await response.text())
      if (response.ok) setWebSwitch(normalizeWebSwitch(value))
      else setSwitchNotice(webSwitchAvailability(webSwitchFailure({ status: response.status })))
    } catch (error) {
      setSwitchNotice(webSwitchAvailability(webSwitchFailure(error)))
    } finally {
      setSwitchBusy(false)
    }
  }, [api])

  const departmentCounts = useMemo(() => new Map(departments.map((department) => [department.id, agents.filter((agent) => agent.department === department.id).length])), [agents])
  const projectedResearch = agents.some((agent) => agent.name === 'research-opportunity-lead')
  const projectedFinance = agents.some((agent) => agent.name === 'finance-lead')
  // Unknown is not zero: while connecting, nothing has been observed yet.
  const unknown = readback === 'unavailable' || readback === 'connecting'
  const webAnswer = useMemo(() => withObservedWebCalls(webPermission, observedWebAnswers(webActivity)), [webPermission, webActivity])
  const webCount = webActivity.status === 'ok' ? webActivity.counts.total : webActivity.status === 'empty' ? 0 : 'unknown'
  const webMarked = useMemo(() => markWhileOff(webActivity, webSwitch.history), [webActivity, webSwitch])
  const nav = [{ key: 'company', label: 'Company' }, { key: 'agents', label: `Agents · ${unknown ? 'unknown' : agents.length}` }, { key: 'blueprints', label: `Blueprints · ${suiteIndex.agents.length}` }, { key: 'web', label: `Web activity · ${webCount}` }]

  return <div className="flex h-full min-h-0 flex-col bg-bg text-text">
    <div className="flex-1 min-h-0 overflow-y-auto px-5 pb-10 md:px-7">
      <section className="mb-5 rounded-2xl border border-border bg-bg-hover/40 p-3 shadow-sm" aria-live="polite">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3"><span className={`h-2.5 w-2.5 shrink-0 rounded-full ${readback === 'materialized' ? 'bg-emerald-400' : readback === 'empty' ? 'bg-amber-400' : readback === 'connecting' ? 'animate-pulse bg-blue-400' : 'bg-slate-400'}`} />
            <div><div className="text-xs font-semibold uppercase tracking-[0.13em]">{readback === 'materialized' ? 'Materialized Venture agents' : readback === 'empty' ? 'Successful empty materialization' : readback === 'connecting' ? 'Connecting' : 'Projection unavailable'}</div><div className="text-[11px] text-muted">{note} · {info.name} v{info.version}</div><div className="text-[11px] text-muted" title={webPermissionTooltip(webAnswer)}>{webPermissionLine(webAnswer)}<span className="sr-only"> {webPermissionTooltip(webAnswer)}</span></div><div className="text-[11px] text-muted" title={appleTeamTooltip(appleTeam)}>{appleTeamLine(appleTeam)}<span className="sr-only"> {appleTeamTooltip(appleTeam)}</span></div></div>
          </div>
          <div className="flex flex-wrap gap-2"><Btn onClick={() => void load()}>Refresh</Btn><Btn onClick={() => openChat({ message: 'Review the current Venture scope and choose the appropriate native folder. Do not infer tool grants, model state, or completed work from the Venture dashboard.' })}>Open KiroCrew chat</Btn></div>
        </div>
      </section>

      <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4"><StatCard label="Materialized agents" value={unknown ? 'unknown' : agents.length} accent /><StatCard label="Research lead" value={unknown ? 'unknown' : projectedResearch ? 'materialized' : 'not materialized'} /><StatCard label="Finance lead" value={unknown ? 'unknown' : projectedFinance ? 'materialized' : 'not materialized'} /><StatCard label="AWS operator" value="unavailable here" /></div>
      <div className="mb-5 overflow-x-auto pb-1"><SegmentedControl segments={nav} value={view} onChange={(value) => setView(value as View)} /></div>

      {view === 'company' && <div className="space-y-5">
        <Card><div className="mb-4"><CardTitle>Venture folder routing</CardTitle><p className="mt-1 text-[12px] text-muted">This readback lists only Venture roles materialized by Core. A folder default is navigation configuration; it does not grant tools, cloud access, private data, or execution authority.</p></div>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{departments.map((department) => <div key={department.id} className="rounded-xl border border-border p-3"><div className="flex items-start justify-between gap-2"><div className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-full ${department.color}`} /><span className="text-sm font-medium">{department.name}</span></div><Badge variant="muted">{unknown ? 'unknown' : departmentCounts.get(department.id) || 0}</Badge></div><p className="mt-2 text-[11px] text-muted">{department.purpose}</p></div>)}</div>
        </Card>
        <Card><div className="mb-3"><CardTitle>AWS & Deployment</CardTitle><p className="mt-1 text-[12px] text-muted">The existing <code>aws-agent</code> belongs to AWS Operations. Core’s app-scoped Venture projection cannot bind or display another app’s agent, so this dashboard reports it as unavailable rather than inventing an admission. Native folder routing remains separate; no AWS call is made.</p></div><Badge variant="warn">cross-app binding unavailable</Badge></Card>
        <Card><div className="mb-3"><CardTitle>What this surface does not expose</CardTitle><p className="text-[12px] text-muted">Events, handoffs, approvals, current task, model, token use, tool grants, and completed work are intentionally unavailable in this projection, except the research roles’ web calls under Web activity. Resolve approvals and execution receipts in KiroCrew’s native surfaces.</p></div></Card>
      </div>}

      {view === 'agents' && <Card><div className="mb-4 flex flex-wrap items-start justify-between gap-3"><div><CardTitle>Materialized Venture roles</CardTitle><p className="mt-1 text-[12px] text-muted">A materialized identity is not proof of runtime availability, tools, or a completed workflow.</p></div><Badge variant={readback === 'materialized' ? 'ok' : 'muted'}>{readback}</Badge></div>
        {agents.length ? <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">{agents.map((agent) => <div key={agent.id} className="rounded-xl border border-border p-3"><div className="flex items-center gap-3"><div className="flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-bg-hover text-xs font-semibold">{initials(agent.name)}</div><div className="min-w-0"><div className="truncate text-sm font-medium">{agent.name}</div><div className="truncate text-[11px] text-muted">{agent.department}</div></div></div><div className="mt-3 flex flex-wrap gap-2"><Badge variant="muted">{agent.admission}</Badge><Badge variant="muted">runtime {agent.state}</Badge><Badge variant="muted">{agent.boundary}</Badge></div></div>)}</div> : <EmptyState title={readback === 'connecting' ? 'Reading the projection…' : readback === 'unavailable' ? 'Projection unavailable; no count is implied' : 'No Venture agents are materialized'} />}
      </Card>}

      {view === 'blueprints' && <Card><div className="mb-4"><CardTitle>Bundled role blueprint</CardTitle><p className="mt-1 text-[12px] text-muted">Package metadata is retained for planning and maps a projected agent only after Core materializes that exact same app-owned identity.</p></div><div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">{suiteIndex.agents.map((agent) => <div key={agent.agentId} className="rounded-xl border border-border p-3 text-sm"><div className="font-medium">{agent.agentId}</div><div className="mt-1 text-[11px] text-muted">{agent.departmentId} · declared package role</div></div>)}</div></Card>}

      {view === 'web' && <div className="mb-5"><Card><div className="mb-3 flex flex-wrap items-start justify-between gap-3"><div><CardTitle>Web switch</CardTitle><p className="mt-1 text-[12px] text-muted">{WEB_SWITCH_SCOPE_NOTE}</p></div><Badge variant={webSwitch.status === 'ok' ? (webSwitch.available ? 'ok' : 'warn') : webSwitch.status === 'loading' ? 'muted' : 'warn'}>{webSwitch.status === 'ok' ? (webSwitch.available ? 'enforced' : 'soft fallback') : webSwitch.status.replace('_', ' ')}</Badge></div>
        <p className="mb-1 text-[11px] font-medium" role="note">{WEB_SWITCH_SESSION_NOTE}</p>
        <p className="mb-3 text-[11px] text-muted">{webSwitchAvailability(webSwitch)}</p>
        {webSwitch.status === 'ok' ? <div className="space-y-2">{webSwitch.roles.map((row) => <div key={row.role} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border p-2"><div className="min-w-0"><div className="truncate text-sm font-medium">{row.role}</div><div className="text-[11px] text-muted">{row.label}</div></div><Btn disabled={switchBusy} aria-label={`${row.web ? 'Turn web off' : 'Turn web on'} for ${row.role}`} onClick={() => void toggleWeb(row.role, !row.web)}>{row.web ? 'Turn web off' : 'Turn web on'}</Btn></div>)}
          <div className="pt-1"><Btn disabled={switchBusy || webSwitch.roles.every((row) => !row.web)} onClick={() => void toggleWeb('all', false)}>Turn all web off</Btn></div></div> : <EmptyState title={webSwitchAvailability(webSwitch)} />}
        {switchNotice && <p className="mt-2 text-[11px] text-muted" role="status">{switchNotice}</p>}
      </Card></div>}

      {view === 'web' && <Card><div className="mb-3 flex flex-wrap items-start justify-between gap-3"><div><CardTitle>Web activity</CardTitle><p className="mt-1 text-[12px] text-muted">{webActivitySummary(webActivity)}</p>{webWhileOffSummary(webMarked) && <p className="mt-1 text-[12px] font-medium">{webWhileOffSummary(webMarked)}</p>}</div><Badge variant={webActivity.status === 'ok' ? 'ok' : webActivity.status === 'empty' || webActivity.status === 'loading' ? 'muted' : 'warn'}>{webActivity.status === 'ok' ? 'read' : webActivity.status.replace('_', ' ')}</Badge></div>
        <p className="mb-1 text-[11px] text-muted">{WEB_ACTIVITY_SOURCE}</p>
        <p className="mb-3 text-[11px] text-muted" role="note">{WEB_MASK_NOTICE}</p>
        {webMarked.rows.length ? <div className="overflow-x-auto"><table className="w-full text-left text-[12px]"><caption className="sr-only">Web calls by the three research roles, newest first</caption><thead><tr className="border-b border-border text-[11px] uppercase tracking-wide text-muted"><th scope="col" className="py-2 pr-3 font-medium">Time</th><th scope="col" className="py-2 pr-3 font-medium">Agent</th><th scope="col" className="py-2 pr-3 font-medium">Session</th><th scope="col" className="py-2 pr-3 font-medium">Tool</th><th scope="col" className="py-2 pr-3 font-medium">URL or query</th><th scope="col" className="py-2 font-medium">Result</th></tr></thead><tbody>{webMarked.rows.map((row) => <tr key={row.id} className="border-b border-border align-top"><td className="whitespace-nowrap py-2 pr-3">{row.timeLabel}</td><td className="py-2 pr-3">{row.agent}</td><td className="break-all py-2 pr-3 font-mono text-[11px]">{row.session}</td><td className="py-2 pr-3 font-mono text-[11px]">{row.tool}</td><td className="break-all py-2 pr-3 font-mono text-[11px]">{row.target}</td><td className="py-2"><Badge variant={row.variant}>{row.status}</Badge>{row.whileOff && <div className="mt-1"><Badge variant="warn">{row.whileOff}</Badge></div>}</td></tr>)}</tbody></table></div> : <EmptyState title={webActivitySummary(webActivity)} />}
      </Card>}
      <footer className="mt-5 border-t border-border pt-3 text-[10px] text-muted">Runtime authority: KiroCrew Core · Projection origin: materialized app-agent configs · Last readback: {time(observedAt)} · External network: disabled · AWS: no cross-app binding</footer>
    </div>
  </div>
}
