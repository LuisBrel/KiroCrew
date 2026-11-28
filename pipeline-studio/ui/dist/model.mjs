/** Pipeline Studio 1.2 - pure logic: routes, graph layout, states, formatting.
 *
 * No DOM, no imports: node can load this module directly (tests/test_ui_model.py).
 * Every request path lives here, under the one prefix app.json permits, because the
 * host SDK refuses any path outside `permissions.api` before it sends anything.
 */

export const APP_NAME = 'pipeline-studio';
export const API_BASE = `/apps/${APP_NAME}/api`;

export const ROUTES = Object.freeze({
  status: `${API_BASE}/status`,
  workflows: `${API_BASE}/workflows`,
  workflow: id => { const s = String(id); return `${API_BASE}/workflows?id=${encodeURIComponent(s.toWellFormed ? s.toWellFormed() : s)}`; },
  sourceWork: `${API_BASE}/source-work`,
  canaries: `${API_BASE}/canaries`,
  // 2.0: the asset library (configs/assets), a signed read-only studio route.
  assets: `${API_BASE}/studio/assets`,
  // R31 P10: the publish drafts (workspace/publish/drafts), a signed read-only studio route.
  publishDrafts: `${API_BASE}/studio/publish/drafts`,
  publishDraft: id => `${API_BASE}/studio/publish/drafts?draft_id=${encodeURIComponent(String(id))}`,
  board: `${API_BASE}/board`,
  boardPresets: `${API_BASE}/board/presets`,
});

/** Same-origin URL of one Studio Visual Board media file (root alias + relative path). */
export function boardMediaUrl(root, relPath) {
  try {
    return `${API_BASE}/board/media?root=${encodeURIComponent(String(root))}&path=${encodeURIComponent(String(relPath))}`;
  } catch { return null; }
}

/** Same-origin URL of one repository file, for <img>/<video>/<audio> and "open" links.
 * null when the name cannot be put in a URL (a lone surrogate from an undecodable file name). */
export function fileUrl(repoPath) {
  try { return `${API_BASE}/file?path=${encodeURIComponent(String(repoPath))}`; } catch { return null; }
}

/** The host SDK's permission rule (useAppApi), so tests can prove every route passes it. */
export function isPermitted(path, declared) {
  const pathname = new URL(path, 'http://localhost').pathname;
  return (declared || []).some(entry => {
    const t = String(entry).trim();
    if (!t) return false;
    if (t.endsWith('/*')) { const base = t.slice(0, -2); return pathname === base || pathname.startsWith(base + '/'); }
    if (t.endsWith('*')) return pathname.startsWith(t.slice(0, -1));
    return pathname === t || pathname.startsWith(t + '/');
  });
}

// Fallbacks for a 1.1 backend that does not report its folders yet.
export const SOURCE_WORK_ROOT = 'production/mica-silent-beacon/assets/source_work';
export const CANARY_ROOT = 'experiments/runtime-canaries-20260827';

const KINDS = {
  png: 'image', svg: 'image', jpg: 'image', jpeg: 'image',
  mp4: 'video', webm: 'video', wav: 'audio', mp3: 'audio', json: 'data',
};

/** image | video | audio | data | null, by extension, matching the backend's preview types. */
export function mediaKind(name) {
  const m = /\.([A-Za-z0-9]+)$/.exec(String(name || ''));
  return m ? KINDS[m[1].toLowerCase()] || null : null;
}

const str = (v, fallback = '') => (typeof v === 'string' ? v : v == null ? fallback : String(v));
const num = v => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/** A workflow list entry, with every optional figure either a finite number or null. */
export function normalizeSummary(w) {
  const o = w && typeof w === 'object' ? w : {};
  const id = str(o.id);
  return {
    id, name: str(o.name, id) || id, file: str(o.file),
    nodeCount: num(o.node_count), edgeCount: num(o.edge_count),
    frames: num(o.num_frames), fps: num(o.frame_rate), duration: num(o.duration_seconds),
    steps: num(o.total_sampler_steps), peakGib: num(o.estimated_peak_temporary_gib),
    error: o.error ? str(o.error) : '',
  };
}

