/** Hash URL state (fixes U8): #/<course>/<unit>/<section>/<view>. A missing unit or
 * section is written as "-". Reload and Back restore the same place. pushState is used
 * for writes, so the host page's own router never sees a navigation it must handle. */
export const DEFAULT_VIEW = 'home';
const SEGMENT = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/;
const EMPTY = Object.freeze({course: null, unit: null, section: null, view: DEFAULT_VIEW});

export function cleanSegment(value) {
  if (typeof value !== 'string' || !value || value === '-') return null;
  let decoded;
  try { decoded = decodeURIComponent(value); } catch { return null; }
  return SEGMENT.test(decoded) ? decoded : null;
}

/** Parse a location hash. Unknown views fall back to home; bad segments are dropped. */
export function parseHash(hash, views = null) {
  const raw = String(hash || '');
  if (!raw.startsWith('#/')) return {...EMPTY};
  const parts = raw.slice(2).split('/');
  const course = cleanSegment(parts[0]);
  if (!course) return {...EMPTY};
  let unit = cleanSegment(parts[1]);
  let section = unit ? cleanSegment(parts[2]) : null;
  let view = cleanSegment(parts[3]) || DEFAULT_VIEW;
  if (views && !views.includes(view)) view = DEFAULT_VIEW;
  return {course, unit, section, view};
}

export function formatHash(route) {
  const r = {...EMPTY, ...(route || {})};
  if (!cleanSegment(r.course)) return '#/';
  const enc = v => (cleanSegment(v) ? encodeURIComponent(v) : '-');
  const unit = cleanSegment(r.unit), section = unit ? cleanSegment(r.section) : null;
  const view = cleanSegment(r.view) || DEFAULT_VIEW;
  if (!unit && view === DEFAULT_VIEW) return '#/' + enc(r.course);
  return ['#', enc(r.course), unit ? enc(unit) : '-', section ? enc(section) : '-', enc(view)].join('/');
}

export function sameRoute(a, b) {
  return ['course', 'unit', 'section', 'view'].every(k => (a?.[k] ?? null) === (b?.[k] ?? null));
}

/** Merge a partial navigation into the current route. A new course starts at its home;
 * a new unit without a section clears the section. */
export function nextRoute(current, partial) {
  const cur = {...EMPTY, ...(current || {})};
  const p = partial || {};
  if ('course' in p && p.course !== cur.course) {
    return {course: p.course || null, unit: p.unit ?? null, section: p.section ?? null, view: p.view || DEFAULT_VIEW};
  }
  const next = {...cur};
  if ('unit' in p) { next.unit = p.unit || null; if (!('section' in p)) next.section = null; }
  if ('section' in p) next.section = p.section || null;
  if ('view' in p) next.view = p.view || DEFAULT_VIEW;
  if (!next.unit) next.section = null;
  return next;
}

/** When the host already keeps its own route in the hash, stay in memory instead. */
export function hostOwnsHash(hash) { return /^#\/?apps\//.test(String(hash || '')); }

export function createRouter({win = window, views = null, onChange = null, memory = null} = {}) {
  const useMemory = memory === null ? hostOwnsHash(win.location.hash) : !!memory;
  let route = useMemory ? {...EMPTY} : parseHash(win.location.hash, views);
  function read() {
    if (useMemory) return;
    const parsed = parseHash(win.location.hash, views);
    if (!sameRoute(parsed, route)) { route = parsed; if (onChange) onChange(route); }
  }
  function navigate(partial, {replace = false} = {}) {
    const next = nextRoute(route, partial);
    if (views && !views.includes(next.view)) next.view = DEFAULT_VIEW;
    if (sameRoute(next, route)) return route;
    route = next;
    if (!useMemory) {
      const url = win.location.pathname + win.location.search + formatHash(route);
      win.history[replace ? 'replaceState' : 'pushState'](win.history.state, '', url);
    }
    if (onChange) onChange(route);
    return route;
  }
  if (!useMemory) { win.addEventListener('hashchange', read); win.addEventListener('popstate', read); }
  return {
    current: () => ({...route}),
    navigate,
    href: partial => (useMemory ? '#' : formatHash(nextRoute(route, partial))),
    memory: useMemory,
    dispose() { win.removeEventListener('hashchange', read); win.removeEventListener('popstate', read); },
  };
}
