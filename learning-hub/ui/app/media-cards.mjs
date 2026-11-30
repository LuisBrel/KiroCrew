/** Chat cards for what the learner creates from the tutor's Create button (R16 H2).
 * One card per creation (backend/create_resources.py view): a picture with an
 * "Open larger" viewer, an audio player with a transcript toggle (the podcast names
 * both speakers), a video player with captions, an A4 diagram, or a deck card that opens
 * the shared flashcard / quiz dialog. Every card shows its job state (waiting for the
 * tutor, queued, being made, ready, failed with the reason) and, when a maker is not on
 * this computer, says so with B2's own detail and fix. Nothing is ever shown as made
 * when it was not. Text goes in through textContent / setAttribute only; a diagram's
 * SVG goes through render-client's sanitize first. CSS is one adopted stylesheet over
 * lh.css's theme variables, so light and dark both work. The step-by-step explainer
 * (R17 K8) is made on this computer from the study guide: one frame per step with
 * Previous / Play / Next, or a static numbered list when motion is reduced. Its own frames
 * can also be encoded into one mp4 -- the card then plays that file, and says
 * plainly what the file is: the road map and each step's caption, with the exact equations
 * left in the card. */
import {append, h, replace, button, uid} from './dom.mjs';
import {contentFileUrl, fixLine} from './content-studio.mjs';
import {sanitize, ensureStyles as ensureReaderStyles} from './render-client.mjs';
import {API_BASE, friendlyError} from './api.mjs';

export const CREATE_KINDS = Object.freeze(['image', 'diagram', 'narration', 'podcast', 'video', 'explainer', 'flashcards', 'quiz']);

export const KIND_WORDS = Object.freeze({
  image: {label: 'Image', title: 'Picture', what: 'A picture of the idea, drawn by the Qwen-Image model (Pruna build) on your Mac.'},
  diagram: {label: 'Diagram', title: 'Diagram', what: 'Your tutor sketches it; the study guide’s diagram engine draws it.'},
  narration: {label: 'Narration', title: 'Narration', what: 'Your tutor writes a short script and it is read aloud.'},
  podcast: {label: 'Podcast (2 voices)', title: 'Podcast · two voices', what: 'Two voices talk the idea through, from a script your tutor writes.'},
  video: {label: 'Video explainer', title: 'Video explainer', what: 'Narrated slides from a script your tutor writes (not generated video).'},
  explainer: {label: 'Step-by-step explainer', title: 'Step-by-step explainer', what: 'The section’s worked example, one step at a time. Made here; no maker needed.'},
  flashcards: {label: 'Flashcards', title: 'Flashcards', what: 'Cards from the study guide, or written by your tutor for your focus.'},
  quiz: {label: 'Quiz', title: 'Quiz', what: 'Questions from the study guide, or written by your tutor for your focus.'},
});

/** state -> [pill words, tone class]. */
export const STATE_WORDS = Object.freeze({
  waiting: ['Waiting for your tutor', 'lh-tone-accent'], queued: ['Queued', 'lh-pill-grey'], running: ['Being made', 'lh-tone-accent'],
  done: ['Ready', 'lh-tone-success'], failed: ['Failed', 'lh-tone-danger'], unavailable: ['Not installed on this computer', 'lh-tone-warning'],
});
/** Why a maker is unavailable, from B2's backend state. */
export const UNAVAILABLE_WORDS = Object.freeze({
  'not-installed': 'Not installed on this computer', 'unsupported-platform': 'Not installed on this computer',
  'not-configured': 'Not set up on this computer', error: 'Not working on this computer right now',
});
const STATES = new Set(Object.keys(STATE_WORDS));
const ROLES = new Set(['audio', 'subtitles', 'transcript', 'image', 'video', 'cues', 'prompt', 'manifest', 'receipt']);
const CREATION_ID = /^cc-[0-9a-f]{24}$/;
const COURSE_ID = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/;
const JOB_ID = /^cg-[0-9a-f]{24}$/;
const SET_ID = /^ps-[0-9a-f]{20}$/;
const text = (v, max = 2000) => (typeof v === 'string' ? v.slice(0, max) : '');

/** The explainer's rendered file as the server answered it (create_resources.video_view):
 *  null when there is none, else what is on disk plus whatever the render's own manifest
 *  says. Both halves are checked, so a card can only ever show a file it was told exists. */
function normalizeExplainerVideo(raw) {
  if (!raw || typeof raw !== 'object' || typeof raw.file !== 'string' || !raw.file) return null;
  const whole = v => (Number.isInteger(v) && v >= 0 ? v : null);
  const size = Number.isFinite(raw.bytes) && raw.bytes >= 0 ? raw.bytes : 0;
  return {
    file: text(raw.file, 200), bytes: size,
    steps: whole(raw.steps), secondsEach: Number.isFinite(raw.seconds_each) ? raw.seconds_each : null,
    fps: whole(raw.fps), width: whole(raw.width), height: whole(raw.height),
    duration: Number.isFinite(raw.duration) && raw.duration >= 0 ? raw.duration : null,
    equations: text(raw.equations, 300), engine: text(raw.engine, 200),
    generatedVideo: raw.generated_video === true, registeredInCatalogue: raw.registered_in_video_catalogue === true,
    reviewStatus: text(raw.review_status, 60),
  };
}

