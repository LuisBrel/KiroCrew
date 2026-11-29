/** Guided Study Loop: Selection -> Warm Up -> Reading -> Deep Dive -> Quiz -> Summary.
 * The server owns every phase transition (backend/study_loop.py); this view only
 * presents the current phase and sends evidence. Deep Dive uses the course's real
 * tutor one question at a time, so the next question comes from the learner's answer
 * rather than a scripted carousel.
 */
import {h, replace, button, uid} from '../dom.mjs';
import {friendlyError} from '../api.mjs';
import {createGuideDock} from '../guide.mjs';
import {ensureC2Styles, normalizeSets, scopesFor, openQuiz} from '../quiz.mjs';
import {createRenderClient, sanitize, ensureStyles as ensureReplyStyles} from '../render-client.mjs';
import {createCustomSelect} from '../select-menu.mjs';

const FOUNDATION_SECTION_ID = /^(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK)0\./;

export const PHASES = Object.freeze([
  ['warm_up', 'Warm Up'], ['reading', 'Reading'], ['deep_dive', 'Deep Dive'],
  ['quiz', 'Quiz'], ['summary', 'Summary'],
]);

const CSS = `
.lh-app .lh-tutor-guided-host { container-type: inline-size; }
.lh-app .lh-journey { display: grid; grid-template-columns: minmax(0, 1fr) minmax(220px, 250px); gap: 20px; align-items: start; }
.lh-app .lh-journey-main { min-width: 0; padding: 28px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-card); background: var(--lh-card); box-shadow: var(--lh-shadow); }
.lh-app .lh-journey-side { position: sticky; top: 18px; display: grid; gap: 14px; }
.lh-app .lh-journey-map { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; }
.lh-app .lh-journey-step { display: grid; grid-template-columns: 28px minmax(0, 1fr); gap: 9px; align-items: center; padding: 9px 10px; border: 1px solid transparent; border-radius: var(--lh-r); color: var(--lh-muted); }
.lh-app .lh-journey-step .n { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; border: 1px solid var(--lh-border); font-size: 11px; font-weight: 700; }
.lh-app .lh-journey-step[data-state="current"] { color: var(--lh-text); border-color: color-mix(in srgb, var(--lh-accent) 35%, var(--lh-border)); background: var(--lh-soft); }
.lh-app .lh-journey-step[data-state="current"] .n { background: var(--lh-accent); color: var(--lh-on-accent); border-color: var(--lh-accent); }
.lh-app .lh-journey-step[data-state="done"] { color: var(--lh-success); }
.lh-app .lh-journey-step[data-state="done"] .n { border-color: var(--lh-success); background: color-mix(in srgb, var(--lh-success) 10%, var(--lh-card)); }
.lh-app .lh-journey-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 14px; align-items: flex-start; margin-bottom: 20px; }
.lh-app .lh-journey-head h2 { margin: 3px 0 4px; font: 400 28px/1.25 var(--lh-serif); }
.lh-app .lh-journey-stage { min-height: 280px; }
.lh-app .lh-journey-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--lh-border); }
.lh-app .lh-journey-dialogue { display: grid; gap: 10px; }
.lh-app .lh-journey-question { padding: 16px; border: 1px solid color-mix(in srgb, var(--lh-accent) 30%, var(--lh-border)); border-radius: var(--lh-r-md); background: var(--lh-soft); font: 400 18px/1.55 var(--lh-serif); }
.lh-app .lh-journey-rich > :first-child { margin-top: 0; }
.lh-app .lh-journey-rich > :last-child { margin-bottom: 0; }
.lh-app .lh-match-row[data-checked="true"] { align-items: start; }
.lh-app .lh-match-row[data-result="correct"] { border-color: color-mix(in srgb, var(--lh-success) 32%, var(--lh-border)); }
.lh-app .lh-match-row[data-result="wrong"] { border-color: color-mix(in srgb, var(--lh-danger) 45%, var(--lh-border)); background: color-mix(in srgb, var(--lh-danger) 3%, var(--lh-card)); }
.lh-app .lh-match-label strong { display: block; line-height: 1.45; }
.lh-app .lh-match-control { display: grid; gap: 7px; min-width: 0; }
.lh-app .lh-warmup-result { display: flex; flex-wrap: wrap; gap: 4px 8px; align-items: baseline; padding: 8px 10px;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-card); font-size: 12px; }
.lh-app .lh-warmup-result.is-correct { border-color: color-mix(in srgb, var(--lh-success) 45%, var(--lh-border)); }
.lh-app .lh-warmup-result.is-wrong { border-color: color-mix(in srgb, var(--lh-danger) 45%, var(--lh-border)); }
.lh-app .lh-warmup-result.is-correct strong { color: var(--lh-success); }
.lh-app .lh-warmup-result.is-wrong strong { color: var(--lh-danger); }
.lh-app .lh-warmup-mark { display: inline-grid; place-items: center; width: 18px; height: 18px; border-radius: 50%;
  background: color-mix(in srgb, currentColor 13%, var(--lh-card)); font-weight: 800; }
.lh-app .lh-warmup-summary { margin: 14px 0 0; padding: 11px 13px; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r); background: var(--lh-soft); font-weight: 600; }
.lh-app .lh-journey-turn { padding: 12px 14px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-journey-turn strong { display: block; margin-bottom: 4px; }
.lh-app .lh-journey-summary { display: grid; gap: 14px; }
.lh-app .lh-journey-summary-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px; }
.lh-app .lh-journey-summary-grid > div { padding: 14px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-journey-summary-grid strong { display: block; font: 400 22px/1.25 var(--lh-serif); }
.lh-app .lh-journey-embed { grid-template-columns: minmax(0, 1fr); gap: 14px; }
.lh-app .lh-journey-embed > .lh-journey-side { position: static; order: -1; }
.lh-app .lh-journey-embed > .lh-journey-side > .lh-card { padding: 13px 15px; box-shadow: none; }
.lh-app .lh-journey-embed > .lh-journey-side > .lh-card:last-child { display: none; }
.lh-app .lh-journey-embed .lh-journey-map { grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 5px; }
.lh-app .lh-journey-embed .lh-journey-step { grid-template-columns: 1fr; justify-items: center; align-items: start; align-content: start; text-align: center; font-size: 11px; }
.lh-app .lh-journey-embed .lh-journey-step { grid-template-columns: 1fr; justify-items: center; text-align: center; padding: 7px 3px; font-size: 11px; }
.lh-app .lh-journey-embed .lh-journey-main { padding: 20px; border: 0; box-shadow: none; background: transparent; }
.lh-app .lh-journey-embed .lh-journey-head { margin-bottom: 14px; }
.lh-app .lh-journey-embed .lh-journey-head h2 { font-size: 26px; }
.lh-app .lh-journey[data-guide-open="true"] {
  grid-template-columns: minmax(280px, .72fr) minmax(420px, var(--lh-guide-dock-w, 520px));
  grid-template-areas: "main guide";
}
.lh-app .lh-journey[data-guide-open="true"] > .lh-journey-main { grid-area: main; }
.lh-app .lh-journey[data-guide-open="true"] > .lh-journey-side { display: none; }
.lh-app .lh-journey[data-guide-open="true"] > .lh-guide-dock { grid-area: guide; }
@container (max-width: 900px) { .lh-app .lh-journey[data-guide-open="true"] { grid-template-columns: minmax(0, 1fr); grid-template-areas: "main" "guide"; } .lh-app .lh-tutor-guided .lh-guide-dock { position: static; height: min(72svh, 680px); } }
@container (max-width: 760px) { .lh-app .lh-journey { grid-template-columns: minmax(0, 1fr); } .lh-app .lh-journey-side { position: static; } .lh-app .lh-journey-map { grid-template-columns: repeat(5, minmax(0, 1fr)); } .lh-app .lh-journey-step { grid-template-columns: 1fr; justify-items: center; align-items: start; align-content: start; text-align: center; font-size: 11px; } .lh-app .lh-journey-embed .lh-journey-main { padding: 14px; } }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-journey * { scroll-behavior: auto !important; } }
`;

