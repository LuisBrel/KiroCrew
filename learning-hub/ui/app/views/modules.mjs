/** Modules: the complete handbook catalogue, kept separate from selected courses.
 *
 * The handbook lists required core modules and later catalog options. Catalog
 * membership is not proof that an option belongs to this learner's curriculum, and
 * modules listed in both semesters 5 and 6 are one credit-bearing module, never two.
 */
import {h, replace, button, uid} from '../dom.mjs';
import {friendlyError, isSafeId} from '../api.mjs';
import {assessmentLabel, displayMoment, finite, list, loadDegree, whole} from './degree.mjs';
import {mount as mountNonExamWorkspace} from './non-exam-workspace.mjs';
export {assessmentLabel, displayMoment};

const SEMESTERS = Object.freeze([1, 2, 3, 4, 5, 6]);
const STATUS_TONES = Object.freeze({
  passed: 'success',
  enrolled: 'warning',
  deferred: 'warning',
  pending: '',
  catalog: '',
  missing: '',
});
const STATUS_LABELS = Object.freeze({
  passed: 'Passed',
  enrolled: 'Enrolled / current',
  deferred: 'Deferred',
  pending: 'Pending',
  catalog: 'Catalogue option — not selected',
  missing: 'Not in recorded plan',
  unknown: 'Status unknown',
});

export const modulesPath = () => '/apps/learning-hub/api/study/degree';

export function shouldRefresh(view, previous) {
  return view === 'modules' && previous !== 'modules';
}

export function catalogReadiness(data) {
  const handbook = data?.handbook;
  const catalog = handbook?.catalog;
  const ready = handbook?.state === 'ready'
    && Array.isArray(catalog?.modules) && catalog.modules.length > 0
    && catalog?.semester_groups && typeof catalog.semester_groups === 'object';
  return {
    ready: Boolean(ready),
    detail: typeof handbook?.detail === 'string' && handbook.detail.trim()
      ? handbook.detail.trim()
      : 'The programme catalogue is not available in this copy. No modules or zero counts have been invented.',
  };
}

function courseTitleFor(row) {
  return typeof row?.title === 'string' && row.title.trim() ? row.title.trim() : 'Untitled module';
}

/** Every catalog group in semester order, with its module rows resolved. */
export function semesterCatalog(data) {
  const catalog = data?.handbook?.catalog;
  const groups = catalog?.semester_groups && typeof catalog.semester_groups === 'object'
    ? catalog.semester_groups : {};
  const byCode = new Map(list(catalog?.modules).map(row => [row.code, row]));
  return SEMESTERS.map(semester => {
    const codes = Array.isArray(groups[String(semester)]) ? groups[String(semester)] : [];
    return {
      semester,
      rows: codes.filter(code => typeof code === 'string')
        .map(code => byCode.get(code)).filter(Boolean),
    };
  });
}

/** Status comes only from the learner's recorded plan; unsupported later entries remain options. */
export function moduleStatus(data, module) {
  const rows = ['passed', 'enrolled', 'pending']
    .flatMap(kind => list(data?.modules?.[kind]).map(row => ({kind, row})));
  const match = rows.find(({row}) => row.code === module?.code);
  if (match) {
    const key = typeof match.row.status === 'string' && STATUS_LABELS[match.row.status]
      ? match.row.status : match.kind;
    const assessment = assessmentLabel(match.row);
    return {
      key,
      label: assessment || STATUS_LABELS[key],
      tone: assessment ? 'warning' : STATUS_TONES[key],
      row: match.row,
    };
  }
  const key = module?.scope === 'core' ? 'missing' : 'catalog';
  return {key, label: STATUS_LABELS[key], tone: STATUS_TONES[key], row: null};
}

export function prerequisiteText(module) {
  const groups = Array.isArray(module?.prerequisite_groups)
    ? module.prerequisite_groups.filter(group => Array.isArray(group) && group.length) : [];
  const parts = groups.map(group => group.join(' + '));
  if (parts.length) return parts.join(' or ');
  const admission = typeof module?.admission_requirements === 'string'
    ? module.admission_requirements.trim() : '';
  return admission && admission.toLowerCase() !== 'none' ? admission : 'None';
}

export function recognitionFor(data, code) {
  return list(data?.recognitions).find(row =>
    Array.isArray(row.satisfies) && row.satisfies.includes(code)) || null;
}

