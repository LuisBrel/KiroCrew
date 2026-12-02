/** Exact candidate arithmetic and a local reveal for one signed cubic example. */
import {button, h, uid} from '../dom.mjs';

const magnitude = String.raw`(?:[0-9]{1,2}[ \t]*\*?[ \t]*)`;
const formula = new RegExp(String.raw`^f[ \t]*\([ \t]*x[ \t]*\)[ \t]*=[ \t]*([+−-]?[ \t]*${magnitude}?)x(?:\^3|³)` +
  String.raw`(?:([ \t]*[+−-][ \t]*${magnitude}?)x(?:\^2|²))?(?:([ \t]*[+−-][ \t]*${magnitude}?)x)?([ \t]*[+−-][ \t]*[0-9]{1,2})?$`, 'i');
const number = String.raw`[+−-]?(?:[0-9]{1,2}\.[0-9]{1,3}|[0-9]{1,3}(?:[ \t]*/[ \t]*[1-9][0-9]?)?)`;
const interval = String.raw`([\[(])[ \t]*(${number})[ \t]*,[ \t]*(${number})[ \t]*([\])])`;
const domains = new RegExp(String.raw`^(?:toggle|switch|alternate)\b[^.!?;\n]{0,42}?\bbetween[ \t]+${interval}[ \t]+and[ \t]+${interval}$`, 'i');
const compact = text => text.replace(/\s|\*/g, '').replaceAll('−', '-');
const minus = text => String(text).replaceAll('-', '−');

function fraction(n, d = 1n) {
  if (d < 0n) return fraction(-n, -d);
  let a = n < 0n ? -n : n, b = d;
  while (b) [a, b] = [b, a % b];
  return [n / a, d / a];
}
function readFraction(text) {
  const normalized = compact(text);
  const [whole, part] = normalized.split('.');
  if (part !== undefined) return fraction(BigInt(whole + part), 10n ** BigInt(part.length));
  return fraction(...normalized.split('/').map(BigInt));
}
const decimal = ([n, d]) => Number(n) / Number(d);
const exact = ([n, d]) => d === 1n ? minus(n) : `${minus(n)}/${d}`;
function compare([a, b], [c, d]) {
  const difference = a * d - c * b;
  return difference < 0n ? -1 : difference > 0n ? 1 : 0;
}
function coefficient(text) {
  if (text === undefined) return 0;
  const signed = compact(text);
  return signed === '-' ? -1 : signed === '+' || !signed ? 1 : Number(signed);
}

export function normalizeExtrema(raw, text) {
  if (typeof text !== 'string' || typeof raw?.formula !== 'string' || typeof raw.domains !== 'string'
      || typeof raw.reveal !== 'string' || !/^reveal$/i.test(raw.reveal) || !text.includes(raw.reveal)
      || text.split(raw.formula).length !== 2 || text.split(raw.domains).length !== 2) return null;
  const polynomial = raw.formula.match(formula), range = raw.domains.match(domains);
  if (!polynomial || !range) return null;
  const coefficients = polynomial.slice(1).map(coefficient);
  const [a, b, c] = coefficients;
  const delta = b * b - 3 * a * c;
  if (!a || coefficients.some(value => Math.abs(value) > 24) || (delta >= 0 && !Number.isInteger(Math.sqrt(delta)))) return null;
  const [, left1, a1, b1, right1, left2, a2, b2, right2] = range;
  const [lo, hi, otherLo, otherHi] = [a1, b1, a2, b2].map(readFraction);
  if (compare(lo, otherLo) || compare(hi, otherHi) || compare(lo, hi) >= 0 || decimal(lo) < -12 || decimal(hi) > 12
      || (left1 === left2 && right1 === right2)) return null;
  return {formula: raw.formula, coefficients, modes: [[left1, a1, b1, right1], [left2, a2, b2, right2]]};
}

function exactAt([a, b, c, d], [n, q]) {
  return fraction(a * n ** 3n + b * n ** 2n * q + c * n * q ** 2n + d * q ** 3n, q ** 3n);
}
function candidates(coefficients, lower, upper) {
  const [a, b, c] = coefficients;
  const delta = b * b - 3 * a * c;
  const root = Math.sqrt(delta);
  const roots = delta < 0 ? [] : (root ? [-b - root, -b + root] : [-b]).map(n => fraction(BigInt(n), BigInt(3 * a))).sort(compare);
  const points = [
    {type: 'left', name: 'Left endpoint', x: lower},
    ...roots.filter(x => compare(x, lower) > 0 && compare(x, upper) < 0).map(x => ({type: 'stationary', name: 'Stationary point', x})),
    {type: 'right', name: 'Right endpoint', x: upper},
  ];
  const big = coefficients.map(BigInt);
  return points.map(point => ({...point, value: exactAt(big, point.x), stationary: roots.some(x => !compare(x, point.x))}));
}

function conclusion(points, maximum) {
  const factor = maximum ? 1 : -1;
  const best = points.reduce((selected, point) => compare(point.value, selected.value) === factor ? point : selected);
  const locations = points.filter(point => !compare(point.value, best.value));
  const attained = locations.filter(point => point.included);
  const extremum = maximum ? 'maximum' : 'minimum';
  const value = exact(best.value);
  if (attained.length) return `Absolute ${extremum} = ${value} at x = ${attained.map(point => exact(point.x)).join(' and ')}.`;
  const bound = maximum ? 'Supremum' : 'Infimum';
  return `No absolute ${extremum}. ${bound} = ${value}, approached near x = ${locations.map(point => exact(point.x)).join(' and ')}.`;
}

