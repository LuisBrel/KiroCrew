import {append, bar, button, h, replace, uid} from '../dom.mjs';

const PATH = '/apps/learning-hub/api/study/learning-paths';
const words = (value) => String(value || '').replaceAll('-', ' ');

let lastSelection = '';

function courseTagFor(courseId, coursesList = []) {
  const found = (coursesList || []).find(c => c.id === courseId);
  const title = found?.title || '';
  const m = /^\(([^)]+)\)/.exec(title);
  if (m) return m[1];
  return title || words(courseId);
}

function roadmapLabel(entry) {
  return entry.title || words(entry.id);
}

function link(label, url) {
  if (typeof url !== 'string' || !/^https?:\/\//i.test(url)) return null;
  return h('a', {text: label, attrs: {href: url, target: '_blank', rel: 'noopener noreferrer'}});
}

function note(label, text) {
  if (!text) return null;
  return h('p', {class: 'lh-small'}, label ? h('strong', {text: `${label}: `}) : null, text);
}

function sources(evidence) {
  const publicSources = evidence?.public || [];
  const internal = evidence?.internal_snapshot_count || 0;
  if (!publicSources.length && !internal) return null;
  return h('details', {class: 'lh-paths-sources'}, h('summary', {text: `Sources (${publicSources.length + (internal ? 1 : 0)})`}),
    internal ? h('p', {class: 'lh-small', text: `${internal} entries from the internal hiring snapshot`}) : null,
    h('ul', null, publicSources.map(source => h('li', null,
      link(source.title, source.url) || source.title,
      ` · ${source.status} · ${source.accessed_on}`))));
}

function lessonLinks(lessons, navigate, coursesList) {
  if (!lessons?.length) return null;
  return h('ul', {class: 'lh-degree-modules lh-paths-lessons'}, lessons.map(lesson => {
    const tag = courseTagFor(lesson.course_id, coursesList);
    return h('li', {class: 'lh-paths-lesson-row'},
      h('span', {class: 'lh-badge lh-paths-course-badge', text: tag}),
      lesson.available
        ? button(lesson.title, {cls: 'lh-paths-lesson-btn', onClick: () => navigate({
            view: 'study', course: lesson.course_id, unit: lesson.unit_id, section: lesson.section_id,
          })})
        : h('span', {text: lesson.title}),
      h('span', {
        class: 'lh-badge',
        dataset: {complete: lesson.completed ? 'true' : 'false'},
        text: lesson.completed ? 'Study complete' : lesson.available ? 'To study' : 'Course pending',
      }));
  }));
}

function countLessons(items) {
  let total = 0, done = 0;
  for (const l of items || []) {
    total += 1;
    if (l.completed) done += 1;
  }
  return {done, total};
}

function roadmapView(path, navigate, coursesList) {
  const rows = h('div', {class: 'lh-stack'});
  const filterId = uid('lh-learning-path-filter');
  const query = h('input', {class: 'lh-input', id: filterId, type: 'search', placeholder: 'Search topics'});
  const result = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  let statusFilter = 'all';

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

  const completeCount = path.nodes.filter(n => n.lessons.length > 0 && n.lessons.every(l => l.completed)).length;
  const pctDone = path.nodes.length ? Math.round((completeCount / path.nodes.length) * 100) : 0;
  const headerCard = h('section', {class: 'lh-card lh-paths-detail-head'},
    h('div', {class: 'lh-paths-detail-top'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: 'Skill roadmap'}),
        h('h3', {text: path.title || words(path.id)}),
        note('Snapshot', path.snapshot)),
      h('div', {class: 'lh-paths-head-actions'},
        h('span', {class: 'lh-badge', dataset: {complete: completeCount === path.nodes.length && path.nodes.length > 0 ? 'true' : 'false'},
          text: `${completeCount}/${path.nodes.length} topics done`}),
        link('Open source roadmap', path.url))),
    bar(pctDone, {size: 'sm', decorative: true}));

  const filterBtns = [];
  function show() {
    const term = query.value.trim().toLowerCase();
    const filtered = path.nodes.filter(node => {
      const complete = node.lessons.length > 0 && node.lessons.every(l => l.completed);
      if (statusFilter === 'done' && !complete) return false;
      if (statusFilter === 'pending' && complete) return false;
      return `${node.label} ${node.kind} ${node.status}`.toLowerCase().includes(term);
    });
    for (const btn of filterBtns) {
      btn.setAttribute('aria-pressed', btn.dataset.status === statusFilter ? 'true' : 'false');
    }
    result.textContent = `${filtered.length} of ${path.nodes.length} topics`;
    replace(rows, filtered.map(node => {
      const complete = node.lessons.length > 0 && node.lessons.every(lesson => lesson.completed);
      const details = h('details', {class: 'lh-degree-mini'},
        h('summary', null, node.label,
          h('span', {class: 'lh-small', text: ` · ${words(node.kind)}${complete ? ' · Study complete' : ''}`})));
      details.addEventListener('toggle', () => {
        if (!details.open || details.childElementCount > 1) return;
        append(details, [note('Coverage', node.reason), lessonLinks(node.lessons, navigate, coursesList),
          ...(relations.has(node.id) ? [h('p', {class: 'lh-small', text: 'Roadmap connections'}),
            h('ul', null, relations.get(node.id).map(value => h('li', {text: value})))] : []),
          sources(node.evidence)]);
      });
      return details;
    }));
  }

  for (const [key, label] of [['all', 'All'], ['pending', 'Remaining'], ['done', 'Done']]) {
    const btn = button(label, {
      cls: 'lh-paths-chip',
      onClick: () => { statusFilter = key; show(); },
    });
    btn.dataset.status = key;
    filterBtns.push(btn);
  }

  query.addEventListener('input', show);
  show();
  return h('div', {class: 'lh-stack'}, headerCard,
    h('div', {class: 'lh-paths-toolbar'},
      h('div', {class: 'lh-paths-search'},
        h('label', {class: 'lh-label', attrs: {for: filterId}, text: 'Filter topics'}), query),
      h('div', {class: 'lh-paths-chips', attrs: {role: 'group', 'aria-label': 'Filter by study status'}}, filterBtns)),
    result, rows);
}