/** A creation view from the server, with every field the card reads checked. */
export function normalizeCreation(raw) {
  if (!raw || typeof raw !== 'object' || !CREATION_ID.test(String(raw.creation_id || '')) || !CREATE_KINDS.includes(raw.kind)) return null;
  const state = STATES.has(raw.state) ? raw.state : 'failed';
  return {
    id: raw.creation_id, kind: raw.kind, state, topic: text(raw.topic, 200) || 'this topic', prompt: text(raw.prompt, 500),
    courseId: COURSE_ID.test(String(raw.course_id || '')) ? raw.course_id : '',
    createdAt: text(raw.created_at, 40), waitingFor: text(raw.waiting_for, 20), backendState: text(raw.backend_state, 40),
    detail: text(raw.detail, 500), fix: text(raw.fix, 500), error: text(raw.error, 500), requestText: text(raw.request_text, 4000),
    jobId: JOB_ID.test(String(raw.job_id || '')) ? raw.job_id : null, setId: SET_ID.test(String(raw.set_id || '')) ? raw.set_id : null,
    scope: text(raw.scope, 60), roles: Array.isArray(raw.roles) ? raw.roles.filter(r => ROLES.has(r)) : [],
    alt: text(raw.alt, 500), caption: text(raw.caption, 500), transcript: text(raw.transcript, 200000), title: text(raw.title, 300),
    speakers: Array.isArray(raw.speakers) ? raw.speakers.filter(s => typeof s === 'string').slice(0, 2).map(s => s.slice(0, 40)) : [],
    language: raw.language === 'de' ? 'de' : 'en', html: typeof raw.html === 'string' ? raw.html : '',
    count: Number.isInteger(raw.count) && raw.count >= 0 ? raw.count : 0, missing: raw.missing === true,
    label: text(raw.label, 300),
    // The learner's own pre-generation choices, kept so a retry asks the same way it asked the
    // first time rather than silently falling back to no style and no length.
    styles: Array.isArray(raw.styles) ? raw.styles.filter(s => typeof s === 'string').slice(0, 3) : [],
    length: ['short', 'medium', 'long'].includes(raw.length) ? raw.length : '',
    deckSize: ['quick', 'standard', 'deep'].includes(raw.deck_size) ? raw.deck_size : '',
    frames: Array.isArray(raw.frames) ? raw.frames.filter(f => f && typeof f === 'object').slice(0, 30).map((f, i) => ({n: i + 1,
      work: typeof f.work_html === 'string' ? f.work_html : '', reason: typeof f.reason_html === 'string' ? f.reason_html : '',
      figure: typeof f.figure_html === 'string' ? f.figure_html : ''})) : [],
    // The explainer's own frames encoded into a file, when the learner has asked for it
    // (create_resources.video_view). Absent, not false, until one has been rendered.
    video: normalizeExplainerVideo(raw.video),
    questionHtml: typeof raw.question_html === 'string' ? raw.question_html : '', knownsHtml: typeof raw.knowns_html === 'string' ? raw.knowns_html : '',
    answerHtml: typeof raw.answer_html === 'string' ? raw.answer_html : '', tipHtml: typeof raw.tip_html === 'string' ? raw.tip_html : '',
    source: raw.source === 'procedure' ? 'procedure' : 'worked-example',
  };
}

const TX_CSS_ID = 'lh-tx-css';
const TX_CSS = `
.lh-tx-title { margin: 0 0 8px; font-size: 1.02rem; }
.lh-tx-scene { padding: 10px 0 2px; border-top: 1px solid var(--lh-border); }
.lh-tx-scene:first-of-type { border-top: 0; padding-top: 2px; }
.lh-tx-kicker { margin: 0; font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--lh-muted, #6b7280); }
.lh-tx-p { margin: 6px 0 0; max-width: 68ch; }
.lh-tx-turn { margin: 0 0 6px; }
.lh-tx-turn strong { margin-right: 6px; }
`;

/** Inject the transcript styles once, from whichever surface renders first. */
export function ensureTranscriptStyles(root) {
  const doc = root && (root.ownerDocument || root);
  if (!doc || !doc.head || doc.getElementById(TX_CSS_ID)) return;
  const style = doc.createElement('style');
  style.id = TX_CSS_ID;
  style.textContent = TX_CSS;
  doc.head.appendChild(style);
}

