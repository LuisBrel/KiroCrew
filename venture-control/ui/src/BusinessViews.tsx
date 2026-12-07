import { useCallback, useEffect, useRef, useState } from 'react'
import { useAppApi, useChatLauncher } from '@kirocrew/app-sdk'
import { Badge } from '@kirocrew/app-sdk/ui'
import { CALENDAR_WINDOWS, CHANNELS, CHANNEL_LABELS, DRAFT_STATE_LABELS, FILES_NOTE, HEALTH_LABELS, KIND_LABELS, MARK_PATH, SEND_NOTE, STAGE_LABELS, byDate, draftPath, healthVariant, linkHref, markBody, normalizeView, parseView, summaryLine, viewFailure, viewPath, viewState, viewText } from './business-views.mjs'

type Row = Record<string, any>
type State = { status: string; reason: string; data: Row | null }
type Setup = { onSetup?: () => void }
const buttonClass = 'rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50'
const inputClass = 'rounded-lg border border-border bg-bg px-3 py-2 text-text'
// States that mean the Business folder is not ready, as opposed to a passing outage.
const NOT_READY = ['unconfigured', 'blocked']

/** One GET of a view (or the one POST of a mark), reduced to a fixed state; never throws. */
export async function readView(api: any, view: string, path: string, init?: Row): Promise<State> {
  try {
    const response = await api.raw(path, { method: 'GET', cache: 'no-store', ...(init || {}) })
    const value = parseView(await response.text())
    return value === null ? viewFailure({ status: response.status }) : normalizeView(view, value)
  } catch (error) {
    return viewFailure(error)
  }
}

function useView(view: string, path: string) {
  const api = useAppApi(), generation = useRef(0)
  const [state, setState] = useState<State>(() => viewState('loading'))
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision((v) => v + 1), [])
  useEffect(() => {
    const id = ++generation.current
    setState(viewState('loading'))
    void readView(api, view, path).then((value) => { if (id === generation.current) setState(value) })
    return () => { ++generation.current }
  }, [api, view, path, revision])
  return { state, refresh }
}

function NotReady({ text, onSetup }: { text: string; onSetup?: () => void }) {
  return <div className="space-y-2 rounded-lg border border-warn p-4 text-sm" role="status">
    <p className="font-medium">{text}</p>
    <ol className="list-decimal space-y-1 pl-5 text-muted">
      <li>Make a folder for your business files, outside every code repository.</li>
      <li>In KiroCrew's chat folders, set it as the work folder of the Venture folder.</li>
      <li>Come back here and press Refresh.</li>
    </ol>
    {onSetup ? <button type="button" className={buttonClass} onClick={onSetup}>Go to Workspace setup</button> : null}
  </div>
}

function Head({ title, view, state, refresh, onSetup, children }: { title: string; view: string; state: State; refresh: () => void; onSetup?: () => void; children?: any }) {
  const text = viewText(view, state)
  const notReady = NOT_READY.includes(state.status)
  return <div className="space-y-2">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xl font-semibold">{title}</h2>
      <div className="flex flex-wrap items-center gap-2">{children}<button type="button" className={buttonClass} onClick={refresh}>Refresh</button></div>
    </div>
    <p className="text-sm text-muted">{FILES_NOTE}</p>
    {notReady ? <NotReady text={text} onSetup={onSetup} /> : <div role="status" aria-live="polite" className="text-sm">{state.status === 'live' ? summaryLine(view, state.data) : text}</div>}
    {state.data?.problems?.length ? <details className="text-xs text-muted">
      <summary className="cursor-pointer">{state.data.problems.length} files could not be read</summary>
      <ul className="mt-1 space-y-0.5">{state.data.problems.map((p: Row, i: number) => <li key={i}><code>{p.file}</code>: {p.problem}</li>)}</ul>
    </details> : null}
    {state.data?.truncated ? <p className="text-xs text-muted">Not every file was read: the folder is larger than one read allows.</p> : null}
  </div>
}

