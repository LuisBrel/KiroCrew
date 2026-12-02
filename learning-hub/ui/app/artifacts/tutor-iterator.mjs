/** Shared Python list-iterator behavior from the current authenticated Tutor turn. */
import {button, h} from '../dom.mjs';

// Keep this literal-only grammar in sync with backend/tutor_iterator.py.
const name = '[A-Za-z_][A-Za-z0-9_]{0,23}';
const item = String.raw`(?:'[^'\\\x00-\x1f\x7f]{0,48}'|"[^"\\\x00-\x1f\x7f]{0,48}"|-?(?:0|[1-9][0-9]{0,5})|True|False|None)`;
const items = String.raw`\[\s*((?:${item}(?:\s*,\s*${item}){0,11}\s*,?\s*)?)\]`;
const sep = '[ \\t]*`?[ \\t]*(?:;[ \\t\\r\\n]*|\\r?\\n[ \\t]*)`?[ \\t]*';
const binding = new RegExp(String.raw`^(${name})[ \t]*=[ \t]*${items}${sep}(${name})[ \t]*=[ \t]*iter\([ \t]*\1[ \t]*\)${sep}(${name})[ \t]*=[ \t]*\3$`, 'u');
const keyword = new Set(('False None True and as assert async await break class continue def del elif else except '
  + 'finally for from global if import in is lambda nonlocal not or pass raise return try while with yield').split(' '));
const request = /^(?:stepper|step[- ]through|interactive|buttons?|controls?)$/i;

export {name as pythonIdentifier, item as pythonLiteral};
export const isReservedPythonName = value => value === '__debug__' || keyword.has(value);

export function normalizeIterator(raw, learnerText) {
  if (typeof raw?.binding !== 'string' || Array.from(raw.binding).length > 1000 || typeof raw.request !== 'string'
      || !request.test(raw.request) || typeof learnerText !== 'string' || !learnerText.includes(raw.request)) return null;
  const match = raw.binding.match(binding);
  if (!match) return null;
  const [, sequence, source, first, second] = match;
  const names = [sequence, first, second];
  if (new Set(names).size !== 3 || names.some(value => value === 'iter' || value === 'next' || isReservedPythonName(value))) return null;

  const span = learnerText.indexOf(raw.binding);
  if (span < 0 || learnerText.indexOf(raw.binding, span + 1) >= 0) return null;
  const before = learnerText.slice(0, span), after = learnerText.slice(span + raw.binding.length);
  const assigned = [...names, 'iter', 'next'].join('|');
  const reassignment = new RegExp(String.raw`\b(?:${assigned})[ \t]*=(?!=)`);
  if (/[\p{L}\p{N}_.]$/u.test(before) || !/^[ \t]*(?:\x60|[.!?](?=\s|$)|\r?\n|$)/.test(after)
      || reassignment.test(before) || reassignment.test(after)) return null;
  return {binding: raw.binding, sequence, values: source.match(new RegExp(item, 'gu')) || [], first, second};
}

export function appendIterator(root, {sequence, values, first, second}) {
  let cursor = 0;
  let count = 0;
  const trace = h('ol', {attrs: {'aria-label': 'Shared iterator trace'}});
  const state = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-atomic': 'true'}, text: `Shared cursor: 0 of ${values.length}.`});

  function next(alias) {
    const result = cursor < values.length ? values[cursor++] : 'StopIteration';
    const entry = `next(${alias}) → ${result}`;
    if (trace.childElementCount === 20) trace.firstElementChild.remove();
    trace.append(h('li', {value: ++count}, h('code', {text: entry})));
    state.textContent = `${entry}. Shared cursor: ${cursor} of ${values.length}.`;
  }
  function reset() {
    cursor = 0;
    count = 0;
    trace.replaceChildren();
    state.textContent = `Reset. Shared cursor: 0 of ${values.length}.`;
  }

  const label = 'Shared iterator';
  root.appendChild(h('section', {class: 'lh-card lh-stack lh-tutor-iterator', dataset: {part: 'python-iterator'}, attrs: {'aria-label': label}},
    h('strong', {text: label}),
    h('p', null, h('code', {text: first}), ' and ', h('code', {text: second}), ' point to one iterator over ',
      h('code', {text: sequence}), '.'),
    h('div', {class: 'lh-row lh-iterator-buttons'}, button(`Next ${first}`, {onClick: () => next(first)}),
      button(`Next ${second}`, {onClick: () => next(second)}), button('Reset', {onClick: reset})), state, trace));
}
