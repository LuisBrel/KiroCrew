/** Learning Hub GUI entry: mountLearningHub(el, {api, host}) -> {dispose, ctx}.
 * Framework-free; the React adapter (ui/index.mjs) and the test harness both call it.
 * `api` is the host transport: {get(path), post(path, body)} returning parsed JSON. */
import {createStore, findSection, outlineStats, applyDoneTicks, readLocalStudyDone, writeLocalStudyDone, readLastCourse, writeLastCourse, readCoursePlace, writeCoursePlace, writeCourseProgress} from './store.mjs';
import {createApi, normalizeCourses, normalizeOutline, outlineFromTopics, friendlyError} from './api.mjs';
import {chatSession, tutorTopic} from './chat.mjs';
import {createRouter} from './router.mjs';
import {createTheme} from './theme.mjs';
import {createDialogs, createToaster, h} from './dom.mjs';
import {VIEW_IDS} from './views/index.mjs';
import {createShell} from './shell.mjs';
import {sanitize} from './render-client.mjs';

const hostPrintOwner = new WeakMap();
const hostPrintAncestor = 'lh-print-host-ancestor';

function safeStorage(win) { try { return win.localStorage || null; } catch { return null; } }

/** Plain text as paragraphs: the fallback whenever the server renderer is unavailable. */
function textFragment(text) {
  const frag = document.createDocumentFragment();
  for (const para of String(text || '').split(/\n{2,}/)) if (para.trim()) frag.appendChild(h('p', {text: para.trim()}));
  return frag;
}

