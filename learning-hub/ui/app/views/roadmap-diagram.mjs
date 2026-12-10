/** Interactive SVG diagrams for Career Paths and Skill Roadmaps (Luis Machado Design System). */
import {h, uid} from '../dom.mjs';
import {icon} from '../icons.mjs';

const SVG_NS = 'http://www.w3.org/2000/svg';

function createDiagramCard({part, kicker, subtitle, label, headerExtra = null, svg}) {
  const scrollId = uid('lh-diagram');
  const scrollEl = h('div', {class: 'lh-diagram-scroll', id: scrollId}, svg);
  const expandBtn = h('button', {
    type: 'button',
    class: 'lh-chat-expand lh-diagram-expand',
    attrs: {
      'aria-controls': scrollId,
      'aria-expanded': 'false',
      'aria-pressed': 'false',
      'aria-label': `Expand ${label} to full view`,
      title: `Expand ${label} to full view`,
    },
  }, icon('expand'));
  expandBtn.dataset.part = 'expand-diagram-button';

  const card = h('section', {
    class: 'lh-card lh-paths-diagram-card',
    dataset: {part, expanded: 'false'},
  });

  function setExpanded(next, {restoreFocus = false} = {}) {
    const on = Boolean(next);
    card.dataset.expanded = on ? 'true' : 'false';
    const shape = on ? 'collapse' : 'expand';
    const actionLabel = on ? `Exit full view of ${label}` : `Expand ${label} to full view`;
    expandBtn.setAttribute('aria-expanded', String(on));
    expandBtn.setAttribute('aria-pressed', String(on));
    expandBtn.setAttribute('aria-label', actionLabel);
    expandBtn.setAttribute('title', actionLabel);
    if (expandBtn.firstChild?.dataset?.icon !== shape) expandBtn.replaceChildren(icon(shape));
    if (restoreFocus) expandBtn.focus({preventScroll: true});
  }

  expandBtn.addEventListener('click', () => setExpanded(card.dataset.expanded !== 'true', {restoreFocus: true}));
  card.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && card.dataset.expanded === 'true') {
      ev.preventDefault();
      ev.stopPropagation();
      setExpanded(false, {restoreFocus: true});
    }
  });

  const actions = h('div', {class: 'lh-paths-diagram-actions'}, headerExtra, expandBtn);
  card.append(
    h('div', {class: 'lh-paths-diagram-head'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: kicker}),
        h('p', {class: 'lh-small', text: subtitle})),
      actions),
    scrollEl);

  return {card, setExpanded};
}

function svgEl(tag, attrs = {}, children = []) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) el.setAttribute(k, String(v));
  }
  for (const child of children) {
    if (child) el.appendChild(child);
  }
  return el;
}

function truncate(text, max = 24) {
  const s = String(text || '').trim();
  return s.length > max ? `${s.slice(0, max - 1)}…` : s;
}

function nodeStatus(node) {
  const lessons = node.lessons || [];
  if (!lessons.length) return 'unmapped';
  const done = lessons.filter(l => l.completed).length;
  if (done === lessons.length) return 'done';
  if (done > 0) return 'progress';
  return 'todo';
}

/**
 * Cycle-safe Kahn's topological layering across all connected components.
 * Breaks back-edges on the lowest-in-degree unvisited node when a cycle is hit
 * so disconnected cycles never collapse onto level 0.
 */
