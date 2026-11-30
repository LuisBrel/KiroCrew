/** Interactive Graph Search (BFS/DFS/UCS/Greedy/A*) & MDP Value Iteration stepper (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};
const DIRS = [[-1, 0, '↑'], [0, 1, '→'], [1, 0, '↓'], [0, -1, '←']];

export function mount(host, spec) {
  const mode = spec.params?.mode === 'mdp' ? 'mdp' : 'search';
  const svg = svgEl('svg', {viewBox: '0 0 360 220', role: 'img', 'aria-label': spec.title, class: 'lh-sim-svg'});
  const readout = h('p', {class: 'lh-small lh-mono-num lh-sim-readout'});

  if (mode === 'mdp') {
    const rows = Number(spec.params?.rows ?? 3), cols = Number(spec.params?.cols ?? 4);
    let gamma = Number(spec.params?.gamma ?? 0.9);
    let stepR = Number(spec.params?.step_reward ?? -0.04);
    let iters = spec.params?.step ?? 6;
    const termMap = new Map((spec.params?.terminals || [{r: 0, c: 3, reward: 1}, {r: 1, c: 3, reward: -1}])
      .map(t => [`${t.r},${t.c}`, Number(t.reward)]));

    function solveMdp() {
      let V = Array.from({length: rows}, (_, r) => Array.from({length: cols}, (_, c) => termMap.get(`${r},${c}`) ?? 0));
      let P = Array.from({length: rows}, () => Array(cols).fill('·'));
      for (let it = 0; it < iters; it++) {
        const nextV = Array.from({length: rows}, (_, r) => Array.from({length: cols}, (_, c) => {
          if (termMap.has(`${r},${c}`)) return termMap.get(`${r},${c}`);
          let best = -Infinity, sym = '·';
          for (const [dr, dc, arrow] of DIRS) {
            const nr = Math.max(0, Math.min(rows - 1, r + dr));
            const nc = Math.max(0, Math.min(cols - 1, c + dc));
            const q = stepR + gamma * (0.8 * V[nr][nc] + 0.2 * V[r][c]);
            if (q > best) { best = q; sym = arrow; }
          }
          P[r][c] = sym;
          return best;
        }));
        V = nextV;
      }
      return {V, P};
    }

    function drawMdp() {
      const {V, P} = solveMdp();
      const cw = 320 / cols, ch = 190 / rows;
      svg.replaceChildren();
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const x = 20 + c * cw, y = 15 + r * ch;
          const tVal = termMap.get(`${r},${c}`);
          const fill = tVal === undefined ? 'var(--lh-card)' : (tVal >= 0 ? 'var(--lh-soft)' : 'color-mix(in srgb, var(--lh-rust) 15%, var(--lh-card))');
          svg.appendChild(svgEl('rect', {x, y, width: cw - 4, height: ch - 4, rx: 6, fill, stroke: tVal !== undefined ? 'var(--lh-focus)' : 'var(--lh-border)'}));
          const txt = svgEl('text', {x: x + (cw - 4) / 2, y: y + (ch - 4) / 2 + 4, 'text-anchor': 'middle', fill: 'var(--lh-text)', 'font-size': '12', 'font-weight': '650'});
          txt.textContent = tVal !== undefined ? `${tVal >= 0 ? '+' : ''}${tVal.toFixed(1)}` : `${P[r][c]} ${V[r][c].toFixed(2)}`;
          svg.appendChild(txt);
        }
      }
      readout.textContent = `MDP Value Iteration: k=${iters}, γ=${gamma.toFixed(2)}, step=${stepR.toFixed(2)}`;
    }
    const gSlide = h('label', {class: 'lh-sim-slider'}, h('span', {text: `Discount γ = ${gamma.toFixed(2)}`}),
      Object.assign(h('input', {type: 'range', min: '0.1', max: '0.99', step: '0.01', value: String(gamma)}), {
        oninput: e => { gamma = Number(e.target.value); e.target.previousSibling.textContent = `Discount γ = ${gamma.toFixed(2)}`; drawMdp(); },
      }));
    const kSlide = h('label', {class: 'lh-sim-slider'}, h('span', {text: `Iterations k = ${iters}`}),
      Object.assign(h('input', {type: 'range', min: '0', max: '20', step: '1', value: String(iters)}), {
        oninput: e => { iters = Number(e.target.value); e.target.previousSibling.textContent = `Iterations k = ${iters}`; drawMdp(); },
      }));
    drawMdp();
    replace(host,
      h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'MDP Value Iteration'})),
      spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
      h('div', {class: 'lh-sim-controls'}, gSlide, kSlide), svg, readout);
    return;
  }

  let algo = spec.params?.algorithm || 'astar';
  const grid = spec.params?.grid || [[0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 0, 0]];
  const start = spec.params?.start || [0, 0];
  const goal = spec.params?.goal || [grid.length - 1, grid[0].length - 1];
  const savedStep = spec.params?.step;
  // Saved steps indexed the expansion snapshots. BFS now has a frame before them.
  let stepIdx = savedStep === undefined ? 0 : savedStep + (algo === 'bfs' ? 1 : 0);

  function traceSearch() {
    const rows = grid.length, cols = grid[0].length, hFn = (r, c) => Math.abs(r - goal[0]) + Math.abs(c - goal[1]);
    const pq = [{r: start[0], c: start[1], g: 0, h: hFn(start[0], start[1]), path: [start]}];
    const bfs = algo === 'bfs';
    const discovered = bfs ? new Set([start.join(',')]) : null;
    const visited = new Set(), states = [];
    function snapshot(current, path, g) {
      states.push({cur: current, visited: new Set(visited), frontier: pq.map(n => `${n.r},${n.c}`), path, g});
    }
    if (bfs) snapshot('', [start], 0);
    while (pq.length && visited.size < 36) {
      if (algo === 'ucs') pq.sort((a, b) => a.g - b.g);
      else if (algo === 'greedy') pq.sort((a, b) => a.h - b.h);
      else if (algo === 'astar') pq.sort((a, b) => (a.g + a.h) - (b.g + b.h));
      const cur = algo === 'dfs' ? pq.pop() : pq.shift();
      const key = `${cur.r},${cur.c}`;
      if (visited.has(key)) continue;
      visited.add(key);
      if (!bfs) snapshot(key, cur.path, cur.g);
      if (cur.r === goal[0] && cur.c === goal[1]) {
        if (bfs) snapshot(key, cur.path, cur.g);
        break;
      }
      for (const [dr, dc] of DIRS) {
        const nr = cur.r + dr, nc = cur.c + dc;
        const next = `${nr},${nc}`;
        if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && grid[nr][nc] === 0
            && !visited.has(next) && !discovered?.has(next)) {
          pq.push({r: nr, c: nc, g: cur.g + 1, h: hFn(nr, nc), path: [...cur.path, [nr, nc]]});
          discovered?.add(next);
        }
      }
      if (bfs) snapshot(key, cur.path, cur.g);
    }
    return states;
  }

  const algos = ['bfs', 'dfs', 'ucs', 'greedy', 'astar'];
  const algoBtns = algos.map(a => button(a.toUpperCase(), {
    cls: 'lh-btn-sm',
    onClick: () => { algo = a; stepIdx = 0; drawSearch(); },
  }));

  function drawSearch() {
    algoBtns.forEach((b, i) => b.setAttribute('aria-pressed', String(algos[i] === algo)));
    const states = traceSearch();
    stepIdx = Math.max(0, Math.min(states.length - 1, stepIdx));
    const st = states[stepIdx] || {visited: new Set(), frontier: [], path: [], cur: ''};
    const pathSet = new Set(st.path.map(([r, c]) => `${r},${c}`));
    const rows = grid.length, cols = grid[0].length, cw = 320 / cols, ch = 186 / rows;
    svg.replaceChildren();
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const k = `${r},${c}`, x = 20 + c * cw, y = 15 + r * ch;
        let fill = 'var(--lh-card)';
        if (grid[r][c] === 1) fill = 'var(--lh-border)';
        else if (pathSet.has(k)) fill = 'var(--lh-soft)';
        else if (st.visited.has(k)) fill = 'color-mix(in srgb, var(--lh-accent) 12%, var(--lh-card))';
        const rect = svgEl('rect', {x, y, width: cw - 4, height: ch - 4, rx: 5, fill, stroke: k === st.cur ? 'var(--lh-focus)' : 'var(--lh-border)', 'stroke-width': k === st.cur ? '2.5' : '1'});
        svg.appendChild(rect);
        const tag = k === `${start[0]},${start[1]}` ? 'S' : k === `${goal[0]},${goal[1]}` ? 'G' : grid[r][c] === 1 ? '#' : (pathSet.has(k) ? '•' : '');
        if (tag) {
          const t = svgEl('text', {x: x + (cw - 4) / 2, y: y + (ch - 4) / 2 + 4, 'text-anchor': 'middle', fill: 'var(--lh-text)', 'font-size': '13', 'font-weight': '700'});
          t.textContent = tag;
          svg.appendChild(t);
        }
      }
    }
    const bfs = algo === 'bfs';
    const step = bfs ? stepIdx : stepIdx + 1;
    const total = bfs ? states.length - 1 : states.length;
    readout.textContent = `${algo.toUpperCase()} step ${step}/${total} · expanded=${st.visited.size} · frontier=${st.frontier.length} · path cost=${st.g ?? 0}`;
    if (bfs) {
      const cells = st.frontier.map(cell => `(${cell})`).join(', ');
      readout.textContent += ` · queue: ${cells || 'empty'}`;
    }
  }

  const prevBtn = button('Back', {cls: 'lh-btn-sm', onClick: () => { stepIdx -= 1; drawSearch(); }});
  const nextBtn = button('Step', {cls: 'lh-btn-sm', primary: true, onClick: () => { stepIdx += 1; drawSearch(); }});
  drawSearch();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'AI Search Frontier'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row'}, ...algoBtns, prevBtn, nextBtn),
    svg, readout);
}