function careerView(path, navigate, coursesList, {expandedByDefault = false} = {}) {
  const allSteps = path.stages.flatMap(stage => stage.groups.flatMap(group => group.steps));
  const steps = new Map(allSteps.map(step => [step.id, step.label]));
  const requirements = new Map(path.requirements.map(req => [req.id, req]));
  const allLessons = allSteps.flatMap(step => step.lessons || []);
  const lessonTotals = countLessons(allLessons);
  const projectsCount = allSteps.filter(step => step.project).length;
  const overallPct = lessonTotals.total ? Math.round((lessonTotals.done / lessonTotals.total) * 100) : 0;

  const overview = h('section', {class: 'lh-card lh-paths-detail-head'},
    h('div', {class: 'lh-paths-detail-top'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: 'Career path structure'}),
        h('h3', {text: path.title || words(path.id) || 'Career path'}),
        h('div', {class: 'lh-paths-meta-pills'},
          path.market ? h('span', {class: 'lh-badge', text: `Market: ${path.market}`}) : null,
          path.seniority ? h('span', {class: 'lh-badge', text: `Level: ${path.seniority}`}) : null,
          h('span', {class: 'lh-badge', text: `${path.requirements.length} skills`}),
          h('span', {class: 'lh-badge', text: `${path.stages.length} stages`}),
          h('span', {class: 'lh-badge', text: `${projectsCount} portfolio projects`}))),
      h('span', {
        class: 'lh-badge',
        dataset: {complete: lessonTotals.total > 0 && lessonTotals.done === lessonTotals.total ? 'true' : 'false'},
        text: `${lessonTotals.done}/${lessonTotals.total} lessons complete`,
      })),
    path.summary ? h('p', {class: 'lh-small', text: path.summary}) : null,
    bar(overallPct, {size: 'sm', decorative: true}),
    sources(path.sources));

  const reqDetails = h('details', {class: 'lh-degree-mini lh-paths-skills-panel', attrs: expandedByDefault ? {open: true} : {}},
    h('summary', null,
      h('strong', {text: 'Role requirements'}),
      h('span', {class: 'lh-small', text: ` · ${path.requirements.length} core & specialist skills`})),
    h('div', {class: 'lh-paths-skill-grid'},
      path.requirements.map(req => h('article', {class: 'lh-paths-skill-card'},
        h('div', {class: 'lh-paths-skill-head'},
          h('h4', {text: req.skill}),
          req.classification ? h('span', {class: 'lh-badge', text: words(req.classification)}) : null),
        req.evidence ? h('p', {class: 'lh-small', text: req.evidence}) : null,
        sources(req.sources)))));

  let openedFirstIncomplete = false;
  const stageNodes = path.stages.map(stage => {
    const stageSteps = stage.groups.flatMap(g => g.steps);
    const stLessons = stageSteps.flatMap(s => s.lessons || []);
    const stCount = countLessons(stLessons);
    const stComplete = stCount.total > 0 && stCount.done === stCount.total;
    const shouldOpen = expandedByDefault && !stComplete && !openedFirstIncomplete;
    if (shouldOpen) openedFirstIncomplete = true;

    return h('details', {class: 'lh-degree-mini lh-paths-stage', attrs: shouldOpen ? {open: true} : {}},
      h('summary', null,
        h('span', {text: stage.title}),
        h('span', {class: 'lh-badge', dataset: {complete: stComplete ? 'true' : 'false'},
          text: `${stCount.done}/${stCount.total} lessons`})),
      stage.groups.map(group => h('section', {class: 'lh-paths-group'},
        h('h4', {text: group.title}),
        group.steps.map(step => {
          const stepCount = countLessons(step.lessons);
          const stepDone = stepCount.total > 0 && stepCount.done === stepCount.total;
          const relSkills = (step.requirement_ids || []).map(id => requirements.get(id)?.skill).filter(Boolean);
          return h('details', {class: 'lh-degree-mini lh-paths-step'},
            h('summary', null,
              h('span', {text: step.label}),
              h('span', {class: 'lh-badge', dataset: {complete: stepDone ? 'true' : 'false'},
                text: stepCount.total ? `${stepCount.done}/${stepCount.total}` : 'milestone'})),
            relSkills.length ? h('div', {class: 'lh-paths-meta-pills'},
              relSkills.map(skill => h('span', {class: 'lh-badge lh-paths-skill-pill', text: skill}))) : null,
            note('Prerequisites', step.prerequisites.map(id => steps.get(id)).join(' · ')),
            note('Practice', step.practice),
            note('Done when', step.done),
            note('Evidence to save', step.artifact),
            note('Skip if', step.skip_if),
            note('Transfer task', step.transfer_task),
            note('Lesson gap', step.lesson_gap),
            step.project ? h('div', {class: 'lh-paths-project-box'},
              note('Project', step.project.scope),
              note('Constraints', step.project.constraints),
              note('Reproduce', step.project.reproducibility),
              h('ul', null, (step.project.rubric || []).map(item => h('li', {text: item})))) : null,
            lessonLinks(step.lessons, navigate, coursesList));
        }))));
  });

  return h('div', {class: 'lh-stack'}, overview, reqDetails, ...stageNodes);
}

