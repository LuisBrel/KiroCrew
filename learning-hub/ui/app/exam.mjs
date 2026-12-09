/* Learning Hub: the timed mock exam (R17 K12, gap G4).
 * A paper from the course's own quiz items (the server's mixed draw, practice.mixed_set), a countdown,
 * no feedback until the paper is handed in, an automatic hand-in at 0:00 and a per-unit score report.
 * The deadline is the server's (backend/exam.py): this module only shows the time the server says is
 * left, and the paper it receives before the hand-in holds prompts and choices only, never an answer.
 * After the hand-in a typed number is checked with quiz.mjs's one number parser; the learner marks the
 * other written answers against the model answer. Text reaches the page through textContent or
 * ctx.render (the app's escape-first renderer), never as raw markup. */
import {h, replace, button, uid} from './dom.mjs';
import {API_BASE, seg, friendlyError, paths} from './api.mjs';
import {ensureC2Styles, richInto, modelNumber, parseNumber, numbersMatch} from './quiz.mjs';
import {createCustomSelect} from './select-menu.mjs';

export const EXAM_CSS = `
.lh-app dialog.lh-exam-dialog { width: 100vw; max-width: 100vw; height: 100svh; max-height: 100svh; margin: 0; border: 0; border-radius: 0; }
.lh-app .lh-exam-dialog .lh-dlg-body { width: min(980px, 100%); margin: 0 auto; box-sizing: border-box; }
.lh-app .lh-exam-head { position: sticky; top: 0; z-index: 1; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px 16px; padding: 10px 0 12px; border-bottom: 1px solid var(--lh-border); background: var(--lh-card); }
.lh-app .lh-exam-time { display: grid; justify-items: end; }
.lh-app .lh-exam-clock { font: 400 36px/1.05 var(--lh-serif); font-variant-numeric: tabular-nums; letter-spacing: -.5px; }
.lh-app .lh-exam-clock.low { color: var(--lh-danger); }
.lh-app .lh-exam-nav { display: flex; flex-wrap: wrap; gap: 6px; margin: 14px 0; padding: 0; list-style: none; }
.lh-app .lh-exam-nav button { min-width: 40px; min-height: 40px; padding: 0 8px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); color: var(--lh-text); font: inherit; font-variant-numeric: tabular-nums; cursor: pointer; }
.lh-app .lh-exam-nav button[data-state="answered"] { border-color: var(--lh-accent); background: var(--lh-soft); }
.lh-app .lh-exam-nav button[data-state="flagged"] { border-color: var(--lh-warning); box-shadow: inset 0 -4px 0 var(--lh-warning); }
.lh-app .lh-exam-nav button[aria-current="step"] { outline: 2px solid var(--lh-accent); outline-offset: 2px; font-weight: 700; }
.lh-app .lh-exam-q { display: grid; gap: 10px; padding: 18px 20px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-bg); }
.lh-app .lh-exam-bar { display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; align-items: center; margin-top: 14px; }
.lh-app .lh-exam-confirm { margin-top: 12px; padding: 12px 14px; border: 1px solid var(--lh-accent); border-radius: var(--lh-r); background: var(--lh-soft); }
.lh-app .lh-exam-items { display: grid; gap: 10px; margin: 12px 0 0; padding: 0; list-style: none; }
.lh-app .lh-exam-items > li { display: grid; gap: 6px; padding: 14px 16px; border: 1px solid var(--lh-border); border-left: 4px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-bg); }
.lh-app .lh-exam-items > li[data-state="right"] { border-left-color: var(--lh-success); }
.lh-app .lh-exam-items > li[data-state="wrong"], .lh-app .lh-exam-items > li[data-state="blank"] { border-left-color: var(--lh-danger); }
.lh-app .lh-exam-items > li[data-state="partly"], .lh-app .lh-exam-items > li[data-state="to-mark"] { border-left-color: var(--lh-warning); }
.lh-app .lh-exam-row-head { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between; }
.lh-app .lh-exam-sr { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
.lh-app .lh-exam-card-status { margin: 10px 0 0; }
.lh-app .lh-exam-start { margin-top: 12px; }
@media (forced-colors: active) { .lh-app .lh-exam-nav button, .lh-app .lh-exam-q, .lh-app .lh-exam-items > li { border: 1px solid CanvasText; } .lh-app .lh-exam-nav button[aria-current="step"] { outline-color: Highlight; } }
`;

const STYLED = new WeakSet();
/** Add the exam sheet once per document (a constructable sheet first, a <style> otherwise), with C2's. */
export function ensureExamStyles(root) {
  ensureC2Styles(root);
  const doc = root?.ownerDocument || document;
  if (STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(EXAM_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhExam: 'learning-hub'}, text: EXAM_CSS}));
  }
}

/** The exam routes (tutor_routes.py). The paper id is validated before it reaches the network. */
export const examPaths = Object.freeze({
  current: courseId => `${API_BASE}/practice/exam?course_id=${encodeURIComponent(courseId)}`,
  start: () => `${API_BASE}/practice/exam`,
  paper: id => `${API_BASE}/practice/exam/${seg(id)}`,
  answers: id => `${API_BASE}/practice/exam/${seg(id)}/answers`,
  submit: id => `${API_BASE}/practice/exam/${seg(id)}/submit`,
  mark: id => `${API_BASE}/practice/exam/${seg(id)}/mark`,
});

