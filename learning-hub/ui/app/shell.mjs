/** The app frame: skip link, sidebar (course, units and sections with progress), top
 * bar (breadcrumb, section search, appearance), header, view tabs and view panels.
 * Panels are created on first visit and then only hidden, so a view keeps its drafts
 * and state across switches (fixes U15). */
import {h, append, replace, button, bar, createTabs, uid} from './dom.mjs';
import {icon} from './icons.mjs';
import {VIEWS, viewById, mountView} from './views/index.mjs';
import {outlineStats, findSection, percent, formatMinutes, readReadingWidth, writeReadingWidth, readCoursePlace, courseCompletion} from './store.mjs';

const TAB_VIEWS = VIEWS.filter(v => v.placement === 'tab');
const SIDE_VIEWS = VIEWS.filter(v => v.placement === 'side');
const APPEARANCE = [['light', 'Light', 'sun'], ['dark', 'Dark', 'moon'], ['auto', 'Auto', 'auto']];

export function unitNumber(unit, index) {
  if (typeof unit?.number === 'number' && Number.isFinite(unit.number)) return unit.number;
  const m = /^(?:unit|chapter|module|part|lesson)\s+(\d+)\b/i.exec(String(unit?.title || ''));
  if (m) return Number(m[1]);
  const idm = /^u(\d+)$/i.exec(String(unit?.id || ''));
  return idm ? Number(idm[1]) : index + 1;
}

/** "Unit 2 · Continuity", unless the course already numbers its units. */
export function unitLabel(unit, index) {
  return /^(unit|chapter|module|part|lesson)\b/i.test(unit.title) ? unit.title : `Unit ${unitNumber(unit, index)} · ${unit.title}`;
}

const PRIORITY = [[/^\s*(high|critical|foundational|core|essential)/i, 'high', 'High'], [/^\s*med/i, 'medium', 'Medium'], [/^\s*low/i, 'low', 'Low']];

/** "1.3" for the third section of unit 1 (the outline's own number first); '' when the title
 * already starts with a number, so it is never shown twice. */
export function sectionNumber(unit, unitIndex, section, sectionIndex) {
  if (/^\d+(\.\d+)*[.)]?\s/.test(String(section?.title || ''))) return '';
  if (section?.number) return String(section.number);
  return `${unitNumber(unit, unitIndex)}.${sectionIndex + 1}`;
}

/** {key, label} for a contract priority such as "HIGH"; null when absent or unknown. */
export function priorityOf(value) {
  const hit = PRIORITY.find(([rx]) => rx.test(String(value || '')));
  return hit ? {key: hit[1], label: hit[2]} : null;
}

function safeStorage(win) { try { return win?.localStorage || null; } catch { return null; } }

function skeleton(label) {
  return h('div', {class: 'lh-card', attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {state: 'loading'}},
    h('p', {class: 'lh-small', text: label}),
    h('div', {class: 'lh-skeleton', attrs: {'aria-hidden': 'true'}}, h('span'), h('span'), h('span')));
}

function problem(title, message, buttons, state) {
  return h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state}},
    icon('alert'), h('div', null, h('h2', {text: title}), h('p', {text: message}), h('div', {class: 'lh-row'}, buttons)));
}

