/** DOM helpers. Every value reaches the page through textContent or setAttribute,
 * never innerHTML, so learner and course text cannot become markup. */
import {icon} from './icons.mjs';

let counter = 0;
/** A document-unique id with a readable prefix (ids never reach the learner's eyes). */
export function uid(prefix = 'lh') { counter += 1; return `${prefix}-${counter}`; }

/** h('button', {class: 'lh-btn', onClick, attrs: {...}, dataset: {...}}, 'Label', child, [more]) */
export function h(tag, props = null, ...children) {
  const el = document.createElement(tag);
  if (props) {
    for (const [key, value] of Object.entries(props)) {
      if (value === undefined || value === null || value === false) continue;
      if (key === 'class') el.className = value;
      else if (key === 'text') el.textContent = String(value);
      else if (key === 'dataset') Object.assign(el.dataset, value);
      else if (key === 'attrs') for (const [a, v] of Object.entries(value)) { if (v !== undefined && v !== null && v !== false) el.setAttribute(a, v === true ? '' : String(v)); }
      else if (key === 'style') {
        if (typeof value === 'string') el.setAttribute('style', value);
        else for (const [p, v] of Object.entries(value)) el.style.setProperty(p, String(v));
      }
      else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2).toLowerCase(), value);
      else if (key in el && typeof value !== 'object') el[key] = value;
      else el.setAttribute(key, value === true ? '' : String(value));
    }
  }
  append(el, children);
  return el;
}

/** Append strings (as text), nodes and nested arrays; skip null/false. */
export function append(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    el.appendChild(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}

export function clear(el) { while (el && el.firstChild) el.removeChild(el.firstChild); return el; }
export function replace(el, ...children) { clear(el); return append(el, children); }

/** A labelled button; an icon-only button always gets aria-label and title. */
export function button(label, {icon: name, primary = false, cls = '', class: classOpt = '', style = null, onClick, title, iconOnly = false, attrs = {}} = {}) {
  const extraCls = `${cls} ${classOpt}`.trim();
  const className = iconOnly ? `lh-icon-btn ${extraCls}`.trim() : `lh-btn${primary ? ' primary' : ''} ${extraCls}`.trim();
  const b = h('button', {type: 'button', class: className, style, onClick, attrs: {title: title || (iconOnly ? label : undefined), 'aria-label': iconOnly ? label : undefined, ...attrs}});
  if (name) b.appendChild(icon(name));
  if (!iconOnly) b.appendChild(h('span', {text: label}));
  return b;
}

/** A progress bar. `label` names it for assistive tech; `decorative` hides it. */
export function bar(percent, {label = '', size = '', decorative = false} = {}) {
  const pct = Math.max(0, Math.min(100, Math.round(Number(percent) || 0)));
  const attrs = decorative ? {'aria-hidden': 'true'} : {role: 'progressbar', 'aria-label': label, 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(pct)};
  return h('span', {class: `lh-bar${size ? ' lh-bar-' + size : ''}`, attrs}, h('span', {style: {width: pct + '%'}}));
}

export const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]):not([type="hidden"]),select:not([disabled]),textarea:not([disabled]),summary,[tabindex]:not([tabindex="-1"])';
export function focusables(scope) {
  return Array.from(scope.querySelectorAll(FOCUSABLE)).filter(el => !el.closest('[hidden]') && !el.closest('[inert]') && el.getClientRects().length > 0);
}

/** One polite live region; repeated messages are re-announced. */
export function createToaster(root, {win = window, duration = 3600} = {}) {
  const region = h('div', {class: 'lh-toast', attrs: {role: 'status', 'aria-live': 'polite'}});
  root.appendChild(region);
  let timer = 0;
  function toast(message) {
    region.textContent = '';
    win.clearTimeout(timer);
    // A fresh text node in a later task makes screen readers announce a repeat.
    win.setTimeout(() => { region.textContent = String(message); region.classList.add('show'); }, 20);
    timer = win.setTimeout(() => region.classList.remove('show'), duration);
  }
  toast.dispose = () => { win.clearTimeout(timer); region.remove(); };
  toast.region = region;
  return toast;
}

/** Native <dialog> helper (fixes the old Modal's U25/U26): focus lands on the first
 * field (never Close), Tab wraps inside, Esc and the backdrop close it, focus returns
 * to the opener, and showModal() makes the rest of the page inert. */
