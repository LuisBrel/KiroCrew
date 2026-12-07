import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useRef, useState } from 'react'
import './architecture-figure.js'
import { DESK, Feedback, useResearch } from './harknessResearch'

type Entry = {id:string; name:string; kind:string}
type Stage = {id:string; label:string; value:string; explanation:string; evidence:string}
type Layer = {index:number; kind:string; feed_forward?:string; visits?:number; tensor_count?:number; example?:{name:string; dtype:string; shape:number[]}}
type Model = {name:string; family:string; scope:string; identity:string; identity_label:string; stages:Stage[]; details:Stage[]; layers:Layer[]
  specs:{key:string;label:string;value:number}[]; order?:number[]; comparison?:{base:string;changes:{field:string;base:unknown;variant:unknown}[]}}

function CheckpointFigure({model}: {model: Model}) {
  const host = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const figure = document.createElement('harkness-architecture') as HTMLElement & {model: Model}
    figure.model = model
    host.current?.replaceChildren(figure)
    return () => figure.remove()
  }, [model])
  function saveFigure() {
    const figure = host.current?.querySelector<HTMLElement & {standaloneHTML(): string}>('harkness-architecture')
    if (!figure) return
    const url = URL.createObjectURL(new Blob([figure.standaloneHTML()], {type:'text/html;charset=utf-8'}))
    const link = document.createElement('a')
    link.href = url
    link.download = (model.name.replace(/[^\p{L}\p{N}._-]+/gu, '-').slice(0,100) || 'checkpoint') + '-architecture.html'
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return <><div ref={host}/><button type="button" className="bb-btn" onClick={saveFigure}>Save interactive figure</button></>
}

function DesignBuilder({enabled, onComplete}: {enabled:boolean; onComplete:(id:string)=>void}) {
  const api = useAppApi()
  const [blocks, setBlocks] = useState('attention, moe, ffn')
  const [order, setOrder] = useState('0, 1, 1, 2')
  const [run, setRun] = useState(''), [pending, setPending] = useState(false), [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  const state = useResearch<{run:{status:string;error?:string}}>(run ? 'evaluations/'+encodeURIComponent(run) : '', tick)
  const status = state.data?.run.status
  useEffect(() => {
    if (!run || state.error) return
    if (status === 'completed') {onComplete('design-'+run); setRun(''); return}
    if (['failed','cancelled'].includes(status ?? '')) {setError(state.data?.run.error || status!); setRun(''); return}
    const timer = window.setTimeout(() => setTick(n => n+1), 1200)
    return () => window.clearTimeout(timer)
  }, [run, status, tick, state.error, state.data, onComplete])
  async function submit() {
    const kinds = blocks.split(',').map(s=>s.trim())
    const ids = order.split(',').map(s=>s.trim())
    if (kinds.length > 16 || kinds.some(k=>!['attention','ffn','moe'].includes(k)) || ids.length > 64 ||
        ids.some(i=>!/^\d+$/.test(i) || Number(i)>=kinds.length)) {
      setError('Use 1–16 physical blocks and up to 64 valid block indices in execution order.'); return
    }
    setError(''); setPending(true)
    try {
      const result = await api.post<{run:{id:string}}>(DESK+'/architecture-studies', {
        suite_id:'custom-decoder-v1', recipe:{schema:'harkness.custom-decoder/v1',width:24,heads:3,experts:4,top_k:2,blocks:kinds,order:ids.map(Number)},
      })
      setRun(result.run.id)
    } catch (e) {setError(e instanceof Error ? e.message : String(e))}
    finally {setPending(false)}
  }
  return <details className="bb-research-detail"><summary>Build a custom decoder</summary>
    <div className="bb-stack"><p>Train a 24-channel decoder on a local CPU. Repeat a block index to reuse its weights.</p>
    <label className="bb-desk-field">Physical blocks · attention, moe, ffn<input value={blocks} onChange={e=>setBlocks(e.target.value)}/></label>
    <label className="bb-desk-field">Execution order · zero-based indices<input value={order} onChange={e=>setOrder(e.target.value)}/></label>
    <div><button className="bb-research-button" disabled={!enabled||pending||Boolean(run)} onClick={submit}>Train and verify design</button></div>
    {!enabled && <p className="bb-muted">Enable Harkness Workbench controls to train a design.</p>}
    {run && <p role="status">Custom decoder · {status || 'queued'}</p>}<Feedback error={error||state.error} loading={false}/>
    {run && state.error && <button className="bb-research-button" onClick={()=>setTick(n=>n+1)}>Retry status</button>}</div>
  </details>
}

export default function ArchitectureGallery({revision, enabled, initialId = ''}:{revision:number;enabled:boolean;initialId?:string}) {
  const [localRevision, refresh] = useState(0)
  const catalog = useResearch<{architectures:Entry[]}>('architecture-inventory', revision+localRevision)
  const [id, pick] = useState(initialId), [base, setBase] = useState('')
  const [layerIndex, setLayer] = useState(0)
  const result = useResearch<Model>(id ? 'architecture-view?id='+encodeURIComponent(id)+(base?'&base='+encodeURIComponent(base):''):'', revision+localRevision)
  const view = result.data
  const layer = view?.layers[layerIndex]
  const options = catalog.data?.architectures.map(e=><option key={e.id} value={e.id}>{e.name} · {e.kind}</option>)
  function choose(value:string) {pick(value); setLayer(0)}
  return <div className="bb-stack"><section className="bb-research-detail bb-stack"><h3>Architecture gallery</h3>
    <Feedback error={catalog.error} loading={!catalog.data}/>
    <div className="bb-desk-fields"><label className="bb-desk-field">Checkpoint or trained design<select aria-label="Checkpoint or trained design" value={id} onChange={e=>choose(e.target.value)}>
      <option value="">Choose a checkpoint</option>{options}</select></label>
      <label className="bb-desk-field">Comparison base<select aria-label="Comparison base" value={base} onChange={e=>setBase(e.target.value)}>
      <option value="">None</option>{options}</select></label></div>
    {catalog.data && !catalog.data.architectures.length && <p>No local checkpoints or completed designs found.</p>}
    {id && <Feedback error={result.error} loading={!view}/>}
    {view && <><CheckpointFigure model={view}/>
      <dl className="bb-research-phases">{view.specs.map(s=><div key={s.key}><dt>{s.label}</dt><dd>{s.value.toLocaleString()}</dd></div>)}</dl>
      {layer && <details className="bb-research-evidence"><summary>{view.layers.length} physical layers</summary>
        <div className="bb-architecture-layers" aria-label="Physical layer index">{view.layers.map((l,i)=><button type="button" key={l.index} aria-label={'Layer '+l.index} aria-pressed={i===layerIndex} onClick={()=>setLayer(i)}>{l.index}</button>)}</div>
        <p>Layer {layer.index} · {layer.kind}{layer.feed_forward ? ' · '+layer.feed_forward : ''}{layer.visits!=null ? ' · '+layer.visits+' measured visits' : ''}{layer.tensor_count!=null ? ' · '+layer.tensor_count+' tensor headers' : ''}</p>
        {layer.example && <p><code>{layer.example.name} · {layer.example.dtype} · [{layer.example.shape.join(' × ')}]</code></p>}</details>}
      <details className="bb-research-evidence"><summary>{view.identity_label}</summary><code>{view.identity}</code></details></>}
  </section><DesignBuilder enabled={enabled} onComplete={value=>{refresh(n=>n+1);choose(value)}}/></div>
}
