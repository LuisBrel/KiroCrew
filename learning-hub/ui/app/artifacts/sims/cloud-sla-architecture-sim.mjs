/** Interactive Cloud SLA and scaling saturation calculator (pure DOM/SVG). */
import {h, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};

export function mount(host, spec) {
  const preset = spec.params?.preset === 'scaling' ? 'scaling' : 'availability';
  const svg = svgEl('svg', {viewBox: '0 0 420 140', role: 'img', 'aria-label': spec.title, class: 'lh-sim-svg'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  if (preset === 'scaling') {
    let rps = Number(spec.params?.rps ?? 1200);
    const cap = Number(spec.params?.node_capacity ?? 400);
    let nodes = Number(spec.params?.nodes ?? 4);
    const ucost = Number(spec.params?.unit_cost ?? 40);

    function drawScale() {
      const totalCap = nodes * cap;
      const rho = Math.min(1.5, rps / totalCap);
      const latMs = rho >= 0.99 ? 999 : 25 / (1 - rho);
      const barW = Math.min(360, rho * 280);
      svg.replaceChildren(
        svgEl('rect', {x: 30, y: 26, width: 360, height: 26, rx: 5, fill: 'var(--lh-soft)', stroke: 'var(--lh-border)'}),
        svgEl('rect', {x: 30, y: 26, width: barW, height: 26, rx: 5, fill: rho >= 0.8 ? 'var(--lh-rust)' : 'var(--lh-success)'}),
        svgEl('line', {x1: 30 + 280 * 0.8, y1: 18, x2: 30 + 280 * 0.8, y2: 60, stroke: 'var(--lh-text)', 'stroke-dasharray': '3,3'}));
      const t1 = svgEl('text', {x: 30, y: 86, fill: 'var(--lh-text)', 'font-size': '12', 'font-weight': '650'});
      t1.textContent = `Utilization ρ = ${(rho * 100).toFixed(1)}% · Queued Latency ≈ ${latMs >= 999 ? '∞ (saturated)' : latMs.toFixed(1) + ' ms'}`;
      const t2 = svgEl('text', {x: 30, y: 112, fill: 'var(--lh-muted)', 'font-size': '12'});
      t2.textContent = `${nodes} nodes × ${cap} rps = ${totalCap} rps capacity · Est. cost: $${(nodes * ucost).toFixed(0)}/mo`;
      svg.append(t1, t2);
      readout.textContent = `ρ=${(rho * 100).toFixed(1)}% (safe threshold ≤80%) · ${nodes} active nodes`;
    }

    const rpsSlide = h('label', {class: 'lh-sim-slider'}, h('span', {text: `Traffic: ${rps} rps`}),
      Object.assign(h('input', {type: 'range', min: '100', max: String(Math.max(4000, cap * 16)), step: '50', value: String(rps)}), {
        oninput: e => { rps = Number(e.target.value); e.target.previousSibling.textContent = `Traffic: ${rps} rps`; drawScale(); },
      }));
    const nSlide = h('label', {class: 'lh-sim-slider'}, h('span', {text: `Replicas: ${nodes}`}),
      Object.assign(h('input', {type: 'range', min: '1', max: '16', step: '1', value: String(nodes)}), {
        oninput: e => { nodes = Number(e.target.value); e.target.previousSibling.textContent = `Replicas: ${nodes}`; drawScale(); },
      }));
    drawScale();
    replace(host,
      h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Cloud Scaling & Queue'})),
      spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
      h('div', {class: 'lh-sim-controls'}, rpsSlide, nSlide), svg, readout);
    return;
  }

  const tiers = (spec.params?.tiers || [{name: 'Gateway', sla: 0.999, replicas: 2}]).map(t => ({...t}));
  const topology = spec.params?.topology ?? 'series';
  const parallelStart = {parallel: 0, hybrid: 1}[topology] ?? tiers.length;
  const rowHeight = 36, scaleY = tiers.length * rowHeight + 15;
  svg.setAttribute('viewBox', `0 0 420 ${scaleY + 7}`);
  function drawSla() {
    let requiredAvailability = 1, allAlternativesFail = 1;
    svg.replaceChildren();
    tiers.forEach((t, i) => {
      const failure = (1 - t.sla) ** t.replicas;
      const aTier = 1 - failure;
      if (i < parallelStart) requiredAvailability *= aTier;
      else allAlternativesFail *= failure;
      const y = 4 + i * rowHeight;
      const left = 8, trackWidth = 404;
      const width = Math.max(0, Math.min(trackWidth, (aTier - 0.90) * 10 * trackWidth));
      const name = svgEl('text', {x: left, y: y + 12, fill: 'var(--lh-text)', 'font-size': '13'});
      name.textContent = `${t.name} (×${t.replicas})`;
      const pct = svgEl('text', {x: left + trackWidth, y: y + 12, fill: 'var(--lh-text)',
        'text-anchor': 'end', 'font-size': '13', 'font-weight': '650'});
      pct.textContent = `${(aTier * 100).toFixed(4)}%`;
      svg.append(name, pct,
        svgEl('rect', {x: left, y: y + 17, width: trackWidth, height: 9, rx: 3, fill: 'var(--lh-soft)', stroke: 'var(--lh-border)'}),
        svgEl('rect', {x: left, y: y + 17, width, height: 9, rx: 3, fill: 'var(--lh-success)'}));
    });
    for (const [x, anchor, text] of [[8, 'start', '90%'], [210, 'middle', '95%'], [412, 'end', '100%']]) {
      const tick = svgEl('text', {x, y: scaleY, 'text-anchor': anchor, fill: 'var(--lh-muted)', 'font-size': '12'});
      tick.textContent = text;
      svg.append(tick);
    }
    svg.setAttribute('aria-label', tiers.map(t =>
      `${t.name}: ${((1 - (1 - t.sla) ** t.replicas) * 100).toFixed(4)}%`).join(', ') + '. Bar scale 90% to 100%.');
    const sys = parallelStart < tiers.length ? requiredAvailability * (1 - allAlternativesFail) : requiredAvailability;
    const downMinYr = (1 - sys) * 365 * 24 * 60;
    readout.textContent = `End-to-end SLA = ${(sys * 100).toFixed(4)}% · Expected downtime ≈ ${downMinYr.toFixed(1)} min/year`;
  }

  const sliders = h('div', {class: 'lh-sim-controls'}, tiers.map(t => h('label', {class: 'lh-sim-slider'},
    h('span', {text: `${t.name} replicas: ${t.replicas} (base ${(t.sla * 100).toFixed(2)}%)`}),
    Object.assign(h('input', {type: 'range', min: '1', max: '6', step: '1', value: String(t.replicas)}), {
      oninput: e => { t.replicas = Number(e.target.value); e.target.previousSibling.textContent = `${t.name} replicas: ${t.replicas} (base ${(t.sla * 100).toFixed(2)}%)`; drawSla(); },
    }))));
  drawSla();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Cloud SLA Explorer'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    topology === 'hybrid' && tiers.length > 1 ? h('p', {class: 'lh-small', text: 'The first tier is required. Any one of the remaining tiers can serve the request.'}) : null,
    sliders, svg, readout);
}
