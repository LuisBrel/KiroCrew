/** Compare the two subtraction folds over the learner's bounded integer literals. */
import {button, h} from '../dom.mjs';

// Keep the signed input grammar in sync with backend/tutor_fold.py.
const integer = String.raw`[+−-]?[0-9]{1,2}`;
const list = new RegExp(String.raw`\[[ \t]*${integer}(?:[ \t]*,[ \t]*${integer}){0,7}[ \t]*,?[ \t]*\]`);
const seed = new RegExp(String.raw`\b(?:start(?:ing)?(?: value| accumulator)?|initial(?: value| accumulator)?)\b`
  + String.raw`(?:[ \t]+(?:at|with|of|is|from))?[ \t]*(?:[:=][ \t]*)?\x60?(${integer})\x60?`
  + String.raw`(?=[ \t]*(?:[.!?;,](?![0-9])|(?:and|then)\b|$))`, 'gi');
const read = text => Number(text.replace('−', '-'));
const bounded = value => Number.isInteger(value) && Math.abs(value) <= 99;
const display = value => String(value).replace('-', '−');
const operand = value => value < 0 ? `(${display(value)})` : display(value);

export function normalizeFold(raw, text) {
  const {start, values} = raw || {};
  if (!bounded(start) || !Array.isArray(values) || !values.length || values.length > 8
      || values.some(value => !bounded(value)) || typeof text !== 'string' || text.length > 1600
      || /```|~~~/.test(text) || text.split('[').length !== 2 || text.split(']').length !== 2) return null;
  const literals = text.match(list)?.[0].match(new RegExp(integer, 'g')).map(read);
  const seeds = Array.from(text.matchAll(seed), match => read(match[1]));
  if (seeds.length !== 1 || seeds[0] !== start || literals?.length !== values.length
      || !literals.every((value, i) => value === values[i])) return null;
  return {start, values: literals};
}

function foldPanel(label, convention, items) {
  const trace = h('ol', {attrs: {'aria-label': `${label} operations`}});
  const total = h('p', {class: 'lh-fold-total', attrs: {role: 'status', 'aria-atomic': 'true'}});
  const reveal = button(`Reveal ${label.toLowerCase()} total`, {onClick() {
    const {expression, result} = items.at(-1);
    trace.lastElementChild.firstElementChild.textContent = `${expression} = ${display(result)}`;
    total.textContent = `Total: ${display(result)}.`;
  }});
  reveal.disabled = true;
  const panel = h('section', {class: 'lh-stack lh-fold-side', attrs: {'aria-label': label}},
    h('strong', {text: label}), h('p', {class: 'lh-small', text: convention}), trace, reveal, total);
  return {panel, trace, reveal, total, items};
}

export function appendFold(root, {values, start}) {
  let left = start;
  const leftSteps = values.map(value => {
    const expression = `${operand(left)} − ${operand(value)}`;
    left -= value;
    return {expression, result: left};
  });
  let right = start;
  const rightSteps = [...values].reverse().map(value => {
    const expression = `${operand(value)} − ${operand(right)}`;
    right = value - right;
    return {expression, result: right};
  });
  const folds = [foldPanel('Left fold', 'Move left to right. Subtract the item from the accumulator.', leftSteps),
    foldPanel('Right fold', 'Move right to left. Subtract the accumulator from the item.', rightSteps)];
  const status = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-atomic': 'true'}});
  let index = 0;
  const step = button('Step', {primary: true, onClick() {
    if (index >= values.length) return;
    const isLast = index === values.length - 1;
    for (const fold of folds) {
      const {expression, result} = fold.items[index];
      fold.trace.append(h('li', null, h('code', {text: `${expression} = ${isLast ? '?' : display(result)}`})));
    }
    index += 1;
    update();
  }});
  const reset = button('Reset', {onClick() {
    index = 0;
    for (const fold of folds) {
      fold.trace.replaceChildren();
      fold.total.textContent = '';
    }
    update();
  }});

  function update() {
    const finished = index === values.length;
    step.setAttribute('aria-disabled', String(finished));
    for (const fold of folds) fold.reveal.disabled = !finished;
    status.textContent = finished ? 'Predict both totals, then reveal each one when you are ready.'
      : `Steps shown: ${index} of ${values.length}.`;
  }
  const title = 'Subtraction fold stepper';
  root.appendChild(h('section', {class: 'lh-card lh-stack lh-tutor-fold', dataset: {part: 'subtraction-fold'},
    attrs: {'aria-label': title}}, h('strong', {text: title}),
    h('p', null, 'List ', h('code', {text: `[${values.map(display).join(', ')}]`}), ' · Starting value ',
      h('code', {text: display(start)})), h('div', {class: 'lh-row lh-fold-controls'}, step, reset), status,
    h('div', {class: 'lh-fold-comparison'}, ...folds.map(fold => fold.panel))));
  update();
}
