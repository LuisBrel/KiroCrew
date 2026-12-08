/** Interactive SVG diagrams for Career Paths and Skill Roadmaps (Luis Machado Design System). */
import {h, uid} from '../dom.mjs';

const SVG_NS = 'http://www.w3.org/2000/svg';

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

function truncate(text, max = 22) {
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
      // Break cycle: pick remaining node with smallest current in-degree.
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

  const boxW = 196;
  const boxH = 54;
  const colGap = 28;
  const rowGap = 38;
  const padX = 24;
  const padY = 26;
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
      pos.set(node.id, {x, y, w: boxW, h: boxH, cx: x + boxW / 2, cy: y + boxH / 2, row: rIdx});
    });
  });

  return {pos, rows, totalW, totalH, boxW, boxH};
}

function edgePath(a, b) {
  const sameRow = Math.abs(a.y - b.y) < 4;
  if (sameRow) {
    const leftToRight = a.x < b.x;
    const x1 = leftToRight ? a.x + a.w : a.x;
    const x2 = leftToRight ? b.x : b.x + b.w;
    // If non-adjacent in the same row, arc above the row to avoid cutting through intermediate boxes.
    if (Math.abs(a.x - b.x) > a.w + 40) {
      const topY = a.y;
      const arcY = Math.max(8, topY - 22);
      return `M ${a.cx} ${topY} C ${a.cx} ${arcY}, ${b.cx} ${arcY}, ${b.cx} ${topY}`;
    }
    const y = a.cy;
    const mx = (x1 + x2) / 2;
    return `M ${x1} ${y} C ${mx} ${y}, ${mx} ${y}, ${x2} ${y}`;
  }
  const topToBottom = a.y < b.y;
  const x1 = a.cx;
  const y1 = topToBottom ? a.y + a.h : a.y;
  const x2 = b.cx;
  const y2 = topToBottom ? b.y : b.y + b.h;
  // Clean stepped elbow when wrapping from right side of one row to left side of next row.
  if (topToBottom && a.x > b.x + 40) {
    const my = y1 + (y2 - y1) * 0.5;
    return `M ${x1} ${y1} L ${x1} ${my} L ${x2} ${my} L ${x2} ${y2}`;
  }
  const dy = (y2 - y1) * 0.5;
  return `M ${x1} ${y1} C ${x1} ${y1 + dy}, ${x2} ${y2 - dy}, ${x2} ${y2}`;
}

export function buildRoadmapDiagram(path, {onSelectNode, selectedId = ''} = {}) {
  const nodes = path.nodes || [];
  const edges = path.edges || [];
  if (!nodes.length) return null;

  const {pos, rows, totalW, totalH, boxW, boxH} = layoutRoadmap(nodes, edges);
  const markerAccentId = uid('lh-arrow');
  const markerSeqId = uid('lh-arrow-seq');
  const clipId = uid('lh-node-clip');

  const defs = svgEl('defs', {}, [
    svgEl('marker', {
      id: markerAccentId, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse',
    }, [svgEl('path', {d: 'M 0 1.5 L 8 5 L 0 8.5 z', fill: 'var(--lh-accent)'})]),
    svgEl('marker', {
      id: markerSeqId, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse',
    }, [svgEl('path', {d: 'M 0 1.5 L 8 5 L 0 8.5 z', fill: 'var(--lh-muted)'})]),
    svgEl('clipPath', {id: clipId, clipPathUnits: 'objectBoundingBox'}, [
      svgEl('rect', {x: '0.03', y: '0', width: '0.94', height: '1'}),
    ]),
  ]);

  const edgeLayer = svgEl('g', {class: 'lh-diagram-edges'});
  for (const e of edges) {
    const a = pos.get(e.from);
    const b = pos.get(e.to);
    if (!a || !b) continue;
    const dashed = String(e.relation || '').includes('dashed');
    edgeLayer.appendChild(svgEl('path', {
      d: edgePath(a, b),
      fill: 'none',
      stroke: dashed ? 'var(--lh-muted)' : 'var(--lh-accent)',
      'stroke-width': dashed ? '1.4' : '1.9',
      'stroke-dasharray': dashed ? '5 4' : null,
      'stroke-opacity': dashed ? '0.65' : '0.85',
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
          d: edgePath(a, b),
          fill: 'none',
          stroke: 'var(--lh-muted)',
          'stroke-width': '1.3',
          'stroke-opacity': '0.55',
          'marker-end': `url(#${markerSeqId})`,
        }));
      }
    }
    if (r + 1 < rows.length && rows[r + 1].kind === 'sequence' && rows[r + 1].items.length) {
      const a = pos.get(items[items.length - 1].id);
      const b = pos.get(rows[r + 1].items[0].id);
      if (a && b) {
        edgeLayer.appendChild(svgEl('path', {
          d: edgePath(a, b),
          fill: 'none',
          stroke: 'var(--lh-muted)',
          'stroke-width': '1.2',
          'stroke-opacity': '0.45',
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
      x: p.x + 12, y: p.y + 23,
      fill: 'var(--lh-text)',
      'font-size': '12.5',
      'font-weight': '600',
      'font-family': 'var(--lh-sans)',
    });
    titleText.textContent = truncate(labelText, 22);

    const subText = svgEl('text', {
      x: p.x + 12, y: p.y + 41,
      fill: status === 'done' ? 'var(--lh-accent)' : 'var(--lh-muted)',
      'font-size': '11',
      'font-family': 'var(--lh-mono)',
    });
    subText.textContent = status === 'done'
      ? `✓ ${doneCount}/${lessonsCount} done`
      : lessonsCount
        ? `${doneCount}/${lessonsCount} lessons`
        : truncate(node.kind || 'topic', 22);

    const titleEl = svgEl('title', {});
    titleEl.textContent = `${labelText}${lessonsCount ? ` (${doneCount}/${lessonsCount} lessons)` : ''}`;

    const textWrap = svgEl('g', {'clip-path': `url(#${clipId})`}, [titleText, subText]);

    const g = svgEl('g', {
      class: 'lh-diagram-node',
      role: 'button',
      tabindex: '0',
      'aria-label': labelText,
      'aria-pressed': isSelected ? 'true' : 'false',
      'data-node-id': node.id,
      'data-status': status,
      'data-selected': isSelected ? 'true' : 'false',
    }, [titleEl, rect, textWrap]);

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

  return h('section', {class: 'lh-card lh-paths-diagram-card', dataset: {part: 'roadmap-diagram'}},
    h('div', {class: 'lh-paths-diagram-head'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: 'Interactive roadmap'}),
        h('p', {class: 'lh-small', text: 'Click any topic node to inspect its lessons and jump straight to Study.'})),
      legend),
    h('div', {class: 'lh-diagram-scroll'}, svg));
}

