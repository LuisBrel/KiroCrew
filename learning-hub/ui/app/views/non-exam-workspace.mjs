import {friendlyError} from '../api.mjs';
import {PENDING_TUTOR_MODE, TUTOR_MODE_ITEMS} from '../chat.mjs';
import {button, h, replace} from '../dom.mjs';
import {mountGuidelinesBanner} from './guidelines-banner.mjs';
import {mountOralDefenseTimer} from './oral-defense-timer.mjs';

function renderValue(value) {
  if (value == null) return 'Unspecified';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  if (Array.isArray(value)) return h('ul', null, value.map(item => h('li', null, renderValue(item))));
  if (typeof value === 'object') return h('dl', null, Object.entries(value).map(([key, item]) => [
    h('dt', null, h('strong', {text: key.replaceAll('_', ' ')})), h('dd', null, renderValue(item)),
  ]));
  return String(value);
}

function renderGuideline(guideline) {
  if (!guideline?.rules) return h('p', {class: 'lh-small', text: 'Reviewed rules are unavailable for this revision. Check the current requirements in myCampus.'});
  const {rubric, ...rules} = guideline.rules;
  return h('details', null, h('summary', {text: guideline.title || 'Assessment guidelines'}), renderValue(rules));
}

function mountProject(el, {api, module, workspace, openTutor}) {
  const code = module.code;
  const mode = TUTOR_MODE_ITEMS.find(item => item.assessmentSlugs?.includes(module.guideline_slug));
  const tutorButton = mode && button(`Open Tutor in ${mode.label} mode`, {icon: mode.icon, onClick: () => openTutor(mode.id)});
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const tracker = h('div', {class: 'lh-two'});
  const guideline = h('div');
  const title = h('input', {class: 'lh-input', maxLength: 240, value: workspace.working_title || ''});
  const draft = h('textarea', {class: 'lh-input', rows: 8, maxLength: 30000});
  const findings = h('div', {attrs: {'aria-live': 'polite'}});
  const scores = Object.entries(workspace.rubric_weights).map(([criterion, weight]) => ({
    criterion, weight, field: h('input', {class: 'lh-input', type: 'number', min: 0, max: 100, step: 'any', required: true}),
  }));
  const evaluator = h('select', {class: 'lh-select', attrs: {'aria-label': 'Score source'}},
    h('option', {value: 'self', text: 'Self assessment'}),
    h('option', {value: 'tutor', text: 'Tutor feedback'}));
  const feedback = h('textarea', {class: 'lh-input', rows: 3, maxLength: 4000});
  const rubricResult = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const stats = h('p', {class: 'lh-small'});
  const controls = [];
  let busy = false, disposed = false;

  async function run(action, fallback, control) {
    if (busy) return;
    busy = true;
    status.textContent = '';
    for (const field of controls) field.disabled = true;
    try { await action(); }
    catch (err) { if (!disposed) status.textContent = friendlyError(err, fallback); }
    finally {
      busy = false;
      if (!disposed) {
        for (const field of controls) field.disabled = false;
        if (control?.isConnected) control.focus();
      }
    }
  }

  function syncStats() {
    const counts = workspace.stats;
    stats.textContent = `${counts.completed_milestones}/${counts.milestone_count} milestones · ${counts.completed_checklist_items}/${counts.checklist_count} checklist items · ${counts.rubric_evaluations} rubric reviews`
      + (module.oral_timer_enabled ? ` · ${counts.oral_rehearsal_sessions} rehearsals` : '');
  }

  function trackRow(row, path, body, readCompletion) {
    const check = h('input', {type: 'checkbox', checked: Boolean(row.completed), onChange: () => {
      check.checked = Boolean(readCompletion(workspace));
      run(async () => {
        workspace = await api.post(path, body);
        syncStats();
        for (const field of tracker.querySelectorAll('input')) field.checked = Boolean(field.readCompletion(workspace));
      }, 'The item could not be changed. Complete portfolio phases in order and reopen them in reverse order.', check);
    }});
    check.readCompletion = readCompletion;
    controls.push(check);
    return h('label', {class: 'lh-row', style: {'align-items': 'baseline'}}, check, h('span', {text: row.title}));
  }

  function milestoneRow(row) {
    return trackRow(row, api.paths.nonExamMilestoneToggle(code, row.milestone_id), row.step_id ? {step_id: row.step_id} : {},
      data => data.milestones.find(item => item.milestone_id === row.milestone_id && item.step_id === row.step_id)?.completed);
  }

  const checklist = workspace.checklist_items.map(row => trackRow(row, api.paths.nonExamChecklistToggle(code, row.item_id), {},
    data => data.checklist_items.find(item => item.item_id === row.item_id)?.completed));
  const milestones = workspace.milestones.filter(row => !row.step_id).map(parent => h('div', null,
    milestoneRow(parent),
    h('ul', null, workspace.milestones.filter(row => row.milestone_id === parent.milestone_id && row.step_id)
      .map(row => h('li', null, milestoneRow(row))))));
  replace(tracker,
    h('section', {class: 'lh-card lh-stack'}, h('h3', {text: 'Deliverable checklist'}), checklist),
    h('section', {class: 'lh-card lh-stack'}, h('h3', {text: 'Milestones and steps'}), milestones));

  const saveTitle = button('Save title', {onClick: event => run(async () => {
    workspace = await api.post(api.paths.nonExamWorkspace(code), {working_title: title.value.trim()});
    status.textContent = 'Project title saved.';
  }, 'The project title could not be saved.', event.currentTarget)});
  const checkDraft = button('Check draft', {primary: true, onClick: event => {
    if (!draft.value.trim()) { status.textContent = 'Paste a draft to check.'; draft.focus(); return; }
    run(async () => {
      const result = await api.post(api.paths.nonExamCheckDraft(code), {draft_text: draft.value});
      replace(findings,
        h('p', {class: 'lh-small', text: `${result.word_count} words · ${result.estimated_pages} estimated text pages`}),
        result.findings.length ? h('ul', null, result.findings.map(item => h('li', null,
          h('strong', {text: item.severity}), ` · ${item.message}`))) : h('p', {class: 'lh-small', text: 'No structural or citation issues detected.'}));
    }, 'The draft check could not run.', event.currentTarget);
  }});
  const saveRubric = h('button', {type: 'submit', class: 'lh-btn primary', text: 'Score and save'});
  const rubric = h('form', {class: 'lh-stack', onSubmit: event => {
    event.preventDefault();
    run(async () => {
      const result = await api.post(api.paths.nonExamRubric(code), {
        evaluator: evaluator.value,
        criterion_scores: Object.fromEntries(scores.map(({criterion, field}) => [criterion, field.valueAsNumber])),
        feedback_md: feedback.value.trim(),
      });
      workspace.stats.rubric_evaluations += 1;
      syncStats();
      rubricResult.textContent = `Saved ${result.weighted_score}% · ${result.passed ? 'Meets' : 'Below'} the ${result.pass_floor}% practice threshold.`;
    }, 'The rubric scores could not be saved. Check that every criterion has a score from 0 to 100.', saveRubric);
  }},
  h('label', null, 'Score source', evaluator),
  h('p', {class: 'lh-small', text: 'Enter your own scores or scores from tutor feedback. Each criterion is scored from 0 to 100.'}),
  h('div', {class: 'lh-two'}, scores.map(({criterion, weight, field}) => h('label', null, `${criterion} · ${weight}% weight`, field))),
  h('label', null, 'Feedback', feedback), h('div', {class: 'lh-row'}, saveRubric), rubricResult);
  controls.push(saveTitle, checkDraft, saveRubric);

  const timer = h('div');
  const disposeTimer = module.oral_timer_enabled ? mountOralDefenseTimer(timer, {api, moduleCode: code, onSave: () => {
    if (!disposed) {
      workspace.stats.oral_rehearsal_sessions += 1;
      syncStats();
    }
  }}) : null;
  replace(el, h('div', {class: 'lh-stack', dataset: {part: 'non-exam-project'}},
    h('section', {class: 'lh-card lh-stack'},
      h('h3', {text: module.title}),
      h('p', {class: 'lh-small', text: `${code} · ${module.assessment_type}`}), stats, guideline,
      h('label', null, 'Working title', title), h('div', {class: 'lh-row'}, saveTitle, tutorButton || null), status),
    tracker,
    h('section', {class: 'lh-card lh-stack'}, h('h3', {text: 'Structure and citation check'}),
      h('label', null, 'Draft text', draft), h('div', {class: 'lh-row'}, checkDraft), findings),
    h('section', {class: 'lh-card lh-stack'}, h('h3', {text: 'IU practice rubric'}), rubric),
    disposeTimer ? timer : null));
  syncStats();
  replace(guideline, renderGuideline(workspace.guideline));
  return {
    revise(revision) { if (revision.slug === module.guideline_slug) replace(guideline, renderGuideline(revision)); },
    dispose() { disposed = true; disposeTimer?.(); },
  };
}

