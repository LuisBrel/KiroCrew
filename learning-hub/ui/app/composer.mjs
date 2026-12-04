/** The tutor composer bar (R16 H1), modelled on KiroCrew's own dashboard composer: one
 * rounded box holding a message box that grows with its text (up to MAX_LINES, then it
 * scrolls) above a tool bar with the model picker, a slot for extra buttons, and Send,
 * which turns into Stop while the tutor's turn runs. Enter sends, Shift+Enter starts a
 * new line, and nothing is sent while an input method is composing (isComposing, key 229,
 * compositionstart..end). Empty or whitespace-only text never sends.
 *
 * Also here: the model picker (a listbox button: arrows, Home/End, Enter/Space, Escape
 * closes and returns focus) and a small popover helper used for "Tutor settings".
 * Framework-free; every value reaches the page through textContent or setAttribute.
 * The stylesheet is adopted once per document and scoped to .lh-app. */
import {h, uid} from './dom.mjs';
import {icon} from './icons.mjs';

export const MAX_LINES = 8;
const SVG_NS = 'http://www.w3.org/2000/svg';

/** A small decorative glyph for the bar (send arrow, stop square, caret). */
function glyph(kind) {
  const svg = document.createElementNS(SVG_NS, 'svg');
  for (const [k, v] of Object.entries({viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': '2',
    'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true', focusable: 'false', class: 'lh-icon'})) svg.setAttribute(k, v);
  const shapes = {
    send: [['path', {d: 'M12 19V5'}], ['path', {d: 'm6 11 6-6 6 6'}]],
    stop: [['rect', {x: 7, y: 7, width: 10, height: 10, rx: 1.5, fill: 'currentColor', stroke: 'none'}]],
    caret: [['path', {d: 'm7 10 5 5 5-5'}]],
  }[kind] || [];
  for (const [tag, attrs] of shapes) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    svg.appendChild(node);
  }
  svg.dataset.glyph = kind;
  return svg;
}

/** Should this keydown send? Enter without Shift, never while an IME is composing. */
export function isSendKey(e, composing = false) {
  return !!e && e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.keyCode !== 229 && !composing;
}

/** The height a box of this content should take: its scroll height, capped at maxPx. */
export function fitHeight(scrollHeight, minPx, maxPx) {
  const want = Math.max(minPx, Math.ceil(scrollHeight));
  return {height: Math.min(want, maxPx), scroll: want > maxPx};
}

/** createComposer({label, placeholder, onSubmit(text), onStop(), onInput(text)}) -> the bar.
 * onSubmit receives the raw text and returns truthy when it took it (the box is then cleared). */
