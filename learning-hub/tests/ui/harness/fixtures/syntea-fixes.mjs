/** Fixture for regression tests covering:
 *  1) Degree-passed course status ('passed') in Choose a Course picker.
 *  2) Server-side section & unit completion persistence (completed_sections.json simulation).
 *  3) Syntea & Exam Qs tab loading & filtering without stalling on Loading...
 */
import {COURSES} from './shell.mjs';

const API = '/apps/learning-hub/api';
const SERVER_MOCK_KEY = '__fixture_server_done_math_analysis__';

export function readServerDone() {
  try {
    const raw = globalThis.sessionStorage?.getItem(SERVER_MOCK_KEY);
    if (!raw) return new Set(['sec-1-1', 'sec-1-2']);
    const arr = JSON.parse(raw);
    return new Set(Array.isArray(arr) ? arr : []);
  } catch {
    return new Set(['sec-1-1', 'sec-1-2']);
  }
}

function writeServerDone(set) {
  try {
    globalThis.sessionStorage?.setItem(SERVER_MOCK_KEY, JSON.stringify(Array.from(set)));
  } catch { /* ignore */ }
}

const BASE_MATH_UNITS = [
  {id: 'unit-1', number: '1', title: 'Sequences and series', sections: [
    {id: 'sec-1-1', number: '1.1', title: 'Sequences and limits'},
    {id: 'sec-1-2', number: '1.2', title: 'Series: Definition and Convergence'},
    {id: 'sec-1-3', number: '1.3', title: 'Convergence tests'},
    {id: 'sec-1-4', number: '1.4', title: 'Power series'}]},
  {id: 'unit-2', number: '2', title: 'Continuity', sections: [
    {id: 'sec-2-1', number: '2.1', title: 'Limits of functions'},
    {id: 'sec-2-2', number: '2.2', title: 'Continuous functions'},
    {id: 'sec-2-3', number: '2.3', title: 'Intermediate value theorem'}]},
];

const SYNTEA_OVERVIEW = {
  course: 'math-analysis',
  has_syntea_data: true,
  counts: {total: 25, mcq: 20, open_ended: 5, mock_exam: 18, cycle_quiz: 7},
  meta: {total_runs: {mock_exam: 14, cycle_quiz: 10}, saturation: {mock_exam_runs: 14, mock_exam_unique_questions: 42, cycle_quiz_runs: 10}},
  units: [
    {
      unit_id: 'Unit 1',
      question_count: 24,
      mock_exam_questions: 13,
      cycle_quiz_questions: 11,
      exam_weight_pct: 96,
      avg_difficulty: 0.58,
      open_ended_count: 6,
    },
  ],
  sections: [
    {
      guide_section_number: '1.3',
      guide_section_title: 'Convergence tests',
      coursebook_section: 'Unit 1.3 Ratio & Root Tests',
      page_refs: [24, 27],
      question_count: 24,
      mcq_count: 18,
      open_ended_count: 6,
      mock_exam_count: 13,
      cycle_quiz_count: 11,
      exam_weight_pct: 28.5,
      radio_podcasts: [
        {
          episode_number: 1,
          unit_number: 1,
          cycle_number: 3,
          coursebook_cycle: '1.3',
          cycle_title: 'Convergence tests',
          title: 'Ratio and Root Tests Demystified',
          duration_seconds: 540,
          turn_count: 4,
          guide_section_number: '1.3',
          key_insights: [
            'The Ratio Test evaluates L = lim |a_{n+1}/a_n|; if L < 1 the series converges absolutely, if L > 1 it diverges, and L = 1 is inconclusive.',
          ],
          highlights: [
            {
              turn_index: 1,
              speaker: 'Guest',
              time_sec: 72,
              text: 'The Ratio Test evaluates L = lim |a_{n+1}/a_n|; if L < 1 the series converges absolutely, if L > 1 it diverges, and L = 1 is inconclusive.',
              matched_terms: ['Ratio Test', 'converges'],
            },
          ],
        },
      ],
    },
  ],
};