export function layoutRoadmap(nodes, edges) {
  const nodeMap = new Map(nodes.map(n => [n.id, n]));
  const adj = new Map();
  const inDeg = new Map();
  const connected = new Set();

  for (const e of edges || []) {
    if (!nodeMap.has(e.from) || !nodeMap.has(e.to) || e.from === e.to) continue;
    connected.add(e.from);
    connected.add(e.to);
    if (!adj.has(e.from)) adj.set(e.from, []);
    adj.get(e.from).push(e.to);
    inDeg.set(e.to, (inDeg.get(e.to) || 0) + 1);
    if (!inDeg.has(e.from)) inDeg.set(e.from, 0);
  }

  const level = new Map();
  const remaining = new Set(nodes.filter(n => connected.has(n.id)).map(n => n.id));
  const queue = [];
  for (const id of remaining) {
    if ((inDeg.get(id) || 0) === 0) {
      queue.push(id);
      level.set(id, 0);
    }
  }

  while (remaining.size > 0) {
    if (!queue.length) {
      let pick = null;
      let bestDeg = Infinity;
      for (const id of remaining) {
        const d = inDeg.get(id) || 0;
        if (d < bestDeg) {
          bestDeg = d;
          pick = id;
        }
      }
      if (!pick) break;
      queue.push(pick);
      if (!level.has(pick)) level.set(pick, 0);
    }

    const cur = queue.shift();
    if (!remaining.has(cur)) continue;
    remaining.delete(cur);
    const curLvl = level.get(cur) ?? 0;

    for (const next of adj.get(cur) || []) {
      if (!remaining.has(next)) continue;
      const nextLvl = Math.max(level.get(next) ?? 0, curLvl + 1);
      level.set(next, nextLvl);
      const d = (inDeg.get(next) || 1) - 1;
      inDeg.set(next, d);
      if (d <= 0) queue.push(next);
    }
  }

  const maxCols = 4;
  const rows = [];
  if (connected.size) {
    const byLvl = new Map();
    for (const n of nodes) {
      if (!connected.has(n.id)) continue;
      const lvl = level.get(n.id) ?? 0;
      if (!byLvl.has(lvl)) byLvl.set(lvl, []);
      byLvl.get(lvl).push(n);
    }
    const sortedLvls = [...byLvl.keys()].sort((a, b) => a - b);
    for (const lvl of sortedLvls) {
      const list = byLvl.get(lvl);
      for (let i = 0; i < list.length; i += maxCols) {
        rows.push({kind: 'graph', items: list.slice(i, i + maxCols)});
      }
    }
  }

  const rest = nodes.filter(n => !connected.has(n.id));
  for (let i = 0; i < rest.length; i += maxCols) {
    rows.push({kind: 'sequence', items: rest.slice(i, i + maxCols)});
  }

  const boxW = 220;
  const boxH = 58;
  const colGap = 32;
  const rowGap = 44;
  const padX = 28;
  const padY = 28;
  const maxRowLen = rows.reduce((m, r) => Math.max(m, r.items.length), 1);
  const cols = Math.min(maxCols, maxRowLen);
  const totalW = padX * 2 + cols * boxW + Math.max(0, cols - 1) * colGap;
  const totalH = Math.max(140, padY * 2 + rows.length * boxH + Math.max(0, rows.length - 1) * rowGap);

  const pos = new Map();
  rows.forEach((row, rIdx) => {
    const count = row.items.length;
    const rowWidth = count * boxW + Math.max(0, count - 1) * colGap;
    const startX = (totalW - rowWidth) / 2;
    const y = padY + rIdx * (boxH + rowGap);
    row.items.forEach((node, cIdx) => {
      const x = startX + cIdx * (boxW + colGap);
      pos.set(node.id, {x, y, w: boxW, h: boxH, cx: x + boxW / 2, cy: y + boxH / 2, row: rIdx, col: cIdx});
    });
  });

  return {pos, rows, totalW, totalH, boxW, boxH, colGap, rowGap, padX};
}

