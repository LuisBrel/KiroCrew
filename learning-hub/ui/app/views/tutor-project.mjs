/** Project Studio workspace (`Projects` top-level tab) + compact Tutor Quick Switcher.
 *  Workflow: 1. Align -> 2. Spec & Arch -> 3. Skeleton -> 4. Build & Test -> 5. Review & Defend. */
import {h, button, replace} from '../dom.mjs';
import {friendlyError} from '../api.mjs';
import {ensureStyles, escapedFragment} from '../render-client.mjs';
import {createCustomSelect} from '../select-menu.mjs';
import {createIdeEditor} from '../code-editor.mjs';
import {createSpecCoach, annotatedSpecTemplate} from '../spec-coach.mjs';
import {languageFromPath} from '../syntax-highlight.mjs';
import {executeWorksheet, tableNode} from './tutor-worksheet.mjs';

const STAGES = Object.freeze([
  {id: 'align', label: '1. Align'},
  {id: 'spec', label: '2. Spec & Arch'},
  {id: 'skeleton', label: '3. Skeleton'},
  {id: 'implement', label: '4. Build & Test'},
  {id: 'review', label: '5. Review'},
]);
const RUNNER_LABELS = {'sql-suite': 'SQLite suite', 'python-tests': 'Python / unittest', markdown: 'Project brief'};

// Persistent across Projects <-> Tutor tab switches so unsaved edits survive navigation.
const DRAFT_BUFFERS = new Map();
const ACTIVE_BY_COURSE = new Map();

export function setActiveProject(courseId, projectId) {
  if (courseId && projectId) ACTIVE_BY_COURSE.set(courseId, projectId);
}

function draftKey(courseId, projectId, filePath) {
  return `${courseId}:${projectId}:${filePath}`;
}

export function hydrateProjectCards(root, onApplySkeleton) {
  if (!root || typeof onApplySkeleton !== 'function') return;
  for (const codeEl of Array.from(root.querySelectorAll('code.language-lh-project, code.lang-lh-project'))) {
    const pre = codeEl.closest('pre');
    const wrap = pre?.closest('.code, .codeblock') || pre || codeEl.closest('.code, .codeblock') || codeEl;
    if (!wrap || wrap.dataset.lhProjectHydrated === 'true') continue;
    let spec = null;
    try { spec = JSON.parse(codeEl.textContent || ''); } catch { spec = null; }
    if (!spec || !Array.isArray(spec.files) || !spec.files.length) continue;
    wrap.dataset.lhProjectHydrated = 'true';
    const card = h('div', {class: 'lh-project-fence-card', dataset: {part: 'project-skeleton-offer'}},
      h('div', {class: 'lh-project-fence-head'},
        h('strong', {text: String(spec.title || 'Project skeleton ready')}),
        h('span', {class: 'lh-small', text: `${spec.files.length} file(s)`})),
      h('ul', {class: 'lh-project-fence-files'}, spec.files.slice(0, 10).map(f =>
        h('li', null, h('code', {text: String(f.path || '')})))),
      button('Apply & open in Projects tab', {
        icon: 'code',
        primary: true,
        cls: 'lh-btn-sm',
        onClick: () => onApplySkeleton(spec),
      }));
    wrap.replaceWith(card);
  }
}

export function createProjectQuickCard({api, getCourseId, onOpenProjectsTab, onClose}) {
  const card = h('section', {
    class: 'lh-card lh-project-quick',
    attrs: {hidden: true, 'aria-label': 'Course projects switcher'},
    dataset: {part: 'project-quick'},
  });
  const listEl = h('ul', {class: 'lh-project-quick-list'});
  const statusEl = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  let disposed = false;

  card.append(
    h('div', {class: 'lh-project-head'},
      h('div', null, h('p', {class: 'lh-kicker', text: 'Projects Workspace'}), h('h3', {text: 'Active course projects'})),
      h('div', {class: 'lh-row', style: {gap: '6px'}},
        button('Open Projects tab', {icon: 'arrow', primary: true, cls: 'lh-btn-sm', onClick: () => onOpenProjectsTab?.()}),
        button('Close', {icon: 'close', cls: 'lh-btn-sm', onClick: () => onClose?.()}))),
    listEl,
    statusEl,
  );

  async function refresh() {
    const cid = getCourseId();
    if (!cid || !api?.paths?.projectStudio) return;
    statusEl.textContent = 'Loading projects…';
    try {
      const data = await api.get(api.paths.projectStudio(cid));
      if (disposed) return;
      const projects = data?.projects || [];
      const active = data?.project;
      replace(listEl, ...projects.map(p => {
        const isCur = active?.project_id === p.project_id;
        const stageLabel = STAGES.find(s => s.id === p.stage)?.label || p.stage;
        const openBtn = button(isCur ? 'Open workspace →' : 'Switch & open →', {
          cls: 'lh-btn-sm',
          primary: isCur,
          onClick: async () => {
            if (!isCur) {
              ACTIVE_BY_COURSE.set(cid, p.project_id);
              await api.post(api.paths.projectStudio(cid), {action: 'select', project_id: p.project_id}).catch(() => {});
            }
            onOpenProjectsTab?.(p.project_id);
          },
        });
        return h('li', {class: 'lh-project-quick-row'},
          h('div', null,
            h('strong', {text: p.title || p.project_id}),
            h('div', {class: 'lh-small', text: `${stageLabel} · ${RUNNER_LABELS[p.runner] || RUNNER_LABELS['python-tests']}`})),
          openBtn);
      }));
      statusEl.textContent = '';
    } catch (err) {
      if (!disposed) statusEl.textContent = friendlyError(err, 'Could not load projects.');
    }
  }

  return {
    el: card,
    refresh,
    dispose() { disposed = true; },
  };
}

