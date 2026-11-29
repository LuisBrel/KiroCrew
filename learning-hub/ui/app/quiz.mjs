/** Quizzes in a native <dialog>, plus the small kit every C2 surface shares: the
 * practice stylesheet, practice scopes and plain labels. Answers are recorded as card
 * reviews (POST /practice/cards/<id>/review), so a quiz question and the flashcard of
 * the same guide atom share one schedule (B1). Text reaches the page through
 * textContent or ctx.render (the app's escape-first renderer), never as raw markup. */
import {h, replace, button, uid} from './dom.mjs';
import {friendlyError} from './api.mjs';
import {createCustomSelect} from './select-menu.mjs';

/* ----- the C2 stylesheet: scoped to .lh-app, added once per document ----- */
export const C2_CSS = `
.lh-app .lh-pill { border-radius: var(--lh-r-pill); }
.lh-app .lh-pill-grey { color: var(--lh-muted); background: var(--lh-bg); }
.lh-app .lh-quiz-q { margin: 0; padding: 0; border: 0; display: grid; gap: 8px; min-width: 0; }
.lh-app .lh-quiz-q legend { margin-bottom: 10px; padding: 0; font-weight: 650; font-size: 15px; }
.lh-app .lh-quiz-prompt { font-size: 15px; line-height: 1.6; }
.lh-app .lh-opt label p, .lh-app .lh-quiz-answer p, .lh-app .lh-quiz-missed li p, .lh-app .lh-order li span p, .lh-app .lh-match-row > span p { display: inline; margin: 0; }
.lh-app .lh-opt { display: flex; gap: 10px; align-items: center; padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-opt:has(input:checked) { border-color: var(--lh-accent); background: var(--lh-soft); }
.lh-app .lh-opt.right { border-color: var(--lh-success); }
.lh-app .lh-opt.wrong { border-color: var(--lh-danger); }
.lh-app .lh-opt input { width: 18px; height: 18px; margin: 0; flex: none; accent-color: var(--lh-accent); }
.lh-app .lh-opt label { flex: 1; cursor: pointer; }
.lh-app .lh-match { display: grid; gap: 8px; }
.lh-app .lh-match-row { display: grid; grid-template-columns: minmax(0, 1fr) minmax(180px, .8fr); gap: 10px; align-items: center; padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-match-row > span { font-weight: 600; }
.lh-app .lh-match-row select { width: 100%; min-height: 42px; padding: 8px 10px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-card); color: var(--lh-text); }
.lh-app .lh-order { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; counter-reset: lh-order; }
.lh-app .lh-order > li { display: grid; grid-template-columns: 28px minmax(0, 1fr) auto; gap: 10px; align-items: center; padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-order > li::before { counter-increment: lh-order; content: counter(lh-order); display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--lh-soft); color: var(--lh-accent); font-size: 11px; font-weight: 700; }
.lh-app .lh-order-move { display: flex; gap: 4px; }
.lh-app .lh-order-move button { min-width: 36px; min-height: 36px; padding: 4px 8px; }
.lh-app .lh-rubric { display: grid; gap: 7px; margin: 10px 0 0; padding: 0; list-style: none; }
.lh-app .lh-rubric li { padding: 9px 11px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-rubric li[data-met="true"] { border-color: var(--lh-success); background: color-mix(in srgb, var(--lh-success) 7%, var(--lh-card)); }
.lh-app .lh-rubric li[data-met="false"] { border-color: color-mix(in srgb, var(--lh-warning) 45%, var(--lh-border)); }
.lh-app .lh-assessment-summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin: 12px 0; }
.lh-app .lh-assessment-stat { padding: 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-assessment-stat strong { display: block; font: 400 22px/1.25 var(--lh-serif); }
.lh-app .lh-question-kind { display: inline-flex; margin-bottom: 8px; }
.lh-app .lh-char-count { text-align: right; }
.lh-app dialog.lh-quiz-dialog { width: min(980px, calc(100vw - 32px)); max-height: min(92svh, 860px); }
.lh-app dialog.lh-cards-dialog { width: min(1080px, calc(100vw - 40px)); max-height: min(94svh, 920px); }
.lh-app .lh-feedback { min-height: 1.6em; margin: 12px 0 0; }
.lh-app .lh-feedback.ok { color: var(--lh-success); }
.lh-app .lh-feedback.no { color: var(--lh-danger); }
.lh-app .lh-reveal { margin-top: 12px; padding: 12px 14px; border: 1px solid var(--lh-border); border-left: 3px solid var(--lh-accent); border-radius: var(--lh-r); background: var(--lh-soft); }
.lh-app .lh-hint { margin-top: 10px; font-size: 13px; }
.lh-app .lh-hint summary { cursor: pointer; font-weight: 600; color: var(--lh-accent); }
.lh-app .lh-flip { display: grid; min-height: clamp(320px, 46svh, 590px); perspective: 1800px; }
.lh-app .lh-face { grid-area: 1 / 1; display: flex; align-items: center; justify-content: center; min-height: inherit; padding: clamp(24px, 4vw, 44px); overflow: visible; border: 1px solid var(--lh-border); border-radius: var(--lh-r-card); background: var(--lh-bg); text-align: center; font: 400 clamp(19px, 2vw, 23px)/1.55 var(--lh-serif); overflow-wrap: anywhere; backface-visibility: hidden; transition: transform .45s ease; }
.lh-app .lh-face > * { max-width: 74ch; margin-inline: auto; }
.lh-app .lh-back { transform: rotateY(180deg); background: var(--lh-soft); }
.lh-app .lh-flip.flipped .lh-front { transform: rotateY(-180deg); }
.lh-app .lh-flip.flipped .lh-back { transform: rotateY(0); }
.lh-app .lh-rate { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.lh-app .lh-dlg-actions.lh-split { justify-content: space-between; }
.lh-app .lh-scopebar { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; padding: 12px 16px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); }
.lh-app .lh-sets, .lh-app .lh-lib, .lh-app .lh-studio, .lh-app .lh-plain-list { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
.lh-app .lh-sets > li, .lh-app .lh-lib > li { padding: 14px 16px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-bg); }
.lh-app .lh-lib details { margin-top: 8px; font-size: 13px; }
.lh-app .lh-lib summary { cursor: pointer; font-weight: 600; color: var(--lh-accent); }
.lh-app .lh-lib :is(video, img) { display: block; width: 100%; max-width: 640px; margin-top: 10px; border-radius: var(--lh-r); background: #000; }
.lh-app .lh-lib img { background: var(--lh-card); }
.lh-app .lh-lib audio { display: block; width: 100%; max-width: 640px; margin-top: 10px; }
.lh-app .lh-transcript { max-height: 320px; overflow: auto; white-space: pre-wrap; }
.lh-app .lh-studio-row { display: flex; flex-direction: column; justify-content: space-between; gap: 14px; min-width: 0; padding: 16px 18px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); }
.lh-app .lh-studio-row > div:first-child { min-width: 0; width: 100%; }
.lh-app .lh-studio-row h3 { margin: 0; font-size: 15px; }
.lh-app .lh-studio-act { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: flex-start; text-align: left; min-width: 0; width: 100%; }
.lh-app .lh-studio-act .lh-btn { max-width: 100%; white-space: normal; text-align: left; }
.lh-app .lh-reason { font-size: 12px; color: var(--lh-muted); max-width: 60ch; width: 100%; }
.lh-app .lh-fix { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 6px; }
.lh-app .lh-fix code { font-size: 12px; }
.lh-app .lh-field-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0 14px; }
.lh-app .lh-select { width: 100%; min-height: 42px; padding: 8px 10px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); color: var(--lh-text); }
.lh-app .lh-error-text { color: var(--lh-danger); font-size: 13px; }
.lh-app .lh-clock { font: 400 40px/1.1 var(--lh-serif); font-variant-numeric: tabular-nums; letter-spacing: -.5px; }
.lh-app .lh-meta { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 4px 14px; margin: 10px 0; font-size: 13px; }
.lh-app .lh-meta dt { color: var(--lh-muted); }
.lh-app .lh-meta dd { margin: 0; }
.lh-app .lh-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.lh-app .lh-table :is(th, td) { padding: 7px 10px; border-bottom: 1px solid var(--lh-border); text-align: left; vertical-align: top; }
.lh-app .lh-table th { font-size: 12px; font-weight: 650; color: var(--lh-muted); }
.lh-app .lh-num { font-variant-numeric: tabular-nums; }
.lh-app .lh-panel-box { margin-top: 12px; padding: 14px 16px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-bg); }
.lh-app .lh-concept { padding: 14px 16px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-bg); }
.lh-app textarea.lh-input { min-height: 84px; resize: vertical; }
.lh-app .lh-dialog.lh-steps-dialog { width: min(720px, calc(100vw - 32px)); }
.lh-app .lh-steps { display: grid; gap: 10px; margin: 12px 0 0; padding: 0; list-style: none; }
.lh-app .lh-steps > li { min-width: 0; padding: 12px 14px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-steps > li[data-state="asked"] { border-color: var(--lh-accent); box-shadow: inset 3px 0 0 var(--lh-accent); }
.lh-app .lh-steps > li[data-state="waiting"] { border-style: dashed; color: var(--lh-muted); }
.lh-app .lh-steps > li[data-state="done"] { background: var(--lh-soft); }
.lh-app .lh-steps > li[data-grade="missed"] { border-color: var(--lh-danger); }
.lh-app .lh-steps .lh-kicker { margin: 0 0 6px; }
.lh-app .lh-step-work { font-size: 15px; line-height: 1.6; overflow-x: auto; }
.lh-app .lh-steps .lh-input { width: 100%; box-sizing: border-box; }
.lh-app .lh-steps-result { margin-top: 14px; }
@container (min-width: 700px) {
  .lh-app .lh-sets, .lh-app .lh-lib {
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr));
  }
  .lh-app .lh-studio {
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr));
  }
}
@container (max-width: 620px) { .lh-app .lh-studio-row { grid-template-columns: minmax(0, 1fr); } .lh-app .lh-studio-act { justify-items: start; text-align: left; } }
@container (max-width: 620px) { .lh-app .lh-match-row { grid-template-columns: minmax(0, 1fr); } .lh-app .lh-order > li { grid-template-columns: 26px minmax(0, 1fr); } .lh-app .lh-order-move { grid-column: 1 / -1; justify-content: flex-end; } }
@container (max-width: 620px) {
  .lh-app dialog.lh-cards-dialog { width: calc(100vw - 24px); }
  .lh-app .lh-flip { min-height: min(42svh, 380px); }
  .lh-app .lh-rate { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); width: 100%; gap: 8px; }
  .lh-app .lh-rate .lh-btn { width: 100%; justify-content: center; }
}
@media (prefers-reduced-motion: reduce) { .lh-app .lh-face { transition: none; } .lh-app .lh-flip.flipped .lh-front { visibility: hidden; } }
@media (forced-colors: active) { .lh-app .lh-opt, .lh-app .lh-face, .lh-app .lh-studio-row, .lh-app .lh-sets > li, .lh-app .lh-lib > li, .lh-app .lh-scopebar { border: 1px solid CanvasText; } .lh-app .lh-opt:has(input:checked) { outline: 2px solid Highlight; } }
`;