export function createComposer({win = window, label = 'Message your tutor', placeholder = 'Ask about this section',
  maxLines = MAX_LINES, onSubmit, onStop, onInput, onEmpty, renderMathPreview} = {}) {
  ensureComposerStyles(document);
  const inputId = uid('lh-msg');
  const statusId = `${inputId}-status`;
  const stateId = `${inputId}-state`;
  let composing = false, mode = 'send', canSend = false;

  const input = h('textarea', {id: inputId, rows: 1, placeholder, class: 'lh-composer-input',
    attrs: {'aria-describedby': statusId, autocomplete: 'off', enterkeyhint: 'send'}, dataset: {part: 'message'}});
  const tools = h('div', {class: 'lh-composer-tools', dataset: {part: 'composer-tools'}});
  const slot = h('div', {class: 'lh-composer-slot', dataset: {part: 'composer-slot'}});
  const send = h('button', {type: 'submit', class: 'lh-send', dataset: {part: 'send'},
    attrs: {'aria-label': 'Send message', title: 'Send (Enter). Shift+Enter starts a new line.'}}, glyph('send'), h('span', {class: 'lh-send-text', text: 'Send'}));
  const stop = h('button', {type: 'button', class: 'lh-stop', hidden: true, dataset: {part: 'stop'},
    attrs: {'aria-label': 'Stop the tutor’s reply', title: 'Stop the tutor’s reply. What it has written so far is kept.'}}, glyph('stop'), h('span', {class: 'lh-send-text', text: 'Stop'}));
  const state = h('span', {id: stateId, class: 'lh-sr-only', attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'send-state'}});
  const note = h('p', {id: statusId, class: 'lh-composer-status', attrs: {'aria-live': 'polite'}, dataset: {part: 'composer-status'}});
  const box = h('div', {class: 'lh-composer-box', dataset: {part: 'composer-box'}},
    h('label', {class: 'lh-sr-only', attrs: {for: inputId}, text: label}), input,
    h('div', {class: 'lh-composer-bar'}, tools, slot, h('span', {class: 'lh-composer-gap'}), send, stop));
  const form = h('form', {class: 'lh-composer', dataset: {part: 'composer', mode: 'send'}, attrs: {'aria-label': 'Message composer'}}, box, state, note);

  const mathPreview = renderMathPreview ? h('div', {class: 'lh-composer-math-preview', hidden: true,
    dataset: {part: 'math-preview'}, attrs: {'aria-label': 'Equation preview'}}) : null;
  if (mathPreview) input.after(mathPreview);
  let previewTimer = 0, previewVersion = 0, previewText;
  function refreshPreview() {
    if (!mathPreview || previewText === input.value) return;
    const text = input.value;
    previewText = text;
    const version = ++previewVersion;
    win.clearTimeout(previewTimer);
    mathPreview.hidden = true;
    if (!text || !/[\\$]/.test(text)) return;
    previewTimer = win.setTimeout(async () => {
      const fragment = await renderMathPreview(text);
      if (version === previewVersion && fragment?.childNodes.length) {
        mathPreview.replaceChildren(fragment);
        mathPreview.hidden = false;
      }
    }, 180);
  }

  function metrics() {
    const cs = win.getComputedStyle(input);
    const line = parseFloat(cs.lineHeight) || (parseFloat(cs.fontSize) || 15) * 1.5;
    const pad = (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0);
    const border = (parseFloat(cs.borderTopWidth) || 0) + (parseFloat(cs.borderBottomWidth) || 0);
    return {min: Math.round(line + pad + border), max: Math.round(line * maxLines + pad + border), border};
  }
  /** Grow with the content up to maxLines, then scroll inside. */
  function autosize() {
    refreshPreview();
    if (!input.isConnected) return;
    const m = metrics();
    input.style.height = 'auto';
    const fit = fitHeight(input.scrollHeight + m.border, m.min, m.max);
    input.style.height = `${fit.height}px`;
    input.style.overflowY = fit.scroll ? 'auto' : 'hidden';
    input.dataset.scroll = fit.scroll ? 'true' : 'false';
  }

  function submit() {
    if (mode !== 'send' || !canSend) return false;
    const text = input.value;
    if (!text.trim()) return !!onEmpty?.();
    const taken = onSubmit ? onSubmit(text) : false;
    if (taken) { input.value = ''; autosize(); }
    return !!taken;
  }

  form.addEventListener('submit', e => { e.preventDefault(); submit(); });
  input.addEventListener('compositionstart', () => { composing = true; });
  input.addEventListener('compositionend', () => { win.setTimeout(() => { composing = false; }, 0); });
  input.addEventListener('keydown', e => {
    if (e.key !== 'Enter') return;
    if (!isSendKey(e, composing)) return; // Shift+Enter: a new line; composing: the IME's Enter
    e.preventDefault();
    submit();
  });
  input.addEventListener('input', () => { autosize(); if (onInput) onInput(input.value); });
  stop.addEventListener('click', () => { if (mode === 'stop' && onStop) onStop(); });

  const resize = () => autosize();
  win.addEventListener('resize', resize);

  /** mode: 'send' | 'stop' | 'stopping'; canSend gates Send in send mode. */
  function setMode(next, {canSend: allowed = false} = {}) {
    const prev = mode;
    const hadFocus = document.activeElement === send || document.activeElement === stop;
    mode = next; canSend = !!allowed;
    form.dataset.mode = mode;
    const sending = mode === 'send';
    send.hidden = !sending;
    send.disabled = !sending || !canSend;
    stop.hidden = sending;
    stop.disabled = mode === 'stopping';
    stop.querySelector('.lh-send-text').textContent = mode === 'stopping' ? 'Stopping…' : 'Stop';
    stop.setAttribute('aria-label', mode === 'stopping' ? 'Stopping the tutor’s reply' : 'Stop the tutor’s reply');
    if (prev !== mode) {
      state.textContent = mode === 'stop' ? 'The tutor is answering. The Send button is now Stop.'
        : mode === 'stopping' ? 'Stopping the reply.' : 'Send is available again.';
      // Never strand focus on a button that just disappeared.
      if (hadFocus) (sending ? (canSend ? send : input) : (mode === 'stop' ? stop : input)).focus({preventScroll: true});
    }
  }

  return {
    form, input, tools, slot, send, stop, note,
    value: () => input.value,
    setValue(text) { input.value = String(text ?? ''); autosize(); },
    focus() { input.focus(); },
    autosize, setMode, submit,
    mode: () => mode,
    destroy() { ++previewVersion; win.clearTimeout(previewTimer); win.removeEventListener('resize', resize); },
  };
}

