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

export const LAST_COURSE_KEY = 'learning-hub:last-course:v1';
export const COURSE_PLACES_KEY = 'learning-hub:course-places:v1';
export const COURSE_PROGRESS_KEY = 'learning-hub:course-progress:v1';
const STUDY_DONE_PREFIX = 'learning-hub:study-done:v1:';

export function readLastCourse(storage) {
  try {
    const id = storage?.getItem(LAST_COURSE_KEY);
    return typeof id === 'string' && id.trim() ? id.trim() : null;
  } catch { return null; }
}

export function writeLastCourse(storage, courseId) {
  if (typeof courseId !== 'string' || !courseId.trim()) return false;
  try { storage?.setItem(LAST_COURSE_KEY, courseId.trim()); return true; } catch { return false; }
}

export function readCoursePlace(storage, courseId) {
  if (!courseId) return null;
  try {
    const map = JSON.parse(storage?.getItem(COURSE_PLACES_KEY) || 'null');
    const entry = map && typeof map === 'object' ? map[courseId] : null;
    if (!entry || typeof entry !== 'object') return null;
    return {
      unit: typeof entry.unit === 'string' && entry.unit ? entry.unit : null,
      section: typeof entry.section === 'string' && entry.section ? entry.section : null,
      view: typeof entry.view === 'string' && entry.view ? entry.view : 'home',
    };
  } catch { return null; }
}

export function writeCoursePlace(storage, courseId, route) {
  if (typeof courseId !== 'string' || !courseId.trim() || !route) return false;
  try {
    const raw = JSON.parse(storage?.getItem(COURSE_PLACES_KEY) || 'null');
    const map = raw && typeof raw === 'object' ? {...raw} : {};
    map[courseId] = {
      unit: route.unit || null,
      section: route.unit ? (route.section || null) : null,
      view: route.view || 'home',
    };
    storage?.setItem(COURSE_PLACES_KEY, JSON.stringify(map));
    return true;
  } catch { return false; }
}

export function readCourseProgress(storage, courseId) {
  if (!courseId) return null;
  try {
    const map = JSON.parse(storage?.getItem(COURSE_PROGRESS_KEY) || 'null');
    const entry = map && typeof map === 'object' ? map[courseId] : null;
    if (!entry || typeof entry !== 'object') return null;
    const done = Number(entry.done), total = Number(entry.total);
    if (!Number.isFinite(done) || !Number.isFinite(total) || total < 0) return null;
    return {done: Math.max(0, Math.min(total, Math.round(done))), total: Math.round(total)};
  } catch { return null; }
}

export function writeCourseProgress(storage, courseId, stats) {
  if (typeof courseId !== 'string' || !courseId.trim() || !stats || typeof stats.total !== 'number') return false;
  try {
    const raw = JSON.parse(storage?.getItem(COURSE_PROGRESS_KEY) || 'null');
    const map = raw && typeof raw === 'object' ? {...raw} : {};
    map[courseId] = {done: Number(stats.done) || 0, total: Number(stats.total) || 0};
    storage?.setItem(COURSE_PROGRESS_KEY, JSON.stringify(map));
    return true;
  } catch { return false; }
}

export function readLocalStudyDone(storage, courseId) {
  if (!courseId) return new Set();
  try {
    const arr = JSON.parse(storage?.getItem(STUDY_DONE_PREFIX + courseId) || '[]');
    return new Set(Array.isArray(arr) ? arr.filter(x => typeof x === 'string') : []);
  } catch { return new Set(); }
}

export function writeLocalStudyDone(storage, courseId, set) {
  if (!courseId) return false;
  try { storage?.setItem(STUDY_DONE_PREFIX + courseId, JSON.stringify(Array.from(set).slice(0, 2000))); return true; } catch { return false; }
}

export function applyDoneTicks(outline, done) {
  if (!outline || !done || !done.size) return outline;
  let changed = false;
  const units = outline.units.map(u => {
    let touched = false;
    const sections = u.sections.map(x => { if (done.has(x.id) && !x.done) { touched = changed = true; return {...x, done: true, local: true}; } return x; });
    return touched ? {...u, sections} : u;
  });
  return changed ? {...outline, units} : outline;
}