const STYLED = new WeakSet();

/** A stable description of a control, so the "same" control can be found again after
 * a view redraws its markup (ids from uid() change on every draw, so they are skipped). */
export function focusKey(node, root) {
  if (!node || !root || node === root || !root.contains(node) || typeof node.matches !== 'function') return null;
  const part = node.closest('[data-part]');
  const label = node.getAttribute('aria-label') || (node.labels && node.labels[0] ? node.labels[0].textContent : '') || node.textContent || '';
  const d = node.dataset || {};
  return [part ? part.dataset.part : '', node.tagName, d.scope || d.backend || d.style || d.target || '', label.trim().slice(0, 80)].join('|');
}

/** Run a redraw; if a control inside root had focus, give focus back to its twin. */
export function keepFocus(root, redraw) {
  const doc = root.ownerDocument;
  const key = focusKey(doc.activeElement, root);
  redraw();
  if (!key || root.contains(doc.activeElement)) return;
  for (const n of root.querySelectorAll('button,input,select,textarea,a[href],summary')) {
    if (focusKey(n, root) === key) { n.focus({preventScroll: true}); return; }
  }
}
/** Add the C2 sheet once per document: a constructable sheet first (works under a host
 * CSP without inline styles), a <style> element otherwise. */
export function ensureC2Styles(root) {
  const doc = root?.ownerDocument || document;
  if (STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(C2_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhC2: 'learning-hub'}, text: C2_CSS}));
  }
}

/* ----- practice scopes (B1: course | unit:u<n> | section:s-<n>) ----- */
export const SCOPE_WORDS = Object.freeze({section: 'This section', unit: 'This unit', course: 'This course'});
const SECTION_PART = String.raw`(?:s-[A-Za-z0-9-]{1,40}|(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK)0\.[0-9]{1,2}(?:\.[a-z0-9_-]{1,20})?)`;
export const SCOPE_RE = new RegExp('^(course|unit:(?:u[0-9]{1,3}|unit-0-foundations)|section:' + SECTION_PART + ')$');
const SCOPE_TOKEN = new RegExp(String.raw`\b(?:unit:(?:u[0-9]{1,3}|unit-0-foundations)|section:` + SECTION_PART + String.raw`)(?![A-Za-z0-9_-])`, 'g');
export const isScope = s => typeof s === 'string' && SCOPE_RE.test(s);

/** "1.2 Series: Definition" and "Series: definition" compare equal. */
export function normTitle(value) {
  return String(value || '').toLowerCase().replace(/^\s*(?:unit|section)?\s*\d+(?:\.\d+)*[.:)]?\s+/, '')
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

/** B1 list_sets().guide.outline -> [{id, title, scope, quiz, flashcards, sections: [...]}]. */
export function guideOutline(raw) {
  const rows = Array.isArray(raw?.guide?.outline) ? raw.guide.outline : [];
  const count = v => (Number.isFinite(Number(v)) ? Number(v) : 0);
  return rows.filter(u => u && isScope(u.scope)).map(u => ({id: String(u.id || ''), title: String(u.title || ''), scope: u.scope,
    quiz: count(u.quiz), flashcards: count(u.flashcards),
    sections: (Array.isArray(u.sections) ? u.sections : []).filter(s => s && isScope(s.scope))
      .map(s => ({id: String(s.id || ''), title: String(s.title || ''), scope: s.scope, quiz: count(s.quiz), flashcards: count(s.flashcards)}))}));
}

/** The practice scopes that match the open route: the shell's unit and section are
 * found in the guide outline by id first, then by title. Missing ones are null. */
export function scopesFor(route, shellOutline, guide) {
  const shellUnit = (shellOutline?.units || []).find(u => u.id === route?.unit) || null;
  const shellSection = shellUnit && route?.section ? shellUnit.sections.find(s => s.id === route.section) || null : null;
  const pick = (list, id, title) => list.find(x => x.id && x.id === id) || (title ? list.find(x => normTitle(x.title) === normTitle(title)) : null) || null;
  const unit = shellUnit ? pick(guide, shellUnit.id, shellUnit.title) : null;
  let section = null;
  if (shellSection) {
    const pool = unit ? unit.sections : guide.flatMap(u => u.sections);
    section = pick(pool, shellSection.id, shellSection.title) || pick(guide.flatMap(u => u.sections), shellSection.id, shellSection.title);
  }
  const quiz = guide.reduce((n, u) => n + u.quiz, 0), flashcards = guide.reduce((n, u) => n + u.flashcards, 0);
  return {
    section: section ? {...section, title: shellSection.title} : null,
    unit: unit ? {...unit, title: shellUnit.title} : null,
    course: {scope: 'course', title: 'the whole course', quiz, flashcards},
    shellSection, shellUnit,
  };
}

export function scopeKey(scope) { return scope === 'course' ? 'course' : String(scope || '').split(':')[0]; }

/* ----- sets and items, shaped for display ----- */
const SET_ID = /^ps-[0-9a-f]{20}$/;
const CARD_ID = /^c-[0-9a-f]{20}$/;
const text = v => (typeof v === 'string' ? v : '');

/** "1.3 Convergence tests" -> "Convergence tests"; "Unit 1: Sequences" -> "Sequences". */
export function cleanTitle(value) {
  const s = String(value || '').trim();
  const out = s.replace(/^\s*(?:unit|section|chapter)?\s*\d+(?:\.\d+)*\s*[.:)]?\s+/i, '').trim();
  return out || s;
}

/** A set title with any raw scope token swapped for plain words. */
export function plainSetTitle(title, kind, scopeWords) {
  const base = text(title).trim() || (kind === 'flashcards' ? 'Flashcards' : 'Quiz');
  const swapped = base.replace(SCOPE_TOKEN, scopeWords || 'this part');
  const [label, ...rest] = swapped.split(/\s+-\s+/);
  return rest.length ? `${label} · ${cleanTitle(rest.join(' - '))}` : swapped;
}

const ASSESSMENT_ALIASES = Object.freeze({
  single: 'single_choice', 'single-choice': 'single_choice', single_choice: 'single_choice',
  multiple: 'multiple_select', multi_select: 'multiple_select', 'multiple-select': 'multiple_select',
  multiple_select: 'multiple_select', match: 'matching', matching: 'matching',
  order: 'ordering', ordering: 'ordering', numeric: 'numeric', numeric_response: 'numeric',
  open: 'open_response', 'open-response': 'open_response', open_response: 'open_response',
});

function rows(value) {
  if (!Array.isArray(value)) return [];
  const out = [];
  for (const row of value) {
    if (!row || typeof row !== 'object' || typeof row.id !== 'string' || typeof row.text !== 'string') continue;
    out.push({id: row.id, text: row.text});
  }
  return out;
}

/** The richer item contract, while legacy choices remain available to the old path. */
export function normalizeAssessment(raw, choices, answer) {
  const a = raw && typeof raw.assessment === 'object' ? raw.assessment : null;
  const declared = a?.type || raw?.type || '';
  let type = ASSESSMENT_ALIASES[String(declared).trim().toLowerCase()] || '';
  if (!type) type = choices.length >= 2 ? 'single_choice' : (modelNumber(answer) ? 'numeric' : 'open_response');
  if (type === 'multiple_select') {
    const options = rows(a?.options);
    const correct = Array.isArray(a?.correct) ? a.correct.filter(Number.isInteger) : [];
    if (options.length >= 2 && correct.length) {
      return {type, options, correct, partialCredit: a.partial_credit || 'proportional', selectAll: true};
    }
  }
  if (type === 'matching') {
    const left = rows(a?.left), right = rows(a?.right);
    if (left.length >= 2 && right.length >= left.length) {
      return {type, left, right, partialCredit: a.partial_credit || 'one point per pair'};
    }
  }
  if (type === 'ordering') {
    const steps = rows(a?.steps);
    if (steps.length >= 2) return {type, steps, partialCredit: a.partial_credit || 'adjacent pair credit'};
  }
  if (type === 'numeric' && a && typeof a.target === 'number') {
    return {type, target: a.target, tolerance: Number(a.tolerance) || 0, unit: typeof a.unit === 'string' ? a.unit : ''};
  }
  if (type === 'open_response') {
    const rubric = (Array.isArray(a?.rubric) ? a.rubric : []).filter(c => c && typeof c.id === 'string' && typeof c.label === 'string')
      .map(c => ({id: c.id, label: c.label, weight: Number(c.weight) || 1}));
    return {type, rubric};
  }
  if (type === 'single_choice' && choices.length >= 2) {
    return {type, options: choices.map((text, i) => ({id: `o${i + 1}`, text})), correct: raw?.correct, partialCredit: 'all or nothing'};
  }
  if (type === 'single_choice') {
    const options = rows(a?.options);
    if (options.length >= 2) {
      return {type, options, correct: a.correct, partialCredit: 'all or nothing'};
    }
  }
  return {type: modelNumber(answer) ? 'numeric' : 'open_response', rubric: []};
}