/** The model picker: a button that opens a listbox. Options stay in the DOM while closed,
 * so a list read once is not lost. update() redraws from {items, value, disabled, reason, note}.
 * kicker, part and hint let the same picker serve the tutor mode (R17 K9): data-part is
 * `${part}` on the button and `${part}-list|pop|reason|status` inside; the defaults are the model's. */
export function createModelMenu({onOpen, onPick, label = 'Tutor model', kicker = 'Model', part = 'model',
  hint = 'Choose the model this conversation’s tutor answers with.', preferAbove = true, inlineNote = false} = {}) {
  ensureComposerStyles(document);
  const listId = uid('lh-models'), reasonId = uid('lh-model-why');
  const iconSlot = h('span', {class: 'lh-model-icon', hidden: true, attrs: {'aria-hidden': 'true'}});
  const text = h('span', {class: 'lh-model-text', text: 'Model'});
  const trigger = h('button', {type: 'button', class: 'lh-model-btn', dataset: {part, value: ''},
    attrs: {'aria-haspopup': 'listbox', 'aria-expanded': 'false', 'aria-controls': listId, 'aria-describedby': reasonId}},
  iconSlot, h('span', {class: 'lh-model-k', text: kicker}), text, glyph('caret'));
  const reason = h('span', {id: reasonId, class: 'lh-sr-only', dataset: {part: `${part}-reason`}});
  const list = h('div', {id: listId, class: 'lh-model-list', attrs: {role: 'listbox', 'aria-label': label, tabindex: '-1'}, dataset: {part: `${part}-list`}});
  const status = h('p', {class: 'lh-model-status', dataset: {part: `${part}-status`}});
  const unavailableList = h('ul');
  const disclosure = h('details', {class: 'lh-model-disclosure'},
    h('summary', {text: 'Unavailable local models'}),
    h('p', {text: 'The local supervisor advertises these models. They aren’t available for Tutor on the active inference service.'}),
    unavailableList);
  const pop = h('div', {class: 'lh-model-pop', hidden: true, dataset: {part: `${part}-pop`}}, list, status);
  const el = h('div', {class: 'lh-model-menu'}, trigger, reason, pop);
  let items = [], value = '', active = -1, open = false, sig = '', unavailableSig = '', refocus = false, baseNote = '';

  const view = trigger.ownerDocument.defaultView;
  const place = () => placePopover(trigger, pop, {preferAbove});
  const options = () => Array.from(list.querySelectorAll('[role="option"]'));
  function syncStatusNote(index) {
    if (!inlineNote) return;
    const item = index >= 0 ? items[index] : null;
    const msg = baseNote || item?.note || '';
    status.textContent = msg;
    status.hidden = !msg;
  }
  function mark(i) {
    const all = options();
    if (!all.length) { active = -1; list.removeAttribute('aria-activedescendant'); return; }
    active = Math.max(0, Math.min(all.length - 1, i));
    all.forEach((o, k) => o.classList.toggle('active', k === active));
    list.setAttribute('aria-activedescendant', all[active].id);
    all[active].scrollIntoView({block: 'nearest'});
    syncStatusNote(active);
  }
  function onDoc(e) { if (open && !el.contains(e.target)) close(false); }
  function show() {
    if (trigger.disabled || open) return;
    open = true; pop.hidden = false;
    trigger.setAttribute('aria-expanded', 'true');
    el.dataset.open = 'true';
    const i = items.findIndex(m => m.id === value);
    place();
    mark(i >= 0 ? i : 0);
    view?.addEventListener('resize', place);
    view?.visualViewport?.addEventListener('resize', place);
    list.focus({preventScroll: true});
    document.addEventListener('pointerdown', onDoc, true);
  }
  function close(refocus = true) {
    if (!open) return;
    open = false; pop.hidden = true;
    disclosure.open = false;
    trigger.setAttribute('aria-expanded', 'false');
    delete el.dataset.open;
    view?.removeEventListener('resize', place);
    view?.visualViewport?.removeEventListener('resize', place);
    document.removeEventListener('pointerdown', onDoc, true);
    if (refocus) trigger.focus({preventScroll: true});
  }
  function pick(id) {
    if (items.find(item => item.id === id)?.disabled) return;
    close(true);
    // '' is the course-default option, not "nothing": ignoring it made the default
    // unreachable once a concrete model had been chosen. onOpen callers map '' to null.
    if (typeof id === 'string' && id !== value && onPick) onPick(id);
  }

  const want = () => { if (onOpen) onOpen(); };
  trigger.addEventListener('focus', want);
  trigger.addEventListener('pointerdown', want);
  trigger.addEventListener('click', () => (open ? close(true) : show()));
  trigger.addEventListener('keydown', e => {
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) { e.preventDefault(); want(); show(); }
  });
  list.addEventListener('keydown', e => {
    const n = options().length;
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(true); }
    else if (e.key === 'Tab' && (!disclosure.parentNode || e.shiftKey)) close(false);
    else if (e.key === 'ArrowDown') { e.preventDefault(); mark(active + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); mark(active - 1); }
    else if (e.key === 'Home') { e.preventDefault(); mark(0); }
    else if (e.key === 'End') { e.preventDefault(); mark(n - 1); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); const o = options()[active]; if (o) pick(o.dataset.value); }
  });
  list.addEventListener('pointermove', e => {
    const o = e.target.closest('[role="option"]');
    if (o && list.contains(o)) {
      const idx = options().indexOf(o);
      if (idx >= 0 && idx !== active) mark(idx);
    }
  });
  list.addEventListener('click', e => { const o = e.target.closest('[role="option"]'); if (o && list.contains(o)) pick(o.dataset.value); });
  disclosure.addEventListener('toggle', () => { if (open) place(); });
  disclosure.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(true); }
    else if (e.key === 'Tab' && e.shiftKey) { e.preventDefault(); list.focus({preventScroll: true}); }
  });
  disclosure.addEventListener('focusout', e => { if (!el.contains(e.relatedTarget)) close(false); });

  function update({items: next = [], value: v = '', disabled = false, reason: why = '', note = '', state = '', unavailable = []} = {}) {
    items = next; value = v; baseNote = note;
    const s = next.map(m => `${m.id}=${m.label}=${m.icon || ''}=${m.note || ''}=${!!m.disabled}`).join('|');
    if (s !== sig) {
      sig = s;
      list.replaceChildren(...next.map((m, i) => {
        const glyphNode = m.icon ? icon(m.icon, {size: 14, className: 'lh-icon lh-model-opt-icon'}) : null;
        return h('div', {id: `${listId}-${i}`, class: 'lh-model-opt',
          attrs: {role: 'option', 'aria-selected': 'false', 'aria-disabled': m.disabled ? 'true' : null,
            title: inlineNote ? null : (m.note || null)},
          dataset: {value: m.id, icon: m.icon || ''}},
        glyphNode, m.label);
      }));
    }
    const nextUnavailable = unavailable.join('|');
    if (unavailableSig !== nextUnavailable) {
      unavailableSig = nextUnavailable;
      unavailableList.replaceChildren(...unavailable.map(label => h('li', {text: label})));
      if (unavailable.length) {
        if (!disclosure.parentNode) pop.append(disclosure);
      } else {
        disclosure.open = false;
        disclosure.remove();
      }
    }
    for (const o of options()) o.setAttribute('aria-selected', String(o.dataset.value === value));
    const current = next.find(m => m.id === value);
    if (current?.icon) {
      iconSlot.replaceChildren(icon(current.icon, {size: 14, className: 'lh-icon'}));
      iconSlot.hidden = false;
    } else {
      iconSlot.replaceChildren();
      iconSlot.hidden = true;
    }
    text.textContent = current ? current.short || current.label : 'Course default';
    trigger.dataset.value = value;
    trigger.dataset.state = state;
    // A focused button that becomes disabled drops focus to the page; give it back when the
    // picker is usable again (e.g. after a model switch), unless the learner moved on.
    if (disabled && document.activeElement === trigger) refocus = true;
    trigger.disabled = !!disabled;
    if (!disabled && refocus) {
      refocus = false;
      const a = document.activeElement;
      if (!a || a === document.body || a === trigger) trigger.focus({preventScroll: true});
    }
    trigger.title = why || hint;
    trigger.setAttribute('aria-label', `${label}: ${text.textContent}`);
    reason.textContent = why;
    if (inlineNote) {
      const selIdx = Math.max(0, next.findIndex(m => m.id === value));
      syncStatusNote(active >= 0 ? active : selIdx);
    } else {
      status.textContent = note;
      status.hidden = !note;
    }
    if (disabled) close(false);
    if (open) { place(); if (document.activeElement === list && active < 0) mark(0); }
  }

  return {el, trigger, list, pop, update, open: show, close, isOpen: () => open,
    destroy() { close(false); }};
}