/** A workflow graph the page can always draw: an error summary yields no nodes, not a crash. */
export function normalizeGraph(raw) {
  const o = raw && typeof raw === 'object' ? raw : {};
  const nodes = (Array.isArray(o.nodes) ? o.nodes : []).filter(n => n && typeof n === 'object' && n.id != null)
    .map(n => {
      const cls = str(n.class, 'Node');
      return {id: str(n.id), class: cls, title: str(n.title) || cls,
        inputs: n.inputs && typeof n.inputs === 'object' && !Array.isArray(n.inputs) ? n.inputs : {}};
    });
  const known = new Set(nodes.map(n => n.id));
  const edges = (Array.isArray(o.edges) ? o.edges : [])
    .filter(e => e && known.has(str(e.from)) && known.has(str(e.to)))
    .map(e => ({from: str(e.from), to: str(e.to), input: str(e.input)}));
  const a = o.analysis && typeof o.analysis === 'object' ? o.analysis : {};
  const perf = o.perf && typeof o.perf === 'object' ? o.perf : {};
  const env = perf.resource_envelope && typeof perf.resource_envelope === 'object' ? perf.resource_envelope : {};
  return {
    id: str(o.id), name: str(o.name, str(o.id)), file: str(o.file),
    error: o.error ? str(o.error) : (Array.isArray(o.nodes) ? '' : 'The backend returned no node list for this workflow.'),
    nodes, edges,
    analysis: {
      params: (Array.isArray(a.params) ? a.params : []).filter(p => p && num(p.value) !== null)
        .map(p => ({node: str(p.node), class: str(p.class), name: str(p.name), value: p.value})),
      frames: num(a.num_frames), fps: num(a.frame_rate), duration: num(a.duration_seconds), steps: num(a.total_sampler_steps),
    },
    peakGib: num(env.estimated_peak_temporary_gib), outputGib: num(env.estimated_output_gib),
    comment: str(perf.comment), notes: str(perf.perf_notes),
  };
}

/** Longest-path layering, bounded: O(nodes + edges) even when the graph has a cycle.
 * Returns {level: {id: n}, columns: [[id, ...], ...]} with ids in their original order. */
export function layoutGraph(nodes, edges) {
  const ids = (nodes || []).map(n => n.id);
  const order = new Map(ids.map((id, i) => [id, i]));
  const out = new Map(ids.map(id => [id, []]));
  const indeg = new Map(ids.map(id => [id, 0]));
  for (const e of edges || []) {
    if (!order.has(e.from) || !order.has(e.to) || e.from === e.to) continue;
    out.get(e.from).push(e.to);
    indeg.set(e.to, indeg.get(e.to) + 1);
  }
  const level = new Map(ids.map(id => [id, 0]));
  const done = new Set();
  const queue = ids.filter(id => indeg.get(id) === 0);
  let head = 0;
  while (done.size < ids.length) {
    if (head >= queue.length) {
      // A cycle: release the earliest unplaced node so layout always finishes.
      const next = ids.find(id => !done.has(id));
      queue.push(next);
      indeg.set(next, 0);
    }
    const id = queue[head++];
    if (done.has(id)) continue;
    done.add(id);
    for (const to of out.get(id)) {
      if (done.has(to)) continue;
      level.set(to, Math.max(level.get(to), level.get(id) + 1));
      indeg.set(to, indeg.get(to) - 1);
      if (indeg.get(to) === 0) queue.push(to);
    }
  }
  let depth = -1;
  for (const v of level.values()) if (v > depth) depth = v; // no spread: a huge graph must not overflow the stack
  const columns = Array.from({length: depth + 1}, () => []);
  for (const id of ids) columns[level.get(id)].push(id);
  return {level: Object.fromEntries(level), columns};
}

/** The timing figures, each a number or null ("not stated by the workflow"). */
export function timingFacts(a) {
  const o = a || {};
  return [
    {key: 'duration', label: 'Output length', value: o.duration, unit: ' s',
      tip: 'Frames divided by frame rate, both read from the workflow inputs.'},
    {key: 'frames', label: 'Frames', value: o.frames, unit: '',
      tip: 'Largest length, num_frames, frames or frame_count input in the workflow.'},
    {key: 'fps', label: 'Frame rate', value: o.fps, unit: ' fps',
      tip: 'Largest fps or frame_rate input in the workflow.'},
    {key: 'steps', label: 'Sampler steps', value: o.steps, unit: '',
      tip: 'Sum of the steps inputs on sampler and scheduler nodes.'},
  ];
}