export function normalizeItem(raw) {
  if (!raw || typeof raw !== 'object' || !CARD_ID.test(String(raw.card_id || ''))) return null;
  const prompt = text(raw.prompt).trim(), answer = text(raw.answer).trim();
  if (!prompt) return null;
  const rawChoices = Array.isArray(raw.choices) ? raw.choices.filter(c => typeof c === 'string' && c.trim()) : [];
  const assessment = normalizeAssessment(raw, rawChoices, answer);
  assessment.serverGraded = Boolean(raw.assessment && typeof raw.assessment === 'object');
  const choices = rawChoices.length >= 2 ? rawChoices
    : (assessment.type === 'single_choice' ? assessment.options.map(option => option.text) : []);
  let correct = Number.isInteger(raw.correct) && raw.correct >= 0 && raw.correct < choices.length ? raw.correct
    : (assessment.type === 'single_choice' && Number.isInteger(assessment.correct)
      && assessment.correct >= 0 && assessment.correct < choices.length ? assessment.correct : null);
  let displayChoices = choices;
  let displayOriginal = choices.map((_, index) => index);
  if (choices.length >= 2) {
    const order = shuffledSteps(choices.map((choice, index) => ({id: `o${index}`, text: choice, original: index})), raw.card_id);
    displayChoices = order.map(row => row.text);
    displayOriginal = order.map(row => row.original);
    correct = correct === null ? null : order.findIndex(row => row.original === correct);
  }
  return {cardId: raw.card_id, prompt, answer, hint: text(raw.hint).trim(), choices: choices.length >= 2 ? choices : [],
    displayChoices: displayChoices.length >= 2 ? displayChoices : [],
    displayOriginal: displayChoices.length >= 2 ? displayOriginal : [],
    correct: displayChoices.length >= 2 ? correct : null, assessment,
    due: raw.schedule?.status === 'unknown' ? null : raw.schedule?.due !== false,
    status: text(raw.schedule?.status), dueAt: text(raw.schedule?.due_at), tutor: raw.origin === 'tutor',
    topic: text(raw.topic_title).trim()}; // G3: a mixed round's item names its topic
}

/** POST /practice/mixed (R17 K10 G3) -> {status, practised, set}. The set is shaped like a normalizeSets
 * set with its items in the server's interleaved order; its scope "mix" is not a practice scope, so it
 * never lists among the saved sets. */
export function normalizeMixed(raw) {
  const s = raw?.set;
  const items = s && SET_ID.test(String(s.set_id || '')) && Array.isArray(s.items) ? s.items.map(normalizeItem).filter(Boolean) : [];
  return {status: text(raw?.status), practised: Number(raw?.practised_topics) || 0,
    set: items.length ? {id: s.set_id, kind: 'quiz', scope: 'mix', tutor: false, title: 'Mixed practice', items, count: items.length,
      due: items.filter(i => i.due).length, createdAt: text(s.created_at), topics: new Set(items.map(i => i.topic).filter(Boolean)).size} : null};
}

export function normalizeSets(raw, wordsFor = () => '') {
  const sets = (Array.isArray(raw?.sets) ? raw.sets : []).filter(s => s && SET_ID.test(String(s.set_id || '')) && isScope(s.scope))
    .map(s => {
      const items = (Array.isArray(s.items) ? s.items : []).map(normalizeItem).filter(Boolean);
      return {id: s.set_id, kind: s.kind === 'flashcards' ? 'flashcards' : 'quiz', scope: s.scope, tutor: s.source === 'tutor',
        title: plainSetTitle(s.title, s.kind, wordsFor(s.scope)), items, count: items.length,
        due: items.filter(i => i.due).length, createdAt: text(s.created_at)};
    }).filter(s => s.count > 0);
  const guide = raw?.guide && typeof raw.guide === 'object' ? raw.guide : {};
  const counts = raw?.due_state === 'ready' && Number.isSafeInteger(raw.due_review_count) && Number.isSafeInteger(raw.new_card_count)
    ? {reviews: raw.due_review_count, fresh: raw.new_card_count}
    : null;
  return {sets, guide: {state: text(guide.state) || 'unknown', outline: guideOutline(raw)},
    cardCounts: counts, cardCountsUnavailable: raw?.due_state === 'unavailable'};
}

/** Record one answer; the server returns the card's next schedule. The set it was given in is named, because a
 * section's recall items sit in its quiz AND its flashcards with one card id: without it the server filed the
 * review under whichever set was saved first, so a quiz miss could count as a flashcard lapse (R17 K5). */
export function recordReview(api, cardId, grade, setId = null) {
  return api.post(api.paths.cardReview(cardId), SET_ID.test(String(setId || '')) ? {grade, set_id: setId} : {grade});
}

export function practicePath(api, courseId, scope) {
  return api.paths.practice(courseId) + (scope ? `?scope=${encodeURIComponent(scope)}` : '');
}

/** "Next review tomorrow" from a card schedule; '' when the server sent none. */
export function nextReviewText(schedule) {
  const days = Number(schedule?.interval_days);
  if (!Number.isFinite(days) || days < 0) return '';
  if (days === 0) return 'You will see this card again later today.';
  if (days === 1) return 'Next review: tomorrow.';
  return `Next review: in ${Math.round(days)} days.`;
}

export const GRADES = Object.freeze({again: 1, partly: 2, hard: 3, good: 4, easy: 5});

/* ----- typed numeric answers (R17 K10 G7) -----
 * parseNumber() is the ONE number parser: it reads the value a model answer ends on AND what the
 * learner types, so the two never disagree on a format. A fixed grammar, never eval: an optional
 * sign, digits with a decimal point (or one decimal comma), an optional exponent (1e-3,
 * 2.84\times10^{-4}), an optional fraction a/b or \frac{a}{b}, and an optional percent sign.
 * As in the Learning Protocol's method cards (tools/method_cards/latexlite.py), a written decimal
 * is a rounded value: it matches anything within half a unit of its last written place. */
const MANTISSA = String.raw`(\d+(?:\.\d*)?|\.\d+)`;
const NUMBER_RE = new RegExp(String.raw`^([+-]?)${MANTISSA}(?:e([+-]?\d{1,3})|\*10\^\{?([+-]?\d{1,3})\}?)?(?:/${MANTISSA})?(%)?$`, 'i');

function numberText(raw) {
  let s = String(raw ?? '').normalize('NFKC').trim();
  if (!s || s.length > 80) return '';
  s = s.replace(/\$/g, '').replace(/\\left|\\right|\\[,;:! ]|\{,\}/g, '')   // TeX spacing; {,} groups thousands
    .replace(/\\[dt]?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}/g, '$1/$2').replace(/\\[dt]?frac(\d)(\d)/g, '$1/$2')
    .replace(/\\(?:times|cdot)|[\u00d7\u00b7]/g, '*').replace(/\\%/g, '%').replace(/[\u2212\u2012\u2013]/g, '-').replace(/\s+/g, '');
  if (/^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?%?$/.test(s) && (s.includes('.') || s.split(',').length > 2)) s = s.replace(/,/g, '');
  else if (/^[+-]?\d*,\d+%?$/.test(s)) s = s.replace(',', '.');                  // one comma: a decimal comma
  return s;
}

/** {value, places, digits, exact} for one written number, or null. `places` is the last written
 * decimal place of a decimal (null for an integer or a fraction, which are exact). */
export function parseNumber(raw) {
  const m = NUMBER_RE.exec(numberText(raw));
  if (!m) return null;
  const [, sign, mantissa, e1, e2, denominator, percent] = m;
  const exp = Number(e1 ?? e2 ?? 0);
  let value = Number(mantissa) * 10 ** exp;
  if (denominator !== undefined) {
    const d = Number(denominator);
    if (!d) return null;
    value /= d;
  }
  if (percent) value /= 100;
  if (sign === '-') value = -value;
  if (!Number.isFinite(value)) return null;
  const dot = mantissa.indexOf('.');
  const places = denominator === undefined && dot >= 0 ? (mantissa.length - dot - 1) - exp + (percent ? 2 : 0) : null;
  return {value, places, digits: mantissa.replace('.', '').replace(/^0+/, '').length || 1, exact: places === null};
}

/** The number a model answer ends on, or null when it is not a numeric answer. One `$...$` chain
 * ("$\binom{9}{3}=84$.") gives its last value; plain text must be a number or "name = number". */
export function modelNumber(answer) {
  let s = String(answer ?? '').trim().replace(/[.;]\s*$/, '').trim();
  if (!s || s.length > 240) return null;
  s = s.replace(/\\approx|\u2248/g, '=');
  if (s.includes('$')) {
    if (!/^\$[^$]+\$$/.test(s)) return null;
    s = s.slice(1, -1);
  } else if (s.includes('=') && !/^[A-Za-z][A-Za-z0-9_{}]*\s*=\s*[^=]+$/.test(s)) return null;
  const sides = s.split(/(?<![<>])=/);
  return parseNumber(sides[sides.length - 1]);
}

/** Does a typed number match the model's? A decimal model is rounded, so anything within half a unit
 * of its last place matches (0.333 accepts 1/3, not 0.4). An exact model (integer or fraction) also
 * accepts a typed decimal of 3 or more significant digits rounded the same way (4/3 accepts 1.33). */
export function numbersMatch(model, typed) {
  if (!model || !typed) return false;
  let tol = 1e-9 * Math.max(1, Math.abs(model.value));
  if (!model.exact) tol = Math.max(tol, 0.5 * 10 ** -model.places);
  else if (!typed.exact && typed.digits >= 3) tol = Math.max(tol, 0.5 * 10 ** -typed.places);
  return Math.abs(model.value - typed.value) <= tol * (1 + 1e-9) + 1e-12;
}