export const SIZES = Object.freeze([10, 15, 20, 30]);
export const MINUTES_PER_QUESTION = 2;
/** The default time offered for a Syntea-format paper (backend exam.SYNTEA_DEFAULT_MINUTES); the learner can change it. */
export const SYNTEA_MINUTES = 90;
const EXAM_ID = /^ex-[0-9a-f]{20}$/;
const CARD_ID = /^c-[0-9a-f]{20}$/;
const text = v => (typeof v === 'string' ? v : '');
const count = v => (Number.isFinite(Number(v)) ? Number(v) : 0);
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** 125 -> "2:05"; 3725 -> "1:02:05". Whole seconds, rounded up, so 0:00 means the time is up. */
export function fmtClock(seconds) {
  const s = Math.max(0, Math.ceil(Number(seconds) || 0));
  const two = n => String(n).padStart(2, '0');
  const hours = Math.floor(s / 3600), minutes = Math.floor((s % 3600) / 60);
  return hours ? `${hours}:${two(minutes)}:${two(s % 60)}` : `${minutes}:${two(s % 60)}`;
}

function normalizeTally(raw) {
  const t = raw && typeof raw === 'object' ? raw : {};
  return {total: count(t.total), right: count(t.right), partly: count(t.partly), wrong: count(t.wrong), blank: count(t.blank),
    toMark: count(t.to_mark), percent: Number.isFinite(t.percent) ? t.percent : null,
    pointsEarned: Number.isFinite(t.points_earned) ? t.points_earned : null,
    pointsMax: Number.isFinite(t.points_max) && t.points_max > 0 ? t.points_max : null};
}

/** 24 -> "24", 24.5 -> "24.5" (exam points are whole or half). */
const fmtPoints = n => (Math.round(Number(n) * 10) / 10).toString();

/** The server's result -> {handedIn, late, auto, score, units, items, study}. */
export function normalizeResult(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const items = (Array.isArray(raw.items) ? raw.items : []).filter(i => i && CARD_ID.test(String(i.card_id || ''))).map(i => {
    const choices = Array.isArray(i.choices) ? i.choices.filter(c => typeof c === 'string') : [];
    return {cardId: i.card_id, number: count(i.number), prompt: text(i.prompt), answer: text(i.answer), choices,
      correct: Number.isInteger(i.correct) && i.correct < choices.length ? i.correct : null,
      response: Number.isInteger(i.response) || typeof i.response === 'string' ? i.response : null,
      verdict: text(i.verdict) || 'blank', markedBy: text(i.marked_by), flagged: i.flagged === true,
      unit: text(i.unit_title), topic: text(i.topic_title),
      points: count(i.points) || null, pointsEarned: Number.isFinite(i.points_earned) ? i.points_earned : null};
  });
  const units = (Array.isArray(raw.units) ? raw.units : []).filter(u => u && typeof u === 'object')
    .map(u => ({id: text(u.unit_id), number: text(u.number), title: text(u.title) || 'Other questions', ...normalizeTally(u)}));
  const study = raw.study && typeof raw.study === 'object' ? raw.study : {};
  return {handedIn: raw.handed_in === true, late: raw.late === true, auto: raw.auto === true, score: normalizeTally(raw.score),
    source: raw.source === 'syntea' ? 'syntea' : 'mixed',
    units, items, study: {counted: study.counted === true, seconds: count(study.seconds), why: text(study.why)}};
}

/** The server's exam view -> {id, status, title, remaining, limitMinutes, count, items, result}. Items carry
 * prompts and choices only: the server sends nothing else before the hand-in. */
export function normalizeExam(raw) {
  if (!raw || typeof raw !== 'object' || !EXAM_ID.test(String(raw.exam_id || ''))) return null;
  const items = (Array.isArray(raw.items) ? raw.items : []).filter(i => i && CARD_ID.test(String(i.card_id || '')))
    .map(i => ({cardId: i.card_id, number: count(i.number), prompt: text(i.prompt), points: count(i.points) || null,
      choices: Array.isArray(i.choices) ? i.choices.filter(c => typeof c === 'string') : []}));
  const savedAnswers = {};
  for (const [card, value] of Object.entries(raw.saved_answers && typeof raw.saved_answers === 'object' ? raw.saved_answers : {})) {
    if (!CARD_ID.test(card) || !value || typeof value !== 'object') continue;
    if (Number.isInteger(value.choice)) savedAnswers[card] = {choice: value.choice};
    else if (typeof value.text === 'string') savedAnswers[card] = {text: value.text};
  }
  const savedFlagged = (Array.isArray(raw.saved_flagged) ? raw.saved_flagged : []).filter(card => CARD_ID.test(String(card)));
  return {id: raw.exam_id, courseId: text(raw.course_id), status: text(raw.status), title: text(raw.title) || 'Mock exam',
    remaining: Math.max(0, count(raw.remaining_seconds)), limitMinutes: count(raw.time_limit_minutes), grace: count(raw.grace_seconds),
    count: count(raw.count) || items.length, items, result: normalizeResult(raw.result), savedAnswers, savedFlagged,
    source: raw.source === 'syntea' ? 'syntea' : 'mixed', maxPoints: count(raw.max_points) || null};
}

