/** Render the one signed example supplied by Tutor's authenticated learner metadata. */
import {button, h, uid} from '../dom.mjs';

const decimal = '[+\\-]?(?:[0-9]{1,2}(?:\\.[0-9]{1,3})?|\\.[0-9]{1,3})';
const line = '[+\\-]?(?:[1-9][0-9]?)?x(?:[+\\-][0-9]{1,2})?';
const binding = new RegExp(String.raw`^(?:f\(x\)=|y=|integralof)(\|${line}\||${line})(?:on|over)(?:the(?:closed)?interval)?\[(${decimal}),(${decimal})\]$`, 'i');
const SVG = 'http://www.w3.org/2000/svg';

function svgNode(doc, tag, attrs, text = '') {
  const node = doc.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.textContent = text;
  return node;
}

/** Use integer arithmetic on a common scale. This preserves fractional zeroes and areas. */
function exact(value, denominator) {
  if (!value) return '0';
  const sign = value < 0 ? '−' : '';
  let a = Math.abs(value), b = denominator;
  while (b) [a, b] = [b, a % b];
  const numerator = Math.abs(value) / a;
  const divisor = denominator / a;
  let base = divisor;
  for (const factor of [2, 5]) while (base % factor === 0) base /= factor;
  return sign + (base === 1 ? String(numerator / divisor) : `${numerator}/${divisor}`);
}

