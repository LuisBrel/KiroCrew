/** Interactive 4-Ears Message Decoder & Negotiation ZOPA/BATNA explorer (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};
const EAR_LABELS = [
  ['factual', 'Factual (Sachinhalt)'],
  ['self_revelation', 'Self-revelation'],
  ['relationship', 'Relationship'],
  ['appeal', 'Appeal'],
];

export function mount(host, spec, {onWorksheet} = {}) {
  const preset = spec.params?.preset === 'negotiation' ? 'negotiation' : 'four-ears';
  if (preset === 'negotiation') {
    const bMax = Number(spec.params?.buyer_max ?? 120), sMin = Number(spec.params?.seller_min ?? 90);
    const bBat = Number(spec.params?.buyer_batna ?? 130), sBat = Number(spec.params?.seller_batna ?? 85);
    const unit = spec.params?.unit || 'k EUR';
    let anchor = Number(spec.params?.anchor ?? (sMin + (bMax - sMin) * 0.7));
    const lo = Math.min(bMax, sMin, bBat, sBat, anchor) - 10;
    const hi = Math.max(bMax, sMin, bBat, sBat, anchor) + 10;
    const scale = v => 20 + ((v - lo) / Math.max(1, hi - lo)) * 380;
    const svg = svgEl('svg', {viewBox: '0 0 420 110', role: 'img', 'aria-label': spec.title, class: 'lh-sim-svg'});
    const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

    function drawNeg() {
      const zopa = bMax >= sMin;
      svg.replaceChildren(svgEl('line', {x1: 20, y1: 54, x2: 400, y2: 54, stroke: 'var(--lh-border)', 'stroke-width': '3'}));
      if (zopa) {
        const x1 = scale(sMin), x2 = scale(bMax);
        svg.appendChild(svgEl('rect', {x: x1, y: 42, width: Math.max(4, x2 - x1), height: 24, rx: 4, fill: 'color-mix(in srgb, var(--lh-success) 25%, var(--lh-card))', stroke: 'var(--lh-success)'}));
      }
      const mark = (v, label, color, y) => {
        const x = scale(v);
        svg.appendChild(svgEl('line', {x1: x, y1: 36, x2: x, y2: 72, stroke: color, 'stroke-width': '2'}));
        const t = svgEl('text', {x, y, 'text-anchor': 'middle', fill: color, 'font-size': '10.5', 'font-weight': '650'});
        t.textContent = `${label}: ${v.toFixed(0)}`;
        svg.appendChild(t);
      };
      mark(sMin, 'Seller min', 'var(--lh-text)', 26);
      mark(bMax, 'Buyer max', 'var(--lh-text)', 90);
      mark(anchor, 'Anchor', 'var(--lh-accent)', 26);
      readout.textContent = zopa
        ? `ZOPA = [${sMin} .. ${bMax}] ${unit} (width ${(bMax - sMin).toFixed(1)}) · BATNAs: seller ${sBat}, buyer ${bBat}`
        : `No positive ZOPA (seller min ${sMin} > buyer max ${bMax}) — walk away to BATNA (${sBat} / ${bBat}).`;
    }
    const slide = h('label', {class: 'lh-sim-slider'}, h('span', {text: `Opening anchor: ${anchor.toFixed(0)} ${unit}`}),
      Object.assign(h('input', {type: 'range', min: String(Math.round(lo + 5)), max: String(Math.round(hi - 5)), step: '1', value: String(anchor)}), {
        oninput: e => { anchor = Number(e.target.value); e.target.previousSibling.textContent = `Opening anchor: ${anchor.toFixed(0)} ${unit}`; drawNeg(); },
      }));
    drawNeg();
    replace(host,
      h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'BATNA & ZOPA'})),
      spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
      slide, svg, readout);
    return;
  }

  let activeEar = 'factual';
  const ears = spec.params?.ears || {};
  const earBox = h('div', {class: 'lh-sim-node'});
  const btns = EAR_LABELS.map(([k, lbl]) => button(lbl, {
    cls: 'lh-btn-sm',
    onClick: () => { activeEar = k; drawEar(); },
  }));
  function drawEar() {
    btns.forEach((b, i) => b.setAttribute('aria-pressed', String(EAR_LABELS[i][0] === activeEar)));
    const label = (EAR_LABELS.find(([k]) => k === activeEar) || EAR_LABELS[0])[1];
    replace(earBox, h('span', {class: 'lh-small', text: label}), h('strong', {text: ears[activeEar] || ''}));
  }
  const wsBtn = typeof onWorksheet === 'function' ? button('Reframe in Scratchpad', {
    cls: 'lh-btn-sm', icon: 'note',
    onClick: () => onWorksheet('scratchpad', `Original utterance: "${spec.params?.utterance || ''}"\n\nConstructive reframe:\n`),
  }) : null;
  drawEar();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: '4-Ears Decoder'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('p', {class: 'lh-small', text: `Utterance: "${spec.params?.utterance || ''}"`}),
    h('div', {class: 'lh-row'}, ...btns, wsBtn),
    earBox,
    spec.params?.reframe ? h('p', {class: 'lh-small', text: `Constructive reframe: "${spec.params.reframe}"`}) : null);
}
