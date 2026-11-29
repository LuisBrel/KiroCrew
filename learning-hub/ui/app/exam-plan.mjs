/** The exam-date planner on screen (R17 K13 G8): Home's "Today's plan" card and Progress's
 * "Exam date and plan" card, over GET/POST /practice/plan/<course> (backend/plan.py).
 * Only titles, dates and plain sentences reach the page; unit and section ids stay in callbacks. */
import {h, button, uid} from './dom.mjs';
import {formatMinutes} from './store.mjs';
import {ensureC2Styles} from './quiz.mjs';

const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
const STATES = new Set(['ready', 'no-exam-date', 'exam-passed', 'not-available']);
const TABLE_DAYS = 14;   // rows shown before "Show all days"

const num = v => (typeof v === 'number' && Number.isFinite(v) ? v : 0);
const text = v => (typeof v === 'string' ? v : '');
const isDay = v => typeof v === 'string' && ISO_DAY.test(v);

/** The server record, tolerantly: unknown or malformed parts become empty values. */
export function normalizePlan(raw) {
  if (!raw || typeof raw !== 'object' || !STATES.has(raw.status)) return null;
  const unit = u => ({unitId: text(u?.unit_id), number: text(u?.number), title: text(u?.title), minutes: num(u?.minutes),
    sectionsLeft: num(u?.sections_left),
    first: u?.first_section && typeof u.first_section === 'object' ? {id: text(u.first_section.id), title: text(u.first_section.title)} : null});
  const days = (Array.isArray(raw.days) ? raw.days : []).filter(d => d && isDay(d.date)).map(d => ({
    date: d.date, offset: num(d.offset), units: (Array.isArray(d.new_units) ? d.new_units : []).map(unit),
    reviews: num(d.reviews), overdue: num(d.overdue), minutes: num(d.minutes),
    reviewOnly: d.review_only === true, examDay: d.exam_day === true, over: d.over === true}));
  return {status: raw.status, detail: text(raw.detail), examDate: isDay(raw.exam_date) ? raw.exam_date : null, today: isDay(raw.today) ? raw.today : null,
    daysLeft: num(raw.days_left), units: {total: num(raw.units?.total), left: num(raw.units?.left)},
    spacing: num(raw.spacing_days) || null, crowded: raw.crowded === true,
    budget: {minutes: num(raw.budget?.minutes), source: text(raw.budget?.source)},
    sectionMinutes: {minutes: num(raw.section_minutes?.minutes), source: text(raw.section_minutes?.source)},
    overdue: num(raw.overdue?.cards), days,
    overload: raw.overload && typeof raw.overload === 'object'
      ? {count: num(raw.overload.count), worst: isDay(raw.overload.worst?.date) ? {date: raw.overload.worst.date, minutes: num(raw.overload.worst.minutes)} : null}
      : null,
    focus: (Array.isArray(raw.focus) ? raw.focus : []).map(f => text(f?.title)).filter(Boolean),
    assumptions: (Array.isArray(raw.assumptions) ? raw.assumptions : []).filter(a => typeof a === 'string'),
    notes: (Array.isArray(raw.notes) ? raw.notes : []).filter(a => typeof a === 'string')};
}

/** "Fri 16 Oct" for a YYYY-MM-DD local date. */
export function dayLabel(iso, win = globalThis) {
  const m = ISO_DAY.exec(iso || '');
  if (!m) return '';
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  try { return new win.Intl.DateTimeFormat(undefined, {weekday: 'short', day: 'numeric', month: 'short'}).format(d); }
  catch { return iso; }
}