const PODCAST_EPISODE_1 = {
  episode_number: 1,
  coursebook_cycle: '1.3',
  cycle_title: 'Convergence tests',
  title: 'Ratio and Root Tests Demystified',
  duration_seconds: 540,
  turn_count: 4,
  turns: [
    {turn_index: 0, speaker: 'Host', time_sec: 12, text: 'Welcome back to Radio Syntea for Cycle 1.3.', is_key: false, matched_terms: []},
    {turn_index: 1, speaker: 'Guest', time_sec: 72, text: 'The Ratio Test evaluates L = lim |a_{n+1}/a_n|; if L < 1 the series converges absolutely, if L > 1 it diverges, and L = 1 is inconclusive.', is_key: true, matched_terms: ['Ratio Test', 'converges']},
    {turn_index: 2, speaker: 'Host', time_sec: 145, text: 'What happens when L = 1 for the harmonic series?', is_key: false, matched_terms: []},
    {turn_index: 3, speaker: 'Guest', time_sec: 162, text: 'When L = 1 the Ratio Test cannot decide, so you must switch to the Comparison Test or Integral Test.', is_key: true, matched_terms: ['Ratio Test', 'Comparison Test']},
  ],
};

const SYNTEA_MATERIALS = {
  course_id: 'math-analysis',
  files: [
    {
      relpath: 'evaluation_and_portfolio/Guidelines_Portfolio.pdf',
      filename: 'Guidelines_Portfolio.pdf',
      title: 'Portfolio Guidelines (Tasks & Requirements)',
      category: 'portfolio',
      ext: 'PDF',
      mime: 'application/pdf',
      size_bytes: 134748,
    },
    {
      relpath: '03_Practice_Exam.pdf',
      filename: '03_Practice_Exam.pdf',
      title: 'Official Practice Exam',
      category: 'exam',
      ext: 'PDF',
      mime: 'application/pdf',
      size_bytes: 920410,
    },
  ],
};

const EXTRA_SYNTEA_QUESTIONS = Array.from({length: 22}, (_, i) => {
  const n = i + 4;
  const isOe = i % 5 === 0;
  return {
    question_id: `syn-q${n}`,
    question_type: isOe ? 'open_ended' : 'mcq',
    source_modes: i % 2 === 0 ? ['mock_exam'] : ['cycle_quiz'],
    unit: 'Unit 1',
    guide_section_number: '1.3',
    guide_section_title: 'Convergence tests',
    coursebook_section: 'Unit 1.3 Convergence Tests',
    page_refs: [25, 29],
    guide_formula_name: i % 3 === 0 ? 'Ratio test' : 'Root test',
    highlight_query: i % 3 === 0 ? 'ratio test' : 'series convergence',
    where_to_find: 'Course Book §1.3 (pp. 25–29)',
    stem: `Sample convergence check question #${n} on series tail bounds.`,
    ...(isOe
      ? {
          open_ended_rubric: {
            desired_output_hint: 'Apply root/ratio threshold against 1.',
            answer_format_blueprint: '1) Form ratio\n2) Compute limit\n3) Compare to 1',
            what_to_include: ['Compute limit L', 'State conclusion against 1'],
            what_to_avoid: ['Forgetting L = 1 is inconclusive'],
            common_fail_traps: [],
            model_answer: 'Evaluate L and conclude convergence if L < 1.',
          },
        }
      : {
          options: ['Converges absolutely', 'Diverges', 'Inconclusive', 'Oscillates boundedly'],
          correct_answer: 'Converges absolutely',
          explanation: 'By comparison with a convergent geometric series..',
        }),
    appearance_count: i === 0 ? 12 : (i === 1 ? 1 : 2),
    frequency_rate: i === 0 ? 0.86 : 0.14,
    difficulty_tier: i % 3 === 0 ? 'hard' : 'medium',
    difficulty_score: i % 3 === 0 ? 0.8 : 0.45,
    max_points: isOe ? 6 : 3,
  };
});

