/** Show where the distance from a center satisfies an absolute-value inequality. */
import {h, replace} from '../../dom.mjs';

const ns = 'http://www.w3.org/2000/svg';
const symbols = {le: '≤', lt: '<', ge: '≥', gt: '>'};
const number = n => String(Number(n.toFixed(5)));

export function mount(host, spec) {
  const {center, radius, relation} = spec.params;
  const left = center - radius, right = center + radius;
  const span = radius || 1;
  const lo = center - 2 * span, hi = center + 2 * span;
  const point = v => 26 + 348 * (v - lo) / (hi - lo);
  const inclusive = relation === 'le' || relation === 'ge';
  const inside = relation === 'le' || relation === 'lt';
  const symbol = symbols[relation];
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 400 100');
  svg.setAttribute('class', 'lh-sim-svg');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', 'Number line showing the solution and the selected test point');
  function draw(tag, attributes, content = '') {
    const el = document.createElementNS(ns, tag);
    for (const [name, value] of Object.entries(attributes)) el.setAttribute(name, value);
    el.textContent = content;
    svg.append(el);
    return el;
  }
  const color = 'var(--lh-accent, #00775c)';
  draw('line', {x1: 18, y1: 56, x2: 382, y2: 56, stroke: 'currentColor'});
  const regions = inside ? [[left, right]] : [[lo, left], [right, hi]];
  for (const [a, b] of regions) {
    draw('line', {x1: point(a), y1: 56, x2: point(b), y2: 56, stroke: color, 'stroke-width': 6});
  }
  if (!inside) {
    for (const [x, sign] of [[point(lo), -1], [point(hi), 1]]) {
      draw('path', {d: `M ${x} 49 l ${8 * sign} 7 l ${-8 * sign} 7`, fill: 'none', stroke: color, 'stroke-width': 3});
    }
  }
  for (const v of new Set([lo, left, center, right, hi])) {
    const x = point(v);
    draw('line', {x1: x, y1: 50, x2: x, y2: 63, stroke: 'currentColor'});
    draw('text', {x, y: 82, 'text-anchor': 'middle', fill: 'currentColor', 'font-size': 13}, number(v));
  }
  for (const v of new Set([left, right])) {
    draw('circle', {cx: point(v), cy: 56, r: 5, fill: inclusive ? color : 'var(--lh-surface, white)', stroke: color, 'stroke-width': 2});
  }
  const marker = draw('path', {d: 'M -5 30 L 5 30 L 0 42 Z', fill: 'currentColor'});
  const range = h('input', {type: 'range', min: '0', max: '40', step: '1', value: '20', attrs: {'aria-label': 'Test point on the number line'}});
  const readout = h('output', {class: 'lh-sim-readout', attrs: {'aria-live': 'polite'}});
  function update() {
    const tick = Number(range.value) - 20;
    const x = center + tick * span / 10;
    const distance = Math.abs(tick * span / 10);
    const boundary = radius === 0 ? 0 : 10;
    const offset = Math.abs(tick);
    const pass = {le: offset <= boundary, lt: offset < boundary, ge: offset >= boundary, gt: offset > boundary}[relation];
    marker.setAttribute('transform', `translate(${point(x)} 0)`);
    range.setAttribute('aria-valuetext', number(x));
    readout.textContent = `x = ${number(x)} is ${number(distance)} units from ${number(center)}. ${number(distance)} ${symbol} ${number(radius)} is ${pass ? 'true' : 'false'}.`;
  }
  range.addEventListener('input', update);
  const interval = radius === 0
    ? ({le: `Only ${number(center)}`, lt: 'No real numbers', ge: 'All real numbers', gt: `All real numbers except ${number(center)}`})[relation]
    : inside ? `${inclusive ? '[' : '('}${number(left)}, ${number(right)}${inclusive ? ']' : ')'}`
    : `(−∞, ${number(left)}${inclusive ? ']' : ')'} ∪ ${inclusive ? '[' : '('}${number(right)}, ∞)`;
  replace(host, h('strong', {text: spec.title}), h('p', {text: `Solution: ${interval}.`}), svg,
    h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Move the test point'}), range), readout);
  update();
}