/** Written answers whose model answer is a number and whose response reads as one: checked with quiz.mjs's
 * parser and tolerance (0.333 accepts 1/3), so they need no marking by hand. */
export function autoMarks(result) {
  const out = [];
  for (const item of result?.items || []) {
    if (item.verdict !== 'to-mark' || item.choices.length || typeof item.response !== 'string') continue;
    const model = modelNumber(item.answer), typed = parseNumber(item.response);
    if (model && typed) out.push({cardId: item.cardId, mark: numbersMatch(model, typed) ? 'right' : 'wrong'});
  }
  return out;
}

export const VERDICT_WORDS = Object.freeze({
  right: ['Right', 'lh-tone-success'], partly: ['Partly', 'lh-tone-warning'], wrong: ['Missed', 'lh-tone-danger'],
  blank: ['No answer', 'lh-tone-danger'], 'to-mark': ['Mark this one', 'lh-tone-warning'], 'not-handed-in': ['Not handed in', 'lh-tone-danger'],
});
const ANNOUNCE_AT = [[300, '5 minutes left.'], [60, '1 minute left.'], [30, '30 seconds left.']];

/** One mock exam on the page: its answers, its countdown and its dialog. The countdown runs whether or not
 * the dialog is open, so closing the dialog never stops the clock and the paper still hands itself in. */
