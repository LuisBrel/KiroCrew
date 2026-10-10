import { useAppApi, useNavBadge } from '@kirocrew/app-sdk'
import { Badge, Btn, Card, CardTitle, EmptyState, PageHeader, StatCard } from '@kirocrew/app-sdk/ui'
import { useCallback, useEffect, useMemo, useState } from 'react'

const API = '/apps/aws-operations/api'

type Finding = {
  id: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  service: string
  title: string
  detail: string
  resource?: string
}

type Plan = {
  type: string
  status: string
  remainingAmount: number
  unit: string
  expirationDate: string | null
}

type Budget = {
  name: string
  type: string
  timeUnit: string
  limitAmount: number
  actualAmount: number
  unit: string
  percentUsed: number | null
  subscriberCount: number | null
  notifications: Array<{
    type: string
    comparison: string
    threshold: number
    thresholdType: string
    state: string
    subscriberCount: number | null
  }>
}

type AccessKey = {
  user: string
  status: string
  createdAt: string | null
  ageDays: number | null
}

type RecentEvent = {
  time: string | null
  name: string
  source: string
  user: string
  identityType: string
  readOnly: boolean | null
  resources: string[]
}

type Report = {
  state?: string
  account?: string
  profile: string
  region: string
  generatedAt: string | null
  attentionCount: number | null
  findings: Finding[]
  inventory: Record<string, number>
  plan?: Plan | null
  budgets?: Budget[]
  accessKeys?: AccessKey[]
  recentEvents?: RecentEvent[]
  coverage: Array<{ service: string; status: string }>
  limitations: string[]
}

const severityBadge: Record<Finding['severity'], 'danger' | 'warn' | 'muted'> = {
  critical: 'danger',
  high: 'danger',
  medium: 'warn',
  low: 'muted',
  info: 'muted',
}

function formatKey(value: string): string {
  return value.replace(/([a-z])([A-Z])/g, '$1 $2').replace(/^./, (letter) => letter.toUpperCase())
}

function formatMoney(amount: number | undefined, unit = 'USD'): string {
  if (amount === undefined) return '-'
  try {
    return new Intl.NumberFormat(undefined, { style: 'currency', currency: unit, maximumFractionDigits: 2 }).format(amount)
  } catch {
    // A usage budget's unit (for example GB) is not an ISO currency code.
    return `${new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(amount)} ${unit}`
  }
}

function formatDate(value: string | null | undefined): string {
  return value ? new Date(value).toLocaleString() : 'Unavailable'
}