const SYNTEA_QUESTIONS = [
  {
    question_id: 'syn-q1',
    question_type: 'mcq',
    source_modes: ['mock_exam'],
    unit: 'Unit 1',
    guide_section_number: '1.3',
    guide_section_title: 'Convergence tests',
    coursebook_section: 'Unit 1.3 Ratio & Root Tests',
    page_refs: [24, 27],
    guide_formula_name: 'Ratio test',
    highlight_query: 'ratio test',
    where_to_find: 'Course Book §1.3 (pp. 24–27)',
    stem: 'For an infinite series ∑ a_n with a_n > 0 and lim |a_{n+1}/a_n| = L, when does the Ratio Test guarantee absolute convergence?',
    options: ['L < 1', 'L = 1', 'L > 1', 'Only when a_n is constant'],
    correct_answer: 'L < 1',
    explanation: 'The ratio test concludes convergence when L < 1, divergence when L > 1, and is inconclusive when L = 1.',
    appearance_count: 5,
    frequency_rate: 0.36,
    difficulty_tier: 'medium',
    difficulty_score: 0.5,
    max_points: 3,
  },
  {
    question_id: 'syn-q2',
    question_type: 'open_ended',
    source_modes: ['mock_exam', 'cycle_quiz'],
    unit: 'Unit 1',
    guide_section_number: '1.3',
    guide_section_title: 'Convergence tests',
    coursebook_section: 'Unit 1.3 Convergence Tests',
    page_refs: [25],
    guide_formula_name: 'Comparison test',
    highlight_query: 'Convergence tests',
    where_to_find: 'Course Book §1.3 (p. 25)',
    stem: 'Explain the steps to test ∑ n / 2^n for convergence using the Ratio Test.',
    appearance_count: 3,
    frequency_rate: 0.21,
    difficulty_tier: 'hard',
    difficulty_score: 0.85,
    max_points: 6,
    open_ended_rubric: {
      desired_output_hint: 'Compute L = lim |a_{n+1}/a_n| and compare L to 1.',
      answer_format_blueprint: '1) Ratio L\n2) Simplify (n+1)/(2n)\n3) Limit 1/2\n4) Conclude < 1 => converges',
      what_to_include: ['Compute L = 1/2', 'State L < 1 implies convergence'],
      what_to_avoid: ['Stopping at L = 1/2 without concluding convergence'],
      common_fail_traps: [],
      model_answer: 'L = lim ((n+1)/2^(n+1)) / (n/2^n) = 1/2 < 1, so the series converges.',
    },
  },
  ...EXTRA_SYNTEA_QUESTIONS,
  {
    question_id: 'syn-q3',
    question_type: 'mcq',
    source_modes: ['cycle_quiz'],
    unit: 'Unit 2',
    guide_section_number: '2.1',
    guide_section_title: 'Limits of functions',
    coursebook_section: 'Unit 2.1 Epsilon-Delta Limits',
    page_refs: [40],
    guide_formula_name: 'Limit uniqueness',
    highlight_query: 'limit',
    where_to_find: 'Course Book §2.1 (p. 40)',
    stem: 'If left-hand and right-hand limits at x_0 disagree, what is true about lim_{x->x_0} f(x)?',
    options: ['It does not exist', 'It equals the average', 'It equals f(x_0)', 'It equals zero'],
    correct_answer: 'It does not exist',
    explanation: 'Both one-sided limits must exist and agree.',
    appearance_count: 2,
    frequency_rate: 0.2,
    difficulty_tier: 'easy',
    difficulty_score: 0.25,
    max_points: 3,
  },
];

function outlineFor(courseId) {
  const doneSet = courseId === 'math-analysis' ? readServerDone() : new Set();
  const units = BASE_MATH_UNITS.map(u => ({
    ...u,
    sections: u.sections.map(s => ({...s, done: doneSet.has(s.id)})),
  }));
  return {course_id: courseId, units};
}

