/** Create, in the tutor chat (R16 H2): a button in the composer that opens an accessible
 * menu (Image, Diagram, Narration, Podcast (2 voices), Video explainer, Step-by-step
 * explainer, Flashcards, Quiz)
 * about the open section, with an optional field to narrow it down. Each choice becomes a
 * card in the transcript (media-cards.mjs) that shows its job state until it is ready.
 *
 * Contract (fixed by the R16 sub-conductor; tutor.mjs builds one ctx per conversation):
 *   mountCreate(ctx) -> {destroy()}
 *   createResource(ctx, kind, {topic, prompt, styles, length, deckSize, diagramKind, scope})
 *     -> Promise<HTMLElement card>
 * createResource appends its card itself with ctx.appendCard and returns it; callers
 * (H3's offers) must not append it again.
 *
 * The menu also asks which PART OF THE COURSE the content should come from, from the guide's
 * own outline (GET courses/<id>/content/scope), and sends the answer as `scope` so the words
 * can be grouped later ("everything for Unit 1"). The whole course is always offered, and is
 * what an unbuilt outline leaves.
 *
 * Server side: backend/create_resources.py through content_routes.py
 *   GET  courses/<id>/content/scope            (state ready|unavailable + units/sections)
 *   POST courses/<id>/content/create {slot, kind, topic, prompt?, section_id?, scope?}
 *   GET  courses/<id>/content/creations/<slot>          (re-read when the conversation reopens)
 *   POST courses/<id>/content/creations/<cid>/visual {slot, text}
 *   POST courses/<id>/content/creations/<cid>/video {slot}   (encode a finished explainer's own
 *                                                             frames into a file; a few seconds)
 *   GET  courses/<id>/content/creations/<cid>/video          (the mp4 itself; 404 until rendered)
 * When the words come from the tutor (narration, podcast, video, diagram, a focused deck)
 * the server answers `waiting` with the request to send; it goes to the tutor with
 * ctx.session.send when the tutor is free, else into the message box for the learner to
 * send. Flashcards and quizzes open the shared practice dialogs (quiz.mjs, flashcards.mjs).
 * The step-by-step explainer (R17 K8) needs no maker and no tutor turn: the server answers
 * `done` at once with one rendered frame per step of the section's worked example. The learner
 * can then ask for those frames as a file: the card POSTs to the video route, which
 * encodes the explainer's own frames here (sips + ffmpeg) and answers with what it made; the
 * card is re-rendered from that answer, never told it worked from the POST alone.
 * Paths are built here (api.mjs is not this module's). */
import {h, button, uid, createDialogs} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {API_BASE, friendlyError} from '../api.mjs';
import {CREATE_KINDS, KIND_WORDS, creationCard, normalizeCreation, ensureCardStyles} from '../media-cards.mjs';
import {sanitize} from '../render-client.mjs';
import {ensureC2Styles, normalizeSets, openQuiz} from '../quiz.mjs';
import {openFlashcards} from '../flashcards.mjs';
import {createModelMenu} from '../composer.mjs';

