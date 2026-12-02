/** Stage a bounded Python closure example without interpreting Python source. */
import {button, h} from '../dom.mjs';
import {isReservedPythonName, pythonIdentifier as name, pythonLiteral as item} from './tutor-iterator.mjs';

const items = String.raw`\s*${item}(?:\s*,\s*${item}){0,7}\s*,?\s*`;
const head = String.raw`def (?<fn>${name})\([ \t]*\):`;
const init = String.raw`(?<output>${name})[ \t]*=[ \t]*\[[ \t]*\]`;
const loop = String.raw`for (?<variable>${name}) in[ \t]+(?<sequence>\(${items}\)|\[${items}\]):`;
const lambda = String.raw`lambda(?<capture>[ \t]+\k<variable>[ \t]*=[ \t]*\k<variable>)?[ \t]*:[ \t]*\k<variable>`;
const push = String.raw`\k<output>\.append\([ \t]*${lambda}[ \t]*\)`;
const finish = String.raw`return \k<output>`;
const prose = new RegExp(String.raw`^${head} followed by indented ${init};[ \t]*${loop}[ \t]*${push};[ \t]*${finish}$`, 'u');
const code = new RegExp(String.raw`^${head}\r?\n(?<indent> {2,8})${init}\r?\n\k<indent>${loop}\r?\n\k<indent>\k<indent>${push}\r?\n\k<indent>${finish}$`, 'u');
const request = /^(?:stepper|step[- ]through|interactive)$/i;
const replacement = new RegExp(String.raw`^(?:change|replace)\s+(?:(?:just|only)\s+)?(?:the\s+)?lambda\s+(?:to|with)\s+\x60?` +
  String.raw`(lambda(?:[ \t]+${name}[ \t]*=[ \t]*${name})?[ \t]*:[ \t]*${name})$`, 'i');

export function normalizeClosure(raw, learnerText, previousText) {
  if (typeof raw?.binding !== 'string' || Array.from(raw.binding).length > 650 || typeof raw.request !== 'string'
      || !request.test(raw.request)) return null;
  const revising = raw.replacement !== undefined;
  const example = revising ? previousText : learnerText;
  if (typeof example !== 'string' || !example.includes(raw.request) || example.split(raw.binding).length !== 2) return null;
  const parsed = raw.binding.match(code) || raw.binding.match(prose);
  if (!parsed) return null;
  const {fn, output, variable, sequence, capture} = parsed.groups;
  const names = [fn, output, variable];
  if (new Set(names).size !== 3 || names.some(isReservedPythonName)) return null;
  const values = sequence.match(new RegExp(item, 'gu')) || [];
  if (sequence.startsWith('(') && !new RegExp(String.raw`^\(\s*${item}\s*,`, 'u').test(sequence)) return null;
  let capturesDefault = !!capture;
  if (revising) {
    if (typeof raw.replacement !== 'string' || !learnerText.includes(raw.replacement)) return null;
    const revised = raw.replacement.match(replacement)?.[1]?.replace(/\s+/gu, '');
    const expected = capture ? `lambda:${variable}` : `lambda${variable}=${variable}:${variable}`;
    if (revised !== expected) return null;
    capturesDefault = !capturesDefault;
  }
  return {binding: raw.binding + (raw.replacement || ''), fn, output, variable, sequence, values, capturesDefault};
}

export function appendClosure(root, {fn, output, variable, sequence, values, capturesDefault}) {
  const signature = capturesDefault ? `lambda ${variable}=${variable}: ${variable}` : `lambda: ${variable}`;
  const append = `        ${output}.append(${signature})`;
  const displayAppend = append.length > 40 ? `        ${output}.append(\n            ${signature}\n        )` : append;
  const source = [`def ${fn}():`, `    ${output} = []`, `    for ${variable} in ${sequence}:`,
    displayAppend, `    return ${output}`].join('\n');
  const progress = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-atomic': 'true'}});
  const results = h('p', {class: 'lh-closure-results', attrs: {role: 'status', 'aria-atomic': 'true'}});
  let created = 0;
  const step = button('Step', {onClick: advance});
  const call = button('Call all', {onClick: reveal});
  const reset = button('Reset', {onClick: clear});

  function update() {
    const binding = created ? `${variable} = ${values[created - 1]}. ` : `${variable} is unbound. `;
    progress.textContent = `${binding}Functions created: ${created} of ${values.length}.`;
    step.setAttribute('aria-disabled', String(created === values.length));
    call.disabled = created < values.length;
  }
  function advance() {
    if (created < values.length) created += 1;
    update();
  }
  function reveal() {
    if (created !== values.length) return;
    const returns = capturesDefault ? values : values.map(() => values.at(-1));
    results.replaceChildren('Returned values ', h('code', {text: `[${returns.join(', ')}]`}));
  }
  function clear() {
    created = 0;
    results.replaceChildren();
    update();
  }
  const label = 'Closure stepper';
  root.appendChild(h('section', {class: 'lh-card lh-stack lh-tutor-closure', dataset: {part: 'python-closure'}, attrs: {'aria-label': label}},
    h('strong', {text: label}), h('pre', null, h('code', {text: source})),
    h('div', {class: 'lh-row lh-closure-buttons'}, step, call, reset), progress, results));
  update();
}
