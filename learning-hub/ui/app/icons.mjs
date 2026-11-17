/** Original line icons: 24x24 viewBox, stroke = currentColor, always aria-hidden.
 * Shapes are data (tag + attributes), never markup strings, so nothing is parsed. */
const SVG_NS = 'http://www.w3.org/2000/svg';

const SHAPES = {
  cap: [['path', {d: 'M3 6.5 12 3l9 3.5-9 3.5z'}], ['path', {d: 'M7 8.3v5.2c0 1.6 2.2 3 5 3s5-1.4 5-3V8.3'}], ['path', {d: 'M21 6.5v6'}]],
  home: [['path', {d: 'M3.5 11 12 4l8.5 7'}], ['path', {d: 'M6 9.5V20h12V9.5'}], ['path', {d: 'M10 20v-5h4v5'}]],
  book: [['path', {d: 'M4 5.5C6.5 4.3 9.5 4.3 12 6c2.5-1.7 5.5-1.7 8-.5V19c-2.5-1.2-5.5-1.2-8 .5-2.5-1.7-5.5-1.7-8-.5z'}], ['path', {d: 'M12 6v13.5'}]],
  chat: [['path', {d: 'M5 5h14a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 19 16h-7l-4.5 3.5V16H5a1.5 1.5 0 0 1-1.5-1.5v-8A1.5 1.5 0 0 1 5 5z'}]],
  target: [['circle', {cx: 12, cy: 12, r: 8.5}], ['circle', {cx: 12, cy: 12, r: 4.5}], ['circle', {cx: 12, cy: 12, r: 1}]],
  chart: [['path', {d: 'M4 20h16'}], ['path', {d: 'M7 16v-5'}], ['path', {d: 'M12 16V7'}], ['path', {d: 'M17 16v-8'}]],
  list: [['circle', {cx: 5, cy: 7, r: 1}], ['circle', {cx: 5, cy: 12, r: 1}], ['circle', {cx: 5, cy: 17, r: 1}], ['path', {d: 'M9 7h10M9 12h10M9 17h10'}]],
  library: [['rect', {x: 4, y: 4, width: 4, height: 16, rx: 1}], ['rect', {x: 10, y: 4, width: 4, height: 16, rx: 1}], ['path', {d: 'm16.5 5.2 3.6 14.3'}]],
  sparkle: [['path', {d: 'M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 18.5l-1.8-5.9-5.7-1.8L10.2 9z'}], ['path', {d: 'M19 3v3M17.5 4.5h3'}]],
  note: [['path', {d: 'M6 3.5h9l3.5 3.5v13.5H6z'}], ['path', {d: 'M15 3.5V7h3.5'}], ['path', {d: 'M9 12h6M9 15.5h6'}]],
  file: [['path', {d: 'M7 3.5h7l4 4v13H7z'}], ['path', {d: 'M14 3.5v4h4'}], ['circle', {cx: 11.5, cy: 14, r: 2.5}], ['path', {d: 'm13.4 15.8 1.8 1.8'}]],
  tools: [['path', {d: 'M14.5 6.5a3.5 3.5 0 0 0 4.6 4.6L20 12l-8 8-3.5-3.5 8-8z'}], ['path', {d: 'M4 20l4.5-4.5'}], ['path', {d: 'M4 4l5 5'}]],
  menu: [['path', {d: 'M4 7h16M4 12h16M4 17h16'}]],
  search: [['circle', {cx: 11, cy: 11, r: 7}], ['path', {d: 'm20 20-3.5-3.5'}]],
  sun: [['circle', {cx: 12, cy: 12, r: 4}], ['path', {d: 'M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4'}]],
  moon: [['path', {d: 'M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10z'}]],
  auto: [['circle', {cx: 12, cy: 12, r: 8.5}], ['path', {d: 'M12 3.5v17a8.5 8.5 0 0 0 0-17z', fill: 'currentColor', stroke: 'none'}]],
  check: [['path', {d: 'm5 12.5 4.5 4.5L19 7.5'}]],
  chevron: [['path', {d: 'm9 6 6 6-6 6'}]],
  arrow: [['path', {d: 'M5 12h14'}], ['path', {d: 'm13 6 6 6-6 6'}]],
  retry: [['path', {d: 'M4.5 12a7.5 7.5 0 1 0 2.2-5.3'}], ['path', {d: 'M4.5 4.5v3.8h3.8'}]],
  alert: [['circle', {cx: 12, cy: 12, r: 8.5}], ['path', {d: 'M12 7.5v5.5'}], ['path', {d: 'M12 16.2v.3'}]],
  close: [['path', {d: 'M6 6l12 12M18 6 6 18'}]],
  swap: [['path', {d: 'M7 7h12l-3.5-3.5'}], ['path', {d: 'M17 17H5l3.5 3.5'}]],
  mic: [['rect', {x: 9, y: 3.5, width: 6, height: 10, rx: 3}], ['path', {d: 'M6 10.5a6 6 0 0 0 12 0'}], ['path', {d: 'M12 16.5v4M9 20.5h6'}]],
  copy: [['rect', {x: 9, y: 9, width: 11, height: 11, rx: 2}], ['path', {d: 'M5 15H4a1.5 1.5 0 0 1-1.5-1.5V4A1.5 1.5 0 0 1 4 2.5h9.5A1.5 1.5 0 0 1 15 4v1'}]],
};

export const ICON_NAMES = Object.freeze(Object.keys(SHAPES));

/** Return a fresh decorative <svg>. Unknown names fall back to a dot, never throw. */
export function icon(name, {size = 0, className = 'lh-icon'} = {}) {
  const svg = document.createElementNS(SVG_NS, 'svg');
  const attrs = {viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': '1.7',
    'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true', focusable: 'false', class: className};
  if (size) { attrs.width = String(size); attrs.height = String(size); }
  for (const [k, v] of Object.entries(attrs)) svg.setAttribute(k, v);
  svg.dataset.icon = SHAPES[name] ? name : 'dot';
  for (const [tag, shapeAttrs] of SHAPES[name] || [['circle', {cx: 12, cy: 12, r: 2}]]) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(shapeAttrs)) node.setAttribute(k, String(v));
    svg.appendChild(node);
  }
  return svg;
}
