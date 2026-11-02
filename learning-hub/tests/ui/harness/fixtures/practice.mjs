/** C2 fixtures: practice sets and card reviews, weak areas and proposals, the study
 * timer and summary, content makers and jobs, the library, owner reviews and
 * publication. Shapes follow the real backend (B1 practice/tutor_engine, B2 content.api,
 * study_routes, reviews, media, publication_routes). Mutable per page. Tests tune it
 * with window.__lhPractice = {backends: {...}, guide: 'ready'|'not-available', fail: [...],
 * timer: 'idle'|'running'|'foreign', clipboard: true|false} before load. */
const API = '/apps/learning-hub/api';
const GW = '/api/apps/learning-hub';
export const name = 'practice';
const cfg = () => (typeof window !== 'undefined' && window.__lhPractice) || {};

/** Deterministic hex ids: the real ones are sha256-based. */
export function hex(seed, n = 20) {
  let a = 2166136261, out = '';
  for (let round = 0; out.length < n; round += 1) {
    for (const ch of `${seed}#${round}`) { a ^= ch.charCodeAt(0); a = Math.imul(a, 16777619) >>> 0; }
    out += a.toString(16).padStart(8, '0');
  }
  return out.slice(0, n);
}
const card = item => `c-${hex('card|' + item)}`;
const NOW = '2026-10-01T10:00:00Z';

/* Guide outline: B1 ids (u1, s-1-1) that differ from the shell's (unit-1, sec-1-1), so
 * the view must match by title ("1.1 Sequences and limits" = "Sequences and limits"). */
export const GUIDE = [
  {id: 'u1', number: 1, title: 'Unit 1: Sequences and series', scope: 'unit:u1', quiz: 8, flashcards: 12, sections: [
    {id: 's-1-1', number: '1.1', title: '1.1 Sequences and limits', scope: 'section:s-1-1', quiz: 2, flashcards: 3},
    {id: 's-1-2', number: '1.2', title: '1.2 Series: Definition and Convergence', scope: 'section:s-1-2', quiz: 2, flashcards: 3},
    {id: 's-1-3', number: '1.3', title: '1.3 Convergence tests', scope: 'section:s-1-3', quiz: 3, flashcards: 4},
    {id: 's-1-4', number: '1.4', title: '1.4 Power series', scope: 'section:s-1-4', quiz: 1, flashcards: 0}]},
  {id: 'u2', number: 2, title: 'Unit 2: Continuity', scope: 'unit:u2', quiz: 0, flashcards: 0, sections: [
    {id: 's-2-1', number: '2.1', title: '2.1 Limits of functions', scope: 'section:s-2-1', quiz: 0, flashcards: 0}]},
];

const QUIZ_ITEMS = {
  'section:s-1-3': [
    {item_id: '/units/0/sections/2/recall_questions/0', prompt: 'Which test compares a series with a geometric series of ratio $q$?',
      answer: 'The ratio test: if $\\lim |a_{n+1}/a_n| = q < 1$, the series converges absolutely.', choices: ['Ratio test', 'Integral test', 'Leibniz test'], correct: 0, topic_id: 'sec-1-3'},
    {item_id: '/units/0/sections/2/recall_questions/1', prompt: 'State the root test in one sentence.', answer: 'If $\\limsup \\sqrt[n]{|a_n|} < 1$ the series converges absolutely; if it is $> 1$ it diverges.',
      hint: 'It looks at the n-th root of the terms.', topic_id: 'sec-1-3'},
    {item_id: '/units/0/sections/2/self_test/0', prompt: 'Does $\\sum 1/n^2$ converge?', answer: 'Yes, it is a p-series with p = 2 > 1.', choices: ['Yes', 'No'], correct: 0, topic_id: 'sec-1-3'},
  ],
};
const CARD_ITEMS = {
  'section:s-1-3': [
    {item_id: '/units/0/sections/2/definitions/0', prompt: 'Absolute convergence', answer: '$\\sum |a_n|$ converges.', topic_id: 'sec-1-3'},
    {item_id: '/units/0/sections/2/definitions/1', prompt: 'Ratio test', answer: '$\\lim |a_{n+1}/a_n| < 1$ implies absolute convergence.', topic_id: 'sec-1-3'},
    {item_id: '/units/0/sections/2/recall_questions/0', prompt: 'Which test compares a series with a geometric series?', answer: 'The ratio test.', topic_id: 'sec-1-3'},
    {item_id: '/units/0/sections/2/definitions/2', prompt: 'Leibniz test', answer: 'An alternating series with terms falling to 0 converges.', topic_id: 'sec-1-3'},
  ],
};
for (const items of [...Object.values(QUIZ_ITEMS), ...Object.values(CARD_ITEMS)]) for (const i of items) i.card_id = card(i.item_id);