export function formatValue(value, unit = '') {
  if (value === null || value === undefined) return '\u2014';
  const n = typeof value === 'number' ? (Number.isInteger(value) ? String(value) : String(Math.round(value * 100) / 100)) : String(value);
  return n + unit;
}

/** The ledger's production-ready flag: true, false, or absent - never absent shown as "No". */
export function readyLabel(value) {
  if (value === true) return {text: 'Yes', tone: 'success'};
  if (value === false) return {text: 'No', tone: 'warning'};
  return {text: 'Not stated', tone: 'muted'};
}

export function statusTone(status) {
  const s = str(status).toLowerCase();
  if (/complete|done|pass|ready/.test(s)) return 'success';
  if (/progress|active|running/.test(s)) return 'accent';
  if (/block|fail|error/.test(s)) return 'danger';
  return 'muted';
}

/** Read the host SDK's AppApiError (message "API <status>: <body>") into words for a person. */
export function describeError(err) {
  const status = typeof err?.status === 'number' ? err.status : null;
  let body = typeof err?.body === 'string' ? err.body : '';
  let detail = '';
  try { const j = JSON.parse(body); if (j && typeof j.error === 'string') detail = j.error; } catch { /* plain text */ }
  if (!detail) detail = body.trim() || str(err?.message, 'Unknown error');
  let title = 'The repository could not be read';
  let hint = 'Check that the app is enabled and its backend is running, then refresh.';
  if (status === 503) { title = 'Repository data unavailable'; hint = 'A file the page reads is missing or unreadable in the configured video-pipeline checkout.'; }
  else if (status === 502) { title = 'Backend not running'; hint = 'The Pipeline Studio backend is not answering. It exits at start when data/config.json names no repository: ask the Pipeline Studio conductor to set it, then quit and reopen KiroCrew.'; }
  else if (status === 401 || status === 403) { title = 'Not authorized'; hint = 'The gateway refused the request. Check that the app is enabled.'; }
  else if (status === 404) { title = 'Not found'; hint = 'The repository no longer has this item. Refresh the list.'; }
  return {title, detail: detail.slice(0, 600), hint, status};
}

/** Settle one read into a section state: ready, empty or unavailable - never a silent empty. */
export async function settleList(promise, key) {
  try {
    const body = await promise;
    const items = body && Array.isArray(body[key]) ? body[key] : null;
    if (!items) return {state: 'unavailable', items: [], body, error: {title: 'Unexpected answer', detail: `The backend answer has no "${key}" list.`, hint: 'Refresh the page.', status: null}};
    return {state: items.length ? 'ready' : 'empty', items, body, error: null};
  } catch (err) {
    return {state: 'unavailable', items: [], body: null, error: describeError(err)};
  }
}

/** Latest-request guard: a slow answer for an earlier selection must not replace a newer one. */
export function createLatest() {
  let current = 0;
  return {next() { current += 1; return current; }, isCurrent(token) { return token === current; }};
}

// ---------------------------------------------------------------- the asset library (2.0)

const ASSET_KINDS = {character: 'Character', voice: 'Voice', location: 'Location', prop: 'Prop',
  style: 'Style', music: 'Music', other: 'Other'};

/** A consent or licence record of the asset-list answer, as the text and tone of one table cell. */
function recordCell(record, field) {
  const o = record && typeof record === 'object' ? record : {};
  if (o.status === 'recorded') return {text: `Recorded \u00b7 ${str(o[field], 'not stated')}`, tone: 'success'};
  return o.required === true ? {text: 'Missing', tone: 'danger'} : {text: 'Not required', tone: 'muted'};
}

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

/** The backend's asset-list answer as table rows and the invalid files it named. */
export function normalizeAssets(body) {
  const o = body && typeof body === 'object' ? body : {};
  const rows = (Array.isArray(o.assets) ? o.assets : []).filter(a => a && typeof a === 'object').map(a => {
    const used = a.used_in && typeof a.used_in === 'object' ? a.used_in : {};
    const recipes = (Array.isArray(used.recipes) ? used.recipes : []).map(v => str(v));
    const runs = (Array.isArray(used.runs) ? used.runs : []).map(v => str(v));
    const kind = str(a.kind);
    return {
      id: str(a.id), name: str(a.name, str(a.id)) || str(a.id), kind, kindLabel: ASSET_KINDS[kind] || kind,
      files: num(a.files),
      consent: recordCell(a.consent, 'basis'),
      licence: recordCell(a.licence, 'id'),
      reuse: a.agents_may_reuse === true ? {text: 'Yes', tone: 'success'} : {text: 'No', tone: 'muted'},
      usedIn: {text: `${plural(recipes.length, 'recipe')} \u00b7 ${plural(runs.length, 'run')}`, ids: [...recipes, ...runs]},
    };
  });
  const invalid = (Array.isArray(o.invalid) ? o.invalid : []).filter(e => e && typeof e === 'object')
    .map(e => ({file: str(e.file), error: str(e.error), detail: str(e.detail)}));
  const note = scanNote(o.used_in_scan);
  return note ? {rows, invalid, scanNote: note} : {rows, invalid};
}