let richSeq = 0;
/** Put text into an element now, then swap in the server-rendered version (math,
 * code, lists) when it arrives. A failed render keeps the plain text, and a render
 * that lands after the element got new text is dropped. */
export function richInto(ctx, el, value) {
  const token = String((richSeq += 1));
  el.dataset.rich = token;
  el.textContent = value;
  if (ctx && typeof ctx.render === 'function' && value) {
    Promise.resolve(ctx.render(value)).then(frag => {
      if (frag && frag.childNodes?.length && el.isConnected && el.dataset.rich === token) el.replaceChildren(frag);
    }).catch(() => {});
  }
  return el;
}

/** Inline version of richInto: unwraps a single <p> wrapper cleanly while keeping math/code rich markup. */
export function richInlineInto(ctx, el, value) {
  const token = String((richSeq += 1));
  el.dataset.rich = token;
  el.textContent = value;
  if (ctx && typeof ctx.render === 'function' && value) {
    Promise.resolve(ctx.render(value)).then(frag => {
      if (!frag || !frag.childNodes?.length || !el.isConnected || el.dataset.rich !== token) return;
      el.replaceChildren(frag);
      if (el.children.length === 1 && el.firstElementChild?.tagName === 'P') {
        el.replaceChildren(...el.firstElementChild.childNodes);
      }
    }).catch(() => {});
  }
  return el;
}

export const ROUND_SIZE = 10;
/** Due reviews first, the longest overdue first; then new cards; then the rest; at most ROUND_SIZE.
 * New cards count as due, so they used to come first in set order and a capped round could leave a
 * nine-day-overdue review out (R17 K5). Items with no schedule keep their order. */
export function roundOf(items, size = ROUND_SIZE) {
  const at = i => { const t = Date.parse(i.dueAt || ''); return Number.isFinite(t) ? t : Infinity; };
  const reviews = items.filter(i => i.due && i.status !== 'new').sort((a, b) => at(a) - at(b));
  const fresh = items.filter(i => i.due && i.status === 'new');
  return reviews.concat(fresh, items.filter(i => !i.due)).slice(0, size);
}