function placePopover(trigger, panel, {preferAbove = false} = {}) {
  const doc = panel.ownerDocument;
  const view = doc.defaultView;
  const viewport = view?.visualViewport;
  const vw = doc.documentElement.clientWidth;
  const vh = doc.documentElement.clientHeight;
  const bottom = viewport ? viewport.offsetTop + viewport.height : vh;
  const top = viewport?.offsetTop || 0;
  const rect = trigger.getBoundingClientRect();
  const above = Math.max(0, rect.top - top - 14);
  const below = Math.max(0, bottom - rect.bottom - 14);
  const useAbove = preferAbove
    ? (above >= Math.min(panel.scrollHeight || 160, 120) || above >= below)
    : (panel.scrollHeight > below && above > below);
  const room = Math.min(520, Math.max(36, useAbove ? above : below));
  const width = Math.min(panel.offsetWidth, vw - 16);
  const left = Math.min(Math.max(8, rect.left), Math.max(8, vw - width - 8));
  panel.dataset.placement = useAbove ? 'above' : 'below';
  Object.assign(panel.style, {position: 'fixed', right: 'auto', left: `${Math.round(left)}px`,
    top: useAbove ? 'auto' : `${Math.round(rect.bottom + 6)}px`,
    bottom: useAbove ? `${Math.round(vh - rect.top + 6)}px` : 'auto',
    maxHeight: `${Math.floor(room)}px`, overflowY: 'auto', overscrollBehavior: 'contain'});
}

