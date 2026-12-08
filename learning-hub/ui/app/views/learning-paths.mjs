import {append, bar, button, h, replace, uid} from '../dom.mjs';
import {buildCareerDiagram, buildRoadmapDiagram} from './roadmap-diagram.mjs';

const PATH = '/apps/learning-hub/api/study/learning-paths';
const words = (value) => String(value || '').replaceAll('-', ' ');

// Ordered easiest -> hardest with realistic full-mastery hour estimates.
const SKILL_META = {
  'git-github': {order: 1, hours: 25},
  'docker': {order: 2, hours: 30},
  'ux-design': {order: 3, hours: 30},
  'python': {order: 4, hours: 45},
  'linux': {order: 5, hours: 45},
  'data-analyst': {order: 6, hours: 45},
  'aws': {order: 7, hours: 55},
  'full-stack': {order: 8, hours: 55},
  'postgresql-dba': {order: 9, hours: 65},
  'ai-data-scientist': {order: 10, hours: 70},
  'ios': {order: 11, hours: 75},
  'rust': {order: 12, hours: 80},
  'machine-learning': {order: 13, hours: 90},
  'ai-engineer': {order: 14, hours: 110},
};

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

function roadmapHours(entry) {
  return entry?.hours || SKILL_META[entry?.id]?.hours || null;
}

function sortRoadmaps(roadmaps) {
  return [...roadmaps].sort((a, b) => {
    const oa = SKILL_META[a.id]?.order ?? 999;
    const ob = SKILL_META[b.id]?.order ?? 999;
    if (oa !== ob) return oa - ob;
    return (a.nodes || 0) - (b.nodes || 0);
  });
}

export function cleanCoverageText(text) {
  if (!text) return '';
  return String(text)
    .replace(/\s*\(verified by audit[^)]*\)/gi, '')
    .replace(/;\s*the missing part is taught in new course\s+([a-z0-9-]+),\s*(sections?)\s+([^;]+?)(?=\.(?:\s|$)|;|$)\.?/gi,
      (_, course, secWord, secs) => `; additional coverage in ${words(course)} (${secWord.toLowerCase()} ${secs.trim()}).`)
    .replace(/^Taught in new course\s+([a-z0-9-]+),\s*(sections?)\s+([^;]+?)(?=\.(?:\s|$)|;|$)\.?/i,
      (_, course, secWord, secs) => `Covered in ${words(course)} (${secWord.toLowerCase()} ${secs.trim()}).`)
    .replace(/\s{2,}/g, ' ')
    .trim();
}