export const state = {
  sets: [],
  reviews: [],
  posts: [],
  proposals: [
    {proposal_id: 'tp-' + hex('p1', 16), type: 'misconception-fix', course_id: 'math-analysis', topic_id: 'sec-1-2', topic_title: 'Series: Definition and Convergence',
      date: '2026-10-01', created_at: NOW, label: 'weak', score: 0.61, status: 'open', mastery_certified: false,
      why: 'open misconception: Mixes up a_n -> 0 with convergence of the series. Score 0.61, label weak.',
      why_terms: {miss_rate: 0.83, stage_gap: 1, open_items: 1}, evidence_ids: ['attempt-1'],
      action: {practice_scope: 'section:s-1-2', misconception_id: 'focus-1', description: 'Mixes up a_n -> 0 with convergence of the series.'}},
    {proposal_id: 'tp-' + hex('p2', 16), type: 'retrieval-drill', course_id: 'math-analysis', topic_id: 'sec-1-3', topic_title: 'Convergence tests',
      date: '2026-10-01', created_at: NOW, label: 'watch', score: 0.34, status: 'open', mastery_certified: false,
      why: 'score 0.34 (watch). Score 0.34, label watch. miss rate 0.50 (1 fail of the last 2 scored)',
      why_terms: {miss_rate: 0.5, staleness: 0.43}, evidence_ids: [], action: {practice_scope: 'section:s-1-3', questions: 3}},
  ],
  timer: null,
  prefs: {schema_version: 1, weekly_goal_minutes: 180, monthly_goal_minutes: null, plan_minutes_per_topic: null, preset_id: null,
    custom_focus_minutes: null, custom_break_minutes: null, reminder: {enabled: false, time_of_day: null, days: [], note: ''}, updated_at: null},
  reflections: [],
  artifactReviews: new Map([['artifact-' + hex('a2', 24), {decision: 'reviewed', by: 'owner', at: NOW}]]),
  media: [{id: 'geometric-series-intro', course_id: 'math-analysis', title: 'Geometric series, visually', status: 'candidate'}],
  libraryResources: cfg().libraryResources ? [...cfg().libraryResources] : [],
  studyLoop: null,
  jobs: [],
  publications: [],
};

export const TOPICS = [
  {id: 'sec-1-1', title: 'Sequences and limits'}, {id: 'sec-1-2', title: 'Series: Definition and Convergence'},
  {id: 'sec-1-3', title: 'Convergence tests'}, {id: 'sec-1-4', title: 'Power series'}, {id: 'sec-2-1', title: 'Limits of functions'},
];

export function mathDetail() {
  return {
    course: {id: 'math-analysis', title: 'Mathematics: Analysis', topics: TOPICS},
    progress: {active_topic_id: 'sec-1-3', next_action: 'Try the ratio test on sec-1-3.', struggles: ['Telescoping sums take me long.'],
      review_topics: ['Geometric series with a negative ratio'], reported_mastery: [],
      attempts: [{id: 'attempt-' + hex('t1', 12), topic_id: 'sec-1-3', result: 'partial', learner_output: 'I used the ratio test but forgot the absolute value.', confirmed: false}]},
    study: {this_week_minutes: 142, all_time_minutes: 610}, topics: {}, sources: [],
    sessions: [
      {id: 'session-' + hex('se1', 12), topic_id: 'sec-1-2', title: 'Series basics', started_at: '2026-09-28T17:00:00Z', checkpoints: [{created_at: '2026-09-28T18:00:00Z', exact_next_action: 'Revisit the divergence test.', notes: ''}]},
      {id: 'session-' + hex('se2', 12), topic_id: 'sec-1-3', title: 'Continue learning', started_at: '2026-09-30T17:00:00Z', checkpoints: []}],
    artifacts: [
      {id: 'artifact-' + hex('a1', 24), kind: 'retrieval', title: 'Why the terms must go to zero', topic_id: 'sec-1-2', question: 'Why must a_n go to 0?', answer: 'Because S_n - S_{n-1} = a_n.'},
      {id: 'artifact-' + hex('a2', 24), kind: 'worked-steps', title: 'Sum of 3 + 3/4 + 3/16 + ...', given: 'a = 3, r = 1/4', required: 'the sum', steps: [{formula: 'S = a/(1-r)', why: 'geometric'}], answer: '4'},
    ],
  };
}

export const BACKENDS = {
  narration: {engine: 'macos-say', state: 'ready', detail: 'macOS say and ffmpeg are available', fix: null},
  podcast: {engine: 'macos-say', state: 'not-configured', detail: 'Pick two different voices for the podcast', fix: 'Set podcast.voice_a and podcast.voice_b in data/content/config.json'},
  image: {engine: 'qwen-image', state: 'not-configured', detail: 'No image model is set yet', fix: 'content.image.model_id'},
  'narrated-slides': {engine: 'ffmpeg-slides', state: 'not-installed', detail: 'ffmpeg is not on PATH', fix: 'brew install ffmpeg'},
  variant: {engine: 'tutor', state: 'ready', detail: 'Your tutor writes variants', fix: null},
};

