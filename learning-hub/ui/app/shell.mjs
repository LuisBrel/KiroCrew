/** The app frame: skip link, sidebar (course, units and sections with progress), top
 * bar (breadcrumb, section search, appearance), header, view tabs and view panels.
 * Panels are created on first visit and then only hidden, so a view keeps its drafts
 * and state across switches (fixes U15). */
import {h, append, replace, button, bar, createTabs, uid} from './dom.mjs';
import {icon} from './icons.mjs';
import {installBugReporter} from './bug-reporter.mjs';
import {VIEWS, viewById, mountView} from './views/index.mjs';
import {outlineStats, findSection, percent, formatMinutes, READING_WIDTHS, readReadingWidth, writeReadingWidth, setReadingWidth, readCoursePlace, courseCompletion} from './store.mjs';

const CORE_COURSE_IDS = new Set([
  'math-analysis', 'computer-vision', 'statistics', 'artificial-intelligence',
  'german', 'python', 'cloud-computing', 'oop-functional-python', 'sql-databases',
  'german-c1', 'spanish', 'research-methods',
  'interdisciplinary-knowledge', 'communication-business',
]);
const TAB_VIEWS = VIEWS.filter(v => v.placement === 'tab');
const SIDE_VIEWS = VIEWS.filter(v => v.placement === 'side');
const SIDEBAR_ONLY_VIEWS = new Set(['notes', 'sources', 'owner']);
const APPEARANCE = [['light', 'Light', 'sun'], ['dark', 'Dark', 'moon'], ['auto', 'Auto', 'auto']];
const WIDTH_LABELS = {comfortable: ['Comfortable', 'A narrower reading column'],
  wide: ['Wide', 'A wide reading column'], full: ['Full', 'Use the whole width of the window']};