/** The podcast transcript (B2 transcript.md: "**Name:** words") as speaker turns. */
export function speakerTurns(transcript, speakers = []) {
  const out = [];
  // A transcript ends with a "---" rule followed by the artifact's own notes (its candidate
  // caveat, and how the audio was made). Those lines are not spoken, so nothing after the rule
  // may be folded into the last speaker's turn -- doing that made the closing note read as if
  // the last host had said it.
  let body = true;
  for (const raw of String(transcript || '').replace(/\r\n/g, '\n').split('\n')) {
    const line = raw.trim();
    if (line === '---') { body = false; continue; }
    if (!line || line.startsWith('#') || /^Concept:/i.test(line)) continue;
    const m = line.match(/^\*\*([^*]{1,40}):\*\*\s*(.*)$/) || line.match(/^([^:]{1,40}):\s+(.*)$/);
    if (m && (!speakers.length || speakers.includes(m[1].trim()))) out.push({speaker: m[1].trim(), text: m[2]});
    else if (body && out.length && !/^AI-written script/i.test(line)) out[out.length - 1].text += ` ${line}`;
  }
  return out;
}

const CARD_CSS = `
.lh-app .lh-mc { border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); color: var(--lh-text);
  padding: 12px 14px; margin: 6px 0; display: grid; gap: 8px; max-width: 720px; }
.lh-app .lh-mc-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; }
.lh-app .lh-mc-kind { font-size: .78rem; font-weight: 600; letter-spacing: .02em; text-transform: uppercase; color: var(--lh-muted); }
.lh-app .lh-mc-topic { font-weight: 600; overflow-wrap: anywhere; }
.lh-app .lh-mc-pill { margin-left: auto; font-size: .78rem; padding: 2px 10px; border-radius: var(--lh-r-pill); border: 1px solid currentColor; white-space: nowrap; }
.lh-app .lh-mc-pill.lh-tone-success { color: var(--lh-success); }
.lh-app .lh-mc-pill.lh-tone-danger { color: var(--lh-danger); }
.lh-app .lh-mc-pill.lh-tone-warning { color: var(--lh-warning); }
.lh-app .lh-mc-pill.lh-tone-accent { color: var(--lh-accent); }
.lh-app .lh-mc-pill.lh-pill-grey { color: var(--lh-muted); }
.lh-app .lh-mc p { margin: 0; }
.lh-app .lh-mc-small { font-size: .86rem; color: var(--lh-muted); overflow-wrap: anywhere; }
.lh-app .lh-mc-reason { color: var(--lh-danger); overflow-wrap: anywhere; }
.lh-app .lh-mc-busy { height: 4px; border-radius: 2px; background: color-mix(in srgb, var(--lh-accent) 18%, transparent); overflow: hidden; position: relative; }
.lh-app .lh-mc-busy::after { content: ''; position: absolute; inset: 0 60% 0 0; background: var(--lh-accent); border-radius: 2px; animation: lh-mc-slide 1.4s ease-in-out infinite; }
@keyframes lh-mc-slide { 0% { transform: translateX(-100%); } 100% { transform: translateX(250%); } }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-mc-busy::after { animation: none; inset: 0 40% 0 0; } }
.lh-app .lh-mc-media img { display: block; max-width: 100%; max-height: 320px; border-radius: var(--lh-r); border: 1px solid var(--lh-border); background: var(--lh-code-bg); }
.lh-app .lh-mc-media figcaption { font-size: .86rem; color: var(--lh-muted); margin-top: 4px; }
.lh-app .lh-mc-media figure { margin: 0; }
.lh-app .lh-mc audio, .lh-app .lh-mc video { width: 100%; max-width: 640px; }
.lh-app .lh-mc video { border-radius: var(--lh-r); background: #000; }
.lh-app .lh-mc-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.lh-app .lh-mc-transcript { border-left: 3px solid var(--lh-border); padding: 4px 0 4px 10px; display: grid; gap: 6px; max-height: 280px; overflow: auto; white-space: pre-wrap; }
.lh-app .lh-mc-turn strong { margin-right: 6px; }
.lh-app .lh-mc-turn[data-speaker="1"] strong { color: var(--lh-success); }
.lh-app .lh-mc-turn[data-speaker="0"] strong { color: var(--lh-accent); }
.lh-app .lh-mc-diagram .svg { overflow-x: auto; }
.lh-app .lh-mc-diagram svg { max-width: 100%; height: auto; }
.lh-app .lh-mc .lh-fix code { overflow-wrap: anywhere; }
.lh-app .lh-dialog.lh-mc-zoom { width: min(1100px, calc(100vw - 32px)); }
.lh-app .lh-mc-zoom img { display: block; max-width: 100%; max-height: 72vh; height: auto; margin: 0 auto; }
.lh-app .lh-mc-ex-stage { border: 1px solid var(--lh-border); border-radius: var(--lh-r); padding: 10px 12px; display: grid; gap: 8px; background: var(--lh-bg); }
.lh-app .lh-mc-ex-stage:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: 2px; }
.lh-app .lh-mc-ex-count { margin: 0; font-size: .82rem; font-weight: 600; color: var(--lh-accent); }
.lh-app .lh-mc-ex-frame { display: grid; gap: 8px; }
.lh-app .lh-mc-ex-frame[hidden], .lh-app .lh-mc-ex-answer[hidden], .lh-app .lh-mc-ex-tip[hidden] { display: none; }
.lh-app .lh-mc-ex-in { animation: lh-mc-ex-in .35s ease-out; }
@keyframes lh-mc-ex-in { from { opacity: 0; transform: translateX(14px); } to { opacity: 1; transform: none; } }
.lh-app .lh-mc-ex-map .svg { overflow-x: auto; }
.lh-app .lh-mc-ex-map svg { max-width: 100%; height: auto; }
.lh-app .lh-mc-ex-map figure { margin: 0; }
.lh-app .lh-mc-ex-map figcaption { display: none; }
.lh-app .lh-mc-ex-work { font-size: 1.06rem; overflow-x: auto; }
.lh-app .lh-mc-ex-why { color: var(--lh-muted); font-size: .92rem; }
.lh-app .lh-mc-ex-answer, .lh-app .lh-mc-ex-tip, .lh-app .lh-mc-ex-knowns { border-left: 3px solid var(--lh-border); padding: 2px 0 2px 10px; }
.lh-app .lh-mc-ex-answer { border-left-color: var(--lh-success); }
.lh-app .lh-mc-ex-list { margin: 0; padding: 0; list-style: none; display: grid; gap: 10px; }
.lh-app .lh-mc-ex-list > li { border: 1px solid var(--lh-border); border-radius: var(--lh-r); padding: 8px 12px; display: grid; gap: 6px; }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-mc-ex-in { animation: none; } }
`;
const STYLED = new WeakSet();
/** Adopt the card stylesheet once per document (and the reader sheet, for diagram colours). */
export function ensureCardStyles(root) {
  const doc = root.ownerDocument || document;
  ensureReaderStyles(root);
  if (STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(CARD_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhH2: 'learning-hub'}, text: CARD_CSS}));
  }
}