function edgePath(a, b, {colGap = 32, rowGap = 44, padX = 28, totalW = 1032, allBoxes = []} = {}) {
  const sameRow = Math.abs(a.y - b.y) < 4;
  if (sameRow) {
    const leftToRight = a.x < b.x;
    const x1 = leftToRight ? a.x + a.w : a.x;
    const x2 = leftToRight ? b.x : b.x + b.w;
    if (Math.abs(a.x - b.x) > a.w + colGap + 8) {
      const topY = a.y;
      const arcY = Math.max(8, topY - 22);
      return `M ${a.cx} ${topY} C ${a.cx} ${arcY}, ${b.cx} ${arcY}, ${b.cx} ${topY}`;
    }
    const y = a.cy;
    const mx = (x1 + x2) / 2;
    return `M ${x1} ${y} C ${mx} ${y}, ${mx} ${y}, ${x2} ${y}`;
  }

  const topToBottom = a.y < b.y;
  const dir = topToBottom ? 1 : -1;
  const x1 = a.cx;
  const y1 = topToBottom ? a.y + a.h : a.y;
  const x2 = b.cx;
  const y2 = topToBottom ? b.y : b.y + b.h;
  const minRow = Math.min(a.row ?? 0, b.row ?? 0);
  const maxRow = Math.max(a.row ?? 0, b.row ?? 0);
  const rowSpan = maxRow - minRow;

  // Long-distance edges (>1 row apart, either direction) pick an unobstructed vertical channel.
  if (rowSpan > 1) {
    const between = allBoxes.filter(n => n.row > minRow && n.row < maxRow);
    const outerLeft = padX * 0.5;
    const outerRight = totalW - padX * 0.5;
    const candidates = [
      a.x <= b.x ? a.x + a.w + colGap * 0.5 : a.x - colGap * 0.5,
      a.x <= b.x ? a.x - colGap * 0.5 : a.x + a.w + colGap * 0.5,
      a.cx <= totalW * 0.5 ? outerLeft : outerRight,
      outerLeft,
      outerRight,
    ];
    const gutterX = candidates.find(gx =>
      gx > 4 && gx < totalW - 4 && !between.some(n => gx >= n.x - 4 && gx <= n.x + n.w + 4),
    ) ?? (a.cx <= totalW * 0.5 ? outerLeft : outerRight);
    const stepY = Math.min(16, rowGap * 0.36);
    const exitY = y1 + dir * stepY;
    const enterY = y2 - dir * stepY;
    return `M ${x1} ${y1} L ${x1} ${exitY} L ${gutterX} ${exitY} L ${gutterX} ${enterY} L ${x2} ${enterY} L ${x2} ${y2}`;
  }

  // Orthogonal stepped elbow for adjacent-row offset or wrap connections.
  if (Math.abs(x1 - x2) > 8) {
    const my = y1 + (y2 - y1) * 0.5;
    return `M ${x1} ${y1} L ${x1} ${my} L ${x2} ${my} L ${x2} ${y2}`;
  }
  return `M ${x1} ${y1} L ${x2} ${y2}`;
}

