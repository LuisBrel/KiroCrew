import { useState } from 'react'
import { RESEARCH_STYLES } from './researchStyles'
import { type Catalog, Feedback, StudioLink, useResearch } from './harknessResearch'
import MarkdownReader from '../components/MarkdownReader'
import PairedEvaluations from './PairedEvaluations'
import ArchitectureGallery from './ArchitectureGallery'
import KnowledgeMap from './KnowledgeMap'

type Topic = {number: number; title: string; purpose: string; status: string; finding: string; remaining: string; study: string
  sources: {label: string; url: string}[]; receipts: {id: string; title: string; sha256: string; command: string}[]}
type Overview = { local_models?: {status: string; resident_routes?: {id: string; state: string}[]}
  adapter_pipeline?: {active?: {adapter_name?: string}; staged?: unknown[]; quarantined?: unknown[]}
  latest_eval_receipt?: {receipt_id: string; reason?: string; verdict?: string; n_samples?: number} }
type Activity = {activity: {status: string; backend?: string; explanation?: string; layers?: unknown[]}}
type MapLayer = {index: number; kind: string; tensors: {name: string}[]}
const tabs = ['Status', 'Research knowledge', 'Graph', 'Architecture', 'Experts', 'Evaluations'] as const
type Tab = typeof tabs[number]

function Status({revision}: {revision: number}) {
  const {data, error} = useResearch<Overview>('overview', revision)
  const receipt = data?.latest_eval_receipt
  return <article className="bb-research-detail"><h3>Runtime and promotion</h3><Feedback error={error} loading={!data} />
    {data && <>
      <dl className="bb-research-phases">
        <div><dt>Local serving</dt><dd>{data.local_models?.status ?? 'Unknown'}</dd></div>
        <div><dt>Active adapter</dt><dd>{data.adapter_pipeline?.active?.adapter_name ?? 'None reported'}</dd></div>
        <div><dt>Adapter queue</dt><dd>{data.adapter_pipeline?.staged?.length ?? 'Unknown'} staged · {data.adapter_pipeline?.quarantined?.length ?? 'Unknown'} quarantined</dd></div>
      </dl>
      <h3>Resident models</h3>
      {data.local_models?.resident_routes?.length ? <ul>{data.local_models.resident_routes.map(item => <li key={item.id}>{item.id} · {item.state}</li>)}</ul> : <p className="bb-muted">No resident model reported.</p>}
      <h3>Latest evaluation receipt</h3>
      {receipt ? <><p>{receipt.verdict ?? 'Verdict unavailable'} · {receipt.n_samples ?? 'Unknown'} samples</p><p>{receipt.reason}</p><small className="bb-muted">{receipt.receipt_id}</small></> : <p className="bb-muted">No receipt reported.</p>}
    </>}
  </article>
}

