/** Home: the next step, the course progress line and the weak-spots slot. Only titles
 * and plain sentences reach the page; ids stay in URLs and data attributes. */
import {h, replace, button, bar, uid} from '../dom.mjs';
import {outlineStats, nextSection, firstOpenSection, formatMinutes} from '../store.mjs';
import {normalizeWeakAreas} from '../api.mjs';
import {termRows} from '../quiz.mjs';
import {todayCard, normalizePlan} from '../exam-plan.mjs';
import {degreePulse, loadDegree} from './degree.mjs';

const ID_TOKEN = /\b(?=[\w.-]*\d)[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)+\b/g;

/** A tutor note with known ids swapped for titles; null when an unknown id remains. */
export function plainNote(text, outline) {
  if (typeof text !== 'string' || !text.trim()) return null;
  const titles = new Map();
  for (const u of outline?.units || []) { titles.set(u.id, u.title); for (const s of u.sections) titles.set(s.id, s.title); }
  let unknown = false;
  const out = text.trim().replace(ID_TOKEN, token => (titles.has(token) ? titles.get(token) : (unknown = true, token)));
  return unknown ? null : out;
}

function sectionTitle(outline, id) {
  for (const u of outline?.units || []) for (const s of u.sections) if (s.id === id) return s.title;
  return null;
}

/** B1 serves {courses: [{course_id, topics: [{topic_id, title, label, score, terms}]}], proposals}.
 * Only that shape is read; each topic's "why" is its top two terms. */
export function weakRows(raw, courseId) {
  const block = Array.isArray(raw?.courses) ? raw.courses.find(c => c && c.course_id === courseId) || null : null;
  const topics = Array.isArray(block?.topics) ? block.topics : [];
  const cards = t => (Array.isArray(t.signals?.due_cards) ? t.signals.due_cards.length : 0);
  // An on-track topic shown only because flashcards are due says so, not "Low confidence: 50%" (R17 K5).
  return {topics: topics.filter(t => t && typeof t === 'object').map(t => ({...t, why: t.ranked === false && cards(t)
    ? [`${cards(t)} ${cards(t) === 1 ? 'flashcard is' : 'flashcards are'} due`]
    : termRows(t.terms).slice(0, 2).map(r => `${r.name}: ${Math.round(r.value * 100)}%`)}))};
}

