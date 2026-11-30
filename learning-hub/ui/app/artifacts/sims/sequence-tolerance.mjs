/** Explore a zero-centered epsilon band and the tail of three standard sequences. */
import {h, replace} from '../../dom.mjs';

const labels = {reciprocal: '1/n', alternating_reciprocal: '(−1)ⁿ/n', alternating: '(−1)ⁿ'};
const ns = 'http://www.w3.org/2000/svg';
export function mount(host, spec) {
  const menu = h('select', {attrs: {'aria-label': 'Sequence'}}, ...Object.entries(labels).map(([value, text]) => h('option', {value, text})));
  menu.value = spec.params.preset;
  const tolerance = h('input', {type: 'range', min: 1, max: 100, step: 1, value: Math.round(spec.params.epsilon * 100),
    attrs: {'aria-label': 'Tolerance in hundredths'}});
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('class', 'lh-sim-svg'); svg.setAttribute('viewBox', '0 0 420 128');
  svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'Sequence terms and tolerance band around zero');
  const readout = h('output', {class: 'lh-sim-readout', attrs: {'aria-live': 'polite'}});
  const caption = h('p', {class: 'lh-small'});
  function mark(tag, attrs) {
    const node = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    svg.append(node);
  }
  function draw() {
    svg.replaceChildren();
    const hundredths = Number(tolerance.value), epsilon = hundredths / 100;
    tolerance.setAttribute('aria-valuetext', String(epsilon));
    const cutoff = Math.floor(100 / hundredths) + 1;
    const count = Math.max(16, cutoff + 4);
    const x = n => 12 + (n - 1) * 396 / (count - 1);
    const y = v => 64 - 54 * v;
    mark('rect', {x: 10, y: y(epsilon), width: 400, height: 108 * epsilon, fill: 'var(--lh-accent,#00775c)', opacity: .15});
    for (const t of [-epsilon, 0, epsilon]) mark('line', {x1: 10, x2: 410, y1: y(t), y2: y(t), stroke: 'currentColor', opacity: .45, 'stroke-dasharray': t ? '4 3' : 'none'});
    for (let n = 1; n <= count; n++) {
      const sign = n % 2 ? -1 : 1;
      const a = menu.value === 'reciprocal' ? 1 / n : menu.value === 'alternating' ? sign : sign / n;
      mark('circle', {cx: x(n), cy: y(a), r: count > 55 ? 1.7 : 3, fill: 'currentColor'});
    }
    if (menu.value === 'alternating') {
      readout.textContent = `ε = ${epsilon}. Every term is exactly 1 from zero, outside this open band. No N works.`;
      caption.textContent = 'The even terms stay at 1 and the odd terms at −1. The sequence has no single limit.';
    } else {
      mark('line', {x1: x(cutoff), x2: x(cutoff), y1: 7, y2: 118, stroke: 'var(--lh-accent,#00775c)', 'stroke-width': 2});
      readout.textContent = `ε = ${epsilon}. From N = ${cutoff} onward, every term is strictly inside the band.`;
      caption.textContent = `For every n ≥ ${cutoff}, the distance to zero is 1/n ≤ 1/${cutoff} < ${epsilon}. The vertical line marks N.`;
    }
  }
  menu.addEventListener('change', draw); tolerance.addEventListener('input', draw);
  replace(host, h('strong', {text: spec.title}), h('div', {class: 'lh-sim-controls'}, menu,
    h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Tolerance ε'}), tolerance)), svg, readout, caption);
  draw();
}
