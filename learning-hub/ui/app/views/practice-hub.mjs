/** Consolidated Practice & Progress hub: Quizzes & Flashcards, Syntea Exam Prep & Rubrics,
 *  and Progress & Focus Timer in one unified workspace with a direct Tutor shortcut. */
import {h, button} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {mount as mountPractice} from './practice.mjs';
import {mount as mountExamPrep} from './exam-prep.mjs';
import {mount as mountProgress} from './progress.mjs';

const SUBTABS = Object.freeze([
  {id: 'practice', label: 'Quizzes & Flashcards', icon: 'target', mount: mountPractice},
  {id: 'exam-prep', label: 'Exam Prep & Rubrics', icon: 'check', mount: mountExamPrep},
  {id: 'progress', label: 'Progress & Timer', icon: 'chart', mount: mountProgress},
]);
const HUB_VIEWS = new Set(['practice', 'exam-prep', 'progress']);

export function createSubtabStore(parentStore, subId, getActive) {
  const listeners = new Set();
  const mapState = s => {
    if (!s || typeof s !== 'object') return s;
    const view = s.route?.view;
    if (!HUB_VIEWS.has(view)) return s;
    const virtualView = getActive() === subId ? subId : 'home';
    if (view === virtualView) return s;
    return {...s, route: {...s.route, view: virtualView}};
  };
  let lastParent = parentStore.get();
  let lastMapped = mapState(lastParent);
  const notify = parentState => {
    const nextMapped = mapState(parentState);
    const prevMapped = lastMapped;
    if (parentState === lastParent && nextMapped?.route?.view === prevMapped?.route?.view) return;
    lastParent = parentState;
    lastMapped = nextMapped;
    for (const fn of Array.from(listeners)) {
      try { fn(nextMapped, prevMapped); } catch { /* child listener */ }
    }
  };
  return {
    proxy: {
      get: () => mapState(parentStore.get()),
      set: patch => parentStore.set(patch),
      subscribe(fn) {
        listeners.add(fn);
        return () => listeners.delete(fn);
      },
    },
    notify,
  };
}

export function mount(el, ctx) {
  const {store, navigate} = ctx;
  let active = store.get()?.route?.view === 'exam-prep' ? 'exam-prep'
    : store.get()?.route?.view === 'progress' ? 'progress' : 'practice';
  let disposed = false;

  const panels = new Map();
  const disposers = new Map();
  const tabButtons = new Map();
  const subStores = new Map();

  const tabBar = h('div', {class: 'lh-seg lh-practice-hub-tabs', attrs: {role: 'tablist', 'aria-label': 'Practice and progress sections'}});
  for (const sub of SUBTABS) {
    const btn = h('button', {
      type: 'button',
      class: 'lh-practice-hub-tab',
      attrs: {
        role: 'tab',
        id: `lh-ph-tab-${sub.id}`,
        'aria-selected': 'false',
        'aria-controls': `lh-ph-panel-${sub.id}`,
      },
      onClick: () => select(sub.id),
    }, icon(sub.icon), h('span', {text: sub.label}));
    tabButtons.set(sub.id, btn);
    tabBar.appendChild(btn);

    const panel = h('div', {
      id: `lh-ph-panel-${sub.id}`,
      class: 'lh-practice-hub-panel',
      hidden: true,
      attrs: {role: 'tabpanel', 'aria-labelledby': `lh-ph-tab-${sub.id}`},
    });
    panels.set(sub.id, panel);
    subStores.set(sub.id, createSubtabStore(store, sub.id, () => active));
  }

  const tutorBtn = button('Study with Tutor', {
    icon: 'chat',
    cls: 'lh-btn-sm',
    title: 'Return to Course Tutor with your current section and practice context',
    onClick: () => navigate({view: 'tutor'}),
  });

  const bar = h('div', {class: 'lh-practice-hub-bar'}, tabBar, tutorBtn);
  const host = h('div', {class: 'lh-practice-hub-host'}, ...panels.values());
  el.replaceChildren(h('div', {class: 'lh-stack lh-practice-hub'}, bar, host));

  function ensureMounted(id) {
    if (disposed || disposers.has(id)) return;
    const sub = SUBTABS.find(item => item.id === id);
    const panel = panels.get(id);
    const childStore = subStores.get(id)?.proxy;
    if (!sub || !panel || !childStore) return;
    const childCtx = {...ctx, store: childStore};
    try {
      const cleanup = sub.mount(panel, childCtx);
      disposers.set(id, typeof cleanup === 'function' ? cleanup : null);
    } catch {
      panel.replaceChildren(h('section', {class: 'lh-banner error', attrs: {role: 'alert'}},
        icon('alert'),
        h('div', null,
          h('h2', {text: `${sub.label} could not open`}),
          h('p', {text: 'Something went wrong while opening this section. Your progress is safe.'}))));
      disposers.set(id, null);
    }
  }

  function select(id) {
    const next = SUBTABS.some(item => item.id === id) ? id : 'practice';
    const changed = next !== active;
    active = next;
    ensureMounted(next);
    for (const [key, panel] of panels.entries()) {
      panel.hidden = key !== next;
    }
    for (const [key, btn] of tabButtons.entries()) {
      const on = key === next;
      btn.setAttribute('aria-selected', String(on));
      btn.classList.toggle('is-active', on);
    }
    if (changed) {
      const parentState = store.get();
      for (const entry of subStores.values()) entry.notify(parentState);
    }
  }

  function syncFromStore(s, prev) {
    for (const entry of subStores.values()) entry.notify(s);
    if (s?.practiceIntent) {
      select('practice');
      return;
    }
    const nextView = s?.route?.view;
    const prevView = prev?.route?.view;
    if (nextView !== prevView) {
      if (nextView === 'exam-prep') select('exam-prep');
      else if (nextView === 'progress') select('progress');
      else if (nextView === 'practice' && prevView && !HUB_VIEWS.has(prevView)) select(active);
    }
  }

  select(active);

  const unsub = store.subscribe(syncFromStore);
  return () => {
    disposed = true;
    unsub();
    for (const fn of disposers.values()) {
      if (typeof fn === 'function') {
        try { fn(); } catch { /* child view cleanup */ }
      }
    }
    disposers.clear();
  };
}
