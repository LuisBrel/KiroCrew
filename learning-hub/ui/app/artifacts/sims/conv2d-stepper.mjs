/** Interactive 2D Convolution stepper (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

export function mount(host, spec) {
  const rawIn = spec.params?.input || [[10, 10, 0, 0], [10, 10, 0, 0], [10, 10, 0, 0], [10, 10, 0, 0]];
  const ker = spec.params?.kernel || [[1, 0, -1], [1, 0, -1], [1, 0, -1]];
  const stride = Number(spec.params?.stride ?? 1);
  const pad = Number(spec.params?.padding ?? 0);

  const H = rawIn.length, W = rawIn[0].length;
  const kH = ker.length, kW = ker[0].length;
  const padded = Array.from({length: H + 2 * pad}, (_, r) =>
    Array.from({length: W + 2 * pad}, (_, c) => {
      const ir = r - pad, ic = c - pad;
      return (ir >= 0 && ir < H && ic >= 0 && ic < W) ? rawIn[ir][ic] : 0;
    }));
  const outH = Math.floor((padded.length - kH) / stride) + 1;
  const outW = Math.floor((padded[0].length - kW) / stride) + 1;
  const positions = [];
  for (let r = 0; r < outH; r++) for (let c = 0; c < outW; c++) positions.push([r, c]);
  let stepIdx = 0;

  const gridWrap = h('div', {class: 'lh-sim-conv-grids'});
  const mathLine = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  function cellVal(r, c) {
    let sum = 0;
    for (let kr = 0; kr < kH; kr++) for (let kc = 0; kc < kW; kc++) {
      sum += padded[r * stride + kr][c * stride + kc] * ker[kr][kc];
    }
    return sum;
  }

  function draw() {
    const [or, oc] = positions[stepIdx] || [0, 0];
    const r0 = or * stride, c0 = oc * stride;
    const terms = [];
    let total = 0;
    for (let kr = 0; kr < kH; kr++) for (let kc = 0; kc < kW; kc++) {
      const iv = padded[r0 + kr][c0 + kc], kv = ker[kr][kc];
      total += iv * kv;
      if (terms.length < 9) terms.push(`(${iv}×${kv})`);
    }
    const inTable = h('table', {class: 'lh-sim-matrix'},
      ...padded.map((row, r) => h('tr', null,
        ...row.map((val, c) => {
          const active = r >= r0 && r < r0 + kH && c >= c0 && c < c0 + kW;
          return h('td', {class: active ? 'is-active' : '', text: String(val)});
        }))));
    const kerTable = h('table', {class: 'lh-sim-matrix'},
      ...ker.map(row => h('tr', null, ...row.map(v => h('td', {text: String(v)})))));
    const outTable = h('table', {class: 'lh-sim-matrix'},
      ...Array.from({length: outH}, (_, r) => h('tr', null,
        ...Array.from({length: outW}, (_, c) => {
          const active = r === or && c === oc;
          return h('td', {
            class: active ? 'is-active' : '',
            text: String(cellVal(r, c)),
            onClick: () => { stepIdx = r * outW + c; draw(); },
          });
        }))));

    replace(
      gridWrap,
      h('div', null, h('p', {class: 'lh-small', text: pad ? 'Padded Input' : 'Input'}), inTable),
      h('div', null, h('p', {class: 'lh-small', text: 'Kernel'}), kerTable),
      h('div', null, h('p', {class: 'lh-small', text: 'Output (click cell)'}), outTable),
    );
    mathLine.textContent = `Out ${outH}×${outW} = ⌊(${H}-${kH}+2·${pad})/${stride}⌋+1 | Out[${or},${oc}] = ${terms.join(' + ')} = ${total}  (step ${stepIdx + 1}/${positions.length})`;
  }

  const prevBtn = button('Prev', {cls: 'lh-btn-sm', onClick: () => { stepIdx = (stepIdx - 1 + positions.length) % positions.length; draw(); }});
  const nextBtn = button('Next step', {cls: 'lh-btn-sm', primary: true, onClick: () => { stepIdx = (stepIdx + 1) % positions.length; draw(); }});
  draw();
  replace(
    host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Conv2D Stepper'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row'}, prevBtn, nextBtn),
    gridWrap,
    mathLine,
  );
}
