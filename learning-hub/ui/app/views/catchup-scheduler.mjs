import {friendlyError} from '../api.mjs';
import {button, h, replace} from '../dom.mjs';

const MODULES = [
  {code: 'DLBDSMFC', course: 'math-analysis', title: 'Mathematics: Analysis', bootstrap: 'dlbdsmfc_date'},
  {code: 'DLBDSSPDS-01', course: 'statistics', title: 'Probability and Descriptive Statistics', bootstrap: 'dlbdsspds_date'},
];

function quotaList(items, text) {
  return items.length ? h('ul', null, items.map(item => h('li', {text: text(item)}))) : '—';
}

function scheduleTable(plan, title) {
  return h('div', {class: 'lh-table-wrap', attrs: {tabindex: '0', 'aria-label': `Weekly schedule for ${title}`}},
    h('table', {class: 'lh-exam-table'},
      h('thead', null, h('tr', null, ['Week', 'Hours', 'Study units', 'Syntea PZ quota', 'Timed mocks'].map(text =>
        h('th', {text, attrs: {scope: 'col'}})))),
      h('tbody', null, plan.weeks.map(week => h('tr', null,
        h('th', {attrs: {scope: 'row'}}, h('strong', {text: `Week ${week.week} · ${week.title}`}),
          h('div', {class: 'lh-small', text: `${week.start_date} – ${week.end_date}`})),
        h('td', {text: week.hours_budget}),
        h('td', null, quotaList(week.units, unit => `${unit.title} · ${unit.section_ids.length} sections`)),
        h('td', null, quotaList(week.syntea_pz_quotas, unit =>
          `${unit.title} · ${unit.current_pct == null ? 'No recorded average' : unit.current_pct + '% so far'} · target ${unit.target_pct}% · ${unit.additional_questions} more answers to reach the ${unit.min_questions}-question minimum`)),
        h('td', {text: week.mock_exam_quota}))))));
}

