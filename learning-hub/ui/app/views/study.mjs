/** Study mode (PLAN B4): one section at a time, from the published guide (F5) or, until
 * C3 publishes, A3's render_section over the course contract; the server decides
 * which (backend/render_bridge.py study_section). The reader shows A3's fragment with
 * its focus box and inline hints and answers; a toolbar has Listen (the browser's own
 * voice) and the section tick; glossary terms open a definition in place. Ids stay in
 * URLs and data attributes; the learner only ever reads titles and sentences. */
import {h, replace, button, uid} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {findSection, READING_WIDTHS, DEFAULT_READING_WIDTH, setReadingWidth} from '../store.mjs';
import {friendlyError} from '../api.mjs';
import {sanitize, ensureStyles} from '../render-client.mjs';
import {openGuide} from '../guide.mjs';
import {askTutor} from '../quiz.mjs';

const DONE_KEY = 'learning-hub:study-done:v1:';
const CACHE_MAX = 40;
const PRIORITY = [[/^high|critical|foundational/i, 'High priority', 'danger'], [/^med/i, 'Medium priority', 'warning'], [/^low/i, 'Lower priority', '']];

/* ----- practice cards: ask the tutor about this one (never the answer) ----- */
const ASK_CHARS = 300;
const flat = v => String(v ?? '').replace(/\s+/g, ' ').trim();

/** The item id a practice card names: the guide's own qid, else the card's data-atom. */
export function practiceItemId(qa) {
  const qid = flat(qa?.querySelector?.('.qid')?.textContent || '');
  return qid || flat(qa?.getAttribute?.('data-atom') || '');
}

/** The card's own Type tag ("explain"), when the guide printed one. */
export function practiceType(qa) {
  for (const tag of (qa?.querySelectorAll?.('.tags .tag') || [])) {
    if (/^type$/i.test(flat(tag.querySelector('.k')?.textContent || ''))) return flat(tag.querySelector('.v')?.textContent || '');
  }
  return '';
}

/** The button's own name, so the item id stays in the label when the guide prints one. */
export function practiceAskLabel(qa) {
  const id = practiceItemId(qa);
  return id ? `Ask the tutor about ${id}` : 'Ask the tutor about this question';
}

/** The tutor request for one practice card, built when the learner clicks it: names the
 * item, quotes the question (bounded) and asks for a hint or first step, never the answer. */
export function practiceAskText(qa, title) {
  const id = practiceItemId(qa);
  const question = flat(qa?.querySelector?.('.q')?.textContent || '');
  const quoted = question.length > ASK_CHARS ? `${question.slice(0, ASK_CHARS - 1).trimEnd()}…` : question;
  const type = practiceType(qa);
  const where = flat(title) || 'this section';
  const head = id ? `Practice item "${id}" in "${where}"` : `Practice item in "${where}"`;
  const asks = 'Please give me a hint or the first step, and check my thinking after — do not give me the answer yet.';
  return `${head}${quoted ? `: "${quoted}"` : ''}\n${type ? `This is ${/^[aeiou]/i.test(type) ? 'an' : 'a'} '${type}' question. ` : ''}${asks}`;
}

function safeStorage(win) { try { return win.localStorage || null; } catch { return null; } }

/** Sections the learner ticked on this device, per course. */
export function readDone(storage, course) {
  try { const v = JSON.parse(storage?.getItem(DONE_KEY + course) || '[]'); return new Set(Array.isArray(v) ? v.filter(x => typeof x === 'string') : []); } catch { return new Set(); }
}
export function writeDone(storage, course, set) {
  try { storage?.setItem(DONE_KEY + course, JSON.stringify(Array.from(set).slice(0, 2000))); return true; } catch { return false; }
}

/** The outline with local ticks applied; the same object when nothing changes. */
export function withTicks(outline, done) {
  if (!outline || !done.size) return outline;
  let changed = false;
  const units = outline.units.map(u => {
    let touched = false;
    const sections = u.sections.map(x => { if (done.has(x.id) && !x.done) { touched = changed = true; return {...x, done: true, local: true}; } return x; });
    return touched ? {...u, sections} : u;
  });
  return changed ? {...outline, units} : outline;
}