export function buildCareerDiagram(path, {onSelectStage} = {}) {
  const stages = path.stages || [];
  if (!stages.length) return null;

  const maxCols = 4;
  const boxW = 204;
  const boxH = 74;
  const colGap = 28;
  const rowGap = 36;
  const padX = 24;
  const padY = 20;

  const rows = [];
  for (let i = 0; i < stages.length; i += maxCols) {
    rows.push(stages.slice(i, i + maxCols));
  }
  const cols = Math.min(maxCols, stages.length);
  const totalW = padX * 2 + cols * boxW + Math.max(0, cols - 1) * colGap;
  const totalH = padY * 2 + rows.length * boxH + Math.max(0, rows.length - 1) * rowGap;

  const markerId = uid('lh-career-arrow');
  const clipId = uid('lh-career-clip');
  const defs = svgEl('defs', {}, [
    svgEl('marker', {
      id: markerId, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse',
    }, [svgEl('path', {d: 'M 0 1.5 L 8 5 L 0 8.5 z', fill: 'var(--lh-accent)'})]),
    svgEl('clipPath', {id: clipId, clipPathUnits: 'objectBoundingBox'}, [
      svgEl('rect', {x: '0.03', y: '0', width: '0.94', height: '1'}),
    ]),
  ]);

  const pos = [];
  rows.forEach((row, rIdx) => {
    const rowW = row.length * boxW + Math.max(0, row.length - 1) * colGap;
    const startX = (totalW - rowW) / 2;
    const y = padY + rIdx * (boxH + rowGap);
    row.forEach((stage, cIdx) => {
      const x = startX + cIdx * (boxW + colGap);
      pos.push({stage, x, y, w: boxW, h: boxH, cx: x + boxW / 2, cy: y + boxH / 2});
    });
  });

  const edgeLayer = svgEl('g', {class: 'lh-diagram-edges'});
  for (let i = 0; i < pos.length - 1; i += 1) {
    const a = pos[i];
    const b = pos[i + 1];
    edgeLayer.appendChild(svgEl('path', {
      d: edgePath(a, b),
      fill: 'none',
      stroke: 'var(--lh-accent)',
      'stroke-width': '1.8',
      'stroke-opacity': '0.8',
      'marker-end': `url(#${markerId})`,
    }));
  }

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
      x: x + 12, y: y + 20,
      fill: 'var(--lh-accent)',
      'font-size': '10.5',
      'font-weight': '700',
      'font-family': 'var(--lh-mono)',
    });
    kicker.textContent = `STAGE ${stageNum}${hasProject ? ' · ★ PROJECT' : ''}`;

    const titleText = svgEl('text', {
      x: x + 12, y: y + 39,
      fill: 'var(--lh-text)',
      'font-size': '13',
      'font-weight': '600',
      'font-family': 'var(--lh-sans)',
    });
    titleText.textContent = truncate(cleanTitle, 23);

    const metaText = svgEl('text', {
      x: x + 12, y: y + 58,
      fill: 'var(--lh-muted)',
      'font-size': '11',
      'font-family': 'var(--lh-mono)',
    });
    metaText.textContent = truncate(`${done}/${lessons.length} lessons${hours ? ` · ~${hours}h` : ''}`, 26);

    const titleEl = svgEl('title', {});
    titleEl.textContent = `${stage.title || `Stage ${stageNum}`} (${done}/${lessons.length} lessons${hours ? `, ~${hours}h` : ''})`;

    const textWrap = svgEl('g', {'clip-path': `url(#${clipId})`}, [kicker, titleText, metaText]);

    const g = svgEl('g', {
      class: 'lh-diagram-node',
      role: 'button',
      tabindex: '0',
      'aria-label': stage.title || `Stage ${stageNum}`,
      'data-status': complete ? 'done' : 'todo',
    }, [titleEl, rect, textWrap]);

    const trigger = (viaKeyboard = false) => onSelectStage?.(idx, stage, {viaKeyboard});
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

  return h('section', {class: 'lh-card lh-paths-diagram-card', dataset: {part: 'career-diagram'}},
    h('div', {class: 'lh-paths-diagram-head'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: 'Stage progression map'}),
        h('p', {class: 'lh-small', text: 'Click any stage to jump to its groups, milestones, and Study lessons.'}))),
    h('div', {class: 'lh-diagram-scroll'}, svg));
}
