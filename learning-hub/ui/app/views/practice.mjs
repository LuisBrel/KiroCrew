/** Practice: quizzes and flashcards for this section, this unit or the whole course,
 * built from the study guide now or written by the tutor; weak-spot practice from the
 * tutor engine's proposals with the numbers behind each one; and every saved set.
 * Routes (F7): GET|POST /courses/<id>/practice, POST /practice/cards/<cid>/review,
 * GET /tutor/proposals, POST /tutor/proposals/<pid>/{accept,dismiss}. */
import {h, replace, button, uid} from '../dom.mjs';
import {friendlyError, plainTitle} from '../api.mjs';
import {ensureC2Styles, SCOPE_WORDS, normalizeSets, scopesFor, scopeKey, practicePath, openQuiz, askTutor,
  normalizeProposals, normalizeWeak, plainWhy, keepFocus, focusKey, cleanTitle, normalizeMixed, roundOf} from '../quiz.mjs';
import {openFlashcards} from '../flashcards.mjs';
import {mountExamCard} from '../exam.mjs';
import {createCustomSelect} from '../select-menu.mjs';
import {openSteps, normalizeSteps} from '../quiz.mjs';  // R17 K11 G6

const KIND_WORDS = Object.freeze({quiz: {noun: 'quiz', make: 'Create a quiz for', start: 'Start quiz', icon: 'target'},
  flashcards: {noun: 'flashcards', make: 'Create flashcards for', start: 'Review cards', icon: 'note'}});

/** What to ask the tutor for, in the learner's own words (they press Send). */
export function tutorRequest(kind, title, scopeWords) {
  const what = kind === 'flashcards' ? 'a deck of 10 flashcards' : 'a six-question mixed assessment';
  const assessment = kind === 'flashcards' ? '' :
    ' Use one each of single_choice, multiple_select, matching, ordering, numeric and open_response. '
    + 'For every item include a model answer and an assessment object: options/correct for choice types; '
    + 'left/right/correct for matching; steps/correct_order for ordering; target/tolerance/unit for numeric; '
    + 'rubric criteria with id, label, weight and observable evidence for open_response.';
  return `Please write ${what} on "${title}" from my course sources. Give every ${kind === 'flashcards' ? 'card a clear answer' : 'question a model answer'}.${assessment} `
    + `and save it to my practice sets for ${scopeWords.toLowerCase()} so I can use it in Practice.`;
}

export function proposalRequest(p, title) {
  const desc = typeof p.action?.description === 'string' && p.action.description ? ` I seem to mix this up: "${p.action.description}".` : '';
  if (p.type === 'misconception-fix') return `Help me clear up a mix-up in "${title}".${desc} Ask me questions first, then explain where my thinking goes wrong.`;
  if (p.type === 'explain-differently') return `Please explain "${title}" in a different way. I keep missing questions on it. Try an analogy first, then check my understanding with one question.`;
  return `Show me one worked example on "${title}", then give me a fresh problem to try on my own before you help.`;
}