export function createExamSession(ctx, exam, {now = () => Date.now(), onChange = () => {}, onFinish = () => {}} = {}) {
  const answers = new Map(Object.entries(exam.savedAnswers || {})), flagged = new Set(exam.savedFlagged || []);
  const s = {exam, result: exam.result, phase: exam.result ? 'done' : 'running', index: 0, confirm: false, error: '',
    endAt: now() + exam.remaining * 1000, said: new Set(), handle: null, timer: null, marking: new Set(),
    draft: 'saved', draftTimer: null, draftSeq: 0};
  const root = h('div', {class: 'lh-exam', dataset: {part: 'exam'}});

  const left = () => Math.max(0, (s.endAt - now()) / 1000);
  const answered = card => answers.has(card);
  const stateOf = card => (flagged.has(card) ? 'flagged' : answered(card) ? 'answered' : 'open');

  function draftNote() {
    const node = root.querySelector('[data-part="exam-draft"]');
    if (!node) return;
    node.textContent = s.draft === 'saving' ? 'Saving draft…' : s.draft === 'error'
      ? 'Draft not saved yet. Your answers stay on this page.' : 'Draft saved.';
    node.dataset.state = s.draft;
  }

  async function persistDraft() {
    if (s.phase !== 'running') return false;
    const seq = ++s.draftSeq;
    s.draft = 'saving'; draftNote();
    try {
      const out = await ctx.api.post(examPaths.answers(s.exam.id),
        {answers: Object.fromEntries(answers), flagged: Array.from(flagged)});
      setResult(out?.exam);
      if (seq === s.draftSeq) { s.draft = 'saved'; draftNote(); }
      return true;
    } catch (err) {
      if (seq === s.draftSeq) { s.draft = 'error'; draftNote(); }
      return false;
    }
  }

  function queueDraft(delay = 450) {
    s.draft = 'saving'; draftNote();
    clearTimeout(s.draftTimer);
    s.draftTimer = setTimeout(() => { s.draftTimer = null; persistDraft(); }, delay);
  }

  async function flushDraft() {
    clearTimeout(s.draftTimer);
    s.draftTimer = null;
    return persistDraft();
  }

  function tick() {
    if (s.phase !== 'running') return;
    const seconds = left();
    const clock = root.querySelector('[data-part="exam-clock"]');
    if (clock) { clock.textContent = fmtClock(seconds); clock.classList.toggle('low', seconds <= 60); }
    for (const [at, words] of ANNOUNCE_AT) {
      if (seconds <= at && seconds > 0 && !s.said.has(at) && s.exam.limitMinutes * 60 > at) {
        s.said.add(at);
        const live = root.querySelector('[data-part="exam-announce"]');
        if (live) live.textContent = words;
      }
    }
    if (seconds <= 0) handIn(true);
  }

  function setResult(view) {
    const next = normalizeExam(view);
    if (next?.result) { s.exam = next; s.result = next.result; }
  }

  async function handIn(auto) {
    if (s.phase !== 'running') return;
    s.phase = 'submitting'; s.confirm = false; s.error = '';
    clearInterval(s.timer); s.timer = null;
    clearTimeout(s.draftTimer); s.draftTimer = null;
    render();
    const body = {answers: Object.fromEntries(answers), flagged: Array.from(flagged), auto};
    try {
      setResult((await ctx.api.post(examPaths.submit(s.exam.id), body))?.exam);
    } catch (err) {
      // A refused hand-in (the server's time is up) or a lost reply: ask the server what it holds.
      try { setResult((await ctx.api.get(examPaths.paper(s.exam.id)))?.exam); } catch { /* reported below */ }
      if (!s.result) { s.phase = 'failed'; s.error = `Your paper did not reach the server. ${friendlyError(err)}`; render(); onChange(); return; }
    }
    s.phase = s.result ? 'done' : 'failed';
    render();
    onChange();
    if (!s.handle && auto) ctx.toast?.('Time is up: your mock exam was handed in. Open it from Practice to see the result.');
    onFinish(s.result);
    for (const m of autoMarks(s.result)) await sendMark(m.cardId, m.mark, 'number');
  }

  async function sendMark(cardId, mark, by = 'self') {
    if (s.marking.has(cardId)) return;
    s.marking.add(cardId);
    try { setResult((await ctx.api.post(examPaths.mark(s.exam.id), {card_id: cardId, mark, by}))?.exam); }
    catch (err) { ctx.toast?.(`That mark was not saved. ${friendlyError(err)}`); }
    s.marking.delete(cardId);
    render();
    onChange();
    onFinish(s.result);
  }

  /* ----- the paper ----- */
  function navigator() {
    return h('ol', {class: 'lh-exam-nav', dataset: {part: 'exam-nav'}, attrs: {'aria-label': 'Questions'}},
      s.exam.items.map((item, i) => {
        const state = stateOf(item.cardId);
        const words = [answered(item.cardId) ? 'answered' : 'not answered', flagged.has(item.cardId) ? 'flagged for review' : '']
          .filter(Boolean).join(', ');
        return h('li', null, h('button', {type: 'button', text: String(i + 1), dataset: {index: String(i), state},
          attrs: {'aria-label': `Question ${i + 1}: ${words}`, 'aria-current': i === s.index ? 'step' : null},
          onClick: () => go(i)}));
      }));
  }

  function question() {
    const item = s.exam.items[s.index];
    const promptId = uid('lh-exam-prompt');
    const prompt = richInto(ctx, h('div', {id: promptId, class: 'lh-quiz-prompt'}), item.prompt);
    let field;
    if (item.choices.length) {
      const name = uid('lh-exam-opt');
      const picked = answers.get(item.cardId)?.choice;
      field = h('fieldset', {class: 'lh-quiz-q', attrs: {'aria-labelledby': promptId}},
        item.choices.map((choice, i) => {
          const id = uid('lh-exam-choice');
          return h('div', {class: 'lh-opt', dataset: {choice: String(i)}},
            h('input', {type: 'radio', name, id, value: String(i), checked: picked === i,
              onChange: () => { answers.set(item.cardId, {choice: i}); refreshNav(); queueDraft(0); }}),
            h('label', {attrs: {for: id}, text: choice}));
        }));
    } else {
      const id = uid('lh-exam-answer');
      const box = h('textarea', {class: 'lh-input', id, rows: 4, dataset: {part: 'exam-answer'},
        attrs: {'aria-describedby': promptId, spellcheck: 'false'},
        onInput: () => { if (box.value.trim()) answers.set(item.cardId, {text: box.value}); else answers.delete(item.cardId); refreshNav(); queueDraft(); }});
      box.value = answers.get(item.cardId)?.text || '';
      field = h('div', null, h('label', {class: 'lh-label', attrs: {for: id},
        text: 'Your answer. For a number, a decimal, a fraction such as 1/3 or a percentage is fine.'}), box);
    }
    const flag = button(flagged.has(item.cardId) ? 'Flagged for review' : 'Flag for review', {
      attrs: {'aria-pressed': String(flagged.has(item.cardId))}, cls: 'lh-exam-flag',
      onClick: () => { if (flagged.has(item.cardId)) flagged.delete(item.cardId); else flagged.add(item.cardId); render(); queueDraft(0); }});
    flag.dataset.part = 'exam-flag';
    return h('section', {class: 'lh-exam-q', dataset: {part: 'exam-question', card: item.cardId}, attrs: {'aria-labelledby': promptId}},
      h('div', {class: 'lh-exam-row-head'}, h('p', {class: 'lh-kicker',
        text: `Question ${s.index + 1} of ${s.exam.items.length}${item.points ? ` · ${plural(item.points, 'point')}` : ''}`}), flag),
      prompt, field);
  }

  function confirmBox() {
    const open = s.exam.items.filter(i => !answered(i.cardId)).length, marked = flagged.size;
    const parts = [open ? `${open} unanswered` : '', marked ? `${marked} flagged for review` : ''].filter(Boolean);
    return h('div', {class: 'lh-exam-confirm', dataset: {part: 'exam-confirm'}, attrs: {role: 'group', 'aria-label': 'Hand in the paper'}},
      h('p', {text: `${parts.length ? parts.join(' and ') + '. ' : ''}Hand in now? You cannot change your answers after that.`}),
      h('div', {class: 'lh-row'}, button('Keep working', {onClick: () => { s.confirm = false; render(); }}),
        button('Hand in now', {primary: true, onClick: () => handIn(false)})));
  }

  function paperView() {
    const done = s.exam.items.filter(i => answered(i.cardId)).length;
    const seconds = left();
    const handInBtn = button('Hand in', {primary: !s.confirm, onClick: () => { s.confirm = true; render(); root.querySelector('[data-part="exam-confirm"] button.primary')?.focus(); }});
    handInBtn.dataset.part = 'exam-hand-in';
    const prev = button('Previous question', {onClick: () => go(s.index - 1)});
    const next = button('Next question', {onClick: () => go(s.index + 1)});
    prev.disabled = s.index === 0;
    next.disabled = s.index >= s.exam.items.length - 1;
    return [
      h('div', {class: 'lh-exam-head'},
        h('p', {class: 'lh-small', dataset: {part: 'exam-progress'}, text: `${done} of ${s.exam.items.length} answered · no feedback until you hand in`}),
        h('div', {class: 'lh-exam-time'}, h('span', {class: 'lh-kicker', text: 'Time left'}),
          h('span', {class: `lh-exam-clock${seconds <= 60 ? ' low' : ''}`, text: fmtClock(seconds),
            dataset: {part: 'exam-clock'}, attrs: {role: 'timer', 'aria-label': 'Time left'}}))),
      h('p', {class: 'lh-small', dataset: {part: 'exam-draft'}, attrs: {'aria-live': 'polite'},
        text: s.draft === 'saving' ? 'Saving draft…' : s.draft === 'error'
          ? 'Draft not saved yet. Your answers stay on this page.' : 'Draft saved.'}),
      h('p', {class: 'lh-exam-sr', dataset: {part: 'exam-announce'}, attrs: {'aria-live': 'polite'}}),
      navigator(), question(),
      h('div', {class: 'lh-exam-bar'}, h('div', {class: 'lh-row'}, prev, next), handInBtn),
      s.confirm ? confirmBox() : null,
    ];
  }

  /* ----- the result ----- */
  function yourAnswer(item) {
    if (item.response === null) return 'No answer';
    if (item.choices.length && Number.isInteger(item.response)) return item.choices[item.response] || 'No answer';
    return String(item.response);
  }

  function resultItem(item) {
    const [label, tone] = VERDICT_WORDS[item.verdict] || VERDICT_WORDS.blank;
    const parts = [
      h('div', {class: 'lh-exam-row-head'}, h('p', {class: 'lh-kicker', text: `Question ${item.number}${item.unit ? ` · ${item.unit}` : ''}`}),
        h('span', {class: 'lh-row'},
          item.points ? h('span', {class: 'lh-badge lh-mono-num', dataset: {part: 'exam-item-points'},
            text: item.pointsEarned === null ? `– / ${item.points} pts` : `${fmtPoints(item.pointsEarned)} / ${item.points} pts`}) : null,
          h('span', {class: `lh-badge ${tone}`, text: label, dataset: {verdict: item.verdict}}))),
      richInto(ctx, h('div', {class: 'lh-quiz-prompt'}), item.prompt),
      h('p', {class: 'lh-small', dataset: {part: 'exam-response'}}, h('strong', {text: 'Your answer: '}), yourAnswer(item)),
    ];
    if (item.choices.length && item.correct !== null) parts.push(h('p', {class: 'lh-small'}, h('strong', {text: 'Correct answer: '}), item.choices[item.correct]));
    if (item.answer) parts.push(h('div', {class: 'lh-reveal', dataset: {part: 'answer'}}, h('p', {class: 'lh-kicker', text: 'Model answer'}), richInto(ctx, h('div'), item.answer)));
    if (item.topic) parts.push(h('p', {class: 'lh-small', text: `Topic: ${item.topic}`}));
    if (item.flagged) parts.push(h('p', {class: 'lh-small', text: 'You flagged this one for review.'}));
    if (item.verdict === 'to-mark' && s.phase === 'done') {
      const busy = s.marking.has(item.cardId);
      parts.push(h('div', {class: 'lh-rate', dataset: {part: 'exam-mark'}, attrs: {role: 'group', 'aria-label': 'Compare with the model answer: how did you do?'}},
        [['I got it', 'right'], ['Partly', 'partly'], ['Not yet', 'wrong']].map(([words, mark]) => {
          const b = button(words, {onClick: () => sendMark(item.cardId, mark, 'self')});
          b.disabled = busy;
          return b;
        })));
    }
    return h('li', {dataset: {part: 'exam-item', card: item.cardId, state: item.verdict}}, parts);
  }

  function resultView() {
    const r = s.result, sc = r.score;
    const withPoints = sc.pointsMax !== null;
    const head = h('h3', {dataset: {part: 'exam-score'}, attrs: {tabindex: '-1'},
      text: `${withPoints ? `${fmtPoints(sc.pointsEarned || 0)} of ${sc.pointsMax} points · ` : ''}`
        + `${sc.right} of ${sc.total} right${sc.partly ? `, ${sc.partly} partly` : ''}${sc.percent === null || withPoints ? '' : ` · ${sc.percent}%`}`});
    const why = !r.handedIn ? 'Time ran out before the paper reached the server, so nothing was marked or saved.'
      : r.auto ? 'Time is up. Your paper was handed in automatically.' : 'Your paper is in.';
    const table = h('table', {class: 'lh-table', dataset: {part: 'exam-units'}},
      h('caption', {class: 'lh-exam-sr', text: 'Score per unit'}),
      h('thead', null, h('tr', null, ['Unit', ...(withPoints ? ['Points'] : []), 'Score', 'Missed', 'To mark', '%']
        .map(t => h('th', {attrs: {scope: 'col'}, text: t})))),
      h('tbody', null, r.units.map(u => h('tr', {dataset: {unit: u.id || 'other'}},
        h('th', {attrs: {scope: 'row'}, text: u.number ? `Unit ${u.number}: ${u.title}` : u.title}),
        withPoints ? h('td', {class: 'lh-num', dataset: {part: 'unit-points'},
          text: `${fmtPoints(u.pointsEarned || 0)} / ${u.pointsMax || 0}`}) : null,
        h('td', {class: 'lh-num', dataset: {part: 'unit-score'}, text: `${u.right} of ${u.total}`}),
        h('td', {class: 'lh-num', text: String(u.wrong + u.blank)}),
        h('td', {class: 'lh-num', text: String(u.toMark)}),
        h('td', {class: 'lh-num', text: u.percent === null ? '–' : `${u.percent}%`})))));
    const spent = r.study.seconds < 60 ? plural(Math.round(r.study.seconds), 'second') : plural(Math.round(r.study.seconds / 60), 'minute');
    const study = r.study.counted ? `Counted as ${spent} of study.` : (r.study.why || '');
    return h('div', {dataset: {part: 'exam-result'}},
      head, h('p', {text: why}),
      sc.toMark ? h('p', {class: 'lh-small', dataset: {part: 'exam-to-mark'}, text: `${plural(sc.toMark, 'written answer')} to mark: compare each with the model answer below.`}) : null,
      table,
      r.handedIn ? h('p', {class: 'lh-small', text: r.source === 'syntea'
        ? 'Points follow the Syntea paper: single-choice questions score in full or not at all; a written answer you mark "Partly" earns half its points. This paper does not change your review schedule.'
        : 'Missed questions come back sooner in your reviews and count toward your weak spots.'}) : null,
      study ? h('p', {class: 'lh-small', dataset: {part: 'exam-study'}, text: study}) : null,
      h('h4', {text: 'Your paper'}),
      h('ol', {class: 'lh-exam-items', attrs: {'aria-label': 'Your paper, question by question'}}, r.items.map(resultItem)));
  }

  function render() {
    const focusedMark = root.contains(root.ownerDocument.activeElement) ? root.ownerDocument.activeElement.closest('[data-part="exam-item"]')?.dataset.card : null;
    if (s.phase === 'running') replace(root, paperView());
    else if (s.phase === 'submitting') replace(root, h('p', {attrs: {role: 'status'}, dataset: {part: 'exam-handing-in'},
      text: left() <= 0 ? 'Time is up. Handing in your paper…' : 'Handing in your paper…'}));
    else if (s.phase === 'failed') replace(root, h('div', {attrs: {role: 'alert'}}, h('p', {class: 'lh-error-text', text: s.error}),
      button('Try handing in again', {primary: true, onClick: () => { s.phase = 'running'; handIn(left() <= 0); }})));
    else {
      replace(root, resultView());
      const again = focusedMark && root.querySelector(`[data-part="exam-item"][data-card="${focusedMark}"] button:enabled, [data-part="exam-item"][data-card="${focusedMark}"] .lh-badge`);
      if (again && typeof again.focus === 'function') again.focus({preventScroll: true});
    }
  }

  function refreshNav() {
    const nav = root.querySelector('[data-part="exam-nav"]');
    if (nav) nav.replaceWith(navigator());
    const progress = root.querySelector('[data-part="exam-progress"]');
    if (progress) progress.textContent = `${s.exam.items.filter(i => answered(i.cardId)).length} of ${s.exam.items.length} answered · no feedback until you hand in`;
  }

  async function go(i) {
    if (i < 0 || i >= s.exam.items.length) return;
    await flushDraft();
    s.index = i; s.confirm = false;
    render();
    const target = root.querySelector('[data-part="exam-question"] input:checked, [data-part="exam-question"] input, [data-part="exam-question"] textarea');
    if (target) target.focus({preventScroll: true});
  }

  function open() {
    if (s.handle) return s.handle;
    render();
    const description = `${plural(s.exam.count, 'question')} · ${plural(s.exam.limitMinutes, 'minute')} · the paper hands itself in at 0:00`;
    s.handle = ctx.dialog({title: s.exam.title, description, body: () => root, actions: [{label: 'Close', value: null}], className: 'lh-exam-dialog'});
    s.handle.dialog.dataset.exam = s.exam.id;
    if (s.phase === 'done') root.querySelector('[data-part="exam-score"]')?.focus();
    s.handle.done.then(() => {
      s.handle = null;
      if (s.phase === 'running') ctx.toast?.(`Your mock exam is still running: ${fmtClock(left())} left. It hands itself in at 0:00.`);
      onChange();
    });
    onChange();
    return s.handle;
  }

  if (s.phase === 'running') { s.timer = setInterval(tick, 500); tick(); }
  return {
    open, handIn, left, state: s,
    get running() { return s.phase === 'running' || s.phase === 'submitting'; },
    get result() { return s.result; },
    close() { if (s.handle) s.handle.close(null); },
    stop() { clearInterval(s.timer); s.timer = null; clearTimeout(s.draftTimer); s.draftTimer = null; },
  };
}