/** Today's local date as YYYY-MM-DD (the date input's own format). */
export function localToday(win = globalThis) {
  const d = new win.Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export const unitName = u => (u.number && new RegExp('^unit\\s+' + String(u.number).replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?:\\b|\\s*[·:.-])', 'i').test((u.title || '').trim())
  ? u.title : u.number ? `Unit ${u.number} · ${u.title || 'Untitled unit'}` : (u.title || 'A unit'));
const cards = n => `${n} ${n === 1 ? 'card' : 'cards'}`;
const daysWord = n => `${n} ${n === 1 ? 'day' : 'days'}`;

function warnPill(label) { return h('span', {class: 'lh-badge lh-pill lh-tone-warning', text: label}); }

/** The overload warning, or null when every day fits the budget. */
export function overloadNote(plan, win) {
  if (!plan?.overload || !plan.overload.count) return null;
  const worst = plan.overload.worst;
  const budget = formatMinutes(plan.budget.minutes);
  return h('div', {class: 'lh-panel-box', attrs: {role: 'note'}, dataset: {part: 'plan-overload'}},
    h('div', {class: 'lh-row'}, warnPill(`Too much on ${daysWord(plan.overload.count)}`)),
    h('p', {style: {margin: '8px 0 0'}, text: worst
      ? `The heaviest day is ${dayLabel(worst.date, win)}: ${formatMinutes(worst.minutes)} against your ${budget} a day.`
      : `Some days need more than your ${budget} a day.`}),
    plan.crowded ? h('p', {class: 'lh-small', style: {margin: '6px 0 0'}, text: 'There are more units left than days to learn them, so some days hold more than one.'}) : null,
    h('p', {class: 'lh-small', style: {margin: '6px 0 0'}, text: plan.budget.source === 'weekly-target'
      ? 'Move the exam date, raise your weekly target, or start a unit early.'
      : 'Move the exam date, set a weekly target on Progress, or start a unit early.'}));
}

function reviewLine(day) {
  if (!day.reviews) return 'No reviews due.';
  return day.overdue ? `${cards(day.reviews)} to review, ${day.overdue} of them overdue.` : `${cards(day.reviews)} to review.`;
}

function nextLearnDay(plan) { return plan.days.find(d => d.offset > 0 && d.units.length) || null; }

/** Home: what today holds. Returns the card's children (the caller owns the section). */
export function todayCard(plan, {headId, win, onSetDate, onOpenUnit, onSeePlan}) {
  ensureC2Styles(win?.document?.documentElement);   // Home can mount before any view that adds the sheet
  const head = h('h2', {id: headId, text: "Today's plan"});
  if (!plan || plan.status === 'no-exam-date') {
    return [head, h('p', {text: 'Set your exam date and Learning Hub spreads the units you have left over the days before it, with your reviews.'}),
      h('div', {class: 'lh-row'}, button('Set my exam date', {icon: 'target', onClick: onSetDate}))];
  }
  if (plan.status === 'exam-passed') {
    return [head, h('p', {text: `Your exam date, ${dayLabel(plan.examDate, win)}, has passed.`}),
      h('div', {class: 'lh-row'}, button('Set the next exam date', {icon: 'target', onClick: onSetDate}))];
  }
  const today = plan.days[0];
  if (!today) return [head];
  const examWords = plan.daysLeft === 0 ? `Your exam is today` : `${daysWord(plan.daysLeft)} to your exam on ${dayLabel(plan.examDate, win)}`;
  const lines = [];
  if (today.units.length) {
    for (const u of today.units) {
      lines.push(h('li', {dataset: {part: 'plan-new-unit'}},
        h('div', null, h('span', {class: 'lh-kicker', text: 'New today'})),
        h('strong', {text: unitName(u)}),
        h('div', {class: 'lh-small', text: `${u.sectionsLeft} ${u.sectionsLeft === 1 ? 'section' : 'sections'} · about ${formatMinutes(u.minutes)}`}),
        u.first ? h('div', {class: 'lh-row', style: {'margin-top': '6px'}},
          button(`Start ${u.first.title || 'the unit'}`, {icon: 'arrow', primary: true, onClick: () => onOpenUnit(u)})) : null));
    }
  } else {
    const next = nextLearnDay(plan);
    lines.push(h('li', {dataset: {part: 'plan-no-unit'}}, h('strong', {text: today.reviewOnly ? 'Review only today' : 'No new unit today'}),
      h('div', {class: 'lh-small', text: today.reviewOnly
        ? (plan.focus.length ? `Your exam is close. Review first: ${plan.focus.join(', ')}.` : 'Your exam is close: go over what you have learned.')
        : (next ? `Next: ${unitName(next.units[0])} on ${dayLabel(next.date, win)}.` : 'Every unit is covered. Keep your reviews going.')})));
  }
  lines.push(h('li', {dataset: {part: 'plan-reviews'}}, h('strong', {text: reviewLine(today)}),
    today.overdue ? h('div', null, warnPill(`${today.overdue} overdue`)) : null));
  return [head,
    h('p', {class: 'lh-small', dataset: {part: 'plan-summary'},
      text: `${examWords} · ${plan.units.left} of ${plan.units.total} ${plan.units.total === 1 ? 'unit' : 'units'} left`}),
    h('ul', {class: 'lh-plain-list', dataset: {part: 'plan-today'}}, lines),
    h('p', {class: 'lh-small', dataset: {part: 'plan-minutes'}},
      `About ${formatMinutes(today.minutes)} today, of your ${formatMinutes(plan.budget.minutes)} a day. `,
      today.over ? warnPill('Over your daily time') : null),
    overloadNote(plan, win),
    h('div', {class: 'lh-row', style: {'margin-top': '10px'}}, button('See the whole plan', {icon: 'cap', onClick: onSeePlan}))];
}

function dayRow(day, win) {
  const what = day.units.length ? day.units.map(unitName).join(', ')
    : (day.examDay ? 'Exam day: review only' : (day.reviewOnly ? 'Review only' : '—'));
  return h('tr', {dataset: {day: String(day.offset), over: day.over ? 'true' : null}},
    h('th', {attrs: {scope: 'row'}, text: day.offset === 0 ? `Today, ${dayLabel(day.date, win)}` : dayLabel(day.date, win)}),
    h('td', {text: what}),
    h('td', {class: 'lh-num', text: day.overdue ? `${day.reviews} (${day.overdue} overdue)` : String(day.reviews)}),
    h('td', null, h('span', {class: 'lh-num', text: formatMinutes(day.minutes) || '0 min'}), day.over ? [' ', warnPill('Over')] : null));
}

function planTable(plan, win) {
  const head = h('thead', null, h('tr', null, ['Day', 'New unit', 'Reviews', 'Time'].map(t => h('th', {attrs: {scope: 'col'}, text: t}))));
  const table = rows => h('table', {class: 'lh-table', dataset: {part: 'plan-table'}}, head.cloneNode(true), h('tbody', null, rows.map(d => dayRow(d, win))));
  const first = plan.days.slice(0, TABLE_DAYS), rest = plan.days.slice(TABLE_DAYS);
  return [table(first), rest.length ? h('details', {class: 'lh-hint'}, h('summary', {text: `Show the other ${daysWord(rest.length)}`}), table(rest)) : null];
}

function howLines(plan) {
  const budget = plan.budget.source === 'weekly-target'
    ? `Daily time: ${formatMinutes(plan.budget.minutes)}, your weekly target divided by 7.`
    : `Daily time: ${formatMinutes(plan.budget.minutes)}, a default until you set a weekly target.`;
  const section = plan.sectionMinutes.source === 'plan'
    ? `Each section: ${formatMinutes(plan.sectionMinutes.minutes)}, your plan per topic.`
    : `Each section: ${formatMinutes(plan.sectionMinutes.minutes)}, a default until you set a plan per topic.`;
  return [budget, section, ...plan.assumptions, ...plan.notes];
}

/** Progress: set or clear the exam date and see the plan day by day. *form* is the caller's
 * {draft, busy, error}; typing a date updates the Save button and the message in place, so the
 * date field keeps its focus and half-typed parts. */
export function examCard(plan, form, {headId, inputId = uid('lh-exam-date'), win, onSave, onClear}) {
  const errId = `${inputId}-err`;
  const min = plan?.today || localToday(win);
  const save = button(form.busy ? 'Saving…' : 'Save exam date', {primary: true, onClick: onSave});
  const message = h('p', {class: 'lh-error-text', id: errId, attrs: {role: 'alert'}, dataset: {part: 'exam-date-error'}});
  const input = h('input', {class: 'lh-input', id: inputId, type: 'date', value: form.draft ?? (plan?.examDate || ''),
    style: {'max-width': '200px'}, attrs: {min}});
  function sync() {
    const value = input.value;
    const early = Boolean(value) && value < min;
    const error = form.error || (early ? 'Choose today or a later day.' : '');
    message.textContent = error;
    message.hidden = !error;
    input.setAttribute('aria-invalid', error ? 'true' : 'false');
    if (error) input.setAttribute('aria-describedby', errId); else input.removeAttribute('aria-describedby');
    save.disabled = form.busy || !value || early || value === plan?.examDate;
  }
  const changed = () => { form.draft = input.value; form.error = ''; sync(); };
  input.addEventListener('input', changed);
  input.addEventListener('change', changed);
  sync();
  const kids = [h('h2', {id: headId, text: 'Exam date and plan'}),
    h('p', {class: 'lh-small', text: 'Learning Hub spreads the units you have left over the days before your exam, keeps the last two days for review, and adds the reviews your flashcards and quizzes come due for.'}),
    h('label', {class: 'lh-label', attrs: {for: inputId}, text: 'Exam date'}),
    h('div', {class: 'lh-row'}, input, save, plan?.examDate ? button('Clear the date', {onClick: onClear}) : null),
    message];
  if (!plan) return kids;
  if (plan.status === 'exam-passed') kids.push(h('p', {text: `Your exam date, ${dayLabel(plan.examDate, win)}, has passed. Set the next one.`}));
  if (plan.status === 'not-available') kids.push(h('p', {class: 'lh-small', text: plan.detail || 'This course has no study guide yet, so there is nothing to plan.'}));
  if (plan.status !== 'ready') return kids;
  const learnWords = plan.units.left
    ? (plan.spacing ? `one unit every ${plan.spacing === 1 ? 'day' : daysWord(plan.spacing)}` : (plan.crowded ? 'more than one unit on some days' : 'one unit today'))
    : 'every unit is covered';
  kids.push(h('p', {dataset: {part: 'plan-line'}, text: `${plan.daysLeft === 0 ? 'Your exam is today' : `${daysWord(plan.daysLeft)} to go`} · ${plan.units.left} of ${plan.units.total} units left · ${learnWords}.`}),
    plan.overdue ? h('p', {dataset: {part: 'plan-overdue'}}, warnPill(`${plan.overdue} overdue`), ` ${plan.overdue === 1 ? '1 card was' : `${plan.overdue} cards were`} due before today. They are in today's reviews.`) : null,
    overloadNote(plan, win), planTable(plan, win),
    h('details', {class: 'lh-hint'}, h('summary', {text: 'How the plan is made'}), h('ul', {class: 'lh-small'}, howLines(plan).map(t => h('li', {text: t})))));
  return kids;
}