export function createPracticeModel(ctx, hooks = {}) {
  const {api, store} = ctx;
  const byCourse = new Map(); // id -> {state, data, error, proposals, weak}
  const listeners = new Set();
  const emit = () => { for (const fn of Array.from(listeners)) fn(); };

  function entry(id) {
    if (!byCourse.has(id)) byCourse.set(id, {state: 'idle', data: null, error: '', proposals: [], proposalsState: 'idle', weak: null});
    return byCourse.get(id);
  }

  async function load(id, {quiet = false, history = true} = {}) {
    if (!id) return;
    const e = entry(id);
    const mine = (e.seq = (e.seq || 0) + 1);
    if (!quiet || !e.data) { e.state = 'loading'; e.error = ''; emit(); }
    const [sets, weak] = await Promise.allSettled([api.get(practicePath(api, id)), history ? api.weakAreas(id) : null]);
    // The weak-areas read is what creates a course's proposals, so list them only after it (first visit).
    const [proposals] = await Promise.allSettled([history ? api.get(api.paths.proposals() + `?course_id=${encodeURIComponent(id)}`) : null]);
    if (mine !== e.seq) return; // a newer load for this course is on its way
    if (sets.status === 'fulfilled') { e.data = normalizeSets(sets.value, scope => words(id, scope)); e.state = 'ready'; }
    else if (!e.data) { e.state = 'error'; e.error = friendlyError(sets.reason); }
    e.weak = weak.status === 'fulfilled' ? normalizeWeak(weak.value, id) : null;
    const fromSnapshot = e.weak ? normalizeProposals(e.weak.proposals, id) : [];
    e.proposals = proposals.status === 'fulfilled' ? normalizeProposals(proposals.value, id) : fromSnapshot;
    e.proposalsState = proposals.status === 'fulfilled' || e.weak ? 'ready' : 'unavailable';
    emit();
  }

  /** Plain words for a practice scope in this course ("Unit 1: Sequences"). */
  function words(id, scope) {
    if (scope === 'course') return 'the whole course';
    const guide = byCourse.get(id)?.data?.guide?.outline || [];
    for (const u of guide) {
      if (u.scope === scope) return cleanTitle(plainTitle(u.title, 'one unit'));
      for (const s of u.sections) if (s.scope === scope) return cleanTitle(plainTitle(s.title, 'one section'));
    }
    return scopeKey(scope) === 'unit' ? 'one unit' : 'one section';
  }

  function scopes(s = store.get()) {
    const e = byCourse.get(s.course.id);
    return scopesFor(s.route, s.course.outline, e?.data?.guide?.outline || []);
  }

  /** The newest saved set for a scope and kind, preferring one with due items. */
  function savedFor(id, scope, kind) {
    const sets = (byCourse.get(id)?.data?.sets || []).filter(x => x.scope === scope && x.kind === kind);
    return sets.slice().sort((a, b) => (b.due - a.due) || String(b.createdAt).localeCompare(String(a.createdAt)))[0] || null;
  }

  function open(set, scopeWords, after, {history = true, courseId = store.get().course.id} = {}) {
    const run = set.kind === 'flashcards' ? openFlashcards : openQuiz;
    const back = hooks.focusKey ? hooks.focusKey() : null;
    return run(ctx, set, {scopeWords, onDone: results => {
      if (results.length) load(courseId, {quiet: true, history});
      if (hooks.restore) hooks.restore(back);
      if (after) after(results);
    }});
  }

  /** Create (or reuse) a guide set for a scope and open it. */
  async function start(kind, target, {current = () => true, onDone = null, history = true} = {}) {
    const id = store.get().course.id;
    const existing = savedFor(id, target.scope, kind);
    const scopeWords = plainTitle(target.title, words(id, target.scope));
    if (existing) return current() ? open(existing, scopeWords, onDone, {history, courseId: id}) : null;
    try {
      const out = await api.post(api.paths.practice(id), {scope: target.scope, kind, source: 'guide'});
      const set = normalizeSets({sets: out?.set ? [out.set] : []}, sc => words(id, sc)).sets[0];
      if (!current()) return null;
      if (!set) { ctx.toast(`The study guide has no ${KIND_WORDS[kind].noun} for this part yet.`); return null; }
      load(id, {quiet: true, history});
      return open(set, scopeWords, onDone, {history, courseId: id});
    } catch (err) {
      ctx.toast(`The ${KIND_WORDS[kind].noun} could not be made. ${friendlyError(err)}`);
      return null;
    }
  }

  async function decide(p, decision) {
    const id = store.get().course.id;
    try { await api.post(api.paths.proposal(p.id, decision), {}); }
    catch (err) { ctx.toast(friendlyError(err)); return false; }
    const e = entry(id);
    e.proposals = e.proposals.filter(x => x.id !== p.id);
    emit();
    return true;
  }

  /** Run a weak-spot proposal: accept it, then practise its scope or ask the tutor. */
  async function runProposal(p, title) {
    const id = store.get().course.id;
    if (!(await decide(p, 'accept'))) return;
    if (p.words.tutor || !p.scope) { askTutor(ctx, id, p.words.tutor ? proposalRequest(p, title) : tutorRequest('quiz', title, 'this topic')); return; }
    const kind = p.words.practice;
    const due = savedFor(id, p.scope, kind);
    if (due) open(due, title); else start(kind, {scope: p.scope, title});
  }

  /** G3: one interleaved quiz across the topics already practised (POST /practice/mixed), in the
   * server's order: no two neighbours from one topic, more from the weak ones. */
  async function startMixed() {
    const id = store.get().course.id;
    let out;
    try { out = normalizeMixed(await api.post(api.paths.mixedPractice(), {course_id: id})); }
    catch (err) { ctx.toast(`Mixed practice could not start. ${friendlyError(err)}`); return null; }
    if (!out.set) {
      ctx.toast(out.status === 'not-enough-practice'
        ? 'Mixed practice mixes topics you have already practised on their own. Do a quiz in at least two topics first.'
        : 'There are no questions to mix yet.');
      return null;
    }
    const back = hooks.focusKey ? hooks.focusKey() : null;
    return openQuiz(ctx, out.set, {title: 'Mixed practice', items: out.set.items, scopeWords: `${out.set.topics} topics`,
      onDone: results => {
        if (results.length) load(id, {quiet: true});
        if (hooks.restore) hooks.restore(back);
      }});
  }

  /** Rapid trivia: the five most useful due/new items for the current scope. */
  async function startTrivia() {
    const s = store.get();
    const sc = scopes(s);
    const target = sc.section || sc.unit || sc.course;
    let set = savedFor(s.course.id, target.scope, 'quiz');
    if (!set) {
      try {
        const out = await api.post(api.paths.practice(s.course.id), {scope: target.scope, kind: 'quiz', source: 'guide'});
        set = normalizeSets({sets: out?.set ? [out.set] : []}, scope => words(s.course.id, scope)).sets[0];
      } catch (err) {
        ctx.toast(`Rapid trivia could not start. ${friendlyError(err)}`);
        return null;
      }
    }
    if (!set?.items?.length) { ctx.toast('There are no questions for this part yet.'); return null; }
    const items = roundOf(set.items, 5);
    return openQuiz(ctx, set, {title: 'Rapid trivia', items, scopeWords: `${items.length} quick checks`,
      onDone: results => { if (results.length) load(s.course.id, {quiet: true}); }});
  }

  /** G6: one pass of a faded worked example from a guide section (POST /practice/steps): its first steps are
   * given and the last ones are the learner's to write, one at a time. "Practise again" starts the next pass. */
  async function startSteps(target) {
    const id = store.get().course.id;
    let out;
    try { out = normalizeSteps(await api.post(api.paths.stepsPractice(), {course_id: id, section_id: target.id})); }
    catch (err) { ctx.toast(`Step practice could not start. ${friendlyError(err)}`); return null; }
    if (!out.set) { ctx.toast('This section has no worked example to practise step by step yet. Pick another section.'); return null; }
    const back = hooks.focusKey ? hooks.focusKey() : null;
    return openSteps(ctx, out, {again: () => startSteps(target), onDone: () => { if (hooks.restore) hooks.restore(back); }});
  }

  return {
    entry, load, words, scopes, savedFor, open, start, decide, runProposal, startMixed, startTrivia, startSteps,
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  };
}