function fileUrl(c, role) { return contentFileUrl({job_id: c.jobId}, role); }

/** A transcript as readable blocks, for BOTH surfaces that show one.
 *
 *  A narration transcript is "<title>\n\n<scene>\n\n<scene>…", one scene per blank line;
 *  rendered as a flat pre-wrapped text node that is one wall of text with nowhere for the
 *  eye to rest between ideas. This gives the title its own heading and each scene a
 *  bordered section with a "Part n of m" kicker, so a reader can see where one idea ends.
 *  A podcast keeps its speaker turns. Returns null when there is nothing to show.
 */
export function transcriptNodes(text, {kind = '', speakers = []} = {}) {
  const clean = String(text || '').replace(/\r\n/g, '\n').trim();
  if (!clean) return null;
  const turns = kind === 'podcast' ? speakerTurns(clean, speakers) : [];
  if (turns.length) {
    return turns.map(t => {
      const idx = (speakers || []).indexOf(t.speaker);
      // Two classes, two owners: `lh-mc-turn` is the card's own contract (its [data-speaker]
      // colours live in the app stylesheet and the card tests check them), `lh-tx-turn` carries the
      // shared transcript spacing the Library and the card both use.
      return h('p', {class: 'lh-mc-turn lh-tx-turn', dataset: {speaker: String(idx < 0 ? 0 : idx)}},
               h('strong', {text: `${t.speaker}:`}), t.text);
    });
  }
  const blocks = clean.split(/\n\s*\n+/).map(b => b.trim()).filter(Boolean);
  const title = blocks.length > 1 ? blocks[0].split('\n')[0] : '';
  const scenes = blocks.length > 1 ? blocks.slice(1) : blocks;
  const nodes = [];
  if (title) nodes.push(h('h4', {class: 'lh-tx-title', text: title}));
  scenes.forEach((scene, index) => {
    nodes.push(h('section', {class: 'lh-tx-scene', dataset: {part: 'scene'}},
      scenes.length > 1 ? h('p', {class: 'lh-tx-kicker', text: `Part ${index + 1} of ${scenes.length}`}) : null,
      ...scene.split('\n').map(line => h('p', {class: 'lh-tx-p', text: line}))));
  });
  return nodes;
}

function transcriptToggle(c) {
  const id = uid('lh-mc-tx');
  const box = h('div', {id, class: 'lh-mc-transcript', hidden: true, dataset: {part: 'transcript'}});
  ensureTranscriptStyles(box);
  const nodes = transcriptNodes(c.transcript, {kind: c.kind, speakers: c.speakers || []});
  if (nodes) append(box, nodes);
  else box.textContent = 'There is no transcript for this one.';
  const toggle = button('Show transcript', {attrs: {'aria-expanded': 'false', 'aria-controls': id}});
  toggle.dataset.part = 'transcript-toggle';
  toggle.addEventListener('click', () => {
    const open = box.hidden;
    box.hidden = !open;
    toggle.setAttribute('aria-expanded', String(open));
    toggle.querySelector('span').textContent = open ? 'Hide transcript' : 'Show transcript';
  });
  return [toggle, box];
}