function Knowledge({revision, discuss}: {revision: number; discuss?: (text: string) => void}) {
  const {data, error} = useResearch<{topics: Topic[]; sha256: string}>('topics', revision)
  const [term, setTerm] = useState('')
  const [number, select] = useState(1)
  const visible = (data?.topics ?? []).filter(item => (item.title + ' ' + item.status + ' ' + item.purpose).toLowerCase().includes(term.trim().toLowerCase()))
  const item = visible.find(item => item.number === number) ?? visible[0]
  return <><Feedback error={error} loading={!data} />{data && <>
    <div className="bb-between"><label className="bb-desk-field">Find a research topic<input type="search" value={term} onChange={event => setTerm(event.target.value)} placeholder="Search title, purpose or status" /></label>
      <span className="bb-muted">{visible.length} of {data.topics.length} topics</span></div>
    {!item ? <p>No topics match this search.</p> : <div className="bb-research-layout">
      <ul className="bb-research-list bb-desk-list">{visible.map(t => <li key={t.number}><button className="bb-research-item" aria-pressed={t.number === item.number} onClick={() => select(t.number)}><strong>{t.title}</strong><span className="bb-muted">{t.status}</span></button></li>)}</ul>
      <article className="bb-research-detail"><h3>{item.title}</h3><p>{item.purpose}</p><dl className="bb-research-findings">
        {[['Implementation status',item.status],['Observed finding',item.finding],['Still to verify',item.remaining],['Study',item.study]].filter(([,v]) => v).map(([k,v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
        {item.sources?.length > 0 && <div><strong>Primary sources</strong><ul>{item.sources.filter(s => /^https?:\/\//i.test(s.url)).map((s,i) => <li key={i}><a href={s.url} target="_blank" rel="noopener noreferrer">{s.label}</a></li>)}</ul></div>}
        {item.receipts?.length > 0 && <details className="bb-research-evidence"><summary>Study receipts ({item.receipts.length})</summary>{item.receipts.map(r => <div key={r.id} className="bb-stack"><strong>{r.title}</strong><code>{r.id}</code>{r.sha256 && <small>SHA-256 · {r.sha256}</small>}{r.command && <code>{r.command}</code>}</div>)}</details>}
        {discuss && <button className="bb-research-button" onClick={() => discuss('Review the evidence for '+item.title+'.\n'+item.finding+'\nOpen question: '+item.remaining+'\nReceipts: '+item.receipts.map(r => r.id).join(', '))}>Discuss this evidence in Harkness</button>}
      </article>
    </div>}
    <small className="bb-muted">Research catalog SHA-256 · {data.sha256}</small>
  </>}</>
}

type VaultDocument = {id: string; title: string; source_group: string; readable: boolean; visibility: string}
function Vault({revision}: {revision: number}) {
  const [open, toggle] = useState(false)
  const [query, search] = useState('')
  const [id, select] = useState('')
  const list = useResearch<{documents: VaultDocument[]}>(open ? 'vault' : '',revision)
  const docs = list.data?.documents.filter(d => (d.title+' '+d.source_group).toLowerCase().includes(query.trim().toLowerCase())) ?? []
  const selected = docs.find(d => d.id === id)
  const doc = useResearch<{content: string}>(open && selected?.readable ? 'doc?id='+encodeURIComponent(selected.id) : '',revision)
  return <section className="bb-research-detail"><h3>Studio knowledge vault</h3>
    <div><button className="bb-research-button" aria-expanded={open} onClick={() => toggle(!open)}>{open ? 'Close document browser' : 'Browse Studio documents'}</button></div>
    {open && <><Feedback error={list.error} loading={!list.data}/>{list.data && <>
      <label className="bb-desk-field">Find a document<input type="search" value={query} onChange={e => search(e.target.value)} placeholder="Title or source collection"/></label>
      <label className="bb-desk-field">Vault document<select value={selected?.id ?? ''} onChange={e => select(e.target.value)}><option value="">Choose a document ({docs.length})</option>{docs.map(d => <option key={d.id} value={d.id}>{d.source_group} · {d.title}</option>)}</select></label>
      {selected && <><p className="bb-muted">{selected.visibility}{selected.readable ? '' : ' · Preview unavailable for this format.'}</p><Feedback error={doc.error} loading={selected.readable && !doc.data}/>{doc.data && <MarkdownReader content={doc.data.content} relPath={selected.id.split(':').slice(1).join(':')}/>}</>}
    </>}</>}
  </section>
}

function Experts({revision, configure, inspect}: {revision: number; configure: (id: string) => void; inspect: (id:string) => void}) {
  const cap = useResearch<Catalog>('evaluation-capabilities',revision)
  const live = useResearch<Activity>('expert-activation',revision)
  const [id, pick] = useState('')
  const [layerIndex, setLayer] = useState(0)
  const [mapOpen, toggleMap] = useState(false)
  const model = cap.data?.models.find(m => m.id === id) ?? cap.data?.models.find(m => m.experts?.mask_supported) ?? cap.data?.models[0]
  const layers = model?.experts?.layers ?? []
  const layer = layers.find(item => item.layer === layerIndex) ?? layers[0]
  const map = useResearch<{layers: MapLayer[]}>(mapOpen && model?.kind === 'checkpoint' ? 'checkpoint-map?id='+encodeURIComponent(model.id) : '',revision)
  const [mapIndex, pickMapLayer] = useState(0)
  const mapLayer = map.data?.layers[mapIndex] ?? map.data?.layers[0]
  return <article className="bb-research-detail"><h3>Model and expert inventory</h3><Feedback error={cap.error} loading={!cap.data} />
    {cap.data && !model && <p>No models reported by Studio.</p>}
    {model && <><label className="bb-desk-field">Model or checkpoint<select value={model.id} onChange={e => {pick(e.target.value); setLayer(0); pickMapLayer(0); toggleMap(false)}}>{cap.data!.models.map(m => <option key={m.id} value={m.id}>{m.label} · {m.kind === 'checkpoint' ? 'checkpoint' : 'serving route'}</option>)}</select></label>
      <p>{model.unavailable_reason || model.experts?.explanation || 'No expert inventory reported.'}</p>
      <dl className="bb-research-phases">
        <div><dt>Architecture</dt><dd>{model.model_type || 'Unreported'}</dd></div>
        <div><dt>Expert inspection</dt><dd>{model.experts?.status ?? 'Unavailable'}</dd></div>
        <div><dt>Mask control</dt><dd>{model.experts?.mask_supported ? 'Isolated candidate' : 'Unavailable'}</dd></div>
      </dl>
      {layer && <div className="bb-desk-fields"><label className="bb-desk-field">Routed layer<select value={layer.layer} onChange={e => setLayer(Number(e.target.value))}>{layers.map(l => <option key={l.layer} value={l.layer}>{l.layer}</option>)}</select></label><p>{layer.expert_count} routed experts · {layer.top_k} selected per token</p></div>}
      <div className="bb-row">{model.kind === 'checkpoint' && <button className="bb-research-button" aria-expanded={mapOpen} onClick={() => toggleMap(!mapOpen)}>{mapOpen ? 'Close' : 'Inspect'} decoder map</button>}
      {model.kind === 'checkpoint' && <button className="bb-research-button" onClick={()=>inspect(model.id)}>View architecture</button>}
      {model.available && <button className="bb-research-button" onClick={() => configure(model.id)}>Configure paired evaluation</button>}</div>
      {mapOpen && <><Feedback error={map.error} loading={!map.data}/>{mapLayer && <div className="bb-stack"><label className="bb-desk-field">Decoder layer<select value={mapIndex} onChange={e => pickMapLayer(Number(e.target.value))}>{map.data!.layers.map((l,i) => <option key={i} value={i}>Layer {l.index} · {l.kind}</option>)}</select></label>
        <details className="bb-research-evidence"><summary>{mapLayer.tensors.length} tensor headers</summary><ul>{mapLayer.tensors.map(t => <li key={t.name}><code>{t.name}</code></li>)}</ul></details></div>}</>}
    </>}
    <h3>Live native router</h3><Feedback error={live.error} loading={!live.data} />{live.data && <p>{live.data.activity.backend} · {live.data.activity.status}. {live.data.activity.explanation} {live.data.activity.layers?.length ? live.data.activity.layers.length+' observed layers.' : ''}</p>}
    <div><StudioLink url={cap.data?.studio_url} anchor="expert-activity">Inspect native router in Studio</StudioLink></div>
  </article>
}

export default function HarknessResearchTab({enabled, discuss}: {enabled: boolean; discuss?: (text: string) => void}) {
  const [tab, select] = useState<Tab>('Status')
  const [revision, refresh] = useState(0)
  const [candidate, setCandidate] = useState('')
  const [architecture, setArchitecture] = useState('')
  return <div className="bb-research bb-stack"><style>{RESEARCH_STYLES}</style>
    <section className="bb-research-intro"><div><h2>Harkness research</h2><p className="bb-muted">Live runtime, checkpoint experiments and the evidence behind each research topic.</p></div><button className="bb-research-button" onClick={() => refresh(value => value + 1)}>Refresh data</button></section>
    <nav className="bb-section-nav" aria-label="Harkness research views">{tabs.map(t => <button key={t} aria-current={tab === t ? 'page':undefined} aria-pressed={tab === t} onClick={() => select(t)}>{t}</button>)}</nav>
    {tab === 'Status' && <Status revision={revision}/>}
    {tab === 'Research knowledge' && <><Knowledge revision={revision} discuss={discuss}/><Vault revision={revision}/></>}
    {tab === 'Graph' && <KnowledgeMap revision={revision}/>}
    {tab === 'Architecture' && <ArchitectureGallery revision={revision} enabled={enabled} initialId={architecture}/>}
    {tab === 'Experts' && <Experts revision={revision} inspect={id=>{setArchitecture(id);select('Architecture')}} configure={id => {setCandidate(id); select('Evaluations')}}/>}
    {tab === 'Evaluations' && <PairedEvaluations revision={revision} candidateId={candidate} enabled={enabled}/>}
  </div>
}