export const SCRIPTS = [
  {script_id: 'cs-' + hex('s1', 24), course_id: 'math-analysis', kind: 'narration', title: 'Convergence tests read aloud', language: 'en', created_at: NOW, sha256: hex('s1', 64)},
  {script_id: 'cs-' + hex('s2', 24), course_id: 'math-analysis', kind: 'podcast', title: 'Why 1 + 1/2 + 1/4 + ... adds up to 2', language: 'en', created_at: NOW, sha256: hex('s2', 64)},
];
state.jobs.push(
  {job_id: 'cg-' + hex('j1', 24), backend: 'podcast', kind: 'podcast', course_id: 'math-analysis', script_id: SCRIPTS[1].script_id, status: 'completed',
    created_at: NOW, updated_at: NOW, deadline: 0, outputs: {audio: 'math-analysis/x/podcast.wav', subtitles: 'math-analysis/x/podcast.vtt', transcript: 'math-analysis/x/transcript.md'},
    sha256: {}, review: 'candidate', error: null, label: 'Candidate - check it against your sources before relying on it.',
    transcript: 'A: So the sum keeps growing but never passes 2?\nB: Right. Each step closes half of the gap that is left.'},
  {job_id: 'cg-' + hex('j2', 24), backend: 'image', kind: 'image-brief', course_id: 'math-analysis', script_id: null, status: 'completed',
    created_at: NOW, updated_at: NOW, deadline: 0, outputs: {image: 'math-analysis/y/image.png'}, sha256: {}, review: 'reviewed', error: null,
    alt: 'Partial sums shown as bars that close half of the remaining gap each time.', files: {image: {url: '../../../ui/icon.svg'}}});

// A silent deck, only when a test asks for one: it is a different KIND of item in the Library (a deck
// with no voice at all), and adding it to every fixture run would change counts in the existing specs.
if (cfg().silentDeck) {
  state.jobs.push(
    {job_id: 'cg-' + hex('j3', 24), backend: 'narrated-slides', kind: 'slides', course_id: 'math-analysis', script_id: null,
      status: 'completed', created_at: NOW, updated_at: NOW, deadline: 0,
      outputs: {video: 'math-analysis/z/narrated-slides.mp4', manifest: 'math-analysis/z/slides.json'},
      sha256: {}, review: 'candidate', error: null, silent: true, scope: 'section:s-1-3'});
}

function err(status, text) { const e = new Error(`HTTP ${status}: ${text}`); e.status = status; throw e; }
function failing(key) { if ((cfg().fail || []).includes(key)) err(503, 'Fixture failure'); }
/** Fail the first `failOnce[key]` calls, then answer normally — a transient read (e.g. the
 *  gateway restarting the app's backend), which a caller is expected to retry. */
const _failOnceLeft = new Map();
function failingOnce(key) {
  if (!_failOnceLeft.has(key)) _failOnceLeft.set(key, Number((cfg().failOnce || {})[key]) || 0);
  const left = _failOnceLeft.get(key);
  if (left > 0) { _failOnceLeft.set(key, left - 1); err(503, 'Fixture failure (transient)'); }
}
const Q = '(?:\\?(.*))?$';
const params = q => Object.fromEntries(new URLSearchParams(q || ''));
const dec = decodeURIComponent;

function itemsFor(kind, scope) { return ((kind === 'quiz' ? QUIZ_ITEMS : CARD_ITEMS)[scope] || []).map(i => ({...i, origin: 'guide'})); }
function scheduleOf(cardId) {
  const last = state.reviews.filter(r => r.card_id === cardId).pop();
  if (!last) return {status: 'new', due: true, due_at: null, interval_days: 0, repetitions: 0, ease: 2.5, lapses: 0, reviews: 0};
  return {status: 'learning', due: last.grade < 3, interval_days: last.grade < 3 ? 1 : (last.grade >= 5 ? 3 : 1), repetitions: last.grade >= 3 ? 1 : 0,
    ease: 2.5, lapses: last.grade < 3 ? 1 : 0, reviews: state.reviews.filter(r => r.card_id === cardId).length, last_grade: last.grade};
}
function listSets(course, scope) {
  const ready = course === 'math-analysis' && (cfg().guide || 'ready') === 'ready';
  const sets = state.sets.filter(s => s.course_id === course && (!scope || s.scope === scope)).map(s => {
    const items = s.items.map(i => ({...i, schedule: scheduleOf(i.card_id)}));
    return {...s, items, due: items.filter(i => i.schedule.due).length};
  });
  return {course_id: course, scope: scope || null, sets, available: [],
    guide: ready ? {state: 'ready', detail: null, learner_view: true, outline: GUIDE} : {state: 'not-available', detail: 'No study_package.json for this course', learner_view: false}};
}
function saveSet(course, body) {
  if (!body || !['quiz', 'flashcards'].includes(body.kind) || typeof body.scope !== 'string') err(400, 'Missing field: scope');
  const items = itemsFor(body.kind, body.scope);
  if (!items.length) err(400, `The study guide has no ${body.kind} items for ${body.scope}`);
  const setId = 'ps-' + hex(`${course}|${body.scope}|${body.kind}`);
  const found = state.sets.find(s => s.set_id === setId);
  if (found) return {status: 'already-saved', set: found};
  const set = {schema: 'learning-hub.practice-set/v1', set_id: setId, course_id: course, scope: body.scope, kind: body.kind, source: 'guide',
    title: `${body.kind === 'quiz' ? 'Quiz' : 'Flashcards'} - ${body.scope}`, created_at: NOW, count: items.length, items};
  state.sets.push(set);
  return {status: 'saved', set};
}