/* ------------------------------------------------------------------ the step-by-step explainer (R17 K8, G1) */

/** How long each step stays on screen while the explainer plays. */
export const EXPLAINER_STEP_MS = 2500;

function prefersReducedMotion(doc) {
  try { return !!(doc.defaultView && doc.defaultView.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch { return false; }
}

/** Server HTML (render bridge) as a sanitized block; null when there is none. */
function rich(html, part, cls = '') {
  if (!html) return null;
  const box = h('div', {class: `lh-rich ${cls}`.trim(), dataset: {part}});
  box.appendChild(sanitize(html, box.ownerDocument || document));
  return box;
}

const stepParts = (f, withMap = true) => [withMap ? rich(f.figure, 'road-map', 'lh-mc-ex-map') : null,
  rich(f.work, 'work', 'lh-mc-ex-work'), rich(f.reason, 'why', 'lh-mc-ex-why')];

/** The GET a player may seek: this creation's own rendered video (create_resources.open_video).
 *  The panel POSTs to this very URL to render it (view.tutor-create.mjs's own builder); the
 *  card only ever points the player at it, and only when the server said a file is there. */
function explainerVideoUrl(c) {
  if (!COURSE_ID.test(String(c.courseId || '')) || !CREATION_ID.test(String(c.id || ''))) return '';
  return `${API_BASE}/courses/${encodeURIComponent(c.courseId)}/content/creations/${encodeURIComponent(c.id)}/video`;
}

/** One short, honest line about the file, from the manifest the render wrote: how many steps and
 *  how long it holds, and the plainly-stated boundary -- the frames are the road map and each
 *  step's caption, and the exact equations stay in the card (MathML), not baked into a picture. */
function explainerVideoNote(c) {
  const v = c.video || {};
  const steps = Number.isFinite(v.steps) ? v.steps : (Array.isArray(c.frames) ? c.frames.length : 0);
  const bits = [];
  if (steps > 0) bits.push(`${steps} step${steps === 1 ? '' : 's'}`);
  if (Number.isFinite(v.duration) && v.duration > 0) bits.push(`${Math.round(v.duration * 10) / 10} seconds`);
  const head = bits.length ? `${bits.join(', ')}. ` : '';
  return `${head}The exact equations stay in the card; these frames carry the road map and each step’s caption.`;
}

/** The rendered file when the server says one is there, else a button that asks the panel to make
 *  it. A failed render is a readable line, never a silent no-op; a success re-renders this card
 *  from the server's own answer (the panel refreshes), so nothing is claimed from the POST alone. */
function explainerAnimated(c, hooks) {
  if (c.video) {
    const src = explainerVideoUrl(c);
    if (!src) return null;
    const video = h('video', {attrs: {controls: '', preload: 'none', src,
      'aria-label': `Animated step-by-step explainer: ${c.topic}`}, dataset: {part: 'explainer-video'}});
    return h('div', {class: 'lh-mc-ex-anim', dataset: {part: 'animated'}}, video,
      h('p', {class: 'lh-mc-small', dataset: {part: 'animated-note'}, text: explainerVideoNote(c)}));
  }
  if (typeof hooks.explainerVideo !== 'function') return null;
  const status = h('p', {class: 'lh-mc-small', dataset: {part: 'make-video-status'}, attrs: {'aria-live': 'polite'}});
  const make = button('Make the animated version', {onClick: async () => {
    make.disabled = true;
    status.textContent = 'Making the animated version here on this computer…';
    let out = null;
    try { out = await hooks.explainerVideo(c); }
    catch (err) { out = {ok: false, message: `The animated version could not be made. ${friendlyError(err)}`}; }
    if (out && out.ok) return;   // the panel refreshed; the card is redrawn with the file
    make.disabled = false;
    status.textContent = (out && out.message) || 'The animated version could not be made here.';
  }});
  make.dataset.part = 'make-video';
  return h('div', {class: 'lh-mc-row', dataset: {part: 'make-video-row'}}, make, status);
}

/** One frame per step with Previous / Play / Next and "Step k of N"; with reduced motion,
 * every step at once as a static numbered list (no player, nothing moves). */
function explainerBody(c, hooks) {
  const n = Array.isArray(c.frames) ? c.frames.length : 0;
  if (!n) return [h('p', {class: 'lh-mc-reason', text: 'This explainer has no steps to show.'})];
  const doc = document;
  const animated = explainerAnimated(c, hooks || {});
  const intro = h('p', {class: 'lh-mc-small', dataset: {part: 'source'}, text: c.source === 'procedure'
    ? `The exam procedure from your study guide, in ${n} steps. Made here on this computer.`
    : `A worked example from your study guide, in ${n} steps. Made here on this computer.`});
  const question = rich(c.questionHtml, 'question', 'lh-mc-ex-q');
  const knowns = c.knownsHtml ? h('div', {class: 'lh-mc-ex-knowns', dataset: {part: 'knowns'}}, h('strong', {text: 'Given'}), rich(c.knownsHtml, 'knowns-list')) : null;
  const answer = c.answerHtml ? h('div', {class: 'lh-mc-ex-answer', dataset: {part: 'answer'}}, h('strong', {text: 'Answer'}), rich(c.answerHtml, 'answer-text')) : null;
  const tip = c.tipHtml ? h('div', {class: 'lh-mc-ex-tip', dataset: {part: 'tip'}}, h('strong', {text: 'Exam tip'}), rich(c.tipHtml, 'tip-text')) : null;
  if (prefersReducedMotion(doc)) {
    const list = h('ol', {class: 'lh-mc-ex-list', dataset: {part: 'steps-list'}},
      c.frames.map(f => h('li', {dataset: {step: String(f.n)}}, h('p', {class: 'lh-mc-ex-count', text: `Step ${f.n} of ${n}`}), stepParts(f, false))));
    return [intro, question, knowns, rich(c.frames[n - 1].figure, 'road-map', 'lh-mc-ex-map'), list, answer, tip, animated];
  }
  const label = h('p', {class: 'lh-mc-ex-count', attrs: {'aria-live': 'polite'}, dataset: {part: 'step-label'}});
  const frames = c.frames.map(f => h('section', {class: 'lh-mc-ex-frame', dataset: {part: 'frame', step: String(f.n)},
    attrs: {'aria-label': `Step ${f.n} of ${n}`}}, stepParts(f)));
  const stage = h('div', {class: 'lh-mc-ex-stage', attrs: {role: 'group', tabindex: '0', 'aria-label': 'Steps: use the left and right arrow keys'}}, label, frames);
  const prev = button('Previous step', {});
  const play = button('Play', {});
  const next = button('Next step', {primary: true});
  prev.dataset.part = 'prev';
  play.dataset.part = 'play';
  next.dataset.part = 'next';
  const win = doc.defaultView || window;
  let k = 1, timer = 0;
  const playing = words => { play.querySelector('span').textContent = words; };
  function stop() { if (timer) win.clearInterval(timer); timer = 0; playing('Play'); }
  function go(i) {
    k = Math.max(1, Math.min(n, i));
    frames.forEach((el, j) => {
      el.hidden = j !== k - 1;
      if (j === k - 1) { el.classList.remove('lh-mc-ex-in'); void el.offsetWidth; el.classList.add('lh-mc-ex-in'); }
    });
    label.textContent = `Step ${k} of ${n}`;
    const wasFocused = doc.activeElement;
    prev.disabled = k === 1;
    next.disabled = k === n;
    if (wasFocused === next && next.disabled) prev.focus({preventScroll: true});
    if (wasFocused === prev && prev.disabled) next.focus({preventScroll: true});
    if (answer) answer.hidden = k !== n;
    if (tip) tip.hidden = k !== n;
  }
  prev.addEventListener('click', () => { stop(); go(k - 1); });
  next.addEventListener('click', () => { stop(); go(k + 1); });
  play.addEventListener('click', () => {
    if (timer) { stop(); return; }
    if (k === n) go(1);
    playing('Pause');
    timer = win.setInterval(() => {
      if (!stage.isConnected || k >= n) { stop(); return; }
      go(k + 1);
      if (k >= n) stop();
    }, EXPLAINER_STEP_MS);
  });
  stage.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') { e.preventDefault(); stop(); go(k + 1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); stop(); go(k - 1); }
  });
  go(1);
  return [intro, question, knowns, stage, h('div', {class: 'lh-mc-row', dataset: {part: 'player'}}, prev, play, next), answer, tip, animated];
}