/** A stable display order that is not simply the authored answer order. */
export function shuffledSteps(steps, seedText) {
  const out = steps.slice();
  let seed = 2166136261;
  for (const ch of String(seedText || '')) seed = Math.imul(seed ^ ch.charCodeAt(0), 16777619) >>> 0;
  for (let i = out.length - 1; i > 0; i -= 1) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    const j = seed % (i + 1);
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Evidence that a quiz round really finished: every question answered and every review saved. */
export function quizCompletion(results, total) {
  const answered = Array.isArray(results) ? results.length : 0;
  const saved = Array.isArray(results) ? results.filter(row => row?.saved && row.eventId).length : 0;
  return {answered, saved, total, complete: total > 0 && answered === total && saved === total};
}

/** Short, deterministic pattern statements for the result screen. It never claims a learning style. */
export function quizPatternAnalysis(items, results) {
  const rows = Array.isArray(items) ? items : [];
  const byCard = new Map((Array.isArray(results) ? results : []).map(row => [row.cardId, row]));
  const labels = {single_choice: 'single-choice', multiple_select: 'multiple-select', matching: 'matching',
    ordering: 'ordering', numeric: 'numeric', open_response: 'written-answer'};
  const groups = new Map();
  for (const item of rows) {
    const result = byCard.get(item.cardId);
    if (!result || result.ok) continue;
    const kind = item.assessment?.type || 'written';
    const group = groups.get(kind) || {missed: 0, total: 0, verb: 'missed'};
    group.missed += 1;
    groups.set(kind, group);
  }
  for (const item of rows) {
    const group = groups.get(item.assessment?.type || 'written');
    if (group) group.total += 1;
  }
  return Array.from(groups.entries())
    .sort((a, b) => b[1].missed - a[1].missed || a[0].localeCompare(b[0]))
    .map(([kind, row]) => `${labels[kind] || 'question'} ${row.verb} ${row.missed} of ${row.total}`);
}

/** A quiz round in a native dialog. Multiple-choice items are marked at once; open
 * questions show the model answer and the learner says how well they knew it.
 * onDone(results) runs when the dialog closes. */
export function openQuiz(ctx, set, {scopeWords = '', onDone = null, items: given = null, title = 'Check your understanding'} = {}) {
  const items = given || roundOf(set.items);
  const results = [];
  const total = items.length;
  let index = 0, usedHint = false, graded = false;
  let target = null; // G7: the model answer's number, when it is one
  let orderIds = [];
  const pendingSaves = new Set();
  let notified = false;
  const progress = h('p', {class: 'lh-small', dataset: {part: 'quiz-count'}});
  const stage = h('div', {dataset: {part: 'quiz-stage'}});
  const feedback = h('p', {class: 'lh-feedback', attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'quiz-feedback'}});
  const saveNote = h('p', {class: 'lh-small', attrs: {'aria-live': 'polite'}});
  const primary = button('Check answer', {primary: true, cls: 'lh-quiz-primary'});
  const closeBtn = h('button', {type: 'button', class: 'lh-btn', text: 'Close', dataset: {close: ''}});
  const actions = h('div', {class: 'lh-dlg-actions lh-split'}, closeBtn, primary);
  const where = scopeWords ? ` · ${scopeWords}` : '';
  const handle = ctx.dialog({
    title,
    description: `Quiz${where} · ${total} ${total === 1 ? 'question' : 'questions'}${set.count > total ? ` from ${set.count}` : ''}`,
    body: () => h('div', {dataset: {part: 'quiz'}}, progress, stage, feedback, saveNote, actions),
    actions: [], className: 'lh-quiz-dialog',
  });
  closeBtn.addEventListener('click', () => handle.close(null));
  handle.done.then(async () => {
    if (notified) return;
    notified = true;
    await Promise.allSettled(Array.from(pendingSaves));
    if (onDone) onDone(results, quizCompletion(results, total));
  });

  async function saveRow(row) {
    saveNote.textContent = 'Saving your answer…';
    const pending = (async () => {
      try {
        const out = await recordReview(ctx.api, row.cardId, row.grade, set?.id);
        row.saved = true;
        row.eventId = text(out?.event_id);
        saveNote.textContent = nextReviewText(out?.schedule);
      } catch (err) {
        saveNote.replaceChildren(h('span', {class: 'lh-error-text', text: `This answer was not saved. ${friendlyError(err)} `}),
          button('Try saving again', {onClick: () => saveRow(row)}));
      }
    })();
    pendingSaves.add(pending);
    try {
      await pending;
    } finally {
      pendingSaves.delete(pending);
    }
  }

  async function save(item, grade, ok) {
    const row = {cardId: item.cardId, grade, ok, saved: false, prompt: item.prompt,
      kind: item.assessment?.type || (item.displayChoices.length ? 'single_choice' : 'written'),
      topic: item.topic || ''};
    results.push(row);
    return saveRow(row);
  }

  function finishStep(item, grade, ok, chosenText = '') {
    graded = true;
    save(item, grade, ok);
    if (!ok && ctx.store?.get?.().course?.id) {
      const topicLine = item.topic ? ` (Topic: ${item.topic})` : '';
      const chosenLine = chosenText ? `\nMy chosen answer: ${chosenText}` : '';
      const request = `I missed this practice question${topicLine}:\n${item.prompt}${chosenLine}\n`
        + 'Help me pinpoint the misconception, contrast the rule briefly, and give me one quick follow-up check.';
      stage.append(h('div', {class: 'lh-row', style: {'margin-top': '10px'}},
        button('Drill this with tutor', {icon: 'chat', attrs: {'data-part': 'quiz-drill-tutor'}, onClick: () => {
          handle.close(null);
          setTimeout(() => askTutor(ctx, ctx.store.get().course.id, request), 0);
        }})));
    }
    primary.querySelector('span').textContent = index + 1 < total ? 'Next question' : 'See my result';
    primary.hidden = false;
    primary.focus();
  }

  /** Extended formats are graded once, on the server, and their review is already filed. */
  function finishServer(item, out) {
    const verdict = out?.score?.verdict || 'wrong';
    const ok = verdict === 'right';
    results.push({cardId: item.cardId, grade: out?.quality || GRADES.again, ok, saved: true,
      prompt: item.prompt, eventId: text(out?.event_id), kind: item.assessment?.type,
      topic: item.topic || ''});
    saveNote.textContent = nextReviewText(out?.schedule);
    graded = true;
    primary.disabled = false;
    primary.querySelector('span').textContent = index + 1 < total ? 'Next question' : 'See my result';
    primary.hidden = false;
    primary.focus();
  }

  function serverResult(out, item) {
    const score = out?.score || {};
    const verdict = score.verdict || 'wrong';
    const words = {right: 'Correct', partly: 'Partly correct', wrong: 'Not yet'}[verdict] || 'Checked';
    const tone = verdict === 'right' ? 'success' : verdict === 'partly' ? 'warning' : 'danger';
    const stats = h('div', {class: 'lh-assessment-summary', dataset: {part: 'assessment-score'}},
      h('div', {class: 'lh-assessment-stat'}, h('span', {class: 'lh-kicker', text: 'Result'}), h('strong', {text: words})),
      h('div', {class: 'lh-assessment-stat'}, h('span', {class: 'lh-kicker', text: 'Score'}),
        h('strong', {text: `${score.earned ?? 0} / ${score.total ?? 0}`})),
      h('div', {class: 'lh-assessment-stat'}, h('span', {class: 'lh-kicker', text: 'Percent'}),
        h('strong', {text: `${score.percent ?? 0}%`})));
    const feedback = (Array.isArray(out?.feedback) ? out.feedback : []).map(line => h('li', {text: line}));
    const criteria = (Array.isArray(out?.criteria) ? out.criteria : []).map(row =>
      h('li', {dataset: {met: String(row.met === true)}}, h('strong', {text: row.label}), ` · ${row.weight} point${row.weight === 1 ? '' : 's'}`));
    const tutorReview = item.assessment?.type === 'open_response'
      ? button('Review with tutor', {icon: 'chat', onClick: () => {
        const rubric = (item.assessment.rubric || []).map(c => c.label).join('; ');
        const response = stage.querySelector('textarea')?.value || '';
        const request = `Review my open-response answer against the course sources and these rubric criteria: ${rubric}. `
          + `Question: ${item.prompt}\nMy answer: ${response}\n`
          + 'Give criterion-level feedback, identify the single most important correction, and do not award mastery.';
        handle.close(null);
        setTimeout(() => askTutor(ctx, ctx.store.get().course.id, request), 0);
      }}) : null;
    return h('div', {class: 'lh-panel-box', dataset: {part: 'assessment-result', state: verdict}},
      stats,
      h('p', {class: `lh-badge lh-tone-${tone}`, text: words}),
      feedback.length ? h('ul', {class: 'lh-small'}, feedback) : null,
      criteria.length ? h('ul', {class: 'lh-rubric', attrs: {'aria-label': 'Rubric criteria'}}, criteria) : null,
      out?.correct !== undefined && out?.correct !== null
        ? h('details', {class: 'lh-hint'}, h('summary', {text: 'See the keyed answer'}),
          h('pre', {class: 'lh-step-work', text: typeof out.correct === 'string' ? out.correct : JSON.stringify(out.correct, null, 2)}))
        : null,
      tutorReview ? h('div', {class: 'lh-row', style: {'margin-top': '10px'}}, tutorReview) : null);
  }

  async function checkExtended(item, response) {
    const courseId = ctx.store?.get?.().course?.id;
    if (!courseId || !set?.id) {
      feedback.textContent = 'This question is not connected to a saved set, so it cannot be checked.';
      feedback.className = 'lh-feedback no';
      return;
    }
    primary.disabled = true;
    feedback.textContent = 'Checking your answer…';
    feedback.className = 'lh-feedback';
    try {
      const out = await ctx.api.post(ctx.api.paths.assessmentGrade(), {
        course_id: courseId, set_id: set.id, card_id: item.cardId, response,
      });
      feedback.textContent = '';
      stage.append(serverResult(out, item));
      finishServer(item, out);
    } catch (err) {
      feedback.textContent = `This answer could not be checked. ${friendlyError(err)}`;
      feedback.className = 'lh-feedback no';
      primary.disabled = false;
    }
  }

  /** The learner's own grade. `suggest` (G7) pre-selects the grade a checked number calls for: it is
   * marked pressed and takes focus, so Enter confirms it, and any other grade can still be chosen. */
  function selfGrade(item, suggest = null) {
    const group = h('div', {class: 'lh-rate', attrs: {role: 'group', 'aria-label': 'How well did you know it?'}, dataset: {part: 'self-grade'}},
      [['I knew it', GRADES.good, true], ['Partly', GRADES.partly, false], ['Not yet', GRADES.again, false]].map(([label, grade, ok]) =>
        button(label, {primary: grade === suggest, attrs: suggest === null ? {} : {'aria-pressed': String(grade === suggest)},
          onClick: () => { group.querySelectorAll('button').forEach(b => { b.disabled = true; }); feedback.textContent = ok ? 'Well done.' : 'Thanks. This one will come back sooner.'; feedback.className = `lh-feedback ${ok ? 'ok' : ''}`; finishStep(item, grade, ok); }})));
    return group;
  }

  /** G3: an item of a mixed round names its topic, but only once it is answered: telling the topics
   * apart is part of the practice (interleaving-policy.md, "require identification"). */
  function topicTag(item) {
    return item.topic ? h('p', {class: 'lh-small', dataset: {part: 'quiz-topic'}, text: `Topic: ${item.topic}`}) : null;
  }

  function reveal(item) {
    return item.answer ? h('div', {class: 'lh-reveal', dataset: {part: 'answer'}}, h('p', {class: 'lh-kicker', text: 'Model answer'}), richInto(ctx, h('div'), item.answer)) : null;
  }

  function show() {
    graded = false; usedHint = false; target = null; orderIds = [];
    primary.disabled = false;
    feedback.textContent = ''; feedback.className = 'lh-feedback'; saveNote.textContent = '';
    const item = items[index];
    progress.textContent = `Question ${index + 1} of ${total}`;
    const promptId = uid('lh-quiz-prompt');
    const prompt = richInto(ctx, h('div', {id: promptId, class: 'lh-quiz-prompt'}), item.prompt);
    const hint = item.hint ? h('details', {class: 'lh-hint', onToggle: e => { if (e.target.open) usedHint = true; }},
      h('summary', {text: 'Show a hint'}), richInto(ctx, h('div'), item.hint)) : null;
    const kind = item.assessment?.type || (item.displayChoices.length ? 'single_choice' : (modelNumber(item.answer) ? 'numeric' : 'open_response'));
    const kindLabel = h('span', {class: 'lh-badge lh-tone-accent lh-question-kind', dataset: {part: 'question-kind'},
      text: ({single_choice: 'Single choice', multiple_select: 'Select all that apply', matching: 'Matching',
        ordering: 'Put in order', numeric: 'Numeric answer', open_response: 'Written answer'})[kind] || 'Question'});
    if (kind === 'multiple_select') {
      const name = uid('lh-quiz-multi');
      const opts = item.assessment.options.map((choice, i) => {
        const id = uid('lh-opt');
        return h('div', {class: 'lh-opt', dataset: {choice: String(i)}},
          h('input', {type: 'checkbox', name, id, value: String(i), onChange: () => {
            if (!graded) primary.disabled = !stage.querySelector('input:checked');
          }}), richInlineInto(ctx, h('label', {attrs: {for: id}}), choice.text));
      });
      replace(stage, h('fieldset', {class: 'lh-quiz-q', attrs: {'aria-labelledby': promptId}}, prompt, kindLabel,
        h('p', {class: 'lh-small', text: `Select all that apply. ${item.assessment.partialCredit}.`}), opts), hint);
      primary.querySelector('span').textContent = 'Check choices';
      primary.disabled = true;
      primary.hidden = false;
      stage.querySelector('input').focus();
    } else if (kind === 'matching') {
      const rows = item.assessment.left.map((left, i) => {
        const id = uid('lh-match');
        const select = h('select', {class: 'lh-select', id, dataset: {left: left.id}},
          h('option', {value: '', text: 'Choose the match…'}),
          item.assessment.right.map(right => h('option', {value: right.id, text: right.text})));
        const control = createCustomSelect(select, {label: `Match for ${left.text}`, part: `quiz-match-${left.id}`, compact: true});
        return h('div', {class: 'lh-match-row'}, richInlineInto(ctx, h('span'), left.text),
          h('label', {class: 'lh-vh', attrs: {for: id}, text: `Match for ${left.text}`}), control.el);
      });
      replace(stage, h('div', {class: 'lh-quiz-q'}, prompt, kindLabel,
        h('p', {class: 'lh-small', text: `Choose one match for each item. ${item.assessment.partialCredit}.`}),
        h('div', {class: 'lh-match'}, rows)), hint);
      primary.querySelector('span').textContent = 'Check matches';
      primary.hidden = false;
      stage.querySelector('.lh-select-trigger').focus();
    } else if (kind === 'ordering') {
      orderIds = shuffledSteps(item.assessment.steps, item.cardId).map(row => row.id);
      const byId = new Map(item.assessment.steps.map(row => [row.id, row.text]));
      const list = h('ol', {class: 'lh-order', dataset: {part: 'ordering'}});
      const draw = focusId => {
        replace(list, orderIds.map((id, i) => {
          const up = button('↑', {attrs: {title: 'Move up', 'aria-label': `Move item ${i + 1} up`}, onClick: () => move(i, -1)});
          const down = button('↓', {attrs: {title: 'Move down', 'aria-label': `Move item ${i + 1} down`}, onClick: () => move(i, 1)});
          up.disabled = i === 0; down.disabled = i === orderIds.length - 1;
          return h('li', {dataset: {step: id}}, richInlineInto(ctx, h('span'), byId.get(id)), h('div', {class: 'lh-order-move'}, up, down));
        }));
        const target = focusId && list.querySelector(`[data-step="${focusId}"] button:enabled`);
        if (target) target.focus({preventScroll: true});
      };
      const move = (from, delta) => {
        const to = from + delta;
        if (to < 0 || to >= orderIds.length) return;
        [orderIds[from], orderIds[to]] = [orderIds[to], orderIds[from]];
        draw(orderIds[to]);
        feedback.textContent = `Moved to position ${to + 1}.`;
      };
      draw();
      replace(stage, h('div', {class: 'lh-quiz-q'}, prompt, kindLabel,
        h('p', {class: 'lh-small', text: `Move the steps into order using the buttons. ${item.assessment.partialCredit}.`}),
        list), hint);
      primary.querySelector('span').textContent = 'Check order';
      primary.hidden = false;
      list.querySelector('button:enabled').focus();
    } else if (item.displayChoices.length) {
      const name = uid('lh-quiz-opt');
      const opts = item.displayChoices.map((choice, i) => {
        const id = uid('lh-opt');
        return h('div', {class: 'lh-opt', dataset: {choice: String(i)}}, h('input', {type: 'radio', name, id, value: String(i),
          onChange: () => { if (!graded) primary.disabled = false; }}),
          richInlineInto(ctx, h('label', {attrs: {for: id}}), choice));
      });
      replace(stage, h('fieldset', {class: 'lh-quiz-q', attrs: {'aria-labelledby': promptId}}, prompt, kindLabel, opts), hint);
      primary.querySelector('span').textContent = 'Check answer';
      primary.disabled = true;
      primary.hidden = false;
      stage.querySelector('input').focus();
    } else if ((target = modelNumber(item.answer))) {
      // G7: the model answer is a number, so the learner types one and it is checked.
      const fieldId = uid('lh-quiz-answer');
      const box = h('input', {class: 'lh-input', id: fieldId, type: 'text', dataset: {part: 'number-answer'},
        attrs: {inputmode: 'decimal', autocomplete: 'off', spellcheck: 'false'},
        onKeydown: e => { if (e.key === 'Enter' && !graded && !box.readOnly) { e.preventDefault(); check(); } }});
      replace(stage, h('div', {class: 'lh-quiz-q'}, prompt, kindLabel,
        h('label', {class: 'lh-label', attrs: {for: fieldId}, text: 'Your answer: a number, a decimal, a fraction such as 1/3, or a percentage'}), box), hint);
      primary.querySelector('span').textContent = 'Check answer';
      primary.hidden = false;
      box.focus();
    } else {
      const fieldId = uid('lh-quiz-answer');
      const count = h('p', {class: 'lh-small lh-char-count', attrs: {'aria-live': 'polite'}});
      const rubric = item.assessment?.rubric || [];
      replace(stage, h('div', {class: 'lh-quiz-q'}, prompt,
        kindLabel,
        h('label', {class: 'lh-label', attrs: {for: fieldId}, text: 'Your answer (only you see it)'}),
        h('textarea', {class: 'lh-input', id: fieldId, rows: 5, attrs: {spellcheck: 'true', maxlength: '8000'},
          onInput: e => { const n = e.target.value.trim().length; count.textContent = `${n} characters`; }}),
        rubric.length ? h('div', {class: 'lh-panel-box'}, h('p', {class: 'lh-kicker', text: 'Your answer will be checked for'}),
          h('ul', {class: 'lh-rubric'}, rubric.map(c => h('li', null, h('strong', {text: c.label}), ` · ${c.weight} point${c.weight === 1 ? '' : 's'}`)))) : null,
        count), hint);
      primary.querySelector('span').textContent = rubric.length ? 'Check my answer' : 'Show the answer';
      primary.hidden = false;
      stage.querySelector('textarea').focus();
    }
  }

  function check() {
    const item = items[index];
    const kind = item.assessment?.type;
    if (kind === 'single_choice' && item.assessment?.serverGraded && item.assessment.options?.length) {
      const picked = stage.querySelector('input:checked');
      if (!picked) { feedback.textContent = 'Pick an answer first.'; feedback.className = 'lh-feedback'; return; }
      stage.querySelectorAll('input').forEach(r => { r.disabled = true; });
      checkExtended(item, {choice: item.displayOriginal[Number(picked.value)]});
      return;
    }
    if (kind === 'multiple_select') {
      const picked = Array.from(stage.querySelectorAll('input[type="checkbox"]:checked')).map(el => Number(el.value));
      if (!picked.length) { feedback.textContent = 'Select at least one answer first.'; feedback.className = 'lh-feedback'; return; }
      stage.querySelectorAll('input').forEach(el => { el.disabled = true; });
      checkExtended(item, {choices: picked});
      return;
    }
    if (kind === 'matching') {
      const pairs = Object.fromEntries(Array.from(stage.querySelectorAll('select[data-left]'))
        .map(el => [el.dataset.left, el.value]));
      if (Object.values(pairs).some(value => !value)) {
        feedback.textContent = 'Choose a match for every item first.';
        feedback.className = 'lh-feedback';
        return;
      }
      stage.querySelectorAll('select').forEach(el => { el.disabled = true; });
      checkExtended(item, {pairs});
      return;
    }
    if (kind === 'ordering') {
      stage.querySelectorAll('button').forEach(el => { el.disabled = true; });
      checkExtended(item, {order: orderIds});
      return;
    }
    if (kind === 'numeric' && item.assessment && typeof item.assessment.target === 'number') {
      const box = stage.querySelector('[data-part="number-answer"]');
      if (!box.value.trim()) { feedback.textContent = 'Type a number first.'; feedback.className = 'lh-feedback'; return; }
      box.readOnly = true;
      checkExtended(item, {value: box.value});
      return;
    }
    if (kind === 'open_response' && Array.isArray(item.assessment?.rubric) && item.assessment.rubric.length) {
      const box = stage.querySelector('textarea');
      if (!box.value.trim()) { feedback.textContent = 'Write an answer first.'; feedback.className = 'lh-feedback'; return; }
      box.readOnly = true;
      checkExtended(item, {text: box.value});
      return;
    }
    if (item.displayChoices.length) {
      const picked = stage.querySelector('input:checked');
      if (!picked) { feedback.textContent = 'Pick an answer first.'; feedback.className = 'lh-feedback'; return; }
      stage.querySelectorAll('input').forEach(r => { r.disabled = true; });
      if (item.correct === null) {
        primary.hidden = true;
        stage.append(reveal(item) || '', topicTag(item) || '', selfGrade(item));
        return;
      }
      const pickedIdx = Number(picked.value);
      const ok = pickedIdx === item.correct;
      stage.querySelector(`[data-choice="${item.correct}"]`).classList.add('right');
      if (!ok) picked.closest('.lh-opt').classList.add('wrong');
      if (ok) feedback.textContent = 'Correct.';
      else feedback.replaceChildren('Not quite. The answer is: ', richInlineInto(ctx, h('span', {class: 'lh-quiz-answer'}), item.displayChoices[item.correct]));
      feedback.className = `lh-feedback ${ok ? 'ok' : 'no'}`;
      const answer = reveal(item);
      if (answer) stage.append(answer);
      stage.append(topicTag(item) || '');
      const chosenText = typeof item.displayChoices[pickedIdx] === 'string' ? item.displayChoices[pickedIdx] : '';
      finishStep(item, ok ? (usedHint ? GRADES.hard : GRADES.good) : GRADES.again, ok, chosenText);
    } else if (target) {
      // G7: check the typed number with the model answer's tolerance and suggest the grade. Words, or an
      // empty box, fall back to self-grading with nothing suggested.
      const box = stage.querySelector('[data-part="number-answer"]');
      const typed = parseNumber(box.value);
      const ok = typed ? numbersMatch(target, typed) : null;
      box.readOnly = true;
      primary.hidden = true;
      if (ok !== null) {
        feedback.textContent = ok ? 'Correct. Your number matches the model answer.' : 'Not quite. Your number does not match the model answer.';
        feedback.className = `lh-feedback ${ok ? 'ok' : 'no'}`;
      } else if (box.value.trim()) feedback.textContent = 'That is not a number this check can read, so grade it yourself.';
      const suggest = ok === null ? null : (ok ? GRADES.good : GRADES.again);
      stage.dataset.check = ok === null ? 'self' : (ok ? 'right' : 'wrong');
      stage.append(reveal(item) || '', topicTag(item) || '', ok === null ? '' : h('p', {class: 'lh-small', dataset: {part: 'grade-suggestion'},
        text: 'Suggested from your answer. Pick another grade if you disagree.'}), selfGrade(item, suggest));
      stage.querySelector(`[data-part="self-grade"] ${suggest === null ? 'button' : '[aria-pressed="true"]'}`).focus();
    } else {
      stage.querySelector('textarea').readOnly = true;
      primary.hidden = true;
      stage.append(reveal(item) || h('p', {class: 'lh-small', text: 'This question has no model answer yet. Compare with your notes.'}), topicTag(item) || '', selfGrade(item));
      stage.querySelector('[data-part="self-grade"] button').focus();
    }
  }

  function summary() {
    const right = results.filter(r => r.ok).length;
    const missed = items.filter(i => !results.some(r => r.cardId === i.cardId && r.ok));
    const analysis = quizPatternAnalysis(items, results);
    const failed = results.filter(row => !row.saved);
    const head = h('h3', {text: `You knew ${right} of ${total}`, attrs: {tabindex: '-1'}, dataset: {part: 'quiz-result'}});
    progress.textContent = 'Round finished';
    feedback.textContent = ''; saveNote.textContent = results.some(r => !r.saved) ? 'Some answers were not saved.' : 'Your answers are saved. Weak spots update after every round.';
    replace(stage, head,
      missed.length ? [h('p', {class: 'lh-small', text: 'Worth another look:'}), h('ul', {class: 'lh-quiz-missed'}, missed.map(i => richInlineInto(ctx, h('li'), i.prompt.length > 140 ? i.prompt.slice(0, 137) + '…' : i.prompt)))] : h('p', {text: 'Every question answered well.'}),
      failed.length ? h('div', {class: 'lh-banner error', dataset: {part: 'quiz-save-error'}},
        h('p', {text: `${failed.length} ${failed.length === 1 ? 'answer was' : 'answers were'} not saved. This round cannot count as complete until they are.`}),
        button('Retry saving failed answers', {primary: true, onClick: async () => {
          await Promise.all(failed.map(row => saveRow(row)));
          summary();
        }})) : null,
      analysis.length ? h('div', {class: 'lh-panel-box', dataset: {part: 'quiz-pattern'}},
        h('p', {class: 'lh-kicker', text: 'Pattern in this round'}),
        h('ul', {class: 'lh-small'}, analysis.map(line => h('li', {text: line})))) : null);
    primary.hidden = !missed.length;
    if (missed.length) primary.querySelector('span').textContent = 'Practice the missed ones';
    index = total;
    head.focus();
    return missed;
  }

  let missedAfter = [];
  primary.addEventListener('click', () => {
    if (index >= total) { handle.close(null); if (missedAfter.length) openQuiz(ctx, set, {scopeWords, onDone: null, items: missedAfter, title}); return; }
    if (!graded) { check(); return; }
    index += 1;
    if (index < total) show(); else missedAfter = summary();
  });
  if (total) show(); else { replace(stage, h('p', {text: 'This quiz has no questions yet.'})); primary.hidden = true; }
  return handle;
}