function link(label, url) {
  if (typeof url !== 'string' || !/^https?:\/\//i.test(url)) return null;
  return h('a', {text: label, attrs: {href: url, target: '_blank', rel: 'noopener noreferrer'}});
}

function note(label, text) {
  if (!text) return null;
  return h('p', {class: 'lh-small lh-paths-note'}, label ? h('strong', {text: `${label}: `}) : null, text);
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
        : h('span', {class: 'lh-paths-lesson-title', text: lesson.title}),
      h('span', {
        class: 'lh-badge lh-paths-status-badge',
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

function renderNodeBody(node, relations, navigate, coursesList) {
  const reason = cleanCoverageText(node.reason);
  const relList = relations.get(node.id) || [];
  return [
    note('Coverage', reason),
    lessonLinks(node.lessons, navigate, coursesList),
    ...(relList.length ? [
      h('p', {class: 'lh-small lh-paths-note'}, h('strong', {text: 'Roadmap connections'})),
      h('ul', {class: 'lh-paths-connections'}, relList.map(value => h('li', {class: 'lh-badge', text: value}))),
    ] : []),
    sources(node.evidence),
  ].filter(Boolean);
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

  const completeCount = path.nodes.filter(n => {
    const lessons = n.lessons || [];
    return lessons.length > 0 && lessons.every(l => l.completed);
  }).length;
  const pctDone = path.nodes.length ? Math.round((completeCount / path.nodes.length) * 100) : 0;
  const estHours = roadmapHours({id: path.id, hours: path.hours});
  const headerCard = h('section', {class: 'lh-card lh-paths-detail-head'},
    h('div', {class: 'lh-paths-detail-top'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: 'Skill roadmap'}),
        h('h3', {text: path.title || words(path.id)}),
        note('Snapshot', path.snapshot)),
      h('div', {class: 'lh-paths-head-actions'},
        estHours ? h('span', {class: 'lh-badge', text: `~${estHours}h est.`}) : null,
        h('span', {class: 'lh-badge', dataset: {complete: completeCount === path.nodes.length && path.nodes.length > 0 ? 'true' : 'false'},
          text: `${completeCount}/${path.nodes.length} topics done`}),
        link('Open source roadmap', path.url))),
    bar(pctDone, {size: 'sm', decorative: true}));

  const inspector = h('section', {class: 'lh-card lh-paths-inspector', hidden: true, dataset: {part: 'roadmap-inspector'}});
  function showInspector(node, {viaKeyboard = false, triggerEl = null, clearSelection = null} = {}) {
    const lessons = node.lessons || [];
    const complete = lessons.length > 0 && lessons.every(l => l.completed);
    const heading = h('h4', {text: node.label, attrs: {tabindex: '-1'}});
    inspector.hidden = false;
    replace(inspector,
      h('div', {class: 'lh-paths-detail-top'},
        h('div', null,
          h('div', {class: 'lh-kicker', text: `Selected topic · ${words(node.kind)}`}),
          heading),
        h('div', {class: 'lh-paths-head-actions'},
          h('span', {class: 'lh-badge', dataset: {complete: complete ? 'true' : 'false'},
            text: complete ? 'Study complete' : `${lessons.length} lessons`}),
          button('Close', {cls: 'lh-paths-chip', onClick: () => {
            clearSelection?.();
            inspector.hidden = true;
            if (viaKeyboard && triggerEl?.focus) triggerEl.focus();
          }}))),
      ...renderNodeBody(node, relations, navigate, coursesList));
    if (viaKeyboard) heading.focus();
  }

  const diagram = buildRoadmapDiagram(path, {onSelectNode: showInspector});

  const filterBtns = [];
  function show() {
    const term = query.value.trim().toLowerCase();
    const filtered = path.nodes.filter(node => {
      const lessons = node.lessons || [];
      const complete = lessons.length > 0 && lessons.every(l => l.completed);
      if (statusFilter === 'done' && !complete) return false;
      if (statusFilter === 'pending' && complete) return false;
      return `${node.label} ${node.kind} ${node.status}`.toLowerCase().includes(term);
    });
    for (const btn of filterBtns) {
      btn.setAttribute('aria-pressed', btn.dataset.status === statusFilter ? 'true' : 'false');
    }
    result.textContent = `${filtered.length} of ${path.nodes.length} topics`;
    replace(rows, filtered.map(node => {
      const lessons = node.lessons || [];
      const complete = lessons.length > 0 && lessons.every(lesson => lesson.completed);
      const details = h('details', {class: 'lh-degree-mini lh-paths-topic-card'},
        h('summary', null, node.label,
          h('span', {class: 'lh-small', text: ` · ${words(node.kind)}${complete ? ' · Study complete' : ''}`})));
      details.addEventListener('toggle', () => {
        if (!details.open || details.childElementCount > 1) return;
        append(details, renderNodeBody(node, relations, navigate, coursesList));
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
  return h('div', {class: 'lh-stack'}, headerCard, diagram, inspector,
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
          h('span', {class: 'lh-badge', text: `${path.requirements.length} skills`}),
          h('span', {class: 'lh-badge', text: `${path.stages.length} stages`}),
          h('span', {class: 'lh-badge', text: `${projectsCount} portfolio projects`}))),
      h('span', {
        class: 'lh-badge',
        dataset: {complete: lessonTotals.total > 0 && lessonTotals.done === lessonTotals.total ? 'true' : 'false'},
        text: `${lessonTotals.done}/${lessonTotals.total} lessons complete`,
      })),
    note('Market', path.market),
    note('Level', path.seniority),
    path.summary ? h('p', {class: 'lh-small', text: path.summary}) : null,
    bar(overallPct, {size: 'sm', decorative: true}),
    sources(path.sources));

  const reqDetails = h('details', {class: 'lh-degree-mini lh-paths-skills-panel', attrs: expandedByDefault ? {open: true} : {}},
    h('summary', null,
      h('strong', {text: 'Role requirements'}),
      h('span', {class: 'lh-small', text: ` · ${path.requirements.length} core & specialist skills`})),
    h('ul', {class: 'lh-paths-req-list'},
      path.requirements.map(req => h('li', {class: 'lh-paths-req-item'},
        h('div', {class: 'lh-paths-req-head'},
          h('h4', {text: req.skill}),
          req.classification ? h('span', {class: 'lh-badge', text: words(req.classification)}) : null),
        req.evidence ? h('p', {class: 'lh-small', text: req.evidence}) : null,
        sources(req.sources)))));

  let openedFirstIncomplete = false;
  const stageNodes = path.stages.map((stage, idx) => {
    const stageSteps = stage.groups.flatMap(g => g.steps);
    const stLessons = stageSteps.flatMap(s => s.lessons || []);
    const stCount = countLessons(stLessons);
    const stComplete = stCount.total > 0 && stCount.done === stCount.total;
    const shouldOpen = expandedByDefault && !stComplete && !openedFirstIncomplete;
    if (shouldOpen) openedFirstIncomplete = true;
    const stageMatch = /^Stage\s+(\d+)\s*:\s*(.*)$/i.exec(String(stage.title || ''));
    const stageNum = stageMatch ? stageMatch[1] : String(stage.stage ?? stage.number ?? (idx + 1));
    const stageLabel = (stageMatch ? stageMatch[2] : stage.title) || `Stage ${stageNum}`;

    return h('details', {class: 'lh-degree-mini lh-paths-stage', attrs: shouldOpen ? {open: true} : {}},
      h('summary', null,
        h('div', {class: 'lh-paths-stage-head'},
          h('span', {class: 'lh-kicker', text: `Stage ${stageNum}`}),
          h('span', {class: 'lh-paths-stage-title', text: stageLabel})),
        h('span', {class: 'lh-badge', dataset: {complete: stComplete ? 'true' : 'false'},
          text: `${stCount.done}/${stCount.total} lessons`})),
      h('div', {class: 'lh-paths-groups-grid'},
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
              note('Prerequisites', (step.prerequisites || []).map(id => steps.get(id)).filter(Boolean).join(' · ')),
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
          })))));
  });

  const careerDiagram = buildCareerDiagram(path, {
    onSelectStage: (idx, _stage, {viaKeyboard = false} = {}) => {
      const target = stageNodes[idx];
      if (!target) return;
      target.open = true;
      target.scrollIntoView({behavior: 'smooth', block: 'start'});
      if (viaKeyboard) target.querySelector('summary')?.focus();
    },
  });

  return h('div', {class: 'lh-stack'}, overview, careerDiagram, reqDetails,
    h('div', {class: 'lh-paths-stages-grid'}, ...stageNodes));
}

export function mountLearningPaths(host, {api, navigate, store}, {defaultSelected = false, routeView = 'degree'} = {}) {
  let request = 0;
  let disposed = false;
  let selectedPath = '';
  const explorer = h('div', {class: 'lh-paths-explorer'});
  const panel = h('div', {class: 'lh-stack'});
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
    const value = selectedPath;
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
    selectedPath = value;
    loadDetail();
  }

  const unsubscribe = store.subscribe((state, previous) => {
    if (selectedPath && state.route.view === routeView &&
        (previous.route.view !== routeView || state.courses !== previous.courses)) loadDetail();
  });

  status.textContent = 'Loading learning paths…';
  host.append(explorer, status, panel);
  api.get(PATH).then(index => {
    if (disposed) return;
    const careers = index.careers || [];
    const roadmaps = sortRoadmaps(index.roadmaps || []);
    if (!careers.length && !roadmaps.length) {
      status.textContent = 'There are no imported learning paths yet.';
      return;
    }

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
        h('span', {class: 'lh-small', text: 'Sorted easiest → hardest · estimated hours to learn fully'})),
      h('div', {class: 'lh-paths-chips'}, roadmaps.map(entry => {
        const val = `roadmaps/${entry.id}`;
        const label = roadmapLabel(entry);
        const hours = roadmapHours(entry);
        const btn = button(`${label}${hours ? ` · ~${hours}h` : ''}`, {
          cls: 'lh-paths-chip',
          onClick: () => selectValue(val),
        });
        cardButtons.set(val, btn);
        return btn;
      }))) : null;

    replace(explorer, careersRow, roadmapsRow);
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
