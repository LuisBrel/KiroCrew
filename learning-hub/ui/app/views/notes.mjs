/** Notes (PLAN B4; a3 C35, C36): the learner's own notes per section or for the whole
 * course, kept on this device in the old UI's storage keys (nothing is lost in the
 * switch). Every keystroke is saved at once, so leaving the page can never drop the last
 * edit, and the preview renders through the same server renderer as the tutor chat. */
import {h, replace, button, uid} from '../dom.mjs';
import {findSection} from '../store.mjs';
import {createRenderClient, ensureStyles} from '../render-client.mjs';

export const NOTE_MAX_CHARS = 20000;
const KEY_PREFIX = 'learning-hub:notes:v1';
const PREVIEW_DELAY_MS = 350;

export function noteKey(courseId, topicKey) { return `${KEY_PREFIX}:${encodeURIComponent(courseId)}:${encodeURIComponent(topicKey || '')}`; }

export function readNote(storage, courseId, topicKey) {
  try {
    const parsed = JSON.parse(storage?.getItem(noteKey(courseId, topicKey)) || 'null');
    return parsed && typeof parsed.text === 'string' ? {text: parsed.text.slice(0, NOTE_MAX_CHARS), updated_at: Number(parsed.updated_at) || 0} : null;
  } catch { return null; }
}

export function writeNote(storage, courseId, topicKey, text, now = Date.now()) {
  try {
    const key = noteKey(courseId, topicKey);
    const trimmed = String(text ?? '').slice(0, NOTE_MAX_CHARS);
    if (!trimmed.trim()) storage?.removeItem(key);
    else storage?.setItem(key, JSON.stringify({text: trimmed, updated_at: now}));
    return true;
  } catch { return false; }
}

export function listNotes(storage, courseId) {
  const prefix = `${KEY_PREFIX}:${encodeURIComponent(courseId)}:`;
  const out = [];
  try {
    for (let i = 0; i < (storage?.length || 0); i += 1) {
      const key = storage.key(i);
      if (!key || !key.startsWith(prefix)) continue;
      const topicKey = decodeURIComponent(key.slice(prefix.length));
      const note = readNote(storage, courseId, topicKey);
      if (note) out.push({topicKey, note});
    }
  } catch { /* storage denied */ }
  return out.sort((a, b) => b.note.updated_at - a.note.updated_at);
}

function sectionTitle(outline, id) {
  for (const u of outline?.units || []) for (const s of u.sections) if (s.id === id) return s.title;
  return null;
}

export function mount(el, ctx, {win = window} = {}) {
  const {api, store, navigate} = ctx;
  ensureStyles(el);
  let storage = null;
  try { storage = win.localStorage; } catch { storage = null; }
  const render = createRenderClient(api, {win});
  const editorId = uid('lh-note');
  let scope = {course: null, topic: ''}, timer = 0;

  const heading = h('h2', {text: 'Notes'});
  const scopeLine = h('p', {class: 'lh-small', dataset: {part: 'note-scope'}});
  const editor = h('textarea', {id: editorId, class: 'lh-input', rows: 12, maxLength: NOTE_MAX_CHARS,
    placeholder: 'Write in your own words. **bold**, lists, tables, `code` and $x^2$ formulas all work.'});
  const counter = h('p', {class: 'lh-small', attrs: {'aria-live': 'polite'}, dataset: {part: 'note-saved'}});
  const preview = h('div', {class: 'lh-rich', dataset: {part: 'note-preview'}});
  const toggles = h('div', {class: 'lh-row'});
  const others = h('ul', {class: 'lh-units', dataset: {part: 'note-list'}});
  const card = h('section', {class: 'lh-card'}, heading, scopeLine, toggles,
    h('label', {class: 'lh-label', attrs: {for: editorId}, text: 'Your note'}), editor, counter,
    h('h3', {style: {'margin-top': '16px'}, text: 'Preview'}), preview);
  const side = h('aside', {class: 'lh-card lh-study-side', attrs: {'aria-label': 'Other notes in this course'}}, h('h2', {text: 'Your notes in this course'}), others);
  el.appendChild(h('div', {class: 'lh-study lh-notes'}, card, side));

  function refreshPreview() {
    win.clearTimeout(timer);
    timer = win.setTimeout(() => {
      if (!editor.value.trim()) { replace(preview, h('p', {class: 'lh-small', text: 'Your formatted note appears here.'})); return; }
      render.into(preview, editor.value);
    }, PREVIEW_DELAY_MS);
  }

  function renderList(s) {
    const list = listNotes(storage, s.course.id);
    replace(others, list.length ? list.map(({topicKey, note}) => {
      const title = topicKey ? (sectionTitle(s.course.outline, topicKey) || 'A section that is no longer in the course') : 'Whole course';
      return h('li', null, h('button', {type: 'button', class: 'lh-unit-row', onClick: () => openScope(topicKey)},
        h('span', {text: title}), h('span', {class: 'lh-small', text: `${note.text.length} characters`})));
    }) : h('li', {class: 'lh-small', text: 'No notes yet.'}));
  }

  function openScope(topicKey) {
    const s = store.get();
    if (topicKey && sectionTitle(s.course.outline, topicKey)) {
      for (const u of s.course.outline.units) if (u.sections.some(x => x.id === topicKey)) { navigate({unit: u.id, section: topicKey}); break; }
      return;
    }
    show(s, topicKey);
  }

  function show(s, topicKey) {
    scope = {course: s.course.id, topic: topicKey};
    const title = topicKey ? sectionTitle(s.course.outline, topicKey) : null;
    scopeLine.textContent = title ? `For the section “${title}”.` : 'For the whole course.';
    const hit = s.route.unit ? findSection(s.course.outline, s.route.unit, s.route.section) : null;
    replace(toggles,
      hit?.section ? button('This section', {attrs: {'aria-pressed': String(!!topicKey)}, onClick: () => show(store.get(), hit.section.id)}) : null,
      button('Whole course', {attrs: {'aria-pressed': String(!topicKey)}, onClick: () => show(store.get(), '')}));
    editor.value = readNote(storage, s.course.id, topicKey)?.text || '';
    counter.textContent = editor.value ? `Saved on this device · ${editor.value.length} of ${NOTE_MAX_CHARS} characters` : '';
    refreshPreview();
    renderList(s);
  }

  editor.addEventListener('input', () => {
    const ok = writeNote(storage, scope.course, scope.topic, editor.value);
    counter.textContent = ok ? `Saved on this device · ${editor.value.length} of ${NOTE_MAX_CHARS} characters` : 'This browser does not allow saving notes here.';
    refreshPreview();
    renderList(store.get());
  });

  function onState(s, prev) {
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    const hit = s.route.unit ? findSection(s.course.outline, s.route.unit, s.route.section) : null;
    const topic = hit?.section?.id || '';
    if (!prev || scope.course !== s.course.id || (s.route !== prev.route && topic && topic !== scope.topic)) show(s, topic);
  }
  const off = store.subscribe(onState);
  onState(store.get(), null);
  return () => { off(); win.clearTimeout(timer); };
}
