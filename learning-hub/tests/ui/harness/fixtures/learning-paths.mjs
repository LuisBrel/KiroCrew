import {readServerDone} from './syntea-fixes.mjs';

const PATH = '/apps/learning-hub/api/study/learning-paths';
const lesson = () => ({
  course_id: 'math-analysis', unit_id: 'unit-1', section_id: 'sec-1-3',
  title: 'Convergence tests', available: true, completed: readServerDone().has('sec-1-3'),
});

export const name = 'learning-paths';
export const routes = [
  {method: 'GET', pattern: new RegExp(`^${PATH}$`), handle: () => ({
    roadmaps: [{id: 'analysis', title: 'Analysis'}],
    careers: [{id: 'data-science', title: 'Data Science'}],
  })},
  {method: 'GET', pattern: new RegExp(`^${PATH}/roadmaps/analysis$`), handle: () => ({
    nodes: [
      {id: 'series', label: 'Infinite series', kind: 'skill', lessons: [lesson()]},
      {id: 'limits', label: 'Limits', kind: 'skill', lessons: []},
    ],
    edges: [{from: 'limits', to: 'series', relation: 'prerequisite'}],
    exclusions: [],
  })},
  {method: 'GET', pattern: new RegExp(`^${PATH}/careers/data-science$`), handle: () => ({
    title: 'Data Science',
    market: 'EU', seniority: 'Entry level',
    requirements: [{id: 'req-calc', skill: 'Calculus & series convergence', classification: 'required', evidence: 'Verify convergence bounds on iterative methods.'}],
    stages: [{title: 'Foundations', groups: [{title: 'Mathematics', steps: [
      {
        id: 'apply-series', label: 'Apply convergence tests', prerequisites: [],
        requirement_ids: ['req-calc'],
        practice: 'Explain when the ratio test is inconclusive.', lessons: [lesson()],
        project: {scope: 'Build a convergence reference', rubric: ['Include an inconclusive case']},
      },
    ]}]}],
  })},
];