/** Previous and next section across units, from the outline the sidebar shows. */
export function neighbours(outline, sectionId) {
  const flat = (outline?.units || []).flatMap(u => u.sections.map(s => ({unit: u, section: s})));
  const i = flat.findIndex(x => x.section.id === sectionId);
  return i < 0 ? {prev: null, next: null} : {prev: flat[i - 1] || null, next: flat[i + 1] || null};
}

/** Plain text to read aloud: the lesson without hidden answers, math sources or drawings. */
export function listenText(root) {
  const copy = root.cloneNode(true);
  copy.querySelectorAll('details, annotation, svg, .lh-vh, header.lh, script, style, [data-part="practice-ask"]').forEach(n => n.remove());
  copy.querySelectorAll('p, li, h4, h5, dt, dd, tr').forEach(n => n.append('. '));
  return copy.textContent.replace(/\s+/g, ' ').replace(/(\.\s*){2,}/g, '. ').trim();
}

/** Speech chunks short enough for every browser voice (some stop at ~250 characters). */
export function speechChunks(text, max = 220) {
  const out = [];
  for (const sentence of String(text || '').match(/[^.!?]+[.!?]*\s*/g) || []) {
    let s = sentence.trim();
    while (s.length > max) { const cut = s.lastIndexOf(' ', max) > 40 ? s.lastIndexOf(' ', max) : max; out.push(s.slice(0, cut)); s = s.slice(cut).trim(); }
    if (s) out.push(s);
  }
  return out;
}

const WIDTH_LABELS = {comfortable: ['Comfortable', 'A narrower column, easy on the eyes'],
  wide: ['Wide', 'A wide column (the default)'], full: ['Full', 'Use the whole width of the window']};

/** Reading width switch (G3): three radios; the choice lives in the app store as reading.width. */
export function widthControl(store) {
  const name = uid('lh-width');
  const seg = h('fieldset', {class: 'lh-seg lh-width-seg', dataset: {part: 'width'}},
    h('legend', {class: 'lh-vh', text: 'Reading width'}),
    READING_WIDTHS.map(value => {
      const id = uid('lh-w');
      const [label, title] = WIDTH_LABELS[value];
      return [h('input', {type: 'radio', name, id, value, onChange: () => setReadingWidth(store, value)}),
        h('label', {attrs: {for: id, title}}, h('span', {text: label}))];
    }));
  const sync = width => { for (const r of seg.querySelectorAll('input')) r.checked = r.value === (width || DEFAULT_READING_WIDTH); };
  return {el: seg, sync};
}

export function priorityBadge(value) {
  const hit = PRIORITY.find(([rx]) => rx.test(String(value || '')));
  return hit ? h('span', {class: `lh-badge${hit[2] ? ' lh-tone-' + hit[2] : ''}`, text: hit[1]}) : null;
}