function doneBody(c, hooks) {
  if (c.kind === 'image') {
    if (!c.roles.includes('image')) return [h('p', {class: 'lh-mc-reason', text: 'The picture file is missing.'})];
    const img = h('img', {attrs: {src: fileUrl(c, 'image'), alt: c.alt || `Picture about ${c.topic}`, loading: 'lazy', decoding: 'async'}, dataset: {part: 'image'}});
    const open = button('Open larger', {attrs: {'aria-haspopup': 'dialog'}, onClick: () => hooks.openImage && hooks.openImage(c, open)});
    open.dataset.part = 'zoom';
    return [h('div', {class: 'lh-mc-media'}, h('figure', null, img, c.caption ? h('figcaption', {text: c.caption}) : null)), h('div', {class: 'lh-mc-row'}, open)];
  }
  if (c.kind === 'narration' || c.kind === 'podcast') {
    if (!c.roles.includes('audio')) return [h('p', {class: 'lh-mc-reason', text: 'The audio file is missing.'})];
    const audio = h('audio', {attrs: {controls: '', preload: 'none', src: fileUrl(c, 'audio'), 'aria-label': `${KIND_WORDS[c.kind].title}: ${c.topic}`}, dataset: {part: 'audio'}});
    const who = c.kind === 'podcast' && c.speakers.length === 2
      ? h('p', {class: 'lh-mc-small', dataset: {part: 'speakers'}, text: `Speakers: ${c.speakers[0]} and ${c.speakers[1]}`}) : null;
    const [toggle, box] = transcriptToggle(c);
    return [who, audio, h('div', {class: 'lh-mc-row'}, toggle), box];
  }
  if (c.kind === 'video') {
    if (!c.roles.includes('video')) return [h('p', {class: 'lh-mc-reason', text: 'The video file is missing.'})];
    const track = c.roles.includes('subtitles') ? h('track', {attrs: {kind: 'captions', src: fileUrl(c, 'subtitles'), srclang: c.language, label: c.language === 'de' ? 'Deutsch' : 'English', default: ''}}) : null;
    const video = h('video', {attrs: {controls: '', preload: 'none', src: fileUrl(c, 'video'), 'aria-label': `Video explainer: ${c.topic}`}, dataset: {part: 'video'}}, track);
    const [toggle, box] = transcriptToggle(c);
    return [h('p', {class: 'lh-mc-small', text: 'Narrated slides (not generated video).'}), video, h('div', {class: 'lh-mc-row'}, toggle), box];
  }
  if (c.kind === 'explainer') return explainerBody(c, hooks);
  if (c.kind === 'diagram') {
    const host = h('div', {class: 'lh-mc-diagram', dataset: {part: 'diagram'}});
    host.appendChild(sanitize(c.html, host.ownerDocument || document));
    if (!host.querySelector('svg')) return [h('p', {class: 'lh-mc-reason', text: 'This diagram could not be shown.'})];
    return [host];
  }
  // flashcards | quiz
  if (c.missing || !c.count) return [h('p', {class: 'lh-mc-reason', text: 'This deck is no longer in your practice sets.'})];
  const noun = c.kind === 'flashcards' ? (c.count === 1 ? 'card' : 'cards') : (c.count === 1 ? 'question' : 'questions');
  const open = button(c.kind === 'flashcards' ? 'Review the cards' : 'Start the quiz', {primary: true, attrs: {'aria-haspopup': 'dialog'},
    onClick: () => hooks.openDeck && hooks.openDeck(c, open)});
  open.dataset.part = 'open-deck';
  return [h('p', {dataset: {part: 'deck-count'}, text: `${c.count} ${noun}${c.scope ? ` · ${scopeWords(c.scope)}` : ''}`}), h('div', {class: 'lh-mc-row'}, open)];
}