/* ----- exam-sheet step practice: faded worked examples (R17 K11 G6) ----- */

/** The number a written step ends on, or null. G6 reuses G7's checker (modelNumber -> parseNumber, numbersMatch)
 * for a step whose line ends on ONE value ("\frac1{1-1/4}=\frac43"). A line that states several results
 * ("f(-1)=7, f(2)=-20") or words is written out and self-graded, so the check never marks half a step right. */
export function stepNumber(step) {
  const work = String(step?.work ?? '').trim();
  if (!work || /[,;]|\\q?quad|\\text|\\(?:and|or)\b/.test(work)) return null;
  return modelNumber(step.format === 'math' ? `$${work}$` : work);
}

/** POST /practice/steps -> {status, set, asked, shown, total, passes, misses}. `set.steps` are the worked example's
 * steps in solving order ({cardId, n, work, format, reason}); the first `shown` are given and the last `asked` are
 * the learner's to write. `set` is null when the section has no worked example to step through. */
export function normalizeSteps(raw) {
  const s = raw?.set;
  const steps = s && SET_ID.test(String(s.set_id || '')) && Array.isArray(s.items)
    ? s.items.filter(i => i && CARD_ID.test(String(i.card_id || '')) && text(i.work).trim())
      .map((i, k) => ({cardId: i.card_id, n: Number.isInteger(i.n) ? i.n : k + 1, work: text(i.work).trim(),
        format: i.format === 'math' ? 'math' : 'text', reason: text(i.reason).trim()}))
    : [];
  const total = steps.length >= 2 ? steps.length : 0;
  const asked = total ? Math.max(1, Math.min(total, (Array.isArray(raw?.asked) && raw.asked.length) || Number(raw?.fade?.asked) || 1)) : 0;
  const meta = s?.steps && typeof s.steps === 'object' ? s.steps : {};
  const list = v => (Array.isArray(v) ? v.filter(x => typeof x === 'string' && x.trim()) : []);
  return {status: text(raw?.status), asked, shown: total - asked, total,
    passes: Number(raw?.fade?.passes) || 0, misses: Number(raw?.fade?.misses) || 0,
    set: total ? {id: s.set_id, title: text(s.title).trim() || 'Worked example', section: text(meta.section_title).trim(),
      question: text(meta.question).trim(), knowns: list(meta.knowns), answer: text(meta.answer).trim(), tip: text(meta.exam_tip).trim(), steps} : null};
}

