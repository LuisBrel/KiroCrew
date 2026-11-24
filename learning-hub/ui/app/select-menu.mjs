/** Accessible custom select used anywhere a native OS picker would break the
 * Learning Hub visual language. The real <select> stays in the DOM as a hidden
 * compatibility/state element; learners interact with the grouped listbox.
 */
import {h, uid} from './dom.mjs';

const STYLES = `
.lh-app .lh-select-control { position: relative; min-width: 0; }
.lh-app .lh-select-native { position: absolute !important; width: 1px !important; height: 1px !important; margin: -1px !important;
  padding: 0 !important; overflow: hidden !important; clip: rect(0 0 0 0) !important; white-space: nowrap !important;
  border: 0 !important; opacity: 0 !important; pointer-events: none !important; }
.lh-app .lh-select-trigger { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 46px; padding: 9px 12px;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); color: var(--lh-text);
  box-shadow: var(--lh-shadow-btn); text-align: left; }
.lh-app .lh-select-trigger:hover:not(:disabled), .lh-app .lh-select-control[data-open="true"] .lh-select-trigger {
  border-color: color-mix(in srgb, var(--lh-accent) 48%, var(--lh-border)); box-shadow: var(--lh-shadow-btn), 0 0 0 3px var(--lh-soft); }
.lh-app .lh-select-control[data-invalid="true"] .lh-select-trigger {
  border-color: color-mix(in srgb, var(--lh-danger) 62%, var(--lh-border));
  box-shadow: var(--lh-shadow-btn), 0 0 0 3px color-mix(in srgb, var(--lh-danger) 9%, transparent); }
.lh-app .lh-select-control[data-invalid="false"] .lh-select-trigger {
  border-color: color-mix(in srgb, var(--lh-success) 38%, var(--lh-border)); }
.lh-app .lh-select-trigger:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: 2px; }
.lh-app .lh-select-trigger:disabled { cursor: not-allowed; opacity: .58; }
.lh-app .lh-select-value { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lh-app .lh-select-chevron { flex: none; width: 8px; height: 8px; border-right: 1.5px solid currentColor;
  border-bottom: 1.5px solid currentColor; transform: rotate(45deg) translateY(-2px); transition: transform .16s ease; }
.lh-app .lh-select-control[data-open="true"] .lh-select-chevron { transform: rotate(225deg) translate(-2px, -1px); }
.lh-app .lh-select-pop { position: absolute; z-index: 36; top: calc(100% + 6px); left: 0; min-width: 100%;
  width: min(32rem, max(100%, 19rem)); max-width: calc(100vw - 28px); max-height: min(62vh, 390px); padding: 6px;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card);
  box-shadow: var(--lh-shadow), 0 16px 40px #00000024; overflow: hidden; }
.lh-app .lh-select-pop[data-placement="above"] { top: auto; bottom: calc(100% + 6px); }
.lh-app .lh-select-pop[hidden] { display: none; }
.lh-app .lh-select-list { max-height: min(58vh, 360px); overflow-y: auto; overscroll-behavior: contain; outline: none; }
.lh-app .lh-select-list:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: -2px; border-radius: var(--lh-r); }
.lh-app .lh-select-group { display: grid; gap: 2px; padding: 6px 4px; border-radius: var(--lh-r); }
.lh-app .lh-select-group:nth-child(even) { background: color-mix(in srgb, var(--lh-soft) 55%, transparent); }
.lh-app .lh-select-group + .lh-select-group { border-top: 1px solid var(--lh-border); margin-top: 4px; padding-top: 8px; }
.lh-app .lh-select-group-title { padding: 4px 10px 5px; color: var(--lh-muted); font-size: 10px; font-weight: 750;
  letter-spacing: .09em; text-transform: uppercase; }
.lh-app .lh-select-option { position: relative; display: flex; align-items: center; gap: 9px; width: 100%; min-height: 40px;
  padding: 8px 10px 8px 30px; border: 0; border-radius: var(--lh-r); background: transparent; color: var(--lh-text);
  font: 13px/1.4 var(--lh-sans); text-align: left; cursor: pointer; }
.lh-app .lh-select-option[data-depth="1"] { padding-left: 42px; color: var(--lh-muted); }
.lh-app .lh-select-option:hover, .lh-app .lh-select-option.active { background: var(--lh-soft); color: var(--lh-text); }
.lh-app .lh-select-option.active { box-shadow: inset 0 0 0 2px var(--lh-focus); }
.lh-app .lh-select-option[aria-selected="true"] { color: var(--lh-accent); font-weight: 650; }
.lh-app .lh-select-option[aria-selected="true"]::before { content: ""; position: absolute; left: 11px; top: 50%; width: 9px; height: 5px;
  margin-top: -5px; border: solid currentColor; border-width: 0 0 2px 2px; transform: rotate(-45deg); }
.lh-app .lh-select-empty { margin: 0; padding: 10px; color: var(--lh-muted); font-size: 12px; }
.lh-app .lh-select-compact .lh-select-trigger { min-height: 42px; border-radius: var(--lh-r); box-shadow: none; }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-select-chevron { transition: none; } }
`;

