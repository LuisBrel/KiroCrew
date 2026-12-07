import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useRef, useState } from 'react'
import { DESK, Feedback, useResearch } from './harknessResearch'

type Arm = {id?: string; label: string; harness: string; model: string; available?: boolean; unavailable_reason?: string}
type Result = {id: string; status: string; baseline: Arm; candidate: Arm; error?: string; summary?: {pairs: number; baseline_correct: number; candidate_correct: number}}
const label = (arm: Arm) => arm.label || arm.harness + ' · ' + arm.model
const pending = (status: string) => ['queued','running'].includes(status)

export default function HarnessComparisons({revision, enabled}: {revision: number; enabled: boolean}) {
  const api = useAppApi()
  const [updates, setUpdates] = useState(0)
  const {data, error} = useResearch<{targets: Arm[]; runs: Result[]}>('harness-comparisons',revision+updates)
  const [baseId, setBase] = useState('')
  const [testId, setTest] = useState('')
  const [count, setCount] = useState(1)
  const [chosen, select] = useState('')
  const [busy, setBusy] = useState(false)
  const inFlight = useRef(false)
  const [failure, setFailure] = useState('')
  const [queued, setQueued] = useState('')
  const targets = (data?.targets ?? []).filter(t => t.id && t.available !== false)
  const base = targets.find(t => t.id === baseId) ?? targets[0]
  const test = targets.find(t => t.id === testId) ?? targets.find(t => t.id !== base?.id)
  const active = data?.runs.some(r => pending(r.status)) || (queued && !data?.runs.some(r => r.id === queued))
  useEffect(() => {
    if (!active) return
    const handle = window.setInterval(() => { if (!document.hidden) setUpdates(i => i + 1) }, 3000)
    return () => clearInterval(handle)
  }, [active])
  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (!enabled || inFlight.current || !base?.id || !test?.id || base.id === test.id) return
    setBusy(true); inFlight.current = true; setFailure('')
    try {
      const result = await api.post<{run: {id: string}}>(DESK+'/harness-comparisons', {baseline_id: base.id,candidate_id: test.id,suite_id:'workspace-reading',limit:count})
      setQueued(result.run.id); select(result.run.id); setUpdates(i => i+1)
    } catch (e) { setFailure(e instanceof Error ? e.message : String(e)) }
    finally { setBusy(false); inFlight.current = false }
  }
  const run = data?.runs.find(r => r.id === chosen) ?? data?.runs[0]
  return <section className="bb-stack"><p>Compare two agent routes on the same read-only workspace tasks. Each arm uses the model shown.</p>
    <Feedback error={error || failure} loading={!data}/>
    {data && <><form className="bb-stack" onSubmit={submit}><div className="bb-desk-fields">
      <label className="bb-desk-field">Baseline harness<select value={base?.id ?? ''} onChange={e => setBase(e.target.value)}>{targets.map(t => <option key={t.id} value={t.id}>{label(t)}</option>)}</select></label>
      <label className="bb-desk-field">Candidate harness<select value={test?.id ?? ''} onChange={e => setTest(e.target.value)}>{targets.map(t => <option key={t.id} value={t.id}>{label(t)}</option>)}</select></label>
      <label className="bb-desk-field">Workspace-reading cases<select value={count} onChange={e => setCount(Number(e.target.value))}>{[1,2,3].map(n => <option key={n}>{n}</option>)}</select></label>
      </div><div><button className="bb-research-button" disabled={!enabled || !base || !test || base.id===test.id || busy}>{busy ? 'Submitting…' : 'Compare harnesses'}</button></div>
      {base && test && base.id === test.id && <p className="bb-muted">Choose two different routes.</p>}
      {!targets.length && <p className="bb-muted">No harness targets currently available.</p>}
    </form>
    {queued && <small role="status">Submitted comparison · {queued}</small>}
    {run && <><label className="bb-desk-field">Harness comparison result<select value={run.id} onChange={e => select(e.target.value)}>{data.runs.map(r => <option key={r.id} value={r.id}>{r.baseline.label} vs {r.candidate.label} · {r.status} · {r.id.slice(0,8)}</option>)}</select></label>
      <p>{run.status} · {label(run.baseline)} → {label(run.candidate)}</p>
      {typeof run.summary?.pairs === 'number' && <dl className="bb-research-phases"><div><dt>Paired cases</dt><dd>{run.summary.pairs}</dd></div><div><dt>Baseline correct</dt><dd>{run.summary.baseline_correct}</dd></div><div><dt>Candidate correct</dt><dd>{run.summary.candidate_correct}</dd></div></dl>}
      {run.error && <p role="alert">{run.error}</p>}</>}
    </>}
  </section>
}