/** Completion summary (0-100%) for a course in the course picker. */
export function courseCompletion(course, activeCourse, storage) {
  const id = course?.id;
  const localTicks = readLocalStudyDone(storage, id);
  let done = 0, total = 0;
  if (activeCourse?.state === 'ready' && activeCourse?.id === id && activeCourse?.outline) {
    const stats = outlineStats(activeCourse.outline);
    done = Math.max(stats.done, Number(course?.sectionsDone) || 0, localTicks.size);
    total = stats.total;
  } else {
    const cached = readCourseProgress(storage, id);
    if (cached && cached.total > 0) {
      done = Math.max(cached.done, Number(course?.sectionsDone) || 0, localTicks.size);
      total = cached.total;
    } else if (typeof course?.sectionsTotal === 'number' && course.sectionsTotal > 0) {
      total = course.sectionsTotal;
      done = Math.min(total, Math.max(Number(course.sectionsDone) || 0, localTicks.size));
    } else if (localTicks.size > 0) {
      done = localTicks.size;
      total = Math.max(done, Number(course?.sectionsTotal) || done);
    }
  }
  if (total > 0) done = Math.min(total, done);
  const degreePassed = course?.degreeStatus === 'passed' || course?.status === 'completed';
  if (degreePassed) {
    const gradeMeta = [course?.degreeGrade ? `Grade ${course.degreeGrade}` : '', course?.degreeScore || ''].filter(Boolean).join(' · ');
    const gradeSuffix = gradeMeta ? ` · ${gradeMeta}` : '';
    const detail = total > 0
      ? (done > 0 ? ` · ${done} of ${total} sections ticked` : ` · ${total} sections`)
      : '';
    return {
      done: total > 0 ? Math.max(done, total) : done,
      total,
      pct: 100,
      started: true,
      degreePassed: true,
      label: `100% · Passed${gradeSuffix}${detail}`,
      shortStatus: 'Completed',
    };
  }
  const pct = total > 0 ? percent(done, total) : 0;
  const started = done > 0 || (Number(course?.weekMinutes) || 0) > 0 || course?.status === 'learning';
  let label, shortStatus;
  if (total > 0 && done >= total) {
    label = `100% · Completed (${done} of ${total} sections)`;
    shortStatus = 'Completed';
  } else if (done > 0 && total > 0) {
    label = `${pct}% · ${done} of ${total} sections done`;
    shortStatus = 'In progress';
  } else if (started && total > 0) {
    label = `${pct}% · In progress (0 of ${total} sections done)`;
    shortStatus = 'In progress';
  } else if (started) {
    label = `${pct}% · In progress`;
    shortStatus = 'In progress';
  } else if (total > 0) {
    label = `0% · Not started (${total} sections)`;
    shortStatus = 'Not started';
  } else {
    label = '0% · Not started';
    shortStatus = 'Not started';
  }
  return {done, total, pct, started, label, shortStatus};
}

/** Resolve any outline section reference (id `s-2-1`/`sec-2-1`/`section-2.1`, served number `2.1`, or title). */
export function resolveSectionBySpec(outline, spec) {
  if (!outline?.units || !spec) return null;
  const flatStr = v => String(v ?? '').replace(/\s+/g, ' ').trim();
  const normId = raw => flatStr(raw).replace(/^#/, '').replace(/^(?:section|sec|s)-/i, 's-').replace(/\./g, '-').toLowerCase();
  const units = outline.units;
  if (spec.ref) {
    const rm = String(spec.ref).match(/\/units\/(\d+)\/sections\/(\d+)\b/);
    if (rm) {
      const ui = Number(rm[1]), si = Number(rm[2]);
      const u = units[ui], s = u?.sections?.[si];
      if (u && s) return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
    }
  }
  const wantId = flatStr(spec.id || '').replace(/^#/, '');
  const wantNorm = normId(wantId);
  const wantNum = flatStr(spec.number || '');
  const wantTitle = flatStr(spec.title || '').replace(/^\d+(?:\.\d+)*[.)]?\s*/, '').toLowerCase();
  for (let ui = 0; ui < units.length; ui += 1) {
    const u = units[ui];
    const secs = u?.sections || [];
    for (let si = 0; si < secs.length; si += 1) {
      const s = secs[si];
      const sid = flatStr(s.id || '');
      const sNum = flatStr(s.number || `${u.number || ui + 1}.${si + 1}`);
      if (wantId && (sid === wantId || normId(sid) === wantNorm || `s-${sNum.replace(/\./g, '-')}` === wantNorm)) {
        return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
      }
      if (wantNum && (sNum === wantNum || flatStr(s.title || '').startsWith(`${wantNum} `) || normId(sid) === `s-${wantNum.replace(/\./g, '-')}`)) {
        return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
      }
    }
  }
  if (wantTitle) {
    for (let ui = 0; ui < units.length; ui += 1) {
      const u = units[ui];
      const secs = u?.sections || [];
      for (let si = 0; si < secs.length; si += 1) {
        const s = secs[si];
        const sTitle = flatStr(s.title || '').replace(/^\d+(?:\.\d+)*[.)]?\s*/, '').toLowerCase();
        if (sTitle && (sTitle === wantTitle || sTitle.includes(wantTitle) || wantTitle.includes(sTitle))) {
          return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
        }
      }
    }
  }
  return null;
}

export function setSynteaJump(store, synteaJump) {
  const cur = store.get();
  store.set({reading: {...cur.reading, synteaJump: synteaJump ? {...synteaJump, seq: Date.now()} : null}});
}
