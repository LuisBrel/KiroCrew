/** German A1-to-B2 planning metric.
 *
 * Mirrors backend/german_pace.py. The workload is a planning range, and the
 * recorded timer total is zero for the current learner. Tests may set
 * window.__lhHarness.germanFail, germanHang or germanGuideUnavailable.
 */
const API = '/apps/learning-hub/api';

export const GERMAN_B2 = {
  schema_version: 'learning-hub.german-b2-pace/v1',
  course_id: 'german',
  course_title: 'German A1 to B2',
  target_level: 'B2',
  state: 'ready',
  as_of: '2026-10-25',
  planning: {
    teaching_unit_minutes: 45,
    cumulative_teaching_units: {min: 600, max: 800},
    total_minutes: {min: 27000, max: 36000},
    recorded_residual_minutes: {min: 27000, max: 36000},
    basis: 'Approx. 600-800 cumulative 45-minute teaching units to B2; planning estimate only.',
  },
  recorded: {
    all_time_minutes: 0,
    last_7_days_minutes: 0,
    last_30_days_minutes: 0,
    completed_sessions: 0,
    method: 'explicit focus timer only',
  },
  current_rate: {window_days: 30, minutes_per_day: 0, state: 'no-recent-study'},
  eta_at_current_rate: {
    state: 'no-recent-study', minutes_per_day: 0,
    min_days: null, max_days: null, min_date: null, max_date: null,
  },
  daily_goal: {
    minutes: 60,
    eta: {
      state: 'estimated', minutes_per_day: 60,
      min_days: 450, max_days: 600,
      min_date: '2028-01-18', max_date: '2028-06-17',
    },
  },
  cefr_evidence: {
    verified_level: null,
    state: 'not-recorded',
    detail: 'No evidence-backed CEFR level is recorded',
  },
  guide: {
    state: 'ready',
    title: 'German A1 to B2',
    units: 25,
    sections: 48,
    system_units: 1,
    levels: [
      {level: 'A1', units: 6, sections: 12, unit_from: 2, unit_to: 7},
      {level: 'A2', units: 6, sections: 11, unit_from: 8, unit_to: 13},
      {level: 'B1', units: 6, sections: 11, unit_from: 14, unit_to: 19},
      {level: 'B2', units: 6, sections: 11, unit_from: 20, unit_to: 25},
    ],
  },
  caveat: 'Recorded hours and guide completion do not prove a CEFR level.',
};

function failure() {
  const error = new Error('HTTP 503: German B2 fixture unavailable');
  error.status = 503;
  throw error;
}

export const name = 'german-b2';
export const routes = [
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/study/german-b2$`),
    handle: () => {
      if (window.__lhHarness?.germanFail) failure();
      if (window.__lhHarness?.germanHang) return new Promise(() => {});
      if (window.__lhHarness?.germanGuideUnavailable) {
        return {...GERMAN_B2, guide: {state: 'unavailable', units: 0, sections: 0, levels: []}};
      }
      return window.__lhHarness?.german || GERMAN_B2;
    },
  },
];