export function createDialogs(root) {
  let current = null;
  function openDialog({title, description = '', body = null, actions = null, initialFocus = '', className = ''} = {}) {
    if (current) current.close(null);
    const doc = root.ownerDocument;
    const opener = doc.activeElement;
    const titleId = uid('lh-dlg-title');
    const descId = description ? uid('lh-dlg-desc') : undefined;
    const dialog = h('dialog', {class: `lh-dialog ${className}`.trim(), attrs: {'aria-labelledby': titleId, 'aria-describedby': descId, 'aria-modal': 'true'}});
    const inner = h('div', {class: 'lh-dlg-body'});
    let settled = false, resolveDone;
    const done = new Promise(resolve => { resolveDone = resolve; });
    const handle = {dialog, done, close};
    inner.appendChild(h('h2', {id: titleId, text: title || 'Dialog', attrs: {tabindex: '-1'}}));
    if (description) inner.appendChild(h('p', {id: descId, class: 'lh-small', text: description}));
    if (body) inner.appendChild(typeof body === 'function' ? body(handle) : body);
    const list = actions || [{label: 'Close', value: null}];
    if (list.length) {
      inner.appendChild(h('div', {class: 'lh-dlg-actions'}, list.map(a => h('button', {
        // `danger` paints a destructive action red, so the one button that loses work cannot be
        // mistaken for the safe one. It composes with `primary` (danger wins, rules further down).
        type: 'button', class: `lh-btn${a.primary ? ' primary' : ''}${a.danger ? ' danger' : ''}`, text: a.label,
        dataset: a.value === null || a.value === undefined ? {close: ''} : {value: String(a.value)},
        onClick: () => close(a.value === undefined ? null : a.value)}))));
    }
    dialog.appendChild(inner);
    dialog.addEventListener('cancel', e => { e.preventDefault(); close(null); });
    dialog.addEventListener('mousedown', e => { if (e.target === dialog) close(null); });
    dialog.addEventListener('keydown', e => {
      if (e.key !== 'Tab') return;
      const items = focusables(dialog);
      if (!items.length) { e.preventDefault(); return; }
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && (doc.activeElement === first || !dialog.contains(doc.activeElement))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    root.appendChild(dialog);
    if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
    const target = (initialFocus && dialog.querySelector(initialFocus))
      || inner.querySelector('input:not([disabled]):not([type="hidden"]),select:not([disabled]),textarea:not([disabled])')
      || focusables(inner).find(el => !el.hasAttribute('data-close') && !el.closest('.lh-dlg-actions'))
      || inner.querySelector('.lh-dlg-actions .primary')
      || inner.querySelector('h2');
    target.focus();
    current = handle;
    function close(value = null) {
      if (settled) return;
      settled = true;
      if (current === handle) current = null;
      if (dialog.open && typeof dialog.close === 'function') dialog.close();
      dialog.remove();
      if (opener && opener.isConnected && typeof opener.focus === 'function') opener.focus({preventScroll: true});
      resolveDone(value);
    }
    return handle;
  }
  openDialog.closeAll = () => { if (current) current.close(null); };
  return openDialog;
}

/** WAI-ARIA tabs with manual activation: arrows/Home/End move focus, Enter/Space or a
 * click selects. Manual, because a view loads its module and data on first open. */
export function createTabs({items, label, idPrefix = 'lh', onSelect}) {
  const list = h('div', {class: 'lh-tabs', attrs: {role: 'tablist', 'aria-label': label}});
  const buttons = new Map();
  let selected = null;
  for (const item of items) {
    const b = h('button', {type: 'button', id: `${idPrefix}-tab-${item.id}`,
      attrs: {role: 'tab', 'aria-selected': 'false', 'aria-controls': `${idPrefix}-panel-${item.id}`, tabindex: '-1'},
      dataset: {view: item.id}, onClick: () => onSelect && onSelect(item.id)});
    if (item.icon) b.appendChild(icon(item.icon));
    b.appendChild(h('span', {text: item.label}));
    buttons.set(item.id, b);
    list.appendChild(b);
  }
  list.addEventListener('keydown', e => {
    const all = Array.from(buttons.values());
    const i = all.indexOf(e.target.closest('[role="tab"]'));
    if (i < 0) return;
    let j = -1;
    if (e.key === 'ArrowRight') j = (i + 1) % all.length;
    else if (e.key === 'ArrowLeft') j = (i - 1 + all.length) % all.length;
    else if (e.key === 'Home') j = 0;
    else if (e.key === 'End') j = all.length - 1;
    if (j >= 0) { e.preventDefault(); all[j].focus(); }
  });
  function select(id, {focus = false} = {}) {
    if (!buttons.has(id)) id = null;
    selected = id;
    for (const [key, b] of buttons) {
      const on = key === id;
      b.setAttribute('aria-selected', String(on));
      b.tabIndex = on ? 0 : -1;
    }
    if (id === null) { const first = buttons.values().next().value; if (first) first.tabIndex = 0; }
    if (focus && id) buttons.get(id).focus();
  }
  return {el: list, select, selected: () => selected, tabId: id => `${idPrefix}-tab-${id}`, panelId: id => `${idPrefix}-panel-${id}`};
}
