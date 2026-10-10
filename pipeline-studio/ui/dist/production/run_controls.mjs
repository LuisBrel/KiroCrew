/** Pipeline Studio 2.0 - run controls: whether this PC may start, save, edit or retake anything.
 *
 * No DOM types, no imports: node loads this module directly (tests/test_ui_run_controls.py).
 * The backend answers GET /apps/pipeline-studio/api/capabilities with
 *   {"run_controls": bool, "platform": str, "reason": null | "Mac/Linux only", "missing": [...]}
 * and refuses every gated studio route with 501 {"error": "run_controls_unavailable"} when the
 * engine cannot run here. The backend is the authority; this module is the page's copy of its
 * answer, so the production tabs (moved from Video Pipeline Studio 0.3.8) can say so up front:
 *   - 'checking' until the answer arrives: requests go out and the backend decides;
 *   - 'on' only for an explicit run_controls === true;
 *   - 'off' for any other answer, and 'unreadable' when the read failed: both are locked.
 * While locked, gateApi() refuses a gated route before sending it and lockRunControls() marks
 * every run control in the production tabs aria-disabled with the visible reason. A run control is
 * an element with a data-run-control attribute (page, compare, history and storyboard set it at each
 * call site, History's two gated Refresh reads included).
 */
export const RUN_CONTROLS_REASON = 'Mac/Linux only';
export const RUN_CONTROLS_ERROR = 'run_controls_unavailable';
export const STUDIO_API = '/apps/pipeline-studio/api/studio';
export const CAPABILITIES_ROUTE = '/apps/pipeline-studio/api/capabilities';
/** gateApi().raw() on a host SDK without a raw client (R31 G). */
export const NO_RAW_CLIENT = 'This KiroCrew build has no raw client, so the candidate cannot be read here.';

/** The studio routes the backend gates (route-map.tsv, run_controls_gate = yes), method + path. */
export const GATED_ROUTES = Object.freeze([
  'GET /history/catalog', 'GET /history/run',
  'POST /ai-propose', 'POST /save', 'POST /start', 'POST /recover', 'POST /retake',
  'POST /storyboard/create', 'POST /storyboard/edit', 'POST /storyboard/generate', 'POST /storyboard/retake',
  'POST /storyboard/shot-asset',
  'POST /compare/plan', 'POST /compare/start', 'POST /compare/use',
  'POST /history/plan', 'POST /history/check', 'POST /history/save', 'POST /history/start',
  // R31 Q: gates + the A/V review queue (the review ledger append needs fcntl's lock).
  'GET /gates', 'POST /gates/decide', 'GET /review-queue', 'POST /review-queue/decide', 'GET /review-queue/media',
  // R31 P10: the Publish tab's four controls (packaging build, draft, confirm, upload).
  'POST /packaging/build', 'POST /publish/draft', 'POST /publish/confirm', 'POST /publish/upload',
  'POST /analytics/normalize',
  // R33: the asset writes the backend gates too (no tab sends them yet; a future caller is refused up front).
  'POST /assets/create', 'POST /assets/reuse',
]);

/** The run controls still matched by the label the user sees (text, else aria-label): none since
 * R31 T6 marked storyboard.mjs's call sites; the label match stays for a module that has no attribute yet.
 * A control matches when its label equals an entry or starts with it followed by a space or ':'.
 * Every entry is pinned to the module that renders it by tests/test_ui_run_controls.py. */
export const RUN_CONTROL_LABELS = Object.freeze({});
const ALL_LABELS = Object.freeze([...new Set(Object.values(RUN_CONTROL_LABELS).flat())]);

const CHECKING = Object.freeze({run_controls: false, platform: '', reason: null, missing: Object.freeze([]), state: 'checking'});
let current = CHECKING;
const listeners = new Set();

