import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useAppApi, useAppInfo, useChatLauncher } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl, StatCard } from '@kirocrew/app-sdk/ui'
import suiteOperatingIndex from '../../company/suite-display-index.v2.json'
import { normalizeAppProjection } from './app-projection.mjs'
import { WEB_PERMISSION_PATH, normalizeWebPermission, webPermissionLine, webPermissionTooltip, withObservedWebCalls } from './web-permission.mjs'
import { WEB_ACTIVITY_PATH, WEB_ACTIVITY_SOURCE, WEB_MASK_NOTICE, normalizeWebActivity, observedWebAnswers, webActivityFailure, webActivityState, webActivitySummary } from './web-activity.mjs'
import { APPLE_TEAM_PATH, appleTeamFailure, appleTeamLine, appleTeamState, appleTeamTooltip, normalizeAppleTeam } from './apple-team.mjs'
import { WEB_SWITCH_PATH, WEB_SWITCH_SCOPE_NOTE, WEB_SWITCH_SESSION_NOTE, markWhileOff, normalizeWebSwitch, webSwitchAvailability, webSwitchBody, webSwitchFailure, webSwitchParse, webSwitchState, webWhileOffSummary } from './web-switch.mjs'

type View = 'company' | 'team' | 'web'
type Readback = 'connecting' | 'materialized' | 'empty' | 'unavailable'

interface DeclaredAgent { agentId: string; departmentId: string; app: string }
interface SuiteOperatingIndex { status: string; agents: DeclaredAgent[] }
interface Department { id: string; name: string; color: string; purpose: string }
interface ProjectedAgent { id: string; name: string; department: string; admission: string; state: string; boundary: string; effect: string }

const suiteIndex = suiteOperatingIndex as unknown as SuiteOperatingIndex
const ventureAgents = suiteIndex.agents.filter((agent) => agent.app === 'venture-control')
export const TOTAL_AGENTS = ventureAgents.length

// Colours are inline hex values: the host's stylesheet has no palette classes for app pages.
const departments: Department[] = [
  { id: 'chief-of-staff', name: 'Control', color: '#8b5cf6', purpose: 'The conductor and the coordinator: plan the work and route it' },
  { id: 'research-opportunity', name: 'Research', color: '#06b6d4', purpose: 'Find and score opportunities, with evidence' },
  { id: 'content-production', name: 'Content production', color: '#f59e0b', purpose: 'Content and production drafts for your review' },
  { id: 'growth-marketing', name: 'Growth & Content', color: '#10b981', purpose: 'Channels and marketing tests; you approve anything public' },
  { id: 'finance', name: 'Finance', color: '#f43f5e', purpose: 'Runway, prices and bookkeeping drafts for your accountant' },
  { id: 'quality-risk', name: 'Quality & Risk', color: '#3b82f6', purpose: 'Draft checks, business incidents, security and privacy; building goes to Software Engineering' },
  { id: 'product-design', name: 'Product & Design', color: '#6366f1', purpose: 'Product goals, user research and design; Apple targets included' },
  { id: 'business-clients', name: 'Business & Clients', color: '#f97316', purpose: 'Client work from scope to handover; contracts and prices stay yours' },
  { id: 'sales', name: 'Sales', color: '#eab308', purpose: 'Qualify leads and draft offers; you set prices and promises' },
  { id: 'customer-success', name: 'Customer Success', color: '#14b8a6', purpose: 'Support replies, help content and account health, as drafts' },
  { id: 'legal-contracts', name: 'Legal & Contracts', color: '#a855f7', purpose: 'Contract drafts for you or a lawyer; never signs or sends' },
  { id: 'operations-admin', name: 'Operations & Admin', color: '#0ea5e9', purpose: 'Tools, access, insurance and company deadlines' },
  { id: 'people-contractors', name: 'People & Contractors', color: '#84cc16', purpose: 'Contractor briefs, onboarding and offboarding' },
  { id: 'data-metrics', name: 'Data & Metrics', color: '#ec4899', purpose: 'Company KPIs and the monthly metrics snapshot' },
  { id: 'library', name: 'Library', color: '#d946ef', purpose: 'The rules library, research records and evidence' },
  { id: 'unassigned', name: 'Other Venture roles', color: '#94a3b8', purpose: 'A role with no department card' },
]
const departmentForAgent = new Map(ventureAgents.map((agent) => [agent.agentId, agent.departmentId || 'unassigned']))
const PROJECTION_PATH = '/apps/venture-control/api/projection'

