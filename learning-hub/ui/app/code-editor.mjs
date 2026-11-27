/** Zero-drift synchronized IDE code editor overlay (line-number gutter, active line,
 *  single-pass syntax highlight layer, IME guard, Tab/Shift+Tab/Enter indent, status bar). */
import {h} from './dom.mjs';
import {highlightToFragment, languageFromPath} from './syntax-highlight.mjs';

const LINE_HEIGHT_PX = 21;
const PAD_TOP_PX = 12;

export function createIdeEditor({win = window, doc = document, onInput, onSave} = {}) {
  const gutterInner = h('div', {class: 'lh-ide-gutter-inner'});
  const gutter = h('div', {class: 'lh-ide-gutter', attrs: {'aria-hidden': 'true'}}, gutterInner);
  const activeLine = h('div', {class: 'lh-ide-active-line', attrs: {'aria-hidden': 'true'}});
  const codeEl = h('code', {class: 'lh-ide-code'});
  const preEl = h('pre', {class: 'lh-ide-highlight', attrs: {'aria-hidden': 'true'}}, codeEl);
  const textarea = h('textarea', {
    class: 'lh-ide-input',
    rows: 16,
    spellcheck: false,
    attrs: {
      'aria-label': 'Project file editor',
      wrap: 'off',
      autocapitalize: 'off',
      autocomplete: 'off',
      autocorrect: 'off',
    },
  });
  const stage = h('div', {class: 'lh-ide-stage'}, activeLine, preEl, textarea);
  const editorFrame = h('div', {class: 'lh-ide', dataset: {lang: 'text'}}, gutter, stage);
  const cursorLabel = h('span', {text: 'Ln 1, Col 1'});
  const langLabel = h('span', {class: 'lh-ide-lang-tag', text: 'Plain Text'});
  const statusBar = h('div', {class: 'lh-ide-statusbar', dataset: {part: 'ide-statusbar'}},
    cursorLabel,
    h('span', {class: 'lh-ide-status-right'},
      h('span', {text: 'Spaces: 4'}),
      h('span', {text: 'UTF-8'}),
      langLabel));
  const rootEl = h('div', {class: 'lh-ide-wrap', dataset: {part: 'ide-wrap'}}, editorFrame, statusBar);

  let currentLang = 'text';
  let lastLineCount = 0;
  let scrollRaf = 0;
  let isComposing = false;
  let disposed = false;

  function updateGutter(text) {
    const count = Math.max(1, text.split('\n').length);
    if (count === lastLineCount) return;
    lastLineCount = count;
    const nums = new Array(count);
    for (let i = 0; i < count; i += 1) nums[i] = String(i + 1);
    gutterInner.textContent = nums.join('\n') + '\n';
  }

  function updateCursorAndLine() {
    if (disposed) return;
    const val = textarea.value;
    const pos = typeof textarea.selectionStart === 'number' ? textarea.selectionStart : 0;
    const before = val.slice(0, pos);
    const lines = before.split('\n');
    const lineIdx = lines.length - 1;
    const col = Array.from(lines[lineIdx]).length + 1;
    cursorLabel.textContent = `Ln ${lineIdx + 1}, Col ${col}`;
    const y = PAD_TOP_PX + lineIdx * LINE_HEIGHT_PX - textarea.scrollTop;
    activeLine.style.transform = `translate3d(0, ${y}px, 0)`;
  }

  function repaintHighlight() {
    if (disposed) return;
    const val = textarea.value;
    updateGutter(val);
    if (isComposing) {
      codeEl.textContent = val + (val.endsWith('\n') || !val ? ' ' : '');
    } else {
      codeEl.replaceChildren(highlightToFragment(doc, val, currentLang));
    }
    preEl.scrollTop = textarea.scrollTop;
    preEl.scrollLeft = textarea.scrollLeft;
    gutterInner.style.transform = `translate3d(0, ${-textarea.scrollTop}px, 0)`;
    updateCursorAndLine();
  }

  function scheduleScrollSync() {
    if (scrollRaf || disposed) return;
    scrollRaf = (win.requestAnimationFrame || (fn => win.setTimeout(fn, 16)))(() => {
      scrollRaf = 0;
      if (disposed) return;
      preEl.scrollTop = textarea.scrollTop;
      preEl.scrollLeft = textarea.scrollLeft;
      gutterInner.style.transform = `translate3d(0, ${-textarea.scrollTop}px, 0)`;
      updateCursorAndLine();
    });
  }

  function replaceRange(start, end, replacement, nextSelStart, nextSelEnd = nextSelStart) {
    textarea.value = textarea.value.slice(0, start) + replacement + textarea.value.slice(end);
    textarea.setSelectionRange(nextSelStart, nextSelEnd);
    repaintHighlight();
    onInput?.(textarea.value);
  }

  textarea.addEventListener('compositionstart', () => { isComposing = true; });
  textarea.addEventListener('compositionend', () => {
    isComposing = false;
    repaintHighlight();
    onInput?.(textarea.value);
  });
  textarea.addEventListener('scroll', scheduleScrollSync, {passive: true});
  textarea.addEventListener('input', () => {
    repaintHighlight();
    onInput?.(textarea.value);
  });
  textarea.addEventListener('click', updateCursorAndLine);
  textarea.addEventListener('keyup', updateCursorAndLine);

  textarea.addEventListener('keydown', ev => {
    if (isComposing || ev.isComposing || ev.keyCode === 229) return;
    if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === 's') {
      ev.preventDefault();
      onSave?.();
      return;
    }
    if (ev.key === 'Tab') {
      ev.preventDefault();
      const val = textarea.value;
      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;
      if (!ev.shiftKey && start === end) {
        replaceRange(start, end, '    ', start + 4);
        return;
      }
      const lineStart = val.lastIndexOf('\n', Math.max(0, start - 1)) + 1;
      const lineEndIdx = val.indexOf('\n', end);
      const lineEnd = lineEndIdx === -1 ? val.length : lineEndIdx;
      const block = val.slice(lineStart, lineEnd);
      const lines = block.split('\n');
      let updatedLines;
      let deltaFirst = 0;
      let deltaTotal = 0;
      if (ev.shiftKey) {
        updatedLines = lines.map((ln, idx) => {
          const m = ln.match(/^(?: {1,4}|\t)/);
          const rm = m ? m[0].length : 0;
          if (idx === 0) deltaFirst = -rm;
          deltaTotal -= rm;
          return ln.slice(rm);
        });
      } else {
        updatedLines = lines.map((ln, idx) => {
          if (idx === 0) deltaFirst = 4;
          deltaTotal += 4;
          return '    ' + ln;
        });
      }
      const nextStart = Math.max(lineStart, start + deltaFirst);
      const nextEnd = Math.max(nextStart, end + deltaTotal);
      replaceRange(lineStart, lineEnd, updatedLines.join('\n'), nextStart, nextEnd);
      return;
    }
    if (ev.key === 'Enter' && !ev.shiftKey && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;
      if (start !== end) return;
      const val = textarea.value;
      const lineStart = val.lastIndexOf('\n', Math.max(0, start - 1)) + 1;
      const lineBefore = val.slice(lineStart, start);
      const indent = (lineBefore.match(/^[ \t]*/) || [''])[0];
      const extra = /:\s*(?:#.*)?$/.test(lineBefore) && currentLang === 'python' ? '    ' : '';
      ev.preventDefault();
      const ins = '\n' + indent + extra;
      replaceRange(start, end, ins, start + ins.length);
    }
  });

  repaintHighlight();

  return {
    el: rootEl,
    textarea,
    setFile(text, filePath, {resetScroll = false} = {}) {
      const meta = languageFromPath(filePath);
      currentLang = meta.id;
      editorFrame.dataset.lang = meta.id;
      langLabel.textContent = meta.label;
      if (textarea.value !== String(text ?? '')) {
        textarea.value = String(text ?? '');
      }
      if (resetScroll) {
        textarea.scrollTop = 0;
        textarea.scrollLeft = 0;
      }
      repaintHighlight();
    },
    getValue() { return textarea.value; },
    setReadOnly(ro) { textarea.readOnly = Boolean(ro); },
    focus() { textarea.focus(); },
    dispose() {
      disposed = true;
      if (scrollRaf) (win.cancelAnimationFrame || win.clearTimeout)(scrollRaf);
    },
  };
}