export default function AwsOperations() {
  const api = useAppApi()
  const setBadge = useNavBadge()
  const [report, setReport] = useState<Report | null>(null)
  const [loading, setLoading] = useState(true)
  const [scanning, setScanning] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async (refresh = false) => {
    refresh ? setScanning(true) : setLoading(true)
    setError('')
    try {
      const payload = refresh ? await api.post(`${API}/scan`, {}) : await api.get(`${API}/report`)
      setReport(payload as Report)
    } catch (_error) {
      setError(refresh
        ? 'The read-only AWS scan is unavailable. No account change was attempted.'
        : 'The saved AWS report is unavailable. No scan was requested.')
    } finally {
      setLoading(false)
      setScanning(false)
    }
  }, [api])

  useEffect(() => { void load(false) }, [load])
  useEffect(() => {
    setBadge(report?.state === 'current' && report.attentionCount ? String(report.attentionCount) : null)
    return () => setBadge(null)
  }, [report?.attentionCount, report?.state, setBadge])

  const inventoryTotal = useMemo(
    () => Object.values(report?.inventory || {}).reduce((total, value) => total + value, 0),
    [report?.inventory],
  )
  const incomplete = report?.coverage.filter((item) => item.status === 'unavailable').length || 0
  const oldestKey = Math.max(-1, ...(report?.accessKeys || []).map((key) => key.ageDays ?? -1))
  const topBudget = (report?.budgets || []).reduce<Budget | null>((top, budget) => (!top || budget.actualAmount > top.actualAmount ? budget : top), null)
  const hasScan = Boolean(report?.generatedAt)

  return (
    <div className="mx-auto max-w-6xl space-y-5 p-5 md:p-8">
      <PageHeader
        title="AWS Operations"
        subtitle="User-requested read-only posture and exposure checks for the account and Regions in the app settings"
        actions={<Btn onClick={() => void load(true)} disabled={scanning}>{scanning ? 'Scanning...' : 'Scan now'}</Btn>}
      />

      {report?.state === 'stale' && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-text" role="status">
          This saved report is over 24 hours old. Its findings and totals may have changed. Select Scan now to check again.
        </div>
      )}
      {report?.state === 'not_scanned' && (
        <div className="rounded-xl border border-border bg-bg-elevated p-4 text-sm text-muted" role="status">
          No AWS scan has completed. Select Scan now to request a read-only check.
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Attention" value={hasScan ? report?.attentionCount ?? '-' : '-'} detail={report?.state === 'stale' ? 'Saved result over 24 hours old' : 'Findings from the last scan'} />
        <StatCard label="Credits remaining" value={report?.plan ? formatMoney(report.plan.remainingAmount, report.plan.unit) : '-'} detail={report?.plan ? `${report.plan.type} / ${report.plan.status}` : 'Free Plan readback unavailable'} />
        <StatCard label="Budget spend" value={hasScan && topBudget ? formatMoney(topBudget.actualAmount, topBudget.unit) : '-'} detail={`highest of ${report?.budgets?.length || 0} monitored budget(s); budgets overlap, so they are not summed`} />
        <StatCard label="Oldest access key" value={oldestKey >= 0 ? `${oldestKey}d` : '-'} detail="Metadata only; no key IDs or secrets" />
      </div>

      <Card className="overflow-hidden border-l-4 border-l-emerald-500">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Financial boundary</CardTitle>
            <p className="mt-1 text-sm text-muted">Free Plan and AWS Budgets metadata. Cost Explorer is never queried.</p>
          </div>
          {report?.plan && <Badge variant={report.plan.type === 'FREE' && report.plan.status === 'ACTIVE' ? 'ok' : 'danger'}>{report.plan.type} / {report.plan.status}</Badge>}
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-[0.8fr_1.2fr]">
          <div className="rounded-xl border border-border bg-bg-elevated p-4">
            <div className="text-xs font-semibold uppercase tracking-wide text-muted">Remaining credits</div>
            <div className="mt-2 text-3xl font-semibold text-text">{report?.plan ? formatMoney(report.plan.remainingAmount, report.plan.unit) : '-'}</div>
            <div className="mt-2 text-xs text-muted">Expires {formatDate(report?.plan?.expirationDate)}</div>
          </div>
          <div className="grid gap-2">
            {(report?.budgets || []).map((budget) => (
              <div key={budget.name} className="rounded-xl border border-border p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-text">{budget.name}</span>
                  <Badge variant={budget.subscriberCount === null ? 'warn' : budget.subscriberCount > 0 ? 'ok' : 'danger'}>{budget.subscriberCount ?? '?'} recipient(s)</Badge>
                </div>
                <div className="mt-2 text-sm text-muted">
                  {formatMoney(budget.actualAmount, budget.unit)} of {formatMoney(budget.limitAmount, budget.unit)} used
                  {budget.percentUsed !== null ? ` (${budget.percentUsed}%)` : ''}
                </div>
                <div className="mt-2 text-xs text-muted">{budget.notifications.length} threshold notification(s) / {budget.timeUnit.toLowerCase()}</div>
              </div>
            ))}
            {hasScan && (report?.budgets || []).length === 0 && <p className="text-sm text-muted">No AWS Budget metadata was returned.</p>}
          </div>
        </div>
      </Card>

      <Card className="overflow-hidden border-l-4 border-l-amber-500">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Attention! ({hasScan ? report?.attentionCount ?? 0 : '-'})</CardTitle>
            <p className="mt-1 text-sm text-muted">User-requested metadata checks. Paid services are never enabled.</p>
          </div>
          <div className="flex gap-2">
            <Badge variant={report?.state === 'current' ? 'ok' : 'warn'}>{report?.profile || 'profile not set'}</Badge>
            <Badge variant="muted">{report?.region || 'Region not set'}</Badge>
          </div>
        </div>

        {loading && <div className="mt-5 text-sm text-muted">Loading the latest cached report...</div>}
        {error && <div className="mt-5 rounded-lg border border-danger/30 bg-danger/5 p-4 text-sm text-danger">{error}</div>}
        {!loading && !error && report?.state === 'current' && report.findings.length === 0 && (
          <div className="mt-5"><EmptyState title="No actionable findings" description="No issue was found in the checks that completed. This is not a complete security guarantee." /></div>
        )}
        {!loading && report?.findings.length ? (
          <div className="mt-5 grid gap-3">
            {report.findings.map((finding, index) => (
              <div key={`${finding.id}:${finding.resource || ''}:${index}`} className="rounded-xl border border-border bg-bg-elevated p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={severityBadge[finding.severity]}>{finding.severity}</Badge>
                  <span className="text-xs font-semibold uppercase tracking-wide text-muted">{finding.service}</span>
                  {finding.resource && <span className="font-mono text-xs text-muted">{finding.resource}</span>}
                </div>
                <div className="mt-2 font-semibold text-text">{finding.title}</div>
                <p className="mt-1 text-sm leading-relaxed text-muted">{finding.detail}</p>
              </div>
            ))}
          </div>
        ) : null}
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardTitle>Regional inventory</CardTitle>
          <div className="mt-4 grid grid-cols-2 gap-2">
            {Object.entries(report?.inventory || {}).map(([key, value]) => (
              <div key={key} className="rounded-lg border border-border p-3">
                <div className="text-xl font-semibold text-text">{value}</div>
                <div className="mt-1 text-xs text-muted">{formatKey(key)}</div>
              </div>
            ))}
            {report && Object.keys(report.inventory).length === 0 && <p className="text-sm text-muted">No inventory readback yet.</p>}
          </div>
        </Card>
        <Card>
          <CardTitle>Coverage</CardTitle>
          <div className="mt-4 flex flex-wrap gap-2">
            {(report?.coverage || []).map((item) => (
              <Badge key={item.service} variant={item.status === 'unavailable' ? 'warn' : item.status === 'checked' ? 'ok' : 'muted'}>
                {item.service}: {item.status}
              </Badge>
            ))}
            {report && report.coverage.length === 0 && <p className="text-sm text-muted">No service checks completed.</p>}
          </div>
          <div className="mt-5 space-y-2 border-t border-border pt-4">
            {(report?.limitations || []).map((item) => <p key={item} className="text-xs leading-relaxed text-muted">{item}</p>)}
          </div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardTitle>Credential age</CardTitle>
          <p className="mt-1 text-xs text-muted">IAM metadata only. Access-key identifiers and secrets are excluded.</p>
          <div className="mt-4 grid gap-2">
            {(report?.accessKeys || []).map((key, index) => (
              <div key={`${key.user}:${index}`} className="flex items-center justify-between gap-3 rounded-lg border border-border p-3">
                <div>
                  <div className="font-semibold text-text">{key.user}</div>
                  <div className="mt-1 text-xs text-muted">Created {formatDate(key.createdAt)}</div>
                </div>
                <Badge variant={key.status === 'Active' && (key.ageDays ?? 0) >= 90 ? 'danger' : 'ok'}>{key.ageDays ?? '?'} days / {key.status}</Badge>
              </div>
            ))}
            {report && (report.accessKeys || []).length === 0 && <p className="text-sm text-muted">No access-key metadata was returned.</p>}
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between gap-3">
            <CardTitle>Recent management activity</CardTitle>
            <Badge variant="muted">CloudTrail Event History</Badge>
          </div>
          <p className="mt-1 text-xs text-muted">Latest 20 sanitized regional events. Raw event payloads are never returned.</p>
          <div className="mt-4 max-h-96 space-y-2 overflow-auto pr-1">
            {(report?.recentEvents || []).map((event, index) => (
              <div key={`${event.time}:${event.name}:${index}`} className="rounded-lg border border-border p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-text">{event.name}</span>
                  <Badge variant={event.readOnly === false ? 'warn' : 'muted'}>{event.readOnly === false ? 'write event' : event.readOnly === true ? 'read event' : 'unknown'}</Badge>
                </div>
                <div className="mt-1 text-xs text-muted">{event.source} / {event.user} / {formatDate(event.time)}</div>
                {event.resources.length > 0 && <div className="mt-1 truncate font-mono text-xs text-muted">{event.resources.join(', ')}</div>}
              </div>
            ))}
            {hasScan && (report?.recentEvents || []).length === 0 && <p className="text-sm text-muted">No recent regional management events were returned.</p>}
          </div>
        </Card>
      </div>

      <div className="text-xs text-muted">
        {report?.generatedAt ? `Last scan: ${new Date(report.generatedAt).toLocaleString()}` : 'No authenticated scan has completed.'}
        {report?.account ? ` Account: ${report.account}` : ''}
        {report ? ` Inventory: ${inventoryTotal}. Coverage gaps: ${incomplete}.` : ''}
      </div>
    </div>
  )
}