export function PipelineView({ onSetup }: Setup) {
  const { openChat } = useChatLauncher()
  const { state, refresh } = useView('pipeline', viewPath('pipeline'))
  const data = state.data
  return <section aria-label="Pipeline board" className="space-y-5">
    <Head title="Pipeline" view="pipeline" state={state} refresh={refresh} onSetup={onSetup}>
      <button type="button" className={buttonClass} onClick={() => openChat({
        agent: 'venture-control-conductor',
        folder: 'Venture/Conductor',
        prompt: 'Help me find or triage leads into ~/Business/Pipeline/leads/ using lead-finding and sales-pipeline.'
      })}>Find / triage leads in chat</button>
    </Head>
    {data?.overdue?.length ? <div className="rounded-lg border border-warn p-3">
      <h3 className="font-semibold">Overdue</h3>
      <ul className="mt-2 space-y-1 text-sm">{data.overdue.map((o: Row, i: number) => <li key={i}><span className="font-mono text-xs">{o.date}</span> {o.what} <span className="text-xs text-muted">({o.file})</span></li>)}</ul>
    </div> : null}
    {data ? <div className="overflow-x-auto"><div className="flex gap-3 pb-2">
      {data.stages.map((column: Row) => <div key={column.stage} className="w-56 shrink-0 rounded-lg border border-border p-2">
        <div className="mb-2 flex items-center justify-between text-sm font-semibold"><span>{STAGE_LABELS[column.stage] || column.stage}</span><span className="text-muted">{column.leads.length}</span></div>
        <div className="space-y-2">{column.leads.map((lead: Row) => <div key={lead.file} className="rounded-md border border-border p-2 text-xs">
          <div className="font-medium">{lead.business_name || lead.lead}</div>
          <div className="text-muted">{[lead.country, lead.sector, lead.score != null ? 'score ' + lead.score : null].filter(Boolean).join(' · ')}</div>
          {lead.next_task ? <div className="mt-1">Next: {lead.next_task.task || 'task'} by {lead.next_task.due}</div> : null}
          {lead.overdue_tasks ? <div className="mt-1"><Badge variant="warn">{lead.overdue_tasks} overdue</Badge></div> : null}
          {lead.delete_after ? <div className="mt-1 text-muted">Delete after {lead.delete_after}{lead.delete_due ? <> <Badge variant="warn">due</Badge></> : null}</div> : null}
        </div>)}</div>
      </div>)}
    </div></div> : null}
    {data ? <div>
      <h3 className="text-lg font-semibold">Clients</h3>
      <p className="text-xs text-muted">{data.stage_note}</p>
      <div className="mt-2 grid gap-2 md:grid-cols-2">{data.clients.map((c: Row) => <div key={c.client} className="rounded-lg border border-border p-3 text-sm">
        <div className="flex items-center justify-between gap-2"><span className="font-medium">{c.name || c.client}</span><Badge variant="muted">{c.stage ? STAGE_LABELS[c.stage] || c.stage : 'no client.json'}</Badge></div>
        <div className="text-xs text-muted">{[c.client, c.country, c.status].filter(Boolean).join(' · ')}</div>
        <ul className="mt-2 space-y-0.5 text-xs">{c.projects.map((p: Row) => <li key={p.project}>{p.title || p.project}: {p.status || 'status unknown'}{p.target_date ? ', target ' + p.target_date : ''}{p.overdue ? <> <Badge variant="warn">overdue</Badge></> : null}</li>)}</ul>
        <div className="mt-2 text-xs">{c.open_invoices} open invoices{c.overdue_invoices.length ? ', ' + c.overdue_invoices.length + ' overdue' : ''}</div>
      </div>)}</div>
    </div> : null}
  </section>
}