export {CREATE_KINDS};
export const POLL_MS = 3000;
export const MAX_PROMPT = 500;
export const MAX_TOPIC = 200;
const COURSE_ID = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/;
const SAFE_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;
const CREATION_ID = /^cc-[0-9a-f]{24}$/;
const SECTION_ID = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/;
//: The one scope vocabulary (practice.py's ``SCOPE_RE``): 'course', 'unit:u<n>' or 'section:s-<n>'.
//: Anything else is never sent, so a bad value cannot leave this card at all.
const SCOPE_OK = /^(course|unit:u[0-9]{1,3}|section:s-[A-Za-z0-9-]{1,40})$/;
const VISUAL_FENCE = /^ {0,3}(`{3,}|~{3,})[ \t]*(?:lh-)?visual[ \t]*$/im;
const MAX_REPLY = 60000;
const BACKEND_OF = Object.freeze({image: 'image', narration: 'narration', podcast: 'podcast', video: 'narrated-slides'});
const LIVE = new Set(['queued', 'running']);

function seg(value, re, what) {
  if (typeof value !== 'string' || !re.test(value)) throw new Error(`Invalid ${what}`);
  return encodeURIComponent(value);
}
const course = id => `${API_BASE}/courses/${seg(id, COURSE_ID, 'course')}`;
export const createPaths = Object.freeze({
  create: id => `${course(id)}/content/create`,
  list: (id, slot) => `${course(id)}/content/creations/${seg(slot, SAFE_SLOT, 'conversation')}`,
  scope: id => `${course(id)}/content/scope`,
  visual: (id, cid) => `${course(id)}/content/creations/${seg(cid, CREATION_ID, 'creation')}/visual`,
  explainerVideo: (id, cid) => `${course(id)}/content/creations/${seg(cid, CREATION_ID, 'creation')}/video`,
  backends: () => `${API_BASE}/content/backends`,
  settings: () => `${API_BASE}/content/settings`,
  practice: id => `${course(id)}/practice`,
  cardReview: cardId => `${API_BASE}/practice/cards/${encodeURIComponent(String(cardId))}/review`,
  render: () => `${API_BASE}/render`,
});

/** Which kinds read which remembered choice. The backend drops a style a kind cannot use (a
 *  two-host method on a single voice) and reads the length for a slide script as slides, so the
 *  card asks in the same terms rather than guessing here. */
const STYLE_KINDS = new Set(['narration', 'podcast']);
const LENGTH_KINDS = new Set(['narration', 'podcast', 'video']);

/** The learner's remembered pre-generation choices (create.length / create.styles), read from the
 *  same settings route the Content studio panel writes to, so a creation started from this card
 *  is asked for the same way as one started from the studio. Read once per page and never fatal:
 *  a settings route that cannot answer leaves the brief exactly as it was. */
let choiceCache = null;
async function rememberedChoices(api) {
  if (choiceCache) return choiceCache;
  choiceCache = {styles: [], length: '', deckSize: '', diagramKind: '', tables: null};
  try {
    const published = await api.get(createPaths.settings());
    const saved = (published && published.create) || {};
    const tables = (published && published.generator_presets) || null;
    const keys = table => (table && typeof table === 'object') ? Object.keys(table) : [];
    choiceCache = {styles: Array.isArray(saved.styles) ? saved.styles.filter(k => typeof k === 'string').slice(0, 3) : [],
                   length: ['short', 'medium', 'long'].includes(saved.length) ? saved.length : '',
                   deckSize: keys(tables && tables.deck_sizes).includes(saved.deck_size) ? saved.deck_size : '',
                   diagramKind: keys(tables && tables.diagram_kinds).includes(saved.diagram_kind) ? saved.diagram_kind : '',
                   tables};
  } catch { /* one try only; the defaults stand */ }
  return choiceCache;
}

const clip = (v, n) => (typeof v === 'string' ? v.replace(/\s+/g, ' ').trim().slice(0, n) : '');

/** The guide's own unit/section tree, in the shape the picker shows it (GET .../content/scope).
 *
 *  Ids that the scope vocabulary would refuse are dropped rather than offered, so the menu can
 *  never show a part it could not then send. */
export function normalizeParts(raw) {
  const units = Array.isArray(raw?.units) ? raw.units : [];
  return units.map(unit => ({
    id: typeof unit?.id === 'string' ? unit.id : '',
    label: typeof unit?.label === 'string' ? unit.label : '',
    sections: (Array.isArray(unit?.sections) ? unit.sections : [])
      .filter(s => s && typeof s.id === 'string' && SCOPE_OK.test(`section:${s.id}`))
      .map(s => ({id: s.id, label: typeof s.label === 'string' ? s.label : ''})),
  })).filter(unit => unit.id && SCOPE_OK.test(`unit:${unit.id}`));
}

/** The conversation's slot: a value or a getter on the session, else its state's slot. */
export function slotOf(ctx) {
  const s = ctx && ctx.session;
  if (!s) return null;
  let v = null;
  try { v = typeof s.slot === 'function' ? s.slot() : s.slot; } catch { v = null; }
  if (!v && typeof s.state === 'function') { try { v = s.state()?.slot; } catch { v = null; } }
  return typeof v === 'string' && SAFE_SLOT.test(v) ? v : null;
}

/** A card-shaped object for a creation the server has not answered yet (never a success). */
let localSeq = 0;
function localView(kind, topic, prompt, state, error = '', scope = '') {
  localSeq += 1;
  return {id: `local-${localSeq}`, kind: CREATE_KINDS.includes(kind) ? kind : 'image', state, topic: topic || 'this topic', prompt,
    createdAt: '', waitingFor: '', backendState: '', detail: '', fix: '', error, requestText: '', jobId: null, setId: null, scope,
    roles: [], alt: '', caption: '', transcript: '', title: '', speakers: [], language: 'en', html: '', count: 0, missing: false, label: ''};
}

/* ------------------------------------------------------------------ per-conversation controller */
const CONTROLLERS = new WeakMap();

function controller(ctx) {
  let c = CONTROLLERS.get(ctx);
  if (!c) { c = makeController(ctx); CONTROLLERS.set(ctx, c); }
  return c;
}

function makeController(ctx) {
  const win = ctx.win || window;
  const root = ctx.root || ctx.composerSlot || document.body;
  const cards = new Map();          // creation id -> card element
  const notes = new Map();          // creation id -> 'asking' | 'asked' | 'filled'
  const pendingVisuals = [];        // [{id, sent}] diagrams waiting for a tutor reply, oldest first
  const inflight = {n: 0};          // creates waiting for their POST answer
  let timer = 0, disposed = false, restoring = null, slotTries = 0, slotTimer = 0, backends = null, dialogs = null;
  const pollMs = () => (Number.isFinite(ctx.pollMs) && ctx.pollMs > 0 ? ctx.pollMs : POLL_MS);
  const api = ctx.api;

  const hooks = {
    retry: c => createResource(ctx, c.kind, {topic: c.topic, prompt: c.prompt, styles: c.styles, length: c.length,
                                             scope: c.scope && c.scope !== 'course' ? c.scope : ''}),
    openImage: (c, opener) => openImage(c, opener),
    openDeck: (c, opener) => openDeck(c, opener),
    explainerVideo: c => makeExplainerVideo(c),
    feedback: (c, verdict, comment) => recordFeedback(c, verdict, comment),
    waitNote: c => (notes.get(c.id) === 'filled' ? 'Your request is in the message box. Press Send so your tutor writes it.'
      : notes.get(c.id) === 'asking' ? 'Asking your tutor…' : ''),
  };

  /** Record how this artifact landed, and why, against the artifact's own id.
   *
   *  App-level rather than per-course on purpose: the whole point is to read every judgement together
   *  later and work out what actually taught well, so an agent can improve the scripts, the briefs and
   *  the styles with evidence. A judgment is the learner's own words, so it is sent as written. */
  async function recordFeedback(c, verdict, comment) {
    const target = c.jobId || c.setId || c.id || '';
    if (!CREATE_KINDS.includes(c.kind) || !target) return;
    await ctx.api.post(`${API_BASE}/content/feedback`, {
      course_id: ctx.courseId, kind: c.kind, target_id: target,
      title: String(c.title || c.topic || '').slice(0, 300), verdict, comment,
    });
  }

  function dialog() {
    if (typeof ctx.dialog === 'function') return ctx.dialog;
    // Outside the tutor panel: a quiz dialog's fields must never sit inside #lh-panel-tutor (H1's tests).
    if (!dialogs) dialogs = createDialogs((root.closest && root.closest('.lh-app')) || root);
    return dialogs;
  }

  function append(card) {
    if (card.isConnected && card.dataset.appended === 'true') return;
    card.dataset.appended = 'true';
    if (typeof ctx.appendCard === 'function') ctx.appendCard(card);
  }

  /** Show one server view: update its card, or make and append a new one. */
  function show(view, existing = null) {
    let card = cards.get(view.id) || existing;
    if (card) card.update(view);
    else { card = creationCard(view, hooks); append(card); }
    cards.set(view.id, card);
    if (view.kind === 'diagram' && view.state === 'waiting' && !pendingVisuals.some(p => p.id === view.id)) {
      pendingVisuals.push({id: view.id, sent: notes.get(view.id) === 'asked'});
    }
    return card;
  }

  async function deliver(view, card) {
    const s = ctx.session;
    let sent = false;
    notes.set(view.id, 'asking');
    card.update(view);
    try { if (s && typeof s.canSend === 'function' && s.canSend() && typeof s.send === 'function') sent = (await s.send(view.requestText)) !== false; }
    catch { sent = false; }
    if (!sent && s && typeof s.fill === 'function') s.fill(view.requestText);
    notes.set(view.id, sent ? 'asked' : 'filled');
    const p = pendingVisuals.find(x => x.id === view.id);
    if (p) p.sent = sent;
    if (!disposed) card.update(view);
  }

  async function submitVisual(id, text) {
    const slot = slotOf(ctx);
    const card = cards.get(id);
    if (!slot || !card) return;
    try {
      const view = normalizeCreation(await api.post(createPaths.visual(ctx.courseId, id), {slot, text: text.slice(0, MAX_REPLY)}));
      if (view && !disposed) show(view);
    } catch (err) {
      if (!disposed) card.update({...card.creation, state: 'failed', error: `The diagram could not be handed to Learning Hub. ${friendlyError(err)}`});
    }
  }

  /** Encode this explainer's own frames into a file, then re-read the conversation so the card
   *  is redrawn from the server's own answer. Resolves to `{ok: true}` ONLY when the response
   *  carried a video -- a 400 (the study guide's SVG engine or ffmpeg is missing) or a video-less
   *  200 resolves to `{ok: false, message}` for the card to show, so nothing claims a render the
   *  server did not make. */
  async function makeExplainerVideo(c) {
    const slot = slotOf(ctx);
    if (!slot) return {ok: false, message: 'Open a conversation with your tutor first, then try again.'};
    let answer;
    try { answer = await api.post(createPaths.explainerVideo(ctx.courseId, c.id), {slot}); }
    catch (err) { return {ok: false, message: `The animated version could not be made here. ${friendlyError(err)}`}; }
    if (!answer || !answer.video) return {ok: false, message: 'The animated version was not made. Learning Hub did not send a video back.'};
    try { await refresh(); }
    catch { return {ok: false, message: 'The animated version was made, but this card could not load it just now. Reopen the conversation to see it.'}; }
    return {ok: true};
  }

  function onReply(reply) {
    if (disposed || !pendingVisuals.length) return;
    const t = typeof reply?.text === 'string' ? reply.text : '';
    const idx = VISUAL_FENCE.test(t) ? 0 : pendingVisuals.findIndex(p => p.sent);
    if (idx < 0) return;
    const [p] = pendingVisuals.splice(idx, 1);
    submitVisual(p.id, t);
  }
  const offReply = typeof ctx.onReply === 'function' ? ctx.onReply(onReply) : null;

  function live() {
    for (const card of cards.values()) {
      const c = card.creation;
      if (c && (LIVE.has(c.state) || (c.state === 'waiting' && c.waitingFor !== 'visual'))) return true;
    }
    return false;
  }

  async function refresh() {
    const slot = slotOf(ctx);
    if (!slot) return;
    const data = await api.get(createPaths.list(ctx.courseId, slot));
    if (disposed) return;
    for (const raw of Array.isArray(data?.items) ? data.items : []) {
      const view = normalizeCreation(raw);
      if (view && (cards.has(view.id) || !inflight.n)) show(view);
    }
  }

  function schedule() {
    win.clearTimeout(timer);
    if (disposed || !live()) return;
    timer = win.setTimeout(async () => {
      try { await refresh(); } catch { /* the next tick retries */ }
      schedule();
    }, pollMs());
  }

  /** Re-render this conversation's creations (oldest first); waits for the slot to bind. */
  function restore() {
    if (restoring || disposed) return restoring;
    if (!slotOf(ctx)) {
      if (slotTries++ < 240) slotTimer = win.setTimeout(restore, 500);
      return null;
    }
    restoring = refresh().catch(() => {}).then(() => { schedule(); });
    return restoring;
  }

  async function backendStates() {
    if (backends) return backends;
    try {
      const rows = (await api.get(createPaths.backends()))?.backends;
      backends = new Map((Array.isArray(rows) ? rows : []).filter(r => r && typeof r.backend === 'string').map(r => [r.backend, r.state]));
    } catch { backends = new Map(); }
    return backends;
  }

  function openImage(c, opener) {
    const img = h('img', {attrs: {src: `${API_BASE}/content/jobs/${encodeURIComponent(c.jobId)}/files/image`, alt: c.alt || `Picture about ${c.topic}`}});
    const handle = dialog()({title: `Picture: ${c.topic}`, description: c.caption || '', className: 'lh-mc-zoom',
      body: h('div', {class: 'lh-mc-zoom', dataset: {part: 'zoom-view'}}, img), actions: [{label: 'Close', value: null, primary: true}]});
    if (opener && handle?.done) handle.done.then(() => { if (opener.isConnected) opener.focus({preventScroll: true}); });
    return handle;
  }

  function practiceCtx() {
    const paths = {...(api && api.paths ? api.paths : {}), cardReview: createPaths.cardReview, practice: createPaths.practice};
    return {
      api: {paths, get: p => api.get(p), post: (p, b) => api.post(p, b)},
      dialog: dialog(),
      toast: typeof ctx.toast === 'function' ? ctx.toast : () => {},
      navigate: () => {},
      render: async text => {
        const out = await api.post(createPaths.render(), {text: String(text || '')});
        return out && typeof out.html === 'string' ? sanitize(out.html, root.ownerDocument || document) : null;
      },
    };
  }

  async function openDeck(c, opener) {
    const card = cards.get(c.id);
    try {
      const sets = normalizeSets(await api.get(createPaths.practice(ctx.courseId))).sets;
      const set = sets.find(s => s.id === c.setId);
      if (!set) { if (card) card.update({...c, missing: true}); return null; }
      ensureC2Styles(root);
      const run = c.kind === 'flashcards' ? openFlashcards : openQuiz;
      const words = c.scope === 'course' ? 'the whole course' : (ctx.sectionTitle || c.topic);
      const handle = run(practiceCtx(), set, {scopeWords: words});
      if (opener && handle?.done) handle.done.then(() => { if (opener.isConnected) opener.focus({preventScroll: true}); });
      return handle;
    } catch (err) {
      if (card) card.update({...c, state: 'failed', error: `The deck could not open. ${friendlyError(err)}`});
      return null;
    }
  }

  function dispose() {
    disposed = true;
    win.clearTimeout(timer);
    win.clearTimeout(slotTimer);
    if (typeof offReply === 'function') offReply();
  }

  return {cards, notes, hooks, inflight, show, deliver, schedule, restore, refresh, backendStates, append, dispose, disposed: () => disposed};
}

/* ------------------------------------------------------------------ the contract */

/** Create one resource for this conversation; resolves to its card (already appended). */
export async function createResource(ctx, kind, {topic = '', prompt = '', styles = [], length = '', deckSize = '',
                                                diagramKind = '', scope = ''} = {}) {
  if (!ctx) throw new TypeError('createResource needs the tutor ctx');
  ensureCardStyles(ctx.root || ctx.composerSlot || document.body);
  const ctl = controller(ctx);
  const subject = clip(topic, MAX_TOPIC) || clip(ctx.sectionTitle, MAX_TOPIC) || 'this topic';
  const focus = clip(prompt, MAX_PROMPT);
  const card = creationCard(localView(kind, subject, focus, 'queued', '', scope), ctl.hooks);
  ctl.append(card);
  const fail = why => { card.update(localView(kind, subject, focus, 'failed', why, scope)); return card; };
  if (!CREATE_KINDS.includes(kind)) return fail('That cannot be created here.');
  const slot = slotOf(ctx);
  if (!slot || !COURSE_ID.test(String(ctx.courseId || ''))) return fail('Open a conversation with your tutor first, then try again.');
  const body = {slot, kind, topic: subject};
  if (focus) body.prompt = focus;
  // The remembered choices travel with the request, so the brief the tutor is given carries the
  // same length and methods the learner chose in the studio -- and the record keeps them.
  if (STYLE_KINDS.has(kind) && Array.isArray(styles) && styles.length) body.styles = styles.slice(0, 3);
  if (LENGTH_KINDS.has(kind) && length) body.length = length;
  // Two presets the backend already honours, sent only for the kind that can carry them and only
  // when something was picked -- nothing chosen sends nothing, so the request is byte for byte the
  // one this card always sent (the tests compare it).
  if ((kind === 'flashcards' || kind === 'quiz') && deckSize) body.deck_size = deckSize;
  if (kind === 'diagram' && diagramKind) body.diagram_kind = diagramKind;
  // Which part of the course it should come from. The whole course sends nothing: an absent
  // scope IS the whole course, so that request stays byte for byte the one this card always sent.
  if (scope && scope !== 'course' && SCOPE_OK.test(scope)) body.scope = scope;
  if (typeof ctx.sectionId === 'string' && SECTION_ID.test(ctx.sectionId)) body.section_id = ctx.sectionId;
  let view;
  ctl.inflight.n += 1;
  try { view = normalizeCreation(await ctx.api.post(createPaths.create(ctx.courseId), body)); }
  catch (err) { return fail(`It could not start. ${friendlyError(err)}`); }
  finally { ctl.inflight.n -= 1; }
  if (!view) return fail('Learning Hub gave an answer this card cannot read.');
  if (ctl.disposed()) return card;
  ctl.show(view, card);
  if (view.state === 'waiting' && view.requestText) await ctl.deliver(view, card);
  ctl.schedule();
  return card;
}

const MENU_CSS = `
.lh-app .lh-create { position: relative; display: inline-flex; }
.lh-app .lh-create-pop { position: absolute; bottom: calc(100% + 8px); left: 0; z-index: 30; width: min(360px, 86vw);
  background: var(--lh-card); color: var(--lh-text); border: 1px solid var(--lh-border); border-radius: var(--lh-r-md);
  box-shadow: var(--lh-shadow); padding: 12px; display: grid; gap: 8px; max-height: min(70vh, 540px); overflow-y: auto; overscroll-behavior: contain; }
.lh-app .lh-create-pop[hidden] { display: none; }
.lh-app .lh-create-pop h3 { margin: 0; font-size: .95rem; }
.lh-app .lh-create-about { font-size: .86rem; color: var(--lh-muted); margin: 0; overflow-wrap: anywhere; }
.lh-app .lh-create-pop label { font-size: .84rem; font-weight: 600; }
.lh-app .lh-create-pop input { width: 100%; padding: 6px 8px; border: 1px solid var(--lh-border); border-radius: var(--lh-r);
  background: var(--lh-bg); color: var(--lh-text); }
.lh-app .lh-create-menu { display: grid; gap: 2px; margin: 0; padding: 0; }
.lh-app .lh-create-item { display: grid; grid-template-columns: 1fr auto; gap: 0 8px; text-align: left; width: 100%;
  padding: 7px 9px; border: 0; border-radius: var(--lh-r); background: transparent; color: var(--lh-text); }
.lh-app .lh-create-item:hover, .lh-app .lh-create-item:focus-visible { background: var(--lh-hover); }
.lh-app .lh-create-item:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: -2px; }
.lh-app .lh-create-item .what { grid-column: 1 / -1; font-size: .8rem; color: var(--lh-muted); }
.lh-app .lh-create-item .tag { font-size: .74rem; color: var(--lh-warning); align-self: center; }
.lh-app .lh-create-presets { display: grid; gap: 6px; margin-top: 2px; padding-top: 8px; border-top: 1px solid var(--lh-border); }
.lh-app .lh-create-presets[hidden] { display: none; }
.lh-app .lh-preset-row { display: none; gap: 4px; }
/* Which preset row belongs to the kind under the pointer is decided in CSS from one attribute on the
   dialog, so a late settings answer can never un-hide a row a later move already dismissed. */