export function normalizeArea(raw, learnerText) {
  if (typeof raw?.binding !== 'string' || typeof raw.request !== 'string' || raw.binding.length > 150
      || !raw.request || !learnerText.includes(raw.request) || !learnerText.includes(raw.binding)) return null;
  const compact = raw.binding.replace(/\\[()]|[$`\s]/g, '').replaceAll('−', '-');
  const match = compact.match(binding);
  if (!match) return null;
  const [, expression, first, last] = match;
  const absolute = expression.startsWith('|');
  const equation = /^([+\-]?)(\d*)x(?:([+\-])(\d+))?$/i.exec(expression.replaceAll('|', ''));
  if (!equation) return null;
  const [, sign, magnitude, operator, intercept] = equation;
  const m = Number(sign + (magnitude || '1')), b = intercept ? Number(operator + intercept) : 0;
  const lower = Number(first), upper = Number(last);
  if (!m || Math.abs(m) > 12 || Math.abs(b) > 12 || !(lower >= -12 && lower < upper && upper <= 12)) return null;
  const scale = 1_000 * Math.abs(m);
  const lo = Math.round(lower * scale), hi = Math.round(upper * scale), zero = -b * 1_000 * Math.sign(m);
  const points = zero > lo && zero < hi ? [lo, zero, hi] : [lo, hi];
  return {kind: 'signed-area', expression: expression.toLowerCase(), scale, m, b, absolute, points};
}

export function prependArea(root, spec) {
  const {expression, scale, m, b, absolute, points} = spec;
  const display = text => text.replaceAll('-', '−').replace(/x([+−])/, 'x $1 ');
  const pretty = `f(x) = ${display(expression)} on [${exact(points[0], scale)}, ${exact(points.at(-1), scale)}]`;
  const title = 'Signed integral and geometric area';
  const doc = root.ownerDocument;
  const first = points[0], last = points.at(-1);
  const spansYAxis = first <= 0 && last >= 0;
  const chartTitleId = uid('lh-area-chart'), negativeId = uid('lh-area-negative');
  const svg = svgNode(doc, 'svg', {viewBox: '0 0 400 225', role: 'img', 'aria-labelledby': chartTitleId,
    class: 'lh-area-plot', focusable: 'false'});
  const chartTitle = svgNode(doc, 'title', {id: chartTitleId},
    `Shaded regions for ${pretty}. The horizontal axis is x and the vertical ${spansYAxis ? 'axis' : 'scale'} is y.`);
  const pattern = svgNode(doc, 'pattern', {id: negativeId, patternUnits: 'userSpaceOnUse', width: 7, height: 7});
  pattern.append(svgNode(doc, 'path', {d: 'M-2 2L2 -2M0 7L7 0M5 9L9 5', class: 'lh-area-hatch'}));
  const defs = svgNode(doc, 'defs', {});
  defs.append(pattern);
  svg.append(chartTitle, defs);
  const yAt = point => absolute ? Math.abs(m * point + b * scale) : m * point + b * scale;
  const ys = points.map(yAt);
  const yMin = Math.min(...ys, 0), yMax = Math.max(...ys, 0);
  const x = value => 52 + 310 * (value - first) / (last - first);
  const y = value => 178 - 145 * (value - yMin) / (yMax - yMin);
  const axisX = spansYAxis ? x(0) : 46;
  const polygon = (a, c) => `${x(a)},${y(0)} ${x(a)},${y(yAt(a))} ${x(c)},${y(yAt(c))} ${x(c)},${y(0)}`;
  const list = h('ul', {class: 'lh-area-legend'});
  const denominator = 2 * scale ** 2;
  const regions = points.slice(1).map((right, index) => {
    const left = points[index];
    const numerator = (right - left) * (yAt(left) + yAt(right));
    const letter = index ? 'B' : 'A';
    const coords = polygon(left, right);
    const patch = svgNode(doc, 'polygon', {points: coords, class: 'lh-area-fill', 'data-area-region': letter});
    const hatch = numerator < 0 ? svgNode(doc, 'polygon', {points: coords, fill: `url(#${negativeId})`}) : null;
    const status = h('strong');
    const side = numerator < 0 ? 'Below' : 'Above';
    const interval = `[${exact(left, scale)}, ${exact(right, scale)}]`;
    list.append(h('li', null, h('span', {class: 'lh-area-letter', text: letter}),
      h('span', {text: `${side} the x-axis · ${interval}`}), status));
    svg.append(patch);
    if (hatch) svg.append(hatch);
    return {patch, hatch, status, numerator, left, right, letter};
  });
  const add = (tag, attrs, text) => svg.append(svgNode(doc, tag, attrs, text));
  const axis = (from, to, className = 'lh-area-axis') => add('line', {class: className,
    x1: from[0], y1: from[1], x2: to[0], y2: to[1]});
  axis([35, y(0)], [377, y(0)]);
  axis([axisX, 22], [axisX, 192]);
  add('text', {x: 382, y: y(0) + 4, class: 'lh-area-tick'}, 'x');
  add('text', {x: axisX, y: 16, class: 'lh-area-tick'}, 'y');
  add('text', {x: 22, y: y(0) + 4, class: 'lh-area-tick'}, '0');
  for (const extent of [yMin, yMax]) if (extent) {
    axis([35, y(extent)], [377, y(extent)], 'lh-area-guide');
    axis([axisX - 4, y(extent)], [axisX + 4, y(extent)]);
    add('text', {x: 1, y: y(extent) + 4, class: 'lh-area-tick lh-area-scale-label'}, exact(extent, scale));
  }
  for (const point of points) {
    const position = x(point);
    axis([position, y(0)], [position, 192], 'lh-area-guide');
    if (point === first || point === last || Math.min(position - x(first), x(last) - position) > 44) {
      add('text', {x: position, y: 211, class: 'lh-area-tick'}, exact(point, scale));
    }
  }
  add('polyline', {points: points.map(point => `${x(point)},${y(yAt(point))}`).join(' '), class: 'lh-area-curve'});
  for (const region of regions) {
    const {left, right, letter} = region;
    const labelX = (x(left) + x(right)) / 2;
    const labelY = (2 * y(0) + y(yAt(left)) + y(yAt(right))) / 4;
    add('text', {x: labelX, y: labelY + 4, class: 'lh-area-tick lh-area-region-label'}, letter);
  }
  const result = h('p', {class: 'lh-area-result', attrs: {role: 'status', 'aria-atomic': 'true'}});
  const signed = button('Signed integral', {onClick: () => setMode(false)});
  const geometric = button('Geometric area', {onClick: () => setMode(true)});
  function setMode(useMagnitudes) {
    signed.setAttribute('aria-pressed', String(!useMagnitudes));
    geometric.setAttribute('aria-pressed', String(useMagnitudes));
    let total = 0;
    for (const {patch, hatch, status, numerator} of regions) {
      const value = useMagnitudes ? Math.abs(numerator) : numerator;
      patch.classList.toggle('lh-area-negative', value < 0);
      if (hatch) hatch.setAttribute('visibility', value < 0 ? 'visible' : 'hidden');
      status.textContent = (value > 0 ? '+' : '') + exact(value, denominator);
      total += value;
    }
    const title = useMagnitudes ? 'Geometric area' : 'Signed integral';
    result.textContent = `${title} = ${exact(total, denominator)}. ${useMagnitudes
      ? 'Count every region positively.' : 'Below the x-axis counts negatively.'}`;
  }
  setMode(false);
  root.prepend(h('section', {class: 'lh-area-visual', dataset: {part: 'signed-area'}, attrs: {'aria-label': title}},
    h('strong', {text: title}), h('p', {class: 'lh-area-function', text: pretty}),
    h('figure', null, svg), list,
    h('div', {class: 'lh-row lh-area-modes', attrs: {role: 'group', 'aria-label': 'Count the shaded regions'}}, signed, geometric), result));
}
