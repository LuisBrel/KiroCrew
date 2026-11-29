/** Content studio: one row per content maker (narration, two-voice podcast, image
 * explainer, narrated slides, explain it differently) with its state pill, the reason
 * in plain words and the exact fix to copy. A maker that is not ready keeps its action
 * disabled; a ready one has ONE flow -- choose the part of the course and write a short
 * brief, the tutor writes the script, the script is shown as plain text, and only
 * "Approve & generate" queues the job. Everything it makes is a candidate until the
 * owner reviews it.
 * Above them, "Make something to study with" starts study material directly from the part of
 * the course the learner is on -- flashcards, a quiz, a mind map, a concept map, a slide deck
 * without narration -- through the tutor's own creation route (POST
 * courses/<id>/content/create, backend/create_resources.py, the route the tutor chat's Create
 * menu already posts to), with the scope the practice vocabulary names. Nothing is claimed as
 * made unless that route's own answer says so.
 * Above the makers, the Model row says which model writes the script: it reads the open
 * course's own chat session (ctx.chatSession, chat.mjs's registry -- the very session the
 * tutor bar's picker switches) and stays hidden when that session cannot report a model,
 * rather than offering a list of our own.
 * Routes (F7): GET /content/backends, GET /courses/<id>/content,
 * GET /courses/<id>/content/scripts/<sid>, POST /courses/<id>/content/jobs {script_id, backend},
 * GET /content/jobs/<jid>, GET /courses/<id>/content/scope, POST /courses/<id>/content/create. */
import {h, replace, button, uid} from './dom.mjs';
import {openVoiceSettings} from './voice-dialog.mjs';
import {API_BASE, friendlyError, plainTitle} from './api.mjs';
import {createModelMenu} from './composer.mjs';
import {ensureC2Styles, askTutor, keepFocus, isScope, normTitle} from './quiz.mjs';

import {formatClock} from './timer.mjs';

export const BACKEND_WORDS = Object.freeze({
  narration: {title: 'Narration', what: 'Reads a script aloud with the voice set for this course.', kind: 'narration', script: 'a narration script'},
  podcast: {title: 'Two-voice podcast', what: 'Two voices talk a concept through, from a script your tutor writes.', kind: 'podcast', script: 'a podcast script'},
  image: {title: 'Image explainer', what: 'Draws a picture of the idea with the Qwen-Image model (Pruna build). Runs on your Mac only.', kind: 'image-brief', script: 'an image brief'},
  'narrated-slides': {title: 'Narrated slides', what: 'Turns a slide script into a narrated video. Runs on your Mac only.', kind: 'slides', script: 'a slide script'},
  variant: {title: 'Explain it differently', what: 'Your tutor rewrites an explanation in one of seven styles, from your own sources.', kind: null, script: ''},
});
export const STATE_WORDS = Object.freeze({
  ready: ['Ready', 'lh-tone-success'], 'not-installed': ['Not installed', 'lh-tone-warning'], 'not-configured': ['Needs setup', 'lh-tone-warning'],
  'unsupported-platform': ['Not on this computer', 'lh-pill-grey'], error: ['Problem', 'lh-tone-danger'],
});
export const JOB_WORDS = Object.freeze({queued: ['Waiting to start', 'lh-pill-grey'], running: ['Being made', 'lh-tone-accent'],
  completed: ['Made · not reviewed yet', 'lh-tone-warning'], reviewed: ['Reviewed', 'lh-tone-success'], rejected: ['Marked not usable', 'lh-pill-grey'],
  failed: ['Did not finish', 'lh-tone-danger']});
export const CANDIDATE_TEXT = 'Candidate: check it against your sources before you rely on it.';
/** C1's review route: accept -> reviewed, reject -> rejected (either leaves candidate). */
export const REVIEW_DECISIONS = Object.freeze({accept: 'reviewed', reject: 'rejected'});

/** The seven styles of B2's variants (the same ids the tutor engine proposes). */
export const STYLES = Object.freeze([
  {id: 'analogy', label: 'With an analogy', ask: 'using an everyday analogy'},
  {id: 'simpler', label: 'In simpler words', ask: 'in simpler words, as if I were meeting it for the first time'},
  {id: 'step-by-step', label: 'Step by step', ask: 'step by step, one small step at a time'},
  {id: 'visual', label: 'As a picture', ask: 'as a picture or diagram I can see in my head'},
  {id: 'story', label: 'As a story', ask: 'as a short story'},
  {id: 'socratic', label: 'With questions', ask: 'by asking me questions that lead me to the idea'},
  {id: 'exam-style', label: 'As an exam answer', ask: 'as a model exam answer with the key points marked'},
]);

const STATES = new Set(Object.keys(STATE_WORDS));
const text = v => (typeof v === 'string' ? v.trim() : '');

export function normalizeBackends(raw) {
  const rows = Array.isArray(raw) ? raw : (raw?.backends || raw?.items || []);
  const seen = new Set();
  return (Array.isArray(rows) ? rows : []).filter(r => r && BACKEND_WORDS[r.backend] && !seen.has(r.backend) && seen.add(r.backend))
    .map(r => ({backend: r.backend, state: STATES.has(r.state) ? r.state : 'error', detail: text(r.detail), fix: text(r.fix), words: BACKEND_WORDS[r.backend]}))
    .sort((a, b) => Object.keys(BACKEND_WORDS).indexOf(a.backend) - Object.keys(BACKEND_WORDS).indexOf(b.backend));
}

const JOB_ID = /^cg-[0-9a-f]{24}$/;
const SCRIPT_ID = /^cs-[0-9a-f]{24}$/;
export function normalizeJob(j) {
  if (!j || !JOB_ID.test(String(j.job_id || '')) || !BACKEND_WORDS[j.backend]) return null;
  const status = ['queued', 'running', 'completed', 'failed'].includes(j.status) ? j.status : 'failed';
  return {...j, status, reviewed: j.review === 'reviewed', rejected: j.review === 'rejected', outputs: j.outputs && typeof j.outputs === 'object' ? j.outputs : {}};
}
export function normalizeContent(raw) {
  const jobs = (Array.isArray(raw?.jobs) ? raw.jobs : []).map(normalizeJob).filter(Boolean);
  const scripts = (Array.isArray(raw?.scripts) ? raw.scripts : []).filter(s => s && SCRIPT_ID.test(String(s.script_id || '')))
    .map(s => ({id: s.script_id, kind: text(s.kind), title: plainTitle(s.title, 'Untitled script'), createdAt: text(s.created_at)}));
  const variants = (Array.isArray(raw?.variants) ? raw.variants : []).filter(v => v && STYLES.some(s => s.id === v.style));
  return {jobs, scripts, variants};
}

/** The guide's own unit/section tree (GET courses/<id>/content/scope) as the makes lookup reads it:
 *  the practice scopes ('u1', 's-1-3'), with the guide's own label for each. Ids the scope
 *  vocabulary would refuse are dropped rather than offered, so nothing here can name a part the
 *  create route would then refuse. */
export function normalizeScopeParts(raw) {
  const units = Array.isArray(raw?.units) ? raw.units : [];
  return units.filter(u => u && typeof u.id === 'string' && isScope(`unit:${u.id}`)).map(unit => ({
    id: unit.id, label: text(unit.label),
    sections: (Array.isArray(unit.sections) ? unit.sections : [])
      .filter(s => s && typeof s.id === 'string' && isScope(`section:${s.id}`))
      .map(s => ({id: s.id, label: text(s.label)})),
  }));
}

/** Where a job's file is served. A server-supplied URL wins; otherwise the content file route. */
export function contentFileUrl(job, role) {
  const given = job?.files?.[role]?.url || job?.urls?.[role];
  if (typeof given === 'string' && given) return given;
  return `${API_BASE}/content/jobs/${encodeURIComponent(job.job_id)}/files/${encodeURIComponent(role)}`;
}

export function jobTitle(job, scripts) {
  const s = scripts.find(x => x.id === job.script_id);
  // A deck asked for without narration is still the slides backend, so naming it by the backend (which
  // has been doing that for the badge as well) would call a file with no voice "Narrated slides".
  const title = job && job.silent ? 'Slides without narration' : BACKEND_WORDS[job.backend].title;
  return s ? `${title}: ${s.title}` : title;
}

export function scriptRequest(backend, title, picks = {}, tables = {}) {
  const w = BACKEND_WORDS[backend];
  /** The narration brief also asks for the two per-scene delivery hints the pipeline reads
   *  (backend/content/narration.py): a "delivery" preset per scene, and an optional "pause"
   *  in seconds after it. The same wording is sent by the Create card (create_resources.py).
   *  The learner's own pre-generation choices -- length, style, focus -- are composed from the
   *  server's table (GET /api/content/settings), never restated here, so a style the backend does
   *  not know can never be named. */
  // Signposting and the one analogy used to be written out here as well; they are now the always-on
  // methods in `composedAlways`, so this says only what is left: heard-not-read and delivery shape.
  const heard = ' Write it to be heard: short sentences, and say any list as speech. Give the delivery some shape:'
    + ' send a delivery preset per scene -- "calm", "warm" or "lively" ("delivery": "warm") -- and, where a breath'
    + ' or a beat helps, a pause after that scene in seconds from 0 to 3 ("pause": 0.8); the same temperature the'
    + ' whole way through is the thing to avoid.';
  const extra = backend === 'podcast' ? '' : backend === 'narration' ? heard
    : backend === 'image' ? ' Include alt text that describes the picture.' : backend === 'narrated-slides' ? '' : '';
  const scriptKind = {narration: 'narration', podcast: 'podcast', 'narrated-slides': 'slides'}[backend];
  const size = tables.lengths?.[picks.length]?.sentences?.[scriptKind] || '';
  const method = composedStyles(scriptKind, picks, tables);
  const always = composedAlways(scriptKind, tables);
  // A picture's look, in the words the server's table uses for it.
  const look = backend === 'image' ? (tables.generator_presets?.image_styles?.[picks.look]?.prompt || '') : '';
  const lookLine = look ? ` Draw it like this: ${look}` : '';
  const focus = picks.focus ? ` Focus especially on: ${picks.focus}.` : '';
  return `Please write ${w.script} about "${title}" from my course sources and save it with save_content_script, so I can`
    + ` make it in the Content studio. ${size}${always}${method}${lookLine}${focus}${extra}`;
}