/** The backend's answer, reduced to what the page shows. Anything but run_controls === true is locked. */
export function normalizeCapabilities(value) {
  const v = value && typeof value === 'object' && !Array.isArray(value) ? value : {};
  const on = v.run_controls === true;
  const missing = Array.isArray(v.missing) ? v.missing.filter(x => typeof x === 'string' && x) : [];
  return Object.freeze({
    run_controls: on,
    platform: typeof v.platform === 'string' ? v.platform : '',
    reason: on ? null : RUN_CONTROLS_REASON,
    missing: Object.freeze(missing),
    state: on ? 'on' : 'off',
  });
}
/** A failed capabilities read: treated as run_controls false. */
export function unreadableCapabilities() {
  return Object.freeze({run_controls: false, platform: '', reason: RUN_CONTROLS_REASON, missing: Object.freeze([]), state: 'unreadable'});
}
/** True when the page must refuse run controls: the answer was false, or it could not be read. */
export function isLocked(caps = current) {
  return !!caps && (caps.state === 'off' || caps.state === 'unreadable');
}

export function runCapabilities() { return current; }
export function setRunCapabilities(value) {
  current = value && typeof value.state === 'string' ? value : normalizeCapabilities(value);
  for (const fn of [...listeners]) { try { fn(current); } catch { /* one listener must not stop the others */ } }
  return current;
}
export function subscribeRunCapabilities(fn) {
  listeners.add(fn);
  return () => { listeners.delete(fn); };
}
/** Back to the starting state (tests, and a page remount). */
export function resetRunCapabilities() { return setRunCapabilities(CHECKING); }

/** Read GET /capabilities through `api` and record the answer; any failure records 'unreadable'. */
export async function loadRunCapabilities(api) {
  let next;
  try {
    next = normalizeCapabilities(await api.get(CAPABILITIES_ROUTE, {redirect: 'error'}));
  } catch {
    next = unreadableCapabilities();
  }
  return setRunCapabilities(next);
}

/** The studio sub-path of a request ('/storyboard/edit'), or null when it is not a studio route. */
function studioPath(path) {
  const p = String(path || '').split('?', 1)[0].split('#', 1)[0];
  return p.startsWith(STUDIO_API + '/') ? p.slice(STUDIO_API.length) : null;
}
export function isGatedRoute(method, path) {
  const sub = studioPath(path);
  if (sub === null) return false;
  return GATED_ROUTES.includes(String(method || '').toUpperCase() + ' ' + sub.replace(/\/+$/, ''));
}

/** The same error the backend sends, so every tab's existing error text reads "Mac/Linux only". */
export function runControlsError(cause) {
  const error = new Error(RUN_CONTROLS_REASON);
  error.name = 'ApiError';
  error.status = 501;
  error.body = JSON.stringify({error: RUN_CONTROLS_ERROR});
  if (cause !== undefined) error.cause = cause;
  return error;
}
export function isRunControlsError(reason) {
  if (!reason || typeof reason !== 'object' || Number(reason.status) !== 501) return false;
  let body = reason.body;
  if (typeof body === 'string') { try { body = JSON.parse(body); } catch { return false; } }
  return !!body && typeof body === 'object' && body.error === RUN_CONTROLS_ERROR;
}

/** Wrap the host SDK client. While locked, a gated route is refused before it is sent; a 501
 * run_controls_unavailable answer locks the page and comes back as the "Mac/Linux only" error.
 * raw() (R31 G: the A/V candidate's bytes, which GET /review-queue/media streams unparsed) goes
 * through the same lock; its 501 answer is a Response, so the body is read to tell the two apart. */
export function gateApi(api, read = runCapabilities, record = setRunCapabilities) {
  async function send(method, path, call) {
    if (isGatedRoute(method, path) && isLocked(read())) throw runControlsError();
    try {
      return await call();
    } catch (reason) {
      if (isRunControlsError(reason)) {
        const was = read();
        record(Object.freeze({...was, run_controls: false, reason: RUN_CONTROLS_REASON, state: 'off'}));
        throw runControlsError(reason);
      }
      throw reason;
    }
  }
  async function raw(path, options) {
    if (typeof api.raw !== 'function') throw new Error(NO_RAW_CLIENT);
    const response = await api.raw(path, options);
    if (response && Number(response.status) === 501 && typeof response.clone === 'function') {
      let body = null;
      try { body = await response.clone().json(); } catch { body = null; }
      if (body && body.error === RUN_CONTROLS_ERROR) {
        throw Object.assign(new Error('HTTP 501'), {name: 'ApiError', status: 501, body: JSON.stringify(body)});
      }
    }
    return response;
  }
  return Object.freeze({
    get: (path, options) => send('GET', path, () => api.get(path, options)),
    post: (path, body, options) => send('POST', path, () => api.post(path, body, options)),
    raw: (path, options) => send(String((options && options.method) || 'GET'), path, () => raw(path, options)),
  });
}