const STEP_GRADES = [['I knew it', GRADES.good], ['Partly', GRADES.partly], ['Not yet', GRADES.again]];
const yoursWords = (asked, total) => (asked >= total ? 'every step' : asked === 1 ? 'the last step' : `the last ${asked} steps`);

/** One pass of a faded worked example in a native dialog (G6, "how to solve it on the exam sheet"). The first
 * `start.shown` steps are given; the learner writes each asked step on its own line, one at a time, then sees the
 * step from the guide and grades it. A step whose line ends on a number also gets a result field, checked by
 * G7's parser, with the matching grade pre-selected. Every grade is saved at once
 * (POST /practice/steps/<set>/answer); after the last asked step the server says how the pass went and how many
 * steps the next pass leaves to write. `again()` starts the next pass; onDone(results) runs on close. */
export function openSteps(ctx, start, {onDone = null, again = null} = {}) {
  const ex = start.set, steps = ex.steps, total = steps.length;
  const results = [];
  let current = start.shown, phase = 'write', target = null, outcome = null;
  const lineOf = step => (step.format === 'math' ? `$${step.work}$` : step.work);
  const progress = h('p', {class: 'lh-small', dataset: {part: 'steps-count'}});
  const feedback = h('p', {class: 'lh-feedback', attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'steps-feedback'}});
  const saveNote = h('p', {class: 'lh-small', attrs: {'aria-live': 'polite'}});
  const rows = steps.map(step => h('li', {dataset: {step: String(step.n), state: 'waiting'}}));
  const list = h('ol', {class: 'lh-steps', attrs: {'aria-label': 'The steps on the exam sheet'}, dataset: {part: 'steps'}}, rows);
  const resultBox = h('div', {class: 'lh-steps-result', dataset: {part: 'steps-result'}, hidden: true});
  const primary = button('Show the step', {primary: true, cls: 'lh-steps-primary'});
  const closeBtn = h('button', {type: 'button', class: 'lh-btn', text: 'Close', dataset: {close: ''}});
  const problem = h('div', {class: 'lh-panel-box', dataset: {part: 'steps-problem'}},
    h('p', {class: 'lh-kicker', text: 'The problem'}),
    ex.question ? richInto(ctx, h('div', {class: 'lh-quiz-prompt'}), ex.question) : h('p', {text: ex.title}),
    ex.knowns.length ? [h('p', {class: 'lh-kicker', text: 'Given'}), h('ul', {class: 'lh-small'}, ex.knowns.map(k => richInto(ctx, h('li'), k)))] : null);

  function given(i) {
    const step = steps[i];
    rows[i].dataset.state = 'given';
    replace(rows[i], h('p', {class: 'lh-kicker', text: `Step ${step.n}`}),
      richInto(ctx, h('div', {class: 'lh-step-work', dataset: {part: 'step-work'}}), lineOf(step)),
      step.reason ? richInto(ctx, h('p', {class: 'lh-small'}), step.reason) : null);
  }

  function waiting(i) {
    rows[i].dataset.state = 'waiting';
    replace(rows[i], h('p', {class: 'lh-kicker', text: `Step ${steps[i].n}`}),
      h('p', {class: 'lh-small', text: `Yours to write after step ${steps[i - 1].n}.`}));
  }

  function ask(i) {
    const step = steps[i], li = rows[i];
    phase = 'write';
    target = stepNumber(step);
    feedback.textContent = ''; feedback.className = 'lh-feedback'; saveNote.textContent = '';
    li.dataset.state = 'asked';
    const lineId = uid('lh-step-line'), numId = uid('lh-step-result');
    const box = target ? h('input', {class: 'lh-input', id: numId, type: 'text', dataset: {part: 'number-answer'},
      attrs: {inputmode: 'decimal', autocomplete: 'off', spellcheck: 'false'},
      onKeydown: e => { if (e.key === 'Enter' && phase === 'write') { e.preventDefault(); check(); } }}) : null;
    replace(li, h('p', {class: 'lh-kicker', text: `Step ${step.n} · your turn`}),
      step.reason ? h('details', {class: 'lh-hint', dataset: {part: 'step-hint'}}, h('summary', {text: 'What this step does'}),
        richInto(ctx, h('div'), step.reason)) : null,
      h('label', {class: 'lh-label', attrs: {for: lineId}, text: `Write step ${step.n} as you would on the exam sheet (only you see it)`}),
      h('textarea', {class: 'lh-input', id: lineId, rows: 2, dataset: {part: 'step-line'}}),
      box ? [h('label', {class: 'lh-label', attrs: {for: numId}, text: 'Its result: a number, a decimal, or a fraction such as 1/3'}), box] : null);
    const left = total - i;
    progress.textContent = `Step ${step.n} of ${total} · ${left === 1 ? 'your last step to write' : `${left} steps to write`}`;
    primary.querySelector('span').textContent = target ? 'Check the step' : 'Show the step';
    primary.hidden = false;
    li.querySelector('textarea').focus();
  }

  function gradeGroup(step, suggest) {
    const group = h('div', {class: 'lh-rate', attrs: {role: 'group', 'aria-label': `How well did you write step ${step.n}?`}, dataset: {part: 'self-grade'}},
      STEP_GRADES.map(([label, grade]) => button(label, {primary: grade === suggest, attrs: suggest === null ? {} : {'aria-pressed': String(grade === suggest)},
        onClick: () => { group.querySelectorAll('button').forEach(b => { b.disabled = true; }); save(step, grade); }})));
    return group;
  }

  /** Reveal the step from the guide; a numeric step's result is checked first and the grade suggested. */
  function check() {
    const step = steps[current], li = rows[current];
    li.querySelector('[data-part="step-line"]').readOnly = true;
    let suggest = null;
    if (target) {
      const box = li.querySelector('[data-part="number-answer"]');
      box.readOnly = true;
      const typed = parseNumber(box.value);
      const ok = typed ? numbersMatch(target, typed) : null;
      if (ok !== null) {
        feedback.textContent = ok ? 'Correct. Your result matches the guide.' : 'Not quite. Your result does not match the guide.';
        feedback.className = `lh-feedback ${ok ? 'ok' : 'no'}`;
        suggest = ok ? GRADES.good : GRADES.again;
      } else if (box.value.trim()) feedback.textContent = 'That is not a number this check can read, so grade it yourself.';
      li.dataset.check = ok === null ? 'self' : (ok ? 'right' : 'wrong');
    }
    phase = 'grade';
    primary.hidden = true;
    li.append(...[h('div', {class: 'lh-reveal', dataset: {part: 'step-model'}}, h('p', {class: 'lh-kicker', text: 'The step on the exam sheet'}),
        richInto(ctx, h('div', {class: 'lh-step-work'}), lineOf(step))),
      suggest === null ? null : h('p', {class: 'lh-small', dataset: {part: 'grade-suggestion'}, text: 'Suggested from your result. Pick another grade if you disagree.'}),
      gradeGroup(step, suggest)].filter(Boolean));
    li.querySelector(`[data-part="self-grade"] ${suggest === null ? 'button' : '[aria-pressed="true"]'}`).focus();
  }

  async function save(step, grade) {
    const li = rows[current];
    saveNote.textContent = 'Saving your step…';
    try {
      const out = await ctx.api.post(ctx.api.paths.stepAnswer(ex.id), {card_id: step.cardId, grade});
      const ok = grade >= GRADES.hard;
      results.push({cardId: step.cardId, n: step.n, grade, ok, saved: true});
      li.dataset.state = 'done';
      li.dataset.grade = ok ? 'right' : 'missed';
      saveNote.textContent = '';
      feedback.textContent = ok ? 'Well done.' : 'Not yet. Compare your line with the step from the guide.';
      feedback.className = `lh-feedback ${ok ? 'ok' : ''}`;
      outcome = out?.pass?.done ? out.pass : null;
      phase = 'next';
      primary.querySelector('span').textContent = outcome || current + 1 >= total ? 'See how it went' : 'Next step';
      primary.hidden = false;
      primary.focus();
    } catch (err) {
      saveNote.replaceChildren(h('span', {class: 'lh-error-text', text: `This step was not saved. ${friendlyError(err)} `}),
        button('Try saving again', {onClick: () => save(step, grade)}));
    }
  }

  function summary(p) {
    phase = 'done';
    const asked = results.length, wrong = results.filter(r => !r.ok).length;
    const next = p && p.next ? p.next : {asked: start.asked, total};
    const head = p?.solved ? 'You wrote every step on your own'
      : p?.result === 'pass' ? (asked === 1 ? 'You wrote the step well' : `You wrote all ${asked} steps well`)
        : `${wrong === 1 ? 'One step needs' : `${wrong} steps need`} another look`;
    const why = p?.result === 'pass'
      ? (p.solved ? 'Next time you write every step again, to keep it fresh.' : `Next time you write ${yoursWords(next.asked, next.total)}: one more step than this time.`)
      : `${next.asked < start.asked ? 'A miss gives one step back. ' : ''}Next time you write ${yoursWords(next.asked, next.total)}.`;
    const title = h('h3', {text: head, attrs: {tabindex: '-1'}, dataset: {part: 'steps-head'}});
    progress.textContent = 'Pass finished';
    feedback.textContent = ''; feedback.className = 'lh-feedback';
    saveNote.textContent = 'Every step you graded is saved.';
    replace(resultBox, title, h('p', {text: why}),
      ex.answer ? h('div', {class: 'lh-reveal', dataset: {part: 'steps-answer'}}, h('p', {class: 'lh-kicker', text: 'The answer'}), richInto(ctx, h('div'), ex.answer)) : null,
      ex.tip ? h('p', {class: 'lh-small', dataset: {part: 'steps-tip'}}, h('strong', {text: 'Exam tip: '}), richInto(ctx, h('span'), ex.tip)) : null);
    resultBox.hidden = false;
    primary.querySelector('span').textContent = 'Practise again';
    primary.hidden = !again;
    title.focus();
  }

  primary.addEventListener('click', () => {
    if (phase === 'write') { check(); return; }
    if (phase === 'next') {
      if (outcome || current + 1 >= total) { summary(outcome); return; }
      current += 1;
      ask(current);
      return;
    }
    if (phase === 'done') { handle.close(null); if (again) again(); }
  });

  steps.forEach((_, i) => { if (i < start.shown) given(i); else if (i > start.shown) waiting(i); });
  ask(start.shown);
  const handle = ctx.dialog({
    title: 'Write it step by step',
    description: `Worked example · ${ex.title} · you write ${yoursWords(start.asked, total)} of ${total}`,
    body: () => h('div', {dataset: {part: 'steps-practice'}}, problem, progress, list, resultBox, feedback, saveNote,
      h('div', {class: 'lh-dlg-actions lh-split'}, closeBtn, primary)),
    actions: [], className: 'lh-steps-dialog',
  });
  closeBtn.addEventListener('click', () => handle.close(null));
  handle.done.then(() => { if (onDone) onDone(results); });
  return handle;
}

