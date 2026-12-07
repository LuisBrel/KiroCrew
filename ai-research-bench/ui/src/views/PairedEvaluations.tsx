import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useRef, useState } from 'react'
import { type Catalog, DESK, Feedback, StudioLink, useResearch } from './harknessResearch'
import HarnessComparisons from './HarnessComparisons'
import JsonPreview from '../components/JsonPreview'

type Outcome = { pairs: number; baseline_correct: number; candidate_correct: number; gains: number; losses: number; mcnemar_p: number | null }
type Run = { id: string; created_at: string; suite_id: string; run_label?: string; baseline?: string; candidate?: string; status: string; overall?: Outcome }
type AgentScore = {name: string; n_samples: number; score: number | null; wilson_ci?: [number,number] | null}
const percent = (n: number) => (n * 100).toLocaleString(undefined,{maximumFractionDigits: 1}) + '%'

export default function PairedEvaluations({candidateId, revision, enabled}: {candidateId: string; revision: number; enabled: boolean}) {
  const api = useAppApi()
  const cap = useResearch<Catalog>('evaluation-capabilities',revision)
  const [updates, update] = useState(0)
  const [runId, openRun] = useState('')
  const [agentsOpen, showAgents] = useState(false)
  const history = useResearch<{runs: Run[]}>('evaluations',revision + updates)
  const detail = useResearch<{run: Record<string,unknown>}>(runId ? 'evaluations/'+encodeURIComponent(runId) : '',revision+updates)
  const agents = useResearch<{agent_track: AgentScore[]}>(agentsOpen ? 'benchmarks' : '',revision)
  const running = history.data?.runs.some(r => ['queued','running','cancelling'].includes(r.status))
  useEffect(() => {
    if (!running) return
    const handle = window.setInterval(() => { if (!document.hidden) update(i => i + 1) }, 4000)
    return () => window.clearInterval(handle)
  }, [running])
  const [suiteId, setSuite] = useState('core')
  const [baselineId, setBaseline] = useState('')
  const [selectedId, setCandidate] = useState(candidateId)
  const [count, setCount] = useState(1)
  const [budget, setBudget] = useState(0)
  const [layerId, setLayer] = useState(0)
  const [mask, setMask] = useState('')
  const [sending, setSending] = useState(false)
  const inFlight = useRef(false)
  const [error, fail] = useState('')
  const [notice, acknowledge] = useState('')
  const suite = cap.data?.suites.find(s => s.id === suiteId) ?? cap.data?.suites[0]
  const targets = (cap.data?.models ?? []).filter(m => m.available && (!suite?.study || m.kind === 'checkpoint') && (!suite?.native_loss || m.native_loss_supported))
  const requestedCandidate = targets.find(m => m.id === selectedId)
  const baseline = targets.find(m => m.id === baselineId)
    ?? (requestedCandidate?.kind === 'checkpoint' ? requestedCandidate : targets.find(m => m.id !== requestedCandidate?.id))
    ?? targets[0]
  const candidates = targets.filter(m => m.kind === 'checkpoint' || m.id !== baseline?.id)
  const candidate = suite?.study ? baseline : candidates.find(m => m.id === selectedId) ?? candidates[0]
  const layers = candidate?.experts?.mask_supported && !suite?.study && !suite?.native_loss ? candidate.experts.layers : []
  const layer = layers.find(item => item.layer === layerId) ?? layers[0]
  const minimum = suite?.min_cases ?? 1
  const limit = suite?.fixed_case_count ? suite.max_cases : Math.min(suite?.max_cases ?? 1,Math.max(minimum,count))
  const tunableBudget = suite && cap.data?.output_token_budget?.suite_ids.includes(suite.id) ? cap.data.output_token_budget : undefined
  const waiting = !enabled || !baseline || !candidate || !suite || suite.available === false || sending

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (waiting || inFlight.current) return
    setSending(true); inFlight.current = true; fail(''); acknowledge('')
    try {
      const result = await api.post<{run: {id: string}}>(DESK+'/evaluations', {
        baseline_id: baseline.id, candidate_id: candidate.id, suite_id: suite.id, limit,
        ...(layer && mask !== '' ? {candidate_disabled_experts: {[layer.layer]: [Number(mask)]}, candidate_source_revision: candidate.experts?.comparison_source_revision} : {}),
        ...(tunableBudget ? {max_output_tokens: budget || tunableBudget.default} : {}),
      })
      openRun(result.run.id); acknowledge('Evaluation queued. Follow its progress in Run history.'); update(i => i + 1)
    } catch (e) { fail(e instanceof Error ? e.message : String(e)) }
    finally { setSending(false); inFlight.current = false }
  }
  async function cancel(id: string) {
    if (inFlight.current) return
    inFlight.current = true; setSending(true); fail('')
    try {
      await api.post(DESK+'/evaluations/'+encodeURIComponent(id)+'/cancel',{}); update(i => i+1); acknowledge('Cancellation requested.')
    } catch (e) { fail(e instanceof Error ? e.message : String(e)) }
    finally { setSending(false); inFlight.current = false }
  }
  const run = history.data?.runs.find(r => r.id === runId)
  const details = detail.data?.run
  return <>
    <article className="bb-research-detail"><h3>Paired evaluation</h3><p className="bb-muted">Run the same cases against a baseline and candidate. Expert changes apply to the isolated candidate.</p>
      <Feedback error={cap.error} loading={!cap.data}/>
      {cap.data && <form className="bb-stack" onSubmit={submit}><div className="bb-desk-fields">
        <label className="bb-desk-field">Suite<select value={suite?.id ?? ''} onChange={e => {setSuite(e.target.value); setCount(1); setMask('')}}>{cap.data.suites.map(s => <option key={s.id} value={s.id} disabled={s.available === false}>{s.label}</option>)}</select></label>
        <label className="bb-desk-field">Cases per arm<input type="number" value={limit} min={minimum} step={suite?.case_step ?? 1} max={suite?.max_cases} disabled={suite?.fixed_case_count} onChange={e => setCount(Number(e.target.value))}/></label>
        <label className="bb-desk-field">Baseline<select value={baseline?.id ?? ''} onChange={e => setBaseline(e.target.value)}>{targets.map(m => <option key={m.id} value={m.id}>{m.label} · {m.kind === 'checkpoint' ? 'checkpoint' : 'route'}</option>)}</select></label>
        <label className="bb-desk-field">Candidate<select value={candidate?.id ?? ''} disabled={!!suite?.study} onChange={e => {setCandidate(e.target.value); setMask(''); setLayer(0)}}>{(suite?.study ? targets : candidates).map(m => <option key={m.id} value={m.id}>{m.label} · {m.kind === 'checkpoint' ? 'checkpoint' : 'route'}</option>)}</select></label>
        {tunableBudget && <label className="bb-desk-field">Output tokens per arm<select value={budget || tunableBudget.default} onChange={e => setBudget(Number(e.target.value))}>{tunableBudget.choices.map(n => <option key={n}>{n}</option>)}</select></label>}
      </div>
      {(suite?.study || suite?.description) && <p className="bb-muted">{suite.study ? suite.study.baseline_policy+' vs. '+suite.study.candidate_policy+' on one checkpoint.' : suite.description}</p>}
      {layer && <details className="bb-research-evidence"><summary>Candidate expert mask</summary><div className="bb-desk-fields">
        <label className="bb-desk-field">Sparse layer<select value={layer.layer} onChange={e => {setLayer(Number(e.target.value));setMask('')}}>{layers.map(l => <option key={l.layer}>{l.layer}</option>)}</select></label>
        <label className="bb-desk-field">Disable expert<select value={mask} onChange={e => setMask(e.target.value)}><option value="">All enabled</option>{layer.expert_count > layer.top_k && Array.from({length: layer.expert_count},(_,id) => <option key={id} value={id}>Expert {id}</option>)}</select></label></div></details>}
      <div className="bb-row"><button type="submit" className="bb-research-button" disabled={waiting}>{sending ? 'Submitting…' : 'Run paired evaluation'}</button><StudioLink url={cap.data?.studio_url} anchor="paired-evaluation">Advanced evaluation controls</StudioLink></div>
      {!enabled && <p className="bb-muted">Harkness Workbench controls are disabled on this installation.</p>}
      {(!baseline || !candidate) && <p className="bb-muted">This suite needs two compatible local routes or a native checkpoint.</p>}
      </form>}
      <Feedback error={error}/>{notice && (!run || ['queued','running','cancelling'].includes(run.status)) && <p role="status">{notice}</p>}
    </article>
    <article className="bb-research-detail"><h3>Run history</h3><Feedback error={history.error} loading={!history.data}/>
      {history.data && <label className="bb-desk-field">Recorded evaluation<select value={runId} onChange={e => openRun(e.target.value)}><option value="">Choose a run ({history.data.runs.length})</option>{history.data.runs.map(r => <option key={r.id} value={r.id}>{r.run_label || r.suite_id} · {r.status} · {new Date(r.created_at).toLocaleString()}</option>)}</select></label>}
      {run && <><p>{[run.baseline,run.candidate].filter(Boolean).join(' → ')}{run.baseline ? ' · ' : ''}{run.status}</p>
        {run.overall && <><dl className="bb-research-phases"><div><dt>Baseline correct</dt><dd>{run.overall.baseline_correct} / {run.overall.pairs}</dd></div><div><dt>Candidate correct</dt><dd>{run.overall.candidate_correct} / {run.overall.pairs}</dd></div><div><dt>Paired changes</dt><dd>{run.overall.gains} gains · {run.overall.losses} losses</dd></div></dl><p className="bb-muted">Paired McNemar p · {run.overall.mcnemar_p ?? 'unavailable'}</p></>}
        {enabled && ['queued','running'].includes(run.status) && <div><button className="bb-research-button" disabled={sending} onClick={() => cancel(run.id)}>Cancel this run</button></div>}</>}
      {runId && <><Feedback error={detail.error} loading={!details}/>{details && <details className="bb-research-evidence"><summary>Run data and provenance</summary><RunRecord data={details}/></details>}</>}
    </article>
    <article className="bb-research-detail"><h3>Harness comparisons</h3><HarnessComparisons enabled={enabled} revision={revision}/><h3>SplitBench archive</h3><p className="bb-muted">Recorded SplitBench results identify the agent and run. Compare scores within the same task set and trial protocol.</p>
      <button className="bb-research-button" aria-expanded={agentsOpen} onClick={() => showAgents(!agentsOpen)}>{agentsOpen ? 'Hide' : 'Show'} agent benchmarks</button>
      {agentsOpen && <><Feedback error={agents.error} loading={!agents.data}/>{agents.data && <div className="bb-desk-table"><table><thead><tr><th>Agent and run</th><th>Scored samples</th><th>Score</th><th>Wilson interval</th></tr></thead><tbody>{agents.data.agent_track.map((r,i) => <tr key={i}><td>{r.name}</td><td>{r.n_samples}</td><td>{typeof r.score === 'number' ? percent(r.score) : 'Unavailable'}</td><td>{r.wilson_ci?.length === 2 ? r.wilson_ci.map(percent).join(' – ') : 'Unavailable'}</td></tr>)}</tbody></table>{!agents.data.agent_track.length && <p>No agent evaluations recorded.</p>}</div>}</>}
    </article>
  </>
}

function RunRecord({data}: {data: Record<string,unknown>}) {
  const [open, setOpen] = useState(false)
  // Large runs contain every tensor and observation. Format the receipt only on request.
  return <div>{open ? <JsonPreview content={JSON.stringify(data)} truncated={false}/> : <button className="bb-research-button" onClick={() => setOpen(true)}>Read full record</button>}</div>
}