export function catalogueStats(data) {
  const groups = semesterCatalog(data);
  const unique = new Set(groups.flatMap(group => group.rows.map(row => row.code)));
  const placements = groups.reduce((total, group) => total + group.rows.length, 0);
  const shared = list(data?.handbook?.catalog?.modules)
    .filter(row => Array.isArray(row.semester_groups) && row.semester_groups.length > 1);
  return {
    unique: unique.size,
    placements,
    shared: shared.length,
    coreModules: finite(data?.plan_completeness?.fixed_core_modules),
    coreCredits: finite(data?.plan_completeness?.fixed_core_credits),
    laterCredits: finite(data?.later_credits?.credits),
  };
}

export function recordedModuleCounts(data) {
  const rows = ['passed', 'enrolled', 'pending']
    .flatMap(group => list(data?.modules?.[group]));
  const count = status => rows.filter(row => row.status === status).length;
  return {
    passed: count('passed'),
    enrolled: count('enrolled'),
    awaitingCorrection: rows.filter(row =>
      (row.assessment || {}).state === 'awaiting-correction').length,
    pending: count('pending'),
    deferred: count('deferred'),
    unknown: count('unknown'),
  };
}

function moduleCard(data, module, navigate, recognition) {
  const status = moduleStatus(data, module);
  const courseId = isSafeId(status.row?.learning_hub_course_id)
    ? status.row.learning_hub_course_id : '';
  const shared = Array.isArray(module.semester_groups) && module.semester_groups.length > 1;
  const groups = Array.isArray(module.semester_groups) ? module.semester_groups.join(' and ') : '';
  const assessment = typeof module.assessment_summary === 'string' && module.assessment_summary.trim()
    ? module.assessment_summary.trim() : 'Assessment not recorded in the handbook';
  const sourceCodes = Array.isArray(module.course_codes) ? module.course_codes.filter(Boolean) : [];
  const sourcePages = Array.isArray(module.source_pages) ? module.source_pages.filter(Number.isInteger) : [];
  const route = typeof status.row?.exam_type === 'string' && status.row.exam_type.trim()
    ? status.row.exam_type.trim() : '';
  const recordedAssessment = status.row?.assessment && typeof status.row.assessment === 'object'
    ? status.row.assessment : null;

  return h('li', {
    class: `lh-modules-card${status.tone ? ` lh-modules-${status.tone}` : ''}`,
    dataset: {module: module.code, status: status.key},
  },
  h('div', {class: 'lh-modules-card-head'},
    h('div', null,
      h('strong', {text: courseTitleFor(module)}),
      h('code', {class: 'lh-modules-code', text: module.code})),
    h('span', {class: `lh-badge${status.tone ? ` lh-tone-${status.tone}` : ''}`, text: status.label})),
  h('div', {class: 'lh-row lh-modules-meta'},
    h('span', {class: 'lh-badge', text: `${whole(module.credits)} CP`}),
    h('span', {class: 'lh-badge', text: `${whole(module.workload_hours)} workload h`}),
    shared ? h('span', {class: 'lh-badge lh-tone-warning', dataset: {part: 'shared-module'}, text: `Shared year option · semesters ${groups}`}) : null),
  h('dl', {class: 'lh-modules-facts'},
    h('dt', {text: 'Assessment'}),
    h('dd', {text: assessment}),
    h('dt', {text: 'Prerequisites'}),
    h('dd', {text: prerequisiteText(module)}),
    sourceCodes.length ? h('dt', {text: 'Course codes'}) : null,
    sourceCodes.length ? h('dd', null, h('code', {text: sourceCodes.join(', ')})) : null,
    route ? h('dt', {text: 'Recorded route'}) : null,
    route ? h('dd', {text: route}) : null,
    recordedAssessment ? h('dt', {text: 'Submission status'}) : null,
    recordedAssessment ? h('dd', {dataset: {part: 'assessment-state'}, text: status.label}) : null,
    recordedAssessment?.submitted_at ? h('dt', {text: 'Submitted'}) : null,
    recordedAssessment?.submitted_at ? h('dd', {text: displayMoment(recordedAssessment.submitted_at)}) : null,
    recordedAssessment?.due_at ? h('dt', {text: 'Assessment due'}) : null,
    recordedAssessment?.due_at ? h('dd', {text: displayMoment(recordedAssessment.due_at)}) : null,
    recordedAssessment?.marks_available_at ? h('dt', {text: 'Marks available'}) : null,
    recordedAssessment?.marks_available_at ? h('dd', {text: displayMoment(recordedAssessment.marks_available_at)}) : null,
    recordedAssessment?.submission_reference ? h('dt', {text: 'Submission receipt'}) : null,
    recordedAssessment?.submission_reference ? h('dd', null, h('code', {text: recordedAssessment.submission_reference})) : null),
  recognition ? h('p', {class: 'lh-modules-recognition', dataset: {part: 'recognition'}},
    h('strong', {text: 'Recognised equivalent. '}),
    `${recognition.code} satisfies this requirement; no extra credits are added.`) : null,
  h('div', {class: 'lh-row lh-between lh-modules-card-foot'},
    h('span', {class: 'lh-small', text: sourcePages.length ? `Handbook p. ${sourcePages.join(', ')}` : 'Handbook page not recorded'}),
    courseId ? button('Open course', {onClick: () => navigate({course: courseId, unit: null, section: null, view: 'study'})}) : null));
}