/** A button-controlled popover panel (non-modal): Escape and an outside press close it and
 * return focus to the button; opening moves focus to the first control (or the panel). */
export function attachPopover(buttonEl, panel, {onOpen} = {}) {
  const id = panel.id || (panel.id = uid('lh-pop'));
  buttonEl.setAttribute('aria-expanded', 'false');
  buttonEl.setAttribute('aria-controls', id);
  panel.hidden = true;
  if (!panel.hasAttribute('tabindex')) panel.setAttribute('tabindex', '-1');
  const view = panel.ownerDocument.defaultView;
  let open = false;
  function onDoc(e) { if (open && !panel.contains(e.target) && !buttonEl.contains(e.target)) hide(false); }
  const place = () => placePopover(buttonEl, panel);
  function show() {
    if (open) return;
    open = true; panel.hidden = false; buttonEl.setAttribute('aria-expanded', 'true');
    if (onOpen) onOpen();
    place();
    const first = panel.querySelector('button:not([disabled]),input:not([disabled]),select:not([disabled]),[tabindex]:not([tabindex="-1"])');
    (first || panel).focus({preventScroll: true});
    document.addEventListener('pointerdown', onDoc, true);
    view?.addEventListener('resize', place);
  }
  function hide(refocus = true) {
    if (!open) return;
    open = false; panel.hidden = true; buttonEl.setAttribute('aria-expanded', 'false');
    document.removeEventListener('pointerdown', onDoc, true);
    view?.removeEventListener('resize', place);
    if (refocus) buttonEl.focus({preventScroll: true});
  }
  buttonEl.addEventListener('click', () => (open ? hide(true) : show()));
  panel.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hide(true); } });
  return {open: show, close: hide, isOpen: () => open, destroy() {
    document.removeEventListener('pointerdown', onDoc, true);
    view?.removeEventListener('resize', place);
  }};
}

