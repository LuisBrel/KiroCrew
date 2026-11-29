export const name = 'unit-slides';
export const routes = [{
  method: 'GET',
  pattern: /^\/apps\/learning-hub\/api\/courses\/([^/]+)\/exam-prep\/unit-slides\/([^/]+)$/,
  handle: ([, course, unit]) => ({
    course_id: course,
    unit_id: unit,
    decks: course === 'math-analysis' && unit === 'unit-1'
      ? [{id: 'session-1', page: 4, title: 'Sequences and series slides'}]
      : [],
  }),
}];