/** The label a control shows: its aria-label when it has one, else its text. */
export function controlLabel(el) {
  const aria = typeof el.getAttribute === 'function' ? el.getAttribute('aria-label') : null;
  return String(aria || el.textContent || '').replace(/\s+/g, ' ').trim();
}
export function isRunControlLabel(label) {
  const text = String(label || '').replace(/\s+/g, ' ').trim();
  return ALL_LABELS.some(entry => text === entry || text.startsWith(entry + ' ') || text.startsWith(entry + ':'));
}
function isRunControl(el) {
  if (el.hasAttribute('data-run-control')) return true;
  const tag = String(el.tagName || '').toLowerCase();
  if (tag !== 'button' && tag !== 'input') return false;
  return isRunControlLabel(controlLabel(el));
}

/** Mark every run control under root while locked, and undo it when not. aria-disabled, never
 * `disabled` (React owns it); data-ps-locked carries the visible "Mac/Linux only" label and the
 * title its tooltip. Returns how many controls are locked. */
export function lockRunControls(root, caps = current) {
  if (!root || typeof root.querySelectorAll !== 'function') return 0;
  const locked = isLocked(caps);
  const reason = (caps && caps.reason) || RUN_CONTROLS_REASON;
  let count = 0;
  for (const el of root.querySelectorAll('button, input, [data-run-control]')) {
    const was = el.hasAttribute('data-ps-locked');
    if (!locked || !isRunControl(el)) {
      if (was) {
        el.removeAttribute('data-ps-locked');
        el.removeAttribute('aria-disabled');
        if (el.hasAttribute('data-ps-title')) { el.setAttribute('title', el.getAttribute('data-ps-title')); el.removeAttribute('data-ps-title'); }
        else el.removeAttribute('title');
      }
      continue;
    }
    if (!was && el.hasAttribute('title')) el.setAttribute('data-ps-title', el.getAttribute('title'));
    if (el.getAttribute('data-ps-locked') !== reason) el.setAttribute('data-ps-locked', reason);
    if (el.getAttribute('aria-disabled') !== 'true') el.setAttribute('aria-disabled', 'true');
    if (el.getAttribute('title') !== reason) el.setAttribute('title', reason);
    count += 1;
  }
  return count;
}
/** The locked run control an event landed on (the page stops that event), or null. */
export function blockedRunControl(target, caps = current) {
  if (!isLocked(caps) || !target || typeof target.closest !== 'function') return null;
  const el = target.closest('[data-ps-locked]');
  return el || null;
}
/** Plain words for the chrome: badge text and the sentence under it. */
export function runControlsLabel(caps = current) {
  if (caps.state === 'checking') {
    return {tone: 'neutral', text: 'Run controls: checking', detail: 'Asking the backend whether this PC can run the pipeline.'};
  }
  if (caps.state === 'on') {
    return {tone: 'success', text: 'Run controls on', detail: `This PC can run the pipeline${caps.platform ? ` (${caps.platform})` : ''}.`};
  }
  return {tone: 'warning', text: `Run controls: ${RUN_CONTROLS_REASON}`,
    detail: caps.state === 'unreadable'
      ? 'The backend did not say whether this PC can run the pipeline, so start, save, edit and retake are off. Views still work.'
      : `Run controls need macOS or Linux: this PC${caps.platform ? ` (${caps.platform})` : ''} cannot start, save, edit or retake. Views still work.`};
}
