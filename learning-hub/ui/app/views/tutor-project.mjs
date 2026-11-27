/** Project Studio side-pane for Tutor Chat:
 *  Align -> Spec & Arch -> Skeleton -> Implement & Test -> Review & Defend.
 *  Runs multi-file Python/unittest and multi-script SQLite workspaces inside
 *  the isolated worksheet sandbox and sends structured files to Tutor for critique. */
import {h, button, replace} from '../dom.mjs';
import {friendlyError} from '../api.mjs';
import {executeWorksheet, tableNode} from './tutor-worksheet.mjs';

const STAGES = Object.freeze([
  {id: 'align', label: '1. Align'},
  {id: 'spec', label: '2. Spec & Arch'},
  {id: 'skeleton', label: '3. Skeleton'},
  {id: 'implement', label: '4. Build & Test'},
  {id: 'review', label: '5. Review'},
]);

export function hydrateProjectCards(root, onApplySkeleton) {
  if (!root || typeof onApplySkeleton !== 'function') return;
  for (const codeEl of Array.from(root.querySelectorAll('pre > code.language-lh-project, pre > code.lang-lh-project'))) {
    const pre = codeEl.closest('pre');
    const wrap = pre?.closest('.code, .codeblock') || pre;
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
      button('Apply skeleton to Project Studio', {
        icon: 'code',
        primary: true,
        cls: 'lh-btn-sm',
        onClick: () => onApplySkeleton(spec),
      }));
    wrap.replaceWith(card);
  }
}