/* ------------------------------------------------------------------ stylesheet */
export const COMPOSER_CSS = `
.lh-app .lh-sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
.lh-app .lh-composer { display: grid; gap: 6px; }
.lh-app .lh-composer-box { position: relative; border: 1px solid var(--lh-border); border-radius: 16px; background: var(--lh-card);
  box-shadow: 0 0 18px #0000000f; transition: box-shadow .18s, border-color .18s; }
.lh-app[data-theme="dark"] .lh-composer-box { box-shadow: 0 0 18px #0000004d; }
.lh-app .lh-composer-box:focus-within { border-color: color-mix(in srgb, var(--lh-accent) 55%, var(--lh-border));
  box-shadow: 0 0 18px color-mix(in srgb, var(--lh-accent) 28%, transparent); }
.lh-app .lh-composer .lh-composer-input { display: block; box-sizing: border-box; width: 100%; min-height: 0; max-height: none; margin: 0;
  padding: 12px 16px 4px; border: 0; border-radius: 16px 16px 0 0; background: transparent; color: var(--lh-text);
  font: inherit; font-size: 15px; line-height: 1.5; resize: none; overflow-y: hidden; outline: none; }
.lh-app .lh-composer .lh-composer-input::placeholder { color: var(--lh-muted); }
.lh-app .lh-composer .lh-composer-input:focus-visible { outline: none; }
.lh-app .lh-composer-box:has(.lh-composer-input:focus-visible) { outline: 2px solid var(--lh-focus); outline-offset: 2px; }
.lh-app .lh-composer .lh-composer-input[readonly] { color: var(--lh-muted); }
.lh-app .lh-composer-bar { display: flex; flex-wrap: nowrap; align-items: center; gap: 6px; padding: 6px 8px 8px 10px; }
.lh-app .lh-composer-tools { flex: 1 1 auto; min-width: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 6px; }
.lh-app .lh-composer-slot { flex: 0 0 auto; display: inline-flex; flex-wrap: nowrap; align-items: center; gap: 6px; }
.lh-app .lh-composer-slot:empty { display: none; }
.lh-app .lh-composer-gap { display: none; }
.lh-app .lh-send, .lh-app .lh-stop { flex: 0 0 auto; margin-inline-start: auto; align-self: flex-end;
  display: inline-flex; align-items: center; gap: 6px; min-height: 34px; padding: 0 14px 0 10px;
  border: 1px solid var(--lh-accent); border-radius: var(--lh-r-pill); background: var(--lh-accent); color: var(--lh-on-accent); font-weight: 600; font-size: 13px; white-space: nowrap; }
.lh-app .lh-send .lh-icon, .lh-app .lh-stop .lh-icon { width: 16px; height: 16px; }
.lh-app .lh-send:hover:not(:disabled) { background: color-mix(in srgb, var(--lh-accent) 88%, var(--lh-text)); }
.lh-app .lh-send:disabled { background: var(--lh-bg); border-color: var(--lh-border); color: var(--lh-muted); }
.lh-app .lh-stop { background: var(--lh-card); color: var(--lh-text); border-color: var(--lh-border); }
.lh-app .lh-stop:hover:not(:disabled) { border-color: var(--lh-danger); color: var(--lh-danger); }
.lh-app .lh-stop .lh-icon { color: var(--lh-danger); }
.lh-app .lh-stop:disabled { color: var(--lh-muted); }
.lh-app .lh-composer-status { min-height: 1.4em; margin: 0 4px; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-composer-status[data-tone="warning"] { color: var(--lh-warning); }
.lh-app .lh-model-menu { position: relative; display: inline-flex; }
.lh-app .lh-model-btn { display: inline-flex; align-items: center; gap: 6px; max-width: 18rem; min-height: 30px; padding: 0 8px 0 10px;
  border: 1px solid transparent; border-radius: var(--lh-r-pill); background: transparent; color: var(--lh-muted); font-size: 12.5px; }
.lh-app .lh-model-btn:hover:not(:disabled), .lh-app .lh-model-menu[data-open] .lh-model-btn { border-color: var(--lh-border); background: var(--lh-hover); color: var(--lh-text); }
.lh-app .lh-model-btn:disabled { opacity: .6; }
.lh-app .lh-model-btn .lh-model-k { font-weight: 600; }
.lh-app .lh-model-btn .lh-model-icon { display: inline-flex; align-items: center; color: var(--lh-accent); }
.lh-app .lh-model-btn[data-value="default"] .lh-model-icon { color: var(--lh-muted); }
.lh-app .lh-model-btn .lh-model-text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--lh-text); }
.lh-app .lh-model-btn .lh-icon { width: 14px; height: 14px; flex: none; }
.lh-app .lh-model-opt-icon { width: 15px; height: 15px; flex: none; color: var(--lh-muted); }
.lh-app .lh-model-opt[aria-selected="true"] .lh-model-opt-icon { color: var(--lh-accent); }
.lh-app .lh-model-pop { position: absolute; left: 0; bottom: calc(100% + 6px); z-index: 20; min-width: 15rem; max-width: 22rem; padding: 6px;
  display: flex; flex-direction: column;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); box-shadow: var(--lh-shadow), 0 8px 24px #0000001f; }
.lh-app .lh-model-pop[hidden] { display: none; }
.lh-app .lh-model-list { display: grid; gap: 2px; min-height: 0; max-height: 16rem; overflow-y: auto; overscroll-behavior: contain; outline: none; }
.lh-app .lh-model-list:focus-visible:not([aria-activedescendant]) { outline: 2px solid var(--lh-focus); outline-offset: 2px; border-radius: var(--lh-r); }
.lh-app .lh-model-list[aria-activedescendant]:focus-visible { outline: none; }
.lh-app .lh-model-opt { display: flex; align-items: center; gap: 8px; padding: 7px 10px 7px 28px; border-radius: var(--lh-r); font-size: 13px; cursor: pointer; position: relative; }
.lh-app .lh-model-opt[aria-disabled="true"] { cursor: default; color: var(--lh-muted); }
.lh-app .lh-model-opt:hover, .lh-app .lh-model-opt.active { background: var(--lh-soft); }
.lh-app .lh-model-opt.active { box-shadow: inset 0 0 0 2px var(--lh-focus); }
.lh-app .lh-model-opt[aria-selected="true"] { font-weight: 650; color: var(--lh-accent); }
.lh-app .lh-model-opt[aria-selected="true"]::before { content: ""; position: absolute; left: 10px; top: 50%; width: 8px; height: 4px; margin-top: -4px;
  border: solid currentColor; border-width: 0 0 2px 2px; transform: rotate(-45deg); }
.lh-app .lh-model-status { flex: none; margin: 6px 4px 2px; padding-top: 6px; border-top: 1px solid color-mix(in srgb, var(--lh-border) 65%, transparent); font-size: 12px; color: var(--lh-muted); line-height: 1.4; }
.lh-app .lh-model-status[hidden] { display: none; }
.lh-app .lh-model-disclosure { margin: 6px 4px 2px; padding: 7px 4px 3px; border-top: 1px solid var(--lh-border); font-size: 12px; line-height: 1.4; }
.lh-app .lh-model-disclosure summary { min-height: 44px; padding-block: 12px; box-sizing: border-box; cursor: pointer; font-weight: 600; }
.lh-app .lh-model-disclosure p { margin: 4px 0; color: var(--lh-muted); }
.lh-app .lh-model-disclosure ul { margin: 6px 0; padding-inline-start: 19px; }
/* The tutor mode & thinking effort pickers (same control): active choice reads as on (R17 K9). */
.lh-app .lh-model-btn[data-part="mode"]:not([data-value="default"]):not([data-value=""]):not(:disabled),
.lh-app .lh-model-btn[data-part="effort"]:not([data-value="__model_default__"]):not([data-value=""]):not(:disabled) { border-color: color-mix(in srgb, var(--lh-accent) 45%, var(--lh-border)); background: var(--lh-soft); }
.lh-app .lh-model-btn[data-part="mode"]:not([data-value="default"]):not([data-value=""]):not(:disabled) .lh-model-text,
.lh-app .lh-model-btn[data-part="effort"]:not([data-value="__model_default__"]):not([data-value=""]):not(:disabled) .lh-model-text { color: var(--lh-accent); font-weight: 650; }
.lh-app .lh-pop { position: absolute; right: 0; top: calc(100% + 6px); z-index: 20; min-width: min(16rem, calc(100vw - 16px)); max-width: min(24rem, calc(100vw - 16px)); padding: 12px 14px;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); box-shadow: var(--lh-shadow), 0 8px 24px #0000001f; }
.lh-app .lh-pop[data-placement="above"] { top: auto; bottom: calc(100% + 6px); }
.lh-app .lh-pop[hidden] { display: none; }
.lh-app .lh-pop h3 { margin: 0 0 8px; font-size: 14px; }
.lh-app .lh-pop-anchor { position: relative; display: inline-flex; }
.lh-app .lh-chat-card { list-style: none; max-width: 92%; }
@media (pointer: coarse) {
  .lh-app .lh-composer .lh-composer-input { font-size: 16px; }
  .lh-app .lh-model-btn, .lh-app .lh-send, .lh-app .lh-stop { min-height: 44px; }
}
.lh-app .lh-composer-math-preview:not([hidden]){display:flex;gap:.8rem;align-items:center;max-width:100%;max-height:4.5rem;overflow:auto;padding:.3rem .75rem;border-inline-start:2px solid var(--lh-accent,#00775c);margin:.1rem .7rem .35rem}
.lh-app .lh-learner-formula{max-width:100%;overflow-x:auto}.lh-app .lh-learner-formula math{font-size:1.05em}
@media (prefers-reduced-motion: reduce) { .lh-app .lh-composer-box { transition: none; } }
@media (forced-colors: active) { .lh-app .lh-composer-box, .lh-app .lh-model-pop, .lh-app .lh-pop { border: 1px solid CanvasText; }
  .lh-app .lh-model-opt.active { outline: 2px solid Highlight; } }
`;

const STYLED = new WeakSet();
export function ensureComposerStyles(doc) {
  if (!doc || STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(COMPOSER_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhComposer: 'learning-hub'}, text: COMPOSER_CSS}));
  }
}
