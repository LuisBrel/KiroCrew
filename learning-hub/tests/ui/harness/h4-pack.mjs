/** H4 harness: mounts views/tutor-pack.mjs against the R16 hook contract.
 * window.__h4Config = {theme, rows, sessionId, slot, sectionId, sectionTitle, courseId}.
 * The transport answers through window.lhBackend(method, path, body), a Playwright-exposed
 * Python function that runs the REAL backend dispatch in the test process (no network). */
import {createApi} from '../../../ui/app/api.mjs';
import {createStore} from '../../../ui/app/store.mjs';
import {createDialogs, createToaster} from '../../../ui/app/dom.mjs';

const cfg = window.__h4Config || {};
// cfg.module lets the red-before run load the first stub instead of the real module.
const {mountSessionPack} = await import(cfg.module || '../../../ui/app/views/tutor-pack.mjs');
const app = document.getElementById('app');
app.dataset.theme = cfg.theme === 'dark' ? 'dark' : 'light';
app.dataset.appearance = app.dataset.theme;
const calls = [];

function httpError(status, text) { const e = new Error(`HTTP ${status}: ${text}`); e.status = status; return e; }
async function answer(method, path, body) {
  calls.push({method, path, body: body === undefined ? null : JSON.parse(JSON.stringify(body))});
  if (typeof window.lhBackend !== 'function') throw httpError(503, 'no backend bridge');
  const out = await window.lhBackend(method, path, body ?? null);
  if (out && out.__status) throw httpError(out.__status, out.error || 'error');
  return out;
}
const transport = {get: (path, _o) => answer('GET', path), post: (path, body, _o) => answer('POST', path, body)};
const api = createApi(transport, {timeoutMs: 0});

/* A chat.mjs-shaped session: state() with rows and the busy flags; tests flip them. */
const s = {phase: 'ready', everRead: true, slot: cfg.slot || 'learning-math-analysis-tutor-1', sessionId: cfg.sessionId || 'session-h4test',
  rows: (cfg.rows || []).map((r, i) => ({role: r.role, content: r.content, seq: i + 1})), pending: [],
  awaiting: false, sending: false, running: false, lock: null, modelBusy: false};
const replySubs = new Set();
const log = document.getElementById('log');
function drawRows() {
  log.querySelectorAll('[data-role="user"], [data-role="assistant"], [data-role="streaming"]').forEach(n => n.remove());
  const cards = Array.from(log.children);
  for (const r of s.rows) {
    const li = document.createElement('li');
    li.className = 'h4-msg'; li.dataset.role = r.role; li.textContent = r.content;
    log.insertBefore(li, cards[0] || null);
  }
}
drawRows();

const ctx = Object.freeze({
  root: app, win: window, api, courseId: cfg.courseId || 'math-analysis',
  sectionId: cfg.sectionId || null, sectionTitle: cfg.sectionTitle || '',
  session: Object.freeze({state: () => s, canSend: () => !s.awaiting, fill: t => { document.getElementById('box').value = t; }, send: async () => false, get slot() { return s.slot; }}),
  composerSlot: document.getElementById('composer'),
  headerSlot: document.getElementById('header-slot'),
  settingsSlot: document.getElementById('settings-slot'),
  appendCard: el => { const li = document.createElement('li'); li.dataset.role = 'card'; li.dataset.part = 'tutor-card'; li.appendChild(el); log.appendChild(li); return li; },
  onReply: fn => { replySubs.add(fn); return () => replySubs.delete(fn); },
});
const handle = mountSessionPack(ctx);

window.__h4 = {
  ctx, handle, calls, state: s,
  /** The tutor starts answering (mid-turn). */
  startTurn(text = 'Tell me more.') { s.rows.push({role: 'user', content: text, seq: s.rows.length + 1}); s.awaiting = true; s.running = true; drawRows(); },
  /** The reply finishes: rows grow, flags clear, onReply subscribers run. */
  finishTurn(text) {
    s.rows.push({role: 'assistant', content: text, seq: s.rows.length + 1}); s.awaiting = false; s.running = false; drawRows();
    for (const fn of Array.from(replySubs)) fn({text, render: {html: '', engine: 'markdown', truncated: false, offers: []}, el: log.lastElementChild});
  },
  /** Mount the real Practice view on its own store, to show what the deck now holds. */
  async mountPractice({examHandoff = false} = {}) {
    const root = document.getElementById('practice-root');
    root.hidden = false;
    root.dataset.theme = app.dataset.theme;
    const {mount} = await import('../../../ui/app/views/practice.mjs');
    const store = createStore({
      route: {course: ctx.courseId, unit: null, section: null, view: 'practice'},
      courses: {state: 'ready', list: [{id: ctx.courseId, title: 'Math analysis'}], error: ''},
      course: {id: ctx.courseId, state: 'ready', detail: {}, outline: {units: [], source: 'empty'}, error: ''},
      theme: {pref: 'auto', theme: app.dataset.theme},
      ...(examHandoff ? {practiceIntent: {view: 'exam', courseId: ctx.courseId, onFinished: () => {
        window.__h4.examCompletions = (window.__h4.examCompletions || 0) + 1;
      }}} : {}),
    });
    const el = document.createElement('div');
    root.appendChild(el);
    const toast = createToaster(root, {win: window});
    const pctx = Object.freeze({api, store, navigate: () => {}, render: async () => document.createDocumentFragment(), dialog: createDialogs(root), toast});
    mount(el, pctx);
    return true;
  },
};
window.__h4Ready = true;
