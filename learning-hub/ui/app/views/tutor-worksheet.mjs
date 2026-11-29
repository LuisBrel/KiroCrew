/** A private, per-conversation scratchpad. Only the edited prompt is sent to the tutor. */
import {h, button, replace} from '../dom.mjs';
import {GATEWAY_BASE} from '../api.mjs';
import {ensureStyles} from '../render-client.mjs';

const ROOT = GATEWAY_BASE + '/worksheet';
const SIZE = 12000;
const TEXT = {
  python: {label: 'Python', example: '# Predict the output, then run. Change b to a.copy() and try again.\na = [1, 2]\nb = a\nb.append(3)\nprint(a)'},
  sql: {label: 'SQL', example: '-- Which group has the higher mean? Try filtering a group.\nCREATE TABLE study (cohort TEXT, minutes INTEGER);\nINSERT INTO study VALUES (\'A\', 12), (\'A\', 18), (\'B\', 25);\nSELECT cohort, AVG(minutes) AS mean_minutes\nFROM study\nGROUP BY cohort;'},
  statistics: {label: 'Statistics', example: '# Synthetic delivery times, in minutes. Which summary moves more after an outlier?\nfrom statistics import mean, median\nminutes = [20, 23, 24, 25, 26, 55]\nprint("Mean:", round(mean(minutes), 2))\nprint("Median:", median(minutes))'},
  math: {label: 'Math', example: '# Check candidate roots exactly. Then explain why these are the only roots.\nfrom sympy import Eq, solve, symbols\nx = symbols("x")\nequation = Eq(x**2 - 5*x + 6, 0)\nprint(solve(equation, x))'},
  scratchpad: {label: 'Scratchpad', example: 'Goal / Claim:\n- \n\nKey reasoning / Structure:\n- \n\nSelf-check / Conclusion:\n- '},
};
const STARTS = new Map();
const CORE = ['pyodide.js', 'pyodide.asm.js', 'pyodide.asm.wasm.gz', 'python_stdlib.zip', 'pyodide-lock.json'];
const SCRATCHPAD_COURSES = new Set(['german', 'interdisciplinary-knowledge', 'communication-business']);

export function worksheetLanguage(lang) {
  const name = String(lang || '').trim().toLowerCase();
  if (['py', 'python', 'python3'].includes(name)) return 'python';
  if (['sql', 'sqlite', 'sqlite3'].includes(name)) return 'sql';
  if (['scratchpad', 'draft', 'notes', 'text'].includes(name)) return 'scratchpad';
  return null;
}

function startLanguage(course, title) {
  if (SCRATCHPAD_COURSES.has(course)) return 'scratchpad';
  if (/\bsql\b|database/i.test(title)) return 'sql';
  if (course === 'statistics') return 'statistics';
  if (course === 'math-analysis') return 'math';
  return 'python';
}

async function fetchAsset(win, name, signal) {
  const reply = await win.fetch(`${ROOT}/assets/${encodeURIComponent(name)}`, {signal, redirect: 'error'});
  if (!reply.ok) throw new Error('The offline worksheet runtime is unavailable.');
  return reply;
}

async function runtimeAssets(win, code, language, signal) {
  const [manifest, kernel] = await Promise.all([
    fetchAsset(win, 'manifest.json', signal).then(r => r.json()),
    fetchAsset(win, 'kernel.js', signal).then(r => r.text()),
  ]);
  const packages = new Set();
  if (language === 'sql' || /\bsqlite3\b/.test(code)) packages.add('sqlite3');
  if (/\b(?:numpy|pandas)\b/.test(code)) packages.add('numpy');
  if (/\bpandas\b/.test(code)) ['pandas', 'python-dateutil', 'pytz', 'six'].forEach(x => packages.add(x));
  if (/\b(?:sympy|mpmath)\b/.test(code)) packages.add('mpmath');
  if (language === 'math' || /\bsympy\b/.test(code)) { packages.add('sympy'); packages.add('mpmath'); }
  const files = [...CORE, ...[...packages].map(name => manifest.packages[name])];
  const rows = await Promise.all(files.map(async name => {
    if (!manifest.assets[name]) throw new Error('The offline worksheet runtime is incomplete.');
    const bytes = await fetchAsset(win, name, signal).then(r => r.arrayBuffer());
    const digest = await win.crypto.subtle.digest('SHA-256', bytes);
    const hex = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
    if (hex !== manifest.assets[name]) throw new Error('The offline worksheet runtime could not be verified.');
    return [name, bytes];
  }));
  return {kernel, assets: Object.fromEntries(rows)};
}