/* ----- handing a request to the course tutor (the learner still presses Send) ----- */
function safeStorage() { try { return window.localStorage || null; } catch { return null; } }

/** Put `text` in the tutor's message box for this course and open the Tutor. Nothing
 * is sent: the learner reads it, edits it if they like, and presses Send. */
export async function askTutor(ctx, courseId, text) {
  let placed = false;
  try {
    let session = typeof ctx.chatSession === 'function' ? ctx.chatSession(courseId) : null;
    if (!session) {
      const chat = await import('./chat.mjs');
      session = chat.chatSession(ctx.api, courseId, {storage: safeStorage(), win: window});
    }
    if (session && typeof session.setDraft === 'function') { session.setDraft(text); placed = true; }
  } catch { /* the tutor module is not available: fall back to the toast */ }
  ctx.navigate({view: 'tutor'});
  // A tutor view that is already open shows the new draft straight away.
  setTimeout(() => {
    const box = document.querySelector('#lh-panel-tutor textarea');
    if (box && !box.value.trim()) { box.value = text; box.dispatchEvent(new Event('input', {bubbles: true})); placed = true; }
    ctx.toast(placed ? 'Your request is in the tutor box. Read it, then press Send.' : `Ask the tutor: ${text}`);
  }, 60);
  return placed;
}

/* ----- weak-spot proposals (B1 tutor_engine) ----- */
export const PROPOSAL_WORDS = Object.freeze({
  'retrieval-drill': {label: 'Recall drill', act: 'Practice now', practice: 'quiz'},
  'worked-example-then-try': {label: 'Worked example, then try one', act: 'Ask the tutor', tutor: true},
  'stage-up': {label: 'Ready for a harder step', act: 'Practice now', practice: 'quiz'},
  'review-now': {label: 'Review is due', act: 'Review now', practice: 'quiz'},
  'misconception-fix': {label: 'Clear up a mix-up', act: 'Ask the tutor', tutor: true},
  'explain-differently': {label: 'Try a different explanation', act: 'Ask the tutor', tutor: true},
  'flashcards-due': {label: 'Flashcards are due', act: 'Review cards', practice: 'flashcards'},
});

const PID = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/;
const whyText = v => (Array.isArray(v) ? v.filter(x => typeof x === 'string').join('; ') : (typeof v === 'string' ? v : ''));
const scopeOf = p => [p?.action?.practice_scope, p?.practice_scope].find(isScope) || null;

/** Plain names for B1's score terms; values are shares (0..1) shown as percentages. */
export const TERM_WORDS = Object.freeze({miss_rate: 'Missed answers', assisted_share: 'Answers with help', stage_gap: 'Not yet done on your own',
  open_items: 'Open reviews and mix-ups', overdue: 'Review overdue', staleness: 'Time since you practised', low_confidence: 'Low confidence',
  card_lapse_rate: 'Flashcards forgotten'});

/** [{name, value (0..1), detail}] from either {term: {value, detail}} or {term: value}. */
export function termRows(terms) {
  if (!terms || typeof terms !== 'object') return [];
  return Object.entries(terms).filter(([k]) => TERM_WORDS[k]).map(([k, t]) => {
    const value = Number(t && typeof t === 'object' ? t.value : t);
    return {key: k, name: TERM_WORDS[k], value: Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : null,
      detail: t && typeof t === 'object' && typeof t.detail === 'string' ? t.detail : ''};
  }).filter(r => r.value !== null).sort((a, b) => b.value - a.value);
}

/** Proposals for display, from GET /tutor/proposals or a weak-areas snapshot. Unknown
 * types, unsafe ids and decided proposals are dropped. */
export function normalizeProposals(raw, courseId) {
  const rows = Array.isArray(raw) ? raw : (raw?.proposals || raw?.items || []);
  return (Array.isArray(rows) ? rows : []).filter(p => p && typeof p === 'object' && PID.test(String(p.proposal_id || p.id || ''))
    && PROPOSAL_WORDS[p.type] && (!courseId || !p.course_id || p.course_id === courseId) && (!p.status || p.status === 'open'))
    .map(p => ({id: String(p.proposal_id || p.id), type: p.type, topicId: typeof p.topic_id === 'string' ? p.topic_id : null,
      title: typeof p.topic_title === 'string' ? p.topic_title : (typeof p.title === 'string' ? p.title : ''),
      why: whyText(p.why), terms: termRows(p.why_terms), action: p.action && typeof p.action === 'object' ? p.action : {},
      scope: scopeOf(p), words: PROPOSAL_WORDS[p.type]}));
}

/** Weak areas with their "why" numbers, from B1's {courses: [{course_id, topics}], proposals}
 * snapshot only. */
export function normalizeWeak(raw, courseId = null) {
  const block = Array.isArray(raw?.courses) ? raw.courses.find(c => c && (!courseId || c.course_id === courseId)) || null : null;
  const rows = Array.isArray(block?.topics) ? block.topics : [];
  const list = (Array.isArray(rows) ? rows : []).filter(r => r && typeof r === 'object');
  const label = r => String(r.label || r.status || '');
  const insufficient = list.filter(r => /insufficient/i.test(label(r))).length;
  const shown = list.filter(r => !/insufficient/i.test(label(r)) && Number.isFinite(Number(r.score)))
    .sort((a, b) => Number(b.score) - Number(a.score))
    .map(r => ({topicId: typeof r.topic_id === 'string' ? r.topic_id : null, title: typeof r.title === 'string' ? r.title : (typeof r.topic_title === 'string' ? r.topic_title : ''),
      score: Number(r.score), level: /weak/i.test(label(r)) ? 'weak' : (/watch/i.test(label(r)) ? 'watch' : 'ok'), why: whyText(r.why),
      terms: termRows(r.terms || r.why_terms), scope: scopeOf(r)}));
  return {rows: shown, insufficient, total: list.length, proposals: Array.isArray(raw?.proposals) ? raw.proposals : []};
}

/** B1's "why" in plain words: its lead clause made readable, plus the top numbers. */
export function plainWhy(p) {
  const raw = String(p.why || '');
  let lead = raw.split(/\.\s+Score\s/)[0].trim();
  const m = lead.match(/^open misconception:\s*(.*)$/i);
  if (m) lead = `You noted a mix-up: ${m[1]}`;
  else if (/^review overdue/i.test(lead)) lead = 'A review of this topic is overdue.';
  else if (/^assisted share/i.test(lead)) lead = 'You used help on most of your tries.';
  else if (/^miss rate .* but best stage/i.test(lead)) lead = 'You get most answers right, but have not done it on your own yet.';
  else if (/^score\s/i.test(lead) || !lead) lead = '';
  else lead = lead[0].toUpperCase() + lead.slice(1);
  if (lead && !/[.!?]$/.test(lead)) lead += '.';
  const nums = p.terms.slice(0, 2).map(t => `${t.name}: ${Math.round(t.value * 100)}%`).join(' · ');
  return [lead, nums].filter(Boolean).join(' ') || 'Picked from your recent practice.';
}

export const LEVEL_WORDS = Object.freeze({weak: ['Needs another look', 'lh-tone-warning'], watch: ['Keep an eye on it', 'lh-tone-accent'], ok: ['On track', 'lh-tone-success']});