export function scopeWords(scope) {
  if (scope === 'course') return 'whole course';
  if (/^unit:/.test(scope)) return 'this unit';
  if (/^section:/.test(scope)) return 'this section';
  return '';
}

function body(c, hooks) {
  if (c.state === 'done') return doneBody(c, hooks);
  if (c.state === 'unavailable') {
    return [h('p', {dataset: {part: 'unavailable'}}, h('strong', {text: UNAVAILABLE_WORDS[c.backendState] || STATE_WORDS.unavailable[0]})),
      c.detail ? h('p', {class: 'lh-mc-small', dataset: {part: 'detail'}, text: c.detail}) : null,
      c.fix ? fixLine(c.fix) : null,
      h('p', {class: 'lh-mc-small', text: 'Nothing was made. You can keep studying; this works once the maker is set up.'})];
  }
  if (c.state === 'failed') {
    const retry = hooks.retry ? button('Try again', {icon: 'retry', onClick: () => hooks.retry(c)}) : null;
    if (retry) retry.dataset.part = 'retry';
    return [h('p', {class: 'lh-mc-reason', dataset: {part: 'reason'}, text: c.error || 'It did not finish.'}), retry ? h('div', {class: 'lh-mc-row'}, retry) : null];
  }
  const busy = h('div', {class: 'lh-mc-busy', attrs: {'aria-hidden': 'true'}});
  if (c.state === 'waiting') {
    const words = c.waitingFor === 'visual' ? 'Your tutor is sketching the diagram…'
      : c.waitingFor === 'deck' ? 'Your tutor is writing the deck…' : 'Your tutor is writing the script…';
    return [h('p', {dataset: {part: 'progress'}, text: hooks.waitNote ? hooks.waitNote(c) || words : words}), busy];
  }
  return [h('p', {dataset: {part: 'progress'}, text: c.state === 'queued' ? 'Queued. It starts as soon as the maker is free.' : 'Being made. You can keep chatting meanwhile.'}), busy];
}

/** One card element. `card.update(view)` re-renders it in place; `card.creation` is the last view. */
/** What the learner said about one finished artifact, kept so a re-render of the card does not lose
 *  it. The server is the record (data/content/feedback.json); this is only the row's own memory of
 *  what it last sent. */
