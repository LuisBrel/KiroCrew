/** Interactive Normal/t Confidence Interval & Rejection Region explorer (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};
const Z_TWO = {0.1: 1.645, 0.05: 1.96, 0.01: 2.576};
const Z_ONE = {0.1: 1.282, 0.05: 1.645, 0.01: 2.326};

export function mount(host, spec) {
  const mean = Number(spec.params?.mean ?? 0), sd = Number(spec.params?.sd ?? 1);
  let n = Number(spec.params?.n ?? 30);
  let alpha = Number(spec.params?.alpha ?? 0.05);
  let tails = spec.params?.tails || 'two';
  const preset = spec.params?.preset || 'normal_ci';

  const svg = svgEl('svg', {viewBox: '0 0 420 140', role: 'img', 'aria-label': spec.title, class: 'lh-sim-svg'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});
  const alphaBtns = [0.1, 0.05, 0.01].map(a => button(`α=${a}`, {
    cls: 'lh-btn-sm',
    onClick: () => { alpha = a; draw(); },
  }));
  const tailBtns = ['two', 'left', 'right'].map(t => button(t === 'two' ? 'Two-tailed' : (t === 'left' ? 'Left tail' : 'Right tail'), {
    cls: 'lh-btn-sm',
    onClick: () => { tails = t; draw(); },
  }));

  function critVal() {
    const base = tails === 'two' ? (Z_TWO[alpha] || 1.96) : (Z_ONE[alpha] || 1.645);
    return preset === 't_test' ? base * (1 + 1.2 / Math.max(2, n - 1)) : base;
  }

  function draw() {
    alphaBtns.forEach((b, i) => b.setAttribute('aria-pressed', String([0.1, 0.05, 0.01][i] === alpha)));
    tailBtns.forEach((b, i) => b.setAttribute('aria-pressed', String(['two', 'left', 'right'][i] === tails)));
    const crit = critVal();
    const se = sd / Math.sqrt(n);
    const margin = crit * se;
    const pts = [];
    for (let x = -3.4; x <= 3.45; x += 0.15) {
      const px = 210 + (x / 3.5) * 185;
      const py = 112 - Math.exp(-0.5 * x * x) * 86;
      pts.push(`${px.toFixed(1)},${py.toFixed(1)}`);
    }
    svg.replaceChildren(
      svgEl('polyline', {points: pts.join(' '), fill: 'none', stroke: 'var(--lh-accent)', 'stroke-width': '2.2'}),
      svgEl('line', {x1: 20, y1: 112, x2: 400, y2: 112, stroke: 'var(--lh-border)'}));
    const drawCut = z => {
      const cx = 210 + Math.max(-3.3, Math.min(3.3, z)) / 3.5 * 185;
      svg.appendChild(svgEl('line', {x1: cx, y1: 24, x2: cx, y2: 112, stroke: 'var(--lh-rust)', 'stroke-dasharray': '3,3', 'stroke-width': '1.8'}));
    };
    if (tails === 'two' || tails === 'left') drawCut(-crit);
    if (tails === 'two' || tails === 'right') drawCut(crit);
    const lbl = svgEl('text', {x: 210, y: 132, 'text-anchor': 'middle', fill: 'var(--lh-text)', 'font-size': '11.5', 'font-weight': '650'});
    lbl.textContent = `${preset === 't_test' ? 't*' : 'z*'} = ±${crit.toFixed(3)} · CI: [${(mean - margin).toFixed(3)}, ${(mean + margin).toFixed(3)}]`;
    svg.appendChild(lbl);
    readout.textContent = `SE = ${se.toFixed(4)} (s=${sd}, n=${n}) · Margin = ±${margin.toFixed(4)} at α=${alpha}`;
  }

  const nSlide = h('label', {class: 'lh-sim-slider'}, h('span', {text: `Sample size n = ${n}`}),
    Object.assign(h('input', {type: 'range', min: '2', max: '200', step: '1', value: String(n)}), {
      oninput: e => { n = Number(e.target.value); e.target.previousSibling.textContent = `Sample size n = ${n}`; draw(); },
    }));
  draw();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Distribution & CI'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-sim-controls'}, nSlide, h('div', {class: 'lh-row'}, ...alphaBtns, ...tailBtns)),
    svg, readout);
}
