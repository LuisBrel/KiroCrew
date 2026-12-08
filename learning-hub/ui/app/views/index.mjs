/** F9 view registry. A view module exports mount(el, ctx) -> dispose, where
 * ctx = {api, store, navigate, render, dialog, toast}. A module that does not exist yet
 * (a later build item) shows a plain "not built yet" card instead of an error. */
import {h, button} from '../dom.mjs';
import {icon} from '../icons.mjs';

export const VIEWS = Object.freeze([
  {id: 'home', label: 'Home', icon: 'home', module: './home.mjs', placement: 'tab',
    blurb: 'Your next step, your course progress and your weak spots.'},
  {id: 'degree', label: 'Degree', icon: 'cap', module: './degree.mjs', placement: 'tab',
    blurb: 'Your credit position, time remaining, required pace and the next module to secure.'},
  {id: 'paths', label: 'Career paths', icon: 'mode-guided', module: './career-paths.mjs', placement: 'tab',
    blurb: 'Career paths, required skills, structured stages, portfolio projects and skill roadmaps.'},
  {id: 'modules', label: 'Modules', icon: 'list', module: './modules.mjs', placement: 'tab',
    blurb: 'Every handbook module, its assessment, workload, prerequisites and your current status.'},
  {id: 'study', label: 'Study', icon: 'book', module: './study.mjs', placement: 'tab',
    blurb: 'Read one section at a time, with hints, answers and a focus box.'},
  {id: 'tutor', label: 'Tutor', icon: 'chat', module: './tutor.mjs', placement: 'tab',
    blurb: 'Ask your course tutor about this section and get worked explanations.'},
  {id: 'projects', label: 'Projects', icon: 'code', module: './projects.mjs', placement: 'tab',
    blurb: 'Shape specs, scaffold multi-file code/SQL workspaces, run sandbox tests, and submit to Tutor.'},
  {id: 'practice', label: 'Practice & Progress', icon: 'target', module: './practice-hub.mjs', placement: 'tab',
    blurb: 'Quizzes, flashcards, Syntea exam prep, mock exams, focus timer, and study progress.'},
  {id: 'exam-prep', label: 'Exam prep', icon: 'check', module: './exam-prep.mjs', placement: 'alias', aliasOf: 'practice', subtab: 'exam-prep',
    blurb: 'Syntea-grounded unit weights, open-ended rubrics, high-frequency MCQs and hardest questions.'},
  {id: 'progress', label: 'Progress', icon: 'chart', module: './progress.mjs', placement: 'alias', aliasOf: 'practice', subtab: 'progress',
    blurb: 'Time studied, sections finished and why a topic needs another look.'},
  {id: 'library', label: 'Library', icon: 'library', module: './library.mjs', placement: 'tab',
    blurb: 'Videos, podcasts, images and narrated slides made for this course.'},
  {id: 'studio', label: 'Content studio', icon: 'sparkle', module: '../content-studio.mjs', placement: 'tab',
    blurb: 'Make new explainers for a section and see which makers are ready.'},
  {id: 'notes', label: 'Notes', icon: 'note', module: './notes.mjs', placement: 'side',
    blurb: 'Your own notes for this course, kept next to the lesson.'},
  {id: 'sources', label: 'Sources', icon: 'file', module: './sources.mjs', placement: 'side',
    blurb: 'Search and read the course books and handouts.'},
  {id: 'owner', label: 'Owner tools', icon: 'tools', module: './owner.mjs', placement: 'side',
    blurb: 'Share a concept and review generated material before learners see it.'},
]);

export const VIEW_IDS = Object.freeze(VIEWS.map(v => v.id));
export function viewById(id) { return VIEWS.find(v => v.id === id) || null; }

/** Resolve a view's module URL next to this registry file, preserving any cache-bust query. */
export function moduleUrl(view, base = import.meta.url) {
  const url = new URL(view.module, base);
  const v = new URL(base).searchParams.get('v');
  if (v && !url.searchParams.has('v')) url.searchParams.set('v', v);
  return url.href;
}

/** Load a view module; null when it is missing or exports no mount(). */
export async function loadView(id, importer = url => import(url)) {
  const view = viewById(id);
  if (!view) return null;
  try {
    const mod = await importer(moduleUrl(view));
    return mod && typeof mod.mount === 'function' ? mod : null;
  } catch { return null; }
}

export function notBuiltCard(view) {
  return h('section', {class: 'lh-card lh-not-built', dataset: {state: 'not-built'}},
    h('h2', null, icon(view.icon), `${view.label} is not built yet`),
    h('p', {text: view.blurb}),
    h('p', {class: 'lh-small', text: 'This part of Learning Hub is still being made. Everything else keeps working, and nothing you have done is lost.'}));
}

function failedCard(view, retry) {
  return h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'view-error'}},
    icon('alert'),
    h('div', null, h('h2', {text: `${view.label} could not open`}),
      h('p', {text: 'Something went wrong while opening this part. Your progress is safe.'}),
      button('Try again', {icon: 'retry', onClick: retry})));
}

/** Mount a view into its panel. Returns dispose(); the panel shows a card when the
 * module is missing (not built yet) or its mount() throws. */
export function mountView(id, el, ctx, {importer} = {}) {
  const view = viewById(id);
  let disposed = false, dispose = null;
  async function start() {
    el.replaceChildren(h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': `Opening ${view.label}`}}, h('span'), h('span'), h('span')));
    const mod = await loadView(id, importer);
    if (disposed) return;
    if (!mod) { el.replaceChildren(notBuiltCard(view)); el.dataset.state = 'not-built'; return; }
    el.replaceChildren();
    try {
      let result = mod.mount(el, ctx);
      if (result && typeof result.then === 'function') result = await result;
      if (disposed) { if (typeof result === 'function') result(); return; }
      dispose = typeof result === 'function' ? result : null;
      el.dataset.state = 'ready';
    } catch {
      el.replaceChildren(failedCard(view, () => { start(); }));
      el.dataset.state = 'error';
    }
  }
  if (!view) { el.replaceChildren(); return () => {}; }
  start();
  return () => { disposed = true; if (dispose) { try { dispose(); } catch { /* a view's own cleanup */ } } };
}
