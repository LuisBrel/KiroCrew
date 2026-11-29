/** Stable course and lesson ids from the German C1 Study routing contract. */
const general = {id: 'german', title: 'German A1 to C1'};
const specialist = {id: 'german-c1', title: 'German B2 to C1'};
const bridge = {id: 's-25-1', title: 'B2 project'};
const generalC1 = {id: 's-26-1', title: 'Precision in formal German'};
const specialistC1 = {id: 's-9-3', title: 'Präpositionale Wendungen & Verwechslungsfallen'};
const target = {course_id: specialist.id, unit_id: 'u9', section_id: specialistC1.id, title: specialistC1.title};
const courses = [general, specialist];
const units = {
  [general.id]: [{id: 'u25', title: 'B2 project', sections: [bridge]},
    {id: 'u26', title: 'Formal precision', level: 'C1', sections: [generalC1]}],
  [specialist.id]: [{id: 'u9', title: 'Specialist German', sections: [specialistC1]}],
};
function lesson(match) {
  const [, course, section] = match;
  const unit = units[course].find(row => row.sections.some(s => s.id === section));
  const selected = unit.sections.find(s => s.id === section);
  return {state: 'ready', course_id: course, source: 'published',
    html: `<article class="lesson" id="${selected.id}"><h3>${selected.title}</h3><p>Ein Beispiel.</p></article>`,
    section: {...selected, unit_id: unit.id, level: unit.level,
      ...(section === generalC1.id ? {specialist_companion: target} : {})}};
}
export const routes = [
  {method: 'GET', pattern: /\/courses$/, handle: () => ({courses})},
  {method: 'GET', pattern: /\/courses\/(german(?:-c1)?)$/, handle: m => ({course: courses.find(c => c.id === m[1]), progress: {}})},
  {method: 'GET', pattern: /\/courses\/(german(?:-c1)?)\/outline$/, handle: m => ({state: 'ready', course_id: m[1], units: units[m[1]]})},
  {method: 'GET', pattern: /\/courses\/(german(?:-c1)?)\/study\/(s-[\d-]+)$/, handle: lesson},
];
