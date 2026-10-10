/** The host side of the UI harness, all in-page (no network):
 *  1. createFixtureApi(): a transport with the useAppApi() shape that answers the
 *     app's routes from fixture modules, with failure scenarios for U1.
 *  2. A minimal React + @kirocrew/app-sdk stand-in (the harness import map points both
 *     specifiers here) so ui/index.mjs, the real adapter, can run in Chromium. */
import {loadFixtures, routeTable, hiddenTokens} from './fixtures/index.mjs';

const SCENARIOS = {
  ok: [],
  'list-fails-once': [{match: /\/courses$/, times: 1, fail: 503}],
  'detail-fails-once': [{match: /\/courses\/math-analysis$/, times: 1, fail: 500}],
  'detail-hangs-once': [{match: /\/courses\/math-analysis$/, times: 1, hang: true}],
  empty: [{match: /\/courses$/, times: Infinity, value: {courses: []}}],
};

function httpError(status, text) { const e = new Error(`HTTP ${status}: ${text}`); e.status = status; return e; }
const clone = v => (v === undefined ? v : JSON.parse(JSON.stringify(v)));

export async function createFixtureApi({fixtures = ['shell'], scenario = 'ok', delayMs = 0} = {}) {
  const mods = await loadFixtures(fixtures);
  const table = routeTable(mods);
  const rules = (SCENARIOS[scenario] || []).map(r => ({...r, left: r.times}));
  const calls = [];
  async function answer(method, path, body) {
    const call = {method, path, n: calls.length + 1};
    calls.push(call);
    if (delayMs) await new Promise(r => setTimeout(r, delayMs));
    for (const rule of rules) {
      if (rule.left > 0 && method === 'GET' && rule.match.test(path)) {
        rule.left -= 1;
        call.scenario = scenario;
        if (rule.hang) return new Promise(() => {});
        if (rule.fail) throw httpError(rule.fail, 'Fixture failure');
        return clone(rule.value);
      }
    }
    for (const route of table) {
      if (route.method !== method) continue;
      const m = path.match(route.pattern);
      if (m) return clone(await route.handle(m, body, call));
    }
    call.unknown = true;
    throw httpError(404, 'Unknown route');
  }
  return {
    get: (path, _opts) => answer('GET', path),
    post: (path, body, _opts) => answer('POST', path, clone(body)),
    calls,
    scenario,
    hiddenTokens: hiddenTokens(mods),
  };
}

/* ----- A minimal React stand-in: one function component, refs, state, effects ----- */
let frame = null;
const React = {
  createElement(type, props, ...children) { return {type, props: props || {}, children}; },
  Fragment: 'fragment',
  Component: class Component {},
};
export default React;
export const createElement = React.createElement;

export function useRef(initial) {
  const i = frame.i++;
  if (!(i in frame.hooks)) frame.hooks[i] = {current: initial};
  return frame.hooks[i];
}
export function useState(initial) {
  const f = frame, i = f.i++;
  if (!(i in f.hooks)) f.hooks[i] = {value: initial, set: v => { f.hooks[i].value = typeof v === 'function' ? v(f.hooks[i].value) : v; f.rerender(); }};
  return [f.hooks[i].value, f.hooks[i].set];
}
export function useEffect(fn, deps) {
  const i = frame.i++;
  const prev = frame.hooks[i];
  const changed = !prev || !deps || deps.length !== prev.deps.length || deps.some((d, k) => d !== prev.deps[k]);
  if (changed) frame.pending.push({i, fn, deps: deps || []});
}

/* ----- @kirocrew/app-sdk stand-ins ----- */
const host = {api: null, mode: 'light', options: []};
export function useAppApi() { return host.api; }
export function useTheme() { return {mode: host.mode}; }
export function useNavigate() { return () => {}; }
export function useAppInfo() { return {active: true}; }
export function ChatPanel() { return null; }

/** Render a default-export component the way the KiroCrew host would, once. */
export function renderHost(Component, container, {api, theme = 'light'} = {}) {
  host.mode = theme;
  host.api = {
    get: (path, opts) => { host.options.push(opts); return api.get(path, opts); },
    post: (path, body, opts) => { host.options.push(opts); return api.post(path, body, opts); },
  };
  const f = {hooks: {}, i: 0, pending: [], cleanups: {}, el: null, rerender};
  function rerender() {
    frame = f; f.i = 0; f.pending = [];
    let vnode;
    try { vnode = Component({}); } finally { frame = null; }
    if (!f.el) {
      f.el = document.createElement(vnode.type);
      if (vnode.props.className) f.el.className = vnode.props.className;
      container.appendChild(f.el);
    }
    if (vnode.props.ref) vnode.props.ref.current = f.el;
    for (const e of f.pending) {
      if (f.cleanups[e.i]) f.cleanups[e.i]();
      const cleanup = e.fn();
      f.cleanups[e.i] = typeof cleanup === 'function' ? cleanup : null;
      f.hooks[e.i] = {deps: e.deps};
    }
  }
  rerender();
  return {
    element: () => f.el,
    options: host.options,
    setTheme(mode) { host.mode = mode; rerender(); },
    unmount() {
      for (const c of Object.values(f.cleanups)) if (c) c();
      f.cleanups = {};
      if (f.el) f.el.remove();
    },
  };
}
