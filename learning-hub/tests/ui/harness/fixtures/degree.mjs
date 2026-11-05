/** Degree fixture: the exact learner-supplied 2026-10-24 position.
 *
 * The real calculation lives in backend/degree_progress.py. This fixture mirrors its
 * public response so the browser test can prove the rendered meaning without reading
 * private app data or making a network request.
 */
const API = '/apps/learning-hub/api';

const passed = [
  {code: 'DLBCSIAW', title: 'Introduction to Academic Work', credits: 5, status: 'passed',
    semester: 1, grade: 'Passed', score: '', completed_at: '2024-10-30', learning_hub_course_id: ''},
  {code: 'DLBDSEAIS1', title: 'Artificial Intelligence', credits: 5, status: 'passed',
    semester: 1, grade: '2,3', score: '76.6 / 100', completed_at: '2025-08-06', learning_hub_course_id: 'artificial-intelligence'},
  {code: 'DLBDSIPWP', title: 'Introduction to Programming with Python', credits: 5, status: 'passed',
    semester: 1, grade: '2,3', score: '78.8 / 100', completed_at: '2025-10-31', learning_hub_course_id: 'python'},
  {code: 'DLBCSCW', title: 'Collaborative Work', credits: 5, status: 'passed',
    semester: 1, grade: '3,0', score: '70 / 100', completed_at: '2026-03-21', learning_hub_course_id: 'communication-business'},
  {code: 'DLBDSCC', title: 'Cloud Computing', credits: 5, status: 'passed',
    semester: 2, grade: '2,0', score: '82.2 / 100', completed_at: '2026-07-07', learning_hub_course_id: 'cloud-computing'},
];

const enrolled = [
  {code: 'DLBDSMFC', title: 'Mathematics: Analysis', credits: 5, status: 'enrolled',
    semester: 1, grade: '', score: '', completed_at: null, learning_hub_course_id: 'math-analysis'},
  {code: 'DLBDSSPDS-01', title: 'Statistics: Probability and Descriptive Statistics', credits: 5, status: 'enrolled',
    semester: 1, grade: '', score: '', completed_at: null, learning_hub_course_id: 'statistics'},
  {code: 'DLBCSIDM', title: 'Intercultural and Ethical Decision-Making', credits: 5, status: 'enrolled',
    semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: 'interdisciplinary-knowledge'},
  {code: 'DLBAIICV', title: 'Introduction to Computer Vision', credits: 5, status: 'enrolled',
    semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: 'computer-vision'},
];

