/** Explore a zero-centered epsilon band and the tail of three standard sequences. */
import {h, replace} from '../../dom.mjs';
import {mountSequencePractice, validSequencePractice} from './sequence-practice.mjs';

export {validSequencePractice};

const labels = {reciprocal: '1/n', alternating_reciprocal: '(−1)ⁿ/n', alternating: '(−1)ⁿ'};
const ns = 'http://www.w3.org/2000/svg';
export function mount(host, spec) {
  if (spec.params.practice) return mountSequencePractice(host, spec);
  const menu = h('select', {attrs: {'aria-label': 'Sequence'}}, ...Object.entries(labels).map(([value, text]) => h('option', {value, text})));
  menu.value = spec.params.preset;
  const tolerance = h('input', {type: 'range', min: 1, max: 100, step: 1, value: Math.round(spec.params.epsilon * 100),
    attrs: {'aria-label': 'Tolerance in hundredths'}});
  const trial = h('input', {type: 'number', min: 1, max: 200, step: 1,
    value: Math.floor(100 / Number(tolerance.value)) + 1, attrs: {'aria-label': 'Try a starting index N'}});
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('class', 'lh-sim-svg'); svg.setAttribute('viewBox', '0 0 420 157');
  svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'Sequence terms and tolerance band around zero');
  let showOverview = false;
  const switchView = h('button', {type: 'button', class: 'lh-btn lh-btn-sm', onClick() {
    showOverview = !showOverview;
    draw();
  }});
  const readout = h('output', {class: 'lh-sim-readout', attrs: {'aria-live': 'polite'}});
  const caption = h('p', {class: 'lh-small'});
  const toleranceLabel = h('span');
  const nearby = h('tbody');
  const columns = ['Index n', 'Term', 'Inside the open band?'].map(text => h('th', {text, attrs: {scope: 'col'}}));
  const details = h('details', null, h('summary', {text: 'Compare nearby terms'}),
    h('table', {class: 'lh-sim-matrix'}, h('thead', null, h('tr', null, ...columns)), nearby));
  function mark(tag, attrs, text = null) {
    const node = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    if (text !== null) node.textContent = text;
    svg.append(node);
  }
  function boundaryChart(hundredths, cutoff, chosen) {
    const last = cutoff - 1;
    const from = Math.max(1, cutoff - 3), to = cutoff + 2;
    const epsilon = hundredths / 100;
    const onBoundary = last * hundredths === 100;
    const lastLabel = onBoundary ? 'On boundary' : 'Above band';
    const top = 1 / from, bottom = 1 / to;
    const x = n => 71 + (n - from) * 257 / (to - from);
    const y = value => 65 + (top - value) * 75 / (top - bottom);
    const ink = 'currentColor', pass = 'var(--lh-accent,#00775c)', fail = 'var(--lh-rust,#9c4832)';
    const text = {fill: ink, 'font-size': 14};
    const limitY = y(epsilon);
    svg.setAttribute('viewBox', '0 0 348 171');
    svg.setAttribute('aria-label', `Boundary detail of the distance to zero. n = ${last}: ${lastLabel.toLowerCase()}. n = ${cutoff}: first inside ε = ${epsilon}.`);
    mark('rect', {x: 65, y: limitY, width: 270, height: 149 - limitY, fill: pass, opacity: .12});
    mark('line', {x1: 65, x2: 335, y1: limitY, y2: limitY, stroke: ink, 'stroke-dasharray': '4 3'});
    mark('text', {...text, x: 59, y: limitY + 4, 'text-anchor': 'end'}, `ε = ${epsilon}`);
    for (const value of [top, bottom]) {
      if (Math.abs(y(value) - limitY) > 17) {
        mark('text', {...text, x: 59, y: y(value) + 4, 'text-anchor': 'end', 'font-size': 12},
          String(Number(value.toPrecision(4))));
      }
    }
    mark('text', {...text, x: 10, y: 48}, '|aₙ|');
    mark('line', {x1: 65, x2: 335, y1: 149, y2: 149, stroke: ink, opacity: .5});
    mark('text', {...text, x: 51, y: 165}, 'n');
    for (let n = from; n <= to; n++) {
      const cx = x(n), cy = y(1 / n), inside = n >= cutoff;
      const fill = inside ? pass : fail;
      if (n === last || n === cutoff) {
        const labelX = inside ? 247 : 101;
        const description = inside ? 'First inside' : lastLabel;
        mark('path', {d: `M ${labelX} 40 L ${labelX} 48 L ${cx} ${cy}`, fill: 'none', stroke: fill, 'stroke-width': 1.4});
        mark('text', {...text, x: labelX, y: 19, 'font-size': 17, 'font-weight': 700, 'text-anchor': 'middle'}, `n = ${n}`);
        mark('text', {...text, x: labelX, y: 36, 'text-anchor': 'middle'}, description);
      }
      mark('circle', {cx, cy, 'data-index': n, r: n === last || n === cutoff ? 4.8 : 3.4, fill});
      if (n === chosen) mark('circle', {cx, cy, r: 7.5, fill: 'none', stroke: ink, 'stroke-width': 1.5});
      mark('text', {...text, x: cx, y: 165, 'text-anchor': 'middle'}, String(n));
    }
  }
  function overviewChart(epsilon, cutoff, index) {
    svg.setAttribute('viewBox', '0 0 420 157');
    svg.setAttribute('aria-label', 'Sequence terms and tolerance band around zero');
    const count = Math.max(16, cutoff + 4, index === null ? 0 : index + 2);
    const x = n => 32 + (n - 1) * 366 / (count - 1);
    const y = v => 64 - 54 * v;
    mark('rect', {x: x(1), y: y(epsilon), width: x(count)-x(1), height: 108 * epsilon, fill: 'var(--lh-accent,#00775c)', opacity: .15});
    for (const t of [-epsilon, 0, epsilon]) mark('line', {x1: x(1), x2: x(count), y1: y(t), y2: y(t), stroke: 'currentColor', opacity: .45, 'stroke-dasharray': t ? '4 3' : 'none'});
    const axisText = {fill: 'currentColor', 'font-size': 13};
    for (const value of [-1, 0, 1]) {
      mark('text', {...axisText, x: 24, y: y(value) + 4, 'text-anchor': 'end'}, String(value).replace('-', '−'));
    }
    mark('line', {x1: x(1), x2: x(count), y1: 125, y2: 125, stroke: 'currentColor', opacity: .45});
    for (const n of [1, Math.ceil(count / 2), count]) {
      mark('line', {x1: x(n), x2: x(n), y1: 125, y2: 130, stroke: 'currentColor'});
      mark('text', {...axisText, x: x(n), y: 145, 'text-anchor': 'middle'}, String(n));
    }
    mark('text', {...axisText, x: 416, y: 145, 'text-anchor': 'end'}, 'n');
    for (let n = 1; n <= count; n++) {
      const sign = n % 2 ? -1 : 1;
      const a = menu.value === 'reciprocal' ? 1 / n : menu.value === 'alternating' ? sign : sign / n;
      mark('circle', {cx: x(n), cy: y(a), r: count > 55 ? 1.7 : 3, fill: 'currentColor'});
      if (n === index) mark('circle', {cx: x(n), cy: y(a), r: 5, fill: 'none', stroke: 'currentColor', 'stroke-width': 2});
    }
    if (menu.value !== 'alternating') {
      mark('line', {x1: x(cutoff), x2: x(cutoff), y1: 7, y2: 118, stroke: 'var(--lh-accent,#00775c)', 'stroke-width': 2});
    }
  }
  function draw() {
    svg.replaceChildren();
    const hundredths = Number(tolerance.value), epsilon = hundredths / 100;
    toleranceLabel.textContent = `Tolerance ε = ${epsilon}`;
    tolerance.setAttribute('aria-valuetext', String(epsilon));
    const cutoff = Math.floor(100 / hundredths) + 1;
    const index = trial.valueAsNumber;
    const valid = Number.isInteger(index) && index >= 1 && index <= 200;
    details.hidden = !valid;
    nearby.replaceChildren();
    if (valid) {
      for (let n = Math.max(1, index - 1); n <= index + 1; n++) {
        const negative = menu.value !== 'reciprocal' && n % 2 === 1;
        const constant = menu.value === 'alternating';
        const distance = constant || n === 1 ? '1' : `1/${n}`;
        const scaled = (constant ? 1 : n) * hundredths;
        const verdict = scaled > 100 ? 'Yes' : scaled === 100 ? 'No · on boundary' : 'No · outside';
        nearby.append(h('tr', null, h('th', {text: String(n), attrs: {scope: 'row'}}),
          h('td', {text: (negative ? '−' : '') + distance}), h('td', {text: verdict})));
      }
    }
    const zoomed = menu.value !== 'alternating' && !showOverview;
    switchView.hidden = menu.value === 'alternating';
    switchView.textContent = zoomed ? 'Show whole sequence' : 'Show boundary detail';
    if (zoomed) boundaryChart(hundredths, cutoff, valid ? index : null);
    else overviewChart(epsilon, cutoff, valid ? index : null);
    if (menu.value === 'alternating') {
      const position = hundredths === 100 ? 'on the boundary of' : 'outside';
      readout.textContent = `ε = ${epsilon}. Every term is exactly 1 from zero, ${position} this open band. No N works.`;
      caption.textContent = 'The even terms stay at 1 and the odd terms at −1. The sequence has no single limit.';
    } else {
      readout.textContent = `ε = ${epsilon}. From N = ${cutoff} onward, every term is strictly inside the band.`;
      caption.textContent = `For every n ≥ ${cutoff}, the distance to zero is 1/n ≤ 1/${cutoff} < ${epsilon}. ` +
        (zoomed ? ' The close-up shows distance to zero near the cutoff.' : ' The vertical line marks the first passing index.');
    }
    if (!valid) {
      readout.textContent += ' Enter a whole starting index from 1 to 200.';
    } else if (menu.value !== 'alternating') {
      const product = index * hundredths;
      const relation = product === 100 ? '=' : product > 100 ? '<' : '>';
      const verdict = product > 100 ? 'The entire tail fits.' : 'The starting term fails the strict inequality.';
      readout.textContent += ` At your chosen term, N = ${index}, the distance 1/${index} ${relation} ${epsilon}. ${verdict}`;
    } else {
      readout.textContent += ` At your chosen term, N = ${index}, the distance is still 1.`;
    }
  }
  menu.addEventListener('change', draw); tolerance.addEventListener('input', draw); trial.addEventListener('input', draw);
  replace(host, h('strong', {text: spec.title}), h('div', {class: 'lh-sim-controls'},
    h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Sequence'}), menu),
    h('label', {class: 'lh-sim-slider'}, toleranceLabel, tolerance),
    h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Try a starting index N'}), trial)), svg,
    h('div', null, switchView), readout, details, caption);
  draw();
}
