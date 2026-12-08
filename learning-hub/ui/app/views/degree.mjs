/** Degree: the learner's whole programme position, not just one course.
 *
 * Only explicitly passed modules count. Calendar progress and credit progress are
 * shown separately because elapsed time is not learning. Forecasts are labelled as
 * linear projections from the recorded transcript, never as graduation promises.
 */
import {h, replace, button, bar, uid} from '../dom.mjs';
import {friendlyError, isSafeId} from '../api.mjs';
import {createCustomSelect} from '../select-menu.mjs';
import {formatMinutes} from '../store.mjs';
import {careerRoadmapSection} from './career-roadmap.mjs';
import {mountLearningPaths} from './learning-paths.mjs';
import {mount as mountCatchupScheduler} from './catchup-scheduler.mjs';

const STATUS = Object.freeze({
  behind: {label: 'Behind pace', tone: 'danger', sentence: 'Elapsed time is moving faster than completed credit.'},
  watch: {label: 'Watch pace', tone: 'warning', sentence: 'Completed credit is close to falling behind the calendar.'},
  'on-track': {label: 'On track', tone: 'success', sentence: 'Completed credit is keeping pace with the calendar.'},
  unknown: {label: 'Pace unknown', tone: '', sentence: 'There is not enough verified progress to compare pace yet.'},
});

const MODULE_WORDS = Object.freeze({
  passed: 'Passed',
  enrolled: 'Enrolled / current',
  pending: 'Pending',
  deferred: 'Deferred',
  unknown: 'Status unknown',
});
const ASSESSMENT_WORDS = Object.freeze({
  planned: 'Assessment planned',
  submitted: 'Submitted',
  'awaiting-correction': 'Awaiting correction',
  completed: 'Completed for now',
  returned: 'Marks returned',
});

export const degreePath = () => '/apps/learning-hub/api/study/degree';
export const studySummaryPath = () => '/apps/learning-hub/api/study/summary';