const pending = [
  {code: 'DLBDSOOFPP', title: 'Object Oriented and Functional Programming with Python', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: 'python'},
  {code: 'DLBDSMFLA', title: 'Mathematics: Linear Algebra', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSSIS', title: 'Statistics - Inferential Statistics', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBSEPCP_E', title: 'Cloud Programming', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: 'cloud-computing'},
  {code: 'DLBDSMLSL', title: 'Machine Learning - Supervised Learning', credits: 5,
    status: 'pending', semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSMLUSL', title: 'Machine Learning - Unsupervised Learning and Feature Engineering', credits: 5,
    status: 'pending', semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSNNDL', title: 'Neural Nets and Deep Learning', credits: 5,
    status: 'pending', semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBAIPCV', title: 'Project: Computer Vision', credits: 5,
    status: 'pending', semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: 'computer-vision'},
  {code: 'DLBAIIRL', title: 'Introduction to Reinforcement Learning', credits: 5,
    status: 'pending', semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBAIINLP', title: 'Introduction to NLP', credits: 5,
    status: 'pending', semester: 4, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBAIPNLP', title: 'Project: NLP', credits: 5,
    status: 'pending', semester: 4, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBCSIDPITS', title: 'Introduction to Data Protection and Cyber Security', credits: 5,
    status: 'pending', semester: 4, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSDSSE', title: 'Data Science Software Engineering', credits: 5,
    status: 'pending', semester: 4, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSMTP', title: 'Project: From Model to Production', credits: 5,
    status: 'pending', semester: 4, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSSECDS', title: 'Seminar: Ethical Considerations in Data Science', credits: 5,
    status: 'pending', semester: 4, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
];

export const DEGREE = {
  schema_version: 'learning-hub.degree-progress/v1',
  as_of: '2026-10-24',
  program: {
    id: 'iu-baai',
    title: 'B.Sc. Applied Artificial Intelligence',
    code: 'FS-OI-BAAI',
    total_credits: 180,
    start_date: '2025-05-28',
    expected_graduation_date: '2028-03-17',
  },
  source: {kind: 'learner-supplied-transcript', source: 'IU examination results export', source_date: '2026-10-24'},
  verification: {
    credits: 'Only modules explicitly marked passed count toward completed credits.',
    curriculum: 'The supplied IU handbook fixes semesters 1-4 but does not identify the selected semester-5/6 modules or the learner\'s individualized curriculum.',
  },
  totals: {
    total_credits: 180, passed_credits: 25, remaining_credits: 155,
    enrolled_credits: 20, pending_credits: 75, deferred_credits: 0, unknown_credits: 0,
    later_credits: 60, passed_modules: 5, enrolled_modules: 4,
    pending_modules: 15, deferred_modules: 0, unknown_modules: 0,
    credit_ratio: 0.138889, elapsed_days: 514, remaining_days: 510, total_days: 1024,
    elapsed_ratio: 0.501953, pace_gap_ratio: -0.363064, status: 'behind',
  },
  pace: {
    observed: {
      credits_per_day: 0.048638, credits_per_week: 0.340467,
      credits_per_30_days: 1.459144, credits_per_year: 17.752918,
      basis: 'all passed transcript credits from the program start date',
    },
    observed_since_start: {
      credits: 20, credits_per_day: 0.038911, credits_per_week: 0.272374,
      credits_per_30_days: 1.167315, credits_per_year: 14.202335,
      projected_graduation: '2038-01-26',
      basis: 'passed modules completed on or after the program start; excludes pre-start recognition',
    },
    required: {
      credits_per_day: 0.303922, credits_per_week: 2.127451,
      credits_per_30_days: 9.117647, credits_per_year: 110.931373,
      five_credit_modules_per_day: 0.060784, five_credit_modules_per_week: 0.42549,
      five_credit_modules_per_30_days: 1.823529,
      basis: 'remaining passed credits required by the expected graduation date',
    },
    pace_gap_multiple: 6.249,
    projected_graduation_at_observed_pace: '2035-07-15',
  },
  scenarios: {
    scheduled: {
      label: 'Scheduled completion', projected_graduation_date: '2028-03-17',
      condition: 'Only if the remaining 155 credits follow the plan.',
    },
    no_planned_change: {
      label: 'No planned change', basis: 'Continues the average credited pace since programme start.',
      projected_graduation_date: '2035-07-15', days_after_expected: 2676,
      projected_graduation_excluding_prestart: '2038-01-26',
      days_after_expected_excluding_prestart: 3602,
      warning: 'This is a deterrent projection from the old pace, not a proposed plan.',
    },
    paused: {
      label: 'No further credit', projected_graduation_date: null,
      condition: 'No graduation date can be projected while credit remains at its current total.',
    },
  },
  workload: {
    basis: 'planning estimate: 25 and 30 workload hours per ECTS credit',
    remaining_credits: 155,
    at_25_hours_per_credit: {hours: 3875, hours_per_week_needed: 53.2},
    at_30_hours_per_credit: {hours: 4650, hours_per_week_needed: 63.8},
    required_time: {
      basis: 'planning estimate: 25-30 workload hours per ECTS credit, spread evenly over the remaining days',
      periods: {
        day: {calendar_days: 1, at_25_minutes: 456, at_30_minutes: 547},
        week: {calendar_days: 7, at_25_minutes: 3191, at_30_minutes: 3829},
        '30_days': {calendar_days: 30, at_25_minutes: 13676, at_30_minutes: 16412},
        year: {calendar_days: 365, at_25_minutes: 166397, at_30_minutes: 199676},
      },
    },
  },
  semesters: [
    {semester: 1, passed_modules: 4, enrolled_modules: 2, pending_modules: 0, deferred_modules: 0, unknown_modules: 0, passed_credits: 20, planned_credits: 30},
    {semester: 2, passed_modules: 1, enrolled_modules: 1, pending_modules: 4, deferred_modules: 0, unknown_modules: 0, passed_credits: 5, planned_credits: 30},
    {semester: 3, passed_modules: 0, enrolled_modules: 1, pending_modules: 5, deferred_modules: 0, unknown_modules: 0, passed_credits: 0, planned_credits: 30},
    {semester: 4, passed_modules: 0, enrolled_modules: 0, pending_modules: 6, deferred_modules: 0, unknown_modules: 0, passed_credits: 0, planned_credits: 30},
  ],
  modules: {passed, enrolled, pending, deferred: [], unknown: []},
  available_modules: [pending[0], pending[1]],
  recognitions: [{
    code: 'DLBIAWITT', title: 'Introduction to Academic Work for IT and Technology',
    satisfies: ['DLBCSIAW'], status: 'recognized-equivalent', credits_applied: 0,
    evidence: 'Owner-supplied transcript and explanation',
    note: 'Not separately evaluated. It satisfies the Academic Work requirement through the passed DLBCSIAW module and adds no duplicate credit.',
  }],
  handbook: {
    state: 'ready', title: 'Module Handbook - Bachelor of Science Applied Artificial Intelligence',
    as_of: '2024-04-23', page_count: 551,
    catalog: {semester_groups: {1: ['DLBCSIAW'], 2: ['DLBDSMFLA'], 3: ['DLBDSMLSL'], 4: ['DLBAIINLP'],
      5: ['A','B','C','D','E','F','G','H','I','J','K','L','M'],
      6: ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U']}},
  },
  plan_completeness: {
    fixed_core_modules: 24, fixed_core_credits: 120, later_credit_selection_known: false,
    note: 'The supplied handbook identifies the core and catalog options but not the individual semester-5/6 selection.',
  },
  later_credits: {
    credits: 60,
    label: 'Semester 5-6 specialization, language/Studium Generale, internship, career development and thesis choices. The supplied handbook lists options but does not identify the individual selected curriculum.',
  },
  next_actions: [
    {kind: 'finish-enrolled', module_code: 'DLBDSMFC', text: 'Secure Mathematics: Analysis next; it is enrolled but still pending a result.'},
    {kind: 'start-pending', module_code: 'DLBDSOOFPP', text: 'Then start Object Oriented and Functional Programming with Python.'},
    {kind: 'log-session', text: 'Start one focus session today so the pace uses observed work, not intentions.'},
  ],
};

export const STUDY = {
  server_now: '2026-10-24T12:00:00Z',
  totals: {
    today_minutes: 45, week_minutes: 240, month_minutes: 900, year_minutes: 3000,
    all_time_minutes: 3000, completed_sessions: 23, study_days: {day: 1, week: 4, month: 18, year: 120},
    current_streak_days: 6, study_today: true, last_study_date: '2026-10-24',
  },
  prefs: {daily_goal_minutes: 90},
  daily_goal: {
    target_minutes: 90, progress_minutes: 45, progress_ratio: 0.5,
    remaining_minutes: 45, needs_checkin: true, window: 'today',
  },
};

function zeroStudy() {
  const target = STUDY.daily_goal.target_minutes;
  return {
    ...STUDY,
    totals: {
      ...STUDY.totals,
      today_minutes: 0, week_minutes: 0, month_minutes: 0, year_minutes: 0,
      all_time_minutes: 0, completed_sessions: 0,
      study_days: {day: 0, week: 0, month: 0, year: 0},
      current_streak_days: 0, study_today: false, last_study_date: null,
    },
    daily_goal: {
      ...STUDY.daily_goal, progress_minutes: 0, progress_ratio: 0,
      remaining_minutes: target, needs_checkin: true,
    },
  };
}

function deferredDegree() {
  const deferred = {...pending[1], status: 'deferred'};
  return {
    ...DEGREE,
    totals: {
      ...DEGREE.totals,
      pending_modules: 14, deferred_modules: 1,
      pending_credits: 70, deferred_credits: 5,
    },
    semesters: DEGREE.semesters.map(row => row.semester === 2
      ? {...row, pending_modules: 3, deferred_modules: 1}
      : row),
    modules: {
      ...DEGREE.modules,
      pending: pending.filter(module => module.code !== deferred.code),
      deferred: [deferred],
    },
  };
}

export function assessmentDegree() {
  const assessment = {
    state: 'awaiting-correction',
    title: 'Turnitin - Submission - November 2026 - Abgabe November',
    submitted_at: '2026-11-05T22:02:00+01:00',
    due_at: '2026-11-30T23:59:00+01:00',
    marks_available_at: '2027-01-11T00:00:00+01:00',
    submission_reference: '3081242849',
    source: 'IU MyCampus / Turnitin digital receipt',
  };
  return {
    ...DEGREE,
    modules: {
      ...DEGREE.modules,
      enrolled: DEGREE.modules.enrolled.map(module =>
        module.code === 'DLBCSIDM' ? {...module, assessment} : module),
    },
    next_actions: [
      {kind: 'await-assessment', module_code: 'DLBCSIDM',
        text: 'Intercultural and Ethical Decision-Making is submitted and awaiting correction; marks are expected by 2027-01-11.'},
      ...DEGREE.next_actions.slice(1),
    ],
  };
}

function fail() {
  const e = new Error('HTTP 503: degree fixture unavailable');
  e.status = 503;
  throw e;
}

export const name = 'degree';
export const routes = [
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/study/summary$`),
    handle: () => {
      if (window.__lhHarness?.summaryFail) fail();
      if (window.__lhHarness?.summaryZero) return zeroStudy();
      if (window.__lhHarness?.summaryNoGoal) return {...STUDY, prefs: {daily_goal_minutes: null},
        daily_goal: {target_minutes: null, progress_minutes: 45, progress_ratio: null,
          remaining_minutes: null, needs_checkin: null, window: 'today'}};
      return STUDY;
    },
  },
  {
    method: 'POST',
    pattern: new RegExp(`^${API}/study/prefs$`),
    handle: (m, body) => {
      const target = Number(body?.daily_goal_minutes);
      STUDY.prefs.daily_goal_minutes = target;
      STUDY.daily_goal = {
        target_minutes: target, progress_minutes: STUDY.totals.today_minutes,
        progress_ratio: STUDY.totals.today_minutes / target,
        remaining_minutes: Math.max(target - STUDY.totals.today_minutes, 0),
        needs_checkin: STUDY.totals.today_minutes < target, window: 'today',
      };
      return {prefs: {...STUDY.prefs}};
    },
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/study/degree$`),
    handle: () => {
      if (window.__lhHarness?.degreeFail) fail();
      if (window.__lhHarness?.degreeAssessment) return assessmentDegree();
      return window.__lhHarness?.degreeDeferred ? deferredDegree() : DEGREE;
    },
  },
];