const PRESETS = [{id: 'focus25', label: '25 / 5', focus_minutes: 25, break_minutes: 5}, {id: 'focus50', label: '50 / 10', focus_minutes: 50, break_minutes: 10}];
const REASONS = ['ran out of time', 'interrupted', 'lost focus', 'wrong material', 'felt unwell', 'other'];
function initialTimer() {
  const mode = cfg().timer || 'idle';
  if (mode === 'idle') return null;
  return {timer_id: 'tmr_' + hex('t', 16), course_id: mode === 'foreign' ? 'german' : 'math-analysis', topic_id: mode === 'foreign' ? null : 'sec-1-3', goal: null,
    preset: PRESETS[0], phase: 'focus', status: 'running', phase_elapsed_seconds: 300, phase_target_seconds: 1500, phase_complete: false,
    counted_focus_seconds: 300, counted_break_seconds: 0, server_now: NOW};
}
let timerReady = false;
function timer() { if (!timerReady) { state.timer = initialTimer(); timerReady = true; } return state.timer; }
function timerAction(action, body) {
  state.posts.push({path: `timer/${action}`, body});
  const t = timer();
  if (action === 'start') {
    if (t) { const e = new Error('HTTP 409: A study timer is already active'); e.status = 409; throw e; }
    state.timer = {timer_id: 'tmr_' + hex('t2', 16), course_id: body.course_id, topic_id: body.topic_id || null, goal: body.goal || null,
      preset: PRESETS.find(p => p.id === body.preset_id) || {id: 'custom', label: 'Custom', focus_minutes: body.focus_minutes, break_minutes: body.break_minutes},
      phase: 'focus', status: 'running', phase_elapsed_seconds: 0, phase_target_seconds: 1500, phase_complete: false, counted_focus_seconds: 0, counted_break_seconds: 0, server_now: NOW};
    return {status: 'started', timer: state.timer};
  }
  if (!t) err(409, 'No study timer is active');
  if (action === 'pause') t.status = 'paused';
  else if (action === 'resume') t.status = 'running';
  else if (action === 'phase') { t.phase = body.target; t.status = 'running'; t.phase_elapsed_seconds = 0; }
  else if (action === 'stop' || action === 'cancel') { state.timer = null; return {status: action === 'stop' ? 'stopped' : 'cancelled', entry: {seq: 9, kind: action === 'stop' ? 'session' : 'cancelled'}}; }
  return {status: action, timer: t};
}
function summary() {
  return {server_now: NOW,
    totals: {today_minutes: 0, week_minutes: 142, month_minutes: 610, all_time_minutes: 610, completed_sessions: 14, average_focus_minutes: 43.6,
      week_start_local: '2026-09-28T00:00:00+02:00', day_start_local: '2026-10-01T00:00:00+02:00', timezone: 'Europe/Madrid'},
    weekly_goal: {target_minutes: state.prefs.weekly_goal_minutes, progress_minutes: 142, progress_ratio: state.prefs.weekly_goal_minutes ? 142 / state.prefs.weekly_goal_minutes : null,
      remaining_minutes: state.prefs.weekly_goal_minutes ? Math.max(0, state.prefs.weekly_goal_minutes - 142) : null},
    monthly_goal: {target_minutes: state.prefs.monthly_goal_minutes, progress_minutes: 610, progress_ratio: null, remaining_minutes: null, window: 'last-30-days'},
    recent_sessions: [{seq: 14, kind: 'session', course_id: 'math-analysis', topic_id: 'sec-1-3', ended_at: '2026-09-30T18:40:00Z', counted_minutes: 45, note: 'Ratio test examples'},
      {seq: 13, kind: 'cancelled', course_id: 'german', ended_at: '2026-09-29T08:10:00Z', counted_minutes: 0, discarded_seconds: 120}],
    per_course: [{course_id: 'math-analysis', all_time_minutes: 610, completed_focus_sessions: 14, last_studied_at: '2026-09-30T18:40:00Z'},
      {course_id: 'german', all_time_minutes: 0, completed_focus_sessions: 0, last_studied_at: null}],
    prefs: state.prefs,
    signals: [{id: 'repeated-short-cancelled', kind: 'friction', observation: 'Several recent sessions were discarded after a few minutes.', evidence: {cancelled: 3, short: 2},
      reflection_prompt: 'What got in the way?', recorded_reasons: {}},
    {id: 'overdue-review-math-analysis', kind: 'review', observation: 'Mathematics: Analysis has 2 reviews past their date.', evidence: {course_id: 'math-analysis', overdue: 2},
      reflection_prompt: null, recorded_reasons: {}}],
    legacy: {}, ledger: {entries: 14, append_only: true}, reasons: REASONS};
}
function savePrefs(body) {
  state.posts.push({path: 'prefs', body});
  const limits = {weekly_goal_minutes: [30, 10080], monthly_goal_minutes: [30, 44640], plan_minutes_per_topic: [5, 600]};
  for (const [k, [lo, hi]] of Object.entries(limits)) if (k in body && body[k] !== null && !(Number.isInteger(body[k]) && body[k] >= lo && body[k] <= hi)) err(400, `${k} out of range`);
  for (const k of Object.keys(body)) if (k !== 'reminder' && k !== 'op_id') state.prefs[k] = body[k];
  if (body.reminder) state.prefs.reminder = {...state.prefs.reminder, ...body.reminder};
  return {status: 'saved', prefs: state.prefs};
}
function backends() {
  const over = cfg().backends || {};
  return Object.entries(BACKENDS).map(([backend, b]) => ({backend, model_id: null, checked_at: NOW, ...b, ...(over[backend] || {})}));
}
let polls = 0;
/** C1: the course list carries jobs without transcripts; the job view adds them.
 *
 *  Each row also carries the part of the course its script came from (content.api.list_content):
 *  'course' unless a test said otherwise with window.__lhPractice.jobScopes, keyed by job id. */