function graph(root, spec, points) {
  const [a, b, c, d] = spec.coefficients;
  const first = decimal(points[0].x), last = decimal(points.at(-1).x);
  const extrema = points.map(point => decimal(point.value));
  const low = Math.min(0, ...extrema), high = Math.max(0, ...extrema);
  const x = t => 24 + 310 * (t - first) / (last - first);
  const y = t => 126 - 104 * (t - low) / (high - low);
  const yAxis = first <= 0 && last >= 0 ? x(0) : null;
  const titleId = uid('lh-extrema-plot');
  function svg(tag, attrs, text = '') {
    const node = root.ownerDocument.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    node.textContent = text;
    return node;
  }
  const plot = svg('svg', {viewBox: '0 0 360 148', role: 'img', 'aria-labelledby': titleId, class: 'lh-extrema-plot'});
  const title = svg('title', {id: titleId});
  const samples = Array.from({length: 65}, (_, index) => {
    const t = first + (last - first) * index / 64;
    return `${x(t)},${y(((a * t + b) * t + c) * t + d)}`;
  });
  plot.append(title,
    svg('line', {x1: 12, x2: 343, y1: y(0), y2: y(0), class: 'lh-extrema-axis'}),
    svg('text', {x: 348, y: y(0) + 4}, 'x'));
  if (yAxis !== null) plot.append(svg('line', {x1: yAxis, x2: yAxis, y1: 135, y2: 12, class: 'lh-extrema-axis'}),
    svg('text', {x: yAxis + 4, y: 12}, 'y'));
  plot.append(svg('polyline', {points: samples.join(' '), class: 'lh-extrema-curve'}));
  const markers = points.map(point => svg('circle', {cx: x(decimal(point.x)), cy: y(decimal(point.value)), r: 5,
    'data-candidate': point.type, class: 'lh-extrema-marker'}));
  plot.append(...markers);
  return {
    plot,
    update(label, rows) {
      title.textContent = `Plot of ${spec.formula} on ${label}. Hollow endpoint markers show excluded values.`;
      for (const [index, point] of rows.entries()) markers[index].classList.toggle('is-open', !point.included);
    },
  };
}

export function appendExtrema(root, spec) {
  const [lower, upper] = [spec.modes[0][1], spec.modes[0][2]].map(readFraction);
  const points = candidates(spec.coefficients, lower, upper);
  const chart = graph(root, spec, points);
  const labels = spec.modes.map(([left, from, to, right]) => `${left}${minus(from)}, ${minus(to)}${right}`);
  const body = h('tbody');
  const results = h('div', {class: 'lh-extrema-results', hidden: true, attrs: {'aria-live': 'polite'}});
  let picked = -1;
  let activePoints = [];
  const toggles = labels.map((label, index) => button(label, {onClick: () => select(index),
    attrs: {'aria-label': `Use interval ${label}`}}));
  const reveal = button('Reveal', {primary: true, onClick: () => {
    results.hidden = false;
    results.replaceChildren(...[true, false].map(maximum => h('p', {text: conclusion(activePoints, maximum)})));
    results.scrollIntoView({block: 'nearest', inline: 'nearest'});
  }});
  function select(index) {
    if (picked === index) return;
    picked = index;
    toggles.forEach((control, position) => control.setAttribute('aria-pressed', String(position === index)));
    const [left, , , right] = spec.modes[index];
    activePoints = points.map(point => ({...point, included: point.type === 'left' ? left === '[' : point.type === 'right' ? right === ']' : true}));
    body.replaceChildren(...activePoints.map(point => h('tr', null,
      h('th', {scope: 'row', text: point.name + (point.type !== 'stationary' && point.stationary ? ' (stationary)' : '')}),
      h('td', {text: exact(point.x)}), h('td', {text: exact(point.value)}), h('td', {text: point.included ? 'Included' : 'Excluded'}))));
    chart.update(labels[index], activePoints);
    const wasRevealed = !results.hidden;
    results.hidden = true;
    results.replaceChildren();
    if (wasRevealed) reveal.scrollIntoView({block: 'nearest', inline: 'nearest'});
  }
  const title = 'Cubic extrema';
  const table = h('table', {attrs: {'aria-label': 'Cubic extrema candidates'}},
    h('thead', null, h('tr', null, ['Point', 'x', 'f(x)', 'Domain'].map(text => h('th', {scope: 'col', text})))), body);
  root.appendChild(h('section', {class: 'lh-card lh-stack lh-tutor-extrema', dataset: {part: 'cubic-extrema'}, attrs: {'aria-label': title}},
    h('div', {class: 'lh-row lh-extrema-heading'}, h('strong', {text: title}), h('span', {text: spec.formula})),
    h('div', {class: 'lh-row lh-extrema-intervals', attrs: {role: 'group', 'aria-label': 'Domain'}}, toggles),
    chart.plot, table, reveal, results));
  select(0);
}