export function mount(el, ctx) {
  const {api, store, navigate} = ctx;
  const picker = h('select', {class: 'lh-select', attrs: {'aria-label': 'Non-exam module'}});
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const bannerHost = h('div');
  const projectHost = h('div');
  let listed = [], project, selected = '', request = 0, disposed = false;
  const banner = mountGuidelinesBanner(bannerHost, {...ctx, onRevision: revision => project?.revise(revision)});
  replace(el, h('div', {class: 'lh-stack', dataset: {part: 'non-exam-workspace'}},
    h('label', null, 'Assessment module', picker), status, bannerHost, projectHost));

  async function selectModule() {
    const module = listed.find(row => row.code === picker.value);
    if (!module) return;
    const mine = ++request;
    selected = module.code;
    project?.dispose();
    project = null;
    projectHost.replaceChildren();
    banner.select(module.guideline_slug);
    status.textContent = 'Loading assessment workspace…';
    try {
      const workspace = await api.get(api.paths.nonExamWorkspace(selected));
      if (disposed || mine !== request) return;
      banner.select(module.guideline_slug, workspace.guideline);
      project = mountProject(projectHost, {api, module, workspace, openTutor: mode => {
        const course = module.learning_hub_course_id;
        const courses = store.get()?.courses?.list;
        const target = Array.isArray(courses) && courses.some(row => row.id === course) ? {course} : {};
        store.set({[PENDING_TUTOR_MODE]: mode, tutorIntent: null});
        navigate({...target, view: 'tutor'});
      }});
      status.textContent = '';
    } catch (err) {
      if (!disposed && mine === request) replace(status, friendlyError(err, 'The assessment workspace could not load.'),
        ' ', button('Try again', {onClick: selectModule}));
    }
  }

  async function load() {
    picker.disabled = true;
    status.textContent = 'Loading non-exam modules…';
    try {
      const result = await api.get(api.paths.nonExamModules());
      if (disposed) return;
      listed = result.modules || [];
      replace(picker, listed.map(module => h('option', {value: module.code, text: `${module.code} · ${module.title}`})));
      if (listed.length) {
        picker.disabled = false;
        await selectModule();
      } else status.textContent = 'No non-exam modules are available.';
    } catch (err) {
      if (!disposed) replace(status, friendlyError(err, 'Non-exam modules could not load.'), ' ', button('Try again', {onClick: load}));
    }
  }

  picker.addEventListener('change', selectModule);
  load();
  return () => { disposed = true; project?.dispose(); banner.dispose(); };
}
