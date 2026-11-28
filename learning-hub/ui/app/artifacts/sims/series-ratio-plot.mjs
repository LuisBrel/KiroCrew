/** Interactive Infinite Series & Ratio Test plotter (preset-only, zero eval). */
import {h, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};

function computeTerm(preset, n, r, p) {
  if (preset === 'geometric') return Math.pow(r, n - 1);
  if (preset === 'harmonic') return 1 / n;
  if (preset === 'p_series') return 1 / Math.pow(n, p);
  if (preset === 'alternating') return Math.pow(-1, n - 1) / n;
  // factorial_ratio: (n^2 * r^n) / 3^n style or n * r^n
  return (n * n * Math.pow(r, n)) / Math.pow(3, n);
}

export function mount(host, spec) {
  let preset = spec.params?.preset || 'geometric';
  let r = Number(spec.params?.r ?? 0.5);
  let p = Number(spec.params?.p ?? 2.0);
  const nTerms = Number(spec.params?.n_terms ?? 16);

  const svg = svgEl('svg', {viewBox: '0 0 440 160', role: 'img', class: 'lh-sim-svg'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  const presetSel = h('select', {class: 'lh-sim-select', attrs: {'aria-label': 'Series preset'}},
    ...['geometric', 'harmonic', 'p_series', 'alternating', 'factorial_ratio'].map(id => {
      const opt = h('option', {value: id, text: id.replace('_', ' ')});
      if (id === preset) opt.selected = true;
      return opt;
    }));
  presetSel.addEventListener('change', () => { preset = presetSel.value; draw(); });

  const rVal = h('span', {class: 'lh-mono-num', text: r.toFixed(2)});
  const rInp = h('input', {type: 'range', min: '-2', max: '2', step: '0.05', value: String(r)});
  rInp.addEventListener('input', () => { r = Number(rInp.value); rVal.textContent = r.toFixed(2); draw(); });

  const pVal = h('span', {class: 'lh-mono-num', text: p.toFixed(2)});
  const pInp = h('input', {type: 'range', min: '0.5', max: '3.5', step: '0.25', value: String(p)});
  pInp.addEventListener('input', () => { p = Number(pInp.value); pVal.textContent = p.toFixed(2); draw(); });

  function draw() {
    const terms = [], partials = [];
    let acc = 0;
    for (let n = 1; n <= nTerms; n++) {
      const an = computeTerm(preset, n, r, p);
      acc += an;
      terms.push(an);
      partials.push(acc);
    }
    const vals = [...terms, ...partials, 0].filter(Number.isFinite);
    const minV = Math.min(...vals), maxV = Math.max(...vals);
    const span = Math.max(1e-6, maxV - minV);
    const mapX = i => 30 + (i / Math.max(1, nTerms - 1)) * 390;
    const mapY = v => 140 - ((v - minV) / span) * 120;

    svg.replaceChildren();
    const zeroY = mapY(0);
    svg.appendChild(svgEl('line', {x1: 24, y1: zeroY, x2: 430, y2: zeroY, stroke: 'var(--lh-border)', 'stroke-width': '1.2'}));
    const pts = partials.map((v, i) => `${mapX(i).toFixed(1)},${mapY(v).toFixed(1)}`).join(' ');
    svg.appendChild(svgEl('polyline', {fill: 'none', stroke: 'var(--lh-focus)', 'stroke-width': '2.2', points: pts}));
    terms.forEach((v, i) => {
      svg.appendChild(svgEl('circle', {cx: mapX(i).toFixed(1), cy: mapY(v).toFixed(1), r: '3.2', fill: 'var(--lh-rust)'}));
    });

    const aLast = terms.at(-1), aPrev = terms.at(-2);
    const ratio = aPrev === undefined ? 'Ratio requires two terms' :
      `|a_${nTerms}/a_${nTerms - 1}| = ${aPrev === 0 ? 'undefined' : Math.abs(aLast / aPrev).toFixed(3)}`;
    readout.textContent = `S_${nTerms} = ${acc.toFixed(4)} | a_${nTerms} = ${aLast.toFixed(4)} | ${ratio} (Red: a_n, Blue: S_n)`;
  }

  draw();
  replace(
    host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Series Plot'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-sim-controls'},
      h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Preset'}), presetSel),
      h('label', {class: 'lh-sim-slider'}, h('span', {class: 'lh-row lh-between'}, h('span', {text: 'r'}), rVal), rInp),
      h('label', {class: 'lh-sim-slider'}, h('span', {class: 'lh-row lh-between'}, h('span', {text: 'p'}), pVal), pInp),
    ),
    svg,
    readout,
  );
}
