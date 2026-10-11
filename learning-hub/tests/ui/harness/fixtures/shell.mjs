/** Shell fixtures: three courses shaped like backend/server.py dispatch records.
 *  - Mathematics: Analysis serves the F7 outline route (4 units, 11 sections).
 *  - German has no outline route yet, so the shell builds its nav from the topics.
 *  - Python serves an outline but no weak-areas route (the slot must stay calm).
 * Every id here is internal: none of them may appear as visible text. */
const MATH_UNITS = [
  {id: 'unit-1', title: 'Sequences and series', sections: [
    {id: 'sec-1-1', title: 'Sequences and limits', done: true},
    {id: 'sec-1-2', title: 'Series: Definition and Convergence', done: true},
    {id: 'sec-1-3', title: 'Convergence tests'},
    {id: 'sec-1-4', title: 'Power series'}]},
  {id: 'unit-2', title: 'Continuity', sections: [
    {id: 'sec-2-1', title: 'Limits of functions'},
    {id: 'sec-2-2', title: 'Continuous functions'},
    {id: 'sec-2-3', title: 'Intermediate value theorem'}]},
  {id: 'unit-3', title: 'Differentiation', sections: [
    {id: 'sec-3-1', title: 'The derivative'},
    {id: 'sec-3-2', title: 'Mean value theorem'}]},
  {id: 'unit-4', title: 'Integration', sections: [
    {id: 'sec-4-1', title: 'Riemann integral'},
    {id: 'sec-4-2', title: 'Fundamental theorem'}]},
];

const PY_UNITS = [
  {id: 'py-1', title: 'Getting started', sections: [
    {id: 'py-1-1', title: 'Running your first program', status: 'completed'},
    {id: 'py-1-2', title: 'Values and variables'}]},
  {id: 'py-2', title: 'Control flow', sections: [
    {id: 'py-2-1', title: 'Conditions'},
    {id: 'py-2-2', title: 'Loops'}]},
];

const GERMAN_TOPICS = [
  {id: 'de-a1', kind: 'unit', title: 'Beginner (A1)'},
  {id: 'de-a1-1', parent_id: 'de-a1', title: 'Greetings and introductions'},
  {id: 'de-a1-2', parent_id: 'de-a1', title: 'Numbers and time'},
  {id: 'de-a2', kind: 'unit', title: 'Elementary (A2)'},
  {id: 'de-a2-1', parent_id: 'de-a2', title: 'Daily routines'},
];

export const COURSES = [
  {id: 'math-analysis', title: 'Mathematics: Analysis', status: 'learning', study: {this_week_minutes: 142}},
  {id: 'german', title: 'German A1–B2', status: 'not-started', study: {this_week_minutes: 0}},
  {id: 'python', title: 'Python Programming', status: 'learning', study: {this_week_minutes: 35}},
];

const DETAILS = {
  'math-analysis': {
    course: {id: 'math-analysis', title: 'Mathematics: Analysis'},
    progress: {active_topic_id: 'sec-1-3', current_topic: 'Convergence tests',
      next_action: 'Work through the ratio test example in sec-1-3, then try the three practice questions.'},
    study: {this_week_minutes: 142, all_time_minutes: 610}, topics: {}, sessions: [], sources: [],
  },
  german: {
    course: {id: 'german', title: 'German A1–B2', topics: GERMAN_TOPICS},
    progress: {active_topic_id: 'de-a1-2', current_topic: 'de-a1-2', next_action: null},
    study: {this_week_minutes: 0, all_time_minutes: 0},
    topics: {'de-a1': {kind: 'unit', title: 'Beginner (A1)'}, 'de-a1-1': {status: 'mastered', parent_id: 'de-a1'}},
    sessions: [], sources: [],
  },
  python: {
    course: {id: 'python', title: 'Python Programming'},
    progress: {active_topic_id: 'py-1-2', next_action: 'Finish the variables exercise.'},
    study: {this_week_minutes: 35, all_time_minutes: 35}, topics: {}, sessions: [], sources: [],
  },
};

const OUTLINES = {'math-analysis': {course_id: 'math-analysis', units: MATH_UNITS}, python: {course_id: 'python', units: PY_UNITS}};

/** B1's GET /courses/<id>/weak-areas shape: course blocks with scored topics and their terms, plus proposals. */
const weakBlock = (course_id, topics) => ({schema: 'learning-hub.weak-areas/v1', generated_at: '2026-10-01T09:00:00Z',
  courses: [{course_id, state: 'ok', topics, proposals: []}], proposals: []});
const WEAK = {
  'math-analysis': weakBlock('math-analysis', [
    {topic_id: 'sec-1-2', title: 'Geometric series with a negative ratio', score: 0.72, label: 'weak',
      terms: {miss_rate: {value: 0.6, weight: 0.3, detail: 'Missed 3 of 5'}, staleness: {value: 0.45, weight: 0.1, detail: 'Last practised 9 days ago'}}},
    {topic_id: 'sec-2-1', score: 0.55, label: 'weak', terms: {assisted_share: {value: 0.67, weight: 0.2, detail: 'Used hints on 4 of 6 tries'}}},
    {topic_id: 'sec-1-4', score: 0.3, label: 'insufficient evidence', terms: {}}]),
  german: weakBlock('german', [{topic_id: 'de-a1-1', score: 0, label: 'insufficient evidence', terms: {}}]),
};

function notFound() { const e = new Error('HTTP 404: Course record or route not found'); e.status = 404; throw e; }
function pick(table, id) { if (!(id in table)) notFound(); return table[id]; }
const API = '/apps/learning-hub/api';
const GATEWAY = '/api/apps/learning-hub';

/** The built guide as the backend serves it (backend/gateway_routes.py:guide). It carries its
 *  own inline script so a UI test can prove the frame really renders the document AND runs
 *  its JS (that is what makes the guide interactive in the preview). No internal id appears. */
const GUIDE_HTML = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
  + '<title>Fixture study guide</title></head><body><h1 id="guide-heading">Fixture study guide</h1>'
  + '<script>document.body.setAttribute("data-guide-script","ran")</script></body></html>';

export const name = 'shell';
export const routes = [
  {method: 'GET', pattern: new RegExp(`^${API}/courses$`), handle: () => ({courses: COURSES})},
  {method: 'GET', pattern: new RegExp(`^${API}/courses/([^/]+)$`), handle: m => pick(DETAILS, decodeURIComponent(m[1]))},
  {method: 'GET', pattern: new RegExp(`^${API}/courses/([^/]+)/outline$`), handle: m => pick(OUTLINES, decodeURIComponent(m[1]))},
  {method: 'GET', pattern: new RegExp(`^${API}/courses/([^/]+)/weak-areas$`), handle: m => pick(WEAK, decodeURIComponent(m[1]))},
  {method: 'GET', pattern: new RegExp(`^${GATEWAY}/guide/([^/]+)$`), handle: m => ({
    course: decodeURIComponent(m[1]), filename: 'Study_Guide.html',
    bytes: GUIDE_HTML.length, guide: 'build', html: GUIDE_HTML})},
];
/** Visible-text tokens that must never reach the learner. */
export const HIDDEN_TOKENS = ['math-analysis', 'unit-1', 'sec-1-', 'sec-2-', 'de-a1', 'py-1', 'insufficient evidence', 'not-started', 'learning-hub'];
