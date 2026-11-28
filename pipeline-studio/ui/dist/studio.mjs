/** Pipeline Studio 1.2 - the page, framework-free DOM. Hand-authored plain ESM, no build.
 *
 * mountPipelineStudio(el, {api, hostTheme, storage, production})
 *   -> {dispose, setHostTheme, refresh, setRunControls}
 *   api.get(path) -> Promise<JSON>  (the host SDK's useAppApi(), passed in by page.mjs)
 *   production = {slot, label, onOpen}: 2.0 adds the Production studio section. `slot` is an
 *   element page.mjs renders the moved production tabs into; this page only places it in the
 *   content area, shows it while the section is selected and calls onOpen the first time.
 * These views are read-only by construction: they only ever call api.get, and they build every
 * node with DOM calls and textContent, never from HTML strings, because the repository is data.
 */
import * as M from './model.mjs';

export const VERSION = '2.2.0';
const SVG_NS = 'http://www.w3.org/2000/svg';
const GUIDE_KEY = 'pipeline-studio:guide-dismissed';
const APPEARANCE_KEY = 'pipeline-studio:appearance';
let instances = 0;

// ---------------------------------------------------------------- DOM helpers
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  setAttrs(el, attrs);
  append(el, kids);
  return el;
}
function s(tag, attrs, ...kids) {
  const el = document.createElementNS(SVG_NS, tag);
  setAttrs(el, attrs);
  append(el, kids);
  return el;
}
function setAttrs(el, attrs) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.setAttribute('class', v);
    else if (k === 'text') el.textContent = v;
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : String(v));
  }
}
function append(el, kids) {
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
}
/** replaceChildren that skips null/false, as h() does (replaceChildren would print "null"). */
function put(el, ...kids) {
  el.replaceChildren();
  append(el, kids);
  return el;
}
/** "t2v wan shot" -> "T2v wan shot": file-derived names read as titles without changing them. */
function pretty(name) {
  const s = String(name || '');
  return s ? s[0].toUpperCase() + s.slice(1) : s;
}

// Icons: 24px stroke paths in the Lucide style the host uses. Decorative unless labelled.
const ICONS = {
  clapper: 'M4 11v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8H4Z|m4 11-.88-2.87a2 2 0 0 1 1.33-2.5l11.48-3.5a2 2 0 0 1 2.5 1.32l.87 2.87L4 11.01Z|m6.6 4.99 3.38 4.2|m11.86 3.38 3.38 4.2',
  overview: 'M3 3h7v9H3z|M14 3h7v5h-7z|M14 12h7v9h-7z|M3 16h7v5H3z',
  graph: 'M6 3a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z|M18 15a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z|M6 9v3a3 3 0 0 0 3 3h6',
  film: 'M3 3h18v18H3z|M7 3v18|M17 3v18|M3 7.5h4|M3 12h18|M3 16.5h4|M17 7.5h4|M17 16.5h4',
  refresh: 'M3 12a9 9 0 0 1 15-6.7L21 8|M21 3v5h-5|M21 12a9 9 0 0 1-15 6.7L3 16|M3 21v-5h5',
  help: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z|M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3|M12 17h.01',
  info: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z|M12 16v-4|M12 8h.01',
  alert: 'm21.7 18-8-14a2 2 0 0 0-3.4 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3Z|M12 9v4|M12 17h.01',
  check: 'M20 6 9 17l-5-5',
  circle: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z',
  x: 'M18 6 6 18|m6 6 12 12',
  sun: 'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z|M12 2v2|M12 20v2|m4.9 4.9 1.4 1.4|m17.7 17.7 1.4 1.4|M2 12h2|M20 12h2|m6.3 17.7-1.4 1.4|m19.1 4.9-1.4 1.4',
  moon: 'M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z',
  auto: 'M2 4h20v12H2z|M8 20h8|M12 16v4',
  image: 'M3 3h18v18H3z|M9 10a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z|m21 15-5-5L5 21',
  video: 'm16 13 5.2 3.5a.5.5 0 0 0 .8-.4V7.9a.5.5 0 0 0-.8-.4L16 11|M2 6h14v12H2z',
  audio: 'M9 18V5l12-2v13|M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z|M18 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  file: 'M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z|M14 2v5h5',
  folder: 'M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.7-.9l-.8-1.2A2 2 0 0 0 7.9 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z',
  external: 'M15 3h6v6|M10 14 21 3|M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6',
  lock: 'M5 11h14v10H5z|M7 11V7a5 5 0 0 1 10 0v4',
  chevron: 'm9 18 6-6-6-6',
  arrow: 'M5 12h14|m12 5 7 7-7 7',
  search: 'M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z|m21 21-4.3-4.3',
};
function icon(name, label) {
  const svg = s('svg', {class: 'ps-icon', viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor',
    'stroke-width': '1.7', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', focusable: 'false',
    'aria-hidden': label ? null : 'true', role: label ? 'img' : null, 'aria-label': label || null});
  for (const d of (ICONS[name] || ICONS.circle).split('|')) svg.append(s('path', {d}));
  return svg;
}

