/** A small observable store plus pure selectors over the normalised course outline
 * ({units: [{id, title, sections: [{id, title, done}]}]}, see api.normalizeOutline). */
import {STORAGE_KEY} from './theme.mjs';

/** Reading width of the study view (G3): store key `reading: {width}`, saved beside the
 * appearance in theme.mjs's STORAGE_KEY record; the shell applies it as data-reading-width. */
export const READING_WIDTHS = Object.freeze(['comfortable', 'wide', 'full']);
export const DEFAULT_READING_WIDTH = 'wide';

export function readReadingWidth(storage) {
  try {
    const saved = JSON.parse(storage?.getItem(STORAGE_KEY) || 'null');
    if (saved && READING_WIDTHS.includes(saved.readingWidth)) return saved.readingWidth;
  } catch { /* unreadable or denied storage: the default */ }
  return DEFAULT_READING_WIDTH;
}

export function writeReadingWidth(storage, width) {
  if (!READING_WIDTHS.includes(width)) return false;
  try {
    const saved = JSON.parse(storage?.getItem(STORAGE_KEY) || 'null');
    storage?.setItem(STORAGE_KEY, JSON.stringify({...(saved && typeof saved === 'object' ? saved : {}), readingWidth: width}));
    return true;
  } catch { return false; }
}

/** Set the reading width in the app store; an unknown value is ignored. */
export function setReadingWidth(store, width) {
  if (!READING_WIDTHS.includes(width) || store.get().reading?.width === width) return false;
  store.set({reading: {width}});
  return true;
}

export function createStore(initial = {}) {
  let state = {...initial};
  const listeners = new Set();
  return {
    get: () => state,
    /** Shallow-merge a patch (or the result of fn(state)) and notify synchronously. */
    set(patch) {
      const prev = state;
      const next = typeof patch === 'function' ? patch(state) : patch;
      if (!next || next === prev) return state;
      state = {...prev, ...next};
      for (const fn of Array.from(listeners)) {
        try { fn(state, prev); } catch (err) { queueMicrotask(() => { throw err; }); }
      }
      return state;
    },
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  };
}

export function percent(done, total) { return total > 0 ? Math.round((done / total) * 100) : 0; }

export function outlineStats(outline) {
  const units = (outline?.units || []).map(u => {
    const total = u.sections.length, done = u.sections.filter(s => s.done).length;
    return {id: u.id, title: u.title, done, total, pct: percent(done, total)};
  });
  const total = units.reduce((n, u) => n + u.total, 0), done = units.reduce((n, u) => n + u.done, 0);
  return {done, total, pct: percent(done, total), units};
}

export function findSection(outline, unitId, sectionId) {
  const units = outline?.units || [];
  const unitIndex = units.findIndex(u => u.id === unitId);
  if (unitIndex < 0) return null;
  const unit = units[unitIndex];
  const sectionIndex = sectionId ? unit.sections.findIndex(s => s.id === sectionId) : -1;
  return {unit, unitIndex, section: sectionIndex >= 0 ? unit.sections[sectionIndex] : null, sectionIndex};
}

/** The first unfinished section, else the first section; null for an empty outline. */
export function nextSection(outline) {
  let first = null;
  for (const unit of outline?.units || []) {
    for (const section of unit.sections) {
      if (!first) first = {unit, section};
      if (!section.done) return {unit, section};
    }
  }
  return first;
}

export function firstOpenSection(unit) {
  if (!unit || !unit.sections.length) return null;
  return unit.sections.find(s => !s.done) || unit.sections[0];
}

/** Minutes for people: a measured zero reads "0 min" (fixes the old U27). */
export function formatMinutes(value) {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  if (!Number.isFinite(n) || n < 0) return null;
  const m = Math.round(n);
  if (m < 60) return `${m} min`;
  const hours = Math.floor(m / 60), rest = m % 60;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}
