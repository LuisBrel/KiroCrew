/** Exact beginner table from the learner's signed reciprocal-sequence request. */
import {h} from '../dom.mjs';

const expression = /^(?:with|for|explain|sequence)\s+\$?([1-9][0-9]?)\s*\/\s*n\$?$/iu;
const inputs = /^n\s*(?:is|=|takes (?:the )?values)\s+([1-9][0-9]{0,2}(?:,\s*[1-9][0-9]{0,2}){0,4}\s*,?\s+and\s+[1-9][0-9]{0,2})$/iu;

export function normalizeSequenceFoundations(raw, text) {
  if (!raw || typeof text !== 'string' || typeof raw.expression !== 'string' || typeof raw.inputs !== 'string'
      || text.split(raw.expression).length !== 2 || text.split(raw.inputs).length !== 2) return null;
  const formula = raw.expression.match(expression);
  const requested = raw.inputs.match(inputs);
  if (!formula || !requested || text.indexOf(raw.expression) >= text.indexOf(raw.inputs)) return null;
  const values = requested[1].match(/\d+/gu).map(Number);
  if (values.some((value, i) => i > 0 && value <= values[i - 1])) return null;
  return {top: Number(formula[1]), values};
}

function fraction(n, d) {
  let a = n, b = d;
  while (b) [a, b] = [b, a % b];
  return d === a ? String(n / a) : `${n / a}/${d / a}`;
}

export function appendSequenceFoundations(root, {top, values}) {
  const title = 'Getting closer to zero';
  const body = values.map(value => h('tr', null,
    h('th', {attrs: {scope: 'row'}, text: String(value)}), h('td', {text: fraction(top, value)})));
  root.appendChild(h('section', {class: 'lh-card lh-stack', dataset: {part: 'sequence-foundations'}, attrs: {'aria-label': title}},
    h('strong', {text: title}),
    h('p', {text: `Start with ${top} and divide by each number in the first column.`}),
    h('table', {class: 'lh-sim-matrix', attrs: {'aria-label': `Values of ${top} divided by n`}},
      h('thead', null, h('tr', null, h('th', {attrs: {scope: 'col'}, text: 'Input n'}),
        h('th', {attrs: {scope: 'col'}, text: 'Result'}))), h('tbody', null, body)),
    h('p', {text: 'The same amount is split into more pieces as the input grows. Each piece gets smaller. ' +
      'Keep increasing the input and the result can get as close to zero as you want. It stays above zero for every positive whole-number input.'})));
}
