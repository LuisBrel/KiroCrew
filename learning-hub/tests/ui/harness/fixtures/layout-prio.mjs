/** G3 layout fixture: the Mathematics: Analysis outline as the server serves it after G4's
 * normalizeOutline change, with the contract's priorities on most sections and one served
 * section number. Load after 'shell' (later fixtures win): {fixtures: ['shell', 'reader', 'layout-prio']}. */
export const name = 'layout-prio';

const API = '/apps/learning-hub/api';
const s = (id, title, priority, extra = {}) => ({id, title, priority, ...extra});
export const PRIORITIES = {'sec-1-1': 'HIGH', 'sec-1-2': 'HIGH', 'sec-1-3': 'MEDIUM', 'sec-1-4': 'LOW',
  'sec-2-1': 'HIGH', 'sec-2-2': '', 'sec-2-3': 'MEDIUM', 'sec-3-1': 'HIGH', 'sec-3-2': '', 'sec-4-1': 'LOW', 'sec-4-2': 'HIGH'};
const P = id => PRIORITIES[id];
const UNITS = [
  {id: 'unit-1', title: 'Sequences and series', sections: [
    s('sec-1-1', 'Sequences and limits', P('sec-1-1'), {done: true}),
    s('sec-1-2', 'Series: Definition and Convergence', P('sec-1-2'), {done: true}),
    s('sec-1-3', 'Convergence tests', P('sec-1-3')),
    s('sec-1-4', 'Power series', P('sec-1-4'))]},
  {id: 'unit-2', title: 'Continuity', sections: [
    s('sec-2-1', 'Limits of functions', P('sec-2-1')),
    s('sec-2-2', 'Continuous functions', P('sec-2-2')),
    s('sec-2-3', 'Intermediate value theorem', P('sec-2-3'))]},
  {id: 'unit-3', title: 'Differentiation', sections: [
    s('sec-3-1', 'The derivative', P('sec-3-1')),
    s('sec-3-2', 'Mean value theorem', P('sec-3-2'))]},
  {id: 'unit-4', title: 'Integration', sections: [
    s('sec-4-1', 'Riemann integral', P('sec-4-1')),
    s('sec-4-2', 'Fundamental theorem', P('sec-4-2'), {number: '4.5'})]},
];

export const routes = [
  {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis/outline$`),
    handle: () => ({course_id: 'math-analysis', state: 'ready', source: 'published', units: UNITS, sections: 11})},
];