const FEEDBACK = new Map();

/** Like / not-for-me a finished artifact, with the reason in the learner's own words.
 *
 *  Everything generated can be judged, and the judgements are recorded against the artifact's own id
 *  so that months later an agent can read the whole set and work out what actually taught well. That
 *  is the only way the scripts, the briefs and the styles get better with evidence instead of taste.
 *
 *  The row is absent when the surface gave no way to record it (`hooks.feedback`), so nothing
 *  pretends to save something it cannot.
 */
function feedbackRow(c, hooks) {
  if (typeof hooks.feedback !== 'function') return null;
  const key = c.id || c.jobId || '';
  if (!key) return null;
  const current = () => FEEDBACK.get(key) || {verdict: '', comment: ''};
  const note = h('input', {type: 'text', class: 'lh-input', dataset: {part: 'feedback-note'},
    attrs: {maxlength: '1000', placeholder: 'Why? (optional)',
            'aria-label': `Why do you feel that way about "${c.title || c.topic}"?`}});
  note.value = current().comment;
  const status = h('span', {class: 'lh-small', dataset: {part: 'feedback-status'}, attrs: {'aria-live': 'polite'}});
  /** Send one verdict (or clear it, when the same button is pressed twice). */
  async function send(verdict) {
    const comment = note.value.trim();
    status.textContent = 'Saving…';
    try {
      await hooks.feedback(c, verdict, comment);
      FEEDBACK.set(key, {verdict, comment});
      for (const [btn, value] of [[like, 'like'], [dislike, 'dislike']])
        btn.setAttribute('aria-pressed', String(verdict === value));
      status.textContent = verdict ? 'Saved.' : 'Cleared.';
    } catch (err) { status.textContent = 'That could not be saved just now.'; }
  }
  const verdictButton = (value, label, part) => {
    const b = button(label, {cls: 'lh-fb',
      attrs: {'aria-pressed': String(current().verdict === value)},
      onClick: () => send(current().verdict === value ? '' : value)});
    b.dataset.part = part;
    return b;
  };
  const like = verdictButton('like', '👍 Like it', 'feedback-like');
  const dislike = verdictButton('dislike', '👎 Not for me', 'feedback-dislike');
  const save = button('Save note', {onClick: () => send(current().verdict)});
  save.dataset.part = 'feedback-save';
  return h('div', {class: 'lh-mc-row', dataset: {part: 'feedback'}},
    h('span', {class: 'lh-mc-small', text: 'Was this any good?'}), like, dislike, note, save, status);
}

export function creationCard(view, hooks = {}) {
  const card = h('article', {class: 'lh-mc', attrs: {'aria-labelledby': uid('lh-mc-h')}});
  const headId = card.getAttribute('aria-labelledby');
  card.update = raw => {
    const c = raw && raw.id ? raw : normalizeCreation(raw);
    if (!c) return card;
    const sig = JSON.stringify([c.state, c.waitingFor, c.backendState, c.error, c.detail, c.fix, c.jobId, c.setId, c.roles, c.count,
      c.missing, c.html.length, c.title, c.transcript.length, hooks.waitNote ? hooks.waitNote(c) : '', (c.frames || []).length,
      c.video ? [c.video.file, c.video.steps, c.video.duration] : null]);
    if (card.sig === sig) { card.creation = c; return card; }
    card.creation = c;
    card.dataset.kind = c.kind;
    card.dataset.state = c.state;
    card.dataset.creation = c.id;
    if (c.createdAt) card.dataset.createdAt = c.createdAt;
    card.setAttribute('aria-busy', String(c.state === 'waiting' || c.state === 'queued' || c.state === 'running'));
    const [word, tone] = c.state === 'unavailable' ? [UNAVAILABLE_WORDS[c.backendState] || STATE_WORDS.unavailable[0], STATE_WORDS.unavailable[1]] : STATE_WORDS[c.state];
    replace(card,
      h('div', {class: 'lh-mc-head'},
        h('span', {class: 'lh-mc-kind', text: KIND_WORDS[c.kind].title}),
        h('strong', {id: headId, class: 'lh-mc-topic', text: c.state === 'done' && c.title ? c.title : c.topic}),
        h('span', {class: `lh-mc-pill ${tone}`, attrs: {role: 'status'}, dataset: {part: 'state'}, text: word})),
      c.prompt ? h('p', {class: 'lh-mc-small', dataset: {part: 'focus'}, text: `Focus: ${c.prompt}`}) : null,
      body(c, hooks),
      c.state === 'done' && c.jobId ? h('p', {class: 'lh-mc-small', text: 'Candidate: check it against your sources before you rely on it.'}) : null,
      c.state === 'done' ? feedbackRow(c, hooks) : null);
    // The signature is recorded only once the card is actually drawn: setting it first meant one
    // failed render left the card frozen on its previous body for the rest of the conversation.
    card.sig = sig;
    return card;
  };
  card.update(view);
  return card;
}
