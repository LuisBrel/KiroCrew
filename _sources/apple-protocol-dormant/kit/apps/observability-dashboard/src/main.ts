import { confirmedMutation, loadSnapshot } from "./api.js";
import { initialState, reduce, taskCounts } from "./state.js";
import type { DashboardState, Task } from "./types.js";

const root = document.querySelector<HTMLElement>("#app");
if (!root) throw new Error("Missing dashboard mount");
const app: HTMLElement = root;
let state: DashboardState = initialState;
let token = ""; // Memory only: never URL, browser storage, logs or exports.
let busy = false;
let pending: AbortController | null = null;
let generation = 0;
let lastSync = "";
let filter = "ALL";
const params = new URLSearchParams(location.search);
if (params.has("token")) {
  params.delete("token");
  history.replaceState(null, "", location.pathname + (params.size ? `?${params}` : ""));
  state = { ...state, message: "URL tokens are not accepted. Paste the local token into the connection form." };
}
const esc = (value: unknown): string => String(value ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] ?? c);
const date = (value: unknown): string => typeof value === "string" && !Number.isNaN(Date.parse(value)) ? new Date(value).toLocaleString() : "Not recorded";
const number = (value: unknown): string => typeof value === "number" ? value.toLocaleString() : "Not measured";
const config = () => ({ baseUrl: location.origin, token });
const enabled = (): boolean => !!token && !busy && state.connection === "connected";
const disabled = (allow: boolean): string => allow ? "" : "disabled";