/** The agents KiroCrew has set up for this app; throws when the answer is missing or malformed. */
export async function readAgents(api: { get: (path: string) => Promise<unknown> }) {
  return normalizeAppProjection(await api.get(PROJECTION_PATH), departmentForAgent)
}

function ventureAgentsFromInstalled(installed: unknown) {
  if (!Array.isArray(installed)) throw new Error('Invalid installed agent list')
  const seen = new Set<string>()
  const agents: ProjectedAgent[] = []
  for (const row of installed) {
    if (!row || typeof row !== 'object' || Array.isArray(row)) continue
    const r = row as Record<string, unknown>
    if (typeof r.filename !== 'string' || !r.filename.startsWith('venture-control--')) continue
    if (typeof r.name !== 'string' || seen.has(r.name)) continue
    const department = departmentForAgent.get(r.name) ?? 'unassigned'
    seen.add(r.name)
    agents.push({ id: `app:venture-control:${r.name}`, name: r.name, department, admission: 'materialized', state: 'unknown', boundary: 'internal', effect: 'unknown' })
  }
  return { status: (agents.length ? 'materialized' : 'empty') as Readback, observedAt: new Date().toISOString(), agents }
}

const ROLE_NAMES: Record<string, string> = { 'venture-control-conductor': 'Venture conductor', 'ux-researcher': 'UX researcher' }
function roleName(id: string) {
  if (ROLE_NAMES[id]) return ROLE_NAMES[id]
  const text = id.split('-').join(' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}
function initials(name: string) { return name.split('-').map((part) => part[0]).join('').slice(0, 3).toUpperCase() }
function time(value: string | null) { return value ? new Date(value).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : 'time unknown' }

function Dot({ color, pulse }: { color: string; pulse?: boolean }) {
  return <span aria-hidden="true" className={'inline-block h-2.5 w-2.5 shrink-0 rounded-full' + (pulse ? ' animate-pulse' : '')} style={{ backgroundColor: color }} />
}

const NOTES: Record<Readback, string> = {
  connecting: 'Reading the agents KiroCrew has set up for this app',
  materialized: 'KiroCrew has set these agents up. Whether one is running right now is not shown here.',
  empty: 'KiroCrew has not set up any Venture agent yet. Workspace setup says what to do.',
  unavailable: 'The agent list could not be read just now. That does not mean there are none.',
}
const TITLES: Record<Readback, string> = {
  connecting: 'Checking the team…',
  materialized: 'Venture agents installed',
  empty: 'No Venture agents installed yet',
  unavailable: 'Agent list not available',
}
const STATUS_DOT: Record<Readback, string> = { connecting: 'var(--info)', materialized: 'var(--ok)', empty: 'var(--warn)', unavailable: 'var(--muted)' }

export default function ControlOverview() {
  const api = useAppApi()
  const info = useAppInfo()
  const { openChat } = useChatLauncher()
  const generation = useRef(0)
  const [view, setView] = useState<View>('company')
  const [readback, setReadback] = useState<Readback>('connecting')
  const [agents, setAgents] = useState<ProjectedAgent[]>([])
  const [observedAt, setObservedAt] = useState<string | null>(null)
  const [webPermission, setWebPermission] = useState(() => normalizeWebPermission(null))
  const [webActivity, setWebActivity] = useState(() => webActivityState('loading'))
  const [webSwitch, setWebSwitch] = useState(() => webSwitchState('loading'))
  const [switchBusy, setSwitchBusy] = useState(false)
  const [switchNotice, setSwitchNotice] = useState('')
  const [appleTeam, setAppleTeam] = useState(() => appleTeamState('loading'))

  const load = useCallback(async () => {
    const token = ++generation.current
    setReadback('connecting')
    // Read on its own: a missing agent list must not hide the web-call answer, nor the reverse.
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
    // KiroCrew Core's own installed-agent list: are the Apple team's conductor and its seven -ap agents there? Read again on every load.
    setAppleTeam(appleTeamState('loading'))
    const installedPromise = api.get(APPLE_TEAM_PATH)
    void installedPromise.then(
      (value) => { if (token === generation.current) setAppleTeam(normalizeAppleTeam(value)) },
      (error) => { if (token === generation.current) setAppleTeam(appleTeamFailure(error)) },
    )
    try {
      const result = await readAgents(api)
      if (token !== generation.current) return
      setAgents(result.agents)
      setObservedAt(result.observedAt)
      setReadback(result.status in NOTES ? result.status : 'unavailable')
    } catch {
      try {
        const fallback = ventureAgentsFromInstalled(await installedPromise)
        if (token !== generation.current) return
        setAgents(fallback.agents)
        setObservedAt(fallback.observedAt)
        setReadback(fallback.status)
      } catch {
        if (token !== generation.current) return
        setAgents([]); setObservedAt(null); setReadback('unavailable')
      }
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

  // Unknown is not zero: while connecting, nothing has been observed yet.
  const unknown = readback === 'unavailable' || readback === 'connecting'
  const installed = useMemo(() => new Set(agents.map((agent) => agent.name)), [agents])
  const departmentCounts = useMemo(() => new Map(departments.map((department) => [department.id, agents.filter((agent) => agent.department === department.id).length])), [agents])
  const team = useMemo(() => departments.map((department) => ({
    department,
    roles: ventureAgents.filter((agent) => (agent.departmentId || 'unassigned') === department.id).map((agent) => agent.agentId),
  })).filter((group) => group.roles.length > 0), [])
  const staffed = team.filter((group) => group.roles.some((role) => installed.has(role))).length
  const webAnswer = useMemo(() => withObservedWebCalls(webPermission, observedWebAnswers(webActivity)), [webPermission, webActivity])
  const webCount = webActivity.status === 'ok' ? webActivity.counts.total : webActivity.status === 'empty' ? 0 : 'unknown'
  const webMarked = useMemo(() => markWhileOff(webActivity, webSwitch.history), [webActivity, webSwitch])
  const webOn = webSwitch.status === 'ok' ? `${webSwitch.roles.filter((row) => row.web).length} of ${webSwitch.roles.length} on` : webSwitch.status === 'loading' ? 'checking' : 'unknown'
  const apple = appleTeam.status === 'present' ? 'present' : appleTeam.status === 'absent' ? 'not present' : appleTeam.reason === 'loading' ? 'checking' : 'unknown'
  const agentCount = unknown ? 'unknown' : `${agents.length} of ${TOTAL_AGENTS}`
  // Some agents installed but not all: amber, the same answer Workspace setup marks as to do.
  const short = readback === 'materialized' && agents.length < TOTAL_AGENTS
  const nav = [{ key: 'company', label: 'Company' }, { key: 'team', label: `Team · ${agentCount}` }, { key: 'web', label: `Web activity · ${webCount}` }]

  return <div className="flex h-full min-h-0 flex-col bg-bg text-text">
    <div className="flex-1 min-h-0 overflow-y-auto px-5 pb-8 pt-4 md:px-6">
      <section className="mb-5 rounded-2xl border border-border bg-bg-hover/40 p-3 shadow-sm" aria-live="polite">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-start gap-3">
            <span className="mt-1.5"><Dot color={short ? 'var(--warn)' : STATUS_DOT[readback]} pulse={readback === 'connecting'} /></span>
            <div className="min-w-0">
              <div className="text-sm font-semibold">{readback === 'materialized' ? `${agents.length} of ${TOTAL_AGENTS} ` + TITLES.materialized : TITLES[readback]}</div>
              <div className="text-[11px] text-muted">{NOTES[readback]} · {info.name} v{info.version}</div>
              <div className="text-[11px] text-muted" title={webPermissionTooltip(webAnswer)}>{webPermissionLine(webAnswer)}<span className="sr-only"> {webPermissionTooltip(webAnswer)}</span></div>
              <div className="text-[11px] text-muted" title={appleTeamTooltip(appleTeam)}>{appleTeamLine(appleTeam)}<span className="sr-only"> {appleTeamTooltip(appleTeam)}</span></div>
            </div>
          </div>
          <div className="flex flex-col items-end gap-1">
            <div className="flex flex-wrap gap-2">
              <Btn onClick={() => void load()}>Refresh</Btn>
              <Btn onClick={() => openChat({})}>Open chat</Btn>
            </div>
            <div className="text-[11px] text-muted">For the Venture conductor, open a chat in the Venture/Conductor folder.</div>
          </div>
        </div>
      </section>

      <div className="mb-5 grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="Agents installed" value={agentCount} accent />
        <StatCard label="Research web" value={webOn} />
        <StatCard label="Apple team" value={apple} />
        <StatCard label="Departments staffed" value={unknown ? 'unknown' : `${staffed} of ${team.length}`} />
      </div>
      <div className="mb-5 overflow-x-auto pb-1"><SegmentedControl segments={nav} value={view} onChange={(value) => setView(value as View)} /></div>

      {view === 'company' && <div className="space-y-5">
        <Card>
          <div className="mb-4">
            <CardTitle>Departments</CardTitle>
            <p className="mt-1 text-[12px] text-muted">Each Venture role belongs to one department. The badge counts how many of its roles KiroCrew has set up.</p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {team.map(({ department, roles }) => <div key={department.id} className="rounded-xl border border-border p-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2"><Dot color={department.color} /><span className="text-sm font-medium">{department.name}</span></div>
                <Badge variant="muted">{unknown ? 'unknown' : `${departmentCounts.get(department.id) || 0} of ${roles.length}`}</Badge>
              </div>
              <p className="mt-2 text-[11px] text-muted">{department.purpose}</p>
            </div>)}
          </div>
        </Card>
        <Card>
          <CardTitle>Good to know</CardTitle>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-[12px] text-muted">
            <li>AWS and code work go to the Software Engineering app; Venture keeps the business side.</li>
            <li>Apple builds go to that app's Apple team when it is present. Signing, notarization, App Store submission and TestFlight stay yours.</li>
            <li>Not shown here: running sessions, model, token use, tool grants, approvals and finished work. KiroCrew shows those on its own pages. The one exception is the research roles' web calls, under Web activity.</li>
            <li>Chat folders sort your chats. They never grant tools, cloud access or private data.</li>
          </ul>
        </Card>
      </div>}

      {view === 'team' && <Card>
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Team</CardTitle>
            <p className="mt-1 text-[12px] text-muted">Every role in this package, by department. Installed means KiroCrew has set the agent up; it does not mean it is running now.</p>
          </div>
          <Badge variant={short ? 'warn' : readback === 'materialized' ? 'ok' : 'muted'}>{agentCount} installed</Badge>
        </div>
        {readback === 'unavailable' ? <p className="mb-3 text-[12px] text-muted" role="note">The agent list could not be read, so no role is marked installed or not installed.</p> : null}
        <div className="space-y-5">
          {team.map(({ department, roles }) => <div key={department.id}>
            <div className="mb-2"><div className="flex items-center gap-2"><Dot color={department.color} /><h3 className="text-sm font-semibold">{department.name}</h3></div><p className="mt-1 text-[11px] text-muted">{department.purpose}</p></div>
            <ul className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
              {roles.map((role) => <li key={role} className="flex items-center gap-3 rounded-xl border border-border p-3">
                <div aria-hidden="true" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-border bg-bg-hover text-xs font-semibold">{initials(role)}</div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{roleName(role)}</div>
                  <div className="truncate font-mono text-[11px] text-muted">{role}</div>
                </div>
                <Badge variant={unknown ? 'muted' : installed.has(role) ? 'ok' : 'warn'}>{unknown ? 'unknown' : installed.has(role) ? 'installed' : 'not installed'}</Badge>
              </li>)}
            </ul>
          </div>)}
        </div>
      </Card>}

      {view === 'web' && <div className="mb-5"><Card>
        <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
          <div><CardTitle>Web switch</CardTitle><p className="mt-1 text-[12px] text-muted">{WEB_SWITCH_SCOPE_NOTE}</p></div>
          <Badge variant={webSwitch.status === 'ok' ? (webSwitch.available ? 'ok' : 'warn') : webSwitch.status === 'loading' ? 'muted' : 'warn'}>{webSwitch.status === 'ok' ? (webSwitch.available ? 'enforced' : 'soft fallback') : webSwitch.status.replace('_', ' ')}</Badge>
        </div>
        <p className="mb-1 text-[11px] font-medium" role="note">{WEB_SWITCH_SESSION_NOTE}</p>
        <p className="mb-3 text-[11px] text-muted">{webSwitchAvailability(webSwitch)}</p>
        {webSwitch.status === 'ok' ? <div className="space-y-2">
          {webSwitch.roles.map((row) => <div key={row.role} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border p-2">
            <div className="min-w-0"><div className="truncate text-sm font-medium">{roleName(row.role)}</div><div className="text-[11px] text-muted">{row.label}</div></div>
            <Btn disabled={switchBusy} aria-label={`${row.web ? 'Turn web off' : 'Turn web on'} for ${row.role}`} onClick={() => void toggleWeb(row.role, !row.web)}>{row.web ? 'Turn web off' : 'Turn web on'}</Btn>
          </div>)}
          <div className="pt-1"><Btn disabled={switchBusy || webSwitch.roles.every((row) => !row.web)} onClick={() => void toggleWeb('all', false)}>Turn all web off</Btn></div>
        </div> : <EmptyState title={webSwitchAvailability(webSwitch)} />}
        {switchNotice && <p className="mt-2 text-[11px] text-muted" role="status">{switchNotice}</p>}
      </Card></div>}

      {view === 'web' && <Card>
        <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Web activity</CardTitle>
            <p className="mt-1 text-[12px] text-muted">{webActivitySummary(webActivity)}</p>
            {webWhileOffSummary(webMarked) && <p className="mt-1 text-[12px] font-medium">{webWhileOffSummary(webMarked)}</p>}
          </div>
          <Badge variant={webActivity.status === 'ok' ? 'ok' : webActivity.status === 'empty' || webActivity.status === 'loading' ? 'muted' : 'warn'}>{webActivity.status === 'ok' ? 'read' : webActivity.status.replace('_', ' ')}</Badge>
        </div>
        <p className="mb-1 text-[11px] text-muted">{WEB_ACTIVITY_SOURCE}</p>
        <p className="mb-3 text-[11px] text-muted" role="note">{WEB_MASK_NOTICE}</p>
        {webMarked.rows.length ? <div className="overflow-x-auto"><table className="w-full text-left text-[12px]">
          <caption className="sr-only">Web calls by the three research roles, newest first</caption>
          <thead><tr className="border-b border-border text-[11px] uppercase tracking-wide text-muted">
            <th scope="col" className="py-2 pr-3 font-medium">Time</th><th scope="col" className="py-2 pr-3 font-medium">Agent</th>
            <th scope="col" className="py-2 pr-3 font-medium">Session</th><th scope="col" className="py-2 pr-3 font-medium">Tool</th>
            <th scope="col" className="py-2 pr-3 font-medium">URL or query</th><th scope="col" className="py-2 font-medium">Result</th>
          </tr></thead>
          <tbody>{webMarked.rows.map((row) => <tr key={row.id} className="border-b border-border align-top">
            <td className="whitespace-nowrap py-2 pr-3">{row.timeLabel}</td>
            <td className="py-2 pr-3">{row.agent}</td>
            <td className="break-all py-2 pr-3 font-mono text-[11px]">{row.session}</td>
            <td className="py-2 pr-3 font-mono text-[11px]">{row.tool}</td>
            <td className="break-all py-2 pr-3 font-mono text-[11px]">{row.target}</td>
            <td className="py-2"><Badge variant={row.variant}>{row.status}</Badge>{row.whileOff && <div className="mt-1"><Badge variant="warn">{row.whileOff}</Badge></div>}</td>
          </tr>)}</tbody>
        </table></div> : <EmptyState title={webActivitySummary(webActivity)} />}
      </Card>}
      <footer className="mt-5 border-t border-border pt-3 text-[10px] text-muted">{observedAt ? `Agent list read at ${time(observedAt)}` : 'Agent list not read yet'} · This page: no outbound calls</footer>
    </div>
  </div>
}
