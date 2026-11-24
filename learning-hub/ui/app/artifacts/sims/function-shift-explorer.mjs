/** Interactive Cartesian Plane & Function Shift Explorer f(a+h) (pure DOM/SVG). */
import {h, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};

const PRESETS = {
  quadratic: {label: 'x² - 2', fn: x => x * x - 2, domain: '(-∞, ∞)', range: 'y ≥ -2'},
  linear: {label: '2x + 1', fn: x => 2 * x + 1, domain: '(-∞, ∞)', range: '(-∞, ∞)'},
  sqrt_shift: {label: '√(x + 3)', fn: x => (x + 3 >= 0 ? Math.sqrt(x + 3) : NaN), domain: '[-3, ∞)', range: 'y ≥ 0'},
};

function quadrant(x, y) {
  if (x > 0 && y > 0) return 'Quadrant I';
  if (x < 0 && y > 0) return 'Quadrant II';
  if (x < 0 && y < 0) return 'Quadrant III';
  if (x > 0 && y < 0) return 'Quadrant IV';
  return 'Axis';
}

export function mount(host, spec) {
  let preset = PRESETS[spec.params?.preset] ? spec.params.preset : 'quadratic';
  let a = Number(spec.params?.a ?? 1.0);
  let hStep = Number(spec.params?.h ?? 1.5);

  const svg = svgEl('svg', {viewBox: '0 0 420 220', role: 'img', class: 'lh-sim-svg'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  const presetBtns = Object.entries(PRESETS).map(([id, info]) => {
    const btn = h('button', {type: 'button', class: 'lh-btn lh-btn-sm', text: info.label, attrs: {'aria-pressed': String(id === preset)}});
    btn.addEventListener('click', () => {
      preset = id;
      presetBtns.forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
      draw();
    });
    return btn;
  });

  const aVal = h('span', {class: 'lh-mono-num', text: a.toFixed(1)});
  const aInp = h('input', {type: 'range', min: '-3', max: '3', step: '0.5', value: String(a)});
  aInp.addEventListener('input', () => { a = Number(aInp.value); aVal.textContent = a.toFixed(1); draw(); });

  const hVal = h('span', {class: 'lh-mono-num', text: hStep.toFixed(1)});
  const hInp = h('input', {type: 'range', min: '-2.5', max: '2.5', step: '0.5', value: String(hStep)});
  hInp.addEventListener('input', () => { hStep = Number(hInp.value); hVal.textContent = hStep.toFixed(1); draw(); });

  function draw() {
    const info = PRESETS[preset];
    const mapX = x => 210 + x * 32;
    const mapY = y => 115 - y * 14;

    svg.replaceChildren();
    svg.appendChild(svgEl('line', {x1: 20, y1: 115, x2: 400, y2: 115, stroke: 'var(--lh-border)', 'stroke-width': '1.4'}));
    svg.appendChild(svgEl('line', {x1: 210, y1: 10, x2: 210, y2: 210, stroke: 'var(--lh-border)', 'stroke-width': '1.4'}));

    const pts = [];
    for (let x = -5.5; x <= 5.5; x += 0.2) {
      const y = info.fn(x);
      if (Number.isFinite(y) && y >= -7 && y <= 8) pts.push(`${mapX(x).toFixed(1)},${mapY(y).toFixed(1)}`);
    }
    if (pts.length > 1) svg.appendChild(svgEl('polyline', {fill: 'none', stroke: 'var(--lh-focus)', 'stroke-width': '2.4', points: pts.join(' ')}));

    const fa = info.fn(a), fah = info.fn(a + hStep);
    if (Number.isFinite(fa)) {
      svg.appendChild(svgEl('circle', {cx: mapX(a), cy: mapY(fa), r: '5', fill: 'var(--lh-success)'}));
      const la = svgEl('text', {x: mapX(a) + 7, y: mapY(fa) - 6, fill: 'var(--lh-success)', 'font-size': '11', 'font-weight': '700'});
      la.textContent = `A(${a.toFixed(1)}, ${fa.toFixed(2)})`;
      svg.appendChild(la);
    }
    if (Number.isFinite(fah)) {
      svg.appendChild(svgEl('circle', {cx: mapX(a + hStep), cy: mapY(fah), r: '5', fill: 'var(--lh-rust)'}));
      const lb = svgEl('text', {x: mapX(a + hStep) + 7, y: mapY(fah) - 6, fill: 'var(--lh-rust)', 'font-size': '11', 'font-weight': '700'});
      lb.textContent = `B(${(a + hStep).toFixed(1)}, ${fah.toFixed(2)})`;
      svg.appendChild(lb);
    }
    const dy = Number.isFinite(fa) && Number.isFinite(fah) ? (fah - fa).toFixed(2) : 'undef';
    readout.textContent = `f(${a.toFixed(1)})=${Number.isFinite(fa) ? fa.toFixed(2) : 'undef'} (${Number.isFinite(fa) ? quadrant(a, fa) : '-'}) | Δy=${dy} | Domain: ${info.domain} · Range: ${info.range}`;
  }

  draw();
  replace(
    host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Function Explorer'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row'}, ...presetBtns),
    h('div', {class: 'lh-sim-controls'},
      h('label', {class: 'lh-sim-slider'}, h('span', {class: 'lh-row lh-between'}, h('span', {text: 'a'}), aVal), aInp),
      h('label', {class: 'lh-sim-slider'}, h('span', {class: 'lh-row lh-between'}, h('span', {text: 'h'}), hVal), hInp),
    ),
    svg,
    readout,
  );
}
