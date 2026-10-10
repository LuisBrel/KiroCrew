import { useCallback, useEffect, useRef, useState } from 'react'
import { useAppApi } from '@kirocrew/app-sdk'
import { PageHeader } from '@kirocrew/app-sdk/ui'
import ControlOverview from './ControlOverview'
import { artifactHref, failure, parseBody, readback, recordPath } from './native-records.mjs'

type Tab = 'overview' | 'research' | 'finance' | 'delivery' | 'setup'
type Row = Record<string, any>
type Result = { status: string; items: Row[] | null; origin?: string; observed_at?: string;
  reason?: string; error?: string; total?: number | null; truncated?: boolean; scope?: unknown }
const base = '/api/apps/venture-control'
const tabs: Array<{id: Tab; label: string}> = [
  {id:'overview',label:'Overview & agents'}, {id:'research',label:'Research'},
  {id:'finance',label:'Finance'}, {id:'delivery',label:'Tasks & Artifacts'}, {id:'setup',label:'Workspace setup'}]
const inputClass = 'rounded-lg border border-border bg-bg px-3 py-2 text-text w-full'
const buttonClass = 'rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50'

function useRead(path: string | null) {
  const api=useAppApi(), generation=useRef(0)
  const [result,setResult]=useState<Result|null>(null),[error,setError]=useState<string|null>(null)
  const [loading,setLoading]=useState(false),[revision,setRevision]=useState(0)
  const refresh=useCallback(()=>setRevision(v=>v+1),[])
  useEffect(()=>{
    const id=++generation.current, abort=new AbortController()
    setResult(null);setError(null);setLoading(Boolean(path))
    if(path) (async()=>{
      try {
        const response=await api.raw(path,{method:'GET',signal:abort.signal,cache:'no-store'})
        const body=parseBody(response.status,await response.text())
        if(body&&body.status==='rejected') throw new Error(body.error||'Request rejected')
        const value=readback(body) as Result
        if(id===generation.current && !abort.signal.aborted) setResult(value)
      } catch(e) {
        if(id===generation.current && !abort.signal.aborted) setError(e instanceof Error?e.message:'Native read failed')
      } finally {if(id===generation.current && !abort.signal.aborted)setLoading(false)}
    })()
    return ()=>{++generation.current;abort.abort()}
  },[api,path,revision])
  return {result,error,loading,refresh}
}
function ReadStatus({view}:{view:ReturnType<typeof useRead>}) {
  return <div role="status" aria-live="polite" className="my-3 text-sm">
    {view.loading?'Reading native state…':view.error?<span className="text-red-500">Unavailable: {view.error}</span>:
      view.result?<>{view.result.status==='unavailable'?`Unavailable: ${view.result.error||'Native service unavailable'}`:
        view.result.status==='unconfigured'?view.result.reason:
        view.result.status==='empty'?'The native service returned no records in this scope.':
        `${view.result.items?.length ?? 0} native records`}
        {view.result.truncated?' • Bounded page; not the complete inventory.':''}
        {view.result.observed_at?<div className="text-muted text-xs">{view.result.origin} · observed {view.result.observed_at}</div>:null}</>:'Choose a scope to read.'}
  </div>
}
function ArtifactTable({view,onSelect}:{view:ReturnType<typeof useRead>;onSelect?:(slug:string)=>void}) {
  return <><ReadStatus view={view}/>{view.result?.items?.length?<div className="overflow-x-auto"><table className="w-full text-sm text-left">
    <thead><tr><th className="p-2">Artifact</th><th className="p-2">Version</th><th className="p-2">Updated</th><th className="p-2">Source</th></tr></thead>
    <tbody>{view.result.items.map(row=><tr key={row.slug} className="border-t border-border">
      <td className="p-2"><a className="underline" href={artifactHref(row.slug)}>{row.name||row.slug}</a>
        {onSelect&&row.kind==='json'?<button className={buttonClass+' ml-2'} onClick={()=>onSelect!(row.slug)}>Inspect scenario</button>:null}
        <div className="text-xs text-muted">{row.description||'No description supplied'}</div></td>
      <td className="p-2">{row.version??'unknown'}</td><td className="p-2">{row.updated_at??'unknown'}</td><td className="p-2">Native Artifacts</td>
    </tr>)}</tbody></table></div>:null}</>
}
function Research() {
  const [slugText,setSlugText]=useState(''),[slug,setSlug]=useState(''),[source,setSource]=useState(''),[page,setPage]=useState(1)
  const artifacts=useRead(recordPath('artifacts',{module:'research',include_slug:slug}))
  const sources=useRead(recordPath('sources'))
  const knowledge=useRead(source?recordPath('knowledge',{source_id:source,page:String(page)}):null)
  return <section aria-label="Research" className="space-y-5">
    <h2 className="text-xl font-semibold">Research evidence</h2>
    <p className="text-sm text-muted">Reports come from native Artifacts, not a bundled empty register. By default this view reads the <code>venture:research</code> tag. Tags organize records; they do not grant access.</p>
    <form className="flex flex-wrap gap-2 items-end" onSubmit={e=>{e.preventDefault();try{if(slugText)artifactHref(slugText);setSlug(slugText)}catch{setSlug('')}}}>
      <label className="flex-1 min-w-48">Include an existing Artifact by exact slug<input className={inputClass} value={slugText} onChange={e=>setSlugText(e.target.value)} placeholder="Exact saved Artifact slug" pattern="[a-z0-9][a-z0-9-]{0,199}"/></label>
      <button className={buttonClass} type="submit">Read selected Artifact</button><button className={buttonClass} type="button" onClick={artifacts.refresh}>Refresh</button>
    </form><ArtifactTable view={artifacts}/>
    <hr className="border-border"/><h3 className="text-lg font-semibold">Selected Knowledge source</h3>
    <p className="text-sm text-muted">Dashboard-owner readback only. This does not prove agent retrieval or publish anything. Select the intended source explicitly. Presence in Knowledge does not certify a review; this page does not read the separate private learner-memory store.</p>
    <ReadStatus view={sources}/><label>Source<select className={inputClass} value={source} onChange={e=>{setSource(e.target.value);setPage(1)}}>
      <option value="">Select a source — no automatic selection</option>{sources.result?.items?.map(row=><option value={row.id} key={row.id}>{row.name||row.id} ({row.source_type||'unknown type'})</option>)}
    </select></label><ReadStatus view={knowledge}/>
    {source?<div className="flex gap-2 items-center text-sm"><button className={buttonClass} disabled={page<=1||knowledge.loading} onClick={()=>setPage(v=>v-1)}>Previous page</button>
      <span>Page {page}</span><button className={buttonClass} disabled={knowledge.loading||knowledge.result?.total==null||page*50>=knowledge.result.total} onClick={()=>setPage(v=>v+1)}>Next page</button></div>:null}
    <div className="space-y-3">{knowledge.result?.items?.map(row=><article key={row.id} className="rounded-lg border border-border p-3">
      <h4 className="font-semibold">{row.title||row.id}</h4><p className="text-sm whitespace-pre-wrap">{row.summary||'No native summary supplied.'}</p>
      <div className="text-xs text-muted">Item {row.id} · source {row.source_id} · status {row.status||'unknown'}</div>
    </article>)}</div>
  </section>
}
function Finance() {
  const api=useAppApi(), mounted=useRef(true), operation=useRef(0)
  const records=useRead(recordPath('artifacts',{module:'finance'}))
  const [fields,setFields]=useState({name:'',currency:'',opening_cash:'',monthly_revenue:'',monthly_cost:'',months:12,assumptions:'',sources:''})
  const [pending,setPending]=useState(false),[notice,setNotice]=useState(''),[scenario,setScenario]=useState<Row|null>(null)
  useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;++operation.current}},[])
  const change=(key:string,value:string|number)=>setFields(v=>({...v,[key]:value}))
  const submit=async(e:any)=>{
    e.preventDefault();if(pending)return;const op=++operation.current;setPending(true);setNotice('');setScenario(null)
    try {
      const payload={...fields,currency:fields.currency.toUpperCase(),assumptions:fields.assumptions.split('\n').map(x=>x.trim()).filter(Boolean),sources:fields.sources.split('\n').map(x=>x.trim()).filter(Boolean)}
      const response=await api.raw(base+'/records/finance/scenarios',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
      const saved=parseBody(response.status,await response.text())
      const problem=failure(response.ok,response.status,saved,'saved-and-read-back')
      if(mounted.current&&op===operation.current){
        if(problem)setNotice('Not saved: '+problem)
        else{setScenario(saved);setNotice('Native Artifact saved and read back: '+saved.artifact.slug);records.refresh()}
      }
    } catch(e){if(mounted.current&&op===operation.current)setNotice('Not confirmed: '+(e instanceof Error?e.message:'save failed')+'. Check native Artifacts before retrying.')}
    finally{if(mounted.current&&op===operation.current)setPending(false)}
  }
  const inspect=async(slug:string)=>{
    if(pending)return;const op=++operation.current
    setNotice('Reading current scenario version…');setScenario(null)
    try{const r=await api.raw(base+'/records/finance/scenarios/'+encodeURIComponent(slug),{method:'GET'});const value=parseBody(r.status,await r.text());const problem=failure(r.ok,r.status,value,'live');if(mounted.current&&op===operation.current){if(problem)setNotice('Not read: '+problem);else{setScenario(value);setNotice('Read from native Artifact '+slug)}}}catch(e){if(mounted.current&&op===operation.current)setNotice(e instanceof Error?e.message:'Read failed')}
  }
  return <section aria-label="Finance" className="space-y-5"><h2 className="text-xl font-semibold">Finance scenarios</h2>
    <p className="text-sm text-muted">Live, versioned native Artifacts. Forecasts remain separate from actuals. No bank access, commitment, purchase or payment is performed.</p>
    <button className={buttonClass} onClick={records.refresh}>Refresh native scenarios</button><ArtifactTable view={records} onSelect={inspect}/>
    <details className="rounded-lg border border-border p-4"><summary className="font-semibold cursor-pointer">Create a bounded cash-flow scenario</summary>
    <form onSubmit={submit} className="grid gap-3 mt-4 sm:grid-cols-2">
      <label>Scenario name<input required maxLength={160} className={inputClass} value={fields.name} onChange={e=>change('name',e.target.value)}/></label>
      <label>Currency (explicit code)<input required pattern="[A-Za-z]{3}" maxLength={3} className={inputClass} value={fields.currency} onChange={e=>change('currency',e.target.value)}/></label>
      {([['opening_cash','Opening cash'],['monthly_revenue','Monthly revenue'],['monthly_cost','Monthly cost']] as const).map(([key,label])=><label key={key}>{label}<input required inputMode="decimal" pattern="(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?" className={inputClass} value={fields[key]} onChange={e=>change(key,e.target.value)}/></label>)}
      <label>Horizon in months<input required type="number" min={1} max={120} className={inputClass} value={fields.months} onChange={e=>change('months',Number(e.target.value))}/></label>
      <label>Assumptions (one per line)<textarea required maxLength={20000} className={inputClass} value={fields.assumptions} onChange={e=>change('assumptions',e.target.value)}/></label>
      <label>Sources, or explicitly labelled owner estimates<textarea required maxLength={20000} className={inputClass} value={fields.sources} onChange={e=>change('sources',e.target.value)}/></label>
      <p className="sm:col-span-2 text-xs text-muted">This saves your entered assumptions and deterministic calculations as a native JSON Artifact. It does not mark them verified or publish them to Knowledge.</p>
      <button disabled={pending} className={buttonClass} type="submit">{pending?'Saving and reading back…':'Save scenario to native Artifacts'}</button>
    </form></details><p role="status" aria-live="polite" className="text-sm">{notice}</p>
    {scenario?.scenario?<div className="rounded-lg border border-border p-4 overflow-x-auto"><h3 className="font-semibold">{scenario.scenario.inputs.name} — forecast, not actuals</h3>
      <p className="text-sm">{scenario.scenario.formula}</p><p className="text-sm">Currency {scenario.scenario.inputs.currency} · Monthly net {scenario.scenario.net_monthly} · Runway {scenario.scenario.runway_months??'not finite under these assumptions'}</p>
      <a className="underline text-sm" href={artifactHref(scenario.artifact.slug)}>Native Artifact {scenario.artifact.slug}, version {scenario.artifact.version}</a>
      <table className="w-full text-sm mt-3"><thead><tr><th>Month</th><th>Revenue</th><th>Cost</th><th>Cash</th></tr></thead><tbody>{scenario.scenario.months.map((r:Row)=><tr key={r.month}><td>{r.month}</td><td>{r.revenue}</td><td>{r.cost}</td><td>{r.cash}</td></tr>)}</tbody></table>
      {scenario.scenario.limitations.map((x:string)=><p key={x} className="text-xs text-muted mt-2">{x}</p>)}</div>:null}
  </section>
}
function Delivery(){
  const [draft,setDraft]=useState(''),[lane,setLane]=useState('')
  const tasks=useRead(lane?recordPath('tasks',{lane}):null)
  const artifacts=useRead(recordPath('artifacts',{module:'all',session:lane}))
  return <section className="space-y-4"><h2 className="text-xl font-semibold">Native Tasks & Artifacts</h2><p className="text-sm text-muted">No second task runner or artifact store. Select an exact native task lane/session for bounded task readback. The lane and artifact-origin session can differ for child runs; verify native identities.</p>
    <form className="flex gap-2" onSubmit={e=>{e.preventDefault();setLane(draft)}}><label className="flex-1">Native lane/session<input className={inputClass} value={draft} onChange={e=>setDraft(e.target.value)} maxLength={256}/></label><button className={buttonClass}>Read scope</button></form>
    <ReadStatus view={tasks}/>{tasks.result?.items?.map((r,i)=><div className="rounded-lg border border-border p-3 text-sm" key={r.task_id||r.id||i}><strong>{r.task_id||r.id}</strong> · {r.state??'unknown'}<p>{r.wait_reason||''}</p><small>Lane: {r.lane} · kind: {r.kind}</small></div>)}
    <h3 className="text-lg font-semibold">Venture-tagged deliverables</h3><ArtifactTable view={artifacts}/>
  </section>
}
function Setup(){return <section className="space-y-4"><h2 className="text-xl font-semibold">One installation, one Sessions root</h2>
  <p>Research and Finance are internal modules of this Venture package. AWS remains the existing shared operator; this installation never creates a duplicate AWS executor.</p>
  <p>The owner setup reuses explicitly selected folder IDs. It does not move your old Venture folder beneath another Venture folder, change ownership, or silently change inherited defaults. Existing chats stay where their identities say they are.</p>
  <a className={buttonClass+' inline-block'} href={base+'/workspace'}>Open native owner folder preview</a>
  <p className="text-sm text-muted">Use Control for new coordinator conversations. A source build, enabled package or displayed folder is not proof of live delegation. Agent capabilities remain individually approved.</p>
</section>}
export default function App(){
  const [tab,setTab]=useState<Tab>('overview')
  return <div className="flex h-full min-h-0 flex-col bg-bg text-text"><PageHeader title="Venture" subtitle="One package · Control, Research, Finance and delivery"/>
    <nav aria-label="Venture departments" className="flex flex-wrap gap-2 px-4 pb-3 border-b border-border">{tabs.map(t=><button key={t.id} aria-current={tab===t.id?'page':undefined} className={buttonClass+(tab===t.id?' bg-bg-hover font-semibold':'')} onClick={()=>setTab(t.id)}>{t.label}</button>)}</nav>
    <div className="flex-1 min-h-0 overflow-auto">{tab==='overview'?<ControlOverview/>:<div className="p-4 sm:p-6">{tab==='research'?<Research/>:tab==='finance'?<Finance/>:tab==='delivery'?<Delivery/>:<Setup/>}</div>}</div>
  </div>
}