/** The part of the course in the tutor's own words: nothing for the whole course, because a
 *  sentence saying so adds nothing when the topic is already named. */
export function scopeWords(scope, label = '') {
  const name = text(label);
  if (String(scope).startsWith('unit:')) return name ? `Only use the unit ${name}.` : '';
  if (String(scope).startsWith('section:')) return name ? `Only use the section ${name} of this course.` : '';
  return '';
}

/** The ONE request the studio hands the tutor: the maker's own brief plus the chosen part of the
 *  course plus the learner's words, verbatim. Composed here so the scope sentence and the brief
 *  cannot drift apart, and so a test can read exactly what would be sent. */
export function scriptBrief(backend, {title = '', scope = 'course', label = '', brief = ''} = {}, picks = {}, tables = {}) {
  // The scope must reach the STORED script too, or the Library cannot group it under the part
  // the learner chose. The tool's optional `scope` field is the one vocabulary the app and the
  // practice/Library grouping share.
  const saved = String(scope || '').startsWith('unit:') || String(scope || '').startsWith('section:')
    ? `Save the script with scope "${scope}".` : '';
  return [scriptRequest(backend, title, picks, tables).trim(), scopeWords(scope, label), saved, text(brief)]
    .filter(Boolean).join(' ');
}

/** A saved script's words as speaker-labelled plain text, so the studio can show what the tutor
 *  wrote before anything is rendered. PURE and exported for the node-level test: it never touches
 *  the DOM, and every returned string is plain text (shown as a text node, never as markup).
 *  Shapes are the ones save_content_script accepts (mcp/course.py): narration scenes, podcast
 *  turns, slides, and the image brief's fields. */
export function scriptPreview(kind, payload) {
  const body = payload && typeof payload === 'object' ? payload : {};
  const one = v => (typeof v === 'string' ? v.trim() : '');
  const blank = s => !s || !s.trim();
  if (kind === 'narration') {
    const scenes = Array.isArray(body.scenes) ? body.scenes : [];
    const lines = scenes.map((scene, i) => {
      const row = scene && typeof scene === 'object' ? scene : {};
      const words = one(row.narration) || one(row.text) || one(row.words);
      if (!words) return '';
      const speaker = one(row.speaker) || 'Narrator';
      return `Scene ${i + 1}\n${speaker}: ${words}`;
    }).filter(line => !blank(line));
    if (lines.length) return lines.join('\n\n');
    return one(body.text) || one(body.narration);
  }
  if (kind === 'podcast') {
    const turns = Array.isArray(body.turns) ? body.turns : [];
    const names = body.names && typeof body.names === 'object' ? body.names : {};
    return turns.map(turn => {
      const row = turn && typeof turn === 'object' ? turn : {};
      const words = one(row.text) || one(row.speech);
      if (!words) return '';
      const who = one(row.speaker).toUpperCase();
      const speaker = (who === 'A' || who === 'B')
        ? (one(names[who]) || (who === 'A' ? 'Host A' : 'Host B'))
        : (one(row.speaker) || one(row.name) || 'Host');
      return `${speaker}: ${words}`;
    }).filter(line => !blank(line)).join('\n\n');
  }
  if (kind === 'slides') {
    const slides = Array.isArray(body.slides) ? body.slides : [];
    return slides.map((slide, i) => {
      const row = slide && typeof slide === 'object' ? slide : {};
      const title = one(row.title);
      const words = one(row.narration) || one(row.text) || (Array.isArray(row.bullets) ? row.bullets.map(one).filter(Boolean).join('\n') : '');
      if (!title && !words) return '';
      return [`Slide ${i + 1}${title ? ` — ${title}` : ''}`, words].filter(Boolean).join('\n');
    }).filter(line => !blank(line)).join('\n\n');
  }
  if (kind === 'image-brief') {
    return [['Caption', body.caption], ['Alt text', body.alt], ['Picture', body.prompt], ['Avoid', body.negative_prompt]]
      .filter(([, value]) => !blank(one(value)))
      .map(([label, value]) => `${label}: ${one(value)}`).join('\n\n');
  }
  // A kind this build does not know: show its own text fields, labelled, rather than nothing.
  return Object.entries(body).filter(([, value]) => typeof value === 'string' && value.trim())
    .map(([key, value]) => `${key}: ${value.trim()}`).join('\n\n');
}

/** The chosen styles as one sentence, using the server's own order, label and briefs.
 *
 *  Composed from the published table so the interface never restates a word of it: the same set of
 *  chips always produces the same sentence, whichever order they were clicked in.
 */
export function composedStyles(scriptKind, picks = {}, tables = {}) {
  const order = tables.defaults?.order || Object.keys(tables.styles || {});
  const chosen = order.filter(key => (picks.styles || []).includes(key)
    && (tables.styles?.[key]?.kinds || []).includes(scriptKind)
    // An always-on method is already in the brief (composedAlways), so choosing it adds nothing and
    // saying it twice would be worse than not saying it.
    && !tables.styles?.[key]?.always);
  if (!chosen.length) return '';
  const label = chosen.length === 1 ? (tables.defaults?.label_one || 'Style') : (tables.defaults?.label_many || 'Styles');
  return `${label}: ` + chosen.map(key => tables.styles[key].brief).join(' ') + ' ';
}

/** The methods every brief carries without being chosen, as one sentence, from the server's table.
 *
 *  Built from `tables.styles[key].always` rather than a list of our own, so the words and the claim
 *  stay in one place, and in the table's own order so the same brief is produced every time.
 */
export function composedAlways(scriptKind, tables = {}) {
  const keys = Object.keys(tables.styles || {}).filter(key => tables.styles[key]?.always
    && (tables.styles[key]?.kinds || []).includes(scriptKind));
  if (!keys.length) return '';
  return 'Always: ' + keys.map(key => tables.styles[key].brief).join(' ') + ' ';
}

/** The one-line "what will be asked" under the Customize panel, as a pure function so it can be
 *  tested: the panel itself only exists in the running app, and a claim that lives only in the DOM
 *  is a claim nothing checks. Each clause appears only where the chosen kind can use it — that gate
 *  is the fix for a narration's summary, which used to announce a picture's Look. */
export function customizeSummary({scriptKind, length = '', chosen = [], look = '', focus = '', tables = {}}) {
  const lengthLine = tables.lengths?.[length]?.sentences?.[scriptKind] || '';
  const styleLine = chosen.length ? `${chosen.length === 1 ? 'Style' : 'Styles'}: ${chosen.join(' + ')}` : '';
  const lookLine = (look && scriptKind === 'image-brief')
    ? `Look: ${tables.generator_presets?.image_styles?.[look]?.label || ''}` : '';
  const focusLine = focus ? `Focus: ${focus}` : 'Focus: the topic of this card';
  return [lengthLine, styleLine, lookLine, focusLine].filter(Boolean).join(' ');
}

export function variantRequest(title, style) {
  return `Please explain "${title}" again, ${style.ask}. Use my course sources, save it as a teaching artifact, and link it to the original explanation as an "explain it differently" variant (style: ${style.id}).`;
}

/* ----- make study material from the part of the course you are reading ----------------------- */
/** The five things the studio starts from that part, in the one shape
 *  POST courses/<id>/content/create already takes (backend/create_resources.py). Three are kinds
 *  the tutor chat's Create menu already offers (flashcards, quiz, diagram -- twice, as a mind map
 *  and a concept map); the fifth is the slide deck with no narration (`kind: "video"` with
 *  `silent: true`, the route's own flag, refused for any other kind). None of them carries a
 *  prompt: with no focus the guide builds the deck from itself, which is exactly the "about what I
 *  am reading now" case, and the two the tutor has to write are asked about the topic as it is. */
export const MAKE_KINDS = Object.freeze([
  {id: 'flashcards', label: 'Flashcards', kind: 'flashcards',
   what: 'A deck of cards from the study guide, ready to review.'},
  {id: 'quiz', label: 'Quiz', kind: 'quiz',
   what: 'Questions from the study guide, with the answers.'},
  {id: 'mind-map', label: 'Mind map', kind: 'diagram', diagram_kind: 'mind_map',
   what: 'Your tutor sketches one idea with its branches, and the study guide draws it.'},
  {id: 'concept-map', label: 'Concept map', kind: 'diagram', diagram_kind: 'concept_map',
   what: 'Your tutor sketches how the ideas connect, and the study guide draws it.'},
  {id: 'silent-slides', label: 'Slides without narration', kind: 'video', silent: true,
   what: 'Slides from a script your tutor writes, with no voice-over.'},
]);

/** One make's request body: the conversation's slot, the kind, the topic, whatever the kind can
 *  use, and the part of the course only when the guide really lists it. An absent scope IS the
 *  whole course, so that request carries no scope field at all rather than the word "course". */
export function makeBody(make, {slot, topic, scope = ''} = {}) {
  const body = {slot, kind: make.kind, topic};
  if (make.diagram_kind) body.diagram_kind = make.diagram_kind;
  if (make.silent) body.silent = true;
  if (scope) body.scope = scope;
  return body;
}

const CREATION_ID = /^cc-[0-9a-f]{24}$/;
const MAKE_STATES = new Set(['waiting', 'queued', 'running', 'done', 'failed', 'unavailable']);

/** The creation route's answer, read the way the tutor's own card reads it: a creation id that
 *  could be one of ours and a state the route can answer. Anything else reads as nothing, so a
 *  page that answered with something else can never be reported as made. */
export function readMakeAnswer(raw) {
  if (!raw || typeof raw !== 'object' || !CREATION_ID.test(String(raw.creation_id || '')) || !MAKE_STATES.has(raw.state)) return null;
  return {id: raw.creation_id, state: raw.state, kind: text(raw.kind), topic: text(raw.topic),
    jobId: text(raw.job_id), setId: text(raw.set_id), drawn: typeof raw.html === 'string' && !!raw.html,
    requestText: text(raw.request_text), detail: text(raw.detail), fix: text(raw.fix), error: text(raw.error)};
}

