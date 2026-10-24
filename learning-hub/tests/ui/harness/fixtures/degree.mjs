/** Degree fixture: the exact learner-supplied 2026-10-24 position.
 *
 * The real calculation lives in backend/degree_progress.py. This fixture mirrors its
 * public response so the browser test can prove the rendered meaning without reading
 * private app data or making a network request.
 */
const API = '/apps/learning-hub/api';

const passed = [
  {code: 'DLBCSIAW01', title: 'Introduction to Academic Work', credits: 5, status: 'passed',
    semester: 1, grade: 'Passed', score: '', completed_at: '2024-10-30', learning_hub_course_id: ''},
  {code: 'DLBDSEAIS01', title: 'Artificial Intelligence', credits: 5, status: 'passed',
    semester: 1, grade: '2,3', score: '76.6 / 100', completed_at: '2025-08-06', learning_hub_course_id: 'artificial-intelligence'},
  {code: 'DLBDSIPWP01', title: 'Introduction to Programming with Python', credits: 5, status: 'passed',
    semester: 1, grade: '2,3', score: '78.8 / 100', completed_at: '2025-10-31', learning_hub_course_id: 'python'},
  {code: 'DLBCSCW01', title: 'Collaborative Work', credits: 5, status: 'passed',
    semester: 1, grade: '3,0', score: '70 / 100', completed_at: '2026-03-21', learning_hub_course_id: 'communication-business'},
  {code: 'DLBDSCC01', title: 'Cloud Computing', credits: 5, status: 'passed',
    semester: 2, grade: '2,0', score: '82.2 / 100', completed_at: '2026-07-07', learning_hub_course_id: 'cloud-computing'},
];

const enrolled = [
  {code: 'DLBDSMFC01', title: 'Mathematics: Analysis', credits: 5, status: 'enrolled',
    semester: 1, grade: '', score: '', completed_at: null, learning_hub_course_id: 'math-analysis'},
  {code: 'DLBDSSPDS01-01', title: 'Statistics - Probability and Descriptive Statistics', credits: 5, status: 'enrolled',
    semester: 1, grade: '', score: '', completed_at: null, learning_hub_course_id: 'statistics'},
  {code: 'DLBCSIDM01', title: 'Intercultural and Ethical Decision-Making', credits: 5, status: 'enrolled',
    semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: 'interdisciplinary-knowledge'},
];

const pending = [
  {code: 'DLBDSOOFPP01', title: 'Project: Object-Oriented and Functional Programming with Python', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: 'python'},
  {code: 'DLBDSMFLA01', title: 'Mathematics: Linear Algebra', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBDSSIS01', title: 'Statistics - Inferential Statistics', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBSEPCP01_E', title: 'Project: Cloud Programming', credits: 5,
    status: 'pending', semester: 2, grade: '', score: '', completed_at: null, learning_hub_course_id: ''},
  {code: 'DLBAIICV01', title: 'Introduction to Computer Vision', credits: 5,
    status: 'pending', semester: 3, grade: '', score: '', completed_at: null, learning_hub_course_id: 'computer-vision'},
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
    curriculum: 'The first four semesters use the local IU handbook map; later elective choices require individual verification.',
  },
  totals: {
    total_credits: 180, passed_credits: 25, remaining_credits: 155,
    passed_modules: 5, enrolled_modules: 3, pending_modules: 25,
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
  workload: {
    basis: 'planning estimate: 25 and 30 workload hours per ECTS credit',
    remaining_credits: 155,
    at_25_hours_per_credit: {hours: 3875, hours_per_week_needed: 53.2},
    at_30_hours_per_credit: {hours: 4650, hours_per_week_needed: 63.8},
  },
  semesters: [
    {semester: 1, passed_modules: 4, enrolled_modules: 2, pending_modules: 0, passed_credits: 20, planned_credits: 30},
    {semester: 2, passed_modules: 1, enrolled_modules: 1, pending_modules: 4, passed_credits: 5, planned_credits: 30},
    {semester: 3, passed_modules: 0, enrolled_modules: 0, pending_modules: 6, passed_credits: 0, planned_credits: 30},
  ],
  modules: {passed, enrolled, pending},
  later_credits: {
    credits: 60,
    label: 'Specialization, internship, career development, thesis and colloquium; the individual elective selection requires current official verification.',
  },
  next_actions: [
    {kind: 'finish-enrolled', module_code: 'DLBDSMFC01', text: 'Secure Mathematics: Analysis next; it is enrolled but still pending a result.'},
    {kind: 'start-pending', module_code: 'DLBDSOOFPP01', text: 'Then start the Object-Oriented and Functional Programming project.'},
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
      return DEGREE;
    },
  },
];
