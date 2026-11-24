/** Interactive Toulmin Argument-Evidence-Warrant-Rebuttal mapper (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

export function mount(host, spec, {onWorksheet} = {}) {
  const claim = spec.params?.claim || '';
  const warrant = spec.params?.warrant || '';
  const rebuttal = spec.params?.rebuttal || '';
  const evidence = (spec.params?.evidence || []).map(ev => ({...ev, active: true}));
  const lenses = Array.isArray(spec.params?.lenses) && spec.params.lenses.length ? spec.params.lenses : [];
  let lensIdx = 0;

  const listBox = h('ul', {class: 'lh-sim-ev-list'});
  const lensBox = h('p', {class: 'lh-small'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  const lensBtns = lenses.map((l, idx) => button(l.name, {
    cls: 'lh-btn-sm',
    onClick: () => { lensIdx = idx; draw(); },
  }));

  function draw() {
    lensBtns.forEach((b, i) => b.setAttribute('aria-pressed', String(i === lensIdx)));
    const activeEv = evidence.filter(e => e.active);
    const totalW = activeEv.reduce((n, e) => n + Number(e.strength || 1), 0);
    const maxW = evidence.reduce((n, e) => n + Number(e.strength || 1), 0) || 1;
    const pct = Math.round((totalW / maxW) * 100);
    replace(listBox, ...evidence.map(ev => {
      const btn = button(ev.active ? `Include (${ev.strength}/5)` : `Excluded`, {
        cls: 'lh-btn-sm',
        attrs: {'aria-pressed': String(ev.active)},
        onClick: () => { ev.active = !ev.active; draw(); },
      });
      return h('li', {class: `lh-sim-ev-item${ev.active ? '' : ' is-off'}`},
        h('div', null, h('span', {class: 'lh-badge', text: ev.source_type}), ' ', ev.text), btn);
    }));
    if (lenses[lensIdx]) lensBox.textContent = `${lenses[lensIdx].name} lens: ${lenses[lensIdx].note}`;
    readout.textContent = `Active evidence: ${activeEv.length}/${evidence.length} (${pct}% weight supporting warrant)`;
  }

  const wsBtn = typeof onWorksheet === 'function' ? button('Map in Scratchpad', {
    cls: 'lh-btn-sm', icon: 'note',
    onClick: () => onWorksheet('scratchpad', `Claim: ${claim}\n\nEvidence:\n${evidence.map(e => `- [${e.source_type}] ${e.text}`).join('\n')}\n\nWarrant: ${warrant}\nCounter-argument / Falsifier: ${rebuttal}\n\nYour synthesis:\n`),
  }) : null;

  draw();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Argument & Evidence Map'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-sim-toulmin'},
      h('div', {class: 'lh-sim-node'}, h('span', {class: 'lh-small', text: 'Claim'}), h('strong', {text: claim})),
      h('div', {class: 'lh-sim-node'}, h('span', {class: 'lh-small', text: 'Warrant'}), warrant),
      h('div', {class: 'lh-sim-node'}, h('span', {class: 'lh-small', text: 'Rebuttal / Limit'}), rebuttal)),
    listBox,
    lenses.length ? h('div', {class: 'lh-row'}, ...lensBtns, wsBtn) : (wsBtn ? h('div', {class: 'lh-row'}, wsBtn) : null),
    lenses.length ? lensBox : null,
    readout);
}