/** What one make reads, in the learner's own words, from that answer and nothing else. A state
 *  that does not say something was made is never written as if it had: `done` is the only word for
 *  ready, `queued`/`running` the two for being made, and a failure says what stopped it. */
export function makeOutcome(make, view) {
  const name = make.label;
  if (!view) return {tone: 'failed', text: `${name} was not started: Learning Hub answered, but not in a shape this studio can read, so nothing is claimed.`};
  if (view.state === 'unavailable') return {tone: 'failed', text: `${name} is not ready on this computer, so nothing was started.${view.detail ? ` ${view.detail}` : ''}`, fix: view.fix};
  if (view.state === 'failed') return {tone: 'failed', text: `${name} was not made. ${view.error || 'Learning Hub did not say why.'}`};
  if (view.state === 'done') return {tone: 'done', text: `${name}: made. ${whereMade(view)}`};
  return {tone: 'started', text: `${name}: started. It is being made; you can keep studying meanwhile.`};
}

/** Where a finished thing is, in the app's own words -- one place, so the line and the toast agree. */
export function whereMade(view) {
  if (view.setId) return 'Open it in Practice, under "Your saved sets", or press Play on your tutor\'s card.';
  if (view.drawn) return 'Open your tutor conversation to see it.';
  if (view.jobId) return 'It is in the Library, and under "Made for this course" below.';
  return 'It is with your tutor.';
}

/** Copy to the clipboard; false when the browser refuses (U34: never claim a copy that did not happen). */
export async function copyText(value, win = window) {
  try {
    if (win.navigator?.clipboard?.writeText) { await win.navigator.clipboard.writeText(value); return true; }
  } catch { /* fall through */ }
  return false;
}

export const POLL_MS = 4000;

/** The fix line: the command or setting in code, a Copy button, and an honest result. */
export function fixLine(fix, win = window) {
  const note = h('span', {class: 'lh-small', attrs: {'aria-live': 'polite'}});
  let timer = 0;
  const copy = button('Copy', {attrs: {'aria-label': `Copy the fix: ${fix}`}, onClick: async () => {
    const ok = await copyText(fix, win);
    win.clearTimeout(timer);
    note.textContent = ok ? 'Copied.' : 'Copy was blocked. Select the text and copy it yourself.';
    timer = win.setTimeout(() => { note.textContent = ''; }, 3000);
  }});
  return h('div', {class: 'lh-fix', dataset: {part: 'fix'}}, h('span', {class: 'lh-small', text: 'To fix:'}), h('code', {text: fix}), copy, note);
}