export function mountLearningHub(el, {api: transport, host = false, win = window, storage, timeoutMs = 30000, importer} = {}) {
  if (!transport || typeof transport.get !== 'function') throw new TypeError('mountLearningHub needs an api transport');
  el.classList.add('lh-app');
  let stopHostBounds = () => {};
  if (host) {
    el.dataset.embedded = 'true';
    const syncHostBounds = () => {
      el.style.setProperty('--lh-host-left', `${Math.max(0, el.getBoundingClientRect().left)}px`);
    };
    const observer = typeof ResizeObserver === 'function' ? new ResizeObserver(syncHostBounds) : null;
    observer?.observe(el);
    win.addEventListener('resize', syncHostBounds);
    const doc = el.ownerDocument;
    const printAncestors = [];
    const finishPrint = () => {
      if (hostPrintOwner.get(doc) !== finishPrint) return;
      for (const [ancestor, hadClass] of printAncestors) {
        ancestor.classList.remove(hostPrintAncestor);
        if (!hadClass && !ancestor.classList.length) ancestor.removeAttribute('class');
      }
      printAncestors.length = 0;
      el.removeAttribute('data-lh-print-active');
      hostPrintOwner.delete(doc);
    };
    const preparePrint = () => {
      finishPrint();
      if (hostPrintOwner.has(doc)) return;
      const pane = el.querySelector(':is(#lh-panel-study, #lh-panel-tutor):not([hidden])');
      const visible = pane && !pane.closest('[hidden], [inert], [aria-hidden="true"]')
        && pane.getClientRects().length > 0 && win.getComputedStyle(pane).visibility === 'visible';
      if (!visible) return;
      hostPrintOwner.set(doc, finishPrint);
      el.setAttribute('data-lh-print-active', '');
      for (let ancestor = el.parentElement; ancestor; ancestor = ancestor.parentElement) {
        if (ancestor.classList.contains(hostPrintAncestor)) continue;
        printAncestors.push([ancestor, ancestor.hasAttribute('class')]);
        ancestor.classList.add(hostPrintAncestor);
      }
    };
    win.addEventListener('beforeprint', preparePrint);
    win.addEventListener('afterprint', finishPrint);
    syncHostBounds();
    stopHostBounds = () => {
      observer?.disconnect();
      win.removeEventListener('resize', syncHostBounds);
      win.removeEventListener('beforeprint', preparePrint);
      win.removeEventListener('afterprint', finishPrint);
      finishPrint();
      el.style.removeProperty('--lh-host-left');
    };
  }
  const store = createStore({
    route: {course: null, unit: null, section: null, view: 'home'},
    courses: {state: 'loading', list: [], error: ''},
    course: {id: null, state: 'idle', detail: null, outline: null, error: ''},
    theme: {pref: 'auto', theme: 'light'},
  });
  const api = createApi(transport, {timeoutMs, win});
  async function uploadFile(file) {
    if (typeof win.__lhUploadFile === 'function') return win.__lhUploadFile(file);
    if (!host || typeof win.fetch !== 'function' || typeof win.FormData !== 'function') {
      throw new Error('Choose a file import from the installed Learning Hub app');
    }
    const form = new win.FormData();
    form.append('file', file, file.name || 'upload');
    const reply = await win.fetch('/api/upload/file', {method: 'POST', body: form, credentials: 'same-origin'});
    let data = null;
    try { data = await reply.json(); } catch { data = null; }
    if (!reply.ok) throw new Error(data?.error || 'The file could not be uploaded');
    const path = Array.isArray(data?.paths) ? data.paths.find(value => typeof value === 'string' && value) : '';
    if (!path) throw new Error('KiroCrew did not return the uploaded file');
    return path;
  }
  const appStorage = storage === undefined ? safeStorage(win) : storage;
  const theme = createTheme(el, {win, storage: appStorage, onChange: t => store.set({theme: t})});
  const router = createRouter({win, views: VIEW_IDS, onChange: route => store.set({route})});
  store.set({route: router.current()});
  const toast = createToaster(el, {win});
  const dialog = createDialogs(el);

  /** ctx.render: the app's own server renderer (POST /render); escaped text otherwise. The HTML is
   * filtered by render-client's sanitize, like every other rendered fragment (R16 H5: quiz and
   * flashcard popups used to insert it unfiltered). */
  async function render(text, options = {}) {
    try {
      const out = await api.render({text: String(text || ''), ...options});
      if (out && typeof out.html === 'string') return sanitize(out.html, el.ownerDocument || document);
    } catch { /* fall through to plain text */ }
    return textFragment(text);
  }

  let listSeq = 0, courseSeq = 0, disposed = false;
  async function loadCourses() {
    const seq = ++listSeq;
    store.set({courses: {state: 'loading', list: store.get().courses.list, error: ''}});
    try {
      const list = normalizeCourses(await api.courses());
      if (disposed || seq !== listSeq) return;
      store.set({courses: {state: 'ready', list, error: ''}});
      const wanted = store.get().route.course;
      if (!list.length) return;
      if (!wanted) {
        const saved = readLastCourse(appStorage);
        const pick = (saved && list.some(c => c.id === saved)) ? saved : list[0].id;
        const place = pick === saved ? readCoursePlace(appStorage, pick) : null;
        router.navigate(place ? {course: pick, ...place} : {course: pick}, {replace: true});
      } else if (!list.some(c => c.id === wanted)) {
        toast('That course could not be found, so your first course is open instead.');
        router.navigate({course: list[0].id}, {replace: true});
      } else if (store.get().course.id !== wanted || store.get().course.state === 'error') {
        writeLastCourse(appStorage, wanted);
        loadCourse(wanted);
      }
    } catch (err) {
      if (disposed || seq !== listSeq) return;
      store.set({courses: {state: 'error', list: [], error: friendlyError(err)}});
    }
  }

  async function loadCourse(id) {
    if (!id) return;
    const seq = ++courseSeq;
    store.set({course: {id, state: 'loading', detail: null, outline: null, error: ''}});
    const [detail, outline] = await Promise.allSettled([api.course(id), api.outline(id)]);
    if (disposed || seq !== courseSeq) return;
    if (detail.status === 'rejected') {
      store.set({course: {id, state: 'error', detail: null, outline: null, error: friendlyError(detail.reason)}});
      return;
    }
    const baseShaped = (outline.status === 'fulfilled' && normalizeOutline(outline.value)) || outlineFromTopics(detail.value) || {units: [], source: 'empty'};
    // Merge persisted localStorage ticks + backend-persisted done sections cleanly in both directions
    const localDone = readLocalStudyDone(appStorage, id);
    const serverDone = new Set();
    for (const u of baseShaped.units || []) {
      for (const sec of u.sections || []) {
        if (sec.done && sec.id) serverDone.add(sec.id);
      }
    }
    const unsyncedLocal = Array.from(localDone).filter(sid => !serverDone.has(sid));
    if (unsyncedLocal.length) {
      api.post(api.paths.doneSections(id), {section_ids: unsyncedLocal, done: true}).catch(() => {});
    }
    const mergedDone = new Set([...serverDone, ...localDone]);
    if (mergedDone.size) writeLocalStudyDone(appStorage, id, mergedDone);
    const shaped = applyDoneTicks(baseShaped, mergedDone);
    writeCourseProgress(appStorage, id, outlineStats(shaped));
    store.set({course: {id, state: 'ready', detail: detail.value, outline: shaped, error: ''}});
    tidyRoute();
  }

  /** Drop a unit or section the outline does not have, so the page never shows a ghost. */
  function tidyRoute() {
    const {route, course} = store.get();
    if (course.state !== 'ready' || course.id !== route.course || !route.unit) return;
    const hit = findSection(course.outline, route.unit, route.section);
    if (!hit) router.navigate({unit: null}, {replace: true});
    else if (route.section && !hit.section && !(route.view === 'study' && route.unit === 'unit-0-foundations')) router.navigate({section: null}, {replace: true});
  }

  const unsubscribe = store.subscribe((s, prev) => {
    if (s.course.state === 'ready' && s.course.outline && s.course.outline !== prev.course?.outline) {
      writeCourseProgress(appStorage, s.course.id, outlineStats(s.course.outline));
    }
    if (s.route === prev.route) return;
    if (s.route.course && s.courses.list.some(c => c.id === s.route.course)) {
      writeLastCourse(appStorage, s.route.course);
      writeCoursePlace(appStorage, s.route.course, s.route);
    }
    if (s.route.course !== prev.route.course && s.courses.state === 'ready') {
      if (s.courses.list.some(c => c.id === s.route.course)) loadCourse(s.route.course);
      else if (s.courses.list.length) router.navigate({course: s.courses.list[0].id}, {replace: true});
    } else tidyRoute();
  });

  // Tutor and the other views share the conversation for the current study topic.
  const sessionFor = courseId => {
    const {course, route} = store.get();
    const own = course.id === courseId;
    const topicId = own ? tutorTopic(course.outline, course.detail, route.unit, route.section) : null;
    const hit = own && route.unit ? findSection(course.outline, route.unit, route.section) : null;
    const guideLocation = hit?.unit ? {unit: hit.unit.id, section: hit.section?.id || null} : null;
    return chatSession(api, courseId, {topicId, guideLocation, guideTitle: hit?.section?.title || hit?.unit?.title,
      win, storage: appStorage});
  };

  const ctx = Object.freeze({api, store, navigate: router.navigate, render, dialog, toast, chatSession: sessionFor, uploadFile});
  const actions = {
    retryCourses: () => loadCourses(),
    retryCourse: () => loadCourse(store.get().route.course),
    setAppearance: pref => theme.set(pref),
  };
  const shell = createShell(el, {store, router, theme, ctx, actions, importer});
  loadCourses();

  function dispose() {
    if (disposed) return;
    disposed = true;
    unsubscribe();
    dialog.closeAll();
    shell.dispose();
    router.dispose();
    theme.dispose();
    toast.dispose();
    stopHostBounds();
  }
  return {dispose, ctx, store, router, actions};
}