// ---------------------------------------------------------------- mount
export function mountPipelineStudio(root, options = {}) {
  const api = options.api;
  if (!api || typeof api.get !== 'function') throw new Error('Pipeline Studio needs an api with get(path)');
  const uid = `ps${++instances}`;
  const store = safeStorage(options.storage);
  const state = {
    view: 'overview',
    status: {state: 'loading', data: null, error: null},
    workflows: {state: 'loading', items: [], error: null},
    source: {state: 'loading', items: [], body: null, error: null},
    canaries: {state: 'loading', items: [], body: null, error: null},
    // 2.0: the asset library, read only when its view is first opened.
    assets: {state: 'idle', rows: [], invalid: [], error: null},
    // R31 P10: the publish drafts, read only when their view is first opened.
    publish: {state: 'idle', rows: [], uploadEnabled: false, error: null},
    draft: {state: 'idle', id: null, data: null, error: null},
    board: {state: 'idle', data: null, presets: null, error: null},
    boardRunId: '', boardFormat: 'all', boardSafeZone: false,
    selectedId: null, graph: {state: 'idle', data: null, error: null}, selectedNode: null,
    taskMode: 'all', taskQuery: '', wfQuery: '',
    appearance: ['auto', 'light', 'dark'].includes(store.get(APPEARANCE_KEY)) ? store.get(APPEARANCE_KEY) : 'auto',
    hostTheme: options.hostTheme === 'dark' ? 'dark' : 'light',
    guideOpen: store.get(GUIDE_KEY) !== '1',
    refreshing: false,
  };
  const latestGraph = M.createLatest();
  const latestLoad = M.createLatest();
  const latestAssets = M.createLatest();
  const latestPublish = M.createLatest();
  const latestDraft = M.createLatest();
  const latestBoard = M.createLatest();
  let disposed = false;
  let opener = null;
  let wfListSlot = null, wfDetailSlot = null, graphObserver = null;

  root.classList.add('ps-studio');
  const live = h('div', {class: 'ps-sr', role: 'status', 'aria-live': 'polite'});
  const navButtons = {};
  const navCounts = {};
  const crumb = h('strong', {text: 'Overview'});
  const repoLine = h('span', {class: 'ps-repo-state', text: 'Reading the repository\u2026'});
  const appearanceBtn = h('button', {type: 'button', class: 'ps-btn ps-quiet', onclick: cycleAppearance});
  const refreshBtn = h('button', {type: 'button', class: 'ps-btn', onclick: () => refresh(true)},
    icon('refresh'), h('span', {text: 'Refresh'}));
  const guideBtn = h('button', {type: 'button', class: 'ps-btn', 'aria-expanded': String(state.guideOpen),
    onclick: toggleGuide}, icon('help'), h('span', {text: 'How it works'}));
  const guideSlot = h('div');
  const viewSlot = h('div', {class: 'ps-view'});
  // 2.0: the Production studio section. page.mjs owns the element and what renders in it.
  const production = options.production && options.production.slot ? options.production : null;
  const prodSlot = production ? production.slot : null;
  const prodLabel = (production && production.label) || 'Production studio';
  let prodOpened = false;
  if (prodSlot) {
    prodSlot.classList.add('ps-production');
    prodSlot.setAttribute('tabindex', '-1');
    prodSlot.setAttribute('role', 'region');
    prodSlot.setAttribute('aria-label', prodLabel);
    prodSlot.hidden = true;
  }
  const footer = h('footer', {class: 'ps-footer'}, icon('lock'),
    h('span', {text: 'Read-only. Pipeline Studio reads the configured video-pipeline checkout and never writes to it, and it cannot start a run.'}));
  const main = h('main', {id: `${uid}-main`, class: 'ps-content', tabindex: '-1', 'aria-labelledby': `${uid}-title`},
    guideSlot, viewSlot, prodSlot, footer);
  const dialog = buildDialog();

  const nav = h('nav', {class: 'ps-nav', 'aria-label': 'Pipeline Studio sections'},
    navGroup('Visual studio', [['board', 'Studio board', 'clapper']]),
    navGroup('The program', [['overview', 'Overview', 'overview']]),
    navGroup('The results', [['outputs', 'Outputs', 'film']]),
    navGroup('The library', [['assets', 'Assets', 'image']]),
    navGroup('Publishing', [['publish', 'Publish drafts', 'external']]),
    production ? navGroup('Production', [['production', prodLabel, 'video']]) : null,
    navGroup('Legacy archive (ComfyUI)', [['workflows', 'Workflows', 'graph']]));

  const runtimeTitle = h('strong', {text: production ? 'Run controls: checking' : 'Read-only view'});
  const runtimeDetail = h('span', {text: production ? 'Views are read-only; production runs need Mac/Linux' : 'No run control \u00b7 nothing is written'});
  const runtime = h('div', {class: 'ps-runtime'}, h('span', {class: 'ps-status-dot', 'aria-hidden': 'true'}),
    h('div', null, runtimeTitle, runtimeDetail));
  const readOnlyBadge = tip(h('span', {class: 'ps-badge ps-tone-success'}, icon('lock'), 'Read-only'),
    'The page only reads files. It has no run control and never writes to the repository.', 'read-only mode');
  const runText = h('span', {text: 'Run controls: checking'});
  const runBadge = production ? h('span', {class: 'ps-badge ps-tone-muted', role: 'status', hidden: true}, icon('lock'), runText) : null;

  const shell = h('div', {class: 'ps-shell'},
    h('aside', {class: 'ps-sidebar', 'aria-label': 'Pipeline Studio'},
      h('div', {class: 'ps-brand-row'},
        h('span', {class: 'ps-brand-mark'}, icon('clapper')),
        h('div', null, h('div', {class: 'ps-brand', text: 'Pipeline Studio'}),
          h('div', {class: 'ps-kicker', text: 'Video pipeline \u00b7 read live'}))),
      h('div', {class: 'ps-repo-box'},
        h('div', {class: 'ps-label', text: 'Repository'}),
        h('div', {class: 'ps-repo-name'}, icon('folder'), h('span', {text: 'video-pipeline'})),
        repoLine),
      nav,
      h('div', {class: 'ps-sidebar-footer'},
        runtime,
        h('div', {class: 'ps-row ps-between'}, appearanceBtn,
          h('span', {class: 'ps-version', text: `v${VERSION}`})))),
    h('div', {class: 'ps-main-shell'},
      h('header', {class: 'ps-topbar'},
        h('div', {class: 'ps-breadcrumb'}, h('span', {text: 'Pipeline Studio'}), icon('chevron'), crumb),
        h('div', {class: 'ps-row ps-topbar-actions'},
          readOnlyBadge, runBadge,
          refreshBtn, guideBtn)),
      main));

  const skip = h('button', {type: 'button', class: 'ps-skip', onclick: () => main.focus()}, 'Skip to content');
  root.replaceChildren(skip, shell, live, dialog.el);

  const onKey = e => {
    if (e.key === 'Escape' && !dialog.el.open) root.classList.add('ps-tips-hidden');
  };
  const onPointer = () => root.classList.remove('ps-tips-hidden');
  root.addEventListener('keydown', onKey);
  root.addEventListener('pointermove', onPointer);
  root.addEventListener('focusin', onPointer);

  applyTheme();
  renderGuide();
  renderNav();
  renderView();
  refresh(false);

  // ------------------------------------------------------------ data
  async function refresh(announceDone) {
    if (state.refreshing) return; // one read at a time; the button stays focusable meanwhile
    const token = latestLoad.next();
    state.refreshing = true;
    // aria-disabled, not disabled: disabling the focused button would drop keyboard focus to <body>.
    refreshBtn.setAttribute('aria-disabled', 'true');
    refreshBtn.setAttribute('aria-busy', 'true');
    const first = state.status.state === 'loading';
    if (!first) announce('Refreshing from the repository\u2026');
    const [status, workflows, source, canaries] = await Promise.all([
      settleObject(get(M.ROUTES.status)),
      M.settleList(get(M.ROUTES.workflows), 'workflows'),
      M.settleList(get(M.ROUTES.sourceWork), 'source_work'),
      M.settleList(get(M.ROUTES.canaries), 'canaries'),
    ]);
    if (disposed || !latestLoad.isCurrent(token)) return;
    Object.assign(state, {status, workflows, source, canaries, refreshing: false});
    refreshBtn.removeAttribute('aria-disabled');
    refreshBtn.removeAttribute('aria-busy');
    if (state.selectedId) {
      const still = state.workflows.items.some(w => M.normalizeSummary(w).id === state.selectedId);
      if (still) loadGraph(state.selectedId, false);
      else {
        latestGraph.next(); // a late answer for the dropped selection must not redraw it
        state.selectedId = null; state.selectedNode = null; state.graph = {state: 'idle', data: null, error: null};
      }
    }
    renderNav();
    keepFocus(renderView);
    if (announceDone) announce(state.status.state === 'ready' ? 'Refreshed from the repository.' : `Refreshed. ${state.status.error?.title || ''}`);
    if (state.assets.state !== 'idle') await loadAssets(false);
    if (state.publish.state !== 'idle') await loadPublish(false);
    if (state.board.state !== 'idle') await loadBoard(false);
  }
  async function loadBoard(announceIt) {
    const token = latestBoard.next();
    state.board = {...state.board, state: 'loading', error: null};
    renderNav();
    if (state.view === 'board') keepFocus(renderView);
    try {
      const [data, presets] = await Promise.all([
        get(M.ROUTES.board),
        get(M.ROUTES.boardPresets).catch(() => ({formats: {}, styles: {}})),
      ]);
      if (disposed || !latestBoard.isCurrent(token)) return;
      const runs = Array.isArray(data?.runs) ? data.runs : [];
      if (!state.boardRunId && runs.length) state.boardRunId = runs[0].id;
      state.board = {state: runs.length ? 'ready' : 'empty', data, presets, error: null};
    } catch (err) {
      if (disposed || !latestBoard.isCurrent(token)) return;
      state.board = {state: 'unavailable', data: null, presets: null, error: M.describeError(err)};
    }
    renderNav();
    if (state.view === 'board') keepFocus(renderView);
    if (announceIt) announce(state.board.state === 'unavailable' ? `Studio board unavailable. ${state.board.error.title}.` : 'Studio board loaded.');
  }
  /** Read the publish drafts through GET /studio/publish/drafts; a newer read wins. */
  async function loadPublish(announceIt) {
    const token = latestPublish.next();
    state.publish = {...state.publish, state: 'loading', error: null};
    renderNav();
    if (state.view === 'publish') keepFocus(renderView);
    const next = await M.settleDrafts(get(M.ROUTES.publishDrafts));
    if (disposed || !latestPublish.isCurrent(token)) return;
    state.publish = next;
    renderNav();
    if (state.view === 'publish') keepFocus(renderView);
    if (announceIt) announce(next.state === 'unavailable' ? `Publish drafts unavailable. ${next.error.title}.` : `${next.rows.length} publish drafts.`);
  }
  /** Read one draft (with the sha256 of its exact bytes) for the card under the table. */
  async function loadDraft(id) {
    const token = latestDraft.next();
    state.draft = {state: 'loading', id, data: null, error: null};
    if (state.view === 'publish') keepFocus(renderView);
    let next;
    try {
      next = {state: 'ready', id, data: M.normalizeDraft(await get(M.ROUTES.publishDraft(id))), error: null};
    } catch (err) {
      next = {state: 'unavailable', id, data: null, error: M.describeError(err)};
    }
    if (disposed || !latestDraft.isCurrent(token)) return;
    state.draft = next;
    if (state.view === 'publish') keepFocus(renderView);
    announce(next.state === 'ready' ? `Draft ${next.data.title}, sha256 ${next.data.sha256}.` : `Draft unavailable. ${next.error.title}.`);
  }
  /** Read configs/assets through GET /studio/assets; a newer read wins over a slower earlier one. */
  async function loadAssets(announceIt) {
    const token = latestAssets.next();
    state.assets = {...state.assets, state: 'loading', error: null};
    renderNav();
    if (state.view === 'assets') keepFocus(renderView);
    const next = await M.settleAssets(get(M.ROUTES.assets));
    if (disposed || !latestAssets.isCurrent(token)) return;
    state.assets = next;
    renderNav();
    if (state.view === 'assets') keepFocus(renderView);
    if (announceIt) announce(next.state === 'unavailable' ? `Assets unavailable. ${next.error.title}.` : `${next.rows.length} assets.`);
  }
  function get(path) {
    try { return Promise.resolve(api.get(path)); } catch (err) { return Promise.reject(err); }
  }
  async function settleObject(promise) {
    try {
      const data = await promise;
      if (!data || typeof data !== 'object') throw Object.assign(new Error('Unexpected answer'), {body: 'The backend answer is not a ledger object.'});
      return {state: 'ready', data, error: null};
    } catch (err) {
      return {state: 'unavailable', data: null, error: M.describeError(err)};
    }
  }
  async function loadGraph(id, announceIt = true) {
    const token = latestGraph.next();
    state.selectedId = id;
    state.selectedNode = null;
    const listed = state.workflows.items.map(M.normalizeSummary).find(w => w.id === id);
    if (listed?.error) {
      // The listing already says why this file cannot be drawn; asking again would only 404.
      state.graph = {state: 'ready', data: M.normalizeGraph({id, name: listed.name, file: listed.file, error: listed.error}), error: null};
      renderWorkflowParts();
      if (announceIt) announce(`${listed.name} cannot be drawn.`);
      return;
    }
    state.graph = {state: 'loading', data: null, error: null};
    renderWorkflowParts();
    let next;
    try {
      next = {state: 'ready', data: M.normalizeGraph(await get(M.ROUTES.workflow(id))), error: null};
    } catch (err) {
      next = {state: 'unavailable', data: null, error: M.describeError(err)};
    }
    if (disposed || !latestGraph.isCurrent(token)) return; // a newer selection won
    state.graph = next;
    renderWorkflowParts();
    if (announceIt) {
      announce(next.state === 'ready'
        ? (next.data.error ? `${next.data.name} cannot be drawn.` : `${next.data.name}: ${next.data.nodes.length} nodes, ${next.data.edges.length} connections.`)
        : `Workflow unavailable. ${next.error.title}.`);
    }
  }

  // ------------------------------------------------------------ chrome
  function navGroup(title, items) {
    return h('div', {class: 'ps-nav-group'}, h('div', {class: 'ps-nav-heading', text: title}),
      items.map(([view, label, iconName]) => {
        const count = h('span', {class: 'ps-nav-count'});
        navCounts[view] = count;
        const btn = h('button', {type: 'button', 'data-key': `nav:${view}`, onclick: () => go(view)},
          icon(iconName), h('span', {text: label}), count);
        navButtons[view] = btn;
        return btn;
      }));
  }
  function renderNav() {
    for (const [view, btn] of Object.entries(navButtons)) {
      if (view === state.view) { btn.setAttribute('aria-current', 'page'); btn.classList.add('active'); }
      else { btn.removeAttribute('aria-current'); btn.classList.remove('active'); }
    }
    const st = state.status;
    setCount(navCounts.overview, st.state === 'ready' ? `${num(st.data.tranche_done)}/${num(st.data.tranche_total)}` : st.state === 'unavailable' ? '!' : '');
    setCount(navCounts.workflows, countText(state.workflows));
    const outs = [state.source, state.canaries];
    setCount(navCounts.outputs, outs.some(o => o.state === 'loading') ? '' : outs.some(o => o.state === 'unavailable') ? '!'
      : String(state.source.items.length + state.canaries.items.length));
    const lib = state.assets;
    setCount(navCounts.assets, lib.state === 'ready' || lib.state === 'empty' ? String(lib.rows.length) : lib.state === 'unavailable' ? '!' : '');
    const pub = state.publish;
    setCount(navCounts.publish, pub.state === 'ready' || pub.state === 'empty' ? String(pub.rows.length) : pub.state === 'unavailable' ? '!' : '');
    const brd = state.board;
    setCount(navCounts.board, brd.state === 'ready' || brd.state === 'empty' ? String((brd.data?.runs || []).length) : brd.state === 'unavailable' ? '!' : '');
    crumb.textContent = {overview: 'Overview', board: 'Studio board', workflows: 'Workflows', outputs: 'Outputs', assets: 'Assets', publish: 'Publish drafts', production: prodLabel}[state.view];
    repoLine.textContent = st.state === 'ready' ? `Ledger read \u00b7 status ${st.data.status || 'not stated'}`
      : st.state === 'loading' ? 'Reading the repository\u2026' : 'Ledger not readable';
    repoLine.dataset.tone = st.state === 'unavailable' ? 'danger' : '';
  }
  function countText(section) {
    return section.state === 'ready' || section.state === 'empty' ? String(section.items.length) : section.state === 'unavailable' ? '!' : '';
  }
  function setCount(el, value) {
    el.classList.toggle('ps-nav-alert', value === '!');
    el.replaceChildren(...(value === '!' ? [h('span', {'aria-hidden': 'true', text: '!'}), h('span', {class: 'ps-sr', text: 'unavailable'})]
      : value ? [h('span', {class: 'ps-sr', text: ', '}), value] : []));
  }
  function go(view) {
    if (view === state.view) { focusTitle(); return; }
    state.view = view;
    renderNav();
    renderView();
    focusTitle();
    if (view === 'assets' && state.assets.state !== 'loading') loadAssets(true);
    if (view === 'publish' && state.publish.state !== 'loading') loadPublish(true);
    if (view === 'board' && state.board.state !== 'loading') loadBoard(true);
  }
  function focusTitle() {
    if (state.view === 'production' && prodSlot) { prodSlot.focus({preventScroll: false}); return; }
    const title = root.querySelector(`#${uid}-title`);
    if (title) title.focus({preventScroll: false});
  }
  function cycleAppearance() {
    const order = ['auto', 'light', 'dark'];
    state.appearance = order[(order.indexOf(state.appearance) + 1) % order.length];
    store.set(APPEARANCE_KEY, state.appearance);
    applyTheme();
    announce(`Appearance: ${appearanceName()}.`);
  }
  function appearanceName() {
    return state.appearance === 'auto' ? `Auto (follows KiroCrew, now ${state.hostTheme})` : state.appearance === 'light' ? 'Light' : 'Dark';
  }
  function applyTheme() {
    const effective = state.appearance === 'auto' ? state.hostTheme : state.appearance;
    root.dataset.theme = effective;
    root.dataset.appearance = state.appearance;
    appearanceBtn.replaceChildren(icon(state.appearance === 'auto' ? 'auto' : state.appearance === 'light' ? 'sun' : 'moon'),
      h('span', {text: state.appearance === 'auto' ? 'Auto' : state.appearance === 'light' ? 'Light' : 'Dark'}));
    appearanceBtn.setAttribute('aria-label', `Appearance: ${appearanceName()}. Select to change.`);
    appearanceBtn.title = 'Appearance: Auto follows KiroCrew, or choose Light or Dark';
  }
  function toggleGuide() {
    state.guideOpen = !state.guideOpen;
    if (!state.guideOpen) store.set(GUIDE_KEY, '1');
    renderGuide();
    if (state.guideOpen) guideSlot.querySelector('h2')?.focus(); else guideBtn.focus();
  }
  function renderGuide() {
    guideBtn.setAttribute('aria-expanded', String(state.guideOpen));
    // aria-controls only while the guide exists: a reference to a missing id is an a11y error.
    if (state.guideOpen) guideBtn.setAttribute('aria-controls', `${uid}-guide`); else guideBtn.removeAttribute('aria-controls');
    if (!state.guideOpen) { guideSlot.replaceChildren(); return; }
    const close = () => { state.guideOpen = false; store.set(GUIDE_KEY, '1'); renderGuide(); guideBtn.focus(); announce('Guide closed. Reopen it with How it works.'); };
    guideSlot.replaceChildren(h('section', {id: `${uid}-guide`, class: 'ps-guide', 'aria-labelledby': `${uid}-guide-title`},
      h('div', {class: 'ps-guide-icon'}, icon('help')),
      h('div', {class: 'ps-guide-body'},
        h('h2', {id: `${uid}-guide-title`, tabindex: '-1', text: 'New here? Pipeline Studio in three steps'}),
        h('ol', {class: 'ps-how-steps'},
          step('Overview', 'The program ledger: tasks done, milestones, workstreams and whether the program is production-ready.', 'overview'),
          step('Workflows', 'Every ComfyUI workflow drawn as a node graph. Select a node to read its inputs; frames, frame rate and steps come only from the workflow itself.', 'workflows'),
          step('Outputs', 'Source work and runtime canaries. Select a file to preview the image, video or audio right here.', 'outputs')),
        h('p', {class: 'ps-small ps-muted', text: 'Everything is read live from the repository. Refresh re-reads it. Nothing here can change it.'})),
      h('div', {class: 'ps-guide-actions'},
        h('button', {type: 'button', class: 'ps-btn primary', onclick: close}, icon('check'), 'Got it'),
        h('button', {type: 'button', class: 'ps-icon-btn', 'aria-label': 'Dismiss the guide', title: 'Dismiss', onclick: close}, icon('x')))));
  }
  function step(title, text, view) {
    return h('li', null, h('div', null,
      h('button', {type: 'button', class: 'ps-link-btn', onclick: () => go(view)}, h('strong', {text: title}), icon('arrow')),
      h('p', {text})));
  }

  // ------------------------------------------------------------ views
  function renderView() {
    const inProduction = state.view === 'production' && !!prodSlot;
    // The production tabs live in page.mjs's element: show it, hide the read-only chrome.
    viewSlot.hidden = inProduction;
    guideSlot.hidden = inProduction;
    footer.hidden = inProduction;
    readOnlyBadge.hidden = inProduction;
    if (runBadge) runBadge.hidden = !inProduction;
    if (prodSlot) prodSlot.hidden = !inProduction;
    if (inProduction) {
      if (!prodOpened) { prodOpened = true; production.onOpen?.(); }
      return;
    }
    const view = {overview: viewOverview, board: viewBoard, workflows: viewWorkflows, outputs: viewOutputs, assets: viewAssets,
      publish: viewPublish}[state.view]();
    viewSlot.replaceChildren(view);
  }
  function header(kicker, title, lede) {
    return h('div', {class: 'ps-header'}, h('div', {class: 'ps-heading-copy'},
      h('div', {class: 'ps-kicker', text: kicker}),
      h('h1', {id: `${uid}-title`, class: 'ps-title', tabindex: '-1', text: title}),
      lede ? h('p', {class: 'ps-lede', text: lede}) : null));
  }

  // ------------------------------------------------------------ studio visual board
  function safeZoneSvg(fmt) {
    const isVert = fmt === '9:16';
    const bottomH = isVert ? 26 : fmt === '1:1' ? 14 : 12;
    const rightW = isVert ? 15 : 4;
    return s('svg', {class: 'ps-board-safe', viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true'},
      s('rect', {x: 0, y: 100 - bottomH, width: 100, height: bottomH, fill: 'rgba(220, 38, 38, 0.24)'}),
      s('rect', {x: 100 - rightW, y: 10, width: rightW, height: 90 - bottomH, fill: 'rgba(245, 158, 11, 0.20)'}),
      s('rect', {x: 4, y: 5, width: 92 - rightW, height: 95 - bottomH, fill: 'none', stroke: 'rgba(34, 197, 94, 0.78)', 'stroke-width': '0.8', 'stroke-dasharray': '3 2'}));
  }

  function openBoardInspector(card, lane) {
    const url = M.boardMediaUrl(card.root, card.rel);
    const titleText = `${lane.style_label || lane.style} \u00b7 ${card.role || card.name}`;
    dialog.title.textContent = titleText;
    dialog.path.textContent = `${card.root}:${card.rel}`;
    dialog.open.setAttribute('href', url || '#');
    dialog.open.setAttribute('aria-label', `Open ${card.name} in a new tab`);

    const mediaWrap = h('div', {class: 'ps-board-inspect-media'});
    if (card.kind === 'image') {
      mediaWrap.append(h('img', {src: url, alt: titleText}));
    } else if (card.kind === 'video') {
      mediaWrap.append(h('video', {src: url, controls: true, autoplay: true, loop: true, playsinline: true, 'aria-label': titleText}));
    }
    if (state.boardSafeZone) mediaWrap.append(safeZoneSvg(lane.format_preset || '16:9'));

    const fp = card.ffprobe || {};
    const gr = card.gate_report;
    const gateEntries = gr && gr.gates ? Object.entries(gr.gates) : [];
    const facts = h('dl', {class: 'ps-facts'},
      h('div', null, h('dt', {text: 'Model'}), h('dd', {text: card.model_key || 'unknown'})),
      h('div', null, h('dt', {text: 'Format'}), h('dd', {text: lane.format_preset || card.format_preset || '16:9'})),
      h('div', null, h('dt', {text: 'Resolution / FPS'}), h('dd', {text: fp.width ? `${fp.width}\u00d7${fp.height}${fp.fps ? ` \u00b7 ${fp.fps} fps` : ''}` : '\u2014'})),
      h('div', null, h('dt', {text: 'Duration / Elapsed'}), h('dd', {text: `${fp.duration_sec != null ? `${fp.duration_sec}s` : '\u2014'} / ${card.elapsed_sec != null ? `${card.elapsed_sec}s` : '\u2014'}`})),
      gateEntries.length ? h('div', null, h('dt', {text: 'Quality gates'}), h('dd', null,
        h('span', {class: `ps-badge ${gr.overall_pass ? 'ps-tone-success' : 'ps-tone-warning'}`, text: gr.overall_pass ? 'ALL GATES PASS' : 'NEEDS REVIEW'}),
        h('ul', {class: 'ps-list'}, gateEntries.map(([k, g]) =>
          h('li', {class: 'ps-small', text: `${g.pass ? 'PASS' : 'FAIL'} · ${k}: ${g.value} (${g.threshold})`}))))) : null,
      card.cmd ? h('div', null, h('dt', {text: 'Command'}), h('dd', null, h('pre', {class: 'ps-small ps-mono', text: card.cmd.join(' ')}))) : null,
      lane.subtitle_cues?.length ? h('div', null, h('dt', {text: 'Subtitle cues'}), h('dd', null,
        h('ul', {class: 'ps-list'}, lane.subtitle_cues.map(c => h('li', {class: 'ps-small', text: `[${c.start}s\u2013${c.end}s] ${c.text}`}))))) : null);

    dialog.body.replaceChildren(mediaWrap, facts);
    dialog.el.showModal();
    dialog.title.focus();
  }

  function boardSlotCard(label, stepNum, card, lane) {
    if (!card) {
      return h('div', {class: 'ps-board-card is-empty'},
        h('div', {class: 'ps-board-card-head'},
          h('span', {class: 'ps-kicker', text: `${stepNum}. ${label}`}),
          h('span', {class: 'ps-badge ps-tone-muted', text: 'Not run'})),
        h('div', {class: 'ps-board-empty-frame', text: 'Awaiting generation'}));
    }
    const url = M.boardMediaUrl(card.root, card.rel);
    const fp = card.ffprobe || {};
    const dims = fp.width ? `${fp.width}\u00d7${fp.height}` : '';
    const timing = fp.fps ? `${fp.fps}fps${fp.duration_sec ? ` \u00b7 ${fp.duration_sec}s` : ''}` : card.elapsed_sec ? `${card.elapsed_sec}s` : '';
    const mediaEl = card.kind === 'image'
      ? h('img', {src: url, alt: `${lane.style} ${label}`, loading: 'lazy'})
      : h('video', {
          src: url, preload: 'metadata', muted: true, loop: true, playsinline: true,
          onmouseenter: e => { e.currentTarget.play().catch(() => {}); },
          onmouseleave: e => { e.currentTarget.pause(); },
        });
    const gr = card.gate_report;
    const gateBadge = gr ? h('span', {
      class: `ps-badge ${gr.overall_pass ? 'ps-tone-success' : 'ps-tone-warning'}`,
      text: gr.overall_pass ? 'PASS' : 'REVIEW',
    }) : null;
    return h('button', {
      type: 'button',
      class: 'ps-board-card',
      'data-key': `board:${lane.id}:${label}`,
      onclick: () => openBoardInspector(card, lane),
    },
    h('div', {class: 'ps-board-card-head'},
      h('span', {class: 'ps-kicker', text: `${stepNum}. ${label}`}),
      h('div', {class: 'ps-row'}, gateBadge, h('span', {class: 'ps-badge ps-tone-accent', text: card.model_key || card.kind}))),
    h('div', {class: 'ps-board-thumb'}, mediaEl, state.boardSafeZone ? safeZoneSvg(lane.format_preset || '16:9') : null),
    h('div', {class: 'ps-board-card-foot'},
      h('span', {class: 'ps-mono', text: dims || card.name}),
      h('span', {class: 'ps-muted', text: timing})));
  }

  function viewBoard() {
    const brd = state.board;
    const head = header('Visual studio \u00b7 production wallboard', 'Studio visual board',
      'Image-to-video, FLF2V transitions, physics/dynamics, multi-format safe zones and burned-in subtitles across MLX runs.');
    if (brd.state === 'loading' || brd.state === 'idle') return h('div', null, head, loadingCard('Scanning MLX runs and media roots\u2026', 4));
    if (brd.state === 'unavailable') return h('div', null, head, errorBanner(brd.error, () => loadBoard(true), 'board'));

    const data = brd.data || {};
    const runs = Array.isArray(data.runs) ? data.runs : [];
    const audit = data.audit || {};
    const mlxModels = Array.isArray(audit.mlx_models) ? audit.mlx_models : [];

    const auditBar = h('div', {class: 'ps-card ps-board-audit'},
      h('div', {class: 'ps-row ps-between'},
        h('div', {class: 'ps-row'},
          h('strong', {text: 'Local MLX runtime'}),
          ...mlxModels.map(m => h('span', {
            class: `ps-badge ${m.installed ? 'ps-tone-success' : 'ps-tone-muted'}`,
            text: `${m.model_key} (${(m.capabilities || []).join('/')})`,
          }))),
        h('span', {
          class: 'ps-badge ps-tone-muted',
          text: `Legacy ComfyUI catalog: ${audit.comfyui_catalog_total || 0} archived (${audit.comfyui_blocked_count || 0} blocked)`,
        })));

    if (!runs.length) {
      return h('div', {class: 'ps-stack'}, head, auditBar,
        emptyState('clapper', 'No studio runs found', 'Run ~/mlx-studio/run_suite.py or configure board_roots in data/config.json.'));
    }

    const activeRun = runs.find(r => r.id === state.boardRunId) || runs[0];
    const formats = ['all', '16:9', '9:16', '1:1'];
    const toolbar = h('div', {class: 'ps-card ps-board-toolbar'},
      h('label', {class: 'ps-board-select'},
        h('span', {class: 'ps-label', text: 'Run'}),
        h('select', {
          'aria-label': 'Select studio run',
          onchange: e => { state.boardRunId = e.target.value; keepFocus(renderView); },
        }, ...runs.map(r => h('option', {value: r.id, selected: r.id === activeRun.id, text: `${r.run_id} (${r.root})`})))),
      h('div', {class: 'ps-segmented', role: 'group', 'aria-label': 'Format filter'},
        ...formats.map(f => h('button', {
          type: 'button',
          'aria-pressed': String(state.boardFormat === f),
          onclick: () => { state.boardFormat = f; keepFocus(renderView); },
          text: f === 'all' ? 'All formats' : f,
        }))),
      h('button', {
        type: 'button',
        class: 'ps-btn',
        'aria-pressed': String(state.boardSafeZone),
        onclick: () => { state.boardSafeZone = !state.boardSafeZone; keepFocus(renderView); },
        text: state.boardSafeZone ? 'Safe-zone overlay: ON' : 'Safe-zone overlay: OFF',
      }));

    const lanes = (activeRun.lanes || []).filter(l => state.boardFormat === 'all' || l.format_preset === state.boardFormat);
    const laneCards = lanes.length ? lanes.map(lane => {
      const cards = lane.cards || {};
      const bible = lane.bible || {};
      const bibleStrip = (bible.character_sheet || bible.environment_plate)
        ? h('div', {class: 'ps-board-bible'},
          bible.character_sheet ? boardSlotCard('Character Sheet', 'B1', bible.character_sheet, lane) : null,
          bible.environment_plate ? boardSlotCard('Environment Plate', 'B2', bible.environment_plate, lane) : null)
        : null;
      const slots = [
        boardSlotCard('Keyframe', 1, cards.keyframe, lane),
        boardSlotCard('Motion (I2V / LTX)', 2, cards.motion, lane),
        cards.wan_motion
          ? boardSlotCard('Motion (Wan 2.2)', 3, cards.wan_motion, lane)
          : boardSlotCard('Transition (FLF2V)', 3, cards.transition, lane),
        boardSlotCard('Subtitle & Final', 4, cards.subtitle, lane),
      ];
      return h('section', {class: 'ps-card ps-board-lane', 'data-key': `board-lane:${lane.id}`},
        h('div', {class: 'ps-board-lane-head'},
          h('div', {class: 'ps-row'},
            h('h2', {text: lane.style_label || lane.style}),
            h('span', {class: 'ps-badge ps-tone-accent', text: lane.format_preset || '16:9'}),
            lane.seed != null ? h('span', {class: 'ps-badge ps-tone-muted', text: `seed ${lane.seed}`}) : null),
          lane.physics_notes?.length ? h('div', {class: 'ps-row'},
            ...lane.physics_notes.map(n => h('span', {class: 'ps-chip', text: n}))) : null),
        bibleStrip,
        h('div', {class: 'ps-board-strip'}, ...slots));
    }) : [emptyState('film', 'No lanes match this format', 'Switch the format filter above to view all lanes in this run.')];

    return h('div', {class: 'ps-stack'}, head, auditBar, toolbar, ...laneCards);
  }

  function viewOverview() {
    const st = state.status;
    const head = header('Overview \u00b7 program ledger', 'Program ledger',
      st.state === 'ready' && typeof st.data.completion === 'string' && st.data.completion.trim() ? M.truncate(st.data.completion, 400)
        : 'Tasks, milestones, workstreams and readiness, read live from configs/programs/youtube-studio-program-v1.json.');
    if (st.state === 'loading') return h('div', null, head, loadingCard('Reading the program ledger\u2026', 4), metricsRow());
    if (st.state === 'unavailable') return h('div', null, head, errorBanner(st.error, () => refresh(true), 'status'), metricsRow());
    const d = st.data;
    const total = num(d.tranche_total), done = num(d.tranche_done);
    const pct = total ? Math.round((done / total) * 100) : 0;
    const ready = M.readyLabel(d.production_ready);
    const tasksId = `${uid}-tasks`;
    return h('div', null, head,
      h('section', {class: 'ps-card ps-hero', 'aria-labelledby': `${uid}-hero`},
        h('div', {class: 'ps-hero-copy'},
          h('div', {class: 'ps-kicker', text: 'Immediate tranche'}),
          h('h2', {id: `${uid}-hero`}, `${done} of ${total} tasks done.`, h('br'), h('em', {text: total ? `${pct}% of the tranche.` : 'The tranche lists no tasks yet.'})),
          h('div', {class: 'ps-row'},
            h('span', {class: `ps-badge ps-tone-${M.statusTone(d.status)}`}, `Program status: ${d.status || 'not stated'}`),
            tip(h('span', {class: `ps-badge ps-tone-${ready.tone}`}, `Production ready: ${ready.text}`),
              'The ledger\u2019s production_ready flag. \u201cNot stated\u201d means the ledger has no such field.', 'production ready')),
          h('div', {class: 'ps-row ps-hero-actions'},
            h('button', {type: 'button', class: 'ps-btn primary', onclick: () => { const t = root.querySelector(`#${tasksId}`); t?.scrollIntoView({block: 'start'}); t?.focus({preventScroll: true}); }},
              'Open the ledger tasks', icon('arrow')),
            h('button', {type: 'button', class: 'ps-btn', onclick: () => go('workflows')}, 'Browse workflows', icon('arrow')))),
        h('div', {class: 'ps-ring-wrap'},
          h('div', {class: 'ps-ring', style: `--ps-progress:${pct}%`, role: 'img', 'aria-label': `${done} of ${total} tasks done, ${pct} percent`},
            h('div', null, h('strong', null, String(done), h('small', {text: `/${total}`})), h('span', {text: 'tasks done'}))),
          h('p', {class: 'ps-small ps-muted', text: 'Counted from immediate_tranche in the ledger.'}))),
      metricsRow(),
      h('div', {class: 'ps-two'}, milestonesCard(d), workstreamsCard(d)),
      tasksCard(d, tasksId));
  }

  function metricsRow() {
    const st = state.status;
    const ms = st.state === 'ready' ? (Array.isArray(st.data.milestones) ? st.data.milestones : []) : [];
    const msDone = ms.filter(m => M.statusTone(m?.status) === 'success').length;
    const outs = state.source.items.length + state.canaries.items.length;
    const outState = [state.source, state.canaries].some(o => o.state === 'loading') ? 'loading'
      : [state.source, state.canaries].some(o => o.state === 'unavailable') ? 'unavailable' : 'ready';
    return h('div', {class: 'ps-metrics', role: 'list', 'aria-label': 'Repository at a glance'},
      metric('Ledger tasks', 'check', st.state, st.state === 'ready' ? `${num(st.data.tranche_done)}/${num(st.data.tranche_total)}` : '', 'done in the tranche'),
      metric('Milestones', 'overview', st.state, st.state === 'ready' ? `${msDone}/${ms.length}` : '', 'completed'),
      metric('Workflows', 'graph', state.workflows.state === 'empty' ? 'ready' : state.workflows.state, String(state.workflows.items.length), 'ComfyUI graphs', () => go('workflows')),
      metric('Outputs', 'film', outState, String(outs), 'source work and canaries', () => go('outputs')));
  }
  function metric(label, iconName, sectionState, value, sub, onclick) {
    const body = [
      h('div', {class: 'ps-row ps-between'}, h('span', {class: 'ps-metric-label', text: label}), icon(iconName)),
      sectionState === 'loading' ? h('span', {class: 'ps-skeleton ps-skeleton-num', 'aria-label': 'loading'})
        : sectionState === 'unavailable' ? h('strong', {class: 'ps-metric-value ps-unavailable', text: '\u2014'})
          : h('strong', {class: 'ps-metric-value', text: value}),
      h('span', {class: 'ps-small ps-muted', text: sectionState === 'unavailable' ? 'Unavailable' : sectionState === 'loading' ? 'Reading\u2026' : sub}),
    ];
    if (onclick) return h('div', {role: 'listitem'}, h('button', {type: 'button', class: 'ps-card ps-metric ps-metric-link', onclick,
      'aria-label': `${label}: ${sectionState === 'ready' ? `${value} ${sub}` : sectionState}. Open ${label}.`}, body));
    return h('div', {role: 'listitem', class: 'ps-card ps-metric'}, body);
  }

  function milestonesCard(d) {
    const ms = (Array.isArray(d.milestones) ? d.milestones : []).filter(m => m && typeof m === 'object');
    return h('section', {class: 'ps-card', 'aria-labelledby': `${uid}-ms`},
      sectionHeading(`${uid}-ms`, 'Milestones', 'overview', `${ms.length}`),
      ms.length ? h('ol', {class: 'ps-timeline'}, ms.map(m => h('li', null,
        h('span', {class: `ps-timeline-dot ps-dot-${M.statusTone(m.status)}`, 'aria-hidden': 'true'}),
        h('div', null,
          h('strong', null, h('span', {class: 'ps-mono', text: m.id || '\u2014'}), ' ', m.name || ''),
          h('span', {class: `ps-badge ps-tone-${M.statusTone(m.status)}`, text: m.status || 'not stated'})))))
        : emptyState('overview', 'No milestones', 'The ledger lists no milestones.'));
  }
  function workstreamsCard(d) {
    const ws = (Array.isArray(d.workstreams) ? d.workstreams : []).filter(w => w && typeof w === 'object');
    return h('section', {class: 'ps-card', 'aria-labelledby': `${uid}-ws`},
      sectionHeading(`${uid}-ws`, 'Workstreams', 'graph', `${ws.length}`),
      ws.length ? h('ul', {class: 'ps-list'}, ws.map(w => h('li', {class: 'ps-record'},
        h('div', {class: 'ps-row ps-between'},
          h('strong', null, h('span', {class: 'ps-mono', text: w.id || '\u2014'}), ' ', w.name || ''),
          h('span', {class: `ps-badge ps-tone-${M.statusTone(w.status)}`, text: w.status || 'not stated'})),
        w.first_missing_proof ? h('p', {class: 'ps-small ps-muted'}, h('span', {class: 'ps-label-inline', text: 'First missing proof: '}), String(w.first_missing_proof)) : null)))
        : emptyState('graph', 'No workstreams', 'The ledger lists no workstreams.'));
  }

  function tasksCard(d, id) {
    const tasks = (Array.isArray(d.tasks) ? d.tasks : []).filter(t => t && typeof t === 'object');
    const open = tasks.filter(t => !t.done).length;
    const tbodySlot = h('div');
    const counts = {all: tasks.length, open, done: tasks.length - open};
    const segs = ['all', 'open', 'done'].map(mode => h('button', {type: 'button', class: 'ps-seg', 'data-key': `seg:${mode}`,
      'aria-pressed': String(state.taskMode === mode), onclick: e => {
        state.taskMode = mode;
        for (const b of e.currentTarget.parentElement.children) b.setAttribute('aria-pressed', String(b === e.currentTarget));
        renderRows();
      }}, `${mode[0].toUpperCase()}${mode.slice(1)} `, h('span', {class: 'ps-seg-count', text: String(counts[mode])})));
    const search = h('input', {type: 'search', class: 'ps-input', id: `${uid}-task-q`, 'data-key': 'task-filter',
      placeholder: 'Filter by id, task, workstream\u2026', value: state.taskQuery, autocomplete: 'off',
      oninput: e => { state.taskQuery = e.target.value; renderRows(); }});
    function renderRows() {
      const rows = M.filterTasks(tasks, state.taskMode, state.taskQuery);
      if (!tasks.length) { tbodySlot.replaceChildren(emptyState('check', 'No ledger tasks', 'The immediate tranche lists no tasks.')); return; }
      if (!rows.length) { tbodySlot.replaceChildren(emptyState('search', 'No tasks match', 'Change the filter or the search text.')); return; }
      tbodySlot.replaceChildren(h('div', {class: 'ps-table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Ledger tasks table'},
        h('table', {class: 'ps-table'},
          h('caption', {class: 'ps-sr', text: `${rows.length} of ${tasks.length} ledger tasks`}),
          h('thead', null, h('tr', null, ['Status', 'ID', 'Task', 'Workstream', 'Milestone'].map(t => h('th', {scope: 'col', text: t})))),
          h('tbody', null, rows.map(t => h('tr', {class: t.done ? 'ps-done' : ''},
            h('td', null, h('span', {class: `ps-task-state ${t.done ? 'done' : 'open'}`}, icon(t.done ? 'check' : 'circle'), t.done ? 'Done' : 'Open')),
            h('td', {class: 'ps-mono', text: t.id || '\u2014'}),
            h('td', {text: t.task || ''}),
            h('td', null, t.workstream_id ? h('span', {class: 'ps-badge', text: t.workstream_id}) : '\u2014'),
            h('td', {class: 'ps-mono', text: t.milestone_id || '\u2014'})))))));
    }
    renderRows();
    return h('section', {class: 'ps-card', id, tabindex: '-1', 'aria-labelledby': `${id}-h`},
      h('div', {class: 'ps-row ps-between ps-card-head'},
        sectionHeading(`${id}-h`, 'Ledger tasks', 'check', `${counts.done}/${counts.all} done`),
        h('div', {class: 'ps-row'},
          h('div', {class: 'ps-segmented', role: 'group', 'aria-label': 'Show tasks'}, segs),
          h('label', {class: 'ps-search', for: `${uid}-task-q`}, icon('search'), h('span', {class: 'ps-sr', text: 'Filter tasks'}), search))),
      tbodySlot);
  }

  // ---- workflows
  function viewWorkflows() {
    const head = header('The pipeline \u00b7 ComfyUI workflows', 'Workflows',
      'Each pipeline/workflows/*.json drawn as a node graph. Frames, frame rate and sampler steps come only from the workflow\u2019s own inputs; a figure it does not state shows as a dash.');
    const wf = state.workflows;
    if (wf.state === 'loading') return h('div', null, head, loadingCard('Reading pipeline/workflows\u2026', 5));
    if (wf.state === 'unavailable') return h('div', null, head, errorBanner(wf.error, () => refresh(true), 'workflows'));
    if (wf.state === 'empty') return h('div', null, head, h('div', {class: 'ps-card'}, emptyState('graph', 'No workflows yet', 'pipeline/workflows holds no .json files in the configured repository.')));
    wfListSlot = h('div', {class: 'ps-wf-items'});
    wfDetailSlot = h('div', {class: 'ps-wf-detail-body'});
    const filter = h('input', {type: 'search', class: 'ps-input', id: `${uid}-wf-q`, 'data-key': 'wf-filter', value: state.wfQuery,
      placeholder: 'Filter workflows\u2026', autocomplete: 'off', oninput: e => { state.wfQuery = e.target.value; renderWfList(); }});
    renderWorkflowParts();
    return h('div', null, head, h('div', {class: 'ps-wf-grid'},
      h('section', {class: 'ps-card ps-wf-list', 'aria-labelledby': `${uid}-wfl`},
        sectionHeading(`${uid}-wfl`, 'All workflows', 'graph', String(wf.items.length)),
        h('label', {class: 'ps-search', for: `${uid}-wf-q`}, icon('search'), h('span', {class: 'ps-sr', text: 'Filter workflows'}), filter),
        wfListSlot),
      h('section', {class: 'ps-card ps-wf-detail', 'aria-label': 'Selected workflow', 'aria-busy': String(state.graph.state === 'loading')}, wfDetailSlot)));
  }
  function renderWorkflowParts() {
    if (state.view !== 'workflows' || !wfListSlot) return;
    keepFocus(() => { renderWfList(); renderWfDetail(); }, state.selectedId ? `wf:${state.selectedId}` : null);
  }
  function renderWfList() {
    if (!wfListSlot) return;
    const q = state.wfQuery.trim().toLowerCase();
    const items = state.workflows.items.map(M.normalizeSummary).filter(w => !q || `${w.name} ${w.id}`.toLowerCase().includes(q));
    if (!items.length) { wfListSlot.replaceChildren(emptyState('search', 'No workflows match', 'Change the filter text.')); return; }
    wfListSlot.replaceChildren(h('ul', {class: 'ps-wf-ul', 'aria-label': 'Workflows'}, items.map(w => {
      const selected = w.id === state.selectedId;
      const meta = w.error ? 'Cannot be read'
        : [w.nodeCount !== null ? `${w.nodeCount} nodes` : null,
          w.duration !== null ? `${M.formatValue(w.duration, ' s')}${w.fps !== null ? ` @ ${M.formatValue(w.fps, ' fps')}` : ''}` : (w.frames !== null ? `${w.frames} frames` : null),
          w.steps !== null ? `${w.steps} steps` : null].filter(Boolean).join(' \u00b7 ') || 'No timing stated';
      return h('li', null, h('button', {type: 'button', class: `ps-wf-item${selected ? ' selected' : ''}${w.error ? ' broken' : ''}`,
        'data-key': `wf:${w.id}`, 'aria-current': selected ? 'true' : null, title: w.file || w.id,
        onclick: () => loadGraph(w.id)},
        h('span', {class: 'ps-wf-name'}, w.error ? icon('alert') : null, h('span', {text: pretty(w.name)})),
        h('span', {class: 'ps-wf-meta', text: meta})));
    })));
  }
  function renderWfDetail() {
    if (!wfDetailSlot) return;
    wfDetailSlot.closest('.ps-wf-detail')?.setAttribute('aria-busy', String(state.graph.state === 'loading'));
    const g = state.graph;
    if (g.state === 'idle') { wfDetailSlot.replaceChildren(emptyState('graph', 'Select a workflow', 'Choose one on the left to draw its node graph and read its timing figures.')); return; }
    if (g.state === 'loading') { wfDetailSlot.replaceChildren(loadingInline('Drawing the workflow graph\u2026')); return; }
    if (g.state === 'unavailable') { wfDetailSlot.replaceChildren(errorBanner(g.error, () => loadGraph(state.selectedId), 'graph')); return; }
    const w = g.data;
    const top = h('div', {class: 'ps-wf-head'},
      h('h2', {text: pretty(w.name || w.id)}), w.file ? h('code', {class: 'ps-path', text: w.file}) : null);
    if (w.error) {
      wfDetailSlot.replaceChildren(top, h('div', {class: 'ps-banner ps-warn', role: 'note'}, icon('alert'),
        h('div', null, h('strong', {text: 'This workflow cannot be drawn'}), h('p', {text: w.error}),
          h('p', {class: 'ps-small ps-muted', text: 'Pipeline Studio reads ComfyUI API-format JSON: an object of numbered nodes, each with class_type and inputs.'}))));
      return;
    }
    if (!w.nodes.length) { wfDetailSlot.replaceChildren(top, emptyState('graph', 'No nodes', 'This workflow file holds no ComfyUI nodes.')); return; }
    const facts = h('div', {class: 'ps-facts', role: 'list', 'aria-label': 'Timing figures'},
      M.timingFacts(w.analysis).map(f => h('div', {class: 'ps-fact', role: 'listitem'},
        h('div', {class: 'ps-row ps-between'}, h('span', {class: 'ps-metric-label', text: f.label}), tip(null, f.tip, f.label)),
        h('strong', {class: f.value === null ? 'ps-unstated' : '', text: M.formatValue(f.value, f.unit)}),
        h('span', {class: 'ps-small ps-muted', text: f.value === null ? 'not stated' : 'from its inputs'}))),
      w.peakGib !== null ? h('div', {class: 'ps-fact', role: 'listitem'}, h('span', {class: 'ps-metric-label', text: 'Peak temporary'}),
        h('strong', {text: `~${M.formatValue(w.peakGib)} GiB`}), h('span', {class: 'ps-small ps-muted', text: 'resource envelope'})) : null);
    const nodePanel = h('div', {class: 'ps-node-panel', 'aria-live': 'polite'});
    const graphView = drawGraph(w, nodePanel);
    renderNodePanel(w, nodePanel);
    wfDetailSlot.replaceChildren(top, facts, graphView, nodePanel);
    append(wfDetailSlot, [
      w.comment ? h('p', {class: 'ps-small ps-muted', text: M.truncate(w.comment, 400)}) : null,
      w.notes ? h('p', {class: 'ps-small ps-muted'}, h('span', {class: 'ps-label-inline', text: 'Performance notes: '}), M.truncate(w.notes, 400)) : null,
      w.analysis.params.length ? h('details', null, h('summary', {text: `All numeric parameters (${w.analysis.params.length})`}),
        h('div', {class: 'ps-table-wrap'}, h('table', {class: 'ps-table ps-compact'},
          h('thead', null, h('tr', null, ['Node', 'Class', 'Input', 'Value'].map(t => h('th', {scope: 'col', text: t})))),
          h('tbody', null, w.analysis.params.map(p => h('tr', null, h('td', {class: 'ps-mono', text: p.node}), h('td', {text: p.class}),
            h('td', {text: p.name}), h('td', {class: 'ps-mono', text: M.formatValue(p.value)}))))))) : null,
      w.edges.length ? h('details', null, h('summary', {text: `Connections (${w.edges.length})`}),
        h('div', {class: 'ps-table-wrap'}, h('table', {class: 'ps-table ps-compact'},
          h('thead', null, h('tr', null, ['From node', 'To node', 'Input'].map(t => h('th', {scope: 'col', text: t})))),
          h('tbody', null, w.edges.map(e => h('tr', null, h('td', {class: 'ps-mono', text: `${e.from} \u00b7 ${titleOf(w, e.from)}`}),
            h('td', {class: 'ps-mono', text: `${e.to} \u00b7 ${titleOf(w, e.to)}`}), h('td', {text: e.input}))))))) : null]);
  }
  function titleOf(w, id) { return w.nodes.find(n => n.id === id)?.title || ''; }
  function nodeRole(cls) {
    const c = String(cls);
    if (/sampler|scheduler/i.test(c)) return 'sampler';
    if (/save|preview|combine|createvideo|output|export/i.test(c)) return 'output';
    if (/load|checkpoint|unet|clip(?!text)|vae(?!decode|encode)/i.test(c)) return 'loader';
    return 'step';
  }
  function drawGraph(w, nodePanel) {
    const layout = M.layoutGraph(w.nodes, w.edges);
    const NW = 176, NH = 56, CG = 48, RG = 14, PAD = 16;
    const rows = layout.columns.reduce((m, c) => Math.max(m, c.length), 1);
    const width = PAD * 2 + layout.columns.length * NW + Math.max(0, layout.columns.length - 1) * CG;
    const height = PAD * 2 + rows * NH + (rows - 1) * RG + 40;
    const pos = {};
    layout.columns.forEach((col, ci) => {
      const offset = ((rows - col.length) * (NH + RG)) / 2;
      col.forEach((id, ri) => { pos[id] = {x: PAD + ci * (NW + CG), y: PAD + offset + ri * (NH + RG)}; });
    });
    const marker = `${uid}-arrow`;
    const edgeEls = [];
    const svg = s('svg', {class: 'ps-graph', width, height, viewBox: `0 0 ${width} ${height}`, role: 'group',
      'aria-label': `Node graph of ${w.name}: ${w.nodes.length} nodes in ${layout.columns.length} columns. Tab to a node and press Enter to read its inputs.`},
      s('defs', null, s('marker', {id: marker, viewBox: '0 0 10 10', refX: '9', refY: '5', markerWidth: '7', markerHeight: '7', orient: 'auto-start-reverse'},
        s('path', {d: 'M0 0 10 5 0 10z', class: 'ps-arrow'}))));
    const edgeLayer = s('g', {class: 'ps-edges', 'aria-hidden': 'true'});
    for (const e of w.edges) {
      const a = pos[e.from], b = pos[e.to];
      if (!a || !b || e.from === e.to) continue;
      const back = layout.level[e.to] <= layout.level[e.from];
      const x1 = a.x + NW, y1 = a.y + NH / 2, x2 = b.x, y2 = b.y + NH / 2;
      const d = back ? `M${a.x + NW / 2} ${a.y + NH} C${a.x + NW / 2} ${height - 6} ${b.x + NW / 2} ${height - 6} ${b.x + NW / 2} ${b.y + NH}`
        : `M${x1} ${y1} C${x1 + CG / 1.6} ${y1} ${x2 - CG / 1.6} ${y2} ${x2 - 2} ${y2}`;
      const path = s('path', {d, class: `ps-edge${back ? ' back' : ''}`, 'marker-end': `url(#${marker})`, 'data-from': e.from, 'data-to': e.to});
      edgeEls.push(path);
      edgeLayer.append(path);
    }
    svg.append(edgeLayer);
    const nodeLayer = s('g', {class: 'ps-nodes'});
    for (const n of w.nodes) {
      const p = pos[n.id];
      if (!p) continue;
      const role = nodeRole(n.class);
      const selected = state.selectedNode === n.id;
      const inputs = Object.keys(n.inputs).length;
      const g = s('g', {class: `ps-node ps-node-${role}${selected ? ' selected' : ''}`, transform: `translate(${p.x} ${p.y})`,
        tabindex: '0', role: 'button', 'data-key': `node:${n.id}`, 'aria-pressed': String(selected),
        'aria-label': `Node ${n.id}: ${n.title}, ${n.class}, ${inputs} input${inputs === 1 ? '' : 's'}`},
        s('title', {text: `${n.title} \u00b7 ${n.class} \u00b7 node ${n.id}`}),
        s('rect', {class: 'ps-node-box', width: NW, height: NH, rx: '10'}),
        s('rect', {class: 'ps-node-stripe', width: '4', height: NH - 16, x: '7', y: '8', rx: '2'}),
        s('text', {class: 'ps-node-title', x: '20', y: '23', text: M.truncate(n.title, 20)}),
        s('text', {class: 'ps-node-class', x: '20', y: '41', text: M.truncate(n.class, 24)}),
        s('text', {class: 'ps-node-id', x: NW - 10, y: '23', 'text-anchor': 'end', text: `#${M.truncate(n.id, 5)}`}));
      const pick = () => {
        state.selectedNode = state.selectedNode === n.id ? null : n.id;
        for (const other of nodeLayer.children) {
          const on = other === g && state.selectedNode === n.id;
          other.classList.toggle('selected', on);
          other.setAttribute('aria-pressed', String(on));
        }
        for (const el of edgeEls) {
          const touch = state.selectedNode && (el.dataset.from === state.selectedNode || el.dataset.to === state.selectedNode);
          el.classList.toggle('active', !!touch);
          el.classList.toggle('dim', !!state.selectedNode && !touch);
        }
        renderNodePanel(w, nodePanel);
      };
      g.addEventListener('click', pick);
      g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
      nodeLayer.append(g);
    }
    svg.append(nodeLayer);
    const legend = h('ul', {class: 'ps-legend', 'aria-label': 'Node colours'},
      [['loader', 'Loads a model or file'], ['step', 'Processing step'], ['sampler', 'Sampler or scheduler'], ['output', 'Saves or combines output']]
        .map(([role, text]) => h('li', null, h('span', {class: `ps-swatch ps-node-${role}`, 'aria-hidden': 'true'}), text)),
      w.edges.some(e => layout.level[e.to] <= layout.level[e.from]) ? h('li', null, h('span', {class: 'ps-swatch ps-swatch-back', 'aria-hidden': 'true'}), 'Loops back (cycle)') : null);
    const scroller = h('div', {class: 'ps-graph-scroll', tabindex: '-1'}, svg);
    const hint = h('span', {class: 'ps-graph-hint', hidden: true}, icon('arrow'), `Scroll sideways to see all ${layout.columns.length} columns`);
    const fitBtn = h('button', {type: 'button', class: 'ps-btn ps-quiet', 'aria-pressed': 'false',
      title: 'Shrink the whole graph to the card width, or show it at actual size'});
    const setFit = on => {
      scroller.classList.toggle('fit', on);
      fitBtn.setAttribute('aria-pressed', String(on));
      fitBtn.replaceChildren(icon('overview'), 'Fit to width'); // one label; aria-pressed carries the state
      requestAnimationFrame(measure);
    };
    const measure = () => { if (scroller.isConnected) hint.hidden = !(scroller.scrollWidth > scroller.clientWidth + 2); };
    let chosen = false;
    fitBtn.addEventListener('click', () => { chosen = true; setFit(!scroller.classList.contains('fit')); });
    setFit(false);
    // Fit by default when that keeps text at 72% or more of its size; otherwise scroll at actual size.
    requestAnimationFrame(() => { if (!chosen && scroller.isConnected && width * 0.72 <= scroller.clientWidth && width > scroller.clientWidth) setFit(true); });
    graphObserver?.disconnect();
    graphObserver = typeof ResizeObserver === 'function' ? new ResizeObserver(measure) : null;
    graphObserver?.observe(scroller);
    return h('figure', {class: 'ps-graph-figure'},
      h('div', {class: 'ps-row ps-between ps-graph-tools'},
        h('span', {class: 'ps-small ps-muted', text: `${w.nodes.length} nodes \u00b7 ${w.edges.length} connections \u00b7 select a node to read its inputs`}),
        h('div', {class: 'ps-row'}, hint, fitBtn)),
      scroller,
      h('figcaption', null, legend));
  }
  function renderNodePanel(w, panel) {
    const n = w.nodes.find(x => x.id === state.selectedNode);
    if (!n) { panel.replaceChildren(h('p', {class: 'ps-small ps-muted ps-node-hint'}, icon('info'), 'Select a node in the graph (or Tab to it and press Enter) to read its inputs.')); return; }
    const rows = M.nodeInputs(n, w.edges);
    panel.replaceChildren(h('div', {class: 'ps-node-card'},
      h('div', {class: 'ps-row ps-between'},
        h('div', null, h('div', {class: 'ps-kicker', text: `Node ${n.id}`}), h('h3', {text: n.title}), h('code', {class: 'ps-path', text: n.class})),
        h('button', {type: 'button', class: 'ps-icon-btn', 'aria-label': 'Close node details', onclick: () => {
          const g = panel.parentElement?.querySelector(`[data-key="node:${CSS.escape(n.id)}"]`);
          g?.dispatchEvent(new MouseEvent('click')); g?.focus();
        }}, icon('x'))),
      rows.length ? h('table', {class: 'ps-table ps-compact'}, h('caption', {class: 'ps-sr', text: `Inputs of node ${n.id}`}),
        h('thead', null, h('tr', null, h('th', {scope: 'col', text: 'Input'}), h('th', {scope: 'col', text: 'Value'}))),
        h('tbody', null, rows.map(r => h('tr', null, h('td', {text: r.name}),
          h('td', {class: r.linked ? 'ps-linked' : 'ps-mono', text: M.truncate(r.value, 240)})))))
        : h('p', {class: 'ps-small ps-muted', text: 'This node has no inputs.'})));
  }

  // ---- outputs
  function viewOutputs() {
    return h('div', null,
      header('The results \u00b7 rendered outputs', 'Outputs',
        'Mica source work and runtime canaries from the repository. Select a file to preview it here; nothing is copied or changed.'),
      sourceSection(), canarySection());
  }
  function sourceSection() {
    const sec = state.source;
    const root = sec.body?.root || M.SOURCE_WORK_ROOT;
    return h('section', {class: 'ps-card ps-outputs', 'aria-labelledby': `${uid}-sw`},
      sectionHeading(`${uid}-sw`, 'Mica source work', 'image', sec.state === 'ready' || sec.state === 'empty' ? String(sec.items.length) : ''),
      h('code', {class: 'ps-path', text: root}),
      sec.state === 'loading' ? loadingInline('Reading source work\u2026')
        : sec.state === 'unavailable' ? errorBanner(sec.error, () => refresh(true), 'source')
          : sec.state === 'empty' ? emptyState('image', 'No source work', `No folders under ${root}.`)
            : h('div', {class: 'ps-sw-grid'}, sec.items.filter(item => item && typeof item === 'object').map((item, i) => {
              const files = M.sourceWorkFiles(item, root);
              const name = String(item.id ?? '');
              // Ids from the position, not the name: "sw 1" and "sw_1" must not share one.
              return h('article', {class: 'ps-sw-item', 'aria-labelledby': `${uid}-sw-${i}`},
                h('div', {class: 'ps-row ps-between'}, h('h3', {id: `${uid}-sw-${i}`, text: name}),
                  h('span', {class: 'ps-badge', text: `${files.length} file${files.length === 1 ? '' : 's'}`})),
                files.length ? h('ul', {class: 'ps-tiles', 'aria-label': `Files of ${name}`}, files.map(f => h('li', null, fileTile(f))))
                  : h('p', {class: 'ps-small ps-muted', text: 'No previewable files.'}),
                item.status_excerpt ? h('details', null, h('summary', {text: 'Status note'}),
                  h('pre', {class: 'ps-pre', text: M.truncate(item.status_excerpt, 400)})) : null);
            })));
  }
  function canarySection() {
    const sec = state.canaries;
    const root = sec.body?.root || M.CANARY_ROOT;
    return h('section', {class: 'ps-card ps-outputs', 'aria-labelledby': `${uid}-cn`},
      sectionHeading(`${uid}-cn`, 'Runtime canaries & rendered outputs', 'video', sec.state === 'ready' || sec.state === 'empty' ? String(sec.items.length) : ''),
      h('code', {class: 'ps-path', text: root}),
      sec.state === 'loading' ? loadingInline('Reading runtime canaries\u2026')
        : sec.state === 'unavailable' ? errorBanner(sec.error, () => refresh(true), 'canaries')
          : sec.state === 'empty' ? emptyState('video', 'No canaries', `Nothing previewable under ${root}.`)
            : h('ul', {class: 'ps-canaries'}, canaryRows(sec.items.filter(e => e && typeof e === 'object'), root)));
  }
  function canaryRows(items, root) {
    const folders = items.filter(e => Array.isArray(e?.artifacts));
    const loose = items.filter(e => !Array.isArray(e?.artifacts)).flatMap(e => M.canaryFiles(e, root));
    const row = (iconName, title, files, note) => {
      const media = files.filter(f => f.kind !== 'data');
      const records = files.filter(f => f.kind === 'data');
      return h('li', {class: 'ps-canary'},
        h('div', {class: 'ps-canary-name'}, icon(iconName), h('strong', {text: title}),
          note ? h('span', {class: 'ps-small ps-muted', text: note}) : null),
        media.length ? h('ul', {class: 'ps-tiles', 'aria-label': `Previews in ${title}`}, media.map(f => h('li', null, fileTile(f)))) : null,
        records.length ? h('div', {class: 'ps-records'}, h('span', {class: 'ps-small ps-muted', text: 'Records'}),
          h('ul', {class: 'ps-chips', 'aria-label': `Records in ${title}`}, records.map(f => h('li', null, fileTile(f))))) : null,
        !files.length ? h('p', {class: 'ps-small ps-muted', text: 'No previewable files in this folder.'}) : null);
    };
    return [
      ...folders.map(e => row('folder', e.name, M.canaryFiles(e, root), `${e.artifacts.length} file${e.artifacts.length === 1 ? '' : 's'}`)),
      loose.length ? row('file', 'Files at the top of the folder', loose, `${loose.length}`) : null,
    ];
  }
  function fileTile(f) {
    if (f.kind === 'data') {
      return tip(h('span', {class: 'ps-tile ps-tile-data'}, icon('file'), h('span', {class: 'ps-tile-name', text: f.name})),
        'A JSON record. It is listed, but /api/file serves only images, video and audio.', f.name);
    }
    const label = {image: 'Image', video: 'Video', audio: 'Audio'}[f.kind];
    const size = f.size != null ? ` \u00b7 ${M.formatBytes(f.size)}` : '';
    const url = M.fileUrl(f.path);
    if (!url) {
      return h('span', {class: 'ps-tile ps-tile-data', title: 'This file name cannot be put in a link, so it cannot be previewed.'},
        icon('alert'), h('span', {class: 'ps-tile-name', text: f.name}));
    }
    return h('button', {type: 'button', class: `ps-tile ps-tile-${f.kind}`, 'data-key': `file:${f.path}`,
      'aria-label': `Preview ${label.toLowerCase()} ${f.name}`, title: f.path, onclick: e => openPreview(f, e.currentTarget)},
      f.kind === 'image' ? h('span', {class: 'ps-thumb'}, h('img', {src: url, alt: '', loading: 'lazy', decoding: 'async'}))
        : h('span', {class: 'ps-thumb ps-thumb-icon'}, icon(f.kind), h('span', {class: 'ps-play', text: f.kind === 'video' ? 'Play video' : 'Play audio'})),
      h('span', {class: 'ps-tile-name', text: f.name}),
      h('span', {class: 'ps-tile-kind', text: label + size}));
  }

  // ---- the asset library (2.0): read only, from GET /studio/assets
  function viewAssets() {
    const head = header('The library \u00b7 reusable assets', 'Assets',
      'Characters, voices, locations, props, styles and music that recipes can reuse, read from configs/assets in the configured checkout. Characters and voices need consent and a licence; an agent may use an asset only when it is marked so.');
    const lib = state.assets;
    if (lib.state === 'idle' || lib.state === 'loading') return h('div', null, head, loadingCard('Reading configs/assets\u2026', 3));
    if (lib.state === 'unavailable') return h('div', null, head, errorBanner(lib.error, () => loadAssets(true), 'assets'));
    const n = lib.invalid.length;
    const invalid = n ? h('div', {class: 'ps-banner ps-warn', role: 'status'}, icon('alert'),
      h('div', null, h('strong', {text: `${n} asset file${n === 1 ? '' : 's'} could not be read`}),
        h('ul', {class: 'ps-list'}, lib.invalid.map(e => h('li', {class: 'ps-small', text: `${e.error}: ${e.detail}`}))))) : null;
    const short = lib.scanNote ? h('div', {class: 'ps-banner ps-warn', role: 'status'}, icon('alert'),
      h('div', null, h('span', {text: lib.scanNote}))) : null;
    if (lib.state === 'empty') {
      return h('div', null, head, invalid, h('div', {class: 'ps-card'},
        emptyState('image', 'No assets yet', 'configs/assets holds no asset files in the configured checkout.')));
    }
    return h('div', null, head, invalid, short,
      h('section', {class: 'ps-card', 'aria-labelledby': `${uid}-assets`},
        sectionHeading(`${uid}-assets`, 'Asset library', 'image', String(lib.rows.length)),
        h('div', {class: 'ps-table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Assets table'},
          h('table', {class: 'ps-table'},
            h('caption', {class: 'ps-sr', text: `${lib.rows.length} assets`}),
            h('thead', null, h('tr', null, ['Asset', 'Kind', 'Consent', 'Licence', 'Agents may reuse', 'Used in']
              .map(t => h('th', {scope: 'col', text: t})))),
            h('tbody', null, lib.rows.map(r => h('tr', null,
              h('td', null, h('strong', {text: r.name}), ' ', h('span', {class: 'ps-mono ps-muted', text: r.id})),
              h('td', {text: r.kindLabel}),
              h('td', null, toneBadge(r.consent)),
              h('td', null, toneBadge(r.licence)),
              h('td', null, toneBadge(r.reuse)),
              h('td', null, h('span', {text: r.usedIn.text}),
                r.usedIn.ids.length ? h('ul', {class: 'ps-chips', 'aria-label': `Uses of ${r.name}`},
                  r.usedIn.ids.map(id => h('li', {class: 'ps-mono', text: id}))) : null))))))));
  }
  // ---- publish drafts (R31 P10): read only, from GET /studio/publish/drafts. No post button here:
  // a post needs the upload setting and a fresh confirmation of the exact sha256 shown.
  function viewPublish() {
    const head = header('Publishing \u00b7 drafts', 'Publish drafts',
      'Each draft is a file the engine wrote: the video, the chosen title and thumbnail, description, tags, chapters, AI disclosure, the rights ledger and the YouTube quota estimate. Nothing on this page posts.');
    const pub = state.publish;
    if (pub.state === 'idle' || pub.state === 'loading') return h('div', null, head, loadingCard('Reading the publish drafts\u2026', 3));
    if (pub.state === 'unavailable') return h('div', null, head, errorBanner(pub.error, () => loadPublish(true), 'publish'));
    const banner = pub.uploadEnabled
      ? h('div', {class: 'ps-banner ps-warn', role: 'status'}, icon('alert'), h('div', null,
        h('strong', {text: 'Posting is on (data/config.json).'}), ' ',
        h('span', {text: 'Each post needs its own confirmation of the exact draft sha256 shown here. This view only reads.'})))
      : h('div', {class: 'ps-banner', role: 'status'}, icon('lock'), h('div', null,
        h('strong', {text: 'Posting is off.'}), ' ',
        h('span', {text: 'Turning it on is Luis\'s decision: "youtube_upload_enabled": true in the app\'s data/config.json. Each post then needs its own confirmation of the exact draft sha256 shown here. This view only reads.'})));
    if (pub.state === 'empty') {
      return h('div', null, head, banner, h('div', {class: 'ps-card'},
        emptyState('external', 'No publish drafts yet', 'A draft appears here after the engine\'s publish-draft writes one under workspace/publish/drafts.')));
    }
    return h('div', null, head, banner,
      h('section', {class: 'ps-card', 'aria-labelledby': `${uid}-drafts`},
        sectionHeading(`${uid}-drafts`, 'Drafts', 'external', String(pub.rows.length)),
        h('div', {class: 'ps-table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Publish drafts table'},
          h('table', {class: 'ps-table'},
            h('caption', {class: 'ps-sr', text: `${pub.rows.length} publish drafts`}),
            h('thead', null, h('tr', null, ['Draft', 'Platform', 'AI disclosure', 'Quota', 'Posted', 'Draft sha256']
              .map(t => h('th', {scope: 'col', text: t})), h('th', {scope: 'col'}, h('span', {class: 'ps-sr', text: 'Actions'})))),
            h('tbody', null, pub.rows.map(r => h('tr', null,
              h('td', null, h('strong', {text: r.title}), ' ', h('span', {class: 'ps-mono ps-muted', text: r.runId})),
              h('td', {text: r.platform}),
              h('td', null, toneBadge(r.disclosure)),
              h('td', null, toneBadge(r.quota)),
              h('td', null, toneBadge(r.posted)),
              h('td', {class: 'ps-mono', text: r.sha256}),
              h('td', null, h('button', {type: 'button', class: 'ps-btn', 'data-key': `publish:show:${r.id}`,
                onclick: () => loadDraft(r.id)}, 'Show draft')))))))),
      draftCard());
  }
  function draftCard() {
    const one = state.draft;
    if (one.state === 'idle') return null;
    if (one.state === 'loading') return loadingCard('Reading the draft\u2026', 2);
    if (one.state === 'unavailable') return errorBanner(one.error, () => loadDraft(one.id), 'draft');
    const d = one.data;
    const fact = (label, ...value) => h('div', null, h('dt', {text: label}), h('dd', null, ...value));
    const list = items => items.length ? h('ul', {class: 'ps-list'}, items.map(t => h('li', {class: 'ps-small', text: t}))) : h('span', {class: 'ps-muted', text: 'none'});
    return h('section', {class: 'ps-card', 'data-key': 'publish:draft', 'aria-labelledby': `${uid}-draft`},
      sectionHeading(`${uid}-draft`, d.title, 'external', ''),
      h('dl', {class: 'ps-facts'},
        fact('Draft sha256 (what a post confirms)', h('span', {class: 'ps-mono', text: d.sha256})),
        fact('Platform \u00b7 run', h('span', {text: `${d.platform} \u00b7 ${d.runId}`})),
        fact('Video', h('span', {class: 'ps-mono', text: d.video})),
        fact('Thumbnail', h('span', {text: d.thumbnail})),
        fact('Description', h('pre', {class: 'ps-small', text: d.description})),
        fact('Tags', h('span', {text: d.tags.join(', ')})),
        fact('Hashtags', h('span', {text: d.hashtags.join(' ')})),
        fact('Chapters', list(d.chapters)),
        fact('AI disclosure', toneBadge(d.disclosure), list(d.disclosure.reasons), h('span', {class: 'ps-small', text: d.disclosure.c2pa})),
        fact('Rights ledger', h('span', {class: 'ps-mono', text: d.rights.path}), ' ',
          h('span', {class: 'ps-mono ps-muted', text: d.rights.sha256}), list(d.rights.open)),
        fact('YouTube quota', toneBadge(d.quota), list(d.quota.refusals)),
        fact('Posted', h('span', {text: d.posted ? `${d.posted.videoId} \u00b7 ${d.posted.url}` : 'Not posted'}))));
  }
  function toneBadge(cell) {
    return h('span', {class: `ps-badge ps-tone-${cell.tone}`, text: cell.text});
  }

  // ------------------------------------------------------------ preview dialog
  function buildDialog() {
    const title = h('h2', {id: `${uid}-dlg-title`, tabindex: '-1'});
    const path = h('code', {class: 'ps-path'});
    const body = h('div', {class: 'ps-dialog-media'});
    const open = h('a', {class: 'ps-btn', target: '_blank', rel: 'noopener noreferrer'}, icon('external'), 'Open in a new tab');
    const el = h('dialog', {class: 'ps-dialog', 'aria-labelledby': `${uid}-dlg-title`},
      h('div', {class: 'ps-row ps-between'}, h('div', null, h('div', {class: 'ps-kicker', text: 'Preview'}), title),
        h('button', {type: 'button', class: 'ps-icon-btn', 'aria-label': 'Close preview', onclick: () => el.close()}, icon('x'))),
      path, body,
      h('div', {class: 'ps-row ps-dialog-actions'}, open,
        h('button', {type: 'button', class: 'ps-btn primary', onclick: () => el.close()}, 'Close')));
    el.addEventListener('close', () => {
      for (const m of body.querySelectorAll('video,audio')) { m.pause(); m.removeAttribute('src'); m.load(); }
      body.replaceChildren();
      if (opener?.isConnected) opener.focus();
      opener = null;
    });
    el.addEventListener('click', e => {
      // Only a click on the backdrop closes it: the dialog's own padding is inside its box.
      if (e.target !== el) return;
      const b = el.getBoundingClientRect();
      if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) el.close();
    });
    return {el, title, path, body, open};
  }
  function openPreview(f, from) {
    opener = from;
    const url = M.fileUrl(f.path);
    dialog.title.textContent = f.name;
    dialog.path.textContent = f.path;
    dialog.open.setAttribute('href', url);
    dialog.open.setAttribute('aria-label', `Open ${f.name} in a new tab`);
    const failed = h('p', {class: 'ps-banner ps-warn', hidden: true}, icon('alert'), 'This file could not be shown in the browser. Open it in a new tab or check its format.');
    const media = f.kind === 'image' ? h('img', {src: url, alt: f.name})
      : f.kind === 'video' ? h('video', {src: url, controls: true, preload: 'metadata', playsinline: true, 'aria-label': f.name})
        : h('audio', {src: url, controls: true, preload: 'metadata', 'aria-label': f.name});
    media.addEventListener('error', () => { failed.hidden = false; media.hidden = true; });
    dialog.body.replaceChildren(media, failed);
    dialog.el.showModal();
    dialog.title.focus();
  }

  // ------------------------------------------------------------ shared pieces
  function sectionHeading(id, title, iconName, count) {
    return h('div', {class: 'ps-section-heading'}, icon(iconName), h('h2', {id, text: title}),
      count ? h('span', {class: 'ps-count', text: count}) : null);
  }
  function emptyState(iconName, title, text) {
    return h('div', {class: 'ps-empty'}, icon(iconName), h('h3', {text: title}), h('p', {text}));
  }
  function loadingCard(text, lines) {
    return h('div', {class: 'ps-card ps-loading', role: 'status', 'aria-busy': 'true'},
      h('span', {class: 'ps-sr', text}), h('div', {class: 'ps-skeleton ps-skeleton-title', 'aria-hidden': 'true'}),
      Array.from({length: lines}, () => h('div', {class: 'ps-skeleton', 'aria-hidden': 'true'})),
      h('p', {class: 'ps-small ps-muted', 'aria-hidden': 'true', text}));
  }
  function loadingInline(text) {
    return h('div', {class: 'ps-loading-inline', role: 'status', 'aria-busy': 'true'},
      h('span', {class: 'ps-spinner', 'aria-hidden': 'true'}), h('span', {text}));
  }
  function errorBanner(err, retry, key = 'section') {
    const e = err || {title: 'Unavailable', detail: '', hint: ''};
    return h('div', {class: 'ps-banner ps-error', role: 'alert'}, icon('alert'),
      h('div', null, h('strong', {text: e.title}),
        e.detail ? h('p', null, h('code', {class: 'ps-error-detail', text: e.detail})) : null,
        e.hint ? h('p', {class: 'ps-small', text: e.hint}) : null,
        retry ? h('button', {type: 'button', class: 'ps-btn', 'data-key': `retry:${key}`, onclick: retry}, icon('refresh'), 'Try again') : null));
  }
  function tip(target, text, label) {
    // The trigger is always a real button; a badge or chip next to it stays plain text.
    const id = `${uid}-tip-${++tipCount}`;
    const trigger = h('button', {type: 'button', class: 'ps-tip-btn', 'aria-label': `About ${label}`, 'aria-describedby': id}, icon('info'));
    return h('span', {class: 'ps-tip'}, target, trigger, h('span', {class: 'ps-tip-text', role: 'tooltip', id, text}));
  }
  function announce(text) {
    live.textContent = '';
    setTimeout(() => { if (!disposed) live.textContent = text; }, 30);
  }
  function keepFocus(fn, fallbackKey) {
    const active = document.activeElement;
    const inside = root.contains(active);
    const key = inside ? active.closest('[data-key]')?.dataset.key : null;
    const caret = key && active.selectionStart != null ? [active.selectionStart, active.selectionEnd] : null;
    fn();
    if (!inside || (active.isConnected && document.activeElement === active)) return;
    // The focused control was re-rendered or removed: the same control, else the fallback, else the view title.
    const find = k => (k ? [...root.querySelectorAll('[data-key]')].find(el => el.dataset.key === k) : null);
    const again = find(key) || find(fallbackKey) || root.querySelector(`#${uid}-title`);
    if (again && again !== document.activeElement) {
      again.focus({preventScroll: true});
      if (caret && again.dataset.key === key && again.setSelectionRange) again.setSelectionRange(caret[0], caret[1]);
    }
  }

  return {
    dispose() {
      disposed = true;
      graphObserver?.disconnect();
      root.removeEventListener('keydown', onKey);
      root.removeEventListener('pointermove', onPointer);
      root.removeEventListener('focusin', onPointer);
      if (dialog.el.open) dialog.el.close();
      root.replaceChildren();
    },
    setHostTheme(mode) { state.hostTheme = mode === 'dark' ? 'dark' : 'light'; applyTheme(); },
    refresh: () => refresh(true),
    /** {tone, text, detail} from production/run_controls.mjs runControlsLabel(). */
    setRunControls(label) {
      if (!production || !label || disposed) return;
      runtimeTitle.textContent = String(label.text || '');
      runtimeDetail.textContent = String(label.detail || '');
      runtime.dataset.tone = String(label.tone || '');
      runText.textContent = String(label.text || '');
      runBadge.className = `ps-badge ps-tone-${label.tone === 'success' || label.tone === 'warning' ? label.tone : 'muted'}`;
      runBadge.title = String(label.detail || '');
    },
  };
}

let tipCount = 0;
function num(v) { return typeof v === 'number' && Number.isFinite(v) ? v : 0; }
function safeStorage(custom) {
  const backing = custom || (() => { try { return globalThis.localStorage; } catch { return null; } })();
  return {
    get(key) { try { return backing?.getItem(key) ?? null; } catch { return null; } },
    set(key, value) { try { backing?.setItem(key, value); } catch { /* storage denied: the choice lasts this visit */ } },
  };
}