/** R31 L11: one line when the engine read only part of a run root for the used-in lists. */
function scanNote(scan) {
  if (!scan || typeof scan !== 'object' || scan.complete !== false || !Array.isArray(scan.roots)) return '';
  const short = scan.roots.filter(r => r && typeof r === 'object' && num(r.read) < num(r.runs));
  if (!short.length) return 'Used-in lists may be short: a run folder was not read.';
  return 'Used-in lists read ' + short.map(r => `the first ${num(r.read)} of ${num(r.runs)} run folders in ${str(r.root)}`)
    .join(' and ') + '; older runs are not counted.';
}

/** Settle the asset-list read: ready, empty or unavailable - never a silent empty. */
export async function settleAssets(promise) {
  try {
    const body = await promise;
    if (!body || !Array.isArray(body.assets)) {
      return {state: 'unavailable', rows: [], invalid: [], error: {title: 'Unexpected answer', detail: 'The backend answer has no "assets" list.', hint: 'Refresh the page.', status: null}};
    }
    const {rows, invalid, scanNote: note} = normalizeAssets(body);
    const settled = {state: rows.length ? 'ready' : 'empty', rows, invalid, error: null};
    return note ? {...settled, scanNote: note} : settled;
  } catch (err) {
    return {state: 'unavailable', rows: [], invalid: [], error: describeError(err)};
  }
}

/** R31 P10: the publish drafts list as table rows, and whether upload is on (off when absent). */
export function normalizeDrafts(body) {
  const o = body && typeof body === 'object' ? body : {};
  const rows = (Array.isArray(o.drafts) ? o.drafts : []).filter(d => d && typeof d === 'object').map(d => ({
    id: str(d.draft_id), runId: str(d.run_id), platform: str(d.platform), title: str(d.title),
    created: str(d.created_at), sha256: str(d.sha256),
    disclosure: d.disclose === true ? {text: 'Disclose', tone: 'warning'}
      : d.disclose === false ? {text: 'Not needed', tone: 'muted'} : {text: 'Unknown', tone: 'danger'},
    quota: quotaCell(d.quota_verdict),
    posted: d.posted === true ? {text: 'Posted', tone: 'success'} : {text: 'Not posted', tone: 'muted'},
  }));
  return {rows, uploadEnabled: o.upload_enabled === true};
}
function quotaCell(verdict) {
  return verdict === 'ask' ? {text: 'Within quota (asks)', tone: 'success'}
    : verdict === 'refuse' ? {text: 'Refused', tone: 'danger'} : {text: 'Unknown', tone: 'danger'};
}
const strings = v => (Array.isArray(v) ? v.filter(x => typeof x === 'string') : []);

/** Settle the drafts read: ready, empty or unavailable - never a silent empty. */
export async function settleDrafts(promise) {
  try {
    const body = await promise;
    if (!body || !Array.isArray(body.drafts)) {
      return {state: 'unavailable', rows: [], uploadEnabled: false, error: {title: 'Unexpected answer', detail: 'The backend answer has no "drafts" list.', hint: 'Refresh the page.', status: null}};
    }
    const {rows, uploadEnabled} = normalizeDrafts(body);
    return {state: rows.length ? 'ready' : 'empty', rows, uploadEnabled, error: null};
  } catch (err) {
    return {state: 'unavailable', rows: [], uploadEnabled: false, error: describeError(err)};
  }
}

