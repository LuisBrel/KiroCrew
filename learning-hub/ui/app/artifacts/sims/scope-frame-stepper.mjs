/** Interactive Python LEGB / Closure / OOP frame stepper (pure DOM, zero eval). */
import {h, button, replace} from '../../dom.mjs';

const fmtVal = (v) => (typeof v === 'object' && v !== null ? JSON.stringify(v) : String(v));

export function mount(host, spec, {onWorksheet} = {}) {
  const frames = Array.isArray(spec?.params?.frames) ? spec.params.frames : [];
  const code = spec?.params?.code || '';
  if (!frames.length) return;
  let stepIdx = 0;

  const codePre = code ? h('pre', {class: 'md-code lh-sim-code'}, h('code', {text: code})) : null;
  const stepWrap = h('div', {class: 'lh-sim-join-out'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  const prevBtn = button('Prev', {cls: 'lh-btn-sm', onClick: () => { stepIdx = (stepIdx - 1 + frames.length) % frames.length; draw(); }});
  const nextBtn = button('Next step', {cls: 'lh-btn-sm', primary: true, onClick: () => { stepIdx = (stepIdx + 1) % frames.length; draw(); }});
  const stepBtns = frames.map((fr, idx) => button(`${idx + 1}. ${fr.label || `Step ${idx + 1}`}`, {
    cls: 'lh-btn-sm',
    onClick: () => { stepIdx = idx; draw(); },
  }));

  const wsCode = spec.worksheet_seed?.code || code;
  const wsBtn = typeof onWorksheet === 'function' && wsCode ? button('Open in Worksheet', {
    cls: 'lh-btn-sm',
    icon: 'code',
    onClick: () => onWorksheet('python', wsCode),
  }) : null;

  function draw() {
    stepBtns.forEach((b, i) => b.setAttribute('aria-pressed', String(i === stepIdx)));
    const cur = frames[stepIdx] || frames[0];
    const scopeName = String(cur.scope || 'local');
    const frameLabel = cur.label || `Step ${stepIdx + 1}`;
    const vars = Object.entries(cur.vars || {});
    const tbl = h('table', {class: 'lh-sim-matrix'},
      h('thead', null, h('tr', null, h('th', {text: 'Name'}), h('th', {text: 'Bound Value'}))),
      h('tbody', null, ...(vars.length
        ? vars.map(([k, v]) => h('tr', null, h('td', {text: k}), h('td', {class: 'is-active', text: fmtVal(v)})))
        : [h('tr', null, h('td', {class: 'is-null', text: '(empty)'}), h('td', {class: 'is-null', text: '—'}))])));
    const scopeLine = h('div', {class: 'lh-row'},
      h('strong', {text: frameLabel}),
      h('span', {class: 'lh-badge', text: `Scope · ${scopeName.toUpperCase()}`}));
    replace(stepWrap, scopeLine, tbl, cur.note ? h('p', {class: 'lh-small', text: cur.note}) : null);
    readout.textContent = `Frame ${stepIdx + 1}/${frames.length} · ${frameLabel} [${scopeName}]`;
  }

  draw();
  replace(
    host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Scope Frame Stepper'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    codePre,
    h('div', {class: 'lh-row'}, prevBtn, nextBtn, ...stepBtns, wsBtn),
    stepWrap,
    readout,
  );
}
