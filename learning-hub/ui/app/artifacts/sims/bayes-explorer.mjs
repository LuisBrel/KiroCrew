/** Interactive Bayes' Theorem explorer (pure DOM/SVG, zero eval/innerHTML). */
import {h, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};

export function mount(host, spec) {
  let prior = Number(spec.params?.prior ?? 0.01);
  let sens = Number(spec.params?.sensitivity ?? 0.9);
  let fpr = Number(spec.params?.false_positive_rate ?? 0.1);
  const pop = Number(spec.params?.population ?? 1000);

  const svg = svgEl('svg', {viewBox: '0 0 420 110', role: 'img', 'aria-label': 'True and false positives among the positive results', class: 'lh-sim-svg'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout', attrs: {'aria-live': 'polite'}});
  const percent = new Intl.NumberFormat(undefined, {style: 'percent', maximumFractionDigits: 4});

  function slider(label, min, max, val, onChange) {
    const num = h('span', {class: 'lh-mono-num', text: percent.format(val)});
    const inp = h('input', {type: 'range', min, max, step: 'any', value: val,
      attrs: {'aria-label': label, 'aria-valuetext': num.textContent}});
    inp.addEventListener('input', () => {
      const v = Number(inp.value);
      num.textContent = percent.format(v);
      inp.setAttribute('aria-valuetext', num.textContent);
      onChange(v);
      draw();
    });
    return h('label', {class: 'lh-sim-slider'},
      h('span', {class: 'lh-row lh-between'}, h('span', {text: label}), num), inp);
  }

  function draw() {
    const sick = pop * prior;
    const healthy = pop - sick;
    const tp = sick * sens;
    const fp = healthy * fpr;
    const totalPos = tp + fp;
    const post = totalPos > 0 ? tp / totalPos : 0;

    svg.replaceChildren();
    svg.appendChild(svgEl('rect', {x: 0, y: 12, width: 420, height: 34, rx: 6, fill: 'var(--lh-soft)', stroke: 'var(--lh-border)'}));
    const tpW = totalPos > 0 ? (tp / totalPos) * 420 : 0;
    const fpW = Math.max(0, 420 - tpW);
    if (tpW > 0) svg.appendChild(svgEl('rect', {x: 0, y: 12, width: tpW, height: 34, rx: 6, fill: 'var(--lh-success)'}));
    if (fpW > 0) svg.appendChild(svgEl('rect', {x: tpW, y: 12, width: fpW, height: 34, rx: 6, fill: 'var(--lh-rust)'}));

    const t1 = svgEl('text', {x: 8, y: 72, fill: 'var(--lh-success)', 'font-size': '12', 'font-weight': '650'});
    t1.textContent = `True Positives: ${tp.toFixed(1)} / ${pop}`;
    const t2 = svgEl('text', {x: 215, y: 72, fill: 'var(--lh-rust)', 'font-size': '12', 'font-weight': '650'});
    t2.textContent = `False Positives: ${fp.toFixed(1)} / ${pop}`;
    const t3 = svgEl('text', {x: 8, y: 96, fill: 'var(--lh-text)', 'font-size': '13', 'font-weight': '700'});
    t3.textContent = `Posterior P(D | +) = ${(post * 100).toFixed(2)}%`;
    svg.append(t1, t2, t3);

    readout.textContent = `P(D|+) = ${tp.toFixed(1)} / (${tp.toFixed(1)} + ${fp.toFixed(1)}) = ${(post * 100).toFixed(2)}% (base pop ${pop})`;
  }

  const controls = h('div', {class: 'lh-sim-controls'},
    slider('Prior P(D)', 0.0001, 0.9999, prior, v => { prior = v; }),
    slider('Sensitivity P(+|D)', 0.01, 1, sens, v => { sens = v; }),
    slider('False positive P(+|healthy)', 0.0001, 0.99, fpr, v => { fpr = v; }),
  );
  draw();
  replace(
    host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Bayes Simulator'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    controls,
    svg,
    readout,
  );
}
