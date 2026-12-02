/** Predict a strict cutoff for a scaled reciprocal sequence at exact rational tolerances. */
import {h, button, replace} from '../../dom.mjs';

const SVG = 'http://www.w3.org/2000/svg';
const integerBetween = (value, lower, upper) => Number.isInteger(value) && value >= lower && value <= upper;
const fraction = (numerator, denominator) => denominator === 1 ? String(numerator) : `${numerator}/${denominator}`;

export function validSequencePractice(params) {
  const {preset, epsilon, practice} = params;
  if (!['reciprocal', 'alternating_reciprocal'].includes(preset) || epsilon !== undefined
      || !practice || Object.keys(practice).length !== 3) return false;
  const {scale, count, bands} = practice;
  return integerBetween(scale, 1, 20) && integerBetween(count, 3, 20)
    && Array.isArray(bands) && integerBetween(bands.length, 1, 5)
    && bands.every((band, index) => Array.isArray(band) && band.length === 2
      && integerBetween(band[0], 1, band[1]) && integerBetween(band[1], 1, 100)
      && Math.floor(scale * band[1] / band[0]) < 1000
      && !bands.slice(0, index).some(other => other[0] * band[1] === band[0] * other[1]));
}

export function mountSequencePractice(host, spec) {
  const {preset, practice: {scale, count, bands}} = spec.params;
  const alternating = preset === 'alternating_reciprocal';
  const expression = `${alternating ? '(−1)ⁿ·' : ''}${scale}/n`;
  const select = h('select', {attrs: {'aria-label': 'Tolerance'}},
    ...bands.map(([p, q], value) => h('option', {value, text: fraction(p, q)})));
  const answer = h('input', {type: 'number', min: 1, max: 1000, step: 1,
    attrs: {'aria-label': 'Least starting index N', placeholder: 'Enter N'}});
  const feedback = h('p', {class: 'lh-sim-readout', attrs: {role: 'status'}});
  const svg = document.createElementNS(SVG, 'svg');
  svg.setAttribute('class', 'lh-sim-svg');
  svg.setAttribute('viewBox', '0 0 360 174');
  svg.setAttribute('role', 'img');
  const tableBody = h('tbody');
  const headings = ['Index', 'Term', 'Open band'].map(text => h('th', {text, attrs: {scope: 'col'}}));
  const data = h('details', null, h('summary', {text: 'View exact terms'}),
    h('table', {class: 'lh-sim-matrix'}, h('thead', null, h('tr', null, ...headings)), tableBody));

  function mark(tag, attrs, text) {
    const node = document.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    svg.append(node);
  }

  function draw() {
    const [p, q] = bands[Number(select.value)];
    const tolerance = p / q;
    const y = value => 75 - 57 * value / scale;
    const x = n => 42 + (n - 1) * 295 / (count - 1);
    const ink = 'currentColor';
    svg.replaceChildren();
    tableBody.replaceChildren();
    svg.setAttribute('aria-label', `${expression}, terms 1 to ${count} and open tolerance band at ±${fraction(p, q)}. Diamonds mark equality with the boundary. Exact values are in the table.`);
    mark('rect', {x: 35, y: y(tolerance), width: 310, height: y(-tolerance) - y(tolerance), fill: 'var(--lh-accent,#00775c)', opacity: .16});
    for (const level of [-tolerance, 0, tolerance]) {
      mark('line', {x1: 35, x2: 345, y1: y(level), y2: y(level), stroke: ink, opacity: .55,
        'stroke-dasharray': level ? '3 3' : 'none'});
    }
    mark('text', {x: 9, y: 29, fill: ink, 'font-size': 14}, 'aₙ');
    mark('text', {x: 343, y: 154, fill: ink, 'font-size': 12}, 'n');
    for (let n = 1; n <= count; n++) {
      const negative = alternating && n % 2 === 1;
      const value = (negative ? -1 : 1) * scale / n;
      const delta = n * p - scale * q;
      const cx = x(n), cy = y(value);
      if (delta === 0) {
        mark('path', {d: `M${cx} ${cy - 5}l5 5 -5 5 -5 -5Z`, fill: 'none', stroke: ink, 'stroke-width': 1.8});
      } else {
        mark('circle', {cx, cy, r: 3.6, fill: delta > 0 ? ink : 'none', stroke: ink});
      }
      if (count <= 12 || n === 1 || n === count || n % 2 === 0) {
        mark('text', {x: cx, y: 154, fill: ink, 'text-anchor': 'middle', 'font-size': 12}, n);
      }
      tableBody.append(h('tr', null, h('th', {text: n, attrs: {scope: 'row'}}),
        h('td', {text: `${negative ? '−' : ''}${fraction(scale, n)}`}),
        h('td', {text: delta === 0 ? 'Boundary' : delta > 0 ? 'Inside' : 'Outside'})));
    }
  }

  function check() {
    const n = answer.valueAsNumber;
    if (!integerBetween(n, 1, 1000)) {
      feedback.textContent = 'Enter a whole number from 1 to 1000.';
      return;
    }
    const [p, q] = bands[Number(select.value)];
    const cutoff = Math.floor(scale * q / p) + 1;
    if (n < cutoff) {
      const position = n * p === scale * q ? 'on the boundary' : 'outside the band';
      feedback.textContent = `At n = ${n}, the term is ${position}. Try a larger N.`;
    } else if (n > cutoff) {
      feedback.textContent = `Every term from n = ${n} fits. Try a smaller N to find the first one.`;
    } else {
      feedback.textContent = `Correct. For all n ≥ ${n}, |aₙ| = ${scale}/n ≤ ${fraction(scale, n)} < ${fraction(p, q)}.`;
    }
  }

  select.addEventListener('change', () => { answer.value = ''; feedback.textContent = ''; draw(); });
  answer.addEventListener('input', () => { feedback.textContent = ''; });
  answer.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); check(); } });
  replace(host, h('strong', {text: spec.title}), h('p', {text: `aₙ = ${expression}`}),
    h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Tolerance ε'}), select), svg,
    h('p', {class: 'lh-small', text: 'Filled dots are inside the open band. Diamonds are on the boundary.'}), data,
    h('div', {class: 'lh-sim-controls'}, h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Least N'}), answer),
      button('Check', {cls: 'lh-btn-sm', onClick: check})), feedback);
  draw();
}