.lh-app .lh-create-pop[data-kind="flashcards"] [data-row="deckRow"],
.lh-app .lh-create-pop[data-kind="quiz"] [data-row="deckRow"],
.lh-app .lh-create-pop[data-kind="diagram"] [data-row="diagramRow"] { display: grid; }
.lh-app .lh-preset-row > .lh-small { font-size: .78rem; font-weight: 600; color: var(--lh-muted); }
.lh-app .lh-preset-picks { display: flex; flex-wrap: wrap; gap: 4px; }
.lh-app .lh-preset-pick { font-size: .8rem; padding: 3px 9px; border: 1px solid var(--lh-border); border-radius: 999px;
  background: var(--lh-bg); color: var(--lh-text); cursor: pointer; }
.lh-app .lh-preset-pick:hover, .lh-app .lh-preset-pick:focus-visible { background: var(--lh-hover); }
.lh-app .lh-preset-pick:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: 1px; }
.lh-app .lh-preset-pick[aria-pressed="true"] { background: var(--lh-tone-accent-bg, var(--lh-hover)); border-color: var(--lh-focus); font-weight: 600; }
/* Which part of the course: the same chips and the same pressed look as the presets above it,
   with a section's chip indented under its unit so the tree reads as the guide lists it. */
.lh-app .lh-create-scope { gap: 4px; }
.lh-app .lh-create-scope p { margin: 0; }
.lh-app .lh-create-scope .lh-scope-section { margin-left: 16px; }
.lh-app .lh-create-scope .lh-scope-section::before { content: "· "; color: var(--lh-muted); }
`;
const MENU_STYLED = new WeakSet();
function ensureMenuStyles(root) {
  const doc = root.ownerDocument || document;
  if (MENU_STYLED.has(doc)) return;
  MENU_STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(MENU_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhH2Menu: 'learning-hub'}, text: MENU_CSS}));
  }
}

/** The Create button and its menu in ctx.composerSlot; re-renders this conversation's creations. */
export function mountCreate(ctx) {
  if (!ctx || !ctx.composerSlot) return {destroy() {}};
  const slotEl = ctx.composerSlot;
  const doc = slotEl.ownerDocument || document;
  ensureCardStyles(ctx.root || slotEl);
  ensureMenuStyles(ctx.root || slotEl);
  const ctl = controller(ctx);
  const ids = {pop: uid('lh-create-pop'), head: uid('lh-create-h'), about: uid('lh-create-about'), input: uid('lh-create-in'), menu: uid('lh-create-menu')};
  const trigger = button('Create', {icon: 'sparkle', attrs: {'aria-haspopup': 'dialog', 'aria-expanded': 'false', 'aria-controls': ids.pop}});
  trigger.dataset.part = 'create';
  const input = h('input', {id: ids.input, type: 'text', maxLength: MAX_PROMPT, autocomplete: 'off',
    attrs: {placeholder: 'For example: just the definition', 'aria-describedby': ids.about}, dataset: {part: 'create-prompt'}});
  const about = h('p', {id: ids.about, class: 'lh-create-about', dataset: {part: 'create-about'}});
  const items = CREATE_KINDS.map((kind, i) => {
    const tag = h('span', {class: 'tag', dataset: {part: 'tag'}});
    const b = h('button', {type: 'button', class: 'lh-create-item', attrs: {role: 'menuitem', tabindex: i === 0 ? '0' : '-1'}, dataset: {kind}},
      h('span', {class: 'name', text: KIND_WORDS[kind].label}), tag, h('span', {class: 'what', text: KIND_WORDS[kind].what}));
    b.addEventListener('click', () => choose(kind));
    b.addEventListener('focus', () => applyKind(kind));
    return b;
  });
  const menu = h('div', {id: ids.menu, class: 'lh-create-menu', attrs: {role: 'menu', 'aria-label': 'What to create'}}, items);
  // The two optional presets that the backend already honours but no view offered: how big a deck
  // is and what shape a diagram is. A row shows only when its kind is the one about to be created,
  // so the menu carries no choice a kind cannot use; nothing picked sends nothing (see choose()).
  const presets = h('div', {class: 'lh-create-presets', dataset: {part: 'create-presets'}});
  const deckRow = makePresetRow('How many', 'deckRow', 'deck_size', 'lh-deck');
  const diagramRow = makePresetRow('Shape', 'diagramRow', 'diagram_kind', 'lh-diagram');
  presets.append(deckRow.root, diagramRow.root);

  // ---- which part of the course it comes from ----------------------------------------
  // "Everything for Unit 1" is a real thing to look for later, so a creation has to say where it
  // came from -- and the only outline that exists is the guide's own (GET .../content/scope: the
  // same u1 / s-1-1 ids the practice scopes use, never a second vocabulary). The whole course is
  // always offered, and it is the default unless the open section is one the guide actually lists.
  // A route that cannot answer leaves the whole course alone and says why in one short line.
  const part = {state: 'loading', units: [], detail: '', picked: '', touched: false, asked: false};
  const partPicks = h('div', {class: 'lh-preset-picks', attrs: {role: 'group', 'aria-label': 'Which part of the course'},
    dataset: {part: 'create-scope-picks'}});
  const partNote = h('p', {class: 'lh-small', dataset: {part: 'create-scope-note'}});
  const partChosen = h('p', {class: 'lh-small', dataset: {part: 'create-scope-chosen'}});
  const partRow = h('div', {class: 'lh-create-presets lh-create-scope', dataset: {part: 'create-scope'}},
    h('span', {class: 'lh-small', text: 'Which part of the course is this from?'}), partPicks, partNote, partChosen);

  // ---- who writes it ---------------------------------------------------------
  // The tutor bar has always been able to switch the model, but this menu could not, so a learner
  // asking for a script had no way to say *who writes it* without leaving the menu they were in --
  // and the script is the thing the audio and the slides are made from. This reads the session's OWN
  // model state (loadModels / setModel / subscribe) instead of keeping a second list, so there is one
  // switch and one truth; the composer's picker moves with it, because it is the same switch.
  // The composer's own listbox, not a native <select>: the tutor panel is required to carry no select
  // at all (tests/ui/test_h1_composer.py), and this picker already has the gate the job needs when
  // KiroCrew is busy or the model list cannot be read.
  const modelMenu = createModelMenu({kicker: 'Model', part: 'create-model',
    label: 'The model that writes the script',
    onOpen: () => { if (ctx.session && typeof ctx.session.loadModels === 'function') ctx.session.loadModels(); },
    onPick: id => ctx.session.setModel(id || null).then(() => renderModel())});
  const modelRow = h('div', {hidden: true, dataset: {part: 'create-model-row'}},
    h('span', {class: 'lh-small', text: 'Model'}), modelMenu.el);
  const pop = h('div', {id: ids.pop, class: 'lh-create-pop', hidden: true, attrs: {role: 'dialog', 'aria-labelledby': ids.head}, dataset: {part: 'create-menu'}},
    h('h3', {id: ids.head, text: 'Create something to study with'}), about,
    h('label', {attrs: {for: ids.input}, text: 'Narrow it down (optional)'}), input, modelRow, menu, partRow, presets);
  const wrap = h('div', {class: 'lh-create'}, trigger, pop);
  slotEl.appendChild(wrap);

  // The subject is the ONE thing the learner names before anything is made, so it must never fall
  // back to the literal "this topic" while the menu is telling them a real section. The open
  // section still wins (that is the section they are reading); when the tutor has no open section
  // -- the course-level tab -- the picker's own choice is the only name there is, and it is the one
  // the menu already showed beside "This will come from:".
  const subject = () => clip(ctx.sectionTitle, MAX_TOPIC) || clip(partName(part.picked), MAX_TOPIC) || 'this topic';

  // ---- the optional presets -------------------------------------------------
  const PRESET_KINDS = {deckRow: ['flashcards', 'quiz'], diagramRow: ['diagram']};
  const presetPicked = {deckRow: '', diagramRow: ''};
  let presetKind = '';

  function makePresetRow(label, key, field, partName) {
    const picked = h('div', {class: 'lh-preset-picks', dataset: {part: partName}});
    const root = h('div', {class: 'lh-preset-row', dataset: {row: key}},
      h('span', {class: 'lh-small', text: label}), picked);
    return {root, picked, field};
  }

  function pickChip(label, value, blurb) {
    const chip = button(label, {title: blurb || '', attrs: {'aria-pressed': 'false'}});
    chip.classList.add('lh-preset-pick');
    chip.dataset.value = value || '';
    return chip;
  }

  function rowOf(key) { return key === 'deckRow' ? deckRow : diagramRow; }

  function renderPresets() {
    const t = choiceCache || {};
    const decks = Object.entries((t.tables && t.tables.deck_sizes) || {});
    const shapes = Object.entries((t.tables && t.tables.diagram_kinds) || {});
    deckRow.picked.replaceChildren(
      ...[['', 'Let the tutor decide'], ...decks.map(([k, r]) => [k, r.label, r.blurb])].map(([value, label, blurb]) => {
        const c = pickChip(label, value, blurb); c.addEventListener('click', () => setPreset('deckRow', value)); return c;
      }));
    diagramRow.picked.replaceChildren(
      ...[['', 'Let the tutor decide'], ...shapes.map(([k, r]) => [k, r.label, r.blurb])].map(([value, label, blurb]) => {
        const c = pickChip(label, value, blurb); c.addEventListener('click', () => setPreset('diagramRow', value)); return c;
      }));
    presets.hidden = !decks.length && !shapes.length;   // the border only when there is a row to show
    syncPicked();
    // The tables can arrive after the learner has pointed at a kind; show the row for whatever kind
    // is pointed at NOW, never a stale one captured when the load started.
    applyKind(presetKind);
  }

  function setPreset(key, value) {
    presetPicked[key] = value === presetPicked[key] ? '' : value;
    syncPicked();
    const chips = rowOf(key).picked.querySelectorAll('.lh-preset-pick');
    for (const c of chips) if (c.dataset.value === presetPicked[key]) { c.focus(); break; }
  }

  function syncPicked() {
    for (const key of Object.keys(PRESET_KINDS)) {
      for (const c of rowOf(key).picked.querySelectorAll('.lh-preset-pick'))
        c.setAttribute('aria-pressed', c.dataset.value === presetPicked[key] ? 'true' : 'false');
    }
  }

  function applyKind(kind) {
    presetKind = typeof kind === 'string' ? kind : presetKind;
    // One attribute; the stylesheet picks the row that belongs to this kind. No per-row hidden flag
    // to fall out of step with it.
    if (typeof kind === 'string') pop.dataset.kind = kind;
  }

  async function loadPresets() {
    const t = await rememberedChoices(ctx.api);
    // The kind is read by the render, never captured here: by the time an answer arrives the learner
    // may have pointed at another kind, and re-applying an old one would hide the row they now want.
    // The chosen values go in first so the render's own syncPicked() marks the saved chip as chosen.
    presetPicked.deckRow = t.deckSize || '';
    presetPicked.diagramRow = t.diagramKind || '';
    renderPresets();
  }

  // ---- which part of the course (its own row, its own fetch) ------------------------------

  /** The scope the card would send: a value in the one vocabulary, and nothing for the whole
   *  course (an absent scope IS the whole course, so that request is unchanged). */
  function chosenScope() {
    return SCOPE_OK.test(part.picked) && part.picked !== 'course' ? part.picked : '';
  }

  /** One part of the course in the learner's own words, for the line they read before sending. */
  function partWords(value) {
    if (!value || value === 'course') return 'the whole course';
    for (const unit of part.units) {
      if (`unit:${unit.id}` === value) return `the unit ${unit.label}`;
      for (const section of unit.sections) if (`section:${section.id}` === value) return `the section ${section.label}`;
    }
    return 'the whole course';
  }

  /** The guide's own label for one part, or '' for the whole course or an unknown value. `partWords`
   *  phrases this for a sentence ("the section 1.2 ..."); the brief needs the bare label, because it
   *  is quoted inside `about "..."`. Only a value the guide really lists can name a part, so the
   *  picker can never put a fabricated name into the brief. */
  function partName(value) {
    if (!value || value === 'course') return '';
    for (const unit of part.units) {
      if (`unit:${unit.id}` === value) return unit.label;
      for (const section of unit.sections) if (`section:${section.id}` === value) return section.label;
    }
    return '';
  }

  /** The part the open section suggests, when the guide really lists it; the whole course otherwise. */
  function suggestedScope() {
    const id = typeof ctx.sectionId === 'string' ? ctx.sectionId : '';
    if (!id) return '';
    for (const unit of part.units) {
      if (unit.sections.some(s => s.id === id)) return `section:${id}`;
      if (unit.id === id) return `unit:${id}`;
    }
    return '';
  }

  function partChip(value, label, kind) {
    const chip = button(label, {attrs: {'aria-pressed': part.picked === value ? 'true' : 'false'}});
    chip.classList.add('lh-preset-pick');
    if (kind === 'section') chip.classList.add('lh-scope-section');
    chip.dataset.value = value;
    chip.dataset.part = 'create-scope-choice';
    chip.addEventListener('click', () => { part.picked = value; part.touched = true; renderParts(); chip.focus(); });
    return chip;
  }

  function renderParts() {
    const chips = [partChip('', 'The whole course', 'course')];
    for (const unit of part.units) {
      chips.push(partChip(`unit:${unit.id}`, `Unit: ${unit.label}`, 'unit'));
      for (const section of unit.sections) chips.push(partChip(`section:${section.id}`, section.label, 'section'));
    }
    partPicks.replaceChildren(...chips);
    // Say why when the real outline could not be read: the learner is being asked to choose, and
    // they are owed the reason there is only one thing on offer.
    partNote.textContent = part.state === 'unavailable' ? (part.detail || 'The course outline is not available.') : '';
    partNote.hidden = !partNote.textContent;
    partChosen.textContent = `This will come from: ${partWords(part.picked)}.`;
  }

  async function loadParts() {
    let answer = null;
    try { answer = await ctx.api.get(createPaths.scope(ctx.courseId)); } catch { answer = null; }
    if (answer && answer.state === 'ready') {
      part.state = 'ready';
      part.units = normalizeParts(answer);
      if (!part.touched) part.picked = suggestedScope();
    } else {
      part.state = 'unavailable';
      part.detail = answer && typeof answer.detail === 'string' ? answer.detail : '';
      if (!part.touched) part.picked = '';
    }
    if (!ctl.disposed()) renderParts();
  }

  /** The live session's own model state, or null when this copy has no session to ask. */
  function sessionState() {
    const s = ctx.session;
    if (!s || typeof s.state !== 'function') return null;
    try { return s.state(); } catch { return null; }
  }

  /** Fill the Model row from the session -- never from a list of our own. Hidden entirely when the
   *  session cannot report a model, which is the same honesty the tutor bar's picker uses. */
  function renderModel() {
    const s = sessionState();
    // The row needs the whole model part of the session: the state to draw AND the switch to work.
    // It shipped reading the state alone, so on the running app the row showed the current model and
    // its switch did nothing -- tutor.mjs handed the card a session without `setModel`/`loadModels`,
    // and a control that looks live and does nothing is worse than no control. tutor.mjs now passes
    // them; this guard is the second half of the fix, so a session that cannot switch hides the row
    // instead of offering a dead one.
    const canSwitch = !!ctx.session && typeof ctx.session.setModel === 'function'
      && typeof ctx.session.loadModels === 'function';
    if (!canSwitch || !s || !s.model || !Array.isArray(s.models)) { modelRow.hidden = true; return; }
    modelRow.hidden = false;
    const def = s.models.find(m => m.id === s.defaultModel) || {};
    const items = [{id: '', short: 'Course default',
                    label: `Course default (${def.label || s.defaultModel || 'the course’s own'})`}]
      .concat(s.models.filter(m => m.id !== s.defaultModel)
        .map(m => ({id: m.id, label: m.label || m.id, note: m.note || ''})));
    const value = s.model === s.defaultModel ? '' : s.model;
    if (value && !items.some(m => m.id === value)) items.push({id: value, label: value});
    const busy = typeof ctx.session.busy === 'function' ? !!ctx.session.busy() : false;
    modelMenu.update({items, value, state: s.modelsState,
      disabled: !!s.modelBusy || busy,
      reason: busy ? 'Wait for the tutor to finish, then change it.' : '',
      note: s.modelBusy ? 'Switching…'
        : s.modelsState === 'loading' ? 'Loading the models KiroCrew offers…'
          : s.modelsState === 'error' ? 'The model list could not be loaded.' : ''});
  }

  function focusItem(i) {
    const n = items.length, j = ((i % n) + n) % n;
    items.forEach((b, k) => b.setAttribute('tabindex', k === j ? '0' : '-1'));
    items[j].focus();
  }
  function isOpen() { return !pop.hidden; }
  function open(at = 0) {
    about.textContent = `About: ${subject()}`;
    pop.hidden = false;
    trigger.setAttribute('aria-expanded', 'true');
    applyKind(items[at] ? items[at].dataset.kind : '');
    loadPresets();
    renderParts();
    if (!part.asked) { part.asked = true; loadParts(); }
    if (ctx.session && typeof ctx.session.loadModels === 'function') ctx.session.loadModels();
    renderModel();
    focusItem(at);
    ctl.backendStates().then(states => {
      for (const b of items) {
        const backend = BACKEND_OF[b.dataset.kind];
        const state = backend ? states.get(backend) : null;
        b.querySelector('.tag').textContent = state && state !== 'ready' ? 'Not on this computer' : '';
      }
    });
  }
  function close({focus = true} = {}) {
    if (!isOpen()) return;
    pop.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    if (focus) trigger.focus();
  }
  async function choose(kind) {
    const focusText = input.value;
    input.value = '';
    close();
    const picked = STYLE_KINDS.has(kind) || LENGTH_KINDS.has(kind)
      ? await rememberedChoices(ctx.api) : {styles: [], length: ''};
    createResource(ctx, kind, {topic: subject(), prompt: focusText, styles: picked.styles, length: picked.length,
                               deckSize: presetPicked.deckRow, diagramKind: presetPicked.diagramRow,
                               scope: chosenScope()});
  }

  trigger.addEventListener('click', () => (isOpen() ? close() : open(0)));
  trigger.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); open(e.key === 'ArrowUp' ? items.length - 1 : 0); }
  });
  menu.addEventListener('keydown', e => {
    const i = items.indexOf(doc.activeElement);
    if (i < 0) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); focusItem(i + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); focusItem(i - 1); }
    else if (e.key === 'Home') { e.preventDefault(); focusItem(0); }
    else if (e.key === 'End') { e.preventDefault(); focusItem(items.length - 1); }
  });
  input.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown') { e.preventDefault(); focusItem(Math.max(0, items.findIndex(b => b.getAttribute('tabindex') === '0'))); }
    else if (e.key === 'Enter') { e.preventDefault(); focusItem(0); }
  });
  pop.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } });
  pop.addEventListener('focusout', e => { if (isOpen() && e.relatedTarget && !wrap.contains(e.relatedTarget)) close({focus: false}); });
  const outside = e => { if (isOpen() && !wrap.contains(e.target)) close({focus: false}); };
  doc.addEventListener('pointerdown', outside, true);

  ctl.restore();
  // The session is the one source of truth for the model: whatever switches it (this row, the
  // composer's picker, another tab's turn finishing) the row redraws from the same state.
  const offSession = ctx.session && typeof ctx.session.subscribe === 'function'
    ? ctx.session.subscribe(() => { if (isOpen()) renderModel(); }) : null;
  return {
    destroy() {
      if (typeof offSession === 'function') offSession();
      doc.removeEventListener('pointerdown', outside, true);
      wrap.remove();
      ctl.dispose();
      CONTROLLERS.delete(ctx);
    },
  };
}