function summaryCard(data, navigate, openSemester) {
  const stats = catalogueStats(data);
  const recorded = recordedModuleCounts(data);
  const groups = semesterCatalog(data);
  const cards = [
    [`${whole(stats.unique)}`, 'unique modules'],
    [`${whole(stats.placements)}`, 'semester placements'],
    [`${whole(stats.coreModules)}`, `fixed-core modules · ${whole(stats.coreCredits)} CP`],
    [`${whole(stats.shared)}`, 'options shared across semesters 5 and 6, counted once'],
  ];
  return h('section', {class: 'lh-card lh-modules-summary', dataset: {part: 'catalog-summary'}},
    h('h2', {text: 'The whole programme, including what is still open'}),
    h('p', {class: 'lh-small', text: 'The supplied handbook fixes semesters 1–4. Semesters 5–6 are a catalogue of alternatives: appearing there does not mean the option was selected or completed.'}),
    h('div', {class: 'lh-modules-summary-grid'}, cards.map(([value, label]) =>
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: value}), h('span', {class: 'lh-small', text: label})))),
    h('p', {class: 'lh-small', text: `Recorded now: ${whole(recorded.passed)} passed, ${whole(recorded.enrolled)} enrolled/current and ${whole(recorded.pending)} pending core modules.${recorded.awaitingCorrection ? ` ${whole(recorded.awaitingCorrection)} submitted assessment ${recorded.awaitingCorrection === 1 ? 'is' : 'are'} awaiting correction.` : ''}${recorded.deferred || recorded.unknown ? ` Also recorded: ${whole(recorded.deferred)} deferred and ${whole(recorded.unknown)} with unknown status.` : ''} The later ${whole(stats.laterCredits)} CP selection is not archived in the supplied handbook.`}),
    h('h3', {text: 'Jump to a semester'}),
    h('div', {class: 'lh-modules-jumps'}, groups.map(group =>
      button(`Semester ${group.semester} · ${group.rows.length}`, {
        cls: 'lh-modules-jump',
        onClick: () => openSemester(group.semester),
      }))),
    button('Review degree position', {icon: 'cap', onClick: () => navigate({view: 'degree'})}));
}

function recognitionCard(data) {
  const rows = list(data?.recognitions);
  if (!rows.length) return null;
  return h('section', {class: 'lh-card lh-modules-recognition-card', dataset: {part: 'catalog-recognition'}},
    h('h2', {text: 'Recognition checked'}),
    h('ul', {class: 'lh-plain-list'}, rows.map(row => h('li', null,
      h('strong', {text: `${row.code} → ${(Array.isArray(row.satisfies) ? row.satisfies : []).join(', ')}`}),
      h('p', {class: 'lh-small', text: row.note || 'The equivalent satisfies the requirement without adding duplicate credit.'})))),
    h('p', {class: 'lh-small', text: 'Academic Work contributes five credits once. The IT equivalent is satisfied through recognition, not another five credits.'}));
}

function semesterSection(data, group, navigate, openSemesters) {
  const later = group.semester >= 5;
  const credits = group.rows.reduce((total, row) => total + (finite(row.credits) || 0), 0);
  const headline = later
    ? `${group.rows.length} catalogue options · selection not archived`
    : `${group.rows.length} fixed-core modules · ${whole(credits)} CP`;
  return h('details', {
    class: 'lh-card lh-modules-semester',
    dataset: {semester: String(group.semester)},
    open: openSemesters.has(group.semester),
    onToggle: event => {
      if (event.currentTarget.open) openSemesters.add(group.semester);
      else openSemesters.delete(group.semester);
    },
  },
    h('summary', null,
      h('span', {class: 'lh-modules-semester-title'}, h('strong', {text: `Semester ${group.semester}`}), h('span', {class: 'lh-small', text: headline})),
      h('span', {class: 'lh-badge', text: later ? 'Options' : 'Fixed core'})),
    later ? h('p', {class: 'lh-small lh-modules-note', text: group.semester === 5
      ? 'These are options in the handbook. The two chosen specialization modules are not identified by the supplied record.'
      : 'This group also includes language, Studium Generale, internship, career development and thesis options. Only recorded completions count.'}) : null,
    h('ul', {class: 'lh-modules-grid'}, group.rows.map(module =>
      moduleCard(data, module, navigate, recognitionFor(data, module.code)))));
}