/** The "Mock exam" card for the Practice view: pick a size and a time limit, start, and come back to a
 * running paper or the last result. onFinished(result) runs when a paper is in or a mark is saved. */
export function mountExamCard(ctx, {courseId, onFinished = () => {}} = {}) {
  ensureExamStyles(document.documentElement);
  const sessions = new Map();
  const id = () => (typeof courseId === 'function' ? courseId() : courseId) || ctx.store?.get()?.course?.id || '';
  const headId = uid('lh-pr-exam');
  const sizeId = uid('lh-exam-size'), minutesId = uid('lh-exam-minutes');
  const size = h('select', {class: 'lh-select', id: sizeId, dataset: {part: 'exam-size'}},
    SIZES.map(n => h('option', {value: String(n), text: plural(n, 'question'), selected: n === 10})));
  const sizeControl = createCustomSelect(size, {label: 'Questions', part: 'exam-size'});
  const minutes = h('input', {class: 'lh-input', id: minutesId, type: 'number', value: String(10 * MINUTES_PER_QUESTION),
    dataset: {part: 'exam-minutes'}, attrs: {min: '1', max: '180', step: '1', inputmode: 'numeric'}});
  size.addEventListener('change', () => { minutes.value = String(Math.min(180, Number(size.value) * MINUTES_PER_QUESTION)); });
  // Paper: the mixed practice draw, or (when the course has an imported Syntea bank) a Syntea-format paper.
  const sourceId = uid('lh-exam-source');
  const source = h('select', {class: 'lh-select', id: sourceId, dataset: {part: 'exam-source'}},
    h('option', {value: 'mixed', text: 'Mixed practice', selected: true}),
    h('option', {value: 'syntea', text: 'Syntea exam format'}));
  const sourceControl = createCustomSelect(source, {label: 'Paper', part: 'exam-source'});
  const sourceField = h('div', {hidden: true, dataset: {part: 'exam-source-field'}},
    h('label', {class: 'lh-label', attrs: {for: sourceId}, text: 'Paper'}), sourceControl.el);
  const sizeField = h('div', null, h('label', {class: 'lh-label', attrs: {for: sizeId}, text: 'Questions'}), sizeControl.el);
  const sourceNote = h('p', {class: 'lh-small', hidden: true, dataset: {part: 'exam-source-note'}});
  const synteaShape = new Map(); // course id -> {count, points} once the overview says it has a Syntea bank
  function syncSource() {
    const syntea = source.value === 'syntea';
    sizeField.hidden = syntea;
    const shape = synteaShape.get(id());
    sourceNote.hidden = !syntea;
    sourceNote.textContent = syntea
      ? `A paper in the course's Syntea mock-exam shape${shape?.count ? ` (${plural(shape.count, 'question')}${shape.points ? `, ${shape.points} points` : ''})` : ''}, drawn from the imported Syntea questions. The time limit is your choice.`
      : '';
    minutes.value = String(syntea ? SYNTEA_MINUTES : Math.min(180, Number(size.value) * MINUTES_PER_QUESTION));
  }
  source.addEventListener('change', syncSource);
  async function loadSynteaAvailability(course) {
    if (!course) return;
    let shape = null;
    try {
      const ov = await ctx.api.get(paths.examPrepOverview(course));
      if (ov?.has_syntea_data) {
        const observed = ov?.meta?.evaluation_and_portfolio?.mock_exam_shape_observed || {};
        shape = {count: count(observed.questions_per_exam) || 0, points: (observed.max_points_total || [])[0] || 0};
      }
    } catch { /* no exam-prep data: the paper choice stays hidden */ }
    if (course !== id()) return;
    if (shape) synteaShape.set(course, shape); else synteaShape.delete(course);
    sourceField.hidden = !shape;
    if (!shape && source.value === 'syntea') sourceControl.setValue('mixed');
    syncSource();
  }
  const startBtn = button('Start mock exam', {icon: 'target', primary: true, onClick: () => start()});
  const status = h('div', {class: 'lh-exam-card-status', dataset: {part: 'exam-status'}, attrs: {'aria-live': 'polite'}});
  const card = h('section', {class: 'lh-card', attrs: {'aria-labelledby': headId}, dataset: {part: 'exam-card'}},
    h('h2', {id: headId, text: 'Mock exam'}),
    h('p', {class: 'lh-small', text: 'A timed paper from your course questions, mixed across the topics you have practised. '
      + 'No feedback until you hand in, and it hands itself in when the time is up. Then you get a score for each unit, '
      + 'and missed questions feed your weak spots and reviews.'}),
    h('div', {class: 'lh-field-row'},
      sourceField, sizeField,
      h('div', null, h('label', {class: 'lh-label', attrs: {for: minutesId}, text: 'Minutes'}), minutes)),
    sourceNote,
    h('div', {class: 'lh-row lh-exam-start'}, startBtn), status);
  let ticker = null;
  let restoreSeq = 0;
  let awaitingStart = null;

  function adopt(view, replace = false) {
    const exam = view?.exam_id ? normalizeExam(view) : view;
    if (!exam) return null;
    const course = exam.courseId || id();
    let session = sessions.get(course);
    if (!session || replace) {
      session = createExamSession(ctx, exam, {onChange: drawStatus, onFinish: onFinished});
      sessions.set(course, session);
    }
    return session;
  }

  function drawStatus() {
    const session = sessions.get(id());
    clearInterval(ticker); ticker = null;
    if (!session) { replace(status); startBtn.disabled = false; return; }
    if (session.running) {
      startBtn.disabled = true;
      const line = h('p', {class: 'lh-small', text: `A mock exam is running: ${fmtClock(session.left())} left.`});
      replace(status, line, session.state.handle ? null : button('Back to the exam', {primary: true, onClick: () => session.open()}));
      if (!session.state.handle) ticker = setInterval(() => { if (session.running) line.textContent = `A mock exam is running: ${fmtClock(session.left())} left.`; else drawStatus(); }, 1000);
      return;
    }
    startBtn.disabled = false;
    const r = session.result;
    replace(status, r ? h('p', {class: 'lh-small', text: `Last mock exam: ${r.score.right} of ${r.score.total} right${r.score.toMark ? `, ${plural(r.score.toMark, 'answer')} still to mark` : ''}.`}) : null,
      session.state.handle ? null : button('See the result', {onClick: () => session.open()}));
  }

  function consumeIntent() {
    const state = ctx.store?.get?.();
    const intent = state?.practiceIntent;
    if (state?.route?.view !== 'practice' || (intent !== 'exam' && intent?.view !== 'exam')) return;
    awaitingStart = intent?.courseId === id() && intent.handoff ? intent : null;
    if (intent?.source === 'syntea' && !awaitingStart) {
      sourceField.hidden = false;
      sourceControl.setValue('syntea');
      syncSource();
    }
    ctx.store.set({practiceIntent: null});
    setTimeout(() => {
      card.scrollIntoView({block: 'center', behavior: 'smooth'});
      const target = status.querySelector('button') || startBtn;
      target.focus({preventScroll: true});
    }, 0);
  }

  async function restore() {
    const course = id();
    if (!course) { drawStatus(); return; }
    if (sessions.has(course)) { drawStatus(); consumeIntent(); return; }
    const mine = ++restoreSeq;
    replace(status, h('p', {class: 'lh-small', text: 'Checking for a saved mock exam…'}));
    try {
      const out = await ctx.api.get(examPaths.current(course));
      if (mine !== restoreSeq || course !== id()) return;
      adopt(out?.exam);
    } catch {
      // A failed read does not invent a paper; starting still gives the server's authoritative answer.
    }
    drawStatus();
    consumeIntent();
  }

  async function start() {
    const course = id();
    const minutesValue = Number(minutes.value);
    if (!Number.isInteger(minutesValue) || minutesValue < 1 || minutesValue > 180) {
      ctx.toast?.('Pick a time limit from 1 to 180 whole minutes.');
      minutes.focus();
      return null;
    }
    startBtn.disabled = true;
    const handoff = awaitingStart?.courseId === course ? awaitingStart.handoff : null;
    const syntea = !handoff && source.value === 'syntea';
    let out;
    try {
      out = await ctx.api.post(examPaths.start(), syntea
        ? {course_id: course, minutes: minutesValue, source: 'syntea'}
        : {course_id: course, n: Number(size.value), minutes: minutesValue, ...(handoff ? {handoff} : {})});
    }
    catch (err) { startBtn.disabled = false; ctx.toast?.(`The mock exam could not start. ${friendlyError(err)}`); return null; }
    const exam = normalizeExam(out?.exam);
    if (!exam) {
      startBtn.disabled = false;
      ctx.toast?.(out?.status === 'not-enough-practice'
        ? 'A mock exam mixes topics you have already practised on their own. Do a quiz in at least two topics first.'
        : out?.status === 'no-syntea-bank'
          ? 'This course has no imported Syntea questions yet, so a Syntea-format paper cannot be drawn.'
          : 'There are no questions for a mock exam yet.');
      return null;
    }
    sessions.get(course)?.stop();
    const session = adopt(exam, true);
    if (awaitingStart?.courseId === course) awaitingStart = null;
    if (out.status === 'running') ctx.toast?.('This course already has a mock exam running. You are opening its saved draft.');
    session.open();
    drawStatus();
    return session;
  }

  ctx.store?.subscribe?.((s, prev) => {
    if (prev.route?.view === 'practice' && s.route?.view !== 'practice') awaitingStart = null;
    if (s.course?.id !== prev?.course?.id) { awaitingStart = null; loadSynteaAvailability(id()); restore(); }
    else { drawStatus(); consumeIntent(); }
  });
  loadSynteaAvailability(id());
  restore();
  return {el: card, start, sessions, drawStatus};
}