let styled = false;
function ensureStyles(doc) {
  if (styled) return;
  styled = true;
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhJourney: 'learning-hub'}, text: CSS}));
  }
}

const PHASE_INDEX = new Map(PHASES.map(([id], index) => [id, index]));
const text = value => (typeof value === 'string' ? value.trim() : '');

export function normalizeLoop(raw) {
  const loop = raw?.loop;
  if (!loop || typeof loop !== 'object' || !/^loop-[0-9a-f]{16}$/.test(String(loop.loop_id || ''))) return null;
  return {...loop, phase: PHASE_INDEX.has(loop.phase) ? loop.phase : 'warm_up'};
}

export function phaseState(loop, phase) {
  const at = PHASE_INDEX.get(loop?.phase) ?? 0, mine = PHASE_INDEX.get(phase) ?? 99;
  return mine < at || loop?.phase === 'completed' ? 'done' : mine === at ? 'current' : 'upcoming';
}

export function readingSection(scope, units) {
  if (!scope || scope === 'course') return null;
  const [level, id] = scope.split(':');
  for (const unit of units || []) {
    const section = level === 'unit'
      ? (unit.id === id ? unit.sections?.[0] : null)
      : unit.sections?.find(row => row.id === id);
    if (section) return {id: section.id, title: section.title, number: section.number,
      unitId: unit.id, unitTitle: unit.title};
  }
  return null;
}

function isFoundationReading(section) {
  return section?.unitId === 'unit-0-foundations' || section?.unit_id === 'unit-0-foundations'
    || FOUNDATION_SECTION_ID.test(section?.id || '');
}

export function deepDivePrompt(loop, priorAnswer = '') {
  const title = text(loop?.title) || 'this topic';
  if (priorAnswer) {
    return `My answer: ${priorAnswer}\n\nContinue the Guided Study Loop Deep Dive on "${title}". `
      + 'Respond to my reasoning briefly, correct any error from the course sources, then ask exactly one next question. '
      + 'Do not give me a list of questions and do not finish with a generic offer of help.';
  }
  return `Start the Guided Study Loop Deep Dive for "${title}" from my course sources. `
    + 'Ask exactly one diagnostic question that makes me explain the idea in my own words. '
    + 'Wait for my answer. Do not explain the whole topic yet and do not ask more than one question.';
}