export function createShell(root, {store, router, theme, ctx, actions, importer}) {
  const doc = root.ownerDocument;
  const win = doc.defaultView || window;
  const storage = safeStorage(doc.defaultView);
  const startWidth = readReadingWidth(storage);
  root.dataset.readingWidth = startWidth;
  store.set({reading: {width: startWidth}});
  const searchStatusId = uid('lh-search-status');
  const openUnits = new Set();
  const panels = new Map();
  const disposers = [];
  let filtering = '';
  let focusTitleNext = false;

  /* ----- frame ----- */
  const skip = h('a', {class: 'lh-skip', href: '#lh-main', text: 'Skip to the lesson',
    onClick: e => { e.preventDefault(); main.focus(); }});
  const courseBox = h('section', {class: 'lh-course-box', attrs: {'aria-label': 'Current course'}});
  const tree = h('nav', {class: 'lh-tree', attrs: {'aria-label': 'Units and sections'}});
  const treeEmpty = h('p', {class: 'lh-small lh-tree-empty', hidden: true, text: 'No section matches that search.'});
  const searchStatus = h('p', {id: searchStatusId, class: 'lh-vh', attrs: {role: 'status', 'aria-live': 'polite'}});
  const sideLinks = h('div', {class: 'lh-side-links', attrs: {role: 'group', 'aria-label': 'More for this course'}},
    SIDE_VIEWS.map(v => h('button', {type: 'button', dataset: {view: v.id}, attrs: {title: v.blurb},
      onClick: () => chooseView(v.id)}, icon(v.icon), h('span', {text: v.label}))));
  const mobileModes = h('nav', {class: 'lh-mobile-modes', attrs: {'aria-label': 'Learning modes'}},
    h('p', {class: 'lh-kicker', text: 'Learning modes'}),
    h('div', {class: 'lh-mobile-mode-grid'}, VIEWS.map(v => h('button', {
      type: 'button', dataset: {view: v.id}, attrs: {title: v.blurb},
      onClick: () => chooseView(v.id),
    }, icon(v.icon), h('span', {text: v.label})))));
  const drawerClose = button('Close course navigation', {icon: 'close', iconOnly: true, cls: 'lh-drawer-close',
    onClick: () => setNavOpen(false)});
  const sidebarId = 'lh-sidebar';
  const sidebar = h('aside', {class: 'lh-sidebar', id: sidebarId, attrs: {'aria-label': 'Course navigation', tabindex: '-1'}},
    h('div', {class: 'lh-brand-row'},
      h('span', {class: 'lh-brand-mark', attrs: {'aria-hidden': 'true'}}, icon('cap')),
      h('div', null, h('div', {class: 'lh-brand', text: 'Learning Hub'}), h('div', {class: 'lh-small', text: 'Your study centre'})),
      drawerClose),
    mobileModes, courseBox, tree, treeEmpty, searchStatus,
    h('div', {class: 'lh-sidebar-footer'}, sideLinks));
  const toggle = button('Show course navigation', {icon: 'menu', iconOnly: true, cls: 'lh-mobile-toggle',
    attrs: {'aria-controls': sidebarId, 'aria-expanded': 'false'}, onClick: () => setNavOpen(shell.dataset.navOpen !== 'true')});
  const crumbs = h('ol');
  const searchInput = h('input', {id: uid('lh-search'), type: 'search', placeholder: 'Search this course', autocomplete: 'off',
    attrs: {'aria-describedby': searchStatusId}, onInput: () => applySearch(searchInput.value)});
  const seg = h('fieldset', {class: 'lh-seg'}, h('legend', {class: 'lh-vh', text: 'Appearance'}),
    APPEARANCE.map(([value, label, name]) => {
      const id = uid('lh-ap');
      return [h('input', {type: 'radio', name: 'lh-appearance', id, value, onChange: () => actions.setAppearance(value)}),
        h('label', {attrs: {for: id, title: value === 'auto' ? 'Follow KiroCrew or your system' : `Always ${label.toLowerCase()}`}}, icon(name), h('span', {text: label}))];
    }));
  const focusToggle = button('Focus mode', {icon: 'target', iconOnly: true, cls: 'lh-focus-toggle',
    attrs: {'aria-pressed': 'false'}, onClick: () => setFocus(shell.dataset.focus !== 'true')});
  const topbar = h('header', {class: 'lh-topbar'},
    h('div', {class: 'lh-topbar-start'}, toggle, h('nav', {class: 'lh-breadcrumb', attrs: {'aria-label': 'Breadcrumb'}}, crumbs)),
    h('div', {class: 'lh-top-tools'},
      h('div', {class: 'lh-search'}, h('label', {class: 'lh-vh', attrs: {for: searchInput.id}, text: 'Search this course'}), icon('search', {size: 16}), searchInput),
      seg, focusToggle));
  const statusSlot = h('div', {class: 'lh-status-slot'});
  const kicker = h('p', {class: 'lh-kicker'});
  const title = h('h1', {class: 'lh-title', attrs: {tabindex: '-1'}});
  const header = h('header', {class: 'lh-header'}, h('div', null, kicker, title));
  const tabs = createTabs({items: TAB_VIEWS, label: 'Learning modes', onSelect: id => router.navigate({view: id})});
  const panelBox = h('div', {class: 'lh-panels'});
  const workspace = h('div', {class: 'lh-workspace'}, header, tabs.el, panelBox);
  const main = h('main', {id: 'lh-main', class: 'lh-content', attrs: {tabindex: '-1'}}, statusSlot, workspace);
  const navScrim = h('button', {type: 'button', class: 'lh-nav-scrim', attrs: {'aria-label': 'Close course navigation', 'aria-hidden': 'true'}, onClick: () => setNavOpen(false)});
  const shell = h('div', {class: 'lh-shell', dataset: {navOpen: 'false'}}, sidebar, navScrim,
    h('div', {class: 'lh-main-shell'}, topbar, main));
  append(root, [skip, shell]);

  function chooseView(id) {
    if (store.get().route.view === id) { setNavOpen(false); return; }
    focusTitleNext = true;
    router.navigate({view: id});
    setNavOpen(false, {restoreFocus: false});
  }

  function setNavOpen(open, {restoreFocus = true} = {}) {
    const wasOpen = shell.dataset.navOpen === 'true';
    shell.dataset.navOpen = String(open);
    toggle.setAttribute('aria-expanded', String(open));
    const label = open ? 'Hide course navigation' : 'Show course navigation';
    toggle.setAttribute('aria-label', label); toggle.title = label;
    sidebar.inert = !open && root.dataset.compact === 'true';
    if (open) sidebar.focus({preventScroll: true});
    else if (wasOpen && restoreFocus && sidebar.contains(doc.activeElement)) toggle.focus({preventScroll: true});
  }

  /** Focus mode removes the course tree and navigation chrome while keeping the
   * current view mounted and the one toggle needed to leave it. Escape is the
   * keyboard equivalent and returns focus to the toggle. */
  function setFocus(open) {
    const on = !!open;
    shell.dataset.focus = String(on);
    focusToggle.setAttribute('aria-pressed', String(on));
    const label = on ? 'Leave focus mode' : 'Enter focus mode';
    focusToggle.setAttribute('aria-label', label);
    focusToggle.title = `${label}. Escape also exits.`;
    if (on) (main.querySelector('.lh-panel:not([hidden])') || main).focus({preventScroll: true});
  }
  const onShellKey = event => {
    if (event.key !== 'Escape') return;
    if (shell.dataset.navOpen === 'true') {
      event.preventDefault();
      setNavOpen(false);
      return;
    }
    if (shell.dataset.focus !== 'true') return;
    event.preventDefault();
    setFocus(false);
    focusToggle.focus();
  };
  doc.addEventListener('keydown', onShellKey);

  /* ----- sidebar ----- */
  function courseTitle(s) {
    const c = s.courses.list.find(x => x.id === s.route.course);
    return c ? c.title : '';
  }

  function renderCourseBox(s) {
    const name = courseTitle(s);
    if (!name) { replace(courseBox, h('div', {class: 'lh-kicker', text: 'Course'}), h('div', {class: 'lh-small', text: s.courses.state === 'loading' ? 'Opening your courses…' : 'No course open'})); return; }
    const ready = s.course.state === 'ready' && s.course.id === s.route.course;
    const stats = ready ? outlineStats(s.course.outline) : null;
    const line = stats && stats.total
      ? `${stats.pct}% done · ${stats.units.length} ${stats.units.length === 1 ? 'unit' : 'units'}`
      : (ready ? 'No sections yet' : 'Opening…');
    replace(courseBox,
      h('div', {class: 'lh-kicker', text: 'Course'}),
      h('div', {class: 'lh-course-name', text: name}),
      bar(stats ? stats.pct : 0, {label: 'Course progress'}),
      h('div', {class: 'lh-small', text: line}),
      s.courses.list.length > 1 ? button('Change course', {icon: 'swap', onClick: openCoursePicker, attrs: {title: 'Open another of your courses'}}) : null);
  }

  function sectionHref(s, unit, section) {
    return router.href({unit: unit.id, section: section.id, view: 'study'});
  }

  function renderTree(s) {
    const ready = s.course.state === 'ready' && s.course.id === s.route.course;
    if (!ready) { replace(tree); return; }
    const units = s.course.outline.units;
    if (s.route.unit) openUnits.add(s.route.unit);
    if (!openUnits.size && units.length) openUnits.add((units[0].id === 'unit-0-foundations' && units[1] ? units[1] : units[0]).id);
    replace(tree, units.map((unit, i) => {
      const done = unit.sections.filter(x => x.done).length, pct = percent(done, unit.sections.length);
      const summary = h('summary', null, h('span', {class: 'lh-unit-title', text: unitLabel(unit, i)}),
        h('span', {class: 'lh-unit-pct', text: `${pct}%`, attrs: {'aria-label': `${pct}% done`}}), bar(pct, {size: 'sm', decorative: true}));
      const details = h('details', {dataset: {unit: unit.id}}, summary,
        h('ul', null, unit.sections.map((section, j) => {
          const current = s.route.unit === unit.id && s.route.section === section.id;
          const num = sectionNumber(unit, i, section, j);
          const prio = priorityOf(section.priority);
          return h('li', {dataset: {title: `${num} ${section.title}`.trim().toLowerCase()}}, h('a', {
            class: `lh-sec${section.done ? ' done' : ''}`, href: sectionHref(s, unit, section),
            attrs: {'aria-current': current ? 'page' : null, 'data-num': num || null},
            onClick: e => { e.preventDefault(); openSection(unit, section); }},
          h('span', {class: 'lh-sec-title', text: section.title}),
          prio ? h('span', {class: `lh-sec-prio lh-prio-${prio.key}`, attrs: {title: `${prio.label} priority`}}, prio.label, h('span', {class: 'lh-vh', text: ' priority'})) : null,
          section.done ? [h('span', {class: 'lh-tick', attrs: {'aria-hidden': 'true'}, text: '✓'}), h('span', {class: 'lh-vh', text: ', done'})] : null));
        })));
      details.open = openUnits.has(unit.id);
      summary.setAttribute('aria-expanded', String(details.open));
      details.addEventListener('toggle', () => {
        summary.setAttribute('aria-expanded', String(details.open));
        if (!filtering) { if (details.open) openUnits.add(unit.id); else openUnits.delete(unit.id); }
      });
      return details;
    }));
    if (filtering) applySearch(searchInput.value, {announce: false});
    keepCurrentVisible();
  }

  /** The open section stays in view inside the sidebar's own scroll area (never the page). */
  function keepCurrentVisible() {
    const a = tree.querySelector('a.lh-sec[aria-current="page"]');
    if (!a || sidebar.scrollHeight <= sidebar.clientHeight || !a.getClientRects().length) return;
    const box = sidebar.getBoundingClientRect(), r = a.getBoundingClientRect();
    if (r.top < box.top + 8) sidebar.scrollTop -= box.top + 32 - r.top;
    else if (r.bottom > box.bottom - 8) sidebar.scrollTop += r.bottom - box.bottom + 32;
  }

  function openSection(unit, section) {
    const before = store.get().route;
    focusTitleNext = true;
    router.navigate({unit: unit.id, section: section.id, view: 'study'});
    setNavOpen(false);
    if (before.unit === unit.id && before.section === section.id && before.view === 'study') {
      focusTitleNext = false;
      const curReading = store.get().reading || {};
      store.set({reading: {...curReading, resyncSeq: (curReading.resyncSeq || 0) + 1}});
      title.focus();
    }
  }

  function applySearch(value, {announce = true} = {}) {
    const q = String(value || '').trim().toLowerCase();
    filtering = q;
    let hits = 0;
    for (const details of tree.querySelectorAll('details')) {
      let unitHits = 0;
      for (const li of details.querySelectorAll('li')) {
        const hit = !q || li.dataset.title.includes(q);
        li.hidden = !hit;
        if (hit) unitHits += 1;
      }
      details.hidden = !!q && !unitHits;
      details.open = q ? unitHits > 0 : openUnits.has(details.dataset.unit);
      hits += unitHits;
    }
    treeEmpty.hidden = !q || hits > 0;
    if (announce) searchStatus.textContent = q ? `${hits} ${hits === 1 ? 'section matches' : 'sections match'}` : '';
  }

  function renderSideLinks(s) {
    for (const b of shell.querySelectorAll('.lh-side-links button, .lh-mobile-modes button')) {
      if (b.dataset.view === s.route.view) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    }
  }

  /* ----- course picker (native dialog; focus starts in the filter field) ----- */
  function openCoursePicker() {
    const s = store.get();
    const filterId = uid('lh-course-filter');
    const list = h('ul', {class: 'lh-choices', attrs: {'aria-label': 'Your courses'}});
    const handle = ctx.dialog({
      title: 'Choose a course',
      description: 'Pick the course you want to work on. Your place in every course is kept.',
      body: () => h('div', null,
        h('label', {class: 'lh-label', attrs: {for: filterId}, text: 'Filter courses'}),
        h('input', {class: 'lh-input', id: filterId, type: 'search', autocomplete: 'off', placeholder: 'Type part of a course name',
          onInput: e => fill(e.target.value),
          onKeydown: e => { if (e.key === 'Enter') { e.preventDefault(); const first = list.querySelector('button'); if (first) first.click(); } }}),
        list),
      actions: [{label: 'Cancel', value: null}],
    });
    function fill(q) {
      const needle = String(q || '').trim().toLowerCase();
      const rows = s.courses.list.filter(c => !needle || c.title.toLowerCase().includes(needle));
      replace(list, rows.length ? rows.map(c => {
        const prog = courseCompletion(c, s.course, storage);
        const rightMeta = c.id === s.route.course ? 'Open now' : (formatMinutes(c.weekMinutes) ? `This week: ${formatMinutes(c.weekMinutes)}` : prog.shortStatus);
        return h('li', null, h('button', {type: 'button', class: 'lh-choice',
          attrs: {'aria-current': c.id === s.route.course ? 'true' : null}, onClick: () => handle.close(c.id)},
        h('strong', {text: c.title}),
        h('span', {class: 'lh-small', text: rightMeta}),
        bar(prog.pct, {size: 'sm', decorative: true}),
        h('span', {class: 'lh-small lh-choice-progress', dataset: {part: 'course-progress'}, text: prog.label})));
      }) : h('li', {class: 'lh-small', text: 'No course matches that name.'}));
    }
    fill('');
    handle.done.then(id => {
      if (id) {
        focusTitleNext = true;
        const place = readCoursePlace(storage, id);
        router.navigate(place ? {course: id, ...place} : {course: id});
      }
    });
  }

  function updateTreeState(s) {
    for (const details of tree.querySelectorAll('details')) {
      const unit = s.course.outline.units.find(u => u.id === details.dataset.unit);
      if (!unit) continue;
      details.querySelectorAll('a.lh-sec').forEach((a, j) => {
        const section = unit.sections[j];
        a.href = sectionHref(s, unit, section);
        if (s.route.unit === unit.id && s.route.section === section.id) a.setAttribute('aria-current', 'page');
        else a.removeAttribute('aria-current');
      });
      if (s.route.unit === unit.id && !details.open && !filtering) { details.open = true; openUnits.add(unit.id); }
      details.querySelector('summary')?.setAttribute('aria-expanded', String(details.open));
    }
    keepCurrentVisible();
  }

  /* ----- main area ----- */
  function renderHeading(s) {
    const name = courseTitle(s);
    const ready = s.course.state === 'ready' && s.course.id === s.route.course;
    const hit = ready && s.route.unit ? findSection(s.course.outline, s.route.unit, s.route.section) : null;
    const view = viewById(s.route.view) || VIEWS[0];
    if (s.route.view === 'degree') {
      kicker.textContent = 'Degree';
      title.textContent = 'Degree position';
      replace(crumbs, [h('li', {text: name || 'Learning'}), h('li', {attrs: {'aria-current': 'page'}, text: 'Degree'})]);
      return;
    }
    const items = name ? [name] : [];
    if (hit) {
      const uNum = unitNumber(hit.unit, hit.unitIndex);
      items.push(`Unit ${uNum}`);
      if (hit.section) {
        kicker.textContent = `Unit ${uNum} · Section ${hit.sectionIndex + 1} of ${hit.unit.sections.length}`;
        title.textContent = hit.section.title;
        items.push(hit.section.title);
      } else { kicker.textContent = `Unit ${uNum}`; title.textContent = hit.unit.title; items[items.length - 1] = unitLabel(hit.unit, hit.unitIndex); }
    } else {
      kicker.textContent = s.route.view === 'home' ? 'Course home' : view.label;
      title.textContent = name || 'Learning Hub';
    }
    replace(crumbs, items.map((text, i) => h('li', {text, attrs: {'aria-current': i === items.length - 1 ? 'page' : null}})));
  }

  /** Loading, error and empty states. Returns true when the workspace can show. */
  let statusKey = null;
  function renderStatus(s) {
    let node = null;
    const name = courseTitle(s);
    const ready = s.course.state === 'ready' && s.course.id === s.route.course;
    const key = [s.courses.state, s.courses.list.length, s.courses.error, s.course.state, s.course.id === s.route.course, s.course.error, name].join('|');
    if (key === statusKey) return !statusSlot.firstChild;
    statusKey = key;
    if (s.courses.state === 'error') {
      node = problem('Your courses could not load', s.courses.error, [button('Try again', {icon: 'retry', primary: true, onClick: actions.retryCourses})], 'courses-error');
    } else if (s.courses.state === 'loading' && !s.courses.list.length) {
      node = skeleton('Opening your courses…');
    } else if (s.courses.state === 'ready' && !s.courses.list.length) {
      node = h('section', {class: 'lh-empty', dataset: {state: 'no-courses'}}, icon('cap', {size: 28}),
        h('h2', {text: 'No courses yet'}),
        h('p', {text: 'Your courses appear here once they are set up. Ask the Learning Hub conductor in KiroCrew to add one.'}));
    } else if (s.course.state === 'error' && s.course.id === s.route.course) {
      node = problem(`${name || 'This course'} could not open`, s.course.error, [
        button('Try again', {icon: 'retry', primary: true, onClick: actions.retryCourse}),
        s.courses.list.length > 1 ? button('Choose another course', {icon: 'swap', onClick: openCoursePicker}) : null], 'course-error');
    } else if (!ready) {
      node = skeleton(name ? `Opening ${name}…` : 'Opening your course…');
    }
    const keepFocus = statusSlot.contains(doc.activeElement);
    replace(statusSlot, node);
    workspace.hidden = !!node;
    if (keepFocus && node) { const b = node.querySelector('button'); if (b) b.focus(); }
    else if (keepFocus && !node) title.focus();
    return !node;
  }

  function panelFor(id) {
    if (panels.has(id)) return panels.get(id).el;
    const view = viewById(id);
    const tab = view.placement === 'tab';
    const el = h('section', {id: tab ? tabs.panelId(id) : `lh-panel-${id}`, class: 'lh-panel', dataset: {view: id},
      attrs: tab ? {role: 'tabpanel', 'aria-labelledby': tabs.tabId(id), tabindex: '0'} : {role: 'region', 'aria-label': view.label, tabindex: '-1'}});
    panelBox.appendChild(el);
    panels.set(id, {el, dispose: mountView(id, el, ctx, {importer})});
    return el;
  }

  function showView(s) {
    const id = viewById(s.route.view) ? s.route.view : 'home';
    const active = panelFor(id);
    for (const {el} of panels.values()) el.hidden = el !== active;
    tabs.select(viewById(id).placement === 'tab' ? id : null);
    renderSideLinks(s);
    const selected = tabs.el.querySelector('[role="tab"][aria-selected="true"]');
    const tabBox = tabs.el.getBoundingClientRect(), selectedBox = selected?.getBoundingClientRect();
    if (selected && selectedBox && (selectedBox.left < tabBox.left || selectedBox.right > tabBox.right)
        && typeof selected.scrollIntoView === 'function') {
      win.requestAnimationFrame(() => selected.scrollIntoView({block: 'nearest', inline: 'center'}));
    }
  }

  /* ----- render loop ----- */
  let renderedOutline = null;
  function render(s, prev) {
    if (s.reading && s.reading !== prev.reading) {
      root.dataset.readingWidth = s.reading.width;
      if (prev.reading) writeReadingWidth(storage, s.reading.width);
    }
    shell.dataset.view = s.route?.view || 'home';
    const coursesChanged = s.courses !== prev.courses || s.course !== prev.course || s.route?.course !== prev.route?.course;
    if (coursesChanged) renderCourseBox(s);
    const ready = s.course.state === 'ready' && s.course.id === s.route.course;
    if (!ready) { renderedOutline = null; replace(tree); }
    else if (s.course.outline !== renderedOutline) { renderedOutline = s.course.outline; renderTree(s); }
    else if (s.route !== prev.route) updateTreeState(s);
    if (s.theme !== prev.theme) for (const r of seg.querySelectorAll('input')) r.checked = r.value === s.theme.pref;
    renderHeading(s);
    if (renderStatus(s)) {
      showView(s);
      if (focusTitleNext) { focusTitleNext = false; title.focus(); }
    }
  }
  disposers.push(store.subscribe(render));
  render(store.get(), {});
  for (const r of seg.querySelectorAll('input')) r.checked = r.value === theme.pref();
  let widthObserver = null;
  if (typeof win.ResizeObserver === 'function') {
    widthObserver = new win.ResizeObserver(entries => {
      const width = entries[0]?.contentRect?.width || root.getBoundingClientRect().width;
      const compact = width <= 1080;
      root.dataset.compact = String(compact);
      if (!compact && shell.dataset.navOpen === 'true') setNavOpen(false, {restoreFocus: false});
      sidebar.inert = compact && shell.dataset.navOpen !== 'true';
    });
    widthObserver.observe(root);
    root.dataset.compact = String(root.getBoundingClientRect().width <= 1080);
    sidebar.inert = root.dataset.compact === 'true';
  }

  return {
    dispose() {
      for (const fn of disposers) fn();
      for (const {dispose} of panels.values()) dispose();
      panels.clear();
      if (widthObserver) widthObserver.disconnect();
      doc.removeEventListener('keydown', onShellKey);
      skip.remove(); shell.remove();
      delete root.dataset.readingWidth;
      delete root.dataset.compact;
    },
  };
}
