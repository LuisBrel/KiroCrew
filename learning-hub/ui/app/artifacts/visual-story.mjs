/** Visual story: a few drawn steps with narration, stepped through one at a time.
 * {kind:'visual-story', title, topic_id, summary, language?, steps:[{title, narration, alt,
 *   nodes:[{id, shape, x, y, width, height, color, label}]}]}
 * Drawn with createElementNS only (no markup strings). The panel follows the theme;
 * each node's label colour is picked for contrast on its own fill (a3 C23).
 * G1: "I followed the story" -> not-scored at stage "recognition". */
import {h, button} from '../dom.mjs';
import {pickOnAccent} from '../theme.mjs';

export const kind = 'visual-story';
export const label = 'Visual story';
export const W = 800, H = 450;
const NS = 'http://www.w3.org/2000/svg';
const HEX = /^#[0-9a-fA-F]{6}$/;
const SHAPES = new Set(['rect', 'circle', 'line', 'text', 'round', 'ellipse', 'diamond']);
const STEP_KEYS = new Set(['title', 'narration', 'alt', 'nodes']);
const NODE_KEYS = new Set(['id', 'shape', 'x', 'y', 'width', 'height', 'color', 'label']);
const TOP_KEYS = new Set(['id', 'kind', 'title', 'topic_id', 'summary', 'language', 'steps', 'content_review']);
const str = (v, max) => typeof v === 'string' && v.length <= max && !/[<>]/.test(v);

export function valid(a) {
  const bad = 'This visual story cannot be drawn.';
  if (Object.keys(a).some(k => !TOP_KEYS.has(k))) return bad;
  try { if (JSON.stringify(a).length > 22000) return bad; } catch { return bad; }
  if (!str(a.title || '', 200) || !str(a.summary || '', 2000) || !Array.isArray(a.steps) || !a.steps.length || a.steps.length > 30) return bad;
  for (const s of a.steps) {
    if (!s || Object.keys(s).some(k => !STEP_KEYS.has(k)) || !str(s.title || '', 200) || !str(s.narration || '', 4000) || !str(s.alt || '', 1000)) return bad;
    if (!Array.isArray(s.nodes) || s.nodes.length > 30) return bad;
    for (const n of s.nodes) {
      if (!n || Object.keys(n).some(k => !NODE_KEYS.has(k)) || !str(n.label || '', 200)) return bad;
      if (!SHAPES.has(n.shape)) return bad;
      const nums = [n.x, n.y, n.width, n.height];
      if (!nums.every(v => Number.isFinite(v) && v >= 0) || n.x + n.width > W || n.y + n.height > H) return bad;
      if (n.shape === 'line') {
        if (n.width + n.height === 0) return bad;
      } else {
        if (n.width < 20 || n.height < 20) return bad;
      }
      if (n.shape === 'circle' && n.width !== n.height) return bad;
      if (n.color !== undefined && !HEX.test(n.color)) return bad;
    }
  }
  return '';
}

export function outcome() { return {result: 'not-scored', stage: 'recognition'}; }

function el(tag, attrs) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v)); return e; }

function draw(svg, step) {
  svg.replaceChildren();
  const title = el('title', {}); title.textContent = step.alt || step.title || '';
  svg.appendChild(title);
  svg.appendChild(el('rect', {x: 0, y: 0, width: W, height: H, rx: 12, style: 'fill:var(--lh-card);stroke:var(--lh-border)'}));
  for (const n of step.nodes) {
    const hex = HEX.test(n.color || '');
    const shape = SHAPES.has(n.shape) ? n.shape : 'rect';
    const cx = n.x + n.width / 2, cy = n.y + n.height / 2;

    if (shape === 'line') {
      const line = el('line', {
        x1: n.x,
        y1: n.y,
        x2: n.x + n.width,
        y2: n.y + n.height,
      });
      line.setAttribute('style', `stroke:${hex ? n.color : 'currentColor'};stroke-width:2.5;stroke-linecap:round`);
      svg.appendChild(line);
      if (n.label) {
        const text = el('text', {x: cx, y: cy - 8, 'text-anchor': 'middle', 'dominant-baseline': 'auto'});
        if (hex) text.setAttribute('style', `fill:${n.color};font-weight:600`);
        text.textContent = n.label;
        svg.appendChild(text);
      }
    } else if (shape === 'text') {
      if (n.label) {
        const text = el('text', {x: cx, y: cy, 'text-anchor': 'middle', 'dominant-baseline': 'middle'});
        text.setAttribute('style', `fill:${hex ? n.color : 'currentColor'};font-weight:600`);
        text.textContent = n.label;
        svg.appendChild(text);
      }
    } else {
      let node;
      if (shape === 'ellipse' || shape === 'circle') node = el('ellipse', {cx, cy, rx: n.width / 2, ry: n.height / 2});
      else if (shape === 'diamond') node = el('polygon', {points: `${cx},${n.y} ${n.x + n.width},${cy} ${cx},${n.y + n.height} ${n.x},${cy}`});
      else node = el('rect', {x: n.x, y: n.y, width: n.width, height: n.height, rx: shape === 'round' ? Math.min(n.height / 2, 24) : 8});
      node.setAttribute('style', `fill:${hex ? n.color : 'var(--lh-soft)'};stroke:currentColor;stroke-opacity:.35`);
      svg.appendChild(node);
      if (n.label) {
        const text = el('text', {x: cx, y: cy, 'text-anchor': 'middle', 'dominant-baseline': 'middle'});
        const on = hex ? pickOnAccent(n.color) : null;
        if (on) text.setAttribute('style', `fill:${on}`);
        text.textContent = n.label;
        svg.appendChild(text);
      }
    }
  }
}

export function mount(root, a, kit) {
  let index = 0;
  const summary = h('div', {class: 'lh-rich'});
  const svg = el('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img'});
  const stage = h('div', {class: 'lh-story-stage'});
  stage.appendChild(svg);
  const heading = h('h4', {attrs: {'aria-live': 'polite'}});
  const narration = h('div', {class: 'lh-rich'});
  const prev = button('Back', {onClick: () => go(index - 1)});
  const next = button('Next', {primary: true, onClick: () => go(index + 1)});
  const done = button('I followed the story', {onClick: async () => { done.disabled = true; await kit.record({...outcome(), output: 'Followed the visual story'}); }});
  function go(i) {
    index = Math.max(0, Math.min(a.steps.length - 1, i));
    const step = a.steps[index];
    draw(svg, step);
    heading.textContent = `Step ${index + 1} of ${a.steps.length}${step.title ? ' · ' + step.title : ''}`;
    kit.render(narration, step.narration || '');
    prev.disabled = index === 0;
    next.hidden = index === a.steps.length - 1;
    done.hidden = index !== a.steps.length - 1;
  }
  root.append(summary, stage, heading, narration, h('div', {class: 'lh-row'}, prev, next, done));
  if (a.summary) kit.render(summary, a.summary);
  go(0);
}