export function unitNumber(unit, index) {
  if (typeof unit?.number === 'number' && Number.isFinite(unit.number)) return unit.number;
  if (typeof unit?.number === 'string' && /^\d+$/.test(unit.number.trim())) return Number(unit.number.trim());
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
  if (/^(?:P?\d+)(?:\.\d+)*[.)]?\s/.test(String(section?.title || ''))) return '';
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
    h('div', {class: 'lh-mobile-mode-grid'}, VIEWS.filter(v => v.placement !== 'alias').map(v => h('button', {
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
  let activeHitIndex = -1;
  function updateActiveOption(index) {
    const rows = Array.from(searchPanel.querySelectorAll('button.lh-search-hit-row'));
    if (!rows.length) { activeHitIndex = -1; searchInput.removeAttribute('aria-activedescendant'); return; }
    activeHitIndex = ((index % rows.length) + rows.length) % rows.length;
    rows.forEach((btn, i) => {
      if (!btn.id) btn.id = uid('lh-search-opt');
      const on = i === activeHitIndex;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-selected', String(on));
      if (on) {
        searchInput.setAttribute('aria-activedescendant', btn.id);
        btn.scrollIntoView?.({block: 'nearest'});
      }
    });
  }

  const searchInput = h('input', {id: uid('lh-search'), type: 'search', placeholder: 'Search units, topics, examples…', autocomplete: 'off',
    attrs: {'aria-describedby': searchStatusId, 'aria-expanded': 'false', 'aria-autocomplete': 'list'},
    onInput: () => applySearch(searchInput.value),
    onFocus: () => { if (filtering && searchPanel.children.length) setSearchPanelOpen(true); },
    onKeydown: e => {
      if (e.key === 'Escape') {
        if (!searchPanel.hidden) { e.stopPropagation(); setSearchPanelOpen(false); }
        else if (searchInput.value) { e.stopPropagation(); searchInput.value = ''; applySearch(''); }
      } else if (e.key === 'ArrowDown') {
        if (searchPanel.hidden && searchPanel.children.length) setSearchPanelOpen(true);
        const rows = searchPanel.querySelectorAll('button.lh-search-hit-row');
        if (rows.length) { e.preventDefault(); updateActiveOption(activeHitIndex + 1); }
      } else if (e.key === 'ArrowUp') {
        const rows = searchPanel.querySelectorAll('button.lh-search-hit-row');
        if (!searchPanel.hidden && rows.length) { e.preventDefault(); updateActiveOption(activeHitIndex <= 0 ? rows.length - 1 : activeHitIndex - 1); }
      } else if (e.key === 'Enter' && !searchPanel.hidden) {
        const rows = searchPanel.querySelectorAll('button.lh-search-hit-row');
        const chosen = (activeHitIndex >= 0 && rows[activeHitIndex]) || rows[0];
        if (chosen) { e.preventDefault(); chosen.click(); }
      }
    }});
  const searchPanel = h('div', {class: 'lh-search-panel', hidden: true, attrs: {role: 'listbox', 'aria-label': 'Course search results'}});
  const searchWrap = h('div', {class: 'lh-search'},
    h('label', {class: 'lh-vh', attrs: {for: searchInput.id}, text: 'Search this course'}),
    icon('search', {size: 16}), searchInput, searchPanel);
  const studyTools = h('div', {class: 'lh-study-top-actions', hidden: true,
    attrs: {role: 'group', 'aria-label': 'Completion'}});
  const studyMedia = h('div', {class: 'lh-top-study-media', hidden: true,
    attrs: {role: 'group', 'aria-label': 'Study tools'}});
  const findTools = h('div', {class: 'lh-top-find', hidden: true});
  const seg = h('fieldset', {class: 'lh-seg'}, h('legend', {class: 'lh-vh', text: 'Appearance'}),
    APPEARANCE.map(([value, label, name], idx) => {
      const id = uid('lh-ap');
      const radio = h('input', {type: 'radio', name: 'lh-appearance', id, value,
        attrs: {'aria-label': label}, onChange: () => actions.setAppearance(value)});
      const lbl = h('label', {attrs: {for: id, title: value === 'auto' ? 'Follow KiroCrew or your system' : `Always ${label.toLowerCase()}`},
        onClick: e => {
          if (root.getBoundingClientRect().width <= 620 && radio.checked) {
            e.preventDefault();
            actions.setAppearance(APPEARANCE[(idx + 1) % APPEARANCE.length][0]);
          }
        }}, icon(name), h('span', {text: label}));
      return [radio, lbl];
    }));
  const widthName = uid('lh-width');
  const widthSeg = h('fieldset', {class: 'lh-seg lh-width-seg', dataset: {part: 'width'}, hidden: true},
    h('legend', {class: 'lh-vh', text: 'Reading width'}),
    READING_WIDTHS.map(value => {
      const id = uid('lh-w');
      const [label, title] = WIDTH_LABELS[value];
      return [h('input', {type: 'radio', name: widthName, id, value, onChange: () => setReadingWidth(store, value)}),
        h('label', {attrs: {for: id, title}, text: label})];
    }));
  const compactWidth = h('select', {attrs: {'aria-label': 'Reading width', title: 'Reading width'},
    onChange: () => setReadingWidth(store, compactWidth.value)},
    READING_WIDTHS.map(value => h('option', {value, text: WIDTH_LABELS[value][0]})));
  const compactWidthWrap = h('span', {class: 'lh-width-compact', hidden: true}, icon('width'), compactWidth);
  const focusToggle = button('Focus mode', {icon: 'expand', iconOnly: true, cls: 'lh-focus-toggle',
    attrs: {'aria-pressed': 'false'}, onClick: () => setFocus(shell.dataset.focus !== 'true')});
  const bugReporter = installBugReporter({root, api: ctx.api, store, dialog: ctx.dialog, toast: ctx.toast, chatSession: ctx.chatSession, win});
  const topbar = h('header', {class: 'lh-topbar'},
    h('div', {class: 'lh-topbar-start'}, toggle, h('nav', {class: 'lh-breadcrumb', attrs: {'aria-label': 'Breadcrumb'}}, crumbs)),
    h('div', {class: 'lh-top-tools'},
      h('div', {class: 'lh-top-search'}, searchWrap, studyTools),
      h('div', {class: 'lh-top-preferences'}, seg, widthSeg, compactWidthWrap), studyMedia,
      h('div', {class: 'lh-top-trailing'}, bugReporter, focusToggle, findTools)));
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
  const onShellClick = event => {
    if (!searchPanel.hidden && !searchWrap.contains(event.target)) setSearchPanelOpen(false);
  };
  doc.addEventListener('keydown', onShellKey);
  doc.addEventListener('click', onShellClick);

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
          return h('li', {dataset: {title: `${num} ${section.title}`.trim().toLowerCase(), sectionId: section.id}}, h('a', {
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

  let searchTimer = null;
  let searchSeq = 0;
  let jumpSeq = 0;
  let bodyMatchedSections = new Set();

  function setSearchPanelOpen(open) {
    searchPanel.hidden = !open;
    searchInput.setAttribute('aria-expanded', String(!!open));
    if (!open) { activeHitIndex = -1; searchInput.removeAttribute('aria-activedescendant'); }
  }

  function highlightTerms(text, rawQuery) {
    const str = String(text || '');
    const terms = Array.from(new Set(String(rawQuery || '').trim().split(/\s+/).filter(t => t.length >= 2)));
    if (!terms.length && String(rawQuery || '').trim()) terms.push(String(rawQuery || '').trim());
    if (!terms.length) return [doc.createTextNode(str)];
    const escaped = terms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).sort((a, b) => b.length - a.length);
    const rx = new RegExp(`(${escaped.join('|')})`, 'gi');
    const nodes = [];
    let last = 0;
    for (const m of str.matchAll(rx)) {
      const idx = m.index ?? 0;
      if (idx > last) nodes.push(doc.createTextNode(str.slice(last, idx)));
      nodes.push(h('mark', {class: 'lh-search-hit', text: m[0]}));
      last = idx + m[0].length;
    }
    if (last < str.length) nodes.push(doc.createTextNode(str.slice(last)));
    return nodes.length ? nodes : [doc.createTextNode(str)];
  }

  function resolveUnitForSection(s, sectionId, fallbackUnitId) {
    if (fallbackUnitId) return fallbackUnitId;
    const units = s.course?.outline?.units || [];
    for (const u of units) {
      if ((u.sections || []).some(sec => sec.id === sectionId)) return u.id;
    }
    return s.route?.unit || null;
  }

  function jumpToSearchMatch(match, rawQuery) {
    const s = store.get();
    const courseId = s.route?.course || s.course?.id;
    const unitId = resolveUnitForSection(s, match.section_id, match.unit_id);
    setSearchPanelOpen(false);
    setNavOpen(false, {restoreFocus: false});
    const curReading = s.reading || {};
    jumpSeq += 1;
    store.set({reading: {...curReading, searchJump: {
      courseId,
      sectionId: match.section_id,
      tab: match.tab || 'lesson',
      field: match.field || '',
      query: String(rawQuery || '').trim(),
      seq: jumpSeq,
    }}});
    router.navigate({view: 'study', ...(unitId ? {unit: unitId} : {}), section: match.section_id});
  }

  function filterSidebarTree(q) {
    let hits = 0;
    for (const details of tree.querySelectorAll('details')) {
      let unitHits = 0;
      for (const li of details.querySelectorAll('li')) {
        const secId = li.dataset.sectionId || '';
        const secHit = !q || li.dataset.title.includes(q) || (secId && bodyMatchedSections.has(secId));
        li.hidden = !secHit;
        if (secHit) unitHits += 1;
      }
      details.hidden = !!q && !unitHits;
      details.open = q ? unitHits > 0 : openUnits.has(details.dataset.unit);
      hits += unitHits;
    }
    treeEmpty.hidden = !q || hits > 0;
    return hits;
  }

  function renderSearchPanel(rawQuery, titleHits, bodyMatches, pending = false) {
    const qLow = String(rawQuery || '').trim().toLowerCase();
    const items = [];
    const seen = new Set();
    activeHitIndex = -1;
    searchInput.removeAttribute('aria-activedescendant');
    for (const m of bodyMatches || []) {
      const key = `${m.section_id}|${m.field}`;
      if (seen.has(key)) continue;
      seen.add(key);
      items.push(h('button', {
        type: 'button',
        class: 'lh-search-hit-row',
        attrs: {role: 'option', 'aria-selected': 'false'},
        onClick: () => jumpToSearchMatch(m, rawQuery),
      },
        h('div', {class: 'lh-search-hit-head'},
          h('strong', null, ...highlightTerms(m.title || m.section_id, rawQuery)),
          h('span', {class: 'lh-badge lh-search-badge', text: m.field_label || m.field || 'Match'})),
        m.unit_title ? h('div', {class: 'lh-small lh-search-hit-unit', text: m.unit_title}) : null,
        m.snippet ? h('div', {class: 'lh-search-hit-snippet'}, ...highlightTerms(m.snippet, rawQuery)) : null));
    }
    for (const li of titleHits) {
      const a = li.querySelector('a');
      const secId = li.dataset.sectionId || '';
      if (!secId || Array.from(seen).some(k => k.startsWith(`${secId}|`))) continue;
      const unitEl = li.closest('details');
      items.push(h('button', {
        type: 'button',
        class: 'lh-search-hit-row',
        attrs: {role: 'option', 'aria-selected': 'false'},
        onClick: () => jumpToSearchMatch({
          section_id: secId,
          unit_id: unitEl?.dataset.unit || '',
          title: a?.textContent || secId,
          field: 'title',
          tab: 'lesson',
        }, rawQuery),
      },
        h('div', {class: 'lh-search-hit-head'},
          h('strong', null, ...highlightTerms(a?.textContent || secId, rawQuery)),
          h('span', {class: 'lh-badge lh-search-badge', text: 'Section title'}))));
    }
    if (!qLow) {
      replace(searchPanel);
      setSearchPanelOpen(false);
      return;
    }
    if (!items.length) {
      replace(searchPanel, h('p', {class: 'lh-small lh-search-empty', text: pending ? 'Searching across formulas, lessons, and examples…' : 'No matching title or body content found in this course.'}));
      setSearchPanelOpen(true);
      return;
    }
    replace(searchPanel, ...items);
    setSearchPanelOpen(true);
  }

  function applySearch(value, {announce = true} = {}) {
    const raw = String(value || '');
    const q = raw.trim().toLowerCase();
    filtering = q;
    bodyMatchedSections = new Set();
    if (searchTimer) { win.clearTimeout(searchTimer); searchTimer = null; }
    const hits = filterSidebarTree(q);
    if (announce) searchStatus.textContent = q ? `${hits} ${hits === 1 ? 'section matches' : 'sections match'}` : '';
    if (!q) {
      searchSeq += 1;
      replace(searchPanel);
      setSearchPanelOpen(false);
      return;
    }
    const titleMatchedLis = Array.from(tree.querySelectorAll('li')).filter(li => li.dataset.title.includes(q));
    if (q.length < 2 || typeof ctx?.api?.searchGuide !== 'function') {
      renderSearchPanel(raw, titleMatchedLis, [], false);
      return;
    }
    const courseId = store.get().route?.course || store.get().course?.id;
    if (!courseId) {
      renderSearchPanel(raw, titleMatchedLis, [], false);
      return;
    }
    const mine = ++searchSeq;
    renderSearchPanel(raw, titleMatchedLis, [], true);
    searchTimer = win.setTimeout(async () => {
      searchTimer = null;
      try {
        const res = await ctx.api.searchGuide(courseId, raw.trim(), 12);
        if (mine !== searchSeq || filtering !== q) return;
        const matches = Array.isArray(res?.matches) ? res.matches : [];
        bodyMatchedSections = new Set(matches.map(m => m.section_id).filter(Boolean));
        const totalHits = filterSidebarTree(q);
        if (announce) searchStatus.textContent = `${Math.max(totalHits, matches.length)} results in course`;
        renderSearchPanel(raw, titleMatchedLis, matches, false);
      } catch {
        if (mine === searchSeq && filtering === q) renderSearchPanel(raw, titleMatchedLis, [], false);
      }
    }, 180);
  }

  function renderSideLinks(view) {
    const activeView = viewById(view)?.aliasOf || view;
    for (const b of shell.querySelectorAll('.lh-side-links button, .lh-mobile-modes button')) {
      if (b.dataset.view === activeView) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    }
    if (SIDEBAR_ONLY_VIEWS.has(view)) toggle.dataset.subviewActive = 'true';
    else delete toggle.dataset.subviewActive;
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
    function choiceRow(c) {
      const prog = courseCompletion(c, s.course, storage);
      const rightMeta = c.id === s.route.course ? 'Open now' : (formatMinutes(c.weekMinutes) ? `This week: ${formatMinutes(c.weekMinutes)}` : prog.shortStatus);
      return h('li', null, h('button', {type: 'button', class: 'lh-choice',
        attrs: {'aria-current': c.id === s.route.course ? 'true' : null}, onClick: () => handle.close(c.id)},
      h('strong', {text: c.title}),
      h('span', {class: 'lh-small', text: rightMeta}),
      bar(prog.pct, {size: 'sm', decorative: true}),
      h('span', {class: 'lh-small lh-choice-progress', dataset: {part: 'course-progress'}, text: prog.label})));
    }
    function fill(q) {
      const needle = String(q || '').trim().toLowerCase();
      const rows = s.courses.list.filter(c => !needle || c.title.toLowerCase().includes(needle));
      if (!rows.length) {
        replace(list, h('li', {class: 'lh-small', text: 'No course matches that name.'}));
        return;
      }
      const coreRows = rows.filter(c => CORE_COURSE_IDS.has(c.id));
      const trackRows = rows.filter(c => !CORE_COURSE_IDS.has(c.id));
      if (coreRows.length && trackRows.length) {
        replace(list,
          h('li', {class: 'lh-choices-heading', text: `Degree & core courses (${coreRows.length})`}),
          ...coreRows.map(choiceRow),
          h('li', {class: 'lh-choices-heading', text: `Career & skill track courses (${trackRows.length})`}),
          ...trackRows.map(choiceRow));
      } else {
        replace(list, rows.map(choiceRow));
      }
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
    panels.set(id, {el, dispose: mountView(id, el, {...ctx, studyTools, studyMedia, findTools}, {importer})});
    return el;
  }

  function showView(s) {
    const requested = viewById(s.route.view) || VIEWS[0];
    const id = requested.aliasOf || requested.id;
    const active = panelFor(id);
    for (const {el} of panels.values()) el.hidden = el !== active;
    tabs.select(viewById(id).placement === 'tab' ? id : null);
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
      for (const radio of widthSeg.querySelectorAll('input')) radio.checked = radio.value === s.reading.width;
      compactWidth.value = s.reading.width;
      if (prev.reading) writeReadingWidth(storage, s.reading.width);
    }
    shell.dataset.view = viewById(s.route?.view)?.aliasOf || s.route?.view || 'home';
    widthSeg.hidden = s.route.view !== 'study';
    compactWidthWrap.hidden = widthSeg.hidden;
    findTools.hidden = !['study', 'tutor'].includes(s.route.view);
    if (s.route.view !== prev.route?.view) renderSideLinks(s.route.view);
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
    const syncSearchPlaceholder = width => {
      searchInput.placeholder = width > 0 && width <= 620 ? 'Search' : 'Search units, topics, examples…';
    };
    widthObserver = new win.ResizeObserver(entries => {
      const width = entries[0]?.contentRect?.width || root.getBoundingClientRect().width;
      const compact = width <= 1080;
      root.dataset.compact = String(compact);
      syncSearchPlaceholder(width);
      if (!compact && shell.dataset.navOpen === 'true') setNavOpen(false, {restoreFocus: false});
      sidebar.inert = compact && shell.dataset.navOpen !== 'true';
    });
    widthObserver.observe(root);
    const initialWidth = root.getBoundingClientRect().width;
    root.dataset.compact = String(initialWidth <= 1080);
    syncSearchPlaceholder(initialWidth);
    sidebar.inert = root.dataset.compact === 'true';
  }

  return {
    dispose() {
      bugReporter.dispose();
      for (const fn of disposers) fn();
      for (const {dispose} of panels.values()) dispose();
      panels.clear();
      if (widthObserver) widthObserver.disconnect();
      if (searchTimer) win.clearTimeout(searchTimer);
      doc.removeEventListener('keydown', onShellKey);
      doc.removeEventListener('click', onShellClick);
      skip.remove(); shell.remove();
      delete root.dataset.readingWidth;
      delete root.dataset.compact;
    },
  };
}