let styled = false;
function ensureStyles(doc) {
  if (styled) return;
  styled = true;
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(STYLES);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhSelect: 'learning-hub'}, text: STYLES}));
  }
}

function nativeLabel(select) {
  const label = select.labels && select.labels.length ? select.labels[0] : null;
  return (label?.textContent || select.getAttribute('aria-label') || 'Choose an option').replace(/\s+/g, ' ').trim();
}

/** createCustomSelect(select, {label, part, compact, placeholder}) -> {el, select, trigger, refresh}. */
export function createCustomSelect(select, {label = '', part = '', compact = false, placeholder = 'Choose an option', renderLabel = null} = {}) {
  const doc = select.ownerDocument;
  ensureStyles(doc);
  select.classList.add('lh-select-native');
  select.tabIndex = -1;
  select.setAttribute('aria-hidden', 'true');
  const listId = uid('lh-select-list'), valueId = uid('lh-select-value');
  const text = h('span', {id: valueId, class: 'lh-select-value', text: placeholder});
  const accessibleLabel = h('span', {id: uid('lh-select-label'), class: 'lh-vh', text: label || nativeLabel(select)});
  const trigger = h('button', {type: 'button', class: 'lh-select-trigger', dataset: {part: part || select.dataset.part || 'select'},
    attrs: {'aria-haspopup': 'listbox', 'aria-expanded': 'false', 'aria-controls': listId,
      'aria-labelledby': `${accessibleLabel.id} ${valueId}`}},
  text, h('span', {class: 'lh-select-chevron', attrs: {'aria-hidden': 'true'}}));
  const list = h('div', {id: listId, class: 'lh-select-list', attrs: {role: 'listbox', tabindex: '-1'}});
  const pop = h('div', {class: 'lh-select-pop', hidden: true}, list);
  const wrapper = h('div', {class: `lh-select-control${compact ? ' lh-select-compact' : ''}`},
    select, accessibleLabel, trigger, pop);
  let options = [], groups = [], active = -1, open = false, typeahead = '', typeTimer = 0;

  function read() {
    groups = [];
    for (const child of Array.from(select.children)) {
      if (child.tagName === 'OPTGROUP') {
        const rows = Array.from(child.children).filter(row => row.tagName === 'OPTION' && !row.disabled);
        groups.push({label: child.label || 'Options', items: rows.map((row, i) => ({
          value: row.value, label: row.textContent.trim(), depth: Number(row.dataset.depth) || 0,
        }))});
      } else if (child.tagName === 'OPTION' && !child.disabled) {
        const value = child.value;
        const last = groups[groups.length - 1];
        const item = {value, label: child.textContent.trim(), depth: Number(child.dataset.depth) || 0};
        if (last && !last.label) last.items.push(item); else groups.push({label: '', items: [item]});
      }
    }
    options = groups.flatMap(group => group.items);
    draw();
  }

  function draw() {
    const nodes = [];
    let index = 0;
    for (const group of groups) {
      if (!group.items.length) continue;
      const rows = group.items.map(item => {
        const id = `${listId}-${index++}`;
        const node = h('button', {id, type: 'button', class: 'lh-select-option', text: item.label,
          attrs: {role: 'option', 'aria-selected': String(item.value === select.value)},
          dataset: {value: item.value, depth: String(item.depth)}});
        renderLabel?.(node, item.label);
        return node;
      });
      nodes.push(h('div', {class: 'lh-select-group', attrs: {role: 'group', 'aria-label': group.label || label || 'Options'}},
        group.label ? h('div', {class: 'lh-select-group-title', attrs: {'aria-hidden': 'true'}, text: group.label}) : null,
        rows));
    }
    list.replaceChildren(...(nodes.length ? nodes : [h('p', {class: 'lh-select-empty', text: 'No options available.'})]));
    const selected = Array.from(select.options).find(option => option.selected) || select.options[0];
    text.textContent = selected ? selected.textContent.trim() : placeholder;
    if (selected) renderLabel?.(text, text.textContent);
    wrapper.dataset.value = select.value;
    trigger.disabled = !!select.disabled;
    accessibleLabel.textContent = label || nativeLabel(select);
    if (open) mark(Math.max(0, options.findIndex(item => item.value === select.value)));
  }

  function visibleOptions() { return Array.from(list.querySelectorAll('[role="option"]')); }
  function mark(index) {
    const all = visibleOptions();
    if (!all.length) { active = -1; list.removeAttribute('aria-activedescendant'); return; }
    active = Math.max(0, Math.min(all.length - 1, index));
    all.forEach((row, i) => row.classList.toggle('active', i === active));
    list.setAttribute('aria-activedescendant', all[active].id);
    all[active].scrollIntoView({block: 'nearest'});
  }
  function place() {
    const box = trigger.getBoundingClientRect();
    const below = doc.documentElement.clientHeight - box.bottom;
    pop.dataset.placement = below < Math.min(260, box.top) ? 'above' : 'below';
    pop.style.right = box.left > doc.documentElement.clientWidth / 2 ? '0' : 'auto';
    pop.style.left = box.left > doc.documentElement.clientWidth / 2 ? 'auto' : '0';
  }
  function show() {
    if (open || select.disabled) return;
    open = true; pop.hidden = false; wrapper.dataset.open = 'true';
    trigger.setAttribute('aria-expanded', 'true');
    place();
    list.focus({preventScroll: true});
    mark(Math.max(0, options.findIndex(item => item.value === select.value)));
    doc.addEventListener('pointerdown', outside, true);
    doc.defaultView?.addEventListener('resize', place);
  }
  function close(refocus = true) {
    if (!open) return;
    open = false; pop.hidden = true; delete wrapper.dataset.open;
    trigger.setAttribute('aria-expanded', 'false');
    doc.removeEventListener('pointerdown', outside, true);
    doc.defaultView?.removeEventListener('resize', place);
    if (refocus) trigger.focus({preventScroll: true});
  }
  function choose(value) {
    close(true);
    if (select.value !== value) {
      select.value = value;
      select.dispatchEvent(new Event('change', {bubbles: true}));
    }
    draw();
  }
  function outside(event) { if (open && !wrapper.contains(event.target)) close(false); }
  function typeaheadKey(key) {
    const docWin = doc.defaultView;
    typeahead += key.toLocaleLowerCase();
    docWin?.clearTimeout(typeTimer);
    typeTimer = docWin?.setTimeout(() => { typeahead = ''; }, 650) || 0;
    const hit = options.findIndex(item => item.label.toLocaleLowerCase().startsWith(typeahead));
    if (hit >= 0) mark(hit);
  }

  trigger.addEventListener('click', () => (open ? close(true) : show()));
  trigger.addEventListener('keydown', event => {
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(event.key)) {
      event.preventDefault(); show();
    }
  });
  list.addEventListener('keydown', event => {
    if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); close(true); }
    else if (event.key === 'Tab') close(true);
    else if (event.key === 'ArrowDown') { event.preventDefault(); mark(active + 1); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); mark(active - 1); }
    else if (event.key === 'Home') { event.preventDefault(); mark(0); }
    else if (event.key === 'End') { event.preventDefault(); mark(options.length - 1); }
    else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      const item = options[active];
      if (item) choose(item.value);
    } else if (event.key.length === 1 && !event.metaKey && !event.ctrlKey && !event.altKey) typeaheadKey(event.key);
  });
  list.addEventListener('click', event => {
    const row = event.target.closest('[role="option"]');
    if (row && list.contains(row)) choose(row.dataset.value);
  });
  select.addEventListener('change', draw);
  read();
  return {
    el: wrapper, select, trigger, refresh: read,
    focus: () => trigger.focus({preventScroll: true}),
    value: () => select.value,
    setValue(value) { select.value = value; draw(); },
    destroy() {
      doc.removeEventListener('pointerdown', outside, true);
      doc.defaultView?.removeEventListener('resize', place);
    },
  };
}
