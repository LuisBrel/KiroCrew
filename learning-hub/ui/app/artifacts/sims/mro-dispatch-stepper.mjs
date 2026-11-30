/** Interactive Python C3 MRO & super() method resolution stepper (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

function computeMro(byName, cname, memo = new Map()) {
  if (memo.has(cname)) return memo.get(cname);
  const cls = byName.get(cname);
  if (!cls || !cls.bases?.length) { memo.set(cname, [cname]); return [cname]; }
  const seqs = [...cls.bases.map(b => computeMro(byName, b, memo).slice()), cls.bases.slice()];
  const out = [cname];
  while (seqs.some(s => s.length)) {
    let cand = null;
    for (const seq of seqs) {
      if (!seq.length) continue;
      const head = seq[0];
      if (!seqs.some(other => other.indexOf(head) > 0)) { cand = head; break; }
    }
    if (!cand) return [cname];
    out.push(cand);
    for (const seq of seqs) if (seq[0] === cand) seq.shift();
  }
  memo.set(cname, out);
  return out;
}

export function mount(host, spec, {onWorksheet} = {}) {
  const classes = spec.params?.classes || [];
  const byName = new Map(classes.map(c => [c.name, c]));
  const orders = new Map();
  for (const c of classes) computeMro(byName, c.name, orders);
  let target = byName.has(spec.params?.target_class) ? spec.params.target_class : (classes[0]?.name || '');
  const methodName = spec.params?.method_name || 'run';
  let step = 0;

  const chainBox = h('div', {class: 'lh-sim-tile-row'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});
  const classBtns = classes.map(c => button(c.name, {
    cls: 'lh-btn-sm',
    onClick: () => { target = c.name; step = 0; draw(); },
  }));

  function draw() {
    classBtns.forEach((b, i) => b.setAttribute('aria-pressed', String(classes[i].name === target)));
    const declared = orders.get(target) || [];
    const mro = [...declared, 'object'];
    step = Math.max(0, Math.min(mro.length - 1, step));
    replace(chainBox, ...mro.map((cname, i) => {
      const root = i === declared.length;
      const hasM = !root && Boolean(byName.get(cname)?.methods?.includes(methodName));
      return h('div', {class: `lh-sim-tile${i === step ? ' is-accent' : ''}`},
        h('span', {class: 'lh-small', text: `MRO #${i + 1}`}),
        h('strong', {text: cname}),
        h('span', {class: 'lh-small', text: root ? 'Python root class' : hasM ? `defines .${methodName}()` : 'pass-through'}));
    }));
    const winner = declared.find(c => byName.get(c)?.methods?.includes(methodName));
    readout.textContent = `${target}.__mro__ = (${mro.join(' -> ')}) · ` + (winner
      ? `first match for .${methodName}(): ${winner}`
      : `None of the listed classes defines .${methodName}(). Lookup continues at built-in object.`);
  }

  const wsBtn = typeof onWorksheet === 'function' ? button('Run MRO in Worksheet', {
    cls: 'lh-btn-sm', icon: 'code',
    onClick: () => {
      // Each base has a shorter C3 order than any of its subclasses.
      const baseFirst = [...classes].sort((a, b) => orders.get(a.name).length - orders.get(b.name).length);
      const code = baseFirst.map(c => `class ${c.name}${c.bases?.length ? `(${c.bases.join(', ')})` : ''}:\n`
        + (c.methods?.length ? c.methods.map(m => `    def ${m}(self): return "${c.name}.${m}"`).join('\n') : '    pass')).join('\n\n')
        + `\n\nprint([cls.__name__ for cls in ${target}.__mro__])\n`;
      onWorksheet('python', code);
    },
  }) : null;

  draw();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'C3 MRO Stepper'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row'}, ...classBtns, button('Step', {cls: 'lh-btn-sm', primary: true, onClick: () => { step += 1; draw(); }}), wsBtn),
    chainBox, readout);
}