export function createProjectStudioPane({win, api, root, getCourseId, onSendToTutor, onFillTutor, onClose}) {
  const pane = h('aside', {
    class: 'lh-card lh-project-pane',
    hidden: true,
    attrs: {'aria-label': 'Project Studio workspace'},
    dataset: {part: 'project-studio'},
  });
  let state = null;
  let activePath = 'spec.md';
  let dirtyContent = null;
  let runningAbort = null;
  let busy = false;
  let disposed = false;

  const titleEl = h('h2', {class: 'lh-project-title', text: 'Project Studio'});
  const stageBar = h('div', {class: 'lh-project-stages', attrs: {role: 'group', 'aria-label': 'Project workflow stages'}});
  const templateSelect = h('select', {class: 'lh-select lh-project-select', attrs: {'aria-label': 'Project workspace'}});
  const newProjectBtn = button('New', {cls: 'lh-btn-sm', title: 'Start a fresh custom project workspace', onClick: createCustomProject});
  const closeBtn = button('Close', {icon: 'close', cls: 'lh-btn-sm', onClick: () => onClose?.()});

  const fileList = h('ul', {class: 'lh-project-files', attrs: {'aria-label': 'Project files'}});
  const addFileBtn = button('+ File', {cls: 'lh-btn-sm', onClick: promptNewFile});

  const fileHeader = h('div', {class: 'lh-project-file-bar'});
  const editor = h('textarea', {
    class: 'lh-input lh-project-editor',
    rows: 13,
    spellcheck: false,
    attrs: {'aria-label': 'Project file editor', wrap: 'off', autocapitalize: 'off', autocomplete: 'off', autocorrect: 'off'},
  });

  const statusEl = h('p', {class: 'lh-small lh-project-status', attrs: {role: 'status'}});
  const runBtn = button('Run Tests', {icon: 'code', primary: true, cls: 'lh-btn-sm', onClick: runProject});
  const stopBtn = button('Stop', {icon: 'close', cls: 'lh-btn-sm', hidden: true, onClick: () => runningAbort?.abort()});
  const saveBtn = button('Save file', {cls: 'lh-btn-sm', onClick: () => saveCurrentFile()});
  const shapeBtn = button('Probe spec with Tutor', {icon: 'chat', cls: 'lh-btn-sm', onClick: askTutorToProbe});
  const submitBtn = button('Submit to Tutor for review', {icon: 'sparkle', cls: 'lh-btn-sm', onClick: submitForReview});
  const outputEl = h('div', {class: 'lh-project-output', attrs: {'aria-label': 'Sandbox test output'}});

  pane.append(
    h('div', {class: 'lh-project-head'},
      h('div', null, h('p', {class: 'lh-kicker', text: 'Developer Studio'}), titleEl),
      h('div', {class: 'lh-row', style: {gap: '6px'}}, templateSelect, newProjectBtn, closeBtn)),
    stageBar,
    h('div', {class: 'lh-project-body'},
      h('div', {class: 'lh-project-tree-col'},
        h('div', {class: 'lh-project-tree-head'}, h('span', {class: 'lh-kicker', text: 'Files'}), addFileBtn),
        fileList),
      h('div', {class: 'lh-project-editor-col'},
        fileHeader,
        editor)),
    h('div', {class: 'lh-row lh-project-actions'}, saveBtn, runBtn, stopBtn, shapeBtn, submitBtn),
    statusEl,
    outputEl,
  );

  function currentFile() {
    const files = state?.project?.files || [];
    return files.find(f => f.path === activePath) || files[0] || null;
  }

  function render() {
    if (!state?.project) return;
    const proj = state.project;
    titleEl.textContent = proj.title || 'Project Studio';

    // Stage stepper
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

    // Workspace / template dropdown
    const existingIds = new Set((state.projects || []).map(p => p.project_id));
    const opts = [];
    for (const p of (state.projects || [])) {
      opts.push(h('option', {value: p.project_id, text: `${p.title} (${p.stage})`}));
    }
    for (const t of (state.templates || [])) {
      if (!existingIds.has(t.id)) {
        opts.push(h('option', {value: t.id, text: `Starter: ${t.title}`}));
      }
    }
    replace(templateSelect, ...opts);
    templateSelect.value = proj.project_id;

    // Files list
    const files = proj.files || [];
    if (!files.some(f => f.path === activePath) && files.length) {
      activePath = files[0].path;
      dirtyContent = null;
    }
    replace(fileList, ...files.map(f => {
      const btn = h('button', {
        type: 'button',
        class: `lh-project-file-btn${f.path === activePath ? ' is-active' : ''}`,
      },
      h('span', {text: f.path}),
      h('span', {class: 'lh-project-badge', text: f.is_stub ? 'stub' : 'edited'}));
      btn.addEventListener('click', () => selectFile(f.path));
      return h('li', null, btn);
    }));

    const cur = currentFile();
    const textValue = dirtyContent !== null ? dirtyContent : (cur?.content ?? '');
    if (editor.value !== textValue) editor.value = textValue;
    replace(fileHeader,
      h('code', {text: cur?.path || 'spec.md'}),
      h('span', {class: 'lh-small', text: dirtyContent !== null ? 'Unsaved edits' : (cur?.is_stub ? 'Starter stub — edit manually' : `v${cur?.version || 1} saved`)}));

    runBtn.textContent = proj.runner === 'sql-suite' ? 'Run SQL Suite' : 'Run Tests';
    const hasEditedCode = files.some(f => f.path !== 'spec.md' && !f.is_stub);
    submitBtn.disabled = busy || !hasEditedCode;
  }

  async function selectFile(path) {
    if (dirtyContent !== null && activePath) await saveCurrentFile();
    activePath = path;
    dirtyContent = null;
    render();
  }

  async function postStudio(body) {
    const cid = getCourseId();
    if (!cid || !api?.paths?.projectStudio) return null;
    busy = true;
    try {
      const data = await api.post(api.paths.projectStudio(cid), {project_id: state?.project?.project_id, ...body});
      if (!disposed && data?.project) {
        state = data;
        dirtyContent = null;
        render();
      }
      return data;
    } catch (err) {
      if (!disposed) statusEl.textContent = friendlyError(err, 'Project update failed.');
      return null;
    } finally {
      busy = false;
      if (!disposed) render();
    }
  }

  async function saveCurrentFile() {
    if (!activePath || !state?.project) return;
    const next = editor.value;
    dirtyContent = null;
    const data = await postStudio({action: 'save-file', path: activePath, content: next});
    if (data && !disposed) statusEl.textContent = `Saved ${activePath}.`;
  }

  async function changeStage(stageId) {
    if (dirtyContent !== null) await saveCurrentFile();
    await postStudio({action: 'stage', stage: stageId});
  }

  async function promptNewFile() {
    const name = win.prompt?.('Relative file path (e.g. src/helpers.py or queries_extra.sql):', 'src/helpers.py');
    if (!name || !name.trim()) return;
    const clean = name.trim();
    if (dirtyContent !== null) await saveCurrentFile();
    activePath = clean;
    const data = await postStudio({action: 'save-file', path: clean, content: clean.endsWith('.sql') ? '-- TODO\n' : '"""TODO"""\n'});
    if (data && !disposed) {
      activePath = clean;
      render();
    }
  }

  async function createCustomProject() {
    const title = win.prompt?.('Project name (will start at Stage 1: Align):', 'My Custom Project');
    if (!title || !title.trim()) return;
    const cid = getCourseId();
    const data = await api.post(api.paths.projectStudio(cid), {action: 'select', title: title.trim()});
    if (!disposed && data?.project) {
      state = data;
      activePath = 'spec.md';
      dirtyContent = null;
      statusEl.textContent = `Created “${data.project.title}”.`;
      render();
    }
  }

  templateSelect.addEventListener('change', async () => {
    const pid = templateSelect.value;
    if (!pid || pid === state?.project?.project_id) return;
    if (dirtyContent !== null) await saveCurrentFile();
    const cid = getCourseId();
    const data = await api.post(api.paths.projectStudio(cid), {action: 'select', project_id: pid});
    if (!disposed && data?.project) {
      state = data;
      activePath = 'spec.md';
      dirtyContent = null;
      replace(outputEl);
      statusEl.textContent = '';
      render();
    }
  });

  editor.addEventListener('input', () => {
    dirtyContent = editor.value;
    const tag = fileHeader.querySelector('span');
    if (tag) tag.textContent = 'Unsaved edits';
  });

  async function runProject() {
    if (runningAbort || !state?.project) return;
    if (dirtyContent !== null) await saveCurrentFile();
    const proj = state.project;
    const abort = new win.AbortController();
    runningAbort = abort;
    runBtn.disabled = true;
    stopBtn.hidden = false;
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
      if (!disposed) statusEl.textContent = err.message || 'Sandbox execution stopped.';
    } finally {
      runningAbort = null;
      runBtn.disabled = false;
      stopBtn.hidden = true;
    }
  }

  function askTutorToProbe() {
    if (!state?.project) return;
    const proj = state.project;
    const specFile = (proj.files || []).find(f => f.path === 'spec.md');
    const specBody = (dirtyContent !== null && activePath === 'spec.md') ? dirtyContent : (specFile?.content || '');
    const prompt = proj.stage === 'align'
      ? `[Project Studio — Align Stage: ${proj.title}]\nHelp me think like a software engineer BEFORE writing code:\n`
        + 'Ask me 3–4 sharp Socratic probing questions about users, data invariants, edge cases, and non-goals so I can finalize spec.md.'
      : `[Project Studio — Spec & Architecture Review: ${proj.title}]\nHere is my draft spec.md:\n\`\`\`markdown\n${specBody.slice(0, 2500)}\n\`\`\`\n`
        + 'Probe gaps, ambiguity, and missing failure cases. Do NOT write the full implementation yet; if ready for scaffolding, emit a minimal ```lh-project JSON skeleton with TODO stubs.';
    onFillTutor?.(prompt);
  }

  async function submitForReview() {
    if (dirtyContent !== null) await saveCurrentFile();
    const data = await postStudio({action: 'prepare-review'});
    if (data?.tutor_prompt) onSendToTutor?.(data.tutor_prompt);
  }

  return {
    el: pane,
    async load() {
      const cid = getCourseId();
      if (!cid || !api?.paths?.projectStudio) return;
      try {
        const data = await api.get(api.paths.projectStudio(cid));
        if (!disposed && data?.project) {
          state = data;
          render();
        }
      } catch (err) {
        if (!disposed) statusEl.textContent = friendlyError(err, 'Could not open Project Studio.');
      }
    },
    async applySkeleton(spec) {
      const files = Array.isArray(spec?.files) ? spec.files : [];
      if (!files.length) return;
      const data = await postStudio({action: 'apply-skeleton', title: spec.title, runner: spec.runner, files});
      if (data && !disposed) {
        statusEl.textContent = `Applied skeleton (${files.length} files). Review TODOs before coding.`;
      }
    },
    dispose() {
      disposed = true;
      runningAbort?.abort();
    },
  };
}