function execute(win, parent, code, language, abort, onPhase, projectFiles = null) {
  return new Promise((resolve, reject) => {
    const iframe = h('iframe', {hidden: true, title: 'Isolated worksheet runtime', attrs: {sandbox: 'allow-scripts'}});
    const channel = new win.MessageChannel();
    const {signal} = abort;
    let connected = false, settled = false, timer;
    function cleanup(error, result) {
      if (settled) return;
      settled = true;
      win.clearTimeout(timer);
      win.removeEventListener('message', connect);
      signal.removeEventListener('abort', cancel);
      if (connected) channel.port1.postMessage('stop');
      channel.port1.close();
      if (!connected) channel.port2.close();
      iframe.remove();
      if (error) { reject(error); abort.abort(); }
      else resolve(result);
    }
    function cancel() { cleanup(new Error('Run stopped.')); }
    function connect(event) {
      // Checking source AND the opaque origin prevents an ordinary same-origin
      // document from receiving code or being accepted as a sandbox.
      if (event.source !== iframe.contentWindow || event.origin !== 'null' || event.data !== 'learning-hub:worksheet-ready' || connected) return;
      connected = true;
      iframe.contentWindow.postMessage('learning-hub:worksheet', '*', [channel.port2]);
    }
    signal.addEventListener('abort', cancel, {once: true});
    win.addEventListener('message', connect);
    timer = win.setTimeout(() => cleanup(new Error('The offline runtime did not start. Check that Learning Hub is up to date.')), 25000);
    channel.port1.onmessage = async event => {
      const value = event.data;
      if (value?.ready === true) {
        try {
          const combined = Array.isArray(projectFiles)
            ? projectFiles.map(f => String(f?.content || '')).join('\n')
            : code;
          const pkgLang = language === 'project-sql' ? 'sql' : (language === 'project-python' ? 'python' : language);
          const {kernel, assets} = await runtimeAssets(win, combined, pkgLang, signal);
          if (!settled) channel.port1.postMessage({kernel, input: {assets, code, language, projectFiles}}, Object.values(assets));
        } catch (error) { cleanup(error); }
      } else if (value?.running === true) {
        onPhase('Running…');
        win.clearTimeout(timer);
        timer = win.setTimeout(() => cleanup(new Error('The worksheet exceeded its run time. Try a smaller example.')), 9000);
      } else if (value?.loading === true) {
        onPhase('Loading worksheet libraries…');
      } else if (value && (typeof value.output === 'string' || typeof value.error === 'string')) cleanup(null, value);
    };
    iframe.src = `${ROOT}/frame`;
    parent.append(iframe);
  });
}

export function executeWorksheet({root, win, code = '', language = 'python', abort = new win.AbortController(), onPhase = () => {}, projectFiles = null}) {
  return execute(win, root, code, language, abort, onPhase, projectFiles);
}

export function tableNode(table) {
  if (!Array.isArray(table?.columns) || !Array.isArray(table?.rows)) return null;
  return h('div', {class: 'lh-worksheet-table', attrs: {tabindex: '0', 'aria-label': 'SQL result rows'}},
    h('table', null,
      h('thead', null, h('tr', null, table.columns.slice(0, 24).map(value => h('th', {text: value, attrs: {scope: 'col'}})))),
      h('tbody', null, table.rows.slice(0, 50).filter(Array.isArray).map(row =>
        h('tr', null, row.slice(0, 24).map(value => h('td', {text: value ?? 'NULL'})))))));
}