function tasks(items: readonly Task[]): string {
  const visible = items.filter(task => filter === "ALL" || task.state === filter);
  if (!visible.length) return '<p class="empty">No tasks in this view.</p>';
  return `<ul class="task-list">${visible.map(task => `<li><button id="task-${esc(task.id)}" class="task" data-task="${esc(task.id)}" aria-pressed="${state.selectedTaskId === task.id}"><span class="task-id">${esc(task.id)}</span><span class="task-label"><strong>${esc(task.title)}</strong><small>${esc(task.role)}</small></span><span class="badge">${esc(task.state.replaceAll("_", " "))}</span></button></li>`).join("")}</ul>`;
}
function render(): void {
  const focusedId = document.activeElement instanceof HTMLElement ? document.activeElement.id : "";
  const snapshot = state.snapshot;
  const run = snapshot?.run;
  const counts = taskCounts(state);
  const selected = snapshot?.tasks.find(task => task.id === state.selectedTaskId);
  const simulation = run?.execution_mode === "SIMULATION";
  const operational = enabled() && simulation;
  const mayAdvance = operational && ["RUNNING", "PAUSED", "AWAITING_APPROVAL"].includes(run?.state ?? "") && (snapshot?.approvals.some(a => a.action === "plan.execute" && ["APPROVED", "CONSUMED"].includes(a.state)) ?? false);
  app.innerHTML = `
    <a class="skip" href="#main">Skip to workspace</a>
    <header class="masthead"><div class="brand"><span class="brand-mark" aria-hidden="true">AP</span><span>APPLE PROTOCOL<small>Engineering workspace</small></span></div><div class="top-actions"><span class="connection" role="status">${esc(state.connection)}</span><button id="theme" class="quiet" aria-label="Toggle color theme">Theme</button>${token ? '<button id="disconnect" class="quiet">Disconnect</button>' : ''}</div></header>
    <main id="main">
      <div class="hero"><div><p class="eyebrow">LOCAL CONTROL PLANE</p><h1>${esc(snapshot?.project?.name ?? "A clear view of the work.")}</h1><p class="subtitle">Tasks, permissions and evidence. One consistent record.</p></div><div class="hero-actions"><span class="timestamp">${lastSync ? `Updated ${esc(lastSync)}` : 'Not synchronized'}</span><button id="refresh" ${disabled(!!token && !busy)}>Refresh</button></div></div>
      ${state.error ? `<p class="notice error" role="alert">${esc(state.error)}${snapshot ? ' Displaying the last snapshot; changes are disabled.' : ''}</p>` : ''}
      ${state.message ? `<p class="notice" role="status">${esc(state.message)}</p>` : ''}
      ${!token ? `<section class="connect-card" aria-labelledby="connect-heading"><div><p class="eyebrow">PRIVATE BY DEFAULT</p><h2 id="connect-heading">Connect to your local workspace</h2><p>Paste the token created by <code>apple-agents init</code>. It stays in this page’s memory and is cleared on disconnect or reload.</p></div><form id="connect-form"><label for="local-token">Local access token</label><div class="input-row"><input id="local-token" name="token" type="password" autocomplete="off" spellcheck="false" required maxlength="512"><button class="primary" type="submit">Connect</button></div><p class="hint">No credentials are sent to an external service.</p></form></section>` : ''}
      <section class="mode-card" aria-labelledby="mode-heading"><div><p class="eyebrow">EVIDENCE BOUNDARY</p><h2 id="mode-heading">${run ? (simulation ? 'Simulation workspace' : 'Unverified historical run') : 'No active run'}</h2><p>${simulation ? 'Completion here means the scheduling demonstration finished. It does not mean an app was built, tested, reviewed or released.' : 'Real product delivery requires source-bound tests and an independent review. No release is authorized by this dashboard.'}</p></div><span class="readiness">Not release-ready</span></section>
      ${snapshot?.capabilities ? `<section class="panel library-panel" aria-labelledby="library-heading"><p class="eyebrow">INTEGRATED APPLE ENGINEERING</p><h2 id="library-heading">One library. Explicitly selected capabilities.</h2><p>${snapshot.capabilities.entry_skills} entry skills · ${snapshot.capabilities.specialist_references} specialist references · ${snapshot.capabilities.roles} roles · ${snapshot.capabilities.release_requirements} Apple release checks</p><p class="hint">Premium frontend, Liquid Glass, accessibility, commerce, data recovery and publishing guidance are connected to the same catalog. Source integration does not activate live agents or approve a customer app.</p></section>` : ''}
      <section class="metrics" aria-label="Task status overview">${[['Ready', counts.READY ?? 0],['Running', counts.RUNNING ?? 0],['Blocked', counts.BLOCKED ?? 0],['Completed', counts.COMPLETED ?? 0]].map(([label,value]) => `<div class="metric"><span>${label}</span><strong>${value}</strong></div>`).join('')}</section>
      <div class="workspace-grid"><section class="panel task-panel" aria-labelledby="tasks-heading"><div class="panel-heading"><div><p class="eyebrow">${esc(run?.feature ?? 'PLAN REQUIRED')}</p><h2 id="tasks-heading">Task graph</h2></div><label class="filter-label">Status<select id="task-filter"><option value="ALL">All tasks</option>${[...new Set(snapshot?.tasks.map(t=>t.state) ?? [])].sort().map(value=>`<option value="${esc(value)}" ${filter===value?'selected':''}>${esc(value.replaceAll('_',' '))}</option>`).join('')}</select></label></div>${tasks(snapshot?.tasks ?? [])}<div class="run-controls"><span class="hint">${esc(run?.state ?? 'NOT INITIALIZED')} · cycle ${run?.iteration ?? 0}</span><div class="actions"><button id="advance" data-operation="/v1/run/advance" ${disabled(mayAdvance)}>Continue simulation</button><button id="pause" data-operation="/v1/run/pause" ${disabled(operational && run?.state==='RUNNING')}>Pause</button><button id="resume" data-operation="/v1/run/resume" ${disabled(operational && run?.state==='PAUSED')}>Resume state</button></div></div></section>
      <aside class="panel inspector" aria-labelledby="inspector-heading"><p class="eyebrow">CONTEXT AND ACCEPTANCE</p><h2 id="inspector-heading">Task inspector</h2>${selected ? `<h3>${esc(selected.title)}</h3><p class="hint">${esc(selected.role)} · ${selected.retry_count} retries</p><h4>Owned paths</h4><pre>${esc(selected.file_scopes.join('\n'))}</pre><h4>Acceptance criteria</h4><ul>${selected.acceptance.map(a=>`<li>${esc(a)}</li>`).join('')}</ul><h4>Required checks — not results</h4><ul>${selected.tests.map(t=>`<li>${esc(t)}</li>`).join('')}</ul>` : '<p class="empty">Select a task to inspect its scope, criteria and required checks.</p>'}</aside></div>
      <div class="detail-grid"><section class="panel" aria-labelledby="approvals-heading"><p class="eyebrow">EXPLICIT AUTHORITY</p><h2 id="approvals-heading">Approvals</h2>${snapshot?.approvals.length ? snapshot.approvals.map(a=>`<article class="approval"><div class="row"><h3>${esc(a.action)}</h3><span class="badge">${esc(a.state)}</span></div><p class="hint">Expires ${esc(date(a.expires_at))}</p><details><summary>View approved scope</summary><pre>${esc(JSON.stringify(a.scope,null,2))}</pre></details><div class="actions"><button id="approve-${esc(a.id)}" data-operation="/v1/approvals/approve" data-approval="${esc(a.id)}" ${disabled(operational && a.state==='PENDING')}>Approve</button><button id="reject-${esc(a.id)}" data-operation="/v1/approvals/reject" data-approval="${esc(a.id)}" ${disabled(operational && a.state==='PENDING')}>Reject</button></div></article>`).join('') : '<p class="empty">No pending or recorded approvals.</p>'}</section>
      <section class="panel" aria-labelledby="evidence-heading"><p class="eyebrow">WHAT WAS OBSERVED</p><h2 id="evidence-heading">Evidence and resources</h2><dl class="evidence"><div><dt>Recorded test runs</dt><dd>${snapshot?.tests.length ?? 0}</dd></div><div><dt>Handoffs</dt><dd>${snapshot?.handoffs.length ?? 0}</dd></div><div><dt>Tool calls</dt><dd>${number(snapshot?.budgets.tool_calls)}</dd></div><div><dt>Cost</dt><dd>${number(snapshot?.budgets.cost_amount)}</dd></div><div><dt>Last checkpoint</dt><dd>${esc(date(snapshot?.checkpoints[0]?.created_at))}</dd></div></dl><p class="hint">Unknown usage is not zero. Simulated reviews are not independent approvals.</p><button id="export" ${disabled(!!snapshot)}>Export status</button></section></div>
      <section class="panel audit-panel" aria-labelledby="audit-heading"><div class="panel-heading"><div><p class="eyebrow">LOCAL JOURNAL</p><h2 id="audit-heading">Recent activity</h2></div><span class="hint">Append-oriented · not tamper-proof</span></div><ol class="audit-list">${(snapshot?.audit ?? []).slice(0,30).map(event=>`<li><time>${esc(date(event.created_at))}</time><strong>${esc(event.action)}</strong><span>${esc(event.actor)}</span></li>`).join('') || '<li class="empty">No activity recorded.</li>'}</ol></section>
      <footer>Apple Protocol · Company activation gated · App kit source integrated · Live activation separately gated</footer>
    </main>`;
  bind();
  if (focusedId) document.getElementById(focusedId)?.focus({ preventScroll: true });
}
function dispatch(action: Parameters<typeof reduce>[1]): void { state = reduce(state, action); render(); }
async function refresh(): Promise<void> {
  if (!token) return;
  pending?.abort(); pending = new AbortController();
  const current = ++generation;
  dispatch({ type: 'loading' });
  try {
    const snapshot = await loadSnapshot(config(), pending.signal);
    if (current !== generation || !token) return;
    lastSync = new Date().toLocaleTimeString();
    dispatch({ type: 'loaded', snapshot });
  } catch (error) {
    if (current !== generation) return;
    dispatch({ type: 'failed', message: error instanceof Error ? error.message : 'Connection failed.' });
  }
}
function bind(): void {
  document.getElementById('connect-form')?.addEventListener('submit', event => {
    event.preventDefault();
    const input = document.getElementById('local-token') as HTMLInputElement;
    token = input.value.trim(); input.value = '';
    if (token) void refresh();
  });
  document.getElementById('disconnect')?.addEventListener('click', () => {
    ++generation; pending?.abort(); token = ''; busy = false; lastSync = '';
    state = { ...initialState, message: 'Disconnected. The local token and snapshot have been cleared.' }; render();
    document.getElementById('local-token')?.focus();
  });
  document.getElementById('refresh')?.addEventListener('click', () => void refresh());
  document.getElementById('theme')?.addEventListener('click', () => {
    const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = dark ? 'light' : 'dark';
  });
  document.getElementById('task-filter')?.addEventListener('change', event => { filter = (event.target as HTMLSelectElement).value; render(); });
  app.querySelectorAll<HTMLButtonElement>('[data-task]').forEach(button => button.addEventListener('click', () => dispatch({ type: 'select-task', taskId: button.dataset.task ?? null })));
  app.querySelectorAll<HTMLButtonElement>('[data-operation]').forEach(button => button.addEventListener('click', async () => {
    const path = button.dataset.operation; const run = state.snapshot?.run;
    if (!enabled() || !path || !run) return;
    if (!globalThis.confirm(`${button.textContent?.trim()} for simulation run ${run.id}? This does not authorize signing, submission or production work.`)) return;
    const current = generation;
    busy = true; render();
    try {
      await confirmedMutation(config(),path,true,{run_id:run.id,...(button.dataset.approval ? {approval_id:button.dataset.approval} : {})});
      if (current !== generation || !token) return;
      state = reduce(state,{type:'notice',message:'Operation recorded. Refreshing the authoritative state.'});
      await refresh();
    } catch (error) { if (current===generation) dispatch({type:'failed',message:error instanceof Error ? error.message : 'Operation failed.'}); }
    finally { busy=false; render(); }
  }));
  document.getElementById('export')?.addEventListener('click', () => {
    if (!state.snapshot) return;
    const blob = new Blob([JSON.stringify({exported_at:new Date().toISOString(),snapshot:state.snapshot},null,2)], {type:'application/json'});
    const url = URL.createObjectURL(blob); const anchor = document.createElement('a');
    anchor.href=url; anchor.download='apple-protocol-dormant-status.json'; anchor.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
}
render();
