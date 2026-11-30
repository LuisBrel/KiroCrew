/** Compare two sample points on one fixed function, without shifting its graph. */
import {h, replace, uid} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const PRESETS = {
  quadratic: {label: 'x² − 2', speech: 'x squared minus 2', fn: x => x * x - 2,
    domain: 'All real numbers', range: 'y ≥ −2', yLimits: [-4, 51], yTicks: [0, 10, 20, 30, 40, 50]},
  linear: {label: '2x + 1', speech: '2 times x plus 1', fn: x => 2 * x + 1,
    domain: 'All real numbers', range: 'All real numbers', yLimits: [-16, 17], yTicks: [-15, -10, -5, 0, 5, 10, 15]},
  sqrt_shift: {label: '√(x + 3)', speech: 'the square root of x plus 3', fn: x => Math.sqrt(x + 3),
    domain: 'x ≥ −3', range: 'y ≥ 0', yLimits: [-0.5, 3.6], yTicks: [0, 1, 2, 3]},
};
const A_LIMIT = 4, H_LIMIT = 3;
const X_MAX = A_LIMIT + H_LIMIT, X_MIN = -X_MAX;
const LEFT = 36, RIGHT = 391, TOP = 13, BOTTOM = 220;
const mapX = x => LEFT + (x - X_MIN) * (RIGHT - LEFT) / (X_MAX - X_MIN);
const display = value => String(Number(value.toPrecision(10)));

function svgEl(tag, attrs, text = '') {
  const node = document.createElementNS(NS, tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, String(value));
  node.textContent = text;
  return node;
}

export function sampleParams(values) {
  const {preset = 'quadratic', a = 1, h: offset = 1.5} = values;
  if (Object.keys(values).some(key => !['preset', 'a', 'h'].includes(key)) || !Object.hasOwn(PRESETS, preset)
      || !Number.isFinite(a) || Math.abs(a) > A_LIMIT || !Number.isFinite(offset) || Math.abs(offset) > H_LIMIT) return null;
  return {preset, a, h: offset};
}

export function mount(host, spec) {
  let {preset, a, h: hStep} = spec.params;
  const readoutId = uid('lh-function-samples');
  const svg = svgEl('svg', {viewBox: '0 0 420 248', role: 'img', class: 'lh-sim-svg', 'aria-describedby': readoutId});
  const readout = h('p', {id: readoutId, class: 'lh-small lh-mono-num lh-sim-readout',
    attrs: {role: 'status', 'aria-live': 'polite', 'aria-atomic': 'true'}});
  const domain = h('p', {class: 'lh-small'});

  const presetButtons = Object.entries(PRESETS).map(([id, info]) => h('button', {
    type: 'button', class: 'lh-btn lh-btn-sm', text: info.label, attrs: {'aria-pressed': String(id === preset)},
    onClick(event) {
      preset = id;
      presetButtons.forEach(button => button.setAttribute('aria-pressed', String(button === event.currentTarget)));
      draw();
    },
  }));

  function slider(label, start, bound, setValue) {
    const value = h('span', {class: 'lh-mono-num', text: start, attrs: {'aria-hidden': 'true'}});
    const input = h('input', {type: 'range', min: -bound, max: bound, step: 'any', value: start,
      attrs: {'aria-valuetext': String(start)}});
    input.addEventListener('input', () => {
      const number = Number(input.value);
      value.textContent = display(number);
      input.setAttribute('aria-valuetext', display(number));
      setValue(number);
      draw();
    });
    return h('label', {class: 'lh-sim-slider'}, h('span', {class: 'lh-row lh-between'}, h('span', {text: label}), value), input);
  }

  function draw() {
    const info = PRESETS[preset];
    const [yMin, yMax] = info.yLimits;
    const mapY = y => BOTTOM - (y - yMin) * (BOTTOM - TOP) / (yMax - yMin);
    const tickText = {'font-size': 11, fill: 'currentColor', 'text-anchor': 'middle'};
    const grid = {stroke: 'var(--lh-border, currentColor)', 'stroke-width': 1};
    const axis = {stroke: 'currentColor', 'stroke-width': 1.25};
    svg.replaceChildren();
    svg.setAttribute('aria-label', `Fixed graph of f of x equals ${info.speech}`);
    const add = (tag, attrs, text) => svg.appendChild(svgEl(tag, attrs, text));
    for (const x of [-7, -3, 0, 3, 7]) {
      add('line', {x1: mapX(x), x2: mapX(x), y1: TOP, y2: BOTTOM, ...(x === 0 ? axis : grid)});
      add('text', {...tickText, x: mapX(x), y: 236}, String(x));
    }
    for (const y of info.yTicks) {
      add('line', {x1: LEFT, x2: RIGHT, y1: mapY(y), y2: mapY(y), ...(y === 0 ? axis : grid)});
      add('text', {...tickText, 'text-anchor': 'end', x: LEFT - 6, y: mapY(y) + 4}, String(y));
    }
    add('text', {...tickText, x: RIGHT + 15, y: 236}, 'x');
    add('text', {...tickText, x: mapX(0) + 12, y: TOP + 10}, 'y');

    const points = [];
    for (let x = X_MIN; x <= X_MAX; x += 0.125) {
      const y = info.fn(x);
      if (Number.isFinite(y)) points.push(`${mapX(x).toFixed(2)},${mapY(y).toFixed(2)}`);
    }
    add('polyline', {'data-part': 'function-sample-curve', fill: 'none', stroke: 'var(--lh-focus, currentColor)',
      'stroke-width': 2.4, points: points.join(' ')});

    const b = a + hStep, fa = info.fn(a), fb = info.fn(b);
    const bothDefined = Number.isFinite(fa) && Number.isFinite(fb);
    const overlap = bothDefined && hStep === 0;
    function point(label, x, value, accent, diamond = false) {
      if (!Number.isFinite(value)) return;
      const cx = mapX(x), cy = mapY(value);
      const attrs = {'data-part': `function-sample-${diamond ? 'b' : 'a'}`, fill: accent,
        stroke: 'var(--lh-card, Canvas)', 'stroke-width': 1};
      if (diamond) add('path', {...attrs, d: `M${cx} ${cy - 6} l6 6 -6 6 -6 -6 Z`});
      else add('circle', {...attrs, cx, cy, r: 5});
      add('text', {...tickText, x: Math.min(cx + 11, RIGHT - 10),
        y: diamond ? Math.min(cy + 16, BOTTOM - 1) : Math.max(cy - 7, TOP + 10), 'font-weight': 700}, label);
    }
    point(overlap ? 'A = B' : 'A', a, fa, 'var(--lh-success, currentColor)');
    if (!overlap) point('B', b, fb, 'var(--lh-rust, currentColor)', true);

    const result = value => Number.isFinite(value) ? display(value) : 'undefined';
    readout.textContent = `A at x = ${display(a)} with f(a) = ${result(fa)}. B at x = ${display(b)} with f(a+h) = ${result(fb)}. `
      + `Change in y (Δy) = ${bothDefined ? display(fb - fa) : 'undefined'}.`;
    domain.textContent = `Domain ${info.domain}. Range ${info.range}.`;
  }

  const aControl = slider('First input a', a, A_LIMIT, value => { a = value; });
  const hControl = slider('Input change h', hStep, H_LIMIT, value => { hStep = value; });
  draw();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Fixed curve'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row', attrs: {role: 'group', 'aria-label': 'Choose the fixed function'}}, ...presetButtons),
    h('div', {class: 'lh-sim-controls'}, aControl, hControl),
    svg, readout, domain,
  );
}