export function openWorksheet({root, win, dialog, render, api = null, course, sessionId, sectionId = null,
  slotKey = null, topic, fromCode, onAsk}) {
  ensureStyles(root);
  const key = `learning-hub:worksheet:v1:${course}:${sessionId}`;
  let drafts = STARTS.get(key);
  if (!drafts) {
    try { drafts = JSON.parse(win.localStorage.getItem(key)); } catch { /* storage unavailable */ }
    if (!drafts || Object.getPrototypeOf(drafts) !== Object.prototype) drafts = {};
    STARTS.set(key, drafts);
  }
  const initial = Object.hasOwn(TEXT, fromCode?.language) ? fromCode.language : startLanguage(course, topic);
  let language = initial;
  const languageButtons = Object.entries(TEXT).map(([id, info]) => h('button', {
    type: 'button', text: info.label, dataset: {language: id}, attrs: {'aria-pressed': id === initial ? 'true' : 'false'},
    onClick: () => switchLanguage(id),
  }));
  const languages = h('div', {class: 'lh-worksheet-languages', attrs: {role: 'group', 'aria-label': 'Worksheet language'}}, languageButtons);
  const painted = h('pre', {class: 'lh-worksheet-code-layer', attrs: {'aria-hidden': 'true'}});
  const gutter = h('pre', {class: 'lh-worksheet-gutter', attrs: {'aria-hidden': 'true'}});
  const editor = h('textarea', {rows: 9, maxLength: SIZE, spellcheck: false,
    attrs: {'aria-label': 'Worksheet code', wrap: 'off', autocapitalize: 'off', autocomplete: 'off', autocorrect: 'off'}});
  const editSurface = h('div', {class: 'lh-worksheet-editor'}, gutter,
    h('div', {class: 'lh-worksheet-viewport'}, painted, editor));
  const note = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const time = h('span', {class: 'lh-worksheet-elapsed', hidden: true, attrs: {'aria-hidden': 'true'}});
  const output = h('div', {class: 'lh-worksheet-result', attrs: {'aria-label': 'Worksheet result'}});
  const run = button('Run worksheet', {icon: 'code', primary: true, onClick: runCode});
  const stop = button('Stop', {icon: 'close', onClick: () => pending?.abort()});
  const example = button('Load starter', {onClick: loadStarter});
  const importCode = button('Load tutor code', {onClick: loadTutorCode});
  const ask = button('Ask tutor about this', {icon: 'chat', onClick: askTutor});
  const body = h('div', {class: 'lh-worksheet'}, languages, editSurface,
    h('div', {class: 'lh-row lh-worksheet-actions'}, run, stop, example, importCode, ask, time), note, output);
  const CODE_DESC = 'Run code locally. Each run starts fresh. Share it with your tutor when you want feedback.';
  const PAD_DESC = 'Draft locally. Changes are saved in this browser. Share with your tutor when you want feedback.';
  const handle = dialog({title: initial === 'scratchpad' ? 'Writing scratchpad' : 'Practice worksheet',
    description: initial === 'scratchpad' ? PAD_DESC : CODE_DESC,
    body, className: 'lh-worksheet-dialog', initialFocus: 'textarea'});
  let pending = null, closed = false, last = null, offeredCode = fromCode?.text?.slice(0, SIZE) || '';
  let paintTimer = 0, paintRevision = 0, clock = 0, began = 0;
  const saved = typeof drafts[initial] === 'string' ? drafts[initial] : '';
  editor.value = saved || offeredCode || TEXT[initial].example;
  if (offeredCode === editor.value) { remember(); offeredCode = ''; }
  if (offeredCode) note.textContent = 'This worksheet has a draft. Load tutor code to replace it.';

  function remember() {
    drafts[language] = editor.value.slice(0, SIZE);
    try { win.localStorage.setItem(key, JSON.stringify(drafts)); } catch { /* local draft remains in memory */ }
  }

  function resetOutput() {
    last = null;
    replace(output);
    note.textContent = '';
    time.hidden = true;
    setButtons();
  }

  function setButtons() {
    const isPad = language === 'scratchpad';
    body.classList.toggle('lh-worksheet-scratchpad', isPad);
    editor.setAttribute('wrap', isPad ? 'soft' : 'off');
    if (isPad) editor.scrollLeft = 0;
    const dlgTitle = handle?.dialog?.querySelector('.lh-dlg-body > h2');
    if (dlgTitle) dlgTitle.textContent = isPad ? 'Writing scratchpad' : 'Practice worksheet';
    const dlgDesc = handle?.dialog?.querySelector('.lh-dlg-body > p.lh-small');
    if (dlgDesc) dlgDesc.textContent = isPad ? PAD_DESC : CODE_DESC;
    run.hidden = isPad;
    run.disabled = isPad || !!pending || !editor.value.trim();
    stop.hidden = !pending;
    ask.disabled = !!pending || !editor.value.trim();
    const askSpan = ask.querySelector('span');
    if (askSpan) askSpan.textContent = isPad ? 'Send draft to Tutor' : 'Ask tutor about this';
    example.disabled = !!pending;
    importCode.disabled = !!pending;
    importCode.hidden = !offeredCode || language !== initial;
    for (const choice of languageButtons) {
      choice.disabled = !!pending;
      choice.setAttribute('aria-pressed', String(choice.dataset.language === language));
    }
    editor.readOnly = !!pending;
    if (isPad) {
      const words = editor.value.trim() ? editor.value.trim().split(/\s+/).length : 0;
      note.textContent = `${words} words · ${editor.value.length} chars (saved locally)`;
    }
  }

  function alignEditor() {
    painted.scrollLeft = editor.scrollLeft;
    painted.scrollTop = editor.scrollTop;
    gutter.scrollTop = editor.scrollTop;
  }

  function paintCode() {
    win.clearTimeout(paintTimer);
    const revision = ++paintRevision, source = editor.value;
    gutter.textContent = source.split('\n').map((_, index) => index + 1).join('\n') + '\n';
    if (language === 'scratchpad') {
      painted.textContent = '';
      alignEditor();
      return;
    }
    painted.textContent = source + '\n';
    alignEditor();
    if (!source || !render) return;
    paintTimer = win.setTimeout(async () => {
      const fragment = await render.fragment(source, {kind: 'code', lang: language === 'sql' ? 'sql' : 'python'});
      if (closed || paintRevision !== revision) return;
      const code = fragment.querySelector('pre > code');
      if (code?.textContent !== source) return;
      replace(painted, Array.from(code.childNodes), '\n');
      alignEditor();
    }, 180);
  }

  function switchLanguage(id) {
    if (pending || language === id) return;
    language = id;
    delete example.dataset.confirm;
    editor.value = typeof drafts[id] === 'string' ? drafts[id] : TEXT[id].example;
    editor.scrollTop = editor.scrollLeft = 0;
    resetOutput();
    paintCode();
  }

  function loadStarter() {
    const sample = TEXT[language].example;
    if (editor.value.trim() && editor.value !== sample && !example.dataset.confirm) {
      example.dataset.confirm = 'true';
      note.textContent = 'Press Load starter again to replace this worksheet.';
      return;
    }
    delete example.dataset.confirm;
    editor.value = sample;
    remember();
    resetOutput();
    paintCode();
    editor.focus();
  }

  function loadTutorCode() {
    if (!offeredCode || pending) return;
    editor.value = offeredCode;
    offeredCode = '';
    remember();
    resetOutput();
    paintCode();
    editor.focus();
  }

  async function runCode() {
    if (language === 'scratchpad') return;
    const code = editor.value.trim();
    if (!code || pending || closed) return;
    if (code.length > SIZE) { note.textContent = 'This worksheet is too long. Split it into smaller examples.'; return; }
    const activeRun = new win.AbortController();
    pending = activeRun;
    resetOutput();
    began = win.performance.now();
    const elapsed = () => ((win.performance.now() - began) / 1000).toFixed(1) + ' s';
    const tick = () => { time.textContent = elapsed(); };
    tick();
    time.hidden = false;
    clock = win.setInterval(tick, 100);
    note.textContent = 'Opening the offline runtime…';
    try {
      const result = await execute(win, root, code, language, activeRun, phase => { note.textContent = phase; });
      if (closed) return;
      last = result;
      note.textContent = result.error ? 'The worksheet returned an error.' : 'Run complete.';
      const table = tableNode(result.table);
      const text = [result.output?.slice(0, 18000), result.error?.slice(0, 2800)].filter(Boolean).join('\n');
      const runPath = api?.paths?.recordWorksheetRun?.(course);
      if (runPath && typeof api.post === 'function') {
        const durMs = Math.max(0, Math.round(win.performance.now() - began));
        Promise.resolve(api.post(runPath, {
          language: language === 'sql' ? 'sql' : 'python',
          ok: !result.error,
          duration_ms: durMs,
          section_id: sectionId || undefined,
          slot_key: slotKey || undefined,
          error_kind: result.error ? String(result.error).split(':')[0].slice(0, 48) : undefined,
        })).catch(() => {});
      }
      replace(output, text ? h('pre', {text}) : null, table,
        result.clipped || result.table?.clipped ? h('p', {class: 'lh-small', text: 'Only the first part of the output is shown.'}) : null,
        !text && !table ? h('p', {class: 'lh-small', text: 'No output. Try print() to see a value.'}) : null);
    } catch (error) {
      if (!closed) note.textContent = error.message;
    } finally {
      win.clearInterval(clock);
      if (!closed) {
        tick();
        if (note.textContent) note.append(h('span', {class: 'lh-vh', text: ` Elapsed time ${elapsed()}.`}));
      }
      if (pending === activeRun) { pending = null; setButtons(); }
    }
  }

  function askTutor() {
    const code = editor.value.trim();
    if (language === 'scratchpad') {
      const prompt = `Review my structured draft on “${topic || 'the current topic'}” and tell me the strongest part plus one specific improvement:\n\n${code}`;
      handle.close();
      onAsk(prompt);
      return;
    }
    const codeLanguage = language === 'sql' ? 'sql' : 'python';
    const output = [last?.output, last?.error, last?.table ? JSON.stringify(last.table) : ''].filter(Boolean).join('\n').slice(0, 1200);
    const longest = Math.max(2, ...Array.from(code.matchAll(/`+/g), run => run[0].length));
    const fence = '`'.repeat(longest + 1);
    const prompt = `Help me understand or debug this worksheet about “${topic || 'the current topic'}”. Identify one next step I can try.\n\n${fence}${codeLanguage}\n${code}\n${fence}`
      + (output ? `\n\nWorksheet output (excerpt):\n${output}` : '');
    handle.close();
    onAsk(prompt);
  }

  editor.addEventListener('input', () => { delete example.dataset.confirm; remember(); resetOutput(); paintCode(); });
  editor.addEventListener('scroll', alignEditor);
  editor.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') { event.preventDefault(); runCode(); }
  });
  handle.done.then(() => {
    closed = true;
    win.clearTimeout(paintTimer);
    win.clearInterval(clock);
    pending?.abort();
  });
  setButtons();
  paintCode();
  return handle;
}