export function mount(el, ctx, {embedded = false, onReady = null} = {}) {
  const {api, store, navigate} = ctx;
  ensureStyles(el.ownerDocument);
  ensureC2Styles(el);
  const win = el.ownerDocument.defaultView || window;
  ensureReplyStyles(el);
  const richRenderer = createRenderClient(api, {win});
  let loop = null, practiceData = null, loading = true, error = '', busy = '', deepQuestion = '', deepAnswer = '', deepStatus = '';
  let pickedScope = '', pickedTitle = '', readingLoggedFor = '';
  let warmupAnswers = new Map(), warmupError = '', warmupDirty = false;
  let revealedRecall = '';
  let practiceRequest = null;
  let session = null, offSession = null;
  let loadSeq = 0, disposed = false;
  const foundationSections = new Map();
  const main = h('section', {class: 'lh-journey-main', dataset: {part: 'journey-stage'}});
  const side = h('aside', {class: 'lh-journey-side', attrs: {'aria-label': 'Guided Study Loop progress'}});
  const wrap = h('div', {class: `lh-journey${embedded ? ' lh-journey-embed' : ''}`},
    ...(embedded ? [side, main] : [main, side]));
  el.appendChild(wrap);

  const dock = createGuideDock(ctx, {
    container: wrap, win,
    onSelectSection: spec => {
      if (spec?.id) store.set({journeySection: spec});
    },
  });
  dock.close();
  wrap.appendChild(dock.el);

  function currentScope() {
    const s = store.get();
    if (!practiceData) return null;
    return scopesFor(s.route, s.course.outline, practiceData.guide?.outline || []);
  }

  function scopeOptions() {
    const courseTitle = store.get().courses.list.find(c => c.id === store.get().course.id)?.title || 'The whole course';
    const guideUnits = practiceData?.guide?.outline || [];
    const courseQuiz = guideUnits.length ? guideUnits.reduce((count, unit) => count + unit.quiz, 0) : null;
    const rows = [{scope: 'course', title: courseTitle, label: courseTitle, group: 'Course', depth: 0, quiz: courseQuiz}];
    const units = guideUnits.length ? guideUnits : (store.get().course.outline?.units || []).map(unit => ({
      ...unit, scope: `unit:${unit.id}`, sections: (unit.sections || []).map(section => ({
        ...section, scope: `section:${section.id}`,
      })),
    }));
    for (const [unitIndex, unit] of units.entries()) {
      const unitTitle = unit.title || `Unit ${unitIndex + 1}`;
      const group = `Unit ${unit.number || unitIndex + 1} · ${unitTitle}`;
      rows.push({scope: unit.scope, title: unitTitle, label: `Entire unit · ${unitTitle}`, group, depth: 0, quiz: unit.quiz});
      for (const [sectionIndex, section] of (unit.sections || []).entries()) {
        const number = section.number || `${unitIndex + 1}.${sectionIndex + 1}`;
        const title = section.title || `Section ${number}`;
        rows.push({scope: section.scope, title, label: `${number} · ${title}`, group, depth: 1, quiz: section.quiz});
      }
    }
    return rows;
  }

  function phaseTitle() {
    return PHASES.find(([id]) => id === loop?.phase)?.[1] || (loop?.phase === 'completed' ? 'Complete' : 'Start');
  }

  async function load({quiet = false} = {}) {
    const courseId = store.get().course.id;
    if (!courseId) return;
    const attempt = ++loadSeq;
    if (!quiet) { loading = true; error = ''; render(); }
    const [state, practice] = await Promise.allSettled([api.get(api.paths.studyLoop(courseId)),
      api.get(api.paths.practice(courseId))]);
    if (disposed || attempt !== loadSeq || courseId !== store.get().course.id) return;
    loading = false;
    if (state.status === 'fulfilled') {
      loop = normalizeLoop(state.value);
      warmupAnswers = new Map(Object.entries(loop?.warmup?.answers || {}));
      warmupError = '';
      warmupDirty = false;
    }
    else error = friendlyError(state.reason);
    if (practice.status === 'fulfilled') practiceData = normalizeSets(practice.value, scope => {
      const sc = currentScope();
      if (sc?.section?.scope === scope) return sc.shellSection?.title || sc.section.title || 'this section';
      if (sc?.unit?.scope === scope) return sc.shellUnit?.title || sc.unit.title || 'this unit';
      return scope === 'course' ? 'the whole course' : 'this part';
    });
    if (!pickedScope) {
      const sc = currentScope();
      pickedScope = sc?.section?.scope || sc?.unit?.scope || 'course';
      pickedTitle = sc?.shellSection?.title || sc?.section?.title || sc?.shellUnit?.title || sc?.unit?.title
        || scopeOptions()[0].title;
    }
    render();
    if (typeof onReady === 'function') onReady();
    if (loop?.phase === 'reading') openReading();
  }

  async function startLoop() {
    const courseId = store.get().course.id;
    const scope = pickedScope || 'course';
    const title = scopeOptions().find(row => row.scope === scope)?.title || pickedTitle || 'This course';
    busy = 'start';
    render();
    try {
      const out = await api.post(api.paths.studyLoop(courseId), {scope, title, confidence: null});
      loop = normalizeLoop(out);
      warmupAnswers = new Map();
      warmupError = '';
      warmupDirty = false;
      error = '';
    } catch (err) { error = friendlyError(err); }
    busy = '';
    render();
  }

  async function event(name, body = {}) {
    if (!loop || disposed) return false;
    const {course_id: courseId, loop_id: loopId} = loop;
    busy = name;
    render();
    try {
      const out = await api.post(api.paths.studyLoopEvent(courseId, loopId), {event: name, ...body});
      if (disposed || store.get().course.id !== courseId) return false;
      loop = normalizeLoop(out);
      if (name === 'warmup.checked') warmupDirty = false;
      error = '';
      busy = '';
      render();
      if (loop?.phase === 'reading') openReading();
      return true;
    } catch (err) {
      error = friendlyError(err);
      busy = '';
      render();
      return false;
    }
  }

  function openReading() {
    const courseId = store.get().course.id;
    const s = store.get();
    const section = readingSection(loop?.scope, s.course.outline?.units)
      || readingSection(loop?.scope, practiceData?.guide?.outline);
    if (isFoundationReading(section)) {
      const reader = main.querySelector('[data-part="foundation-reading"]');
      if (reader) {
        const cached = foundationSections.get(section.id);
        if (cached) reader.replaceChildren(sanitize(cached));
        else api.get(api.paths.studySection(courseId, section.id)).then(result => {
          if (result?.state !== 'ready' || typeof result.html !== 'string') throw new Error('Reading is unavailable');
          foundationSections.set(section.id, result.html);
          reader.replaceChildren(sanitize(result.html));
        }).catch(() => { reader.textContent = 'The lesson could not open. Try opening it again.'; });
      }
    } else {
      dock.syncSection(section);
      dock.open(courseId, s.courses.list.find(c => c.id === courseId)?.title || '');
    }
    if (readingLoggedFor !== loop.loop_id) {
      readingLoggedFor = loop.loop_id;
      api.post(api.paths.studyLoopEvent(courseId, loop.loop_id), {event: 'reading.opened'}).catch(() => {});
    }
  }

  function renderInlineMatch(node, label) {
    if (!/[`$\\]/.test(label)) return;
    richRenderer.fragment(label).then(fragment => {
      const paragraph = fragment.firstElementChild;
      if (node.textContent !== label || fragment.childElementCount !== 1 || paragraph.localName !== 'p'
        || paragraph.querySelector('a, button, input')) return;
      node.replaceChildren(...paragraph.childNodes);
    }).catch(() => {});
  }

  function recallStage(exercise) {
    const revealed = revealedRecall === loop.loop_id;
    const question = h('div', {class: 'lh-rich', text: exercise.left[0].text});
    richRenderer.into(question, exercise.left[0].text).catch(() => {});
    const answer = h('div', {class: 'lh-rich', text: exercise.right[0].text});
    if (revealed) richRenderer.into(answer, exercise.right[0].text).catch(() => {});
    return h('div', {class: 'lh-journey-stage'}, h('h2', {text: 'Warm up: recall one idea'}),
      h('p', {text: 'Try answering in your own words, then compare with the guide answer.'}), question,
      revealed ? h('div', null, h('h3', {text: 'Guide answer'}), answer) : null,
      h('div', {class: 'lh-journey-actions'}, revealed ? [
        button('I recalled it', {primary: true, attrs: {disabled: busy ? '' : null}, onClick: () => event('warmup.recalled', {recalled: true})}),
        button('I needed the answer', {attrs: {disabled: busy ? '' : null}, onClick: () => event('warmup.recalled', {recalled: false})}),
      ] : button('Reveal guide answer', {primary: true, onClick: () => { revealedRecall = loop.loop_id; render(); }})));
  }

  function warmupStage() {
    const exercise = loop?.warmup?.exercise || {};
    if (exercise.mode === 'recall') return recallStage(exercise);
    const checked = loop?.warmup?.checked === true && !warmupDirty;
    const feedback = loop?.warmup?.feedback || {};
    const rows = (exercise.left || []).map(left => {
      const id = uid('lh-loop-match');
      let resultId = '';
      const select = h('select', {class: 'lh-select', id, dataset: {left: left.id},
        onChange: e => {
          warmupAnswers.set(left.id, e.target.value);
          warmupDirty = true;
          warmupError = '';
          row.dataset.checked = 'false';
          delete row.dataset.result;
          control.el.removeAttribute('data-invalid');
          control.trigger.removeAttribute('aria-invalid');
          control.trigger.removeAttribute('aria-describedby');
          row.querySelector('.lh-warmup-result')?.remove();
          check.hidden = false;
          cont.hidden = true;
          summary.hidden = true;
          check.querySelector('span')?.replaceChildren(document.createTextNode('Check my matches'));
        }},
      h('option', {value: '', text: 'Choose a match…'}),
      (exercise.right || []).map(right => h('option', {value: right.id, text: right.text,
        selected: warmupAnswers.get(left.id) === right.id})));
      const control = createCustomSelect(select, {label: `Match for ${left.text}`, part: `warmup-${left.id}`,
        compact: true, renderLabel: renderInlineMatch});
      const prompt = h('strong', {text: left.text});
      renderInlineMatch(prompt, left.text);
      const result = checked ? feedback[left.id] : null;
      if (result) {
        resultId = uid('lh-warmup-result');
        control.el.dataset.invalid = result.correct ? 'false' : 'true';
        control.trigger.setAttribute('aria-describedby', resultId);
        if (!result.correct) control.trigger.setAttribute('aria-invalid', 'true');
      }
      const row = h('div', {class: 'lh-match-row', dataset: {left: left.id, checked: String(checked)}},
        h('div', {class: 'lh-match-label'}, prompt,
          h('label', {class: 'lh-vh', attrs: {for: id}, text: `Match for ${left.text}`})),
        h('div', {class: 'lh-match-control'}, control.el,
          result ? h('div', {id: resultId, class: `lh-warmup-result ${result.correct ? 'is-correct' : 'is-wrong'}`},
            h('span', {class: 'lh-warmup-mark', attrs: {'aria-hidden': 'true'}, text: result.correct ? '✓' : '!'}),
            h('strong', {text: result.correct ? 'Correct' : 'Not quite'}),
            result.correct ? h('span', {text: 'Match confirmed.'})
              : h('span', null, 'Correct match: ', h('strong', {text: result.correct_text || 'See the course source'}))) : null));
      if (result) row.dataset.result = result.correct ? 'correct' : 'wrong';
      return row;
    });
    const answers = () => Object.fromEntries((exercise.left || []).map(left => [left.id, warmupAnswers.get(left.id) || '']));
    const requireComplete = () => {
      if ((exercise.left || []).some(left => !warmupAnswers.get(left.id))) {
        warmupError = 'Choose a match for every item before checking.';
        render();
        return false;
      }
      return true;
    };
    const check = button(busy === 'warmup.checked' ? 'Checking…' : 'Check my matches', {primary: true, onClick: async () => {
      if (!requireComplete()) return;
      await event('warmup.checked', {answers: answers()});
    }});
    const cont = button(busy === 'warmup.completed' ? 'Continuing…' : 'Continue to Reading', {primary: true,
      onClick: async () => {
        if (!requireComplete()) return;
        await event('warmup.completed', {answers: answers()});
      }});
    check.disabled = busy === 'warmup.checked';
    cont.disabled = busy === 'warmup.completed';
    check.hidden = checked;
    cont.hidden = !checked;
    const wrong = checked ? Math.max(0, (loop.warmup.total || 0) - (loop.warmup.correct || 0)) : 0;
    const summary = h('p', {class: 'lh-warmup-summary', attrs: {role: 'status', 'aria-live': 'polite'},
      hidden: !checked,
      text: checked
        ? `${loop.warmup.correct} of ${loop.warmup.total} matched correctly. ${wrong ? `${wrong} ${wrong === 1 ? 'needs' : 'need'} another look.` : 'Every match is confirmed.'} You can revise and check again before reading.`
        : ''});
    return h('div', {class: 'lh-journey-stage'},
      h('p', {class: 'lh-kicker', text: 'Activate what you already know'}),
      h('h2', {text: 'Warm up: match the ideas'}),
      h('p', {text: `Match each prompt from ${loop?.title || 'this section'} with its course answer. This is a recall warm-up, not a mastery verdict.`}),
      h('div', {class: 'lh-match', dataset: {part: 'warmup', checked: String(checked)}}, rows),
      warmupError ? h('p', {class: 'lh-banner error', attrs: {role: 'alert'}, text: warmupError}) : null,
      summary,
      h('div', {class: 'lh-journey-actions'}, check, cont));
  }

  function readingStage() {
    const state = store.get();
    const section = readingSection(loop?.scope, state.course.outline?.units)
      || readingSection(loop?.scope, practiceData?.guide?.outline);
    const foundation = isFoundationReading(section) || loop?.scope === 'unit:unit-0-foundations'
      || ((loop?.scope || '').startsWith('section:') && FOUNDATION_SECTION_ID.test(loop.scope.slice(8)));
    return h('div', {class: 'lh-journey-stage'},
      h('p', {class: 'lh-kicker', text: 'Read with the guide beside you'}),
      h('h2', {text: `Read: ${loop?.title || 'this section'}`}),
      h('p', {text: foundation ? 'Read the lesson below, then mark it complete.'
        : 'Read the coursebook in the side panel, then mark it complete.'}),
      foundation ? h('div', {class: 'lh-reader', attrs: {'aria-label': 'Foundations lesson'},
        dataset: {part: 'foundation-reading'}, text: 'Opening the lesson…'}) : null,
      h('div', {class: 'lh-journey-actions'},
        button(foundation ? 'Open the lesson again' : 'Open guide side panel', {icon: 'book', onClick: openReading}),
        button(busy === 'reading.completed' ? 'Saving…' : 'I have finished reading', {primary: true, onClick: () => event('reading.completed')})));
  }

  function bindChat() {
    if (!ctx.chatSession) return null;
    const next = ctx.chatSession(store.get().course.id);
    if (next === session) return session;
    if (offSession) offSession();
    session = next;
    offSession = session.subscribe(() => { if (loop?.phase === 'deep_dive') render(); });
    session.setActive(true);
    return session;
  }

  async function waitForTutorReady(s) {
    if (s.state().phase === 'idle') await s.bind();
    if (s.canSend()) return;
    if (s.state().phase === 'error') throw new Error(s.state().error || 'The tutor could not open');
    await new Promise((resolve, reject) => {
      let settled = false, timer = 0;
      const finish = (fn, value) => {
        if (settled) return;
        settled = true;
        off();
        win.clearTimeout(timer);
        fn(value);
      };
      const off = s.subscribe(next => {
        if (s.canSend()) finish(resolve);
        else if (next.phase === 'error') finish(reject, new Error(next.error || 'The tutor could not open'));
      });
      timer = win.setTimeout(() => finish(reject, new Error('The tutor session did not become ready')), 90000);
      if (s.canSend()) finish(resolve);
      else if (s.state().phase === 'error') finish(reject, new Error(s.state().error || 'The tutor could not open'));
    });
  }

  async function tutorReply(prompt) {
    const s = bindChat();
    if (!s) throw new Error('The tutor is not available');
    await waitForTutorReady(s);
    const st = s.state();
    const baseline = st.rows.filter(row => row.role === 'assistant').length;
    return new Promise((resolve, reject) => {
      let done = false;
      const off = s.subscribe(next => {
        if (done) return;
        const replies = next.rows.filter(row => row.role === 'assistant');
        if (next.phase === 'error') { done = true; off(); reject(new Error(next.error || 'The tutor stopped')); return; }
        if (!next.awaiting && !next.running && !next.sending && replies.length > baseline) {
          done = true; off(); resolve(text(replies[replies.length - 1].content));
        }
      });
      Promise.resolve(s.send(prompt)).then(ok => {
        if (!ok && !done) { done = true; off(); reject(new Error('Your message did not reach the tutor')); }
      }).catch(err => { if (!done) { done = true; off(); reject(err); } });
      win.setTimeout(() => {
        if (!done) { done = true; off(); reject(new Error('The tutor did not answer in time')); }
      }, 180000);
    });
  }

  async function beginDeepDive() {
    busy = 'deep-question'; deepStatus = 'Asking the tutor for one question…'; render();
    try {
      deepQuestion = await tutorReply(deepDivePrompt(loop));
      if (loop?.phase === 'deep_dive' && !loop.deep_dive?.started_at) {
        const out = await api.post(api.paths.studyLoopEvent(store.get().course.id, loop.loop_id),
          {event: 'discussion.started'}).catch(() => null);
        if (out) loop = normalizeLoop(out) || loop;
      }
      deepStatus = '';
    } catch (err) { deepStatus = friendlyError(err, 'The tutor question could not be loaded.'); }
    busy = ''; render();
  }

  async function submitDeepAnswer() {
    if (!deepAnswer.trim()) { deepStatus = 'Write your answer first.'; render(); return; }
    busy = 'deep-answer'; deepStatus = 'The tutor is reading your answer…'; render();
    const oldQuestion = deepQuestion, answer = deepAnswer.trim();
    try {
      const reply = await tutorReply(deepDivePrompt(loop, answer));
      const saved = await event('discussion.turn', {question: oldQuestion, answer, feedback: reply});
      if (saved) {
        deepQuestion = reply;
        deepAnswer = '';
        deepStatus = 'Your answer is saved. Continue with the tutor’s next question, or finish after at least two exchanges.';
      }
    } catch (err) { deepStatus = friendlyError(err, 'The next question could not be loaded.'); }
    busy = ''; render();
  }

  function deepDiveStage() {
    if (!deepQuestion && !busy) {
      const turns = loop?.deep_dive?.turns || [];
      if (turns.length) deepQuestion = turns[turns.length - 1].feedback || '';
    }
    const turns = loop?.deep_dive?.turns || [];
    const richText = (text, className = 'lh-journey-rich') => {
      const node = h('div', {class: className});
      richRenderer.into(node, text).catch(() => {});
      return node;
    };
    const history = turns.map((turn, i) => h('div', {class: 'lh-journey-turn'},
      h('strong', {text: `Exchange ${i + 1}`}), richText(turn.question, 'lh-small lh-journey-rich'),
      h('p', {text: `Your answer: ${turn.answer}`}),
      turn.feedback ? richText(turn.feedback, 'lh-small lh-journey-rich') : null));
    const answerId = uid('lh-loop-answer');
    return h('div', {class: 'lh-journey-stage'},
      h('p', {class: 'lh-kicker', text: 'Think aloud, one question at a time'}),
      h('h2', {text: 'Deep Dive'}),
      h('p', {text: 'Your course tutor asks one question, responds to your reasoning, then asks the next. The loop stores only the exchanges you complete. Finish after at least two exchanges, or sooner only after one recorded exchange.'}),
      history.length ? h('div', {class: 'lh-journey-dialogue'}, history) : null,
      !deepQuestion ? h('div', {class: 'lh-journey-actions'},
        button(busy ? 'Asking…' : 'Ask the first question', {primary: true, icon: 'chat', onClick: beginDeepDive})) : h('div', {class: 'lh-journey-dialogue'},
        h('div', {class: 'lh-journey-question', dataset: {part: 'deep-question'}}, richText(deepQuestion)),
        h('label', {class: 'lh-label', attrs: {for: answerId}, text: 'Your answer'}),
        h('textarea', {id: answerId, class: 'lh-input', rows: 5, value: deepAnswer,
          attrs: {spellcheck: 'true', maxlength: '8000'}, onInput: e => { deepAnswer = e.target.value; }}),
        h('div', {class: 'lh-journey-actions'},
          button(busy ? 'Sending…' : 'Send and ask the next question', {primary: true, onClick: submitDeepAnswer}),
          turns.length >= 1 ? button(busy ? 'Finishing…' : 'Finish Deep Dive', {onClick: () => event('discussion.completed')}) : null)),
      deepStatus ? h('p', {class: 'lh-small', attrs: {role: 'status'}, text: deepStatus}) : null);
  }

  async function startQuiz() {
    const scope = loop?.scope || 'course';
    busy = 'quiz-start'; render();
    try {
      let set = (practiceData?.sets || []).find(set => set.kind === 'quiz' && set.scope === scope);
      if (!set) {
        const out = await api.post(api.paths.practice(store.get().course.id), {scope, kind: 'quiz', source: 'guide'});
        set = normalizeSets({sets: out?.set ? [out.set] : []}).sets[0];
      }
      if (!set) throw new Error('This part has no quiz yet.');
      busy = '';
      const handle = openQuiz(ctx, set, {title: 'Study Loop quiz', onDone: async (results, completion) => {
        if (!completion?.complete) return;
        const correct = results.filter(row => row.ok).length;
        const topics = Array.from(new Set((set.items || []).map(item => item.topic).filter(Boolean))).slice(0, 10);
        await event('quiz.completed', {set_id: set.id, correct, total: results.length, topics,
          card_ids: results.map(row => row.cardId), attempt_ids: results.map(row => row.eventId)});
      }});
      return handle;
    } catch (err) {
      error = friendlyError(err, 'The quiz could not start.');
      busy = ''; render();
    }
  }

  function quizStage() {
    return h('div', {class: 'lh-journey-stage'},
      h('p', {class: 'lh-kicker', text: 'Retrieve it under a new surface'}),
      h('h2', {text: 'Quiz'}),
      h('p', {text: 'The quiz uses your saved set for this scope when one exists; otherwise Learning Hub builds one from the course guide. Its attempt is linked to this loop and its answers feed normal spaced review.'}),
      h('div', {class: 'lh-journey-actions'}, button(busy === 'quiz-start' ? 'Starting…' : 'Start the quiz', {primary: true, onClick: startQuiz})));
  }

  function summaryStage() {
    const summary = loop?.summary || {};
    const quiz = summary.quiz || {};
    return h('div', {class: 'lh-journey-summary', dataset: {part: 'loop-summary'}},
      h('div', null, h('p', {class: 'lh-kicker', text: 'Your evidence'}), h('h2', {text: 'Study Loop summary'}),
        h('p', {class: 'lh-small', text: `${summary.elapsed_minutes ?? 0} minutes from the stored phase timestamps. ${summary.limitations || ''}`})),
      h('div', {class: 'lh-journey-summary-grid'},
        h('div', null, h('span', {class: 'lh-kicker', text: 'Warm-up'}), h('strong', {text: typeof summary.warmup?.recalled === 'boolean'
          ? (summary.warmup.recalled ? 'Recalled' : 'Needs review')
          : `${summary.warmup?.correct ?? 0} / ${summary.warmup?.total ?? 0}`})),
        h('div', null, h('span', {class: 'lh-kicker', text: 'Deep Dive'}), h('strong', {text: `${summary.deep_dive_turns ?? 0} exchanges`})),
        h('div', null, h('span', {class: 'lh-kicker', text: 'Quiz'}), h('strong', {text: quiz.percent == null ? 'Not counted' : `${quiz.correct} / ${quiz.total}`})),
        h('div', null, h('span', {class: 'lh-kicker', text: 'Quiz score'}), h('strong', {text: quiz.percent == null ? '–' : `${quiz.percent}%`}))),
      h('div', {class: 'lh-two'},
        h('section', null, h('h3', {text: 'Observed strengths'}),
          h('ul', null, (summary.observed_strengths || []).map(line => h('li', {text: line})))),
        h('section', null, h('h3', {text: 'Observed gaps'}),
          h('ul', null, (summary.observed_gaps || []).map(line => h('li', {text: line}))))),
      h('div', {class: 'lh-panel-box'}, h('strong', {text: 'Next action'}), h('p', {text: summary.next_action || ''})),
      h('div', {class: 'lh-journey-actions'},
        button('Open Practice for missed items', {onClick: () => navigate({view: 'practice'})}),
        button('Finish this loop', {primary: true, onClick: () => event('summary.completed').then(() => load({quiet: true}))}),
        button('Start another loop', {onClick: () => { loop = null; render(); }})));
  }

  function selectionStage() {
    const options = scopeOptions();
    if (!options.some(row => row.scope === pickedScope)) pickedScope = options[0]?.scope || 'course';
    const selected = options.find(row => row.scope === pickedScope);
    const where = (selected?.label || 'the whole course').replace(/^(\d+(?:\.\d+)*)\s+·\s+\1\b/, '$1');
    const hasSavedQuiz = practiceData?.sets.some(set => set.scope === pickedScope && set.kind === 'quiz');
    const missingQuiz = selected?.quiz === 0 && !hasSavedQuiz;
    const selectId = uid('lh-loop-scope');
    const groups = [];
    for (const row of options) {
      let group = groups.find(item => item.label === row.group);
      if (!group) groups.push(group = {label: row.group, items: []});
      group.items.push(h('option', {value: row.scope, text: row.label, selected: row.scope === pickedScope,
        dataset: {depth: String(row.depth)}}));
    }
    const select = h('select', {class: 'lh-select', id: selectId, dataset: {part: 'loop-scope'},
      onChange: e => { pickedScope = e.target.value; render(); }},
    groups.map(group => h('optgroup', {label: group.label}, group.items)));
    const control = createCustomSelect(select, {label: 'Choose what this loop covers', part: 'loop-scope'});
    return h('div', {class: 'lh-journey-stage'},
      h('p', {class: 'lh-kicker', text: 'Guided Study · setup'}),
      h('h2', {text: 'Choose what this Study Loop covers'}),
      h('p', {text: `Setup comes before the five saved phases. This loop will use ${where}: warm up, read with the coursebook beside you, talk the idea through with your tutor one question at a time, take a quiz, and receive an evidence-based summary.`}),
      h('label', {class: 'lh-label', attrs: {for: selectId}, text: 'Choose what this loop covers'}),
      control.el,
      missingQuiz ? h('p', {class: 'lh-small', attrs: {role: 'status'},
        text: 'This part has no quiz for Guided Study yet. You can read the guide or choose another scope.'}) : null,
      h('div', {class: 'lh-journey-actions'},
        missingQuiz ? button('Open Study', {primary: true, onClick: () => navigate({view: 'study'})})
          : button(busy === 'start' ? 'Starting…' : 'Start Guided Study', {primary: true, onClick: startLoop}),
        button('Practise without the loop', {onClick: () => navigate({view: 'practice'})})));
  }

  function renderSide() {
    const at = loop?.phase === 'completed' ? PHASES.length : (PHASE_INDEX.get(loop?.phase) ?? 0);
    const pct = Math.round(100 * at / PHASES.length);
    replace(side,
      h('section', {class: 'lh-card'},
        h('p', {class: 'lh-kicker', text: 'Guided Study'}),
        h('h2', {text: loop ? phaseTitle() : 'Five phases'}),
        h('ol', {class: 'lh-journey-map', attrs: {'aria-label': 'Study Loop phases'}},
          PHASES.map(([id, label], i) => h('li', {class: 'lh-journey-step', dataset: {phase: id, state: loop ? phaseState(loop, id) : 'upcoming'},
            attrs: {'aria-current': loop && phaseState(loop, id) === 'current' ? 'step' : null}},
          h('span', {class: 'n', text: phaseState(loop, id) === 'done' ? '✓' : String(i + 1)}),
          h('span', {text: label})))),
        h('div', {class: 'lh-bar', attrs: {role: 'progressbar', 'aria-label': 'Study Loop progress',
          'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(pct)}}, h('span', {style: {width: pct + '%'}})),
        loop ? h('p', {class: 'lh-small', text: `${pct}% through the phase map`}) : null),
      h('section', {class: 'lh-card'},
        h('p', {class: 'lh-kicker', text: 'State is saved'}),
        h('p', {class: 'lh-small', text: 'Phase, answers, Deep Dive exchanges and the linked quiz live on the Learning Hub server. Reopening the app restores this panel from that state.'}),
        loop ? button('Reload from server', {onClick: () => load()}) : null));
  }

  function render() {
    if (store.get().course.state !== 'ready') return;
    if (loading) {
      replace(main, h('p', {class: 'lh-kicker', text: 'Guided Study'}), h('h2', {text: 'Restoring your Study Loop…'}),
        h('div', {class: 'lh-skeleton'}, h('span'), h('span'), h('span')));
    } else if (!loop) {
      replace(main, selectionStage());
    } else {
      const stage = loop.phase === 'warm_up' ? warmupStage() :
        loop.phase === 'reading' ? readingStage() :
          loop.phase === 'deep_dive' ? deepDiveStage() :
            loop.phase === 'quiz' ? quizStage() :
              loop.phase === 'summary' ? summaryStage() :
                h('div', {class: 'lh-journey-stage'}, h('h2', {text: 'Loop complete'}),
                  h('p', {text: 'The saved summary remains available below.'}), summaryStage());
      replace(main, h('div', {class: 'lh-journey-head'},
        h('div', null, h('p', {class: 'lh-kicker', text: `Guided Study · ${phaseTitle()}`}),
          h('h2', {text: loop.title || 'Study Loop'}),
          h('p', {class: 'lh-small', text: `Phase ${Math.max(1, Math.min(5, (PHASE_INDEX.get(loop.phase) ?? 0) + 1))} of 5`})),
        h('span', {class: 'lh-badge lh-tone-accent', text: phaseTitle()})), stage,
      error ? h('div', {class: 'lh-banner error', attrs: {role: 'alert'}}, h('div', null, h('p', {text: error}),
        button('Retry', {onClick: () => load()}))) : null);
    }
    renderSide();
  }

  const off = store.subscribe((state, prev) => {
    if (!prev || state.course.id !== prev.course?.id || state.route !== prev.route) load();
  });
  load();
  return () => {
    disposed = true;
    off();
    if (offSession) offSession();
    if (session) session.setActive(false);
    dock.dispose();
  };
}