export function mount(el, ctx) {
  const {api, navigate, store} = ctx;
  const win = el.ownerDocument.defaultView || window;
  let disposed = false, loading = true, error = '', data = null, request = 0;
  const openSemesters = new Set();
  const headId = uid('lh-modules-head');
  const root = h('div', {class: 'lh-stack lh-modules'});
  const nonExamHost = h('div');
  const nonExam = h('details', {class: 'lh-card'}, h('summary', {text: 'Non-Exam Workspaces'}), nonExamHost);
  let disposeNonExam;
  nonExam.addEventListener('toggle', () => {
    if (nonExam.open && !disposeNonExam) disposeNonExam = mountNonExamWorkspace(nonExamHost, ctx);
  });
  el.append(h('div', {class: 'lh-stack'}, nonExam, root));

  async function load() {
    const mine = ++request;
    loading = true;
    error = '';
    render();
    try {
      const next = await loadDegree(api);
      if (disposed || mine !== request) return;
      data = next;
    } catch (err) {
      if (disposed || mine !== request) return;
      error = friendlyError(err, 'The programme catalogue could not load. Your saved progress has not been changed.');
    } finally {
      if (!disposed && mine === request) {
        loading = false;
        render();
      }
    }
  }

  function render() {
    if (loading && !data) {
      replace(root, h('section', {class: 'lh-card', dataset: {part: 'modules', state: 'loading'}, attrs: {role: 'status'}},
        h('h2', {id: headId, text: 'Modules'}),
        h('div', {class: 'lh-skeleton', attrs: {'aria-label': 'Loading the programme catalogue'}}, h('span'), h('span'), h('span'))));
      return;
    }
    if (error && !data) {
      replace(root, h('section', {class: 'lh-banner error', dataset: {part: 'modules', state: 'error'}, attrs: {role: 'alert'}},
        h('div', null,
          h('h2', {text: 'Programme catalogue unavailable'}),
          h('p', {text: error}),
          button('Try again', {icon: 'retry', primary: true, onClick: load}))));
      return;
    }
    if (!data) return;

    const handbook = data.handbook || {};
    const catalogue = catalogReadiness(data);
    if (!catalogue.ready) {
      replace(root, h('section', {class: 'lh-banner error', dataset: {part: 'modules', state: 'unavailable'}, attrs: {role: 'alert'}},
        h('div', null,
          h('h2', {text: 'Programme catalogue unavailable'}),
          h('p', {text: catalogue.detail}),
          button('Try again', {icon: 'retry', primary: true, onClick: load}))));
      return;
    }
    const openSemester = semester => {
      openSemesters.add(semester);
      const section = root.querySelector(`details[data-semester="${semester}"]`);
      if (!section) return;
      section.open = true;
      section.scrollIntoView({block: 'start'});
    };
    replace(root,
      error ? h('p', {class: 'lh-small', attrs: {role: 'status'}, text: `Showing saved catalogue data. ${error}`}) : null,
      h('section', {class: 'lh-card lh-modules-intro', attrs: {'aria-labelledby': headId}},
        h('p', {class: 'lh-kicker', text: handbook.title || 'Programme handbook'}),
        h('h2', {id: headId, text: 'Modules and evaluations'}),
        h('p', {text: 'Every semester group is below. Transcript status and handbook catalog membership are shown separately, so an unselected option is never presented as pending credit.'}),
        h('div', {class: 'lh-row lh-modules-actions'},
          button('Refresh catalogue', {icon: 'retry', onClick: load}),
          button('Open degree plan', {icon: 'cap', onClick: () => navigate({view: 'degree'})}))),
      summaryCard(data, navigate, openSemester),
      recognitionCard(data),
      ...semesterCatalog(data).map(group => semesterSection(data, group, navigate, openSemesters)));
  }

  const offStore = store.subscribe((state, previous) => {
    if (shouldRefresh(state.route.view, previous.route.view)) load();
  });
  const onWindowFocus = () => {
    if (store.get().route.view === 'modules') load();
  };
  win.addEventListener('focus', onWindowFocus);
  render();
  load();
  return () => {
    disposed = true;
    disposeNonExam?.();
    offStore();
    win.removeEventListener('focus', onWindowFocus);
  };
}