export function buildRoadmapDiagram(path, {onSelectNode, selectedId = ''} = {}) {
  const nodes = path.nodes || [];
  const edges = path.edges || [];
  if (!nodes.length) return null;

  const {pos, rows, totalW, totalH, boxW, boxH, colGap, rowGap, padX} = layoutRoadmap(nodes, edges);
  const allBoxes = [...pos.values()];
  const routeOpts = {colGap, rowGap, padX, totalW, allBoxes};
  const markerAccentId = uid('lh-arrow');
  const markerSeqId = uid('lh-arrow-seq');

  const defs = svgEl('defs', {}, [
    svgEl('marker', {
      id: markerAccentId, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse',
    }, [svgEl('path', {d: 'M 0 1.5 L 8 5 L 0 8.5 z', fill: 'var(--lh-accent)'})]),
    svgEl('marker', {
      id: markerSeqId, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse',
    }, [svgEl('path', {d: 'M 0 1.5 L 8 5 L 0 8.5 z', fill: 'var(--lh-muted)'})]),
  ]);

  const edgeLayer = svgEl('g', {class: 'lh-diagram-edges'});
  for (const e of edges) {
    const a = pos.get(e.from);
    const b = pos.get(e.to);
    if (!a || !b || e.from === e.to) continue;
    const dashed = String(e.relation || '').includes('dashed');
    edgeLayer.appendChild(svgEl('path', {
      d: edgePath(a, b, routeOpts),
      fill: 'none',
      stroke: dashed ? 'var(--lh-muted)' : 'var(--lh-accent)',
      'stroke-width': dashed ? '1.3' : '1.9',
      'stroke-dasharray': dashed ? '5 4' : null,
      'stroke-opacity': dashed ? '0.42' : '0.88',
      'marker-end': dashed ? null : `url(#${markerAccentId})`,
    }));
  }

  for (let r = 0; r < rows.length; r += 1) {
    if (rows[r].kind !== 'sequence') continue;
    const items = rows[r].items;
    for (let i = 0; i < items.length - 1; i += 1) {
      const a = pos.get(items[i].id);
      const b = pos.get(items[i + 1].id);
      if (a && b) {
        edgeLayer.appendChild(svgEl('path', {
          d: edgePath(a, b, routeOpts),
          fill: 'none',
          stroke: 'var(--lh-muted)',
          'stroke-width': '1.3',
          'stroke-opacity': '0.5',
          'marker-end': `url(#${markerSeqId})`,
        }));
      }
    }
    if (r + 1 < rows.length && rows[r + 1].kind === 'sequence' && rows[r + 1].items.length) {
      const a = pos.get(items[items.length - 1].id);
      const b = pos.get(rows[r + 1].items[0].id);
      if (a && b) {
        edgeLayer.appendChild(svgEl('path', {
          d: edgePath(a, b, routeOpts),
          fill: 'none',
          stroke: 'var(--lh-muted)',
          'stroke-width': '1.2',
          'stroke-opacity': '0.4',
          'stroke-dasharray': '4 4',
        }));
      }
    }
  }

  const nodeLayer = svgEl('g', {class: 'lh-diagram-nodes'});
  const nodeGroups = new Map();

  function setSelected(targetId) {
    for (const [id, item] of nodeGroups.entries()) {
      const active = id === targetId;
      item.setAttribute('data-selected', active ? 'true' : 'false');
      item.setAttribute('aria-pressed', active ? 'true' : 'false');
    }
  }

  for (const node of nodes) {
    const p = pos.get(node.id);
    if (!p) continue;
    const status = nodeStatus(node);
    const isSelected = node.id === selectedId;
    const lessons = node.lessons || [];
    const lessonsCount = lessons.length;
    const doneCount = lessons.filter(l => l.completed).length;
    const labelText = node.label || node.id || 'Topic';

    const rect = svgEl('rect', {
      x: p.x, y: p.y, width: boxW, height: boxH, rx: 10, ry: 10,
    });

    const titleText = svgEl('text', {
      x: p.x + 14, y: p.y + 24,
      fill: 'var(--lh-text)',
      'font-size': '12.5',
      'font-weight': '600',
      'font-family': 'var(--lh-sans)',
    });
    titleText.textContent = truncate(labelText, 24);

    const subText = svgEl('text', {
      x: p.x + 14, y: p.y + 43,
      fill: status === 'done' ? 'var(--lh-accent)' : 'var(--lh-muted)',
      'font-size': '11',
      'font-family': 'var(--lh-mono)',
    });
    subText.textContent = status === 'done'
      ? `✓ ${doneCount}/${lessonsCount} done`
      : lessonsCount
        ? `${doneCount}/${lessonsCount} lessons`
        : truncate(node.kind || 'topic', 24);

    const titleEl = svgEl('title', {});
    titleEl.textContent = `${labelText}${lessonsCount ? ` (${doneCount}/${lessonsCount} lessons)` : ''}`;

    const g = svgEl('g', {
      class: 'lh-diagram-node',
      role: 'button',
      tabindex: '0',
      'aria-label': labelText,
      'aria-pressed': isSelected ? 'true' : 'false',
      'data-node-id': node.id,
      'data-status': status,
      'data-selected': isSelected ? 'true' : 'false',
    }, [titleEl, rect, titleText, subText]);

    const trigger = (viaKeyboard = false) => {
      setSelected(node.id);
      onSelectNode?.(node, {viaKeyboard, triggerEl: g, clearSelection: () => setSelected('')});
    };
    g.addEventListener('click', () => trigger(false));
    g.addEventListener('keydown', (ev) => {
      if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        trigger(true);
      }
    });

    nodeGroups.set(node.id, g);
    nodeLayer.appendChild(g);
  }

  const svg = svgEl('svg', {
    class: 'lh-diagram-svg',
    viewBox: `0 0 ${totalW} ${totalH}`,
    width: totalW,
    height: totalH,
    role: 'group',
    'aria-label': `${path.title || path.id || 'Skill'} roadmap diagram`,
  }, [defs, edgeLayer, nodeLayer]);

  const legend = h('div', {class: 'lh-diagram-legend'},
    h('span', {class: 'lh-diagram-legend-item'},
      h('span', {class: 'lh-diagram-swatch', dataset: {kind: 'solid'}}), 'Core flow'),
    h('span', {class: 'lh-diagram-legend-item'},
      h('span', {class: 'lh-diagram-swatch', dataset: {kind: 'dashed'}}), 'Related'),
    h('span', {class: 'lh-diagram-legend-item'},
      h('span', {class: 'lh-diagram-swatch', dataset: {kind: 'done'}}), 'Complete'),
    h('span', {class: 'lh-diagram-legend-item'},
      h('span', {class: 'lh-diagram-swatch', dataset: {kind: 'todo'}}), 'To study'));

  return createDiagramCard({
    part: 'roadmap-diagram',
    kicker: 'Interactive roadmap',
    subtitle: 'Click any topic node to inspect its lessons and jump straight to Study.',
    label: 'interactive roadmap',
    headerExtra: legend,
    svg,
  }).card;
}