function sectionTitle(outline, id) {
  for (const u of outline?.units || []) { if (u.id === id) return u.title; for (const s of u.sections) if (s.id === id) return s.title; }
  return '';
}

export function mount(el, ctx) {
  ensureC2Styles(el);
  const {store, navigate} = ctx;
  const model = createPracticeModel(ctx, {
    focusKey: () => focusKey(el.ownerDocument.activeElement, el),
    /** The opener may have been redrawn while the dialog was open: focus its twin,
     * else the first scope button, so keyboard users never land on the page body. */
    restore: key => {
      const doc = el.ownerDocument;
      if (el.contains(doc.activeElement) || el.hidden) return;
      const twin = key && Array.from(el.querySelectorAll('button')).find(n => focusKey(n, el) === key);
      const target = twin || el.querySelector('[data-part="quiz-scopes"] button:enabled, [data-part="sets"] button');
      if (target) target.focus({preventScroll: true});
    },
  });
  const ids = {quiz: uid('lh-pr-quiz'), cards: uid('lh-pr-cards'), weak: uid('lh-pr-weak'), sets: uid('lh-pr-sets')};
  const status = h('div', {dataset: {part: 'practice-status'}});
  const scopeBar = h('div', {class: 'lh-scopebar', dataset: {part: 'scope'}});
  const quizCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.quiz}, dataset: {part: 'quiz-card'}});
  const cardsCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.cards}, dataset: {part: 'cards-card'}});
  const weakCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.weak}, dataset: {part: 'weak-card'}});
  const setsCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.sets}, dataset: {part: 'sets-card'}});
  const mixId = uid('lh-pr-mix');
  const mixCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': mixId}, dataset: {part: 'mix-card'}},
    h('h2', {id: mixId, text: 'Mix your topics'}),
    h('p', {class: 'lh-small', text: 'One quiz across the topics you have already practised. No two questions in a row come from the same topic, '
      + 'and more come from your weak spots. Each question names its topic after you answer it.'}),
    h('div', {class: 'lh-row'}, button('Mixed practice', {icon: 'target', onClick: () => model.startMixed()})));
  const triviaId = uid('lh-pr-trivia');
  const triviaCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': triviaId}, dataset: {part: 'trivia-card'}},
    h('h2', {id: triviaId, text: 'Rapid trivia'}),
    h('p', {class: 'lh-small', text: 'Five quick checks from this section, unit or course. Feedback comes one question at a time, and each answer feeds the same review schedule.'}),
    h('div', {class: 'lh-row'}, button('Start rapid trivia', {icon: 'sparkle', primary: true, onClick: () => model.startTrivia()})));
  // G4 (R17 K12): a timed mock exam from the same mixed draw; a finished paper refreshes the deck and weak spots.
  const examCard = mountExamCard(ctx, {courseId: () => store.get().course.id,
    onFinished: () => { const cid = store.get().course.id; if (cid) model.load(cid, {quiet: true}); }}).el;
  const body = h('div', {class: 'lh-stack lh-practice-body'}, scopeBar, h('div', {class: 'lh-two'}, quizCard, cardsCard), triviaCard, mixCard, examCard, weakCard, setsCard);
  el.appendChild(h('div', {class: 'lh-stack lh-practice'}, status, body));

  // G6 (R17 K11): exam-sheet step practice, a faded worked example, between mixed practice and the weak spots.
  const stepsId = uid('lh-pr-steps');
  const stepsCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': stepsId}, dataset: {part: 'steps-card'}});
  body.insertBefore(stepsCard, weakCard);
  let stepsPick = '', stepsOpen = '';
  const sectionLabel = s => `${/^s-\d+(?:-\d+)*$/.test(s.id) ? s.id.slice(2).replace(/-/g, '.') + ' ' : ''}${cleanTitle(s.title) || s.id}`;

  function renderSteps(e, sc) {
    const sections = (e.data?.guide?.outline || []).flatMap(u => u.sections);
    const head = [h('h2', {id: stepsId, text: 'Exam-sheet steps'}),
      h('p', {class: 'lh-small', text: 'Solve a worked example from the study guide one written step at a time, the way you would on the exam sheet. '
        + 'You start by writing its last step. Get every step right and the next time leaves one more step for you to write; a miss gives one back.'})];
    if (e.data?.guide?.state !== 'ready' || !sections.length) {
      replace(stepsCard, head, h('p', {class: 'lh-small', dataset: {part: 'steps-missing'}, text: 'Step practice starts once the study guide is published.'}));
      return;
    }
    const open = sc.section && sections.some(s => s.id === sc.section.id) ? sc.section.id : '';
    if (open && open !== stepsOpen) stepsPick = open;   // a newly opened section is the default
    stepsOpen = open;
    if (!sections.some(s => s.id === stepsPick)) stepsPick = sections[0].id;
    const pickId = uid('lh-pr-steps-pick');
    const pick = h('select', {class: 'lh-select', id: pickId, dataset: {part: 'steps-section'}, onChange: ev => { stepsPick = ev.target.value; }},
      sections.map(s => h('option', {value: s.id, text: sectionLabel(s), selected: s.id === stepsPick})));
    const pickControl = createCustomSelect(pick, {label: 'Worked example from the section', part: 'steps-section'});
    replace(stepsCard, head,
      h('label', {class: 'lh-label', attrs: {for: pickId}, text: 'Worked example from the section'}), pickControl.el,
      h('div', {class: 'lh-row', style: {'margin-top': '10px'}}, button('Practise step by step', {icon: 'note', onClick: () => {
        const s = sections.find(x => x.id === pick.value);
        model.startSteps({id: pick.value, title: s ? s.title : ''});
      }})));
  }

  function renderScope(sc) {
    const where = sc.shellSection ? `${sc.shellSection.title}` : (sc.shellUnit ? sc.shellUnit.title : 'the whole course');
    replace(scopeBar, h('span', {class: 'lh-kicker', text: 'Practising'}), h('strong', {text: where}),
      sc.shellSection ? null : h('span', {class: 'lh-small', text: 'Pick a section in the sidebar to practise just that part.'}));
  }

  function kindCard(kind, card, headId, e, sc) {
    const k = KIND_WORDS[kind];
    const ready = e.data?.guide?.state === 'ready';
    const targets = [['section', sc.section, sc.shellSection], ['unit', sc.unit, sc.shellUnit], ['course', sc.course, true]];
    const reasons = [];
    const buttons = targets.map(([key, target, shell], i) => {
      const count = target ? target[kind] : 0;
      let why = '';
      if (!ready) why = 'the study guide is not published yet';
      else if (!shell) why = key === 'section' ? 'open a section in the sidebar first' : 'open a unit in the sidebar first';
      else if (!target) why = 'this part is not in the study guide';
      else if (!count) why = `the study guide has no ${k.noun} here`;
      if (why) reasons.push(`${SCOPE_WORDS[key]}: ${why}.`);
      const label = !why && count > 0 ? `${SCOPE_WORDS[key]} (${count})` : SCOPE_WORDS[key];
      const b = button(label, {primary: i === 0 && !why, attrs: {title: why ? '' : `${count} from the study guide`},
        onClick: () => model.start(kind, {scope: target.scope, title: target.title})});
      b.disabled = !!why;
      b.dataset.scope = key;
      return b;
    });
    const best = targets.find(([, , shell]) => shell && shell !== true) || targets[2];
    const askTitle = best[2] === true ? (store.get().courses.list.find(c => c.id === store.get().course.id)?.title || 'this course') : best[2].title;
    const ask = button(`Ask the tutor to write ${kind === 'quiz' ? 'a quiz' : 'flashcards'}`, {icon: 'chat',
      onClick: () => askTutor(ctx, store.get().course.id, tutorRequest(kind, askTitle, SCOPE_WORDS[best[0]]))});
    // A never-seen card counts as due (it starts right away) but it is not a review: say the two apart (R17 K5).
    const flash = new Map();
    const scopedFlash = new Map();
    const scope = sc.section?.scope || sc.unit?.scope;
    for (const set of e.data.sets.filter(x => x.kind === 'flashcards')) {
      for (const item of set.items) {
        flash.set(item.cardId, item);
        if (scope === set.scope) scopedFlash.set(item.cardId, item);
      }
    }
    const due = e.data.cardCounts?.reviews ?? Array.from(flash.values()).filter(i => i.due && i.status !== 'new').length;
    const fresh = e.data.cardCounts?.fresh ?? Array.from(flash.values()).filter(i => i.status === 'new').length;
    const scoped = Array.from(scopedFlash.values());
    const scopedDue = scoped.filter(i => i.due && i.status !== 'new').length;
    const scopedFresh = scoped.filter(i => i.status === 'new').length;
    replace(card,
      h('h2', {id: headId, text: kind === 'quiz' ? 'Quizzes' : 'Flashcards'}),
      h('p', {class: 'lh-small', text: kind === 'quiz' ? 'Questions come from the study guide, or ask the tutor to write a set. Quizzes open in a window over the page.'
        : e.data.cardCountsUnavailable ? 'Flashcard review counts are temporarily unavailable.' : `${cardsLine(due, fresh)} Course totals.`}),
      kind === 'flashcards' && scope && !e.data.cardCountsUnavailable ? h('p', {class: 'lh-small',
        text: `${sc.section ? 'This section' : 'This unit'} has ${scopedDue} due for review and ${scopedFresh} new.`}) : null,
      h('h3', {text: `${k.make}:`}),
      h('div', {class: 'lh-row', attrs: {role: 'group', 'aria-label': k.make}, dataset: {part: `${kind}-scopes`}}, buttons),
      reasons.length ? h('ul', {class: 'lh-small', dataset: {part: `${kind}-reasons`}}, reasons.map(r => h('li', {text: r}))) : null,
      h('div', {class: 'lh-row', style: {'margin-top': '10px'}}, ask));
  }

  function renderWeak(e) {
    const outline = store.get().course.outline;
    const head = [h('h2', {id: ids.weak, text: 'Practice my weak spots'}),
      h('p', {class: 'lh-small', text: 'Picked from your quizzes, flashcards and tutor sessions. Each one says why.'})];
    if (e.proposalsState !== 'ready') { replace(weakCard, head, h('p', {text: 'Weak spots appear here after a few practice rounds.'})); return; }
    if (!e.proposals.length) {
      const few = e.weak && e.weak.insufficient > 0 && !e.weak.rows.length;
      replace(weakCard, head, h('p', {text: few ? 'Practice a few more questions first. A topic shows up after at least two scored tries.' : 'Nothing needs another look right now.'}));
      return;
    }
    replace(weakCard, head,
      h('ul', {class: 'lh-weak', dataset: {part: 'proposals'}}, e.proposals.map(p => {
        const title = plainTitle(p.title, sectionTitle(outline, p.topicId) || 'A topic in this course');
        return h('li', {dataset: {proposal: p.id}},
          h('div', {class: 'lh-row lh-between'}, h('strong', {text: title}), h('span', {class: 'lh-badge lh-pill lh-tone-warning', text: p.words.label})),
          h('div', {class: 'lh-why', text: plainWhy(p)}),
          p.terms.length ? h('details', {class: 'lh-hint'}, h('summary', {text: 'The numbers behind this'}),
            h('ul', {class: 'lh-small'}, p.terms.map(t => h('li', {text: `${t.name}: ${Math.round(t.value * 100)}%${t.detail ? ` (${t.detail})` : ''}`})))) : null,
          h('div', {class: 'lh-row', style: {'margin-top': '8px'}},
            button(p.words.act, {primary: true, onClick: () => model.runProposal(p, title)}),
            button('Not now', {onClick: () => model.decide(p, 'dismiss').then(ok => { if (ok) ctx.toast('Hidden for today.'); })})));
      })),
      button('See every weak spot in Progress', {icon: 'chart', onClick: () => navigate({view: 'progress'})}));
  }

  function cardsLine(due, fresh) {
    const reviews = due ? `${due} ${due === 1 ? 'card is' : 'cards are'} due for review today` : '';
    const news = fresh ? `${fresh} new ${fresh === 1 ? 'card is' : 'cards are'} ready to learn` : '';
    if (reviews && news) return `${reviews}, and ${news}.`;
    if (reviews) return `${reviews}.`;
    if (news) return `No reviews are due today. ${news[0].toUpperCase()}${news.slice(1)}.`;
    return 'No cards are due today. New decks start right away.';
  }

  function renderSets(e) {
    const sets = (e.data?.sets || []).slice().sort((a, b) => (b.due - a.due) || String(b.createdAt).localeCompare(String(a.createdAt)));
    replace(setsCard, h('h2', {id: ids.sets, text: 'Your saved sets'}),
      sets.length ? h('ul', {class: 'lh-sets', dataset: {part: 'sets'}}, sets.map(set => h('li', {dataset: {set: set.id}},
        h('div', {class: 'lh-row lh-between'},
          h('div', null, h('strong', {text: set.title}),
            h('div', {class: 'lh-small', text: [set.kind === 'quiz' ? `${set.count} ${set.count === 1 ? 'question' : 'questions'}` : `${set.count} ${set.count === 1 ? 'card' : 'cards'}`,
              set.items.some(item => item.due === null) ? 'Review schedule unavailable' : set.due ? `${set.due} due` : 'nothing due',
              set.tutor ? 'written by your tutor' : 'from the study guide'].join(' · ')})),
          button(KIND_WORDS[set.kind].start, {icon: KIND_WORDS[set.kind].icon, onClick: () => model.open(set, model.words(store.get().course.id, set.scope))})))))
        : h('p', {class: 'lh-small', text: 'Sets you create appear here, so you can come back to them any time.'}));
  }

  function render() { keepFocus(el, draw); }
  function draw() {
    const s = store.get();
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    const e = model.entry(s.course.id);
    if (e.state === 'idle') { model.load(s.course.id); return; }
    if (e.state === 'loading' && !e.data) {
      replace(status, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading your practice'}}, h('span'), h('span'), h('span')));
      body.hidden = true; return;
    }
    if (e.state === 'error' && !e.data) {
      replace(status, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'practice-error'}},
        h('div', null, h('h2', {text: 'Practice could not load'}), h('p', {text: e.error}),
          button('Try again', {icon: 'retry', primary: true, onClick: () => model.load(s.course.id)}))));
      body.hidden = true; return;
    }
    replace(status); body.hidden = false;
    const sc = model.scopes(s);
    renderScope(sc);
    if (e.data.guide.state !== 'ready') {
      scopeBar.appendChild(h('span', {class: 'lh-small', dataset: {part: 'guide-missing'}, text: 'The study guide for this course is not published yet, so questions come from your tutor for now.'}));
    }
    kindCard('quiz', quizCard, ids.quiz, e, sc);
    kindCard('flashcards', cardsCard, ids.cards, e, sc);
    renderWeak(e);
    renderSets(e);
    renderSteps(e, sc);
  }

  const offModel = model.subscribe(render);
  const offStore = store.subscribe((s, prev) => {
    if (s.course !== prev.course || s.route !== prev.route) {
      if (s.route.view === 'practice' && prev.route.view !== 'practice' && s.course.state === 'ready') model.load(s.course.id, {quiet: true});
      render();
    }
  });
  render();
  return () => { offModel(); offStore(); };
}
