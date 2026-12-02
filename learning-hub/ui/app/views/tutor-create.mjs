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
import {API_BASE, friendlyError, paths} from '../api.mjs';
import {isAntigravityTutorModel, isLocalTutorModel, serverReason} from '../chat.mjs';
import {CREATE_KINDS, KIND_WORDS, creationCard, normalizeCreation, ensureCardStyles} from '../media-cards.mjs';
import {sanitize} from '../render-client.mjs';
import {ensureC2Styles, normalizeSets, openQuiz, isScope} from '../quiz.mjs';
import {openFlashcards} from '../flashcards.mjs';
import {createModelMenu} from '../composer.mjs';
import {tutorHint} from './tutor-hints.mjs';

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
const SCOPE_OK = {test: isScope};
const VISUAL_FENCE = /^ {0,3}(`{3,}|~{3,})[ \t]*(?:lh-)?visual[ \t]*$/im;
const MAX_REPLY = 60000;
const BACKEND_OF = Object.freeze({image: 'image', narration: 'narration', podcast: 'podcast', video: 'narrated-slides'});
const LIVE = new Set(['queued', 'running']);
const RESOURCE_TOOL_KINDS = new Set(['diagram', 'narration', 'podcast', 'video']);

function seg(value, re, what) {
  if (typeof value !== 'string' || !re.test(value)) throw new Error(`Invalid ${what}`);
  return encodeURIComponent(value);
}
function localModel(session) {
  const s = session?.state?.();
  return isLocalTutorModel(s?.model) || Object.hasOwn(s?.localAliases || {}, s?.model);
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
                                             deckSize: c.deckSize, scope: c.scope && c.scope !== 'course' ? c.scope : ''}),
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
                                                diagramKind = '', scope = '', sectionId = ctx?.sectionId} = {}, attempt = {}) {
  if (!ctx) throw new TypeError('createResource needs the tutor ctx');
  ensureCardStyles(ctx.root || ctx.composerSlot || document.body);
  const ctl = controller(ctx);
  const subject = clip(topic, MAX_TOPIC) || clip(ctx.sectionTitle, MAX_TOPIC) || 'this topic';
  const focus = clip(prompt, MAX_PROMPT);
  if (!attempt.card) {
    attempt.card = creationCard(localView(kind, subject, focus, 'queued', '', scope), {
      ...ctl.hooks, retry: value => attempt.replay ? attempt.replay() : ctl.hooks.retry(value),
    });
    ctl.append(attempt.card);
  }
  const card = attempt.card;
  attempt.replay = null;
  card.update(localView(kind, subject, focus, 'queued', '', scope));
  const fail = why => { card.update(localView(kind, subject, focus, 'failed', why, scope)); return card; };
  if (!CREATE_KINDS.includes(kind)) return fail('That cannot be created here.');
  const slot = slotOf(ctx);
  if (!slot || !COURSE_ID.test(String(ctx.courseId || ''))) return fail('Open a conversation with your tutor first, then try again.');
  const local = localModel(ctx.session);
  const localDeck = !!attempt.requestId || (local && ['flashcards', 'quiz'].includes(kind));
  if ((local || isAntigravityTutorModel(ctx.session?.state?.()?.model)) && RESOURCE_TOOL_KINDS.has(kind)) {
    return fail('Choose a Tutor model with resource tools for this format.');
  }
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
  if (scope && SCOPE_OK.test(scope)) body.scope = scope;
  if (typeof sectionId === 'string' && SECTION_ID.test(sectionId)) body.section_id = sectionId;
  if (localDeck) {
    if (!attempt.requestId) {
      const bytes = (ctx.win || globalThis).crypto.getRandomValues(new Uint8Array(12));
      attempt.requestId = Array.from(bytes, value => value.toString(16).padStart(2, '0')).join('');
    }
    body.request_id = attempt.requestId;
  }
  let view;
  ctl.inflight.n += 1;
  try {
    const url = localDeck ? paths.tutorCreateDeck(ctx.courseId) : createPaths.create(ctx.courseId);
    view = normalizeCreation(await ctx.api.post(url, body));
  } catch (err) {
    if (localDeck && ['timeout', 'offline'].includes(err?.kind)) {
      attempt.replay = () => createResource(ctx, kind, {topic, prompt, styles, length, deckSize, diagramKind, scope, sectionId}, attempt);
    }
    return fail(`It could not start. ${serverReason(err) || friendlyError(err)}`);
  }
  finally { ctl.inflight.n -= 1; }
  if (!view) return fail('Learning Hub gave an answer this card cannot read.');
  if (ctl.disposed()) return card;
  ctl.show(view, card);
  if (view.state === 'waiting' && view.requestText) await ctl.deliver(view, card);
  ctl.schedule();
  return card;
}

/** Creation choices stay local until the learner submits the dialog. */
export function mountCreate(ctx) {
  if (!ctx?.composerSlot) return {destroy() {}};
  const root = ctx.root || ctx.composerSlot;
  ensureCardStyles(root);
  const ctl = controller(ctx);
  const dialog = ctx.dialog || createDialogs(root.closest('.lh-app') || root);
  let openDialog = null;
  const trigger = button('Create', {icon: 'sparkle', attrs: {'aria-haspopup': 'dialog'},
    title: 'Make a quiz, flashcards, diagram, audio or other study material', onClick: open});
  trigger.dataset.part = 'create';
  tutorHint(trigger);
  ctx.composerSlot.append(trigger);
  ctl.restore();

  function open() {
    if (openDialog || ctl.disposed()) return;
    const option = (value, text) => h('option', {value, text});
    const field = (label, control) => h('label', {class: 'lh-create-field'}, h('span', {text: label}), control);
    const format = h('select', {dataset: {part: 'create-format'}}, CREATE_KINDS.map(kind => option(kind, KIND_WORDS[kind].label)));
    format.value = 'flashcards';
    const unitSelect = h('select', {dataset: {part: 'create-unit'}, disabled: true}, option('', 'Whole course'));
    const sectionSelect = h('select', {dataset: {part: 'create-section'}});
    const sectionRow = field('Section', sectionSelect);
    sectionRow.hidden = true;
    const scopeNote = h('p', {class: 'lh-small', attrs: {role: 'status'}, dataset: {part: 'create-scope-note'}});
    const description = h('p', {class: 'lh-small', dataset: {part: 'create-format-description'}});
    const input = h('input', {type: 'text', maxLength: MAX_PROMPT, autocomplete: 'off',
      placeholder: 'For example, focus on the common mistakes', dataset: {part: 'create-prompt'}});
    const submit = h('button', {type: 'submit', class: 'lh-btn primary', text: 'Create study material',
      dataset: {part: 'create-submit'}, disabled: true});
    const preset = h('select', {dataset: {part: 'create-preset'}});
    const presetLabel = h('span');
    const presetRow = h('label', {class: 'lh-create-field', hidden: true}, presetLabel, preset);
    const model = createModelMenu({kicker: 'Model', part: 'create-model', label: 'Tutor model for this conversation',
      onOpen: () => ctx.session?.loadModels?.(), onPick: id => ctx.session?.setModel?.(id || null)});
    const form = h('form', {class: 'lh-create-form', dataset: {part: 'create-menu'}},
      field('Format', format), description,
      field('Course scope', unitSelect), sectionRow, scopeNote,
      field('What should it focus on? (optional)', input),
      presetRow, h('details', {class: 'lh-create-model-settings', dataset: {part: 'create-model-row'}}, h('summary', {text: 'Tutor model'}), model.el),
      h('div', {class: 'lh-dlg-actions'}, button('Cancel', {onClick: () => handle.close()}), submit));
    const handle = dialog({title: 'Create study material', body: () => form, actions: [],
      className: 'lh-create-dialog', initialFocus: '[data-part="create-format"]'});
    openDialog = handle;
    let units = [], loaded = false, active = true, selectedPreset = '', currentPresetKind = '', outlineDetail = '';
    let options = {};
    let states = new Map();
    const currentModel = ctx.session?.state?.();
    const modelSettings = model.el.closest('details');
    modelSettings.hidden = !currentModel?.model || typeof ctx.session?.setModel !== 'function';

    function updateModel() {
      const s = ctx.session?.state?.();
      if (modelSettings.hidden || !s) return;
      const alias = s.localAliases?.[s.defaultModel];
      const defaultRow = (s.models || []).find(item => item.id === (alias || s.defaultModel));
      const available = (s.models || []).filter(item => item.id !== s.defaultModel && item.id !== alias);
      if (s.model !== s.defaultModel && !available.some(item => item.id === s.model)) available.push({id: s.model, label: s.model});
      const defaultLabel = defaultRow?.label || s.defaultModel;
      const missing = !!alias && (!defaultRow || defaultRow.disabled);
      model.update({items: [{id: '', label: `Course default (${defaultLabel})${missing ? ' · Unavailable' : ''}`,
        short: 'Course default', disabled: missing}, ...available], value: s.model === s.defaultModel ? '' : s.model,
        disabled: !!ctx.session.busy?.(), reason: 'The model can be changed after the current reply.'});
    }

    function chooseUnit(sectionId = '') {
      const unit = units.find(item => item.id === unitSelect.value);
      sectionRow.hidden = !unit;
      sectionSelect.replaceChildren(option('', 'Whole unit'), ...(unit?.sections || []).map(s => option(s.id, s.label)));
      sectionSelect.value = unit?.sections.some(item => item.id === sectionId) ? sectionId : '';
      sync();
    }

    function sync() {
      const kind = format.value;
      const backend = BACKEND_OF[kind];
      const unavailable = backend && states.has(backend) && states.get(backend) !== 'ready';
      const needsSection = kind === 'explainer' && !sectionSelect.value;
      const deck = kind === 'flashcards' || kind === 'quiz';
      const local = localModel(ctx.session);
      const needsTools = (local || isAntigravityTutorModel(ctx.session?.state?.()?.model)) && RESOURCE_TOOL_KINDS.has(kind);
      description.textContent = needsTools ? 'Choose a Tutor model with resource tools for this format.'
        : local && deck ? 'Uses the Study guide. The selected local model can write practice for your focus.'
          : KIND_WORDS[kind].what + (unavailable ? ' This renderer is unavailable on this computer.' : '');
      submit.disabled = !loaded || needsSection || needsTools;
      submit.title = needsSection ? 'Choose a section for the worked example.' : '';
      if (needsSection && loaded) scopeNote.textContent = 'Choose a section for its worked example.';
      else scopeNote.textContent = loaded && !units.length ? (outlineDetail || 'The guide outline is unavailable. Whole course is available.') : '';
      const presetKind = deck ? 'deck' : kind === 'diagram' ? 'diagram' : '';
      const rows = options.tables?.[deck ? 'deck_sizes' : 'diagram_kinds'] || {};
      if (presetKind !== currentPresetKind || preset.options.length !== Object.keys(rows).length + 1) {
        currentPresetKind = presetKind;
        preset.replaceChildren(option('', 'Default'), ...Object.entries(rows).map(([key, row]) => option(key, row.label)));
        selectedPreset = deck ? options.deckSize : options.diagramKind;
        preset.value = selectedPreset || '';
      }
      presetLabel.textContent = deck ? 'Number of questions or cards' : 'Diagram style';
      presetRow.hidden = !presetKind || !Object.keys(rows).length;
    }

    unitSelect.addEventListener('change', () => chooseUnit());
    sectionSelect.addEventListener('change', sync);
    format.addEventListener('change', sync);
    preset.addEventListener('change', () => { selectedPreset = preset.value; });
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (submit.disabled || !active || ctl.disposed()) return;
      const unit = units.find(item => item.id === unitSelect.value);
      const section = unit?.sections.find(item => item.id === sectionSelect.value);
      const kind = format.value;
      const scope = section ? 'section:' + section.id : unit ? 'unit:' + unit.id : 'course';
      const topic = section?.label || unit?.label || ctx.courseTitle || 'This course';
      submit.disabled = true;
      handle.close();
      createResource(ctx, kind, {topic, prompt: input.value, scope, sectionId: section?.id || null,
        styles: options.styles, length: options.length,
        deckSize: currentPresetKind === 'deck' ? selectedPreset : '',
        diagramKind: currentPresetKind === 'diagram' ? selectedPreset : ''});
    });
    const off = ctx.session?.subscribe?.(() => { updateModel(); sync(); });
    handle.done.then(() => { active = false; openDialog = null; off?.(); model.destroy(); });
    updateModel();
    sync();
    Promise.resolve(ctx.api.get(createPaths.scope(ctx.courseId))).then(answer => {
      if (answer?.state === 'ready') units = normalizeParts(answer);
      else if (typeof answer?.detail === 'string') outlineDetail = answer.detail;
    }).catch(() => {}).finally(() => {
      if (!active) return;
      loaded = true;
      unitSelect.replaceChildren(option('', 'Whole course'), ...units.map(item => option(item.id, item.label)));
      const here = units.find(item => item.id === ctx.unitId || item.sections.some(s => s.id === ctx.sectionId));
      unitSelect.value = here?.id || '';
      unitSelect.disabled = !units.length;
      chooseUnit(ctx.sectionId);
    });
    rememberedChoices(ctx.api).then(result => { if (active) { options = result; sync(); } });
    ctl.backendStates().then(result => { if (active) { states = result; sync(); } });
  }

  return {
    destroy() {
      openDialog?.close();
      trigger.remove();
      ctl.dispose();
      CONTROLLERS.delete(ctx);
    }
  };
}