function listJob(j) { const {transcript, ...rest} = j; return {...rest, scope: (cfg().jobScopes || {})[j.job_id] || 'course'}; }
function jobView(j) { return {...j, transcript: j.transcript || null, transcript_source: j.transcript ? 'file' : null}; }

const C = `^${API}/courses/([^/?]+)`;
function newStudyLoop(course, body) {
  const section = GUIDE.flatMap(unit => unit.sections).find(row => row.scope === body.scope)
    || GUIDE[0].sections[0];
  const exercise = {
    left: [
      {id: 'l1', text: 'Ratio test'},
      {id: 'l2', text: 'Absolute convergence'},
      {id: 'l3', text: 'Partial sum'},
    ],
    right: [
      {id: 'r2', text: 'The series of absolute values converges'},
      {id: 'r3', text: 'A finite running total'},
      {id: 'r1', text: 'A limiting ratio below one implies convergence'},
    ],
    correct: {l1: 'r1', l2: 'r2', l3: 'r3'},
  };
  return {
    loop_id: 'loop-' + hex(`loop|${course}|${body.scope}`, 16),
    course_id: course, scope: body.scope, title: section.title, phase: 'warm_up',
    entered_at: NOW, created_at: NOW, updated_at: NOW, events: [],
    warmup: {completed: false, checked: false, correct: 0, total: 3, answers: {}, feedback: {}, exercise},
    reading: {}, deep_dive: {turns: []}, quiz: {}, summary: null,
  };
}
function studyLoopEvent(body) {
  const loop = state.studyLoop;
  if (!loop) err(409, 'No Study Loop');
  if (body.event === 'warmup.checked' || body.event === 'warmup.completed') {
    const labels = new Map(loop.warmup.exercise.right.map(row => [row.id, row.text]));
    loop.warmup.answers = {...(body.answers || {})};
    loop.warmup.feedback = Object.fromEntries(loop.warmup.exercise.left.map(row => {
      const correctId = loop.warmup.exercise.correct[row.id];
      return [row.id, {correct: body.answers?.[row.id] === correctId, selected_id: body.answers?.[row.id],
        correct_id: correctId, correct_text: labels.get(correctId)}];
    }));
    loop.warmup.checked = true;
    loop.warmup.correct = Object.values(loop.warmup.feedback).filter(row => row.correct).length;
    if (body.event === 'warmup.completed') {
      loop.warmup.completed = true;
      loop.phase = 'reading';
    }
  } else if (body.event === 'reading.opened') {
    loop.reading.opened_at ||= NOW;
  } else if (body.event === 'reading.completed') {
    loop.reading.completed = true;
    loop.phase = 'deep_dive';
  }
  return {status: 'updated', loop};
}
export const routes = [
  {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis$`), handle: () => { failing('detail'); return mathDetail(); }},
  {method: 'GET', pattern: new RegExp(`${C}/practice${Q}`), handle: m => { failing('practice'); return listSets(dec(m[1]), params(m[2]).scope); }},
  {method: 'POST', pattern: new RegExp(`${C}/practice$`), handle: (m, body) => { state.posts.push({path: 'practice', body}); return saveSet(dec(m[1]), body); }},
  {method: 'POST', pattern: new RegExp(`^${API}/practice/cards/(c-[0-9a-f]{20})/review$`), handle: (m, body) => {
    failing('review');
    state.reviews.push({card_id: m[1], grade: body.grade});
    return {status: 'reviewed', card_id: m[1], result: body.grade >= 3 ? 'pass' : (body.grade === 2 ? 'partial' : 'fail'), schedule: scheduleOf(m[1]), event_id: 'cr-' + hex(String(state.reviews.length), 16)};
  }},
  {method: 'GET', pattern: new RegExp(`^${API}/study-loop/([^/?]+)$`), handle: m => state.studyLoop
    ? {course_id: dec(m[1]), status: 'ready', loop: state.studyLoop}
    : {course_id: dec(m[1]), status: 'no-loop', loop: null}},
  {method: 'POST', pattern: new RegExp(`^${API}/study-loop/([^/?]+)$`), handle: (m, body) => {
    state.studyLoop = newStudyLoop(dec(m[1]), body);
    state.posts.push({path: 'study-loop/start', body});
    return {status: 'started', loop: state.studyLoop};
  }},
  {method: 'POST', pattern: new RegExp(`^${API}/study-loop/([^/?]+)/(loop-[0-9a-f]{16})/event$`), handle: (m, body) => {
    state.posts.push({path: 'study-loop/event', body});
    return studyLoopEvent(body);
  }},
  {method: 'GET', pattern: new RegExp(`^${API}/tutor/proposals${Q}`), handle: m => {
    failing('proposals');
    const course = params(m[1]).course_id;
    const rows = state.proposals.filter(p => p.status === 'open' && (!course || p.course_id === course));
    return {proposals: rows, count: rows.length, status: 'open', course_id: course || null};
  }},
  {method: 'POST', pattern: new RegExp(`^${API}/tutor/proposals/(tp-[0-9a-f]{16})/(accept|dismiss)$`), handle: m => {
    const p = state.proposals.find(x => x.proposal_id === m[1]);
    if (!p) err(404, 'Unknown proposal');
    p.status = m[2] === 'accept' ? 'accepted' : 'dismissed';
    state.posts.push({path: `proposal/${m[2]}`, body: m[1]});
    return {status: p.status, proposal_id: p.proposal_id, proposal: p};
  }},
  {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis/weak-areas$`), handle: () => {
    failing('weak');
    return {schema: 'learning-hub.weak-areas/v1', generated_at: NOW, courses: [{course_id: 'math-analysis', title: 'Mathematics: Analysis', state: 'ok', topics: [
      {topic_id: 'sec-1-2', title: 'Series: Definition and Convergence', label: 'weak', score: 0.606, ranked: true, practice_scope: 'section:s-1-2',
        terms: {miss_rate: {value: 0.83, weight: 0.25, detail: '2 fail + 1 partial of the last 3 scored'}, stage_gap: {value: 1, weight: 0.15, detail: 'no confirmed independent pass yet'},
          open_items: {value: 1, weight: 0.15, detail: '3 high-priority reviews + 3 misconceptions open'}}},
      {topic_id: 'sec-1-3', title: 'Convergence tests', label: 'watch', score: 0.338, ranked: true, practice_scope: 'section:s-1-3',
        terms: {miss_rate: {value: 0.5, weight: 0.25, detail: '1 fail of the last 2 scored'}}},
      {topic_id: 'sec-1-1', title: 'Sequences and limits', label: 'insufficient evidence', score: 0, ranked: false, terms: {}}],
    counts: {weak: 1, watch: 1, 'on track': 0, 'insufficient evidence': 9}, proposals: state.proposals}], proposals: state.proposals};
  }},
  {method: 'GET', pattern: new RegExp(`^${API}/study/timer$`), handle: () => { failing('timer'); return {active: timer(), server_now: NOW, presets: PRESETS, reasons: REASONS}; }},
  {method: 'POST', pattern: new RegExp(`^${API}/study/timer/(start|pause|resume|phase|stop|cancel)$`), handle: (m, body) => timerAction(m[1], body)},
  {method: 'GET', pattern: new RegExp(`^${API}/study/summary$`), handle: () => { failing('summary'); return summary(); }},
  {method: 'POST', pattern: new RegExp(`^${API}/study/prefs$`), handle: (m, body) => savePrefs(body)},
  {method: 'POST', pattern: new RegExp(`^${API}/study/reflection$`), handle: (m, body) => { state.posts.push({path: 'reflection', body}); state.reflections.push(body); return {status: 'recorded'}; }},
  {method: 'GET', pattern: new RegExp(`^${API}/study/reminder-handoff$`), handle: () => ({created: false, statement: 'Nothing was scheduled. Hand this to the Learning Hub conductor to create the reminder.',
    cron_definition: {name: 'Learning study reminder', schedule: {kind: 'weekly', days: ['mon', 'wed', 'fri'], at: '19:00'}, agent: 'learning-hub-conductor', prompt: 'Remind me to study.'}})},
  {method: 'GET', pattern: new RegExp(`^${API}/degree$`), handle: () => ({title: 'B.Sc. plan', semesters: [{semester: 1, courses: [{id: 'math-analysis', title: 'Mathematics: Analysis'}, {id: 'stats-101', title: 'Statistics'}]}]})},
  {method: 'GET', pattern: new RegExp(`^${API}/content/backends$`), handle: () => { failing('backends'); return {backends: backends()}; }},
  {method: 'GET', pattern: new RegExp(`${C}/content$`), handle: m => { failing('content'); const id = dec(m[1]); return {course_id: id, jobs: state.jobs.filter(j => j.course_id === id).map(listJob), scripts: id === 'math-analysis' ? SCRIPTS : [], variants: []}; }},
  // The guide's own unit/section tree (backend/content/api.py content_scope): what the Create
  // menu asks its "which part of the course" question with, and the order the Library's group
  // headings follow. A course whose guide is not built answers "unavailable" with no units.
  {method: 'GET', pattern: new RegExp(`${C}/content/scope$`), handle: m => {
    failing('scope');
    const id = dec(m[1]);
    const ready = id === 'math-analysis' && (cfg().guide || 'ready') === 'ready';
    if (!ready) return {course_id: id, state: 'unavailable', detail: 'This course has no study_package.json in the configured Learning Protocol catalog.', fix: null, units: []};
    return {course_id: id, state: 'ready', detail: '', fix: null,
      units: GUIDE.map(unit => ({id: unit.id, label: unit.title, sections: unit.sections.map(s => ({id: s.id, label: s.title}))}))};
  }},
  {method: 'GET', pattern: new RegExp(`${C}/library-resources$`), handle: m => {
    failing('library');
    const id = dec(m[1]);
    return {course_id: id, resources: state.libraryResources.filter(row => row.course_id === id)};
  }},
  {method: 'POST', pattern: new RegExp(`${C}/library-resources$`), handle: (m, body) => {
    const id = dec(m[1]);
    if (!body || typeof body.upload_path !== 'string' || !body.upload_path) err(400, 'Choose a file first');
    if (!['course', ...GUIDE.flatMap(unit => [unit.scope, ...unit.sections.map(section => section.scope)])].includes(body.scope)) {
      err(400, 'Unknown Library scope');
    }
    const name = body.upload_path.split('/').pop() || 'resource';
    const ext = (name.match(/\.[^.]+$/) || [''])[0].toLowerCase();
    const kind = ['.mp3', '.wav', '.m4a'].includes(ext) ? 'audio' :
      ['.mp4', '.webm'].includes(ext) ? 'video' :
        ['.png', '.jpg', '.jpeg', '.webp', '.gif'].includes(ext) ? 'image' : 'document';
    const row = {
      resource_id: 'lr-' + hex(`library|${state.libraryResources.length}|${body.upload_path}`, 20),
      course_id: id, title: body.title || name.replace(/\.[^.]+$/, ''), scope: body.scope, kind,
      mime: {audio: 'audio/mpeg', video: 'video/mp4', image: 'image/png'}[kind] || 'application/pdf',
      filename: name, original_name: name, bytes: 1024, sha256: hex(name, 64),
      created_at: NOW,
    };
    state.libraryResources.push(row);
    state.posts.push({path: 'library-resources', body});
    return {status: 'added', resource: row};
  }},
  {method: 'POST', pattern: new RegExp(`${C}/library-resources/(lr-[0-9a-f]{20})/delete$`), handle: m => {
    const id = dec(m[1]);
    const row = state.libraryResources.find(item => item.course_id === id && item.resource_id === m[2]);
    if (!row) err(404, 'Unknown Library resource');
    state.libraryResources = state.libraryResources.filter(item => item !== row);
    state.posts.push({path: 'library-resources/delete', body: m[2]});
    return {status: 'removed', resource: row, recoverable: true};
  }},
  // One saved script WITH its words (backend/content/api.py read_script), so the studio can show
  // what the tutor wrote before anything is rendered.
  {method: 'GET', pattern: new RegExp(`^${C}/content/scripts/(cs-[0-9a-f]{24})$`), handle: m => {
    const sid = m[m.length - 1];
    const row = SCRIPTS.find(s => s.script_id === sid);
    if (!row) err(400, 'Unknown script for this course');
    const scenes = row.kind === 'narration' ? {scenes: [
      {id: 's1', narration: 'A series converges when its partial sums settle on one number.'},
      {id: 's2', narration: 'The harmonic series shows that small terms alone are not enough.'}]} : {};
    return {...row, scope: 'course', payload: {title: row.title, language: row.language, ...scenes}};
  }},
  {method: 'POST', pattern: new RegExp(`${C}/content/jobs$`), handle: (m, body) => {
    state.posts.push({path: 'content/jobs', body});
    const b = backends().find(x => x.backend === body.backend);
    if (!b || b.state !== 'ready') return {started: false, backend: body.backend, state: b ? b.state : 'error', detail: b ? b.detail : 'Unknown', fix: b ? b.fix : null};
    const job = {job_id: 'cg-' + hex('new' + state.jobs.length, 24), backend: body.backend, kind: body.backend, course_id: dec(m[1]), script_id: body.script_id, status: 'queued',
      created_at: NOW, updated_at: NOW, deadline: 0, outputs: {}, sha256: {}, review: 'candidate', error: null};
    state.jobs.unshift(job);
    return {...job, started: true};
  }},
  {method: 'GET', pattern: new RegExp(`^${API}/content/jobs/(cg-[0-9a-f]{24})$`), handle: m => {
    failingOnce('job');
    failing('job');
    const j = state.jobs.find(x => x.job_id === m[1]);
    if (!j) err(404, 'Unknown job');
    polls += 1;
    if (j.status === 'queued') j.status = 'running'; else if (j.status === 'running') { j.status = 'completed'; j.outputs = {audio: 'a.wav', subtitles: 'a.srt', cues: 'cues.json', receipt: 'receipt.json'}; j.transcript = 'Ratio test, read aloud.'; }
    return jobView(j);
  }},
  {method: 'POST', pattern: new RegExp(`^${API}/content/jobs/(cg-[0-9a-f]{24})/review$`), handle: (m, body) => {
    const j = state.jobs.find(x => x.job_id === m[1]);
    if (!j) err(404, 'Unknown job');
    if (!['accept', 'reject'].includes(body.decision)) err(400, 'decision must be accept or reject');
    j.review = body.decision === 'accept' ? 'reviewed' : 'rejected';
    state.posts.push({path: 'content/review', body: {job: m[1], ...body}});
    return jobView(j);
  }},
  {method: 'GET', pattern: new RegExp(`${C}/media$`), handle: m => { failing('media'); return {items: dec(m[1]) === 'math-analysis' ? state.media : []}; }},
  {method: 'POST', pattern: new RegExp(`${C}/media/([a-z0-9-]+)/review$`), handle: (m, body) => { const c = state.media.find(x => x.id === m[2]); c.status = body.decision; state.posts.push({path: 'media/review', body}); return {id: c.id, status: c.status}; }},
  {method: 'POST', pattern: new RegExp(`${C}/media/([a-z0-9-]+)/delete$`), handle: m => { state.media = state.media.filter(x => x.id !== m[2]); state.posts.push({path: 'media/delete', body: m[2]}); return {id: m[2], removed: true}; }},
  {method: 'GET', pattern: new RegExp(`${C}/artifact-reviews$`), handle: () => ({items: Array.from(state.artifactReviews, ([artifact_id, r]) => ({artifact_id, ...r, stale: false}))})},
  {method: 'POST', pattern: new RegExp(`${C}/artifacts/(artifact-[0-9a-f]{24})/review$`), handle: (m, body) => { state.artifactReviews.set(m[2], {decision: body.decision, by: 'owner', at: NOW}); state.posts.push({path: 'artifact/review', body}); return {artifact_id: m[2], decision: body.decision}; }},
  {method: 'POST', pattern: new RegExp(`${C}/checkpoint$`), handle: (m, body) => {
    if ((cfg().fail || []).includes('checkpoint') && !state.cpFailed) { state.cpFailed = true; err(503, 'Fixture failure'); }
    state.posts.push({path: 'checkpoint', body});
    return {checkpoint: {created_at: NOW, exact_next_action: body.exact_next_action, notes: body.notes || ''}, revision: 2};
  }},
  {method: 'POST', pattern: new RegExp(`${C}/attempts/([^/]+)/confirm$`), handle: (m, body) => { state.posts.push({path: 'attempt/confirm', body: m[2]}); return {status: 'confirmed-and-applied'}; }},
  {method: 'GET', pattern: new RegExp(`^${GW}/publication/([^/]+)/proposals$`), handle: () => ({proposals: state.publications.map(p => ({snapshot_hash: p.snapshot_hash, title: p.proposal.title, created_at: NOW, status: p.status}))})},
  {method: 'POST', pattern: new RegExp(`^${GW}/publication/([^/]+)/proposals$`), handle: (m, body) => {
    state.posts.push({path: 'publication', body});
    const hash = hex(JSON.stringify(body), 64);
    const review = {snapshot_hash: hash, proposal: {course_id: dec(m[1]), ...body}, receipt: null, status: 'awaiting-approval'};
    if (!state.publications.some(p => p.snapshot_hash === hash)) state.publications.unshift(review);
    return review;
  }},
  {method: 'GET', pattern: new RegExp(`^${GW}/publication/([^/]+)/proposals/([0-9a-f]{64})$`), handle: m => { const p = state.publications.find(x => x.snapshot_hash === m[2]); if (!p) err(404, 'Unknown'); return p; }},
  {method: 'POST', pattern: new RegExp(`^${GW}/publication/([^/]+)/proposals/([0-9a-f]{64})/approve$`), handle: (m, body) => {
    const p = state.publications.find(x => x.snapshot_hash === m[2]);
    if (!body || body.approved !== true || body.snapshot_hash !== m[2]) err(400, 'Explicit approval of this exact snapshot is required');
    p.status = 'published'; p.receipt = {snapshot_hash: m[2], published_at: NOW, item_ids: ['k-1', 'k-2'], source_id: 'src-1'};
    return p;
  }},
];
export const HIDDEN_TOKENS = ['section:s-', 'unit:u', 's-1-', 'tp-', 'cg-', 'cs-', 'ps-', 'artifact-', 'not-configured', 'not-installed', 'misconception-fix', 'retrieval-drill', 'focus25', 'undefined'];
export const polled = () => polls;
if (typeof window !== 'undefined') window.__lhPracticeState = state;