export function mount(el, ctx, {win = window} = {}) {
  const {api, store, navigate, toast} = ctx;
  ensureStyles(el);
  const storage = safeStorage(win);
  const cache = new Map();
  const speech = win.speechSynthesis && typeof win.SpeechSynthesisUtterance === 'function' ? win.speechSynthesis : null;
  let seq = 0, shownKey = '', speaking = false, narrationReady = null, disposed = false, pop = null, data = null;

  const listen = button('Listen', {attrs: {'aria-pressed': 'false', title: speech ? 'Read this section aloud' : 'This browser has no built-in voice'}, onClick: toggleListen});
  if (!speech) listen.disabled = true;
  const tick = button('Mark section as done', {icon: 'check', attrs: {'aria-pressed': 'false'}, onClick: toggleTick});
  const preview = button('Study guide', {icon: 'book', title: 'Open this course’s full study guide',
    onClick: () => openGuide(ctx, store.get().course.id,
      {title: 'Study guide', label: store.get().course.detail?.title || ''})});
  const width = widthControl(store);
  width.sync(store.get().reading?.width);
  const meta = h('div', {class: 'lh-meta', dataset: {part: 'meta'}});
  const listenNote = h('p', {class: 'lh-small lh-listen-note', hidden: true, dataset: {part: 'listen-note'}});
  const reader = h('div', {class: 'lh-reader', attrs: {tabindex: '-1', 'aria-live': 'off'}, dataset: {part: 'reader'}});
  const nav = h('nav', {class: 'lh-reader-nav', attrs: {'aria-label': 'Previous and next section'}});
  const status = h('div', {attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'status'}});
  const card = h('article', {class: 'lh-card', attrs: {'aria-label': 'Study'}},
    h('div', {class: 'lh-toolbar'}, h('div', {class: 'lh-row'}, listen, preview), h('div', {class: 'lh-row'}, width.el, tick)), listenNote, meta, status, reader, nav);
  const upNext = h('div', {class: 'lh-card', dataset: {part: 'up-next'}});
  const practise = h('div', {class: 'lh-card'}, h('h2', {text: 'Practise this section'}),
    h('p', {class: 'lh-small', text: 'Questions and cards built from this section, or a question of your own for the tutor.'}),
    h('div', {class: 'lh-stack'},
      button('Practice this section', {icon: 'target', primary: true, onClick: () => navigate({view: 'practice'})}),
      button('Ask the tutor about it', {icon: 'chat', onClick: () => navigate({view: 'tutor'})})));
  const side = h('aside', {class: 'lh-study-side', attrs: {'aria-label': 'Next steps'}}, practise, upNext);
  el.appendChild(h('div', {class: 'lh-study'}, card, side));

  function stopSpeaking() {
    if (speech && speaking) speech.cancel();
    speaking = false; listen.setAttribute('aria-pressed', 'false'); listen.querySelector('span').textContent = 'Listen';
  }
  function toggleListen() {
    if (!speech) return;
    if (speaking) { stopSpeaking(); return; }
    const chunks = speechChunks(listenText(reader));
    if (!chunks.length) return;
    speaking = true; listen.setAttribute('aria-pressed', 'true'); listen.querySelector('span').textContent = 'Stop reading';
    speech.cancel();
    chunks.forEach((text, i) => {
      const u = new win.SpeechSynthesisUtterance(text);
      u.lang = (el.closest('[lang]')?.getAttribute('lang')) || 'en';
      if (i === chunks.length - 1) u.onend = () => { if (speaking) stopSpeaking(); };
      speech.speak(u);
    });
  }

  function current(s) {
    const hit = s.course.state === 'ready' && s.route.unit ? findSection(s.course.outline, s.route.unit, s.route.section) : null;
    return hit && hit.section ? hit : null;
  }

  function renderTick(s) {
    const hit = current(s);
    const done = !!hit?.section.done;
    tick.setAttribute('aria-pressed', String(done));
    tick.querySelector('span').textContent = done ? 'Done' : 'Mark section as done';
    tick.disabled = !hit;
  }
  function toggleTick() {
    const s = store.get(), hit = current(s);
    if (!hit) return;
    const local = readDone(storage, s.course.id);
    if (hit.section.done && !local.has(hit.section.id)) { toast('This section is already done in your course record.'); return; }
    if (local.has(hit.section.id)) local.delete(hit.section.id); else local.add(hit.section.id);
    writeDone(storage, s.course.id, local);
    const units = s.course.outline.units.map(u => (u.id !== hit.unit.id ? u : {...u, sections: u.sections.map(x => (x.id === hit.section.id ? {...x, done: local.has(x.id), local: true} : x))}));
    store.set({course: {...s.course, outline: {...s.course.outline, units}}});
    toast(local.has(hit.section.id) ? 'Section marked as done.' : 'Section marked as not done.');
  }

  function renderSide(s, hit) {
    const {prev, next} = neighbours(s.course.outline, hit.section.id);
    replace(nav,
      prev ? button(prev.section.title, {icon: 'chevron', cls: 'lh-prev', attrs: {title: `Previous: ${prev.section.title}`}, onClick: () => navigate({unit: prev.unit.id, section: prev.section.id})}) : h('span'),
      next ? button(next.section.title, {icon: 'arrow', primary: true, cls: 'lh-next', attrs: {title: `Next: ${next.section.title}`}, onClick: () => navigate({unit: next.unit.id, section: next.section.id})}) : h('span'));
    replace(upNext, h('p', {class: 'lh-kicker', text: 'Up next'}),
      next ? [h('h3', {text: next.section.title}), h('p', {class: 'lh-small', text: next.unit.id === hit.unit.id ? 'Later in this unit' : `Next unit · ${next.unit.title}`}),
        button('Continue', {icon: 'arrow', onClick: () => navigate({unit: next.unit.id, section: next.section.id})})]
        : h('p', {class: 'lh-small', text: 'This is the last section of the course.'}));
  }

  function closePop() { if (pop) { pop.remove(); pop = null; } }
  reader.addEventListener('click', e => {
    const zoom = e.target.closest('button.zoom');
    if (zoom && reader.contains(zoom)) {
      const svg = zoom.closest('.visual, figure')?.querySelector('svg');
      if (svg) ctx.dialog({title: svg.querySelector('title')?.textContent || 'Diagram', className: 'lh-zoom',
        body: () => h('div', {class: 'lh-reader lh-zoom-body'}, svg.cloneNode(true))});
      return;
    }
    const a = e.target.closest('a[href^="#"]');
    if (!a || !reader.contains(a)) return;
    e.preventDefault(); // in-guide anchors must never move the app's own hash route
    const id = a.getAttribute('href').slice(1);
    const entry = data?.glossary?.[id];
    closePop();
    if (entry) {
      pop = h('div', {class: 'lh-gloss-pop', attrs: {role: 'dialog', 'aria-label': entry.term}, dataset: {part: 'glossary'}},
        h('strong', {text: entry.term}), h('span', {text: entry.definition || 'No definition is given for this term.'}));
      const box = card.getBoundingClientRect(), r = a.getBoundingClientRect();
      pop.style.left = `${Math.max(8, r.left - box.left)}px`; pop.style.top = `${r.bottom - box.top + 6}px`;
      card.style.position = 'relative'; card.appendChild(pop);
      const popBox = pop.getBoundingClientRect();
      pop.style.left = `${Math.max(8, Math.min(parseFloat(pop.style.left), box.width - popBox.width - 8))}px`;
      const below = r.bottom - box.top + 6;
      if (below + popBox.height > box.height - 8) {
        pop.style.top = `${Math.max(8, r.top - box.top - popBox.height - 6)}px`;
      }
      return;
    }
    const target = Array.from(reader.querySelectorAll('[id]')).find(n => n.id === id);
    if (target) target.scrollIntoView({block: 'center'});
  });
  const onKey = e => { if (e.key === 'Escape') closePop(); };
  const onDocClick = e => { if (pop && !pop.contains(e.target) && !e.target.closest('a.gl')) closePop(); };
  el.ownerDocument.addEventListener('keydown', onKey);
  el.ownerDocument.addEventListener('click', onDocClick);

  function showMessage(title, text, actions, state) {
    reader.replaceChildren(); meta.replaceChildren(); listen.disabled = true;
    replace(status, h('section', {class: state === 'error' ? 'lh-banner error' : 'lh-empty', dataset: {state}},
      icon(state === 'error' ? 'alert' : 'book', {size: 24}), h('div', null, h('h2', {text: title}), h('p', {text}), h('div', {class: 'lh-row'}, actions))));
  }


  function showSection(s, hit, result) {
    data = result;
    status.replaceChildren();
    reader.replaceChildren(sanitize(result.html, el.ownerDocument));
    reader.dataset.source = result.source || '';
    addPracticeAsk(hit);
    replace(meta, priorityBadge(result.section?.priority),
      h('span', {class: 'lh-badge', text: `Section ${hit.sectionIndex + 1} of ${hit.unit.sections.length}`}),
      result.source === 'contract' ? h('span', {class: 'lh-badge', attrs: {title: 'Shown from the course contract until the reading guide is published'}, text: 'Draft reading view'}) : null);
    listen.disabled = !speech;
  }

  /** One secondary "Ask the tutor" per practice question card, after its Answer fold.
   * Added to the live reader only: the sanitized fragment (and the guide file) stay as served. */
  function addPracticeAsk(hit) {
    const title = hit?.section?.title || '';
    for (const qa of reader.querySelectorAll('section.practice .qa')) {
      if (qa.querySelector('[data-part="practice-ask"]')) continue;   // already added
      const ask = button('Ask the tutor', {icon: 'chat',
        attrs: {'data-part': 'practice-ask', 'aria-label': practiceAskLabel(qa)},
        onClick: () => askTutor(ctx, store.get().course.id, practiceAskText(qa, title))});
      const row = h('div', {class: 'lh-row', style: {'margin-top': '8px'}}, ask);
      const fold = qa.querySelector('details.answer');
      if (fold) fold.after(row); else qa.appendChild(row);
    }
  }

  async function probeNarration() {
    if (narrationReady !== null) return;
    narrationReady = false;
    try {
      const raw = await api.get(api.paths.contentBackends());
      const rows = Array.isArray(raw) ? raw : (raw?.backends || []);
      narrationReady = rows.some(r => r && r.backend === 'narration' && r.state === 'ready');
    } catch { narrationReady = false; }
    if (disposed) return;
    listenNote.hidden = !narrationReady && !!speech;
    replace(listenNote, narrationReady
      ? ['A narrated recording of a section can be made in ', button('Content studio', {cls: 'lh-linkish', onClick: () => navigate({view: 'studio'})}), '.']
      : (speech ? [] : ['This browser has no built-in voice, so Listen is not available here.']));
  }

  async function load(s) {
    const hit = current(s);
    stopSpeaking(); closePop();
    if (!hit) {
      data = null; nav.replaceChildren(); upNext.replaceChildren();
      const first = s.route.unit ? findSection(s.course.outline, s.route.unit, null)?.unit?.sections?.[0] : null;
      showMessage('Pick a section to study', 'Choose a section in the sidebar. Study shows one section at a time, with its hints and answers.',
        first ? [button(`Start with ${first.title}`, {icon: 'arrow', primary: true, onClick: () => navigate({section: first.id})})] : [], 'pick');
      return;
    }
    renderSide(s, hit);
    const key = `${s.course.id}/${hit.section.id}`;
    const mine = ++seq;
    if (cache.has(key)) { showSection(s, hit, cache.get(key)); return; }
    reader.replaceChildren(); meta.replaceChildren();
    replace(status, h('div', {class: 'lh-skeleton', attrs: {'aria-label': `Opening ${hit.section.title}`}}, h('span'), h('span'), h('span')));
    let result;
    try { result = await api.get(api.paths.studySection(s.course.id, hit.section.id)); }
    catch (err) {
      if (disposed || mine !== seq) return;
      const missing = err?.kind === 'not-found';
      showMessage(missing ? 'This section is not ready to read yet' : 'This section could not open',
        missing ? 'Its reading guide has not been published. The tutor can still explain it, and practice still works.' : friendlyError(err),
        [missing ? null : button('Try again', {icon: 'retry', primary: true, onClick: () => load(store.get())}),
          button('Ask the tutor about it', {icon: 'chat', onClick: () => navigate({view: 'tutor'})})], missing ? 'not-published' : 'error');
      return;
    }
    if (disposed || mine !== seq) return;
    if (!result || result.state !== 'ready' || typeof result.html !== 'string') {
      showMessage('This section is not ready to read yet', 'Its reading guide has not been published. The tutor can still explain it, and practice still works.',
        [button('Ask the tutor about it', {icon: 'chat', primary: true, onClick: () => navigate({view: 'tutor'})})], 'not-published');
      return;
    }
    cache.set(key, result);
    if (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
    showSection(s, hit, result);
  }

  /** Local ticks survive a course reload: re-apply them to a fresh outline. */
  function keepTicks(s) {
    if (s.course.state !== 'ready' || !s.course.outline) return false;
    const next = withTicks(s.course.outline, readDone(storage, s.course.id));
    if (next !== s.course.outline) { store.set({course: {...s.course, outline: next}}); return true; }
    return false;
  }

  function onState(s, prev) {
    if (s.reading !== prev?.reading) width.sync(s.reading?.width);
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    if ((!prev || s.course.outline !== prev.course?.outline) && keepTicks(s)) return;
    renderTick(s);
    if (s.route.view !== 'study') { if (speaking && s.route !== prev?.route) stopSpeaking(); return; }
    const hit = current(s);
    const key = hit ? `${s.course.id}/${hit.section.id}` : `${s.course.id}/-`;
    if (key !== shownKey) { shownKey = key; load(s); }
    else if (hit && s.course.outline !== prev.course?.outline) renderSide(s, hit);
    probeNarration();
  }
  const unsubscribe = store.subscribe(onState);
  onState(store.get(), null);
  return () => {
    disposed = true; unsubscribe(); stopSpeaking(); closePop();
    el.ownerDocument.removeEventListener('keydown', onKey);
    el.ownerDocument.removeEventListener('click', onDocClick);
  };
}