export function buildCareerDiagram(path, {onSelectStage} = {}) {
  const stages = path.stages || [];
  if (!stages.length) return null;

  const maxCols = 4;
  const boxW = 224;
  const boxH = 78;
  const colGap = 32;
  const rowGap = 40;
  const padX = 28;
  const padY = 24;

  const rows = [];
  for (let i = 0; i < stages.length; i += maxCols) {
    rows.push(stages.slice(i, i + maxCols));
  }
  const cols = Math.min(maxCols, stages.length);
  const totalW = padX * 2 + cols * boxW + Math.max(0, cols - 1) * colGap;
  const totalH = padY * 2 + rows.length * boxH + Math.max(0, rows.length - 1) * rowGap;

  const markerId = uid('lh-career-arrow');
  const defs = svgEl('defs', {}, [
    svgEl('marker', {
      id: markerId, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse',
    }, [svgEl('path', {d: 'M 0 1.5 L 8 5 L 0 8.5 z', fill: 'var(--lh-accent)'})]),
  ]);

  const pos = [];
  rows.forEach((row, rIdx) => {
    const rowW = row.length * boxW + Math.max(0, row.length - 1) * colGap;
    const startX = (totalW - rowW) / 2;
    const y = padY + rIdx * (boxH + rowGap);
    row.forEach((stage, cIdx) => {
      const x = startX + cIdx * (boxW + colGap);
      pos.push({stage, x, y, w: boxW, h: boxH, cx: x + boxW / 2, cy: y + boxH / 2, row: rIdx, col: cIdx});
    });
  });

  const routeOpts = {colGap, rowGap, padX, totalW, allBoxes: pos};
  const edgeLayer = svgEl('g', {class: 'lh-diagram-edges'});
  for (let i = 0; i < pos.length - 1; i += 1) {
    const a = pos[i];
    const b = pos[i + 1];
    edgeLayer.appendChild(svgEl('path', {
      d: edgePath(a, b, routeOpts),
      fill: 'none',
      stroke: 'var(--lh-accent)',
      'stroke-width': '1.8',
      'stroke-opacity': '0.82',
      'marker-end': `url(#${markerId})`,
    }));
  }

  let diagram = null;
  const nodeLayer = svgEl('g', {class: 'lh-diagram-nodes'});
  pos.forEach(({stage, x, y}, idx) => {
    const steps = (stage.groups || []).flatMap(g => g.steps || []);
    const lessons = steps.flatMap(s => s.lessons || []);
    const done = lessons.filter(l => l.completed).length;
    const hours = Math.round(steps.reduce((acc, s) => acc + (Number(s.effort_hours) || 0), 0));
    const hasProject = steps.some(s => Boolean(s.project));
    const complete = lessons.length > 0 && done === lessons.length;

    const stageMatch = /^Stage\s+(\d+)\s*:\s*(.*)$/i.exec(String(stage.title || ''));
    const stageNum = stageMatch ? stageMatch[1] : String(stage.stage ?? stage.number ?? (idx + 1));
    const cleanTitle = (stageMatch ? stageMatch[2] : stage.title) || `Stage ${stageNum}`;

    const rect = svgEl('rect', {
      x, y, width: boxW, height: boxH, rx: 12, ry: 12,
    });

    const kicker = svgEl('text', {
      x: x + 14, y: y + 22,
      fill: 'var(--lh-accent)',
      'font-size': '10.5',
      'font-weight': '700',
      'font-family': 'var(--lh-mono)',
    });
    kicker.textContent = `STAGE ${stageNum}${hasProject ? ' · ★ PROJECT' : ''}`;

    const titleText = svgEl('text', {
      x: x + 14, y: y + 42,
      fill: 'var(--lh-text)',
      'font-size': '13',
      'font-weight': '600',
      'font-family': 'var(--lh-sans)',
    });
    titleText.textContent = truncate(cleanTitle, 24);

    const metaText = svgEl('text', {
      x: x + 14, y: y + 61,
      fill: 'var(--lh-muted)',
      'font-size': '11',
      'font-family': 'var(--lh-mono)',
    });
    metaText.textContent = truncate(`${done}/${lessons.length} lessons${hours ? ` · ~${hours}h` : ''}`, 26);

    const titleEl = svgEl('title', {});
    titleEl.textContent = `${stage.title || `Stage ${stageNum}`} (${done}/${lessons.length} lessons${hours ? `, ~${hours}h` : ''})`;

    const g = svgEl('g', {
      class: 'lh-diagram-node',
      role: 'button',
      tabindex: '0',
      'aria-label': stage.title || `Stage ${stageNum}`,
      'data-status': complete ? 'done' : 'todo',
    }, [titleEl, rect, kicker, titleText, metaText]);

    const trigger = (viaKeyboard = false) => {
      if (diagram?.card.dataset.expanded === 'true') diagram.setExpanded(false);
      onSelectStage?.(idx, stage, {viaKeyboard});
    };
    g.addEventListener('click', () => trigger(false));
    g.addEventListener('keydown', (ev) => {
      if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        trigger(true);
      }
    });
    nodeLayer.appendChild(g);
  });

  const svg = svgEl('svg', {
    class: 'lh-diagram-svg',
    viewBox: `0 0 ${totalW} ${totalH}`,
    width: totalW,
    height: totalH,
    role: 'group',
    'aria-label': `${path.title || 'Career'} stage progression diagram`,
  }, [defs, edgeLayer, nodeLayer]);

  diagram = createDiagramCard({
    part: 'career-diagram',
    kicker: 'Stage progression map',
    subtitle: 'Click any stage to jump to its groups, milestones, and Study lessons.',
    label: 'stage progression map',
    svg,
  });
  return diagram.card;
}
