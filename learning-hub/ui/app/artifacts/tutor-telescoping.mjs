/** Exact values for the reciprocal telescoping series starting at n = 1. */
import {h, uid} from '../dom.mjs';

const series = /^[Σ∑]\s*1\s*\/\s*\[\s*n\s*\(\s*n\s*\+\s*1\s*\)\s*\]\s+for\s+n\s*(?:≥|>=)\s*1$/iu;
const samples = [1, 5, 20, 100];
const title = 'Telescoping series partial sums';
const svgNamespace = 'http://www.w3.org/2000/svg';

export function normalizeTelescoping(source, question, courseId) {
  if (courseId !== 'math-analysis' || typeof source !== 'string' || !series.test(source)
      || question.split(source).length !== 2) return null;
  return {kind: 'telescoping-partial-sums'};
}

function svgNode(tag, attrs, text) {
  const node = document.createElementNS(svgNamespace, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text) node.textContent = text;
  return node;
}

function readoutFor(n) {
  return `n = ${n}. Partial sum ${n}/${n + 1} ≈ ${(n / (n + 1)).toFixed(6)}. Limit 1.`;
}

export function appendTelescoping(root) {
  const caption = h('p', {text: 'The partial sums rise toward 1 and stay below it for every finite number of terms.'});
  caption.id = uid('lh-telescoping-caption');
  const chart = svgNode('svg', {class: 'lh-sim-svg', viewBox: '0 0 360 150', role: 'img',
    'aria-label': title, 'aria-describedby': caption.id});
  const readout = h('output', {class: 'lh-sim-readout', attrs: {'aria-live': 'polite', 'aria-atomic': 'true'}});
  const x = n => 36 + (n - 1) / 99 * 303;
  const y = sum => 22 + (1 - sum) * 186;
  const label = {fill: 'currentColor', 'font-size': 12};
  chart.append(
    svgNode('line', {x1: 36, x2: 339, y1: 22, y2: 22, stroke: 'currentColor', 'stroke-dasharray': '4 3'}),
    svgNode('text', {...label, x: 339, y: 15, 'text-anchor': 'end'}, 'Limit 1'),
    svgNode('line', {x1: 36, x2: 339, y1: 125, y2: 125, stroke: 'currentColor'}),
    svgNode('text', {...label, x: 218, y: 145, 'text-anchor': 'middle'}, 'Number of terms n'),
    svgNode('text', {...label, x: 1, y: 55}, 'Sₙ'),
    svgNode('text', {...label, x: 36, y: 145, 'text-anchor': 'middle'}, '1'),
    svgNode('text', {...label, x: x(20), y: 145, 'text-anchor': 'middle'}, '20'),
    svgNode('text', {...label, x: x(100), y: 145, 'text-anchor': 'middle'}, '100'),
    svgNode('polyline', {fill: 'none', stroke: 'var(--lh-accent,currentColor)', 'stroke-width': 2,
      points: Array.from({length: 100}, (_, i) => `${x(i + 1)},${y((i + 1) / (i + 2))}`).join(' ')}),
  );

  const buttons = new Map(), points = new Map();
  function show(n) {
    readout.textContent = readoutFor(n);
    for (const [index, button] of buttons) button.setAttribute('aria-pressed', String(index === n));
    for (const [index, point] of points) point.setAttribute('r', index === n ? '6' : '4');
  }
  for (const n of samples) {
    const point = svgNode('circle', {cx: x(n), cy: y(n / (n + 1)), fill: 'currentColor', 'data-index': n});
    point.append(svgNode('title', {}, readoutFor(n)));
    point.addEventListener('pointerenter', () => show(n));
    point.addEventListener('click', () => show(n));
    chart.append(point);
    points.set(n, point);
    const button = h('button', {type: 'button', class: 'lh-btn', text: `n = ${n}`,
      attrs: {'aria-label': `Read partial sum for n = ${n}`}, style: {'min-height': '44px'}, onClick: () => show(n)});
    buttons.set(n, button);
  }
  show(1);
  root.append(h('section', {class: 'lh-card lh-stack', dataset: {part: 'telescoping-partial-sums'},
    attrs: {'aria-label': title}},
  h('strong', {text: title}), chart, caption,
  h('div', {class: 'lh-row', style: {'flex-wrap': 'wrap'}}, ...buttons.values()), readout));
}
