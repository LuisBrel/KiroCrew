import {append, button, h, replace, uid} from '../dom.mjs';

const PATH = '/apps/learning-hub/api/study/learning-paths';
const words = (value) => String(value || '').replaceAll('-', ' ');

function link(label, url) {
  if (typeof url !== 'string' || !/^https?:\/\//i.test(url)) return null;
  return h('a', {text: label, attrs: {href: url, target: '_blank', rel: 'noopener noreferrer'}});
}

function note(label, text) {
  return text ? h('p', {class: 'lh-small'}, h('strong', {text: `${label} `}), text) : null;
}

function sources(evidence) {
  const publicSources = evidence?.public || [];
  const internal = evidence?.internal_snapshot_count || 0;
  if (!publicSources.length && !internal) return null;
  return h('details', null, h('summary', {text: 'Sources'}),
    internal ? h('p', {class: 'lh-small', text: `${internal} entries from the internal hiring snapshot`}) : null,
    h('ul', null, publicSources.map(source => h('li', null,
      link(source.title, source.url) || source.title,
      ` · ${source.status} · ${source.accessed_on}`))));
}

function lessonLinks(lessons, navigate) {
  return h('ul', {class: 'lh-degree-modules'}, lessons.map(lesson => h('li', null,
    lesson.available ? button(lesson.title, {onClick: () => navigate({
      view: 'study', course: lesson.course_id, unit: lesson.unit_id, section: lesson.section_id,
    })}) : h('span', {text: lesson.title}),
    h('span', {class: 'lh-small', text: lesson.completed ? 'Study complete' : lesson.available ? 'To study' : 'Course pending'}))));
}

function roadmapView(path, navigate) {
  const rows = h('div', {class: 'lh-stack'});
  const filterId = uid('lh-learning-path-filter');
  const query = h('input', {class: 'lh-input', id: filterId, type: 'search', placeholder: 'Search topics'});
  const result = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const names = new Map([...path.nodes, ...path.exclusions].map(node => [node.id, node.label]));
  const relations = new Map();
  for (const edge of path.edges) {
    const nearby = (id, other) => {
      const entries = relations.get(id) || [];
      entries.push(`${names.get(other)} · ${words(edge.relation)}`);
      relations.set(id, entries);
    };
    nearby(edge.from, edge.to);
    nearby(edge.to, edge.from);
  }
  function show() {
    const term = query.value.trim().toLowerCase();
    const filtered = path.nodes.filter(node => `${node.label} ${node.kind} ${node.status}`.toLowerCase().includes(term));
    result.textContent = `${filtered.length} of ${path.nodes.length} topics`;
    replace(rows, filtered.map(node => {
      const complete = node.lessons.length > 0 && node.lessons.every(lesson => lesson.completed);
      const details = h('details', {class: 'lh-degree-mini'},
        h('summary', null, node.label,
          h('span', {class: 'lh-small', text: ` · ${words(node.kind)}${complete ? ' · Study complete' : ''}`})));
      details.addEventListener('toggle', () => {
        if (!details.open || details.childElementCount > 1) return;
        append(details, [note('Coverage', node.reason), lessonLinks(node.lessons, navigate),
          ...(relations.has(node.id) ? [h('p', {class: 'lh-small', text: 'Roadmap connections'}),
            h('ul', null, relations.get(node.id).map(value => h('li', {text: value})))] : []),
          sources(node.evidence)]);
      });
      return details;
    }));
  }
  query.addEventListener('input', show);
  show();
  return h('div', {class: 'lh-stack'}, link('Open source roadmap', path.url),
    note('Snapshot', path.snapshot), h('label', {attrs: {for: filterId}, text: 'Filter topics'}), query, result, rows);
}

function careerView(path, navigate) {
  const steps = new Map(path.stages.flatMap(stage => stage.groups.flatMap(group => group.steps)).map(step => [step.id, step.label]));
  const requirements = new Map(path.requirements.map(req => [req.id, req.skill]));
  return h('div', {class: 'lh-stack'}, note('Market', path.market), note('Level', path.seniority),
    note('', path.summary), sources(path.sources), h('details', {class: 'lh-degree-mini'},
      h('summary', {text: 'Role requirements'}), path.requirements.map(req => h('article', null,
        h('h4', {text: req.skill}), note(words(req.classification), req.evidence), sources(req.sources)))),
    path.stages.map(stage => h('details', {class: 'lh-degree-mini'}, h('summary', {text: stage.title}),
      stage.groups.map(group => h('section', null, h('h4', {text: group.title}),
        group.steps.map(step => h('details', {class: 'lh-degree-mini'},
          h('summary', {text: step.label}),
          note('Prerequisites', step.prerequisites.map(id => steps.get(id)).join(' · ')),
          note('Practice', step.practice), note('Done when', step.done), note('Evidence to save', step.artifact),
          note('Skip if', step.skip_if), note('Transfer task', step.transfer_task), note('Lesson gap', step.lesson_gap),
          note('Related skills', (step.requirement_ids || []).map(id => requirements.get(id)).join(' · ')),
          step.project ? h('div', null, note('Project', step.project.scope), note('Constraints', step.project.constraints),
            note('Reproduce', step.project.reproducibility),
            h('ul', null, (step.project.rubric || []).map(item => h('li', {text: item})))) : null,
          lessonLinks(step.lessons, navigate))))))));
}

export function mountLearningPaths(host, {api, navigate, store}) {
  let request = 0;
  let disposed = false;
  const panel = h('div', {class: 'lh-stack'});
  const chooserId = uid('lh-learning-path-select');
  const chooser = h('select', {class: 'lh-input', id: chooserId});
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  async function loadDetail() {
    const value = chooser.value;
    const mine = ++request;
    replace(panel);
    status.textContent = value ? 'Loading path…' : '';
    if (!value) return;
    try {
      const detail = await api.get(`${PATH}/${value}`);
      if (disposed || mine !== request) return;
      status.textContent = '';
      replace(panel, value.startsWith('roadmaps/') ? roadmapView(detail, navigate) : careerView(detail, navigate));
    } catch {
      if (!disposed && mine === request) status.textContent = 'This path could not load.';
    }
  }
  chooser.addEventListener('change', loadDetail);
  const unsubscribe = store.subscribe((state, previous) => {
    if (chooser.value && state.route.view === 'degree' &&
        (previous.route.view !== 'degree' || state.courses !== previous.courses)) loadDetail();
  });
  status.textContent = 'Loading learning paths…';
  host.append(status, panel);
  api.get(PATH).then(index => {
    if (disposed) return;
    const groups = [['roadmaps', 'Skill roadmaps'], ['careers', 'Career paths']];
    if (!groups.some(([key]) => index[key].length)) {
      status.textContent = 'There are no imported learning paths yet.';
      return;
    }
    chooser.append(h('option', {value: '', text: 'Select a roadmap or career path'}),
      ...groups.map(([key, title]) => h('optgroup', {label: title}, index[key].map(entry =>
        h('option', {value: `${key}/${entry.id}`, text: entry.title || words(entry.id)})))));
    host.prepend(h('label', {attrs: {for: chooserId}, text: 'Learning path'}), chooser);
    status.textContent = '';
  }).catch(() => {
    if (!disposed) status.textContent = 'Learning paths could not load.';
  });
  return () => { disposed = true; request += 1; unsubscribe(); };
}