export function mountLearningPaths(host, {api, navigate, store}, {defaultSelected = false, routeView = 'degree'} = {}) {
  let request = 0;
  let disposed = false;
  const explorer = h('div', {class: 'lh-paths-explorer'});
  const panel = h('div', {class: 'lh-stack'});
  const chooserId = uid('lh-learning-path-select');
  const chooser = h('select', {class: 'lh-input', id: chooserId});
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const cardButtons = new Map();

  function syncActiveCards(value) {
    for (const [key, btn] of cardButtons.entries()) {
      const active = key === value;
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      btn.dataset.active = active ? 'true' : 'false';
    }
  }

  async function loadDetail() {
    const value = chooser.value;
    if (value) lastSelection = value;
    syncActiveCards(value);
    const mine = ++request;
    replace(panel);
    status.textContent = value ? 'Loading path…' : '';
    if (!value) return;
    try {
      const detail = await api.get(`${PATH}/${value}`);
      if (disposed || mine !== request) return;
      status.textContent = '';
      const coursesList = store.get().courses?.list || [];
      replace(panel, value.startsWith('roadmaps/')
        ? roadmapView(detail, navigate, coursesList)
        : careerView(detail, navigate, coursesList, {expandedByDefault: defaultSelected}));
    } catch {
      if (!disposed && mine === request) status.textContent = 'This path could not load.';
    }
  }

  function selectValue(value) {
    chooser.value = value;
    loadDetail();
  }

  chooser.addEventListener('change', loadDetail);
  const unsubscribe = store.subscribe((state, previous) => {
    if (chooser.value && state.route.view === routeView &&
        (previous.route.view !== routeView || state.courses !== previous.courses)) loadDetail();
  });

  status.textContent = 'Loading learning paths…';
  host.append(explorer, status, panel);
  api.get(PATH).then(index => {
    if (disposed) return;
    const careers = index.careers || [];
    const roadmaps = index.roadmaps || [];
    const groups = [['careers', 'Career paths'], ['roadmaps', 'Skill roadmaps']];
    if (!careers.length && !roadmaps.length) {
      status.textContent = 'There are no imported learning paths yet.';
      return;
    }

    chooser.append(h('option', {value: '', text: 'Select a career path or skill roadmap'}),
      ...groups.map(([key, title]) => h('optgroup', {label: title}, (index[key] || []).map(entry =>
        h('option', {value: `${key}/${entry.id}`, text: key === 'careers' ? (entry.title || words(entry.id)) : roadmapLabel(entry)})))));

    const chooserRow = h('div', {class: 'lh-paths-select-row'},
      h('label', {class: 'lh-label', attrs: {for: chooserId}, text: 'Learning path'}),
      chooser);

    const careersRow = careers.length ? h('section', {class: 'lh-paths-catalog-block'},
      h('div', {class: 'lh-paths-block-head'},
        h('h3', {text: `Career paths (${careers.length})`}),
        h('span', {class: 'lh-small', text: 'Role skills, structured stages & portfolio projects'})),
      h('div', {class: 'lh-paths-cards'}, careers.map(entry => {
        const val = `careers/${entry.id}`;
        const btn = button('', {
          cls: 'lh-path-card',
          onClick: () => selectValue(val),
        });
        btn.replaceChildren(
          h('strong', {text: entry.title || words(entry.id)}),
          h('span', {class: 'lh-small', text: entry.stages ? `${entry.stages} structured stages · skills & projects` : 'Skills, stages & projects'}));
        cardButtons.set(val, btn);
        return btn;
      }))) : null;

    const roadmapsRow = roadmaps.length ? h('section', {class: 'lh-paths-catalog-block'},
      h('div', {class: 'lh-paths-block-head'},
        h('h3', {text: `Skill roadmaps (${roadmaps.length})`}),
        h('span', {class: 'lh-small', text: 'Topic-by-topic roadmaps mapped to Study lessons'})),
      h('div', {class: 'lh-paths-chips'}, roadmaps.map(entry => {
        const val = `roadmaps/${entry.id}`;
        const label = roadmapLabel(entry);
        const btn = button(`${label}${entry.nodes ? ` · ${entry.nodes}` : ''}`, {
          cls: 'lh-paths-chip',
          onClick: () => selectValue(val),
        });
        cardButtons.set(val, btn);
        return btn;
      }))) : null;

    replace(explorer, careersRow, roadmapsRow, chooserRow);
    status.textContent = '';

    if (defaultSelected) {
      const initial = (lastSelection && cardButtons.has(lastSelection) && lastSelection)
        || (careers[0] && `careers/${careers[0].id}`)
        || (roadmaps[0] && `roadmaps/${roadmaps[0].id}`)
        || '';
      if (initial) selectValue(initial);
    }
  }).catch(() => {
    if (!disposed) status.textContent = 'Learning paths could not load.';
  });

  return () => { disposed = true; request += 1; unsubscribe(); };
}