export function mount(el, {api}) {
  let disposed = false, busy = true;
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const budget = h('input', {class: 'lh-input', type: 'number', min: 0.25, step: 'any', value: 6, required: true});
  const today = new Date();
  today.setDate(today.getDate() + 1);
  const earliest = [today.getFullYear(), today.getMonth() + 1, today.getDate()].map(n => String(n).padStart(2, '0')).join('-');

  const courses = MODULES.map(module => {
    const date = h('input', {class: 'lh-input', type: 'date', min: earliest, required: true,
      attrs: {'aria-label': `Target exam date for ${module.title}`}});
    const schedule = h('div', {class: 'lh-stack'});
    const plans = h('select', {class: 'lh-select', attrs: {'aria-label': `Saved plans for ${module.title}`}});
    const state = {module, date, schedule, plans, rows: []};
    plans.addEventListener('change', () => showPlan(state, plans.value));
    const generate = button('Generate', {primary: true, onClick: () => {
      if (!date.reportValidity() || !budget.reportValidity()) return;
      run(async () => {
        const saved = await api.post(api.paths.studyPlans(), {course_id: module.course, module_code: module.code,
          target_exam_date: date.value, weekly_hours_budget: budget.valueAsNumber});
        saveRows(state, [saved]);
        status.textContent = `Saved a catch-up plan for ${module.code}.`;
      }, 'The plan could not be generated. Choose an upcoming exam date and a positive weekly budget.');
    }});
    const rebalance = button('Rebalance', {onClick: () => {
      const id = plans.value;
      if (!id) return;
      run(async () => {
        const saved = await api.post(api.paths.studyPlanRebalance(id), {});
        saveRows(state, [saved]);
        status.textContent = `Updated ${module.code} from the latest study and PZ evidence.`;
      }, 'The plan could not be rebalanced. Check that its exam date is still upcoming.');
    }});
    state.controls = {generate, rebalance};
    state.element = h('section', {class: 'lh-card lh-stack', dataset: {module: module.code}},
      h('h3', {text: module.title}),
      h('p', {class: 'lh-small', text: module.code}),
      h('label', null, 'Target exam date', date),
      h('div', {class: 'lh-row', style: {'flex-wrap': 'wrap'}}, generate, rebalance),
      h('label', null, 'Saved catch-up plans', plans), schedule);
    return state;
  });

  const bootstrap = button('Bootstrap bottlenecks', {onClick: () => {
    const chosen = courses.filter(course => course.date.value);
    if (!chosen.length) {
      status.textContent = 'Choose at least one target exam date.';
      courses[0].date.focus();
      return;
    }
    if (!chosen.every(course => course.date.reportValidity())) return;
    run(async () => {
      const targets = Object.fromEntries(chosen.map(({module, date}) => [module.bootstrap, date.value]));
      const result = await api.post(api.paths.studyPlansBootstrap(), targets);
      for (const course of chosen) saveRows(course, result.plans.filter(row => row.course_id === course.module.course));
      status.textContent = 'Bottleneck plans are ready.';
    }, 'Bottleneck plans could not be prepared. Check the target exam dates.');
  }});

  function setBusy(value) {
    busy = value;
    bootstrap.disabled = value;
    budget.disabled = value;
    for (const course of courses) {
      course.date.disabled = value;
      course.plans.disabled = value || !course.rows.length;
      course.controls.generate.disabled = value;
      course.controls.rebalance.disabled = value || !course.plans.value;
    }
  }

  async function run(action, fallback) {
    if (busy || disposed) return;
    setBusy(true);
    status.textContent = 'Updating study plans…';
    try { await action(); }
    catch (err) { if (!disposed) status.textContent = friendlyError(err, fallback); }
    finally { if (!disposed) setBusy(false); }
  }

  function showPlan(course, id) {
    const row = course.rows.find(item => item.id === id);
    if (!row) {
      replace(course.schedule, h('p', {class: 'lh-small', text: 'No saved catch-up plan.'}));
      return;
    }
    const {plan} = row;
    course.date.value = plan.target_exam_date;
    replace(course.schedule,
      h('p', {class: 'lh-small', text: `${plan.weekly_hours_budget} hours per week · Exam target ${plan.target_exam_date} · 80% PZ target per unit`}),
      scheduleTable(plan, course.module.title));
  }

  function saveRows(course, rows) {
    if (disposed) return;
    const relevant = rows.filter(row => row.plan?.kind === 'catchup' && row.plan.module_code === course.module.code);
    const ids = new Set(relevant.map(row => row.id));
    course.rows = [...relevant, ...course.rows.filter(row => !ids.has(row.id))];
    replace(course.plans, course.rows.length ? course.rows.map(row => h('option', {value: row.id,
      text: `${row.plan.target_exam_date} · ${row.plan.weekly_hours_budget} h/week`})) : h('option', {value: '', text: 'No plans yet'}));
    showPlan(course, course.plans.value);
  }

  const retry = button('Reload saved plans', {onClick: load});
  async function load() {
    if (busy) return;
    setBusy(true);
    retry.hidden = true;
    status.textContent = 'Loading saved catch-up plans…';
    const results = await Promise.allSettled(courses.map(({module}) => api.get(api.paths.studyPlans({courseId: module.course}))));
    if (disposed) return;
    results.forEach((result, index) => saveRows(courses[index], result.status === 'fulfilled' ? result.value.plans : []));
    retry.hidden = results.every(result => result.status === 'fulfilled');
    status.textContent = retry.hidden ? '' : 'Some saved catch-up plans could not load.';
    setBusy(false);
  }

  replace(el, h('div', {class: 'lh-stack', dataset: {part: 'catchup-scheduler'}},
    h('section', {class: 'lh-card lh-stack'},
      h('label', null, 'Weekly hours for generated plans', budget),
      h('p', {class: 'lh-small', text: 'Bootstrap creates or reopens a plan at 6 hours per week for each selected exam date.'}),
      h('div', {class: 'lh-row', style: {'flex-wrap': 'wrap'}}, bootstrap, retry), status),
    courses.map(course => course.element)));
  busy = false;
  load();
  return () => { disposed = true; };
}