export function finite(value) {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

export function pct(value, digits = 1) {
  const n = finite(value);
  return n === null ? '—' : `${(n * 100).toFixed(digits)}%`;
}

export function rate(value, digits = 2) {
  const n = finite(value);
  return n === null ? '—' : n.toFixed(digits);
}

export function whole(value) {
  const n = finite(value);
  return n === null ? '—' : String(Math.round(n));
}

export function list(value) {
  return Array.isArray(value) ? value.filter(item => item && typeof item === 'object') : [];
}

export function assessmentLabel(module) {
  const state = module?.assessment?.state;
  return typeof state === 'string' ? ASSESSMENT_WORDS[state] || '' : '';
}

export function statusOf(data) {
  const key = typeof data?.totals?.status === 'string' ? data.totals.status : 'unknown';
  return {key, ...(STATUS[key] || STATUS.unknown)};
}

export function prestart(module, program) {
  const completed = module?.completed_at;
  const start = program?.start_date;
  return typeof completed === 'string' && typeof start === 'string' && completed < start;
}

/** A small, display-ready projection shared by the full Degree screen and Home. */
export function degreePulse(data) {
  const totals = data?.totals && typeof data.totals === 'object' ? data.totals : {};
  const pace = data?.pace && typeof data.pace === 'object' ? data.pace : {};
  const status = statusOf(data);
  return {
    status,
    passed: finite(totals.passed_credits),
    total: finite(totals.total_credits),
    remaining: finite(totals.remaining_credits),
    creditRatio: finite(totals.credit_ratio),
    elapsedRatio: finite(totals.elapsed_ratio),
    elapsedDays: finite(totals.elapsed_days),
    remainingDays: finite(totals.remaining_days),
    observedMonth: finite(pace.observed?.credits_per_30_days),
    requiredMonth: finite(pace.required?.credits_per_30_days),
    gapMultiple: finite(pace.pace_gap_multiple),
    projected: pace.projected_graduation_at_observed_pace || 'unknown',
    scheduled: data?.scenarios?.scheduled?.projected_graduation_date || 'unknown',
    noPlan: data?.scenarios?.no_planned_change || null,
  };
}

export function catalogueGroups(data) {
  const groups = data?.handbook?.catalog?.semester_groups;
  if (!groups || typeof groups !== 'object') return {};
  return Object.fromEntries(Object.entries(groups).map(([key, rows]) => [String(key), Array.isArray(rows) ? rows.length : 0]));
}

export function noPlanDelay(scenario) {
  const days = finite(scenario?.days_after_expected);
  if (days === null || days < 0) return '';
  return `${Math.round(days).toLocaleString()} days later · about ${(days / 365.25).toFixed(1)} years`;
}

/** Degree data is live view state, not a one-time page snapshot. Refresh whenever
 * the learner returns to this tab after studying or after bringing the app back. */
export function shouldRefresh(view, previous) {
  return view === 'degree' && previous !== 'degree';
}

export async function loadDegree(api) {
  const data = await api.get(degreePath());
  if (!data || typeof data !== 'object' || !data.totals || !Array.isArray(data.modules?.passed)) {
    throw new Error('The degree response was incomplete.');
  }
  return data;
}

export async function loadStudySummary(api) {
  const data = await api.get(studySummaryPath());
  if (!data || typeof data !== 'object' || !data.totals || typeof data.totals !== 'object') {
    throw new Error('The study summary was incomplete.');
  }
  return data;
}

/** A display-ready study-rate projection. Every missing or malformed value stays unknown. */
export function studyPulse(summary) {
  const totals = summary?.totals && typeof summary.totals === 'object' ? summary.totals : {};
  const days = totals.study_days && typeof totals.study_days === 'object' ? totals.study_days : {};
  const goal = summary?.daily_goal && typeof summary.daily_goal === 'object' ? summary.daily_goal : {};
  return {
    today: finite(totals.today_minutes),
    week: finite(totals.week_minutes),
    month: finite(totals.month_minutes),
    year: finite(totals.year_minutes),
    studyDays: {
      day: finite(days.day), week: finite(days.week), month: finite(days.month), year: finite(days.year),
    },
    streak: finite(totals.current_streak_days),
    target: finite(goal.target_minutes),
    remaining: finite(goal.remaining_minutes),
    ratio: finite(goal.progress_ratio),
    needsCheckin: typeof goal.needs_checkin === 'boolean' ? goal.needs_checkin : null,
  };
}

export function minutesText(value) {
  return formatMinutes(value) ?? '—';
}

/** One display-ready row per learning-rate period. Recorded time is focus-timer
 * evidence; credit pace is transcript/planning evidence and is never inferred
 * from time. Missing values stay null so the UI can distinguish unavailable
 * time from a measured zero. */
export function learningRatePeriods(data, summary) {
  const pulse = studyPulse(summary);
  const observed = data?.pace?.observed || {};
  const required = data?.pace?.required || {};
  const requiredTime = data?.workload?.required_time?.periods || {};
  return [
    {key: 'day', label: 'Day', studyMinutes: pulse.today, studyDays: pulse.studyDays.day,
      observed: observed.credits_per_day, required: required.credits_per_day, unit: 'day',
      requiredMinutesAt25: requiredTime.day?.at_25_minutes,
      requiredMinutesAt30: requiredTime.day?.at_30_minutes},
    {key: 'week', label: 'Week', studyMinutes: pulse.week, studyDays: pulse.studyDays.week,
      observed: observed.credits_per_week, required: required.credits_per_week, unit: 'week',
      requiredMinutesAt25: requiredTime.week?.at_25_minutes,
      requiredMinutesAt30: requiredTime.week?.at_30_minutes},
    {key: 'month', label: '30 days', studyMinutes: pulse.month, studyDays: pulse.studyDays.month,
      observed: observed.credits_per_30_days, required: required.credits_per_30_days, unit: '30 days',
      requiredMinutesAt25: requiredTime['30_days']?.at_25_minutes,
      requiredMinutesAt30: requiredTime['30_days']?.at_30_minutes},
    {key: 'year', label: 'Year', studyMinutes: pulse.year, studyDays: pulse.studyDays.year,
      observed: observed.credits_per_year, required: required.credits_per_year, unit: 'year',
      requiredMinutesAt25: requiredTime.year?.at_25_minutes,
      requiredMinutesAt30: requiredTime.year?.at_30_minutes},
  ];
}

export function recordedStudyDetail(minutes, studyDays) {
  const m = finite(minutes);
  if (m === null) return 'time unavailable';
  const days = finite(studyDays);
  if (days === null) return 'study days unavailable';
  if (days === 0) return m === 0 ? 'no focus time recorded' : '0 study days';
  const average = minutesText(m / days);
  return `${whole(days)} study ${days === 1 ? 'day' : 'days'} · avg ${average} per study day`;
}

export function requiredStudyText(row) {
  const low = finite(row?.requiredMinutesAt25);
  const high = finite(row?.requiredMinutesAt30);
  if (low === null || high === null) return 'Unavailable';
  const duration = value => {
    const rounded = Math.round(value);
    if (rounded < 60) return `${rounded} min`;
    const hours = Math.floor(rounded / 60);
    const minutes = rounded % 60;
    return `${hours.toLocaleString('en-US')} h${minutes ? ` ${minutes} min` : ''}`;
  };
  const lowText = duration(low);
  const highText = duration(high);
  return lowText === highText ? lowText : `${lowText}–${highText}`;
}

function displayDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return '';
  const d = new Date(`${value}T00:00:00Z`);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleDateString(undefined, {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
}

export function displayMoment(value) {
  if (typeof value !== 'string') return '';
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(value);
  if (!match) return '';
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const month = months[Number(match[2]) - 1];
  if (!month) return '';
  return `${Number(match[3])} ${month} ${match[1]}, ${match[4]}:${match[5]}`;
}

function assessmentLine(module, {withReference = false} = {}) {
  const assessment = module?.assessment;
  if (!assessment || typeof assessment !== 'object') return '';
  const submitted = displayMoment(assessment.submitted_at);
  const due = displayMoment(assessment.due_at);
  const marks = displayMoment(assessment.marks_available_at);
  const reference = withReference && assessment.submission_reference
    ? ` · receipt ${assessment.submission_reference}` : '';
  return [
    assessmentLabel(module),
    submitted ? `submitted ${submitted}` : '',
    due ? `due ${due}` : '',
    marks ? `marks available ${marks}` : '',
  ].filter(Boolean).join(' · ') + reference;
}

function kicker(text) {
  return h('p', {class: 'lh-kicker', text});
}

function toneClass(tone) {
  return tone ? ` lh-tone-${tone}` : '';
}

function percentCard(label, value, detail, testId) {
  return h('div', {class: 'lh-degree-percent', dataset: {part: testId}},
    h('div', {class: 'lh-kicker', text: label}),
    h('strong', {class: 'lh-degree-percent-num', text: pct(value)}),
    h('span', {class: 'lh-small', text: detail}));
}

function rateRows(data, summary) {
  return learningRatePeriods(data, summary).map(row => h('tr', {dataset: {period: row.key}},
    h('th', {attrs: {scope: 'row'}, text: row.label}),
    h('td', {class: 'lh-degree-rate-time', dataset: {part: 'study-time', label: 'Recorded focus time'}},
      h('span', {class: 'lh-degree-sr-only', text: 'Recorded focus time'}),
      h('span', {class: 'lh-degree-rate-value'},
        h('strong', {text: minutesText(row.studyMinutes)}),
        h('span', {class: 'lh-small', text: recordedStudyDetail(row.studyMinutes, row.studyDays)}))),
    h('td', {class: 'lh-degree-rate-required', dataset: {part: 'required-study-time', label: 'Required study time'}},
      h('span', {class: 'lh-degree-sr-only', text: 'Required study time'}),
      h('span', {class: 'lh-degree-rate-value'},
        h('strong', {text: requiredStudyText(row)}),
        h('span', {class: 'lh-small', text: '25–30 workload h per CP'}))),
    h('td', {class: 'lh-num', dataset: {label: 'Observed credit pace'}},
      h('span', {class: 'lh-degree-sr-only', text: 'Observed credit pace'}),
      `${rate(row.observed, 3)} credits/${row.unit}`),
    h('td', {class: 'lh-num', dataset: {label: 'Required credit pace'}},
      h('span', {class: 'lh-degree-sr-only', text: 'Required credit pace'}),
      `${rate(row.required, 3)} credits/${row.unit}`)));
}

function gradeCard(data, onSave, state) {
  const g = data.grades || {};
  const options = ['enrolled', 'pending', 'deferred', 'unknown', 'passed']
    .flatMap(kind => list(data.modules?.[kind]));
  const sel = h('select', {class: 'lh-input', attrs: {'aria-label': 'Module', id: 'lh-exam-module'}},
    options.map(m => h('option', {value: m.code, text: `${m.code} · ${m.title}${m.status === 'passed' ? ' (edit)' : ''}`})));
  const selControl = createCustomSelect(sel, {label: 'Module', part: 'degree-module-select', compact: true});
  const grade = h('input', {class: 'lh-input', attrs: {type: 'text', inputmode: 'decimal', placeholder: 'Grade e.g. 3,7', 'aria-label': 'Grade'}});
  const score = h('input', {class: 'lh-input', attrs: {type: 'text', placeholder: 'Score e.g. 60 / 100', 'aria-label': 'Score'}});
  const day = h('input', {class: 'lh-input', attrs: {type: 'date', 'aria-label': 'Exam date'}});
  day.value = new Date().toISOString().slice(0, 10);
  const passedBox = h('input', {attrs: {type: 'checkbox', 'aria-label': 'Passed'}});
  passedBox.checked = true;
  return h('section', {class: 'lh-card', dataset: {part: 'degree-grades'}},
    h('h2', {text: 'Grades and weighted average'}),
    h('p', {class: 'lh-degree-percent-num', dataset: {part: 'weighted-average'},
      text: g.weighted_average == null ? 'No graded modules yet' : g.weighted_average.toFixed(2).replace('.', ',')}),
    h('p', {class: 'lh-small', text: g.weighted_average == null ? 'Record a result below.'
      : `${whole(g.graded_modules)} graded modules · ${whole(g.graded_credits)} ECTS weighted${g.ungraded_passed_modules ? ` · ${g.ungraded_passed_modules} passed without a grade` : ''}. ${g.scale}`}),
    h('h3', {text: 'Mark an exam as done'}),
    h('div', {class: 'lh-grade-form'}, selControl.el, grade, score, day,
      h('label', {class: 'lh-small'}, passedBox, ' Passed'),
      button(state.busy ? 'Saving…' : 'Save result', {primary: true, onClick: () => onSave({
        module_code: sel.value, grade: grade.value.trim(), score: score.value.trim(),
        status: passedBox.checked ? 'passed' : 'pending', completed_at: passedBox.checked ? day.value : null})})),
    state.error ? h('p', {class: 'lh-small', attrs: {role: 'alert'}, text: state.error}) : null);
}

function passedRows(data) {
  const rows = list(data.modules?.passed);
  if (!rows.length) return h('p', {class: 'lh-small', text: 'No completed modules are recorded yet.'});
  return h('ul', {class: 'lh-degree-modules', dataset: {part: 'passed-modules'}}, rows.map(module => {
    const before = prestart(module, data.program);
    return h('li', {dataset: {module: module.code}},
      h('div', {class: 'lh-degree-module-title'},
        h('span', {class: 'lh-badge lh-tone-success', text: MODULE_WORDS[module.status] || 'Passed'}),
        h('strong', {text: module.title || 'Untitled module'}),
        before ? h('span', {class: 'lh-badge lh-tone-warning', dataset: {part: 'pre-start'}, text: 'Before programme start'}) : null),
      h('div', {class: 'lh-small'},
        `${module.code} · ${whole(module.credits)} credits`,
        module.grade ? ` · Grade ${module.grade}` : '',
        module.score ? ` · ${module.score}` : '',
        module.completed_at ? ` · ${displayDate(module.completed_at)}` : ''),
      before ? h('p', {class: 'lh-small lh-degree-caveat', text: 'This result predates the programme start. It remains counted only because the supplied transcript records it as passed.'}) : null);
  }));
}

function moduleRows(data, kind, navigate) {
  const rows = list(data.modules?.[kind]);
  const empty = {
    enrolled: 'No modules are marked as enrolled or current.',
    pending: 'No pending modules are recorded.',
    deferred: 'No modules are marked as deferred.',
    unknown: 'No modules have an unknown status.',
  }[kind] || 'No modules are recorded in this group.';
  if (!rows.length) return h('p', {class: 'lh-small', text: empty});
  return h('ul', {class: 'lh-degree-modules', dataset: {part: `${kind}-modules`}}, rows.map(module => {
    const courseId = isSafeId(module.learning_hub_course_id) ? module.learning_hub_course_id : '';
    const assessment = assessmentLabel(module);
    const detail = assessmentLine(module);
    return h('li', {dataset: {module: module.code}},
      h('div', {class: 'lh-degree-module-title'},
        h('span', {class: `lh-badge${kind === 'enrolled' || assessment ? ' lh-tone-warning' : ''}`, text: assessment || MODULE_WORDS[module.status] || (kind === 'enrolled' ? 'Enrolled / current' : 'Pending')}),
        h('strong', {text: module.title || 'Untitled module'})),
      h('div', {class: 'lh-row lh-between'},
        h('span', {class: 'lh-small', text: `${module.code} · ${whole(module.credits)} credits · Semester ${whole(module.semester)}${courseId ? ' · Learning Hub workspace available' : ' · Learning Hub workspace not available'}`}),
        courseId ? h('button', {type: 'button', class: 'lh-btn', dataset: {part: 'open-module'},
          onClick: () => navigate({course: courseId, unit: null, section: null, view: 'study'})}, h('span', {text: 'Open course'})) : null),
      detail ? h('p', {class: 'lh-small', dataset: {part: 'assessment-status'}, text: detail}) : null);
  }));
}

function openModule(module, navigate) {
  if (!navigate || !isSafeId(module?.learning_hub_course_id)) return;
  navigate({course: module.learning_hub_course_id, unit: null, section: null, view: 'study'});
}

function creditMix(data) {
  const totals = data?.totals || {};
  const entries = [
    ['Passed', totals.passed_credits],
    ['In progress', totals.enrolled_credits],
    ['Core still pending', totals.pending_credits],
    ['Semester 5-6 selection not archived', totals.later_credits],
  ];
  if ((finite(totals.deferred_credits) || 0) > 0) entries.push(['Deferred', totals.deferred_credits]);
  if ((finite(totals.unknown_credits) || 0) > 0) entries.push(['Status unknown', totals.unknown_credits]);
  return h('section', {class: 'lh-card', dataset: {part: 'credit-mix'}},
    h('h2', {text: 'Where the 180 credits sit'}),
    h('div', {class: 'lh-degree-two'}, entries.map(([label, value]) =>
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(value)} credits`}), h('span', {class: 'lh-small', text: label})))),
    h('p', {class: 'lh-small', text: 'The final 60 credits are not missing; their specific semester-5/6 choices are not identified by the supplied module handbook.'}));
}

function recognitionCard(data) {
  const rows = list(data.recognitions);
  if (!rows.length) return null;
  return h('section', {class: 'lh-card', dataset: {part: 'recognition-equivalents'}},
    h('h2', {text: 'Recognition and equivalence'}),
    h('ul', {class: 'lh-degree-modules'}, rows.map(row =>
      h('li', null,
        h('div', {class: 'lh-degree-module-title'},
          h('span', {class: 'lh-badge lh-tone-warning', text: 'Recognised equivalent'}),
          h('strong', {text: row.title})),
        h('div', {class: 'lh-small', text: `${row.code} → ${(Array.isArray(row.satisfies) ? row.satisfies : []).filter(code => typeof code === 'string').join(', ')}`}),
        h('p', {class: 'lh-small', text: row.note || 'The equivalence satisfies the requirement without adding duplicate credit.'})))),
    h('p', {class: 'lh-small', text: 'Only the required Academic Work module contributes 5 credits. The IT equivalent contributes 0 additional credits.'}));
}

function handbookRoute(data) {
  const handbook = data?.handbook || {};
  if (!handbook.catalog) {
    return h('section', {class: 'lh-banner', dataset: {part: 'handbook-route', state: handbook.state || 'unavailable'}},
      h('div', null, h('h2', {text: 'Handbook route'}), h('p', {text: handbook.detail || 'The detailed handbook catalog is not available in this copy.'})));
  }
  const groups = catalogueGroups(data);
  const core = data?.plan_completeness || {};
  return h('section', {class: 'lh-card', dataset: {part: 'handbook-route', state: handbook.state || 'ready'}},
    h('h2', {text: 'What the handbook actually schedules'}),
    h('div', {class: 'lh-degree-two'},
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(core.fixed_core_modules)} modules`}), h('span', {class: 'lh-small', text: `fixed core in semesters 1-4 · ${whole(core.fixed_core_credits)} credits`})),
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(data.later_credits?.credits)} credits`}), h('span', {class: 'lh-small', text: 'later block · actual selection not identified'})),
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(groups['5'])} entries`}), h('span', {class: 'lh-small', text: 'semester-5 catalog · options are not selected modules'})),
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(groups['6'])} entries`}), h('span', {class: 'lh-small', text: 'semester-6 catalog · repeated modules count once'}))),
    h('p', {class: 'lh-small', text: 'The supplied handbook fixes the semester 1-4 core and catalog groups, but it does not show which semester-5/6 options were selected or the learner-specific term plan.'}),
    h('p', {class: 'lh-small', text: `${handbook.title || 'Module handbook'} · ${displayDate(handbook.as_of) || 'date unknown'} · ${whole(handbook.page_count)} pages · recorded from the supplied PDF.`}));
}

function planScenarios(data) {
  const scheduled = data?.scenarios?.scheduled || {};
  const noPlan = data?.scenarios?.no_planned_change || {};
  const paused = data?.scenarios?.paused || {};
  return h('section', {class: 'lh-card lh-degree-forecast', dataset: {part: 'plan-scenarios'}},
    h('h2', {text: 'Scheduled plan vs drift'}),
    h('div', {class: 'lh-degree-two'},
      h('div', {class: 'lh-degree-mini', dataset: {part: 'scheduled-outcome'}},
        h('strong', {dataset: {date: scheduled.projected_graduation_date || ''}, text: displayDate(scheduled.projected_graduation_date) || 'Unknown'}),
        h('span', {class: 'lh-kicker', text: 'If the scheduled target is followed'}),
        h('span', {class: 'lh-small', text: scheduled.condition || 'Requires every remaining credit to meet the planned pace.'})),
      h('div', {class: 'lh-degree-mini', dataset: {part: 'no-plan-outcome'}},
        h('strong', {dataset: {date: noPlan.projected_graduation_date || ''}, text: displayDate(noPlan.projected_graduation_date) || 'Unknown'}),
        h('span', {class: 'lh-kicker', text: 'If behaviour continues unchanged'}),
        h('span', {class: 'lh-small', text: noPlanDelay(noPlan) || 'Delay unavailable'}),
        noPlan.projected_graduation_excluding_prestart
          ? h('span', {class: 'lh-small', text: `Without pre-start recognition: ${displayDate(noPlan.projected_graduation_excluding_prestart)}`})
          : null)),
    h('p', {class: 'lh-small lh-degree-caveat'}, h('strong', {text: 'The old pace is a deterrent, not the plan. '}),
      noPlan.warning || 'A linear projection from past credit is not a promise.'),
    h('p', {class: 'lh-small', text: 'The 17 March 2028 target is supplied by you. The handbook establishes the 180-CP route but not an individualized semester-by-semester timetable.'}),
    h('p', {class: 'lh-small'}, `No further credit: ${displayDate(paused.projected_graduation_date) || 'no graduation date can be projected.'}`));
}

function semesterTable(data) {
  const rows = list(data.semesters);
  if (!rows.length) return null;
  return h('div', {class: 'lh-degree-table-wrap'},
    h('table', {class: 'lh-table lh-degree-table', dataset: {part: 'semesters'}},
      h('thead', null, h('tr', null,
        ['Semester', 'Passed', 'Current', 'Pending', 'Deferred', 'Unknown', 'Passed credits', 'Planned credits'].map(text => h('th', {attrs: {scope: 'col'}, text})))),
      h('tbody', null, rows.map(row => h('tr', null,
        h('th', {attrs: {scope: 'row'}, text: `Semester ${whole(row.semester)}`}),
        h('td', {class: 'lh-num', text: whole(row.passed_modules)}),
        h('td', {class: 'lh-num', text: whole(row.enrolled_modules)}),
        h('td', {class: 'lh-num', text: whole(row.pending_modules)}),
        h('td', {class: 'lh-num', text: whole(row.deferred_modules)}),
        h('td', {class: 'lh-num', text: whole(row.unknown_modules)}),
        h('td', {class: 'lh-num', text: whole(row.passed_credits)}),
        h('td', {class: 'lh-num', text: whole(row.planned_credits)}))))));
}

function nextActions(data) {
  const actions = list(data.next_actions);
  return actions.length
    ? h('ol', {class: 'lh-degree-actions', dataset: {part: 'next-actions'}}, actions.map((action, i) =>
      h('li', null, h('span', {class: 'lh-degree-action-num', text: String(i + 1)}), h('span', {text: action.text || 'Review the next incomplete module.'}))))
    : h('p', {class: 'lh-small', text: 'No next action is available yet.'});
}

function studyTotalsCard(summary, state, onRetry) {
  if (state.loading && !summary) {
    return h('section', {class: 'lh-card', dataset: {part: 'accountability', state: 'loading'}, attrs: {role: 'status'}},
      h('h2', {text: 'Today and consistency'}),
      h('div', {class: 'lh-skeleton', attrs: {'aria-label': 'Loading your study rate'}}, h('span'), h('span'), h('span')));
  }
  if (!summary) {
    return h('section', {class: 'lh-banner error', dataset: {part: 'accountability', state: 'unavailable'}, attrs: {role: 'alert'}},
      h('div', null, h('h2', {text: 'Today and consistency unavailable'}),
        h('p', {text: state.error || 'Your measured study time could not load. No zero has been substituted.'}),
        button('Try again', {icon: 'retry', onClick: onRetry})));
  }
  const pulse = studyPulse(summary);
  const measured = pulse.today === 0 ? '0 min' : minutesText(pulse.today);
  const target = pulse.target;
  const ratio = pulse.ratio;
  const meter = target === null ? null : bar(Math.max(0, Math.min(100, (ratio ?? 0) * 100)),
    {label: `Daily minimum: ${minutesText(pulse.today)} of ${minutesText(target)}`});
  return h('section', {class: 'lh-card', dataset: {part: 'accountability', state: 'ready', checkedIn: String(pulse.needsCheckin === false)}},
    h('h2', {text: 'Today and consistency'}),
    h('p', {class: 'lh-small', text: 'Only the focus timer counts. Reading a page, opening a chat or leaving a timer running does not.'}),
    h('div', {class: 'lh-degree-headline'},
      h('p', null, h('strong', {text: `Today: ${measured}.`}),
        target === null ? ' Set a daily minimum to make the next action concrete.'
          : pulse.needsCheckin ? ` ${minutesText(pulse.remaining)} remain in today’s ${minutesText(target)} minimum.`
            : ` Today’s ${minutesText(target)} minimum is met.`),
      meter,
      h('p', {class: 'lh-small', text: pulse.needsCheckin === null ? 'Daily check-in: no goal set.'
        : pulse.needsCheckin ? 'Daily check-in: still open. Start one real focus session.' : 'Daily check-in: complete for today.'})),
    h('div', {class: 'lh-degree-two'},
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: minutesText(pulse.week)}), h('span', {class: 'lh-small'}, `last 7 days · ${whole(pulse.studyDays.week)} study days`)),
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: minutesText(pulse.month)}), h('span', {class: 'lh-small'}, `last 30 days · ${whole(pulse.studyDays.month)} study days`)),
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: minutesText(pulse.year)}), h('span', {class: 'lh-small'}, `last 365 days · ${whole(pulse.studyDays.year)} study days`)),
      h('div', {class: 'lh-degree-mini'}, h('strong', {text: pulse.streak === null ? '—' : `${whole(pulse.streak)} day${pulse.streak === 1 ? '' : 's'}`}), h('span', {class: 'lh-small', text: 'current study streak'}))),
    state.error ? h('p', {class: 'lh-small', attrs: {role: 'status'}, text: `Showing saved study totals. ${state.error}`}) : null);
}

export function mount(el, ctx) {
  const {api, navigate, store, toast} = ctx;
  const win = el.ownerDocument.defaultView || window;
  let disposed = false, loading = true, error = '', data = null, request = 0;
  let summary = null, summaryLoading = true, summaryError = '', summaryRequest = 0;
  let goalDraft = '', goalDirty = false, goalBusy = false, goalError = '', goalSaved = '';
  let currentOpen = false;
  const gradeState = {busy: false, error: ''};
  async function saveResult(body) {
    if (!body.module_code) return;
    gradeState.busy = true; gradeState.error = ''; render();
    try {
      data = await api.post(degreePath(), body);
      toast?.('Exam result saved.');
    } catch (err) {
      gradeState.error = friendlyError(err, 'The result was not saved.');
    }
    gradeState.busy = false; render();
  }
  const headId = uid('lh-degree-head');
  const goalId = uid('lh-daily-goal');
  const root = h('div', {class: 'lh-stack lh-degree'});
  const catchupHost = h('div');
  const catchup = h('details', {class: 'lh-card'}, h('summary', {text: 'Degree Catch-Up Scheduler'}), catchupHost);
  let disposeCatchup;
  catchup.addEventListener('toggle', () => {
    if (catchup.open && !disposeCatchup) disposeCatchup = mountCatchupScheduler(catchupHost, ctx);
  });
  const pathsHost = h('div', {class: 'lh-stack'});
  const paths = h('details', {class: 'lh-card lh-degree', dataset: {part: 'learning-paths'}},
    h('summary', {text: 'Skill roadmaps and career paths'}), pathsHost);
  let disposePaths;
  paths.addEventListener('toggle', () => {
    if (paths.open && !disposePaths) disposePaths = mountLearningPaths(pathsHost, ctx);
  });
  el.append(h('div', {class: 'lh-stack'}, catchup, paths, root));

  async function load() {
    const mine = ++request;
    loading = true; error = ''; render();
    const [degreeResult, summaryResult] = await Promise.allSettled([loadDegree(api), loadStudySummary(api)]);
    if (disposed || mine !== request) return;
    if (degreeResult.status === 'fulfilled') data = degreeResult.value;
    else error = friendlyError(degreeResult.reason, 'The degree plan could not load. Your saved progress has not been changed.');
    if (summaryResult.status === 'fulfilled') {
      summary = summaryResult.value; summaryError = '';
      if (!goalDirty) goalDraft = finite(summary.prefs?.daily_goal_minutes) === null ? '' : String(summary.prefs.daily_goal_minutes);
    } else {
      summaryError = friendlyError(summaryResult.reason, 'Your measured study time could not load. No zero has been substituted.');
    }
    loading = false; summaryLoading = false;
    render();
  }

  async function loadSummary() {
    const mine = ++summaryRequest;
    summaryLoading = true; summaryError = ''; render();
    try {
      const next = await loadStudySummary(api);
      if (disposed || mine !== summaryRequest) return;
      summary = next;
      if (!goalDirty) goalDraft = finite(next.prefs?.daily_goal_minutes) === null ? '' : String(next.prefs.daily_goal_minutes);
    } catch (err) {
      if (disposed || mine !== summaryRequest) return;
      summaryError = friendlyError(err, 'Your measured study time could not load. No zero has been substituted.');
    } finally {
      if (!disposed && mine === summaryRequest) { summaryLoading = false; render(); }
    }
  }

  async function saveGoal() {
    const value = Number(goalDraft);
    if (!Number.isInteger(value) || value < 5 || value > 1440) {
      goalError = 'Choose a whole number from 5 to 1440 minutes.';
      render();
      return;
    }
    goalBusy = true; goalError = ''; goalSaved = ''; render();
    try {
      await api.post(api.paths.studyPrefs(), {daily_goal_minutes: value});
      goalDirty = false; goalSaved = `Daily minimum saved: ${minutesText(value)}.`;
      goalBusy = false;
      toast?.('Daily minimum saved.');
      await loadSummary();
    } catch (err) {
      goalError = friendlyError(err, 'The daily minimum was not saved.');
      goalBusy = false; render();
    }
  }

  function render() {
    if (loading && !data) {
      replace(root, h('section', {class: 'lh-card', dataset: {part: 'degree', state: 'loading'}, attrs: {role: 'status'}},
        h('h2', {id: headId, text: 'Degree position'}),
        h('div', {class: 'lh-skeleton', attrs: {'aria-label': 'Loading your degree position'}}, h('span'), h('span'), h('span'))));
      return;
    }
    if (error && !data) {
      replace(root, h('section', {class: 'lh-banner error', dataset: {part: 'degree', state: 'error'}, attrs: {role: 'alert'}},
        h('div', null, h('h2', {text: 'Degree position unavailable'}), h('p', {text: error}),
          button('Try again', {icon: 'retry', primary: true, onClick: load}))));
      return;
    }
    if (!data) return;

    const pulse = degreePulse(data);
    const status = pulse.status;
    const program = data.program || {};
    const observed = data.pace?.observed || {};
    const required = data.pace?.required || {};
    const workload = data.workload || {};
    const at25 = workload.at_25_hours_per_credit || {};
    const at30 = workload.at_30_hours_per_credit || {};
    const firstOpen = list(data.modules?.enrolled)[0] || list(data.available_modules)[0] || list(data.modules?.pending)[0] || null;
    const daysEach = finite(required.five_credit_modules_per_30_days) && required.five_credit_modules_per_30_days > 0
      ? 30 / required.five_credit_modules_per_30_days : null;

    const hero = h('section', {class: `lh-card lh-degree-hero lh-degree-${status.tone || 'neutral'}`, dataset: {part: 'degree-hero', state: status.key}, attrs: {'aria-labelledby': headId}},
      h('div', {class: 'lh-degree-hero-head'},
        h('div', null,
          kicker(program.title || 'Degree'),
          h('h2', {id: headId, class: 'lh-display', text: status.label}),
          h('p', {text: status.sentence}),
          h('p', {class: 'lh-small', dataset: {part: 'program-dates'}},
            `Started ${displayDate(program.start_date) || 'date unknown'} · expected graduation ${displayDate(program.expected_graduation_date) || 'date unknown'}.`)),
        h('span', {class: `lh-badge${toneClass(status.tone)}`, dataset: {part: 'degree-status'}, text: status.label})),
      h('div', {class: 'lh-degree-percent-grid'},
        percentCard('Credits completed', pulse.creditRatio, `${whole(pulse.passed)} of ${whole(pulse.total)} credits · ${whole(pulse.remaining)} left`, 'credit-pct'),
        percentCard('Calendar elapsed', pulse.elapsedRatio, `${whole(pulse.elapsedDays)} of ${whole(pulse.elapsedDays + pulse.remainingDays)} days · ${whole(pulse.remainingDays)} left`, 'time-pct')),
      h('div', {class: 'lh-degree-bars', attrs: {'aria-label': 'Credit progress compared with elapsed time'}},
        h('div', null, h('div', {class: 'lh-row lh-between'}, h('span', {text: 'Credits'}), h('strong', {text: pct(pulse.creditRatio)})), bar((pulse.creditRatio || 0) * 100, {label: 'Credits completed', size: 'lg'})),
        h('div', null, h('div', {class: 'lh-row lh-between'}, h('span', {text: 'Calendar'}), h('strong', {text: pct(pulse.elapsedRatio)})), bar((pulse.elapsedRatio || 0) * 100, {label: 'Calendar elapsed', size: 'lg'}))),
      h('div', {class: 'lh-degree-headline'},
        h('p', null, h('strong', {text: `You need ${rate(required.credits_per_week)} credits each week.`}), ` That is ${rate(required.credits_per_30_days)} per 30 days, or one 5-credit module every ${daysEach === null ? '—' : daysEach.toFixed(1)} days.`),
        h('p', {class: 'lh-small'}, `The old recorded pace was ${rate(observed.credits_per_30_days)} credits per 30 days.`,
          pulse.gapMultiple === null ? '' : ` The required rate is ${pulse.gapMultiple.toFixed(2)}× your recorded average.`)),
      h('div', {class: 'lh-row lh-degree-hero-actions'},
        firstOpen ? button(`Start with ${firstOpen.title}`, {icon: 'arrow', primary: true, onClick: () => openModule(firstOpen, navigate)}) : null,
        button('Refresh position', {icon: 'retry', onClick: load})));

    const next = h('section', {class: 'lh-card', dataset: {part: 'degree-next'}},
      h('h2', {text: 'What to do next'}),
      nextActions(data),
      !firstOpen ? h('p', {class: 'lh-small', text: 'No pending module is mapped to a Learning Hub course yet.'}) : null);

    const accountability = studyTotalsCard(summary, {loading: summaryLoading, error: summaryError}, loadSummary);
    const goal = h('section', {class: 'lh-card', dataset: {part: 'daily-goal', state: goalBusy ? 'saving' : goalError ? 'error' : 'ready'}},
      h('h2', {text: 'Make today count'}),
      h('p', {class: 'lh-small', text: summary?.prefs?.daily_goal_minutes
        ? `Current daily minimum: ${minutesText(summary.prefs.daily_goal_minutes)}.`
        : 'No daily minimum is set. A 60-minute starting point is a recommendation, not evidence of study.'}),
      h('p', {class: 'lh-small', text: 'This is a daily floor for showing up, not the on-time target. The required credit pace above remains separate.'}),
      h('label', {class: 'lh-label', attrs: {for: goalId}, text: 'Daily study minimum in minutes'}),
      h('input', {class: 'lh-input', id: goalId, type: 'number', min: '5', max: '1440', step: '5',
        value: goalDraft || '', placeholder: summary?.prefs?.daily_goal_minutes ? '' : '60',
        onInput: e => { goalDraft = e.target.value; goalDirty = true; goalError = ''; goalSaved = ''; }}),
      h('div', {class: 'lh-row lh-degree-hero-actions'},
        button(goalBusy ? 'Saving…' : 'Save daily minimum', {primary: true, onClick: saveGoal}),
        button('Start focus session', {icon: 'target', onClick: () => navigate({view: 'progress'})}),
        button('Review today', {icon: 'chart', onClick: () => navigate({view: 'progress'})})),
      goalError ? h('p', {class: 'lh-error-text', attrs: {role: 'alert'}, text: goalError}) : null,
      goalSaved ? h('p', {class: 'lh-small', attrs: {role: 'status'}, text: goalSaved}) : null);

    const pace = h('section', {class: 'lh-card', dataset: {part: 'degree-pace'}},
      h('h2', {text: 'Learning rate'}),
      h('p', {class: 'lh-small', text: 'Recorded study is measured focus-timer time. Required study is a planning range at 25–30 workload hours per CP, spread over the remaining days. Observed credit pace comes from the transcript; required credit pace is the remaining credit divided by the time left.'}),
      h('div', {class: 'lh-degree-table-wrap'},
        h('table', {class: 'lh-table lh-degree-table', dataset: {part: 'rate-table', state: summary ? 'ready' : 'required-only'}},
          h('thead', null, h('tr', null, ['Period', 'Recorded focus time', 'Required study time', 'Observed credit pace', 'Required credit pace'].map(text => h('th', {attrs: {scope: 'col'}, text})))),
          h('tbody', null, rateRows(data, summary)))),
      !summary ? h('p', {class: 'lh-small', dataset: {part: 'rate-time-unavailable'}, text: 'Study time is unavailable right now. No zero has been substituted.'}) : null,
      summary && summaryError ? h('p', {class: 'lh-small', dataset: {part: 'rate-time-stale'}, text: `Showing saved study totals. ${summaryError}`}) : null,
      h('p', {class: 'lh-small'}, `Observed basis: ${observed.basis || 'unknown'}.`));

    const scenarios = planScenarios(data);
    const credits = creditMix(data);
    const recognition = recognitionCard(data);
    const handbook = handbookRoute(data);

    const hours = h('section', {class: 'lh-card', dataset: {part: 'degree-workload'}},
      h('h2', {text: 'Workload reality check'}),
      h('p', {text: `${whole(workload.remaining_credits)} credits remain.`}),
      h('div', {class: 'lh-degree-two'},
        h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(at25.hours)} hours`}), h('span', {class: 'lh-small', text: `at 25 h/ECTS · ${rate(at25.hours_per_week_needed, 1)} h/week`})),
        h('div', {class: 'lh-degree-mini'}, h('strong', {text: `${whole(at30.hours)} hours`}), h('span', {class: 'lh-small', text: `at 30 h/ECTS · ${rate(at30.hours_per_week_needed, 1)} h/week`}))),
      h('p', {class: 'lh-small', text: workload.basis || 'Workload estimate unavailable.'}));

    const passed = h('section', {class: 'lh-card', dataset: {part: 'degree-passed'}},
      h('h2', {text: `Completed modules · ${whole(data.totals.passed_modules)}`}),
      passedRows(data));

    const enrolledList = list(data.modules?.enrolled);
    const pendingList = list(data.modules?.pending);
    const deferredList = list(data.modules?.deferred);
    const unknownList = list(data.modules?.unknown);
    const currentCount = enrolledList.length + pendingList.length + deferredList.length + unknownList.length;
    const current = h('details', {class: 'lh-card lh-degree-current-details', dataset: {part: 'degree-current'}},
      h('summary', null,
        h('span', {text: 'Current and pending modules'}),
        h('span', {class: 'lh-small', text: `${currentCount} ${currentCount === 1 ? 'module' : 'modules'}`})),
      h('div', {class: 'lh-degree-current-body'},
        h('h3', {text: 'Enrolled / current'}),
        moduleRows(data, 'enrolled', navigate),
        h('h3', {style: {'margin-top': '18px'}, text: 'Pending'}),
        moduleRows(data, 'pending', navigate),
        deferredList.length ? [
          h('h3', {style: {'margin-top': '18px'}, text: 'Deferred'}),
          moduleRows(data, 'deferred', navigate),
        ] : null,
        unknownList.length ? [
          h('h3', {style: {'margin-top': '18px'}, text: 'Status unknown'}),
          moduleRows(data, 'unknown', navigate),
        ] : null));
    current.open = currentOpen;
    current.addEventListener('toggle', () => { currentOpen = current.open; });

    const semesters = semesterTable(data);
    const details = h('details', {class: 'lh-card', dataset: {part: 'degree-details'}},
      h('summary', {text: 'Semester and evidence details'}),
      semesters,
      h('p', {class: 'lh-small'}, `Evidence: ${data.source?.kind || 'unknown'} · ${displayDate(data.source?.source_date) || 'date not recorded'}.`),
      data.verification?.credits ? h('p', {class: 'lh-small', text: data.verification.credits}) : null,
      data.verification?.curriculum ? h('p', {class: 'lh-small', text: data.verification.curriculum}) : null);

    replace(root, error ? h('p', {class: 'lh-small', attrs: {role: 'status'}, text: `Showing saved data. ${error}`}) : null,
      hero, credits, h('div', {class: 'lh-two lh-degree-overview'}, next, accountability),
      goal, pace,
      h('div', {class: 'lh-two'}, scenarios, hours),
      gradeCard(data, saveResult, gradeState), passed, recognition, handbook, careerRoadmapSection(), current, details);
  }

  const offStore = store.subscribe((s, prev) => {
    if (shouldRefresh(s.route.view, prev.route.view)) load();
  });
  const onWindowFocus = () => {
    if (store.get().route.view === 'degree') load();
  };
  win.addEventListener('focus', onWindowFocus);
  render();
  load();
  return () => {
    disposed = true;
    disposeCatchup?.();
    disposePaths?.();
    offStore();
    win.removeEventListener('focus', onWindowFocus);
  };
}