export function mount(el, ctx) {
  const {store, api, navigate} = ctx;
  const weak = new Map();
  let disposed = false, degree = null, degreeRequest = 0;
  const ids = {degree: uid('lh-home-degree'), next: uid('lh-home-next'), progress: uid('lh-home-progress'), weak: uid('lh-home-weak')};
  const degreeCard = h('section', {class: 'lh-card lh-degree-home', attrs: {'aria-labelledby': ids.degree}, dataset: {part: 'career-status', state: 'loading'}});
  const nextCard = h('section', {class: 'lh-card lh-hero', attrs: {'aria-labelledby': ids.next}, dataset: {part: 'next'}});
  const progressCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.progress}, dataset: {part: 'progress'}});
  const weakBody = h('div', {attrs: {'aria-live': 'polite'}});
  const weakCard = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.weak}, dataset: {part: 'weak'}},
    h('h2', {id: ids.weak, text: 'Weak spots'}), weakBody);
  const howto = h('details', {class: 'lh-card lh-howto', dataset: {part: 'howto'}},
    h('summary', {text: 'How Learning Hub works'}),
    h('ol', {class: 'lh-steps'},
      h('li', {text: 'Pick a section in the sidebar and read it in Study.'}),
      h('li', {text: 'Ask the Tutor whenever something is unclear.'}),
      h('li', {text: 'Practice with quizzes and flashcards. Your weak spots update after every round.'}),
      h('li', {text: 'Open Progress to see how far you have come.'})));
  // R17 K13 G8: today's slice of the exam plan; hidden until the plan route answers.
  const planHead = uid('lh-home-plan');
  const planCard = h('section', {class: 'lh-card', hidden: true, attrs: {'aria-labelledby': planHead}, dataset: {part: 'plan', state: 'loading'}});
  const plans = new Map(), planSeq = new Map();
  el.appendChild(h('div', {class: 'lh-stack lh-home'}, degreeCard, nextCard, planCard, h('div', {class: 'lh-two'}, progressCard, weakCard), howto));

  function go(unit, section, view) { navigate({unit: unit.id, section: section.id, view}); }

  function renderDegree() {
    if (degree?.state === 'loading') {
      degreeCard.dataset.state = 'loading';
      replace(degreeCard, h('h2', {id: ids.degree, text: 'Career status'}),
        h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading your degree position'}}, h('span'), h('span')));
      return;
    }
    if (degree?.state === 'error' || !degree?.data) {
      degreeCard.dataset.state = 'unavailable';
      replace(degreeCard,
        h('h2', {id: ids.degree, text: 'Career status'}),
        h('p', {text: 'Your degree position could not load just now.'}),
        h('p', {class: 'lh-small', text: 'The course workspace is still available. Open Degree to retry.'}),
        button('Open Degree', {icon: 'cap', onClick: () => navigate({view: 'degree'})}));
      return;
    }
    const p = degreePulse(degree.data);
    const status = p.status;
    const requiredWeek = degree.data.pace?.required?.credits_per_week;
    const requiredMonth = degree.data.pace?.required?.credits_per_30_days;
    const scheduled = degree.data.scenarios?.scheduled?.projected_graduation_date;
    const noPlan = degree.data.scenarios?.no_planned_change?.projected_graduation_date;
    degreeCard.dataset.state = status.key;
    replace(degreeCard,
      h('div', {class: 'lh-row lh-between lh-degree-home-head'},
        h('div', null, h('p', {class: 'lh-kicker', text: 'Career status'}), h('h2', {id: ids.degree, text: status.label})),
        h('span', {class: `lh-badge${status.tone ? ` lh-tone-${status.tone}` : ''}`, text: status.label})),
      h('p', {class: 'lh-degree-home-line'}, h('strong', {text: `${p.passed} of ${p.total} credits · ${pctCopy(p.creditRatio)}`}),
        ` while ${pctCopy(p.elapsedRatio)} of the planned time has elapsed.`),
      h('div', {class: 'lh-degree-home-bars'},
        h('div', null, h('span', {class: 'lh-small', text: 'Credits'}), bar((p.creditRatio || 0) * 100, {label: 'Degree credits completed'})),
        h('div', null, h('span', {class: 'lh-small', text: 'Calendar'}), bar((p.elapsedRatio || 0) * 100, {label: 'Calendar elapsed'}))),
      h('p', {class: 'lh-small', dataset: {part: 'career-next'}},
        `${p.remaining} credits remain. Required: ${number(requiredWeek, 2)} credits/week or ${number(requiredMonth, 2)} per 30 days.`),
      scheduled || noPlan ? h('p', {class: 'lh-small lh-degree-home-drift', dataset: {part: 'career-drift', scheduled: scheduled || '', noPlan: noPlan || ''}},
        `${scheduled ? `Scheduled target: ${date(scheduled)}.` : ''}${noPlan ? ` Continuing the old pace projects ${date(noPlan)}.` : ''}`) : null,
      button('See exact position and next module', {icon: 'cap', primary: true, onClick: () => navigate({view: 'degree'})}));
  }

  function pctCopy(value) {
    return typeof value === 'number' && Number.isFinite(value) ? `${(value * 100).toFixed(1)}%` : '—';
  }

  function number(value, digits) {
    return typeof value === 'number' && Number.isFinite(value) ? value.toFixed(digits) : '—';
  }

  function date(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return 'unknown';
    const d = new Date(`${value}T00:00:00Z`);
    return Number.isNaN(d.getTime()) ? 'unknown'
      : d.toLocaleDateString(undefined, {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
  }

  async function loadDegreeCard(force = false) {
    if (degree && !force) return;
    const mine = ++degreeRequest;
    if (!degree) degree = {state: 'loading'};
    renderDegree();
    try {
      const data = await loadDegree(api);
      if (disposed || mine !== degreeRequest) return;
      degree = {state: 'ready', data};
    } catch {
      if (disposed || mine !== degreeRequest) return;
      if (degree?.state !== 'ready') degree = {state: 'error'};
    }
    renderDegree();
  }

  function renderNext(s) {
    const outline = s.course.outline;
    const next = nextSection(outline);
    const stats = outlineStats(outline);
    const note = plainNote(s.course.detail?.progress?.next_action ?? s.course.detail?.progress?.exact_next_action, outline);
    if (!next) {
      replace(nextCard, h('p', {class: 'lh-kicker', text: 'Your next step'}), h('h2', {id: ids.next, class: 'lh-display', text: 'This course has no sections yet'}),
        h('p', {text: 'Sections appear here as soon as the course guide is published.'}));
      return;
    }
    const finished = stats.total > 0 && stats.done === stats.total;
    replace(nextCard,
      h('p', {class: 'lh-kicker', text: 'Your next step'}),
      h('h2', {id: ids.next, class: 'lh-display', text: finished ? 'You have finished every section' : next.section.title}),
      h('p', {text: finished ? 'Practice now and then to keep it fresh.' : `Unit ${outline.units.indexOf(next.unit) + 1} · ${next.unit.title}`}),
      note ? h('p', {class: 'lh-small', dataset: {part: 'note'}}, h('strong', {text: 'Note from your last session: '}), note) : null,
      h('div', {class: 'lh-row'},
        button(finished ? 'Review the first section' : 'Continue', {icon: 'arrow', primary: true, onClick: () => go(next.unit, next.section, 'study')}),
        button('Practice this section', {icon: 'target', onClick: () => go(next.unit, next.section, 'practice')}),
        button('Ask the tutor', {icon: 'chat', onClick: () => go(next.unit, next.section, 'tutor')})));
  }

  function renderProgress(s) {
    const stats = outlineStats(s.course.outline);
    const week = formatMinutes(s.course.detail?.study?.this_week_minutes ?? s.course.detail?.study?.week_minutes);
    replace(progressCard,
      h('h2', {id: ids.progress, text: 'Course progress'}),
      h('p', {dataset: {part: 'progress-line'}, text: stats.total ? `${stats.done} of ${stats.total} sections done · ${stats.pct}%` : 'No sections yet'}),
      bar(stats.pct, {label: 'Course progress', size: 'lg'}),
      h('div', {class: 'lh-stats', style: {'margin-top': '16px'}},
        h('div', {class: 'lh-stat'}, h('div', {class: 'lh-kicker', text: 'Sections done'}), h('div', {class: 'lh-stat-num', text: `${stats.done} of ${stats.total}`})),
        h('div', {class: 'lh-stat'}, h('div', {class: 'lh-kicker', text: 'This week'}), h('div', {class: 'lh-stat-num', text: week || '—'})),
        h('div', {class: 'lh-stat'}, h('div', {class: 'lh-kicker', text: 'Units'}), h('div', {class: 'lh-stat-num', text: String(stats.units.length)}))),
      h('h3', {style: {'margin-top': '18px'}, text: 'By unit'}),
      h('ul', {class: 'lh-units'}, s.course.outline.units.map((unit, i) => {
        const u = stats.units[i];
        const label = u.pct === 100 ? 'Done' : (u.done ? `${u.pct}%` : 'Not started');
        const target = firstOpenSection(unit);
        return h('li', null, h('button', {type: 'button', class: 'lh-unit-row', attrs: {title: `Open ${unit.title} in Study`},
          onClick: () => target && go(unit, target, 'study')},
        h('span', {text: unit.title}), h('span', {class: 'lh-small', text: label}), bar(u.pct, {decorative: true})));
      })));
  }

  function renderWeak(s) {
    const entry = weak.get(s.course.id);
    if (!entry || entry.state === 'loading') { replace(weakBody, h('p', {class: 'lh-small', text: 'Checking your recent practice…'})); weakBody.dataset.state = 'loading'; return; }
    weakBody.dataset.state = entry.state;
    if (entry.state === 'unavailable') {
      replace(weakBody, h('p', {text: 'Weak spots appear here after a few practice rounds.'}),
        h('p', {class: 'lh-small', text: 'Each quiz and flashcard you answer helps Learning Hub see what needs another look.'}));
      return;
    }
    const {weak: items, insufficient} = entry.data;
    if (!items.length) {
      replace(weakBody, h('p', {text: insufficient ? 'Practice a few more questions first.' : 'Nothing needs another look right now.'}),
        insufficient ? h('p', {class: 'lh-small', text: 'A topic shows up here after at least two scored tries.'}) : null);
      return;
    }
    replace(weakBody,
      h('ul', {class: 'lh-weak'}, items.slice(0, 3).map(w => h('li', null,
        h('div', null, h('strong', {text: (!w.named && w.topicId && sectionTitle(s.course.outline, w.topicId)) || w.title})),
        w.why ? h('div', {class: 'lh-why', text: w.why}) : null))),
      button('Practice my weak spots', {icon: 'target', primary: true, onClick: () => navigate({view: 'practice'})}));
  }

  const weakSeq = new Map(); // course id -> newest load, so an older answer never wins
  async function loadWeak(courseId, refresh = false) {
    if (weak.has(courseId) && !refresh) return;
    if (!weak.has(courseId)) weak.set(courseId, {state: 'loading'});
    const mine = (weakSeq.get(courseId) || 0) + 1;
    weakSeq.set(courseId, mine);
    let next;
    try { next = {state: 'ready', data: normalizeWeakAreas(weakRows(await api.weakAreas(courseId), courseId))}; } catch { next = {state: 'unavailable'}; }
    if (disposed || weakSeq.get(courseId) !== mine) return;
    if (next.state === 'unavailable' && weak.get(courseId)?.state === 'ready') return; // a failed refresh keeps what is shown
    weak.set(courseId, next);
    const s = store.get();
    if (s.course.id === courseId && s.course.state === 'ready') renderWeak(s);
  }

  function renderPlan(s) {
    const plan = plans.get(s.course.id);
    const shown = plan && plan !== 'unavailable' && plan.status !== 'not-available';
    planCard.dataset.state = plan === 'unavailable' ? 'unavailable' : (plan ? plan.status : 'loading');
    planCard.hidden = !shown;
    if (!shown) return;
    replace(planCard, todayCard(plan, {headId: planHead, win: el.ownerDocument.defaultView || window,
      onSetDate: () => navigate({view: 'progress'}), onSeePlan: () => navigate({view: 'progress'}),
      onOpenUnit: u => u.first && navigate({unit: u.unitId, section: u.first.id, view: 'study'})}));
  }

  async function loadPlan(courseId, refresh = false) {
    if (plans.has(courseId) && !refresh) return;
    const mine = (planSeq.get(courseId) || 0) + 1;
    planSeq.set(courseId, mine);
    let next;
    try { next = normalizePlan(await api.get(api.paths.examPlan(courseId))) || 'unavailable'; } catch { next = 'unavailable'; }
    if (disposed || planSeq.get(courseId) !== mine) return;
    if (next === 'unavailable' && plans.get(courseId) && plans.get(courseId) !== 'unavailable') return; // a failed refresh keeps what is shown
    plans.set(courseId, next);
    const s = store.get();
    if (s.course.id === courseId && s.course.state === 'ready') renderPlan(s);
  }

  function render(s) {
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    renderDegree(); renderNext(s); renderProgress(s); renderWeak(s); renderPlan(s);
    loadWeak(s.course.id);
    loadPlan(s.course.id);
    loadDegreeCard();
  }
  const unsubscribe = store.subscribe((s, prev) => {
    if (s.course !== prev.course || s.route.course !== prev.route.course) render(s);
    // Home stays mounted while hidden, so re-read weak spots each time it is shown again (a quiz may have changed them).
    else if (s.route.view === 'home' && prev.route.view !== 'home' && s.course.state === 'ready' && s.course.id === s.route.course) {
      loadWeak(s.course.id, true); loadPlan(s.course.id, true); loadDegreeCard(true);
    }
  });
  renderDegree();
  render(store.get());
  return () => { disposed = true; unsubscribe(); };
}