export function createProjectStudioPane({win, api, render: renderMarkdown = null, dialog = null, root, getCourseId, onReturnToTutor, onProbeInTutor, onReviewInTutor}) {
  const doc = root?.ownerDocument || win.document || document;
  ensureStyles(root || doc.documentElement);

  const pane = h('section', {
    class: 'lh-card lh-project-pane lh-project-pane-full',
    dataset: {part: 'project-studio', expanded: 'false'},
    attrs: {'aria-label': 'Project Studio workspace'},
  });
  let state = null;
  let activePath = 'spec.md';
  let mdViewMode = 'split'; // 'code' | 'split' | 'preview' when viewing .md
  let runningAbort = null;
  let busy = false;
  let disposed = false;
  let loadSeq = 0;
  let previewSeq = 0;
  let previewTimer = 0;
  let loadedCourse = '';

  const titleEl = h('h2', {class: 'lh-project-title', text: 'Project Studio'});
  const stageBar = h('div', {class: 'lh-project-stages', attrs: {role: 'group', 'aria-label': 'Project workflow stages'}});
  const templateSelect = h('select', {class: 'lh-select lh-project-select', attrs: {'aria-label': 'Project workspace'}});
  const selectMenu = createCustomSelect(templateSelect, {
    label: 'Project workspace',
    part: 'project-switcher',
    compact: true,
    placeholder: 'Select workspace…',
  });
  const selectWrap = h('div', {class: 'lh-project-switcher-wrap'}, selectMenu.el);
  const newProjectBtn = button('New project', {cls: 'lh-btn-sm', title: 'Start a fresh custom project workspace', onClick: createCustomProject});
  const expandBtn = button('Expand', {
    icon: 'expand',
    cls: 'lh-btn-sm',
    title: 'Expand workspace full-screen (Esc to exit)',
    attrs: {'aria-pressed': 'false', 'data-part': 'project-expand'},
    onClick: () => toggleExpanded(),
  });
  const backBtn = button('Back to Tutor', {icon: 'chat', cls: 'lh-btn-sm', onClick: () => { if (pane.dataset.expanded === 'true') toggleExpanded(false); onReturnToTutor?.(); }});

  const fileList = h('ul', {class: 'lh-project-files', attrs: {'aria-label': 'Project files'}});
  const addFileBtn = button('+ File', {cls: 'lh-btn-sm', onClick: promptNewFile});

  const fileHeader = h('div', {class: 'lh-project-file-bar'});
  const ide = createIdeEditor({
    win,
    doc,
    onInput: handleEditorInput,
    onSave: () => saveCurrentFile(),
  });
  ide.textarea.classList.add('lh-project-editor');
  const mdPreview = h('div', {class: 'lh-project-md-preview lh-rich', dataset: {part: 'md-preview'}, attrs: {hidden: true}});
  const splitResizer = h('div', {
    class: 'lh-project-splitter',
    dataset: {part: 'workbench-splitter'},
    attrs: {
      role: 'separator',
      'aria-orientation': 'vertical',
      'aria-label': 'Resize code editor and preview panes',
      'aria-valuemin': '25',
      'aria-valuemax': '75',
      'aria-valuenow': '50',
      tabindex: '0',
      title: 'Drag to resize editor and preview (double-click to reset)',
      hidden: true,
    },
  });
  const workbench = h('div', {class: 'lh-project-workbench', dataset: {mode: 'code'}}, ide.el, splitResizer, mdPreview);

  let splitPct = 50;
  function applySplitPct(nextPct) {
    splitPct = Math.max(25, Math.min(75, Math.round(nextPct * 10) / 10));
    workbench.style.setProperty('--lh-split-left', `${splitPct}fr`);
    workbench.style.setProperty('--lh-split-right', `${100 - splitPct}fr`);
    splitResizer.setAttribute('aria-valuenow', String(Math.round(splitPct)));
  }
  splitResizer.addEventListener('dblclick', () => applySplitPct(50));
  splitResizer.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowLeft') { ev.preventDefault(); applySplitPct(splitPct - 4); }
    else if (ev.key === 'ArrowRight') { ev.preventDefault(); applySplitPct(splitPct + 4); }
    else if (ev.key === 'Home') { ev.preventDefault(); applySplitPct(25); }
    else if (ev.key === 'End') { ev.preventDefault(); applySplitPct(75); }
  });
  splitResizer.addEventListener('pointerdown', ev => {
    if (ev.button && ev.button !== 0) return;
    ev.preventDefault();
    const pid = ev.pointerId;
    splitResizer.classList.add('is-dragging');
    try { splitResizer.setPointerCapture?.(pid); } catch { /* ignore */ }
    const rect = workbench.getBoundingClientRect();
    const move = mev => {
      if (!rect.width) return;
      applySplitPct(((mev.clientX - rect.left) / rect.width) * 100);
    };
    const up = () => {
      splitResizer.classList.remove('is-dragging');
      try { splitResizer.releasePointerCapture?.(pid); } catch { /* ignore */ }
      win.removeEventListener('pointermove', move);
      win.removeEventListener('pointerup', up);
      win.removeEventListener('pointercancel', up);
    };
    win.addEventListener('pointermove', move);
    win.addEventListener('pointerup', up);
    win.addEventListener('pointercancel', up);
  });

  const specCoach = createSpecCoach({
    onTeachWithTutor: proj => teachSpecsInTutor(proj),
    onInsertTemplate: proj => applyGuidedSpecTemplate(proj),
  });

  const statusEl = h('p', {class: 'lh-small lh-project-status', attrs: {role: 'status'}});
  const runBtn = button('Run Tests', {icon: 'code', primary: true, cls: 'lh-btn-sm', onClick: runProject});
  const stopBtn = button('Stop', {icon: 'close', cls: 'lh-btn-sm', attrs: {hidden: true, disabled: true}, onClick: () => runningAbort?.abort()});
  stopBtn.hidden = true;
  stopBtn.disabled = true;
  const saveBtn = button('Save file', {cls: 'lh-btn-sm', title: 'Save current file (Cmd/Ctrl+S)', onClick: () => saveCurrentFile()});
  const shapeBtn = button('Probe spec in Tutor', {icon: 'chat', cls: 'lh-btn-sm', onClick: askTutorToProbe});
  const submitBtn = button('Submit to Tutor for review', {icon: 'sparkle', cls: 'lh-btn-sm', onClick: submitForReview});
  const outputEl = h('div', {class: 'lh-project-output', attrs: {'aria-label': 'Sandbox test output'}});

  pane.append(
    h('div', {class: 'lh-project-head'},
      h('div', null, h('p', {class: 'lh-kicker', text: 'Developer Project Studio'}), titleEl),
      h('div', {class: 'lh-row', style: {gap: '8px', flexWrap: 'wrap'}}, selectWrap, newProjectBtn, expandBtn, backBtn)),
    stageBar,
    specCoach.el,
    h('div', {class: 'lh-project-body'},
      h('div', {class: 'lh-project-tree-col'},
        h('div', {class: 'lh-project-tree-head'}, h('span', {class: 'lh-kicker', text: 'Project files'}), addFileBtn),
        fileList),
      h('div', {class: 'lh-project-editor-col'},
        fileHeader,
        workbench)),
    h('div', {class: 'lh-row lh-project-actions'}, saveBtn, runBtn, stopBtn, shapeBtn, submitBtn),
    statusEl,
    outputEl,
  );

  function onGlobalKeyDown(ev) {
    if (ev.key === 'Escape' && pane.dataset.expanded === 'true' && !doc.querySelector('dialog[open]')) {
      toggleExpanded(false);
    }
  }
  doc.addEventListener('keydown', onGlobalKeyDown);

  function toggleExpanded(force) {
    const next = typeof force === 'boolean' ? force : pane.dataset.expanded !== 'true';
    pane.dataset.expanded = String(next);
    expandBtn.setAttribute('aria-pressed', String(next));
    const sp = expandBtn.querySelector('span');
    if (sp) sp.textContent = next ? 'Exit expand' : 'Expand';
  }

  /** Styled Learning Hub input modal replacing native browser window.prompt(). */
  async function askInputModal({title, description, label, defaultValue = '', placeholder = '', submitLabel = 'Create'}) {
    if (typeof dialog === 'function') {
      return await new Promise(resolve => {
        let finished = false;
        const input = h('input', {
          type: 'text',
          class: 'lh-input',
          value: defaultValue,
          attrs: {placeholder, autocomplete: 'off', spellcheck: 'false'},
        });
        const errEl = h('p', {class: 'lh-small lh-error-text', attrs: {role: 'status'}, hidden: true});
        const form = h('form', {
          class: 'lh-stack',
          onSubmit: ev => {
            ev.preventDefault();
            const val = input.value.trim();
            if (!val) {
              errEl.textContent = 'Enter a non-empty value first.';
              errEl.hidden = false;
              input.focus();
              return;
            }
            finished = true;
            handle.close(val);
          },
        },
        h('label', {class: 'lh-label', text: label}),
        input,
        errEl,
        h('div', {class: 'lh-dlg-actions'},
          button('Cancel', {onClick: () => handle.close(null)}),
          h('button', {type: 'submit', class: 'lh-btn primary', text: submitLabel})));
        const handle = dialog({title, description, body: () => form, actions: [], initialFocus: 'input'});
        handle.done.then(v => resolve(finished ? v : null));
      });
    }
    const raw = win.prompt?.(title, defaultValue);
    return raw && raw.trim() ? raw.trim() : null;
  }

  /** Styled Learning Hub confirmation modal replacing native browser window.confirm(). */
  async function askConfirmModal({title, description, confirmLabel = 'Confirm', danger = false}) {
    if (typeof dialog === 'function') {
      const handle = dialog({
        title,
        description,
        actions: [
          {label: 'Cancel', value: false},
          {label: confirmLabel, value: true, primary: !danger, danger},
        ],
      });
      return Boolean(await handle.done);
    }
    if (typeof win.confirm === 'function') return win.confirm(description || title);
    return true;
  }

  function currentFile() {
    const files = state?.project?.files || [];
    return files.find(f => f.path === activePath) || files[0] || null;
  }

  function hasUnsaved(cid, pid, filePath, savedContent) {
    const buf = DRAFT_BUFFERS.get(draftKey(cid, pid, filePath));
    return typeof buf === 'string' && buf !== savedContent;
  }

  function setRunLabel(text) {
    const span = runBtn.querySelector('span');
    if (span) span.textContent = text;
    else runBtn.textContent = text;
  }

  function setDirtyLabel(text) {
    const target = fileHeader.querySelector('[data-part="dirty-state"]');
    if (target) target.textContent = text;
  }

  function updateSubmitEnabled() {
    const proj = state?.project;
    const cid = getCourseId();
    const files = proj?.files || [];
    const hasEditedCode = files.some(f => f.path !== 'spec.md' && (!f.is_stub || hasUnsaved(cid, proj.project_id, f.path, f.content)));
    submitBtn.disabled = busy || !hasEditedCode;
  }

  async function refreshMarkdownPreview(text) {
    const seq = ++previewSeq;
    const content = String(text ?? '');
    if (typeof renderMarkdown === 'function') {
      try {
        const frag = await renderMarkdown(content, {kind: 'markdown'});
        if (!disposed && seq === previewSeq) {
          mdPreview.replaceChildren(frag || escapedFragment(content, {kind: 'markdown'}, doc));
          return;
        }
      } catch { /* fall through to safe escaped rendering */ }
    }
    if (!disposed && seq === previewSeq) {
      mdPreview.replaceChildren(escapedFragment(content, {kind: 'markdown'}, doc));
    }
  }

  function syncWorkbenchMode(fileObj, textValue) {
    const isMd = languageFromPath(fileObj?.path).id === 'markdown';
    if (!isMd) {
      workbench.dataset.mode = 'code';
      ide.el.hidden = false;
      splitResizer.hidden = true;
      mdPreview.hidden = true;
      return;
    }
    workbench.dataset.mode = mdViewMode;
    ide.el.hidden = mdViewMode === 'preview';
    splitResizer.hidden = mdViewMode !== 'split';
    mdPreview.hidden = mdViewMode === 'code';
    if (!mdPreview.hidden) refreshMarkdownPreview(textValue);
  }

  function buildGroupedTree(files, cid, pid) {
    const groups = new Map();
    for (const f of files) {
      const idx = f.path.lastIndexOf('/');
      const folder = idx === -1 ? '' : f.path.slice(0, idx + 1);
      if (!groups.has(folder)) groups.set(folder, []);
      groups.get(folder).push(f);
    }
    const orderedFolders = Array.from(groups.keys()).sort((a, b) => (a === '' ? -1 : b === '' ? 1 : a.localeCompare(b)));
    const nodes = [];
    for (const folder of orderedFolders) {
      if (folder) {
        nodes.push(h('li', {class: 'lh-project-folder', attrs: {'aria-hidden': 'true'}, text: folder}));
      }
      for (const f of groups.get(folder)) {
        const dirty = hasUnsaved(cid, pid, f.path, f.content);
        const badgeState = dirty ? 'unsaved' : (f.is_stub ? 'stub' : 'edited');
        const lang = languageFromPath(f.path);
        const shortName = folder ? f.path.slice(folder.length) : f.path;
        const btn = h('button', {
          type: 'button',
          class: `lh-project-file-btn${f.path === activePath ? ' is-active' : ''}`,
          dataset: {path: f.path},
          attrs: {title: f.path},
        },
        h('span', {class: 'lh-project-file-name'},
          h('span', {class: 'lh-project-ext', dataset: {lang: lang.id}, text: lang.badge}),
          h('span', {text: shortName})),
        h('span', {class: 'lh-project-badge', dataset: {part: 'file-badge', state: badgeState}, text: badgeState}));
        btn.addEventListener('click', () => selectFile(f.path));
        nodes.push(h('li', null, btn));
      }
    }
    return nodes;
  }

  function renderView({resetScroll = false} = {}) {
    if (!state?.project) return;
    const proj = state.project;
    const cid = getCourseId();
    titleEl.textContent = proj.title || 'Project Studio';

    replace(stageBar, ...STAGES.map(st => {
      const btn = h('button', {
        type: 'button',
        class: `lh-btn lh-btn-sm lh-project-stage${proj.stage === st.id ? ' is-active' : ''}`,
        text: st.label,
        attrs: {'aria-pressed': String(proj.stage === st.id)},
      });
      btn.addEventListener('click', () => changeStage(st.id));
      return btn;
    }));

    const existingIds = new Set((state.projects || []).map(p => p.project_id));
    const groups = [];
    if ((state.projects || []).length) {
      groups.push(h('optgroup', {attrs: {label: 'Saved Workspaces'}}, (state.projects || []).map(p => {
        const stageNum = Math.max(1, STAGES.findIndex(s => s.id === p.stage) + 1);
        return h('option', {value: p.project_id, text: `${p.title} · ${stageNum}/${STAGES.length}`});
      })));
    }
    const extraTemplates = (state.templates || []).filter(t => !existingIds.has(t.id));
    if (extraTemplates.length) {
      groups.push(h('optgroup', {attrs: {label: 'Starter Templates'}}, extraTemplates.map(t =>
        h('option', {value: t.id, text: `Starter: ${t.title}`}))));
    }
    replace(templateSelect, ...groups);
    templateSelect.value = proj.project_id;
    templateSelect.disabled = busy || Boolean(runningAbort);
    selectMenu.refresh();
    selectMenu.trigger.title = proj.title || proj.project_id;

    const files = proj.files || [];
    if (!files.some(f => f.path === activePath) && files.length) activePath = files[0].path;
    replace(fileList, ...buildGroupedTree(files, cid, proj.project_id));

    const cur = currentFile();
    const buffered = cur ? DRAFT_BUFFERS.get(draftKey(cid, proj.project_id, cur.path)) : undefined;
    const textValue = typeof buffered === 'string' ? buffered : (cur?.content ?? '');
    const lang = languageFromPath(cur?.path);
    ide.setFile(textValue, cur?.path || 'spec.md', {resetScroll});
    specCoach.update(proj, cur?.path || activePath);

    const isDirty = cur ? hasUnsaved(cid, proj.project_id, cur.path, cur.content) : false;
    const dirtyText = isDirty ? 'Unsaved draft (preserved across tabs)' : (cur?.is_stub ? 'Starter stub — edit manually' : `v${cur?.version || 1} saved`);
    const isMd = lang.id === 'markdown';
    const mdToggle = isMd
      ? h('div', {class: 'lh-project-view-tabs', attrs: {role: 'group', 'aria-label': 'Markdown display mode'}},
          [['code', 'Code'], ['split', 'Split'], ['preview', 'Preview']].map(([id, label]) => h('button', {
            type: 'button',
            text: label,
            attrs: {'aria-pressed': String(mdViewMode === id)},
            onClick: () => {
              mdViewMode = id;
              renderView();
            },
          })))
      : null;

    replace(fileHeader,
      h('div', {class: 'lh-project-file-meta'},
        h('code', {text: cur?.path || 'spec.md'}),
        h('span', {class: 'lh-small', dataset: {part: 'dirty-state'}, text: dirtyText})),
      h('div', {class: 'lh-project-file-controls'},
        mdToggle,
        cur && cur.path !== 'spec.md' && !cur.locked && !cur.is_stub
          ? button('Reset stub', {cls: 'lh-btn-sm', onClick: () => resetFileToStub(cur.path)})
          : null,
        cur && cur.path !== 'spec.md' && !cur.locked
          ? button('Delete file', {cls: 'lh-btn-sm', onClick: () => deleteFileByPath(cur.path)})
          : null));

    syncWorkbenchMode(cur, textValue);
    runBtn.hidden = proj.runner === 'markdown';
    setRunLabel(proj.runner === 'sql-suite' ? 'Run SQL Suite' : 'Run Tests');
    updateSubmitEnabled();
  }

  function handleEditorInput(val) {
    const proj = state?.project;
    const cid = getCourseId();
    if (!proj || !cid || !activePath) return;
    DRAFT_BUFFERS.set(draftKey(cid, proj.project_id, activePath), val);
    const cur = currentFile();
    const dirty = cur ? val !== cur.content : true;
    setDirtyLabel(dirty ? 'Unsaved draft (preserved across tabs)' : (cur?.is_stub ? 'Starter stub — edit manually' : `v${cur?.version || 1} saved`));
    const badgeEl = Array.from(fileList.querySelectorAll('.lh-project-file-btn')).find(b => b.dataset.path === activePath)?.querySelector('[data-part="file-badge"]');
    if (badgeEl) {
      const nextState = dirty ? 'unsaved' : (cur?.is_stub ? 'stub' : 'edited');
      badgeEl.dataset.state = nextState;
      badgeEl.textContent = nextState;
    }
    updateSubmitEnabled();
    if (languageFromPath(activePath).id === 'markdown' && !mdPreview.hidden) {
      win.clearTimeout(previewTimer);
      previewTimer = win.setTimeout(() => refreshMarkdownPreview(val), 120);
    }
  }

  async function flushDirtyFiles() {
    const proj = state?.project;
    const cid = getCourseId();
    if (!proj || !cid) return true;
    let allSaved = true;
    for (const f of (proj.files || [])) {
      const key = draftKey(cid, proj.project_id, f.path);
      const buf = DRAFT_BUFFERS.get(key);
      if (typeof buf === 'string' && buf !== f.content) {
        const res = await postStudio({action: 'save-file', path: f.path, content: buf});
        if (res?.project) DRAFT_BUFFERS.delete(key);
        else allSaved = false;
      }
    }
    return allSaved;
  }

  async function selectFile(path) {
    if (activePath === path) return;
    activePath = path;
    renderView({resetScroll: true});
  }

  async function postStudio(body) {
    const cid = getCourseId();
    if (!cid || !api?.paths?.projectStudio || busy) return null;
    busy = true;
    templateSelect.disabled = true;
    selectMenu.refresh();
    newProjectBtn.disabled = true;
    saveBtn.disabled = true;
    try {
      const data = await api.post(api.paths.projectStudio(cid), {project_id: state?.project?.project_id, ...body});
      if (!disposed && data?.project) {
        state = data;
        ACTIVE_BY_COURSE.set(cid, data.project.project_id);
        renderView();
      }
      return data;
    } catch (err) {
      if (!disposed) statusEl.textContent = friendlyError(err, 'Project update failed.');
      return null;
    } finally {
      busy = false;
      templateSelect.disabled = Boolean(runningAbort);
      newProjectBtn.disabled = false;
      saveBtn.disabled = Boolean(runningAbort);
      if (!disposed) renderView();
    }
  }

  async function saveCurrentFile() {
    const proj = state?.project;
    const cid = getCourseId();
    if (busy || runningAbort || !activePath || !proj || !cid) return;
    const next = ide.getValue();
    const key = draftKey(cid, proj.project_id, activePath);
    const data = await postStudio({action: 'save-file', path: activePath, content: next});
    if (data?.project) {
      DRAFT_BUFFERS.delete(key);
      if (!disposed) {
        renderView();
        statusEl.textContent = `Saved ${activePath}.`;
      }
    }
  }

  async function deleteFileByPath(filePath) {
    const cid = getCourseId();
    const pid = state?.project?.project_id;
    if (busy || runningAbort || !cid || !pid || !filePath || filePath === 'spec.md') return;
    const ok = await askConfirmModal({
      title: 'Delete file',
      description: `Remove ${filePath} from this project workspace?`,
      confirmLabel: 'Remove file',
      danger: true,
    });
    if (!ok) return;
    const data = await postStudio({action: 'delete-file', path: filePath});
    if (data?.project) {
      DRAFT_BUFFERS.delete(draftKey(cid, pid, filePath));
      if (!disposed) {
        renderView({resetScroll: true});
        statusEl.textContent = `Removed ${filePath}.`;
      }
    }
  }

  async function resetFileToStub(filePath) {
    const cid = getCourseId();
    const pid = state?.project?.project_id;
    if (busy || runningAbort || !cid || !pid || !filePath || filePath === 'spec.md') return;
    const ok = await askConfirmModal({
      title: 'Reset file to starter stub?',
      description: `Restore ${filePath} to its original starter stub? Your edits to this file will be replaced.`,
      confirmLabel: 'Reset to stub',
      danger: true,
    });
    if (!ok) return;
    const data = await postStudio({action: 'reset-stub', path: filePath});
    if (data?.project) {
      DRAFT_BUFFERS.delete(draftKey(cid, pid, filePath));
      if (!disposed) {
        renderView({resetScroll: true});
        statusEl.textContent = `Reset ${filePath} to starter stub.`;
      }
    }
  }

  async function changeStage(stageId) {
    if (busy || runningAbort) return;
    if (!(await flushDirtyFiles())) return;
    await postStudio({action: 'stage', stage: stageId});
  }

  async function promptNewFile() {
    if (busy || runningAbort) return;
    const clean = await askInputModal({
      title: 'New project file',
      description: 'Add a Python module, test, SQL script, or Markdown note inside this project.',
      label: 'Relative file path',
      defaultValue: 'src/helpers.py',
      placeholder: 'src/helpers.py or tests/test_extra.py',
      submitLabel: 'Create file',
    });
    if (!clean) return;
    if (!(await flushDirtyFiles())) return;
    const starter = clean.endsWith('.sql') ? '-- TODO\n' : (clean.endsWith('.md') ? '# Notes\n\n' : '"""TODO"""\n');
    const data = await postStudio({action: 'save-file', path: clean, content: starter});
    if (data?.project && !disposed) {
      activePath = clean;
      renderView({resetScroll: true});
    }
  }

  async function createCustomProject() {
    if (busy || runningAbort) return;
    const title = await askInputModal({
      title: 'New project workspace',
      description: 'Starts at Stage 1: Align so you can shape the spec and contracts with your tutor first.',
      label: 'Project name',
      defaultValue: 'My Custom Project',
      placeholder: 'e.g. Budget Splitter CLI',
      submitLabel: 'Create project',
    });
    if (!title) return;
    if (!(await flushDirtyFiles())) return;
    const data = await postStudio({action: 'select', project_id: '', title});
    if (!disposed && data?.project) {
      activePath = 'spec.md';
      replace(outputEl);
      statusEl.textContent = `Created “${data.project.title}”.`;
      renderView({resetScroll: true});
    }
  }

  async function applyGuidedSpecTemplate(proj) {
    if (busy || runningAbort || !proj) return;
    const cid = getCourseId();
    const specFile = (proj.files || []).find(f => f.path === 'spec.md');
    const dirty = specFile ? hasUnsaved(cid, proj.project_id, 'spec.md', specFile.content) : false;
    if (specFile && (!specFile.is_stub || dirty)) {
      const ok = await askConfirmModal({
        title: 'Replace spec.md with guided template?',
        description: 'Your current edits in spec.md will be replaced with the annotated 4-step specification template.',
        confirmLabel: 'Replace spec.md',
        danger: true,
      });
      if (!ok) return;
    }
    const nextText = annotatedSpecTemplate(proj);
    activePath = 'spec.md';
    DRAFT_BUFFERS.set(draftKey(cid, proj.project_id, 'spec.md'), nextText);
    renderView({resetScroll: true});
    ide.focus();
  }

  async function teachSpecsInTutor(proj) {
    if (!proj) return;
    if (!(await flushDirtyFiles())) return;
    const specFile = (proj.files || []).find(f => f.path === 'spec.md');
    const prompt = `[Project Studio — Learn Spec Writing Step-by-Step: ${proj.title}]\n`
      + 'I do NOT know how to write software specifications yet. Teach me from zero before coding:\n'
      + '1) Briefly explain Problem & Users, Inputs & Exact Return Output, Invariants/Edge Cases, and Non-Goals using this project.\n'
      + '2) Probe me ONE small question at a time so I draft each section of spec.md myself (do NOT write the final code yet).\n\n'
      + `Current spec.md draft:\n\`\`\`markdown\n${String(specFile?.content || '').slice(0, 1500)}\n\`\`\``;
    if (pane.dataset.expanded === 'true') toggleExpanded(false);
    onProbeInTutor?.(prompt);
  }

  templateSelect.addEventListener('change', async () => {
    const pid = templateSelect.value;
    if (!pid || pid === state?.project?.project_id || busy || runningAbort) return;
    if (!(await flushDirtyFiles())) {
      renderView();
      return;
    }
    const data = await postStudio({action: 'select', project_id: pid});
    if (!disposed && data?.project) {
      activePath = 'spec.md';
      replace(outputEl);
      statusEl.textContent = '';
      renderView({resetScroll: true});
    }
  });

  async function runProject() {
    if (runningAbort || !state?.project) return;
    if (!(await flushDirtyFiles())) return;
    const proj = state.project;
    const abort = new win.AbortController();
    runningAbort = abort;
    runBtn.disabled = true;
    saveBtn.disabled = true;
    templateSelect.disabled = true;
    selectMenu.refresh();
    stopBtn.hidden = false;
    stopBtn.disabled = false;
    ide.setReadOnly(true);
    replace(outputEl);
    statusEl.textContent = 'Starting offline sandbox…';
    const lang = proj.runner === 'sql-suite' ? 'project-sql' : 'project-python';
    try {
      const res = await executeWorksheet({
        root,
        win,
        code: '',
        language: lang,
        abort,
        onPhase: p => { if (!disposed) statusEl.textContent = p; },
        projectFiles: (proj.files || []).map(f => ({path: f.path, content: f.content})),
      });
      if (disposed) return;
      const rep = res?.projectReport || null;
      const table = tableNode(res?.table);
      const outText = [res?.output, res?.error].filter(Boolean).join('\n').slice(0, 12000);
      const summaryRow = rep
        ? h('div', {class: 'lh-project-test-summary'},
            h('span', {class: `lh-badge ${rep.ok ? 'lh-tone-success' : 'lh-tone-danger'}`, text: rep.ok ? `All ${rep.total} passed` : `${rep.passed}/${rep.total} passed`}),
            ...(rep.failed ? [h('span', {class: 'lh-badge lh-tone-danger', text: `${rep.failed} failed`})] : []),
            ...(rep.errors ? [h('span', {class: 'lh-badge lh-tone-warning', text: `${rep.errors} errors`})] : []))
        : null;
      const caseList = rep?.tests?.length
        ? h('ul', {class: 'lh-project-test-cases'}, rep.tests.map(c =>
            h('li', {dataset: {status: c.status}},
              h('strong', {text: `${c.status === 'pass' ? '✓' : '✗'} ${c.test}`}),
              c.detail ? h('pre', {text: c.detail}) : null)))
        : null;
      replace(outputEl, summaryRow, caseList, table, outText ? h('pre', {class: 'lh-project-console', text: outText}) : null);
      statusEl.textContent = res?.error ? 'Sandbox reported an error.' : (rep ? (rep.ok ? 'All tests passed.' : 'Some tests failed.') : 'Run complete.');
      await postStudio({
        action: 'record-run',
        run_summary: {
          ok: rep ? Boolean(rep.ok) : !res?.error,
          passed: rep?.passed || 0,
          failed: rep?.failed || 0,
          errors: rep?.errors || 0,
          total: rep?.total || 0,
          excerpt: outText.slice(0, 1500),
        },
      });
    } catch (err) {
      if (!disposed) statusEl.textContent = err?.message || (typeof err === 'string' && err) || 'Sandbox execution stopped.';
    } finally {
      runningAbort = null;
      runBtn.disabled = false;
      saveBtn.disabled = false;
      templateSelect.disabled = false;
      selectMenu.refresh();
      stopBtn.hidden = true;
      stopBtn.disabled = true;
      ide.setReadOnly(false);
    }
  }

  async function askTutorToProbe() {
    if (!state?.project) return;
    if (!(await flushDirtyFiles())) return;
    const proj = state.project;
    const specFile = (proj.files || []).find(f => f.path === 'spec.md');
    const specBody = specFile?.content || '';
    const prompt = proj.stage === 'align'
      ? `[Project Studio — Align Stage: ${proj.title}]\nHelp me think like a software engineer BEFORE writing code:\n`
        + 'Ask me 3–4 sharp Socratic probing questions about users, data invariants, edge cases, and non-goals so I can finalize spec.md.'
      : `[Project Studio — Spec & Architecture Review: ${proj.title}]\nHere is my draft spec.md:\n\`\`\`markdown\n${specBody.slice(0, 2500)}\n\`\`\`\n`
        + 'Probe gaps, ambiguity, and missing failure cases. Do NOT write the full implementation yet; if ready for scaffolding, emit a minimal ```lh-project JSON skeleton with TODO stubs.';
    if (pane.dataset.expanded === 'true') toggleExpanded(false);
    onProbeInTutor?.(prompt);
  }

  async function submitForReview() {
    if (!(await flushDirtyFiles())) return;
    const data = await postStudio({action: 'prepare-review'});
    if (data?.tutor_prompt) {
      if (pane.dataset.expanded === 'true') toggleExpanded(false);
      onReviewInTutor?.(data.tutor_prompt);
    }
  }

  return {
    el: pane,
    async load(requestedProjectId = null) {
      const cid = getCourseId();
      if (!cid || !api?.paths?.projectStudio) return;
      if (loadedCourse !== cid) {
        loadedCourse = cid;
        activePath = 'spec.md';
        replace(outputEl);
        statusEl.textContent = '';
      }
      const seq = ++loadSeq;
      const pid = requestedProjectId || ACTIVE_BY_COURSE.get(cid) || null;
      const url = api.paths.projectStudio(cid) + (pid ? `?project_id=${encodeURIComponent(pid)}` : '');
      try {
        const data = await api.get(url);
        if (seq !== loadSeq || disposed || cid !== getCourseId()) return;
        if (data?.project) {
          state = data;
          ACTIVE_BY_COURSE.set(cid, data.project.project_id);
          renderView({resetScroll: true});
        }
      } catch (err) {
        if (seq === loadSeq && !disposed) statusEl.textContent = friendlyError(err, 'Could not open Project Studio.');
      }
    },
    dispose() {
      disposed = true;
      doc.removeEventListener('keydown', onGlobalKeyDown);
      win.clearTimeout(previewTimer);
      runningAbort?.abort();
      selectMenu.destroy();
      ide.dispose();
    },
  };
}
