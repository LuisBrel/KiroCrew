/** Native Study placement from the canonical listening catalog and actual audio. */
const catalog = await fetch(new URL('../../../../learning-protocol/knowledge/german-a1-b2/listening-studios.json', import.meta.url)).then(r => r.json());
const resultAttempts = new Map();
const course = {id: 'german', title: 'German A1 to C1'};
const units = [
  {id: 'u4', title: 'Time', sections: [{id: 's-4-1', title: 'Daily routine'}]},
  {id: 'u5', title: 'Shopping', sections: [{id: 's-5-2', title: 'A small purchase lesson'}, {id: 's-5-3', title: 'No recording'}]},
];

export const routes = [
  {method: 'GET', pattern: /\/courses$/, handle: () => ({courses: [course]})},
  {method: 'GET', pattern: /\/courses\/german$/, handle: () => ({course, progress: {}})},
  {method: 'GET', pattern: /\/courses\/german\/outline$/, handle: () => ({state: 'ready', course_id: course.id, units})},
  {method: 'GET', pattern: /\/courses\/german\/study\/(s-[\d-]+)$/, handle: ([, id]) => {
    const unit = units.find(row => row.sections.some(section => section.id === id));
    const section = unit.sections.find(row => row.id === id);
    const ids = catalog.study_locations.german[id] || [];
    return {state: 'ready', course_id: course.id, source: 'published', section: {...section, unit_id: unit.id},
      html: `<article class="lesson" id="${id}"><header class="lh"><h3>${section.title}</h3></header><p>Lesson text.</p></article>`,
      listening_studios: catalog.studios.filter(row => ids.includes(row.id))};
  }},
  {method: 'POST', pattern: /\/courses\/german\/study\/(s-[\d-]+)\/listening\/([^/]+)\/results$/, handle: ([, section, studio], body) => {
    if (!catalog.study_locations.german[section]?.includes(studio)) throw new Error('Unexpected scope');
    const fingerprint = JSON.stringify(body);
    const previous = resultAttempts.get(body.attempt_id);
    if (previous === undefined) {
      resultAttempts.set(body.attempt_id, fingerprint);
      throw new Error('HTTP 503: the save response was lost');
    }
    if (previous !== fingerprint) throw new Error('HTTP 400: conflicting retry');
    return {attempt_id: body.attempt_id, duplicate: true};
  }},
];