/** One draft as the card a post would confirm: every field plus the sha256 of its exact bytes. */
export function normalizeDraft(body) {
  const o = body && typeof body === 'object' ? body : {};
  const d = o.draft && typeof o.draft === 'object' ? o.draft : {};
  const thumb = d.thumbnail && typeof d.thumbnail === 'object' ? d.thumbnail : {};
  const disc = d.disclosure && typeof d.disclosure === 'object' ? d.disclosure : {};
  const rights = d.rights_ledger && typeof d.rights_ledger === 'object' ? d.rights_ledger : {};
  const quota = d.quota && typeof d.quota === 'object' ? d.quota : {};
  const variant = num(thumb.variant);
  return {
    id: str(o.draft_id), sha256: str(o.sha256), title: str(d.title), platform: str(d.platform), runId: str(d.run_id),
    video: str(d.video && d.video.path),
    thumbnail: `Variant ${variant === null ? '?' : variant + 1}: ${str(thumb.prompt)} + overlay \u201c${str(thumb.overlay_text)}\u201d (editorial layer)`,
    description: str(d.description), tags: strings(d.tags), hashtags: strings(d.hashtags),
    chapters: (Array.isArray(d.chapters) ? d.chapters : []).filter(c => c && typeof c === 'object')
      .map(c => `${str(c.stamp)} ${str(c.title)}`),
    disclosure: {
      text: disc.value === true ? `Disclose: ${str(disc.field)} = true` : disc.value === false ? `Not needed: ${str(disc.field)} = false` : 'Unknown',
      tone: disc.value === true ? 'warning' : disc.value === false ? 'muted' : 'danger',
      reasons: strings(disc.reasons), c2pa: str(disc.c2pa, 'C2PA: NOT CHECKED (no signer)'),
    },
    rights: {path: str(rights.path), sha256: str(rights.sha256), open: strings(rights.open)},
    quota: {...quotaCell(quota.verdict), refusals: strings(quota.refusals)},
    posted: o.posted && typeof o.posted === 'object' ? {videoId: str(o.posted.video_id), url: str(o.posted.watch_url)} : null,
    uploadEnabled: o.upload_enabled === true,
  };
}

export function filterTasks(tasks, mode, query) {
  const q = str(query).trim().toLowerCase();
  return (tasks || []).filter(t => (mode === 'open' ? !t.done : mode === 'done' ? !!t.done : true)
    && (!q || [t.id, t.task, t.workstream_id, t.milestone_id].some(v => str(v).toLowerCase().includes(q))));
}

function joinPath(...parts) { return parts.filter(Boolean).map(p => String(p).replace(/^\/+|\/+$/g, '')).join('/'); }

/** Previewable files of one source-work item, with their repository paths. */
export function sourceWorkFiles(item, root) {
  const base = joinPath(root || SOURCE_WORK_ROOT, item?.id);
  const names = Array.isArray(item?.files) ? item.files : [...(item?.svgs || []), ...(item?.pngs || [])];
  return [...new Set(names)].map(name => ({name: str(name), path: joinPath(base, name), kind: mediaKind(name)}))
    .filter(f => f.kind && f.kind !== 'data');
}

/** One canary entry as a folder or a single file, with every previewable file's path. */
export function canaryFiles(entry, root) {
  const r = root || CANARY_ROOT;
  if (Array.isArray(entry?.artifacts)) {
    return entry.artifacts.map(name => ({name: str(name), path: joinPath(r, entry.name, name), kind: mediaKind(name)}))
      .filter(f => f.kind);
  }
  const kind = mediaKind(entry?.name);
  return kind ? [{name: str(entry.name), path: joinPath(r, entry.name), kind, size: num(entry.size)}] : [];
}

export function formatBytes(n) {
  if (num(n) === null) return '';
  const units = ['B', 'KB', 'MB', 'GB'];
  let v = n, i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
  return `${i ? v.toFixed(1) : v} ${units[i]}`;
}

export function truncate(text, max) {
  const s = str(text);
  return s.length > max ? s.slice(0, Math.max(0, max - 1)).trimEnd() + '\u2026' : s;
}

/** Inputs of one node that are plain values (numbers, strings, booleans), for the node panel. */
export function nodeInputs(node, edges) {
  const linked = new Map((edges || []).filter(e => e.to === node?.id).map(e => [e.input, e.from]));
  return Object.entries(node?.inputs || {}).map(([name, value]) => {
    if (linked.has(name)) return {name, value: `from node ${linked.get(name)}`, linked: true};
    if (value === null || typeof value === 'object') return {name, value: Array.isArray(value) ? JSON.stringify(value) : '\u2014', linked: false};
    return {name, value: str(value), linked: false};
  });
}