export const name = 'syntea-fixes';
export const routes = [
  {
    method: 'POST',
    pattern: new RegExp(`^${API}/render$`),
    handle: (_m, body) => {
      const renderInline = txt => {
        let out = String(txt ?? '')
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;');
        out = out.replace(/\$([^$\n]+)\$/g, (_, tex) => `<math xmlns="http://www.w3.org/1998/Math/MathML"><mrow><mi>${tex}</mi></mrow></math>`);
        const paras = out.split(/\n{2,}/).map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');
        return {html: paras || `<p>${out}</p>`, engine: 'markdown', truncated: false};
      };
      if (Array.isArray(body?.items)) {
        return {
          items: body.items.map(it => ({id: it.id, chars: String(it.text || '').length, ...renderInline(it.text)})),
        };
      }
      return {chars: String(body?.text || '').length, ...renderInline(body?.text)};
    },
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses$`),
    handle: () => {
      const done = readServerDone();
      const base = COURSES.map(c => c.id === 'math-analysis'
        ? {...c, sections_done: done.size, sections_total: 7}
        : c);
      return {
        courses: [
          ...base,
          {
            id: 'computer-vision',
            title: 'Computer Vision',
            status: 'completed',
            degree_status: 'passed',
            degree_grade: '3,7',
            degree_score: 60,
            degree_completed_at: '2026-11-16',
            degree_module_title: 'Computer Vision (DLBAIICV)',
            sections_done: 0,
            sections_total: 16,
            study: {this_week_minutes: 0},
          },
        ],
      };
    },
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/outline$`),
    handle: m => outlineFor(decodeURIComponent(m[1])),
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/study/([^/?]+)$`),
    handle: m => {
      const sid = decodeURIComponent(m[2]);
      return {
        state: 'ready',
        source: 'guide',
        section: {id: sid, number: sid === 'sec-1-3' ? '1.3' : '1.1', title: 'Convergence tests', priority: 'high'},
        html: '<article><h2>Convergence tests</h2><p>The ratio test evaluates L = lim |a_{n+1}/a_n| for infinite series convergence.</p></article>',
        glossary: {},
      };
    },
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/done-sections$`),
    handle: m => {
      const cid = decodeURIComponent(m[1]);
      const set = cid === 'math-analysis' ? readServerDone() : new Set();
      return {course: cid, section_ids: Array.from(set), done_ticks: set.size};
    },
  },
  {
    method: 'POST',
    pattern: new RegExp(`^${API}/courses/([^/]+)/done-sections$`),
    handle: (m, body) => {
      const cid = decodeURIComponent(m[1]);
      const set = cid === 'math-analysis' ? readServerDone() : new Set();
      const ids = Array.isArray(body?.section_ids) ? body.section_ids : [];
      const done = body?.done !== false;
      for (const sid of ids) {
        if (done) set.add(String(sid));
        else set.delete(String(sid));
      }
      if (cid === 'math-analysis') writeServerDone(set);
      return {
        course: cid,
        section_ids: Array.from(set),
        done_ticks: set.size,
        sections_done: set.size,
        sections_total: 7,
      };
    },
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/exam-prep/overview$`),
    handle: () => SYNTEA_OVERVIEW,
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/exam-prep/questions(?:\\?(.*))?$`),
    handle: m => {
      const qs = new URLSearchParams(m[2] || '');
      const sec = qs.get('section') || '';
      const unit = qs.get('unit') || '';
      let list = SYNTEA_QUESTIONS;
      if (sec) list = list.filter(q => String(q.guide_section_number) === sec);
      if (unit) list = list.filter(q => String(q.unit).toLowerCase() === unit.toLowerCase());
      return {course: 'math-analysis', total: list.length, questions: list};
    },
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/exam-prep/podcasts/1$`),
    handle: () => PODCAST_EPISODE_1,
  },
  {
    method: 'GET',
    pattern: new RegExp(`^${API}/courses/([^/]+)/exam-prep/materials$`),
    handle: () => SYNTEA_MATERIALS,
  },
];