export function mount(el, ctx) {
  ensureC2Styles(el);
  const {api, store, navigate} = ctx;
  const ids = {head: uid('lh-studio'), makes: uid('lh-makes'), styles: uid('lh-styles'), jobs: uid('lh-jobs')};
  let backends = null, backendsError = '', content = new Map(), disposed = false, poll = 0, elapsedTick = 0;
  // The learner's pre-generation choices, remembered for this session: what the next brief will say.
  const picks = {length: 'medium', styles: [], focus: '', look: ''};
  let tables = null, tablesError = '';
  // The guide's own unit/section tree, asked once per course: it is what decides whether the open
  // route names a part of the course the guide can actually make something from. Until it answers
  // (and if it never does) nothing is named and nothing but the whole course is offered.
  let parts = null;
  // One make at a time per button, and what each button's own line reads.
  const busyMake = new Set(), making = new Map();

  /** Fetch the two tables and the learner's remembered choices once; until it lands the panel and
   *  the row summary show the table's own defaults, never an invented one. */
  async function loadTables() {
    try {
      const published = await api.get(api.paths.contentSettings());
      const defaults = published.style_defaults || {};
      tables = {lengths: published.lengths || {}, styles: published.style_presets || {}, defaults,
                generator_presets: published.generator_presets || {},
                generator_defaults: published.generator_defaults || {},
                create: published.create || {}};
      const saved = tables.create;
      picks.length = saved.length || defaults.length || 'medium';
      picks.styles = (saved.styles && saved.styles.length) ? [...saved.styles] : [...(defaults.styles || [])];
      picks.focus = saved.focus || '';
      picks.look = saved.image_style || tables.generator_defaults.image_style || '';
      tablesError = '';
    } catch (error) { tables = null; tablesError = friendlyError(error); }
    if (!disposed) render();
  }
  const intro = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.head}, dataset: {part: 'studio'}});
  const makesCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.makes}, dataset: {part: 'makes'}});
  const stylesCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.styles}, dataset: {part: 'styles'}});
  const jobsCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.jobs}, dataset: {part: 'jobs'}});
  el.appendChild(h('div', {class: 'lh-stack lh-studio-view'}, intro, makesCard, stylesCard, jobsCard));

  const courseId = () => store.get().course.id;
  const win = () => el.ownerDocument.defaultView || window;
  const ready = () => store.get().course.state === 'ready' && store.get().course.id === store.get().route.course;

  // ---- who writes the script ---------------------------------------------------------------
  // The tutor's own Create menu can say which model writes the script; the Studio starts the very
  // same request (the script bridge below) but had no way to say it, so a learner working from
  // here had to go back to a chat message. This reads the session's OWN model state --
  // ctx.chatSession, chat.mjs's per-course session (main.mjs hands it in; the tutor bar's picker
  // switches that same one) -- so there is ONE switch and ONE list, never a second copy of either.
  // With a session that cannot report a model the row stays hidden, exactly as the tutor's own
  // Model row does: an invented list would be worse than no row.
  const modelMenu = createModelMenu({kicker: 'Model', part: 'studio-model', label: 'The model that writes the script',
    onOpen: () => { const s = sessionNow(); if (s && typeof s.loadModels === 'function') s.loadModels(); },
    onPick: id => { const s = sessionNow(); if (s && typeof s.setModel === 'function') Promise.resolve(s.setModel(id || null)).then(renderModel); }});
  const modelRow = h('div', {hidden: true, dataset: {part: 'studio-model-row'}},
    h('span', {class: 'lh-small', text: 'Model'}), modelMenu.el);
  let session = null, offSession = null;
  let trustedSlot = '';

  /** The chat session that writes this course's scripts: the app's own per-course session, or null
   *  when this copy of the app has none to ask (the row is hidden, never guessed at). */
  function sessionNow() {
    if (typeof ctx.chatSession !== 'function') return null;
    try { return ctx.chatSession(courseId()) || null; } catch { return null; }
  }

  /** The live session's own model state, or null when there is no session to ask. */
  function sessionState() {
    if (!session || typeof session.state !== 'function') return null;
    try { return session.state(); } catch { return null; }
  }

  /** Fill the Model row from the session -- never from a list of our own. Hidden entirely when the
   *  session cannot report a model, which is the same honesty the tutor bar's picker uses. */
  function modelItems(s) {
    const def = s.models.find(m => m.id === s.defaultModel) || {};
    const items = [{id: '', short: 'Course default', label: `Course default (${def.label || s.defaultModel || 'the course’s own'})`}]
      .concat(s.models.filter(m => m.id !== s.defaultModel).map(m => ({id: m.id, label: m.label || m.id, note: m.note || ''})));
    const value = s.model === s.defaultModel ? '' : s.model;
    if (value && !items.some(m => m.id === value)) items.push({id: value, label: value});
    return {items, value};
  }

  /** A readable name for the session's current model (or the course default). */
  function modelLabel(s, id = s?.model) {
    if (!s) return '';
    if (!id || id === s.defaultModel) {
      const def = (s.models || []).find(m => m.id === s.defaultModel) || {};
      return def.label || s.defaultModel || 'the course default';
    }
    return ((s.models || []).find(m => m.id === id) || {}).label || id;
  }

  function renderModel() {
    const s = sessionState();
    if (!s || !s.model || !Array.isArray(s.models)) { modelRow.hidden = true; return; }
    modelRow.hidden = false;
    const {items, value} = modelItems(s);
    const busy = typeof session.busy === 'function' ? !!session.busy() : false;
    modelMenu.update({items, value, state: s.modelsState, disabled: !!s.modelBusy || busy,
      reason: s.modelBusy ? 'Switching the model…' : busy ? 'Wait for the tutor to finish, then change it.' : '',
      note: s.modelBusy ? 'Switching…' : s.modelsState === 'loading' ? 'Loading the models KiroCrew offers…'
        : s.modelsState === 'error' || s.modelsState === 'unavailable' ? 'The model list could not be loaded; the current model will be used.' : ''});
  }

  /** Follow the open course's session. The switch lives there, so a change made anywhere (the tutor
   *  bar, the Create menu, this row) redraws from the one state. */
  function bindSession() {
    const next = sessionNow();
    if (next === session) return;
    if (offSession) { offSession(); offSession = null; }
    session = next;
    offSession = session && typeof session.subscribe === 'function' ? session.subscribe(renderModel) : null;
  }

  function focusTitle() {
    const s = store.get();
    for (const u of s.course.outline?.units || []) {
      if (u.id !== s.route.unit) continue;
      const sec = u.sections.find(x => x.id === s.route.section);
      return sec ? sec.title : u.title;
    }
    return s.courses.list.find(c => c.id === s.course.id)?.title || 'this course';
  }

  async function loadBackends() {
    try { backends = normalizeBackends(await api.get(api.paths.contentBackends())); backendsError = ''; }
    catch (err) { if (!backends) backendsError = friendlyError(err); }
    render();
  }
  async function loadContent(id, {quiet = false} = {}) {
    if (!id) return;
    if (!quiet || !content.has(id)) content.set(id, {...(content.get(id) || {jobs: [], scripts: [], variants: []}), state: 'loading'});
    try { content.set(id, {state: 'ready', ...normalizeContent(await api.get(api.paths.content(id)))}); }
    catch { content.set(id, {...(content.get(id) || {jobs: [], scripts: [], variants: []}), state: 'unavailable'}); }
    render();
  }

  // ---- make something to study with, from the part you are reading ---------------------------
  // The tutor chat's Create menu has offered these kinds since R16; the studio never did, so a
  // learner working here had to go back to a chat message to get a deck, a mind map or a slide
  // deck out of the section in front of them. The request is the tutor's own (same route, same
  // body), the scope is the practice vocabulary the Library groups by, and the answer decides
  // every word shown: a maker that is not on this computer, or a kind that needs the tutor's
  // words, reads as exactly that.

  const scopeUrl = id => `${API_BASE}/courses/${encodeURIComponent(id)}/content/scope`;
  const createUrl = id => `${API_BASE}/courses/${encodeURIComponent(id)}/content/create`;
  //: The conversation slot rule the create route checks (backend/create_resources.check_slot).
  const SAFE_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;

  /** The guide's own tree (GET courses/<id>/content/scope), in the shape the lookup below reads. */
  async function loadParts() {
    const id = courseId();
    if (!id) return;
    let next;
    try {
      const raw = await api.get(scopeUrl(id));
      next = {course: id, state: raw?.state === 'ready' ? 'ready' : 'unavailable', detail: text(raw?.detail),
              units: raw?.state === 'ready' ? normalizeScopeParts(raw) : []};
    } catch {
      next = {course: id, state: 'unavailable', detail: '', units: []};
    }
    if (disposed || courseId() !== id) return;
    parts = next;
    render();
  }

  /** The shell's own section, so the guide can be matched by title when its ids differ from the
   *  outline's (quiz.mjs's scopesFor does the same, id first and title second). */
  function shellSection() {
    const s = store.get();
    for (const u of s.course.outline?.units || []) {
      if (u.id !== s.route.unit) continue;
      return u.sections.find(x => x.id === s.route.section) || null;
    }
    return null;
  }

  /** The part of the course the makes will come from: the section being read, when the guide
   *  really lists it -- otherwise nothing at all, which IS the whole course. A section the guide
   *  cannot place is never named, because the create route refuses a part of the course that is
   *  not there (backend/create_resources.py scope_lines) and a line the learner read would then
   *  have been a promise nothing kept. */
  function partNow() {
    const s = store.get();
    const id = typeof s.route.section === 'string' ? s.route.section : '';
    if (!id || !parts || parts.state !== 'ready' || parts.course !== s.course.id) return null;
    const shell = shellSection();
    for (const unit of parts.units) {
      const hit = unit.sections.find(x => x.id === id)
        || (shell?.title ? unit.sections.find(x => normTitle(x.label) === normTitle(shell.title)) : null);
      if (hit && isScope(`section:${hit.id}`)) return {scope: `section:${hit.id}`, label: hit.label || shell?.title || 'this section'};
    }
    return null;
  }

  /** What the makes are about: the guide's own name for the part when there is one, else the
   *  app's own name for where the learner is (focusTitle: the section, the unit, or the course). */
  const topicNow = part => (part ? part.label : focusTitle());

  /** The conversation this course's creations belong to: the slot chat.mjs's session holds, read
   *  exactly as the tutor's own card reads it (views/tutor-create.mjs slotOf). A session that has
   *  never been needed is opened once -- the same one-time bind the Tutor does when it is opened --
   *  and with no slot nothing is started: a slot is never invented here. */
  async function slotNow() {
    const s = sessionNow();
    if (!s) return '';
    const held = () => { try { return typeof s.state === 'function' ? s.state() : null; } catch { return null; } };
    let slot = held()?.slot;
    if (typeof slot !== 'string' || !slot) {
      if (typeof s.bind === 'function') {
        try { await s.bind(); } catch { /* reported as no slot below */ }
      }
      // bind() returns immediately when another bind is already in flight (the dialog starts
      // one when it opens). Waiting for that first bind is what stops a fast Write click from
      // reading "no slot" and giving up while the conversation is still opening.
      for (let i = 0; i < 80; i++) {
        const st = held() || {};
        if (typeof st.slot === 'string' && st.slot) break;
        if (st.phase === 'error') break;
        await new Promise(resolve => win().setTimeout(resolve, 250));
        if (disposed) break;
      }
      slot = held()?.slot;
    }
    return typeof slot === 'string' && SAFE_SLOT.test(slot) ? slot : '';
  }

  /** A waiting creation's own request, handed to the course's conversation the way the tutor's own
   *  card hands it over: sent when the session can send, else left in the message box for the
   *  learner to press Send. Never reported as sent when it was not. */
  async function handOver(requestText) {
    const s = sessionNow();
    if (!s || !requestText) return {sent: false, filled: false};
    let sent = false;
    try {
      // The first read can land while the host is still creating the slot, which leaves
      // canSend() false until something polls again. The studio is not the Tutor view, so
      // nothing else would: one explicit read is enough to recover.
      for (let i = 0; i < 4 && !(typeof s.canSend === 'function' && s.canSend()); i++) {
        if (typeof s.poll === 'function') { try { await s.poll(); } catch { /* retried below */ } }
        if (!(typeof s.canSend === 'function' && s.canSend())) await new Promise(resolve => win().setTimeout(resolve, 400));
      }
      // The host asks for approval on every tool. The app owns this conversation and its
      // course tools; "trust this session" is the host's own per-slot control, so arm it once
      // before the turn rather than leaving an unattended creation to be declined after 3 min.
      const live = (typeof s.state === 'function' ? s.state() : {}) || {};
      if (typeof s.canSend === 'function' && s.canSend() && live.slot && trustedSlot !== live.slot) {
        try { await api.post(api.paths.chatMode(), {mode: 'trust', slot: live.slot}); trustedSlot = live.slot; }
        catch { /* the learner can still approve the prompt in the Tutor */ }
      }
      if (typeof s.canSend === 'function' && s.canSend() && typeof s.send === 'function') sent = (await s.send(requestText)) !== false;
    } catch { sent = false; }
    let filled = false;
    if (!sent && typeof s.setDraft === 'function') { try { s.setDraft(requestText); filled = true; } catch { filled = false; } }
    return {sent, filled};
  }

  /** One button's own line, and the same words as the toast, so what is read and what is announced
   *  cannot disagree. */
  function say(make, tone, words, fix = '') {
    making.set(make.id, {tone, words, fix});
    ctx.toast(words);
  }

  /** Start one make. Nothing is claimed until the route's answer says so; a kind that waits for
   *  the tutor's own words hands its request over and says where the answer will arrive. */
  async function startMake(make) {
    if (busyMake.has(make.id)) return;
    busyMake.add(make.id);
    making.set(make.id, {tone: 'busy', words: `${make.label}: starting…`, fix: ''});
    render();
    try {
      const slot = await slotNow();
      if (!slot) {
        say(make, 'failed', `${make.label} was not started: this course's tutor conversation is not open yet. Open the Tutor once, then try again.`);
        return;
      }
      const part = partNow();
      const view = readMakeAnswer(await api.post(createUrl(courseId()), makeBody(make, {slot, topic: topicNow(part), scope: part ? part.scope : ''})));
      if (view && view.state === 'waiting') {
        const hand = await handOver(view.requestText);
        say(make, 'started', hand.sent
          ? `${make.label}: started. Your request went to your tutor, and the answer arrives in your tutor conversation.`
          : hand.filled
            ? `${make.label}: started, but your tutor still has to write it. The request is in the tutor's message box — open the Tutor and press Send.`
            : `${make.label}: started, and waiting for your tutor. Open the Tutor and ask for it there.`);
        return;
      }
      const outcome = makeOutcome(make, view);
      say(make, outcome.tone, outcome.text, outcome.fix);
      if (view?.jobId) loadContent(courseId(), {quiet: true});   // the job shows under "Made for this course"
    } catch (err) {
      say(make, 'failed', `${make.label} was not started. ${friendlyError(err)}`);
    } finally {
      busyMake.delete(make.id);
      render();
    }
  }

  /** The block itself: the part of the course in one line, then the five, each with what it makes,
   *  its own button and (once pressed) its own honest line. */
  function drawMakes() {
    const part = partNow();
    const outlineNote = parts?.state === 'unavailable' ? (parts.detail || 'The course outline is not available.') : '';
    const rows = MAKE_KINDS.map(make => {
      const state = making.get(make.id);
      const start = button(make.label, {attrs: {'aria-describedby': `${ids.makes}-${make.id}`}, onClick: () => startMake(make)});
      start.dataset.part = 'make';
      start.dataset.make = make.id;
      start.disabled = busyMake.has(make.id);
      return h('li', {class: 'lh-studio-row', dataset: {make: make.id, part: 'make-item'}},
        h('div', null,
          h('p', {class: 'lh-small', id: `${ids.makes}-${make.id}`, style: {margin: '0'}, text: make.what}),
          state ? h('p', {class: 'lh-reason', dataset: {part: 'make-status', state: state.tone},
                          attrs: {role: 'status', 'aria-live': 'polite'}, text: state.words}) : null,
          state && state.fix ? fixLine(state.fix) : null),
        h('div', {class: 'lh-studio-act'}, start));
    });
    replace(makesCard,
      h('h2', {id: ids.makes, text: 'Make something to study with'}),
      h('p', {class: 'lh-small', dataset: {part: 'make-scope'},
              text: part ? `From the section ${part.label}, the part you are reading.` : 'From the whole course.'}),
      h('p', {class: 'lh-small', dataset: {part: 'make-note'}, hidden: !outlineNote, text: outlineNote}),
      h('ul', {class: 'lh-studio', dataset: {part: 'make-list'}}, rows));
  }

  /** Queue one approved script. True only when the job route took it: the caller (the script
   *  dialog) closes only then, so a refused job never looks approved. */
  async function generate(row, scriptId) {
    const id = courseId();
    try {
      const out = await api.post(api.paths.contentJobs(id), {script_id: scriptId, backend: row.backend});
      if (out && out.started === false) { ctx.toast(out.detail || `${row.words.title} is not ready yet.`); loadBackends(); return false; }
      const job = normalizeJob(out);
      const c = content.get(id) || {jobs: [], scripts: [], variants: []};
      if (job) content.set(id, {...c, jobs: [job, ...c.jobs.filter(j => j.job_id !== job.job_id)]});
      // Say WHERE the progress is: the count under "Made for this course" ticks while it runs.
      ctx.toast(`${row.words.title}: started. Watch it in "Made for this course"; you can keep studying meanwhile.`);
      await loadContent(id, {quiet: true});
      render();
      return true;
    } catch (err) { ctx.toast(`${row.words.title} could not start. ${friendlyError(err)}`); return false; }
  }

  /** Poll unfinished jobs while the studio is open (fixes the old "never appears" U50). */
  async function pollJobs() {
    const id = courseId();
    const c = content.get(id);
    const live = (c?.jobs || []).filter(j => j.status === 'queued' || j.status === 'running');
    if (!live.length) return;
    const fresh = await Promise.all(live.map(j => api.get(api.paths.contentJob(j.job_id)).then(normalizeJob).catch(() => null)));
    if (disposed) return;
    const byId = new Map(fresh.filter(Boolean).map(j => [j.job_id, j]));
    const now = content.get(id);
    if (now) { content.set(id, {...now, jobs: now.jobs.map(j => byId.get(j.job_id) || j)}); render(); }
  }

  function row(b) {
    const [label, tone] = STATE_WORDS[b.state];
    const reasonId = uid('lh-why');
    // A maker that is not ready says why and keeps its fix; a ready one now has ONE flow: write the
    // script with the tutor, read it, then approve it. No saved-script dropdown and no second
    // "ask the tutor" button, so there is only one way anything gets made from here.
    const reason = b.state !== 'ready' ? (b.detail || 'This maker is not ready yet.') : '';
    // No tutor session at all: the write action cannot go anywhere, so it is disabled with what to
    // do -- never a slot, model or request invented here.
    const gate = reason || (sessionNow() ? '' : "Open the Tutor once to start this course's tutor conversation, then write the script here.");
    const act = [];
    if (b.words.kind) {
      const write = button('Write & make', {primary: !gate, attrs: {'aria-describedby': gate ? reasonId : null},
        onClick: () => openScriptFlow(b)});
      write.disabled = !!gate;
      write.dataset.backend = b.backend;
      write.dataset.part = 'studio-write';
      act.push(write);
      // Choose the voices before the job is queued, with an audition to hear them.
      if (b.words.kind === 'narration' || b.words.kind === 'podcast') {
        const voices = button('Voice settings', {onClick: () => openVoiceSettings(ctx, {kind: b.words.kind, onSaved: () => loadBackends()})});
        voices.dataset.part = 'voice-settings';
        act.push(voices);
      }
      // Length, styles and focus stay reachable, but they feed the ONE bridge above: the panel's
      // primary action opens this same script flow instead of sending a request by itself.
      act.push(gate ? h('span', {class: 'lh-reason', id: reasonId, text: gate}) : null, customizeButton(b));
    } else {
      act.push(button('Choose a style', {primary: b.state === 'ready', onClick: () => stylesCard.querySelector('button')?.focus()}));
    }
    return h('li', {class: 'lh-studio-row', dataset: {backend: b.backend, state: b.state}},
      h('div', null,
        h('div', {class: 'lh-row'}, h('h3', {text: b.words.title}), h('span', {class: `lh-badge lh-pill ${tone}`, dataset: {part: 'pill'}, text: label})),
        h('p', {class: 'lh-small', style: {margin: '4px 0 0'}, text: b.words.what}),
        b.state !== 'ready' && b.detail ? h('p', {class: 'lh-small', style: {margin: '4px 0 0'}, dataset: {part: 'detail'}, text: b.detail}) : null,
        b.state !== 'ready' && b.fix ? fixLine(b.fix) : null),
      h('div', {class: 'lh-studio-act'}, act));
  }

  /** A one-click handoff from Library: select the podcast maker and radio-feature style. */
  function consumeStudioIntent() {
    const intent = store.get().studioIntent;
    if (!intent || !tables || !backends) return;
    store.set({studioIntent: null});
    const backend = backends.find(item => item.backend === intent.backend);
    if (!backend) return;
    if (intent.style && tables.styles?.[intent.style]?.kinds?.includes(backend.words.kind)
        && !picks.styles.includes(intent.style)) {
      picks.styles = [intent.style, ...picks.styles.filter(key => key !== intent.style)]
        .slice(0, tables.defaults?.max_styles || 3);
    }
    setTimeout(() => {
      const rowEl = el.querySelector(`[data-backend="${backend.backend}"]`);
      rowEl?.scrollIntoView({block: 'center', behavior: 'smooth'});
      const write = rowEl?.querySelector('[data-part="studio-write"]');
      if (write && !write.disabled) write.click();
      else (write || rowEl?.querySelector('button'))?.focus({preventScroll: true});
      ctx.toast?.(`${backend.words.title} selected with the concise Radio feature style.`);
    }, 0);
  }

  // ---- one bridge from a brief to an approved script -----------------------------------------
  // There is no saved-script dropdown any more. A ready maker opens this dialog: choose the part
  // of the course, say in your own words what it should cover, and the tutor writes it. The words
  // appear here as plain text; only "Approve & generate" queues a job, and nothing is claimed as
  // written unless a NEW script id really appears in GET courses/<id>/content.
  const SCRIPT_POLL_MS = 2000, SCRIPT_POLL_TRIES = 60;

  /** The script ids the studio already knows for one kind. A content list that has not loaded is
   *  read once first, so an older script can never be mistaken for the one the tutor just wrote. */
  async function scriptIds(kind) {
    let c = content.get(courseId());
    if (!c || c.state !== 'ready') {
      try {
        c = {state: 'ready', ...normalizeContent(await api.get(api.paths.content(courseId())))};
        content.set(courseId(), c);
      } catch { c = c || {state: 'unavailable', jobs: [], scripts: [], variants: []}; }
    }
    return new Set((c.scripts || []).filter(s => s.kind === kind).map(s => s.id));
  }

  /** Saved scripts of *kind* that no job has rendered yet, newest first. The dropdown is gone,
   *  but a script the tutor already wrote must not become unreachable: the dialog offers the
   *  newest one for review instead of silently ignoring it. */
  function unrenderedScripts(kind) {
    const c = content.get(courseId());
    const used = new Set((c?.jobs || []).map(j => j.script_id));
    return (c?.scripts || []).filter(s => s.kind === kind && !used.has(s.id))
      .sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)));
  }

  /** Poll GET courses/<id>/content every 2s (at most ~120s) for a script of this kind whose id
   *  was not in *seen*. Stops as soon as the dialog closes, and never invents a script. */
  async function waitForNewScript(kind, seen, isClosed, sleep) {
    for (let i = 0; i < SCRIPT_POLL_TRIES; i++) {
      await sleep(SCRIPT_POLL_MS);
      if (isClosed() || disposed) return null;
      let fresh;
      try { fresh = normalizeContent(await api.get(api.paths.content(courseId()))); }
      catch { continue; }
      if (isClosed() || disposed) return null;
      content.set(courseId(), {state: 'ready', ...fresh});
      const hit = fresh.scripts.filter(s => s.kind === kind && !seen.has(s.id))
        .sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)));
      if (hit.length) return hit[0];
    }
    return null;
  }

  /** One saved script's words, read from the route that serves them. Null when the answer is not
   *  the script that was asked for, so a mismatched answer is never shown as if it were. */
  async function readScript(row, kind) {
    try {
      const raw = await api.get(api.paths.contentScript(courseId(), row.id));
      if (!raw || String(raw.script_id || '') !== row.id) return null;
      const got = text(raw.kind) || kind;
      if (got !== kind) return null;
      const payload = raw.payload && typeof raw.payload === 'object' ? raw.payload : {};
      return {id: row.id, kind: got, title: plainTitle(text(raw.title) || row.title, 'Untitled script'),
              payload, words: scriptPreview(got, payload)};
    } catch { return null; }
  }

  /** The whole flow, in one dialog: scope + brief -> the tutor writes -> preview -> approve, or
   *  ask for a change and poll for the rewrite. */
  async function openScriptFlow(b) {
    if (!tables) await loadTables();
    const kind = b.words.kind;
    const start = partNow();
    const state = {scope: start?.scope || 'course', label: start?.label || '', script: null,
                   pending: false, closed: false};
    const topic = () => (state.scope === 'course' ? focusTitle() : (state.label || focusTitle()));

    // The part of the course is ONE line until the learner asks to change it: the guide can have
    // twenty-odd sections, and showing every one up front buried the brief and the button.
    const scopeBox = h('div', {class: 'lh-stack', hidden: true, dataset: {part: 'studio-script-scopes'},
      style: {marginTop: '6px'}});
    const scopeSummary = h('span', {class: 'lh-small', dataset: {part: 'studio-script-scope-summary'}});
    const scopeToggle = button('Change', {onClick: () => {
      scopeBox.hidden = !scopeBox.hidden;
      if (!scopeBox.hidden) scopeBox.scrollIntoView?.({block: 'nearest'});
    }});
    const promptId = uid('lh-script-prompt');
    const prompt = h('textarea', {id: promptId, class: 'lh-input', rows: 3, value: picks.focus || '',
      attrs: {maxlength: '1000', placeholder: 'Say what it should cover, or what to focus on.'}});
    prompt.dataset.part = 'studio-script-prompt';
    const statusLine = h('p', {class: 'lh-small', dataset: {part: 'studio-script-status'},
      attrs: {role: 'status', 'aria-live': 'polite'}});
    // A tutor turn can stop on the host's own tool-approval gate (resume_learning,
    // search_course_sources, save_content_script). Without this the flow looks stalled for three
    // minutes and the host then declines the tools. The approval is answered HERE, on the same
    // session the Tutor view answers, so the learner never has to leave the flow.
    const approvalText = h('span', {class: 'lh-small'});
    const approvalApprove = button('Approve', {primary: true, onClick: () => decideApproval('approved')});
    const approvalDeny = button('Decline', {onClick: () => decideApproval('rejected')});
    const approvalBox = h('div', {class: 'lh-banner', hidden: true, dataset: {part: 'studio-script-approval'},
      attrs: {role: 'alert'}},
      h('div', {class: 'lh-stack'}, approvalText, h('div', {class: 'lh-row'}, approvalApprove, approvalDeny)));
    async function decideApproval(decision) {
      const s = sessionNow();
      if (!s || typeof s.decideApproval !== 'function') return;
      approvalApprove.disabled = approvalDeny.disabled = true;
      try { await s.decideApproval(decision); } catch { /* the status line reports the next state */ }
      paintApproval();
    }
    function paintApproval() {
      const a = sessionState()?.approval;
      approvalBox.hidden = !a;
      if (!a) return;
      const input = typeof a.toolInput === 'string' ? a.toolInput.replace(/\s+/g, ' ').trim() : '';
      approvalText.textContent = `Your tutor is waiting for your approval to use ${a.tool || 'a tool'}.`
        + (input ? ` ${input.slice(0, 160)}` : '');
      approvalApprove.disabled = approvalDeny.disabled = false;
    }
    // ---- which model writes THIS script -----------------------------------------------------
    // The top Model row is the course conversation's switch; this is the same switch at the point
    // of use, so a creation never silently inherits "Qwen Flash because it was the default". The
    // list comes from the host through the session -- never a copy composed here.
    // One switch at a time: the host resets the session per switch, and a second pick while
    // the first is still being recorded could leave the saved choice different from the slot.
    let switching = false;
    const flowModelMenu = createModelMenu({kicker: 'Model', part: 'studio-script-model',
      label: 'The model that writes this script',
      onOpen: () => { const s = sessionNow(); if (s && typeof s.loadModels === 'function') s.loadModels().then(paintModel); },
      onPick: id => {
        if (switching) return;
        const s = sessionNow();
        if (!s || typeof s.setModel !== 'function') return;
        switching = true; paintModel();
        Promise.resolve(s.setModel(id || null)).catch(() => null)
          .finally(() => { switching = false; paintModel(); });
      }});
    const flowModelNote = h('span', {class: 'lh-small', dataset: {part: 'studio-script-model-note'}});
    const flowModelRow = h('div', {class: 'lh-customize-row', hidden: true, dataset: {part: 'studio-script-model-row'}},
      h('span', {class: 'lh-small', text: 'Written by'}), h('div', null, flowModelMenu.el, flowModelNote));

    /** Paint the dialog's model picker from the live session state. */
    function paintModel() {
      const s = sessionState();
      if (!s || !s.model || !Array.isArray(s.models)) { flowModelRow.hidden = true; return; }
      flowModelRow.hidden = false;
      const {items, value} = modelItems(s);
      const busy = typeof session.busy === 'function' ? !!session.busy() : false;
      flowModelMenu.update({items, value, state: s.modelsState, disabled: !!s.modelBusy || busy || state.pending || switching,
        reason: s.modelBusy || switching ? 'Switching the model…' : busy ? 'Wait for the tutor to finish, then change it.' : '',
        note: s.modelBusy || switching ? 'Switching…' : s.modelsState === 'loading' ? 'Loading the models KiroCrew offers…'
          : s.modelsState === 'error' || s.modelsState === 'unavailable' ? 'The model list could not be loaded; the current model will be used.' : ''});
      const listFailed = s.modelsState === 'error' || s.modelsState === 'unavailable';
      flowModelNote.textContent = s.modelBusy || switching ? 'Switching…'
        : `This script will be written by ${modelLabel(s)}.`
          + (listFailed ? ' The model list could not be loaded; the current model will be used.' : '');
    }

    /** Wait until a model switch has settled, so the request cannot race the switch. */
    async function settleModel() {
      for (let i = 0; i < 40; i++) {
        const st = sessionState() || {};
        if (!st.modelBusy && !switching) return true;
        await new Promise(resolve => win().setTimeout(resolve, 250));
        if (state.closed) return false;
      }
      return false;
    }
    const titleEl = h('h3');
    const metaEl = h('p', {class: 'lh-small', dataset: {part: 'studio-script-meta'}});
    const textEl = h('pre', {dataset: {part: 'studio-script-text'},
      style: {whiteSpace: 'pre-wrap', margin: '0', font: 'inherit', maxHeight: '42svh', overflow: 'auto'}});
    const changeId = uid('lh-script-change');
    const changeArea = h('textarea', {id: changeId, class: 'lh-input', rows: 2,
      attrs: {maxlength: '1000', placeholder: 'What should the tutor change?'}});
    changeArea.dataset.part = 'studio-script-change';
    const changeRow = h('div', {hidden: true, dataset: {part: 'studio-script-change-row'}},
      h('label', {class: 'lh-small', attrs: {for: changeId}, text: 'What should change?'}), changeArea);
    // An earlier saved script is still reachable without a selector: one button naming it.
    const earlier = unrenderedScripts(kind)[0];
    const earlierBox = h('div', {class: 'lh-row', hidden: !earlier, dataset: {part: 'studio-script-earlier'}},
      earlier ? h('span', {class: 'lh-small', text: `Your tutor already wrote "${earlier.title}".`}) : null,
      earlier ? button('Review it', {onClick: () => useEarlier(earlier)}) : null,
      earlier ? h('span', {class: 'lh-small', text: 'Or write a new one below.'}) : null);

    async function useEarlier(row) {
      if (state.pending) return;
      setStatus('Reading the script your tutor saved…');
      const script = await readScript(row, kind);
      if (state.closed) return;
      if (!script) { setStatus('That saved script could not be read. Write a new one below.'); return; }
      state.script = script;
      paintScript();
      setStatus('This is what your tutor wrote. Nothing is made until you approve it.');
    }

    const previewBox = h('div', {hidden: true, dataset: {part: 'studio-script-preview'}},
      titleEl,
      metaEl,
      h('p', {class: 'lh-small', text: 'This is what your tutor wrote. Nothing is made until you approve it.'}),
      textEl, changeRow);
    const writeBtn = button('Write the script', {primary: true, onClick: () => writeScript()});
    writeBtn.dataset.part = 'studio-script-write';
    const approveBtn = button('Approve & generate', {primary: true, onClick: () => approve()});
    approveBtn.dataset.part = 'studio-script-approve';
    const changeBtn = button('Ask for a change', {onClick: () => { changeRow.hidden = false; changeArea.focus(); }});
    changeBtn.dataset.part = 'studio-script-change-open';
    const sendChangeBtn = button('Send the change', {primary: true, onClick: () => sendChange()});
    sendChangeBtn.dataset.part = 'studio-script-change-send';
    changeRow.appendChild(h('div', {class: 'lh-row'}, sendChangeBtn));
    previewBox.appendChild(h('div', {class: 'lh-row'}, approveBtn, changeBtn));

    const setStatus = words => { statusLine.textContent = words; };
    const drawWrite = () => { writeBtn.disabled = state.pending; sendChangeBtn.disabled = state.pending; paintModel(); };
    const paintScript = () => {
      const script = state.script;
      if (!script) { previewBox.hidden = true; return; }
      previewBox.hidden = false;
      titleEl.textContent = script.title;
      metaEl.textContent = state.writtenBy ? `Written by ${state.writtenBy}.` : '';
      textEl.textContent = script.words || 'The tutor saved this script, but it has no words this studio can read.';
      changeRow.hidden = true;
      changeArea.value = '';
    };

    /** The scope chips: the whole course, then the guide's own units and sections. Every value is
     *  a practice scope string, so the brief and the practice vocabulary name the same part. */
    const drawScopes = () => {
      const chips = [];
      const pick = (label, scope, name) => {
        const el = button(label, {onClick: () => {
          state.scope = scope; state.label = name; drawScopes(); scopeBox.hidden = true;
        }});
        el.dataset.part = 'studio-script-scope';
        el.dataset.scope = scope;
        el.setAttribute('aria-pressed', String(state.scope === scope));
        chips.push(el);
        return el;
      };
      chips.push(pick('The whole course', 'course', ''));
      for (const unit of parts?.units || []) {
        const whole = pick('Whole unit', `unit:${unit.id}`, unit.label);
        chips.push(h('div', {class: 'lh-stack', style: {marginTop: '10px'}},
          h('div', {class: 'lh-row'},
            h('span', {class: 'lh-small', style: {fontWeight: '650'}, text: `Unit · ${unit.label}`}),
            whole),
          h('div', {class: 'lh-picks'}, unit.sections.map(section => pick(section.label, `section:${section.id}`, section.label)))));
      }
      replace(scopeBox, chips);
      scopeSummary.textContent = state.scope === 'course' ? 'The whole course' : (state.label || 'The whole course');
    };
    drawScopes();

    let timer = 0, wake = null;
    const sleep = ms => new Promise(resolve => {
      wake = resolve;
      timer = win().setTimeout(() => { wake = null; resolve(); }, ms);
    });

    async function writeScript() {
      if (state.pending) return;
      state.pending = true; state.script = null; previewBox.hidden = true; drawWrite();
      setStatus('Opening the tutor…');
      // The session is bound only when the Tutor (or an earlier create) opened it. A fresh page
      // that lands straight in the studio has no slot to send to -- bind once, exactly as the
      // Tutor does, before deciding a request cannot go out.
      const slot = await slotNow();
      if (state.closed) return;
      if (!slot) {
        state.pending = false; drawWrite();
        setStatus("Nothing was sent: this course's tutor conversation is not open. Open the Tutor once, then write the script here.");
        return;
      }
      setStatus('Your tutor is writing…');
      if (!(await settleModel())) {
        state.pending = false; drawWrite();
        setStatus('The model switch has not finished. Wait a moment, then write the script again.');
        return;
      }
      // Snapshot BEFORE anything goes out: only an id that was not here can be the new script.
      const seen = await scriptIds(kind);
      if (state.closed) return;
      const request = scriptBrief(b.backend, {title: topic(), scope: state.scope, label: state.label,
                                              brief: prompt.value}, picks, tables || {});
      const hand = await handOver(request);
      if (state.closed) return;
      if (!hand.sent && !hand.filled) {
        state.pending = false; drawWrite();
        setStatus("Nothing was sent: this course's tutor conversation is not open. Open the Tutor and press Send.");
        return;
      }
      setStatus(hand.sent ? 'Sent — waiting for the tutor. Your tutor is writing…'
        : 'Not sent yet: open the Tutor and press Send — the request is in its message box. Your tutor is writing…');
      const found = await waitForNewScript(kind, seen, () => state.closed, sleep);
      if (state.closed) return;
      state.pending = false; drawWrite();
      if (!found) {
        setStatus('No new script has appeared yet. If your tutor is still writing, leave this open; otherwise open the Tutor and press Send.');
        return;
      }
      const script = await readScript(found, kind);
      if (state.closed) return;
      if (!script) {
        setStatus('The tutor saved a script, but its words could not be read. Open the Tutor and ask it to save it again.');
        return;
      }
      state.script = script;
      state.writtenBy = modelLabel(sessionState());
      paintScript();
      setStatus('Your tutor has written it. Read it, then approve it or ask for a change.');
    }

    async function sendChange() {
      const note = changeArea.value.trim();
      if (!note || state.pending || !state.script) return;
      state.pending = true; drawWrite();
      setStatus('Opening the tutor…');
      const slot = await slotNow();
      if (state.closed) return;
      if (!slot) {
        state.pending = false; drawWrite();
        setStatus("Nothing was sent: this course's tutor conversation is not open. Open the Tutor once, then ask for the change here.");
        return;
      }
      if (!(await settleModel())) {
        state.pending = false; drawWrite();
        setStatus('The model switch has not finished. Wait a moment, then ask for the change again.');
        return;
      }
      const current = state.script;
      setStatus('Your tutor is rewriting it…');
      const seen = await scriptIds(kind);
      if (state.closed) return;
      const request = `Please revise the ${b.words.script.replace(/^an? /, '')} you saved for "${current.title}". ${note}`
        + ` Then save the revised script with save_content_script (kind "${kind}"), so I can approve it in the Content studio.`;
      const hand = await handOver(request);
      if (state.closed) return;
      if (!hand.sent && !hand.filled) {
        state.pending = false; drawWrite();
        setStatus("Nothing was sent: this course's tutor conversation is not open. Open the Tutor and press Send.");
        return;
      }
      setStatus(hand.sent ? 'Sent — waiting for the tutor. Your tutor is rewriting it…'
        : 'Not sent yet: open the Tutor and press Send — the request is in its message box. Your tutor is rewriting it…');
      const found = await waitForNewScript(kind, seen, () => state.closed, sleep);
      if (state.closed) return;
      state.pending = false; drawWrite();
      if (!found) {
        setStatus('No new script has appeared yet. If your tutor is still writing, leave this open; otherwise open the Tutor and press Send.');
        return;
      }
      const script = await readScript(found, kind);
      if (state.closed) return;
      if (!script) {
        setStatus('The tutor saved a script, but its words could not be read. Open the Tutor and ask it to save it again.');
        return;
      }
      state.script = script;
      state.writtenBy = modelLabel(sessionState());
      paintScript();
      setStatus('Your tutor has rewritten it. Read it, then approve it or ask for another change.');
    }

    async function approve() {
      if (!state.script || state.pending) return;
      const script = state.script;
      const ok = await generate(b, script.id);
      if (ok && !state.closed) handle.close('made');
    }

    const handle = ctx.dialog({
      title: `Write ${b.words.script}`,
      className: 'lh-script-dialog',
      body: h('div', {class: 'lh-stack'},
        h('p', {class: 'lh-small', text: `Your tutor writes ${b.words.script} from your course sources. You read it here before anything is made.`}),
        h('div', {class: 'lh-customize-row'},
          h('span', {class: 'lh-small', text: 'Part of the course'}),
          h('div', null,
            h('div', {class: 'lh-row'}, scopeSummary, scopeToggle),
            scopeBox,
            h('span', {class: 'lh-small', dataset: {part: 'studio-script-scope-note'},
                       text: start ? `The section you are reading: ${start.label}.` : 'No part of the guide is selected, so this starts as the whole course.'}))),
        flowModelRow,
        h('label', {class: 'lh-small', attrs: {for: promptId}, text: 'What should it cover or focus on?'}),
        prompt,
        earlierBox,
        h('div', {class: 'lh-row'}, writeBtn,
          h('span', {class: 'lh-small', dataset: {part: 'studio-script-picks'},
                     text: `Length and style: ${picksSummary(kind)}. Change them with Customize on this maker.`})),
        approvalBox,
        statusLine,
        previewBox),
      actions: [{label: 'Close', value: null}],
    });
    handle.dialog.dataset.part = 'studio-script-dialog';
    // Start at the top: the flow reads scope -> brief -> write, and a taller guide can otherwise
    // open scrolled to whatever the dialog focused.
    const bodyEl = handle.dialog.querySelector('.lh-dlg-body');
    if (bodyEl) bodyEl.scrollTop = 0;
    paintModel();
    paintApproval();
    // The picker needs the course conversation's own model list. Binding here is the same one-time
    // bind the Tutor does, so the dialog can offer a choice even when the learner never opened it.
    (async () => {
      const slot = await slotNow();
      if (state.closed || !slot) return;
      const s = sessionNow();
      if (s && typeof s.loadModels === 'function') { try { await s.loadModels(); } catch { /* the note says so */ } }
      if (!state.closed) paintModel();
    })();
    const approvalTimer = win().setInterval(paintApproval, 1200);
    // Closing the dialog must also wake a poll that is waiting, so a closed flow leaves nothing
    // ticking and cannot paint into a dialog that is gone.
    handle.done.then(() => {
      state.closed = true;
      win().clearTimeout(timer);
      win().clearInterval(approvalTimer);
      if (wake) { const resume = wake; wake = null; resume(); }
    });
    drawWrite();
  }

  /** One line saying what the next brief will ask for, so the choice is never invisible. */
  function picksSummary(kind) {
    const size = tables?.lengths?.[picks.length]?.label;
    const chosen = usableStyles(kind);
    const labels = chosen.slice(0, 2).map(key => tables?.styles?.[key]?.label || key).join(' + ');
    const more = chosen.length > 2 ? ` +${chosen.length - 2}` : '';
    const look = kind === 'image-brief' ? (tables?.generator_presets?.image_styles?.[picks.look]?.label || '') : '';
    return [size || 'Medium', (labels + more), look, picks.focus ? 'with a focus' : ''].filter(Boolean).join(' · ');
  }

  /** The styles this maker can actually use, in the table's own order. */
  function usableStyles(kind) {
    const scriptKind = kind === 'narrated-slides' ? 'slides' : kind;
    return (picks.styles || []).filter(key => (tables?.styles?.[key]?.kinds || []).includes(scriptKind));
  }

  function customizeButton(b) {
    const el = button(`Customize · ${picksSummary(b.words.kind)}`, {onClick: () => openCustomize(b)});
    el.dataset.part = 'customize';
    return el;
  }

  /** Paint the pre-generation choices -- length, styles (several at once), the picture's look and
   *  what to focus on -- into *box*. The draft is edited in place; everything comes from the
   *  server's tables, so no choice here can name something the backend does not know. */
  function paintCustomize(box, b, draft) {
    const scriptKind = b.words.kind === 'narrated-slides' ? 'slides' : b.words.kind;
    const maxStyles = tables?.defaults?.max_styles || 3;
    const toggle = (key) => {
      const at = draft.styles.indexOf(key);
      if (at >= 0) draft.styles.splice(at, 1);
      else if (draft.styles.length < maxStyles) draft.styles.push(key);
      drawBox();
    };
    const drawBox = () => {
      const usable = key => (tables?.styles?.[key]?.kinds || []).includes(scriptKind);
      draft.styles = draft.styles.filter(usable);          // a maker that cannot use it must not keep it
      const lengthRow = Object.values(tables?.lengths || {}).some(row => row.sentences?.[scriptKind])
        ? h('div', {class: 'lh-customize-row'}, h('span', {class: 'lh-small', text: 'Length'}),
            h('div', null,
              h('div', {class: 'lh-picks'}, Object.entries(tables?.lengths || {}).map(([key, row]) =>
                pickButton(row.label, key === draft.length, () => { draft.length = key; drawBox(); }, row.blurb,
                           row.sentences?.[scriptKind]))),
              // How long each choice actually is, in minutes, from the server's own word budget -- so
              // the estimate shown here and the sentence the tutor is handed cannot disagree.
              h('span', {class: 'lh-small', dataset: {part: 'length-minutes'},
                         text: Object.entries(tables?.lengths || {}).map(([, row]) => {
                           const m = row.minutes?.[scriptKind];
                           return m && m.length === 2 ? `${row.label}: about ${m[0]} to ${m[1]} min` : '';
                         }).filter(Boolean).join(' · ')})))
        : null;   // a kind this table says nothing about (a picture) gets no Length row
      // Only what the picker OFFERS. The always-on methods are already in every brief, and the rest
      // are kept for existing "explain it differently" links -- showing all fifteen asked a learner
      // to design their own lesson before they had seen one.
      const usableStyles = Object.entries(tables?.styles || {})
        .filter(([key, row]) => usable(key) && row.picker !== false);
      const stylePicks = usableStyles.length
        ? h('div', {class: 'lh-picks'}, [
            ...usableStyles.map(([key, row]) => pickButton(row.label, draft.styles.includes(key),
                                                           () => toggle(key), row.blurb, row.brief)),
            // One chip clears the choice, so "no style" is as easy as any style.
            pickButton('None', draft.styles.length === 0, () => { draft.styles = []; drawBox(); },
                       'No style: plain exposition.'),
          ])
        : null;
      // The look of a picture: the one preset the image maker has, from the server's table. A kind
      // with no looks simply shows no row, so this never invents a choice.
      const looks = Object.entries(tables?.generator_presets?.image_styles || {});
      const lookRow = (scriptKind === 'image-brief' && looks.length)
        ? h('div', {class: 'lh-customize-row'}, h('span', {class: 'lh-small', text: 'Look'}),
            h('div', {class: 'lh-picks'}, [
              ...looks.map(([key, row]) => pickButton(row.label, key === draft.look,
                                                      () => { draft.look = key; drawBox(); }, row.blurb, row.prompt)),
              pickButton('None', !draft.look, () => { draft.look = ''; drawBox(); },
                         'No look: the plain explainer illustration.'),
            ]))
        : null;
      const full = draft.styles.length >= maxStyles;
      const focus = h('input', {type: 'text', class: 'lh-input', value: draft.focus,
                                attrs: {maxlength: '500', 'aria-label': 'What should it focus on?',
                                        placeholder: 'What should it focus on?'}});
      focus.dataset.part = 'customize-focus';
      focus.addEventListener('input', () => { draft.focus = focus.value.trim(); });
      // Only what actually travels as a choice. An always-on method is in every brief already, so
      // listing it here would promise the learner a style they did not ask for and cannot remove.
      const chosen = tables?.styles
        ? draft.styles.filter(key => !tables.styles[key]?.always)
          .map(key => tables.styles[key]?.label).filter(Boolean)
        : [];
      replace(box,
        tablesError
          ? h('p', {class: 'lh-small', dataset: {part: 'customize-note'},
                    text: `The choices could not be loaded (${tablesError}), so the brief stays as it was.`})
          : h('p', {class: 'lh-small', text: 'Before anything is written: how long it should be, how it should teach, and what to focus on. Several styles can be combined.'}),
        // Say what every brief already carries, so a learner never picks a chip to *get* something
        // they already have -- and never worries they missed one. Kept beside `heard`, the string
        // that actually asks for it, so the claim and the wording live together.
        tablesError ? null : (scriptKind === 'narration'
          ? h('p', {class: 'lh-small', dataset: {part: 'customize-included'},
                    text: 'Already in every narration brief: signposting for each scene, one everyday picture for the hardest idea, and delivery variety. The styles below add to that; none of them is needed for a good script.'})
          : null),
        tablesError ? null : lengthRow,
        tablesError ? null : (stylePicks
          ? h('div', {class: 'lh-customize-row'},
              h('span', {class: 'lh-small', text: `Style${full ? ` (${draft.styles.length} of ${maxStyles} chosen)` : ' (choose up to ' + maxStyles + ')'}`}), stylePicks)
          : null),
        lookRow,
        h('div', {class: 'lh-customize-row'},
          h('span', {class: 'lh-small', text: 'Focus'}),
          h('div', null, focus,
            h('span', {class: 'lh-small', dataset: {part: 'customize-focus-note'},
                       text: 'Leave it empty and the brief simply asks about the topic of this card.'}))),
        h('div', {class: 'lh-customize-row'}, h('span', {class: 'lh-small', text: 'Language'}),
          h('span', {class: 'lh-small', dataset: {part: 'customize-language'}, text: languageLabel(b)})),
        h('p', {class: 'lh-small', dataset: {part: 'customize-what'},
                text: tablesError ? '' : customizeSummary({scriptKind, length: draft.length, chosen,
                                                          look: draft.look, focus: draft.focus, tables})}),
        h('p', {class: 'lh-small', dataset: {part: 'customize-note'},
                text: 'Keep for later sends nothing: these choices are remembered for the next brief.'}));
    };
    drawBox();
  }

  /** The Customize dialog. Its primary action keeps the flow honest: it saves the choices and
   *  opens the one script bridge (write -> read -> approve), rather than sending a brief that
   *  would produce a script nobody reviewed. */
  async function openCustomize(b) {
    if (!tables) await loadTables();
    const draft = {length: picks.length, styles: [...(picks.styles || [])], focus: picks.focus,
                   look: picks.look || ''};
    const box = h('div', {class: 'lh-customize', dataset: {part: 'customize'}});
    paintCustomize(box, b, draft);
    const handle = ctx.dialog({
      title: `Customize ${b.words.title.toLowerCase()}`,
      body: box,
      className: 'lh-customize-dialog',
      actions: [
        {label: 'Keep for later', value: 'later'},
        {label: 'Write the script', value: 'write', primary: true},
      ],
    });
    const answer = await handle.done;
    if (answer !== 'write' && answer !== 'later') return;      // cancelled: change nothing
    picks.length = draft.length; picks.styles = [...draft.styles]; picks.focus = draft.focus;
    picks.look = draft.look;
    await rememberPicks();
    if (answer === 'write') openScriptFlow(b);
    render();
  }

  /** Write the choices back to the app's own settings, so they are remembered. A failure here is
   *  reported and nothing else changes: the brief still goes with what is on screen. */
  async function rememberPicks() {
    try {
      const saved = await api.post(api.paths.contentSettings(),
                                   {create: {length: picks.length, styles: picks.styles, focus: picks.focus,
                                             image_style: picks.look || ''}});
      if (saved?.settings?.create) picks.saved = true;
      tablesError = '';
    } catch (error) {
      tablesError = friendlyError(error);
    }
  }

  function pickButton(label, on, pick, blurb, brief) {
    // Never the primary style: a chosen pick is shown by its own pressed state, so the label stays
    // readable whatever the theme does with a primary button.
    const el = button(label, {title: [blurb, brief].filter(Boolean).join(' — '), onClick: pick});
    el.dataset.pick = label;
    el.setAttribute('aria-pressed', String(on));
    return el;
  }

  function languageLabel(b) {
    const language = ['german', 'german-c1'].includes(courseId()) ? 'German' : 'English';
    const voices = b?.words?.kind === 'podcast' ? 'two voices' : 'one voice';
    return `${voices} · ${language}, from the course`;
  }

  function render() { if (!disposed && ready()) keepFocus(el, draw); }
  function draw() {
    if (disposed || !ready()) return;
    bindSession();
    const c = content.get(courseId());
    if (!c) { loadContent(courseId()); return; }
    const head = [h('h2', {id: ids.head, text: 'Content studio'}),
      h('p', {class: 'lh-small', text: 'Make listening, picture and video material for this course. Everything new is a candidate until you review it in Owner tools.'})];
    if (!backends && backendsError) {
      replace(intro, head, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'studio-error'}},
        h('div', null, h('p', {text: `The content makers could not be checked. ${backendsError}`}), button('Try again', {icon: 'retry', onClick: () => { backendsError = ''; loadBackends(); }}))));
    } else if (!backends) {
      replace(intro, head, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Checking the content makers'}}, h('span'), h('span'), h('span')));
    } else {
      renderModel();
      replace(intro, head, modelRow,
        c.state === 'unavailable' ? h('p', {class: 'lh-small', text: 'Your saved scripts could not load just now. You can still write a new script with your tutor here.'}) : null,
        h('ul', {class: 'lh-studio', dataset: {part: 'backends'}}, backends.map(b => row(b))));
      consumeStudioIntent();
    }
    const variant = backends?.find(b => b.backend === 'variant');
    const title = focusTitle();
    replace(stylesCard, h('h2', {id: ids.styles, text: 'Explain it differently'}),
      h('p', {class: 'lh-small', text: `Pick a style for "${title}". Your tutor writes it from your sources and links it to the original. The request goes into the tutor box so you can read it before sending.`}),
      h('div', {class: 'lh-row', attrs: {role: 'group', 'aria-label': 'Explanation styles'}, dataset: {part: 'style-buttons'}},
        STYLES.map(s => { const b = button(s.label, {onClick: () => askTutor(ctx, courseId(), variantRequest(title, s))}); b.dataset.style = s.id; b.disabled = !!variant && variant.state !== 'ready'; return b; })),
      c.variants.length ? h('p', {class: 'lh-small', text: `${c.variants.length} ${c.variants.length === 1 ? 'explanation has' : 'explanations have'} a different-style version already.`}) : null);
    const jobs = c.jobs.slice(0, 12);
    replace(jobsCard, h('h2', {id: ids.jobs, text: 'Made for this course'}),
      jobs.length ? h('ul', {class: 'lh-sets', dataset: {part: 'job-list'}}, jobs.map(j => {
        const [label, tone] = JOB_WORDS[j.status === 'completed' && j.reviewed ? 'reviewed' : (j.status === 'completed' && j.rejected ? 'rejected' : j.status)];
        return h('li', {dataset: {job: j.job_id, status: j.status}},
          h('div', {class: 'lh-row lh-between'}, h('strong', {text: jobTitle(j, c.scripts)}), h('span', {class: `lh-badge lh-pill ${tone}`, text: label})),
          j.status === 'queued' || j.status === 'running'
            ? h('p', {class: 'lh-small', dataset: {part: 'job-elapsed', label,
                since: String(Date.parse(j.created_at) || Date.now())}, text: label}) : null,
          j.status === 'completed' && !j.reviewed && !j.rejected ? h('p', {class: 'lh-small', text: CANDIDATE_TEXT}) : null,
          j.status === 'failed' ? h('p', {class: 'lh-small', text: 'It stopped before the end. Check the maker above, then generate it again.'}) : null,
          j.status === 'completed' ? button('Open in Library', {icon: 'library', onClick: () => navigate({view: 'library'})}) : null);
      })) : h('p', {class: 'lh-small', text: 'Nothing made yet. Generated items appear here and in the Library.'}));
    drawMakes();
    schedule();
  }

  /** One live "m:ss" clock per queued/running job, ticked from the job's own created_at. A
   *  status word alone left the learner unable to tell a stalled job from a working one; this
   *  is the same anchor-and-tick shape the study timer uses. */
  function paintElapsed() {
    for (const node of el.querySelectorAll('[data-part="job-elapsed"]')) {
      const since = Number(node.dataset.since) || 0;
      if (!since) continue;
      const clock = formatClock(Math.max(0, Math.floor((Date.now() - since) / 1000)));
      node.textContent = node.dataset.label ? `${node.dataset.label} · ${clock}` : clock;
    }
  }
  function setElapsed(on) {
    win().clearInterval(elapsedTick);
    elapsedTick = 0;
    if (!on) return;
    paintElapsed();
    elapsedTick = win().setInterval(paintElapsed, 1000);
  }

  function schedule() {
    win().clearTimeout(poll);
    const c = content.get(courseId());
    const live = (c?.jobs || []).some(j => j.status === 'queued' || j.status === 'running');
    if (live && store.get().route.view === 'studio') poll = win().setTimeout(async () => { await pollJobs(); schedule(); }, POLL_MS);
    setElapsed(!!live);
  }

  const off = store.subscribe((s, prev) => {
    if (s.course !== prev.course || s.route !== prev.route) {
      if (s.route.view === 'studio' && prev.route.view !== 'studio') { loadBackends(); if (s.course.id) loadContent(s.course.id, {quiet: true}); }
      // Another course: its guide is a different tree, so nothing about the last one is kept.
      if (s.course.id !== prev.course.id) { parts = null; loadParts(); }
      render();
    }
  });
  loadBackends();
  loadTables();          // the remembered length/styles/focus, shown on the rows once they arrive
  loadParts();           // which part of the course the makes can come from
  render();
  return () => { disposed = true; win().clearTimeout(poll); win().clearInterval(elapsedTick); off();
    if (offSession) offSession(); modelMenu.destroy(); };
}