export function ApprovalsView({ onSetup }: Setup) {
  const api = useAppApi()
  const [sent, setSent] = useState(false)
  const { state, refresh } = useView('approvals', viewPath('approvals', { sent }))
  const [open, setOpen] = useState<State | null>(null)
  const [channel, setChannel] = useState('email')
  const [busy, setBusy] = useState(false), [notice, setNotice] = useState('')
  const show = useCallback(async (file: string) => {
    setNotice(''); setOpen(viewState('loading'))
    setOpen(await readView(api, 'draft', draftPath(file)))
  }, [api])
  const setMark = useCallback(async (mark: string) => {
    const draft = open?.data
    if (!draft || busy) return
    setBusy(true); setNotice('')
    try {
      const body = markBody(draft.file, draft.sha256, mark, mark === 'sent' ? channel : undefined)
      const result = await readView(api, 'mark', MARK_PATH, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      if (result.status === 'marked') {
        setNotice(mark === 'sent' ? 'Marked sent' + (result.data?.sent_log_line ? ', and one line added to the client\'s sent log.' : '.') : 'Marked approved. Send it yourself, then mark it sent.')
        refresh(); setOpen(await readView(api, 'draft', draftPath(draft.file)))
      } else setNotice('Not marked: ' + viewText('mark', result))
    } catch (error) {
      setNotice('Not marked: ' + (error instanceof Error ? error.message : 'the request failed'))
    } finally { setBusy(false) }
  }, [api, open, channel, busy, refresh])
  const data = state.data, draft = open?.data
  return <section aria-label="Approvals inbox" className="space-y-5">
    <Head title="Approvals" view="approvals" state={state} refresh={refresh} onSetup={onSetup}>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={sent} onChange={(e) => setSent(e.target.checked)} />Show sent</label>
    </Head>
    <p className="text-sm font-medium" role="note">{SEND_NOTE}</p>
    {data?.drafts?.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm">
      <caption className="sr-only">Drafts in the Business folder</caption>
      <thead><tr className="border-b border-border text-xs text-muted"><th scope="col" className="p-2">Draft</th><th scope="col" className="p-2">Where</th><th scope="col" className="p-2">State</th><th scope="col" className="p-2"><span className="sr-only">Open</span></th></tr></thead>
      <tbody>{data.drafts.map((d: Row) => <tr key={d.file} className="border-b border-border align-top">
        <td className="p-2"><div className="font-medium">{d.title}</div><div className="text-xs text-muted">{d.first_line}</div></td>
        <td className="p-2 text-xs"><div>{d.area}</div><div className="break-all text-muted">{d.name}</div></td>
        <td className="p-2">
          <Badge variant={d.state === 'changed' ? 'warn' : d.state === 'approved' ? 'ok' : 'muted'}>{DRAFT_STATE_LABELS[d.state] || d.state}</Badge>
          {d.approved_on ? <div className="text-xs text-muted">approved {d.approved_on}</div> : null}
          {d.sent_on ? <div className="text-xs text-muted">sent {d.sent_on} ({CHANNEL_LABELS[d.channel] || d.channel})</div> : null}
          {d.edited_after_sent ? <div><Badge variant="warn">edited after it was sent</Badge></div> : null}
        </td>
        <td className="p-2"><button type="button" className={buttonClass} aria-label={'Read ' + d.title} onClick={() => void show(d.file)}>Read</button></td>
      </tr>)}</tbody>
    </table></div> : null}
    {open ? <div className="space-y-3 rounded-lg border border-border p-4">
      {draft ? <>
        <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-semibold">{draft.title}</h3><Badge variant="muted">{DRAFT_STATE_LABELS[draft.state] || draft.state}</Badge></div>
        <div className="break-all text-xs text-muted">{draft.file} · fingerprint {draft.sha256.slice(0, 12)}</div>
        <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-md border border-border p-3 text-sm">{draft.text}</pre>
        <div className="flex flex-wrap items-center gap-2">
          {draft.state === 'waiting' || draft.state === 'changed' ? <button type="button" className={buttonClass} disabled={busy} onClick={() => void setMark('approved')}>Mark approved</button> : null}
          {draft.state === 'approved' ? <>
            <label className="text-sm">Sent by <select className={inputClass} value={channel} onChange={(e) => setChannel(e.target.value)}>{CHANNELS.map((c: string) => <option key={c} value={c}>{CHANNEL_LABELS[c]}</option>)}</select></label>
            <button type="button" className={buttonClass} disabled={busy} onClick={() => void setMark('sent')}>I sent it: mark sent</button>
          </> : null}
          <button type="button" className={buttonClass} onClick={() => setOpen(null)}>Close</button>
        </div>
      </> : <p role="status" className="text-sm">{viewText('draft', open)}</p>}
      {notice ? <p role="status" aria-live="polite" className="text-sm">{notice}</p> : null}
    </div> : null}
  </section>
}

export function CalendarView({ onSetup }: Setup) {
  const [days, setDays] = useState(90)
  const { state, refresh } = useView('calendar', viewPath('calendar', { days }))
  const data = state.data
  return <section aria-label="Calendar" className="space-y-5">
    <Head title="Calendar" view="calendar" state={state} refresh={refresh} onSetup={onSetup}>
      <label className="text-sm">Window <select className={inputClass} value={days} onChange={(e) => setDays(Number(e.target.value))}>{CALENDAR_WINDOWS.map((d: number) => <option key={d} value={d}>{d} days</option>)}</select></label>
    </Head>
    {data ? <div className="space-y-3">{byDate(data.items).map((group: Row) => <div key={group.date} className="rounded-lg border border-border p-3">
      <div className="font-mono text-sm font-semibold">{group.date}</div>
      <ul className="mt-1 space-y-1 text-sm">{group.items.map((item: Row, i: number) => <li key={i} className="flex flex-wrap items-center gap-2">
        <Badge variant={item.overdue ? 'warn' : 'muted'}>{KIND_LABELS[item.kind] || item.kind}{item.overdue ? ', overdue' : ''}</Badge>
        <span>{item.what}</span>
        {item.rule ? <span className="text-xs text-muted">rule {item.rule}</span> : null}
        <span className="break-all text-xs text-muted">{item.file}</span>
      </li>)}</ul>
    </div>)}</div> : null}
  </section>
}

export function LibraryView({ onSetup }: Setup) {
  const { state, refresh } = useView('library', viewPath('library'))
  const data = state.data
  return <section aria-label="Library viewer" className="space-y-5">
    <Head title="Library" view="library" state={state} refresh={refresh} onSetup={onSetup} />
    {data?.source_note ? <p className="text-sm font-medium" role="note">{data.source_note}</p> : null}
    {data?.business_folder ? <p className="text-xs text-muted">{data.business_folder}</p> : null}
    {data ? <p className="text-xs text-muted">{data.check_note}</p> : null}
    {data?.entries?.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm">
      <caption className="sr-only">Rules library entries</caption>
      <thead><tr className="border-b border-border text-xs text-muted"><th scope="col" className="p-2">Entry</th><th scope="col" className="p-2">Status</th><th scope="col" className="p-2">Checked</th><th scope="col" className="p-2">Next check</th><th scope="col" className="p-2">Link health</th><th scope="col" className="p-2">Official</th></tr></thead>
      <tbody>{data.entries.map((e: Row) => <tr key={e.file} className="border-b border-border align-top">
        <td className="p-2">
          <div className="font-mono text-xs">{e.id}</div>
          <div className="text-xs text-muted">{e.layer} · {e.topic}</div>
          <details className="text-xs"><summary className="cursor-pointer">Rule</summary><p className="mt-1">{e.rule}</p>{e.ask_a_professional ? <p className="mt-1 text-muted">Ask a professional: {e.ask_a_professional}</p> : null}</details>
        </td>
        <td className="p-2 text-xs">{e.status}</td>
        <td className="p-2 font-mono text-xs">{e.checked || 'never'}</td>
        <td className="p-2 font-mono text-xs">{e.next_check || 'none'}</td>
        <td className="p-2"><Badge variant={healthVariant(e.health)}>{HEALTH_LABELS[e.health] || e.health}</Badge><div className="text-xs text-muted">{e.health_text}</div></td>
        <td className="p-2 text-xs">{e.official.length ? e.official.map((u: string) => <div key={u}>{linkHref(u) ? <a className="break-all underline" href={linkHref(u)!} target="_blank" rel="noopener noreferrer">{u}</a> : <span className="break-all">{u}</span>}</div>) : 'none'}{e.to_verify ? <div className="text-muted">{e.to_verify} to verify</div> : null}</td>
      </tr>)}</tbody>
    </table></div> : null}
    {data?.watch_list?.rows?.length ? <div>
      <h3 className="text-lg font-semibold">Watch list</h3>
      <div className="overflow-x-auto"><table className="w-full text-left text-xs">
        <thead><tr className="border-b border-border text-muted">{data.watch_list.header.map((h: string, i: number) => <th scope="col" key={i} className="p-2">{h}</th>)}</tr></thead>
        <tbody>{data.watch_list.rows.map((row: string[], i: number) => <tr key={i} className="border-b border-border align-top">{row.map((cell: string, j: number) => <td key={j} className="p-2">{cell}</td>)}</tr>)}</tbody>
      </table></div>
    </div> : null}
  </section>
}
