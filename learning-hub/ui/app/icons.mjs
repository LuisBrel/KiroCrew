/** Original line icons: 24x24 viewBox, stroke = currentColor, always aria-hidden.
 * Shapes are data (tag + attributes), never markup strings, so nothing is parsed. */
const SVG_NS = 'http://www.w3.org/2000/svg';

const SHAPES = {
  cap: [['path', {d: 'M3 6.5 12 3l9 3.5-9 3.5z'}], ['path', {d: 'M7 8.3v5.2c0 1.6 2.2 3 5 3s5-1.4 5-3V8.3'}], ['path', {d: 'M21 6.5v6'}]],
  home: [['path', {d: 'M3.5 11 12 4l8.5 7'}], ['path', {d: 'M6 9.5V20h12V9.5'}], ['path', {d: 'M10 20v-5h4v5'}]],
  book: [['path', {d: 'M4 5.5C6.5 4.3 9.5 4.3 12 6c2.5-1.7 5.5-1.7 8-.5V19c-2.5-1.2-5.5-1.2-8 .5-2.5-1.7-5.5-1.7-8-.5z'}], ['path', {d: 'M12 6v13.5'}]],
  listen: [['path', {d: 'M3.5 9h4l5-4v14l-5-4h-4zM16 9a4.2 4.2 0 0 1 0 6m2.8-8.5a7.5 7.5 0 0 1 0 11'}]],
  panel: [['rect', {x: 3.5, y: 5, width: 17, height: 14, rx: 2}], ['path', {d: 'M14.5 5v14m2-9.5h2m-2 4h2'}]],
  width: [['path', {d: 'M3.5 5v14m17-14v14m-13-7h9M9.5 9.5 7 12l2.5 2.5m5-5L17 12l-2.5 2.5'}]],
  chat: [['path', {d: 'M5 5h14a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 19 16h-7l-4.5 3.5V16H5a1.5 1.5 0 0 1-1.5-1.5v-8A1.5 1.5 0 0 1 5 5z'}]],
  target: [['circle', {cx: 12, cy: 12, r: 8.5}], ['circle', {cx: 12, cy: 12, r: 4.5}], ['circle', {cx: 12, cy: 12, r: 1}]],
  chart: [['path', {d: 'M4 20h16'}], ['path', {d: 'M7 16v-5'}], ['path', {d: 'M12 16V7'}], ['path', {d: 'M17 16v-8'}]],
  list: [['circle', {cx: 5, cy: 7, r: 1}], ['circle', {cx: 5, cy: 12, r: 1}], ['circle', {cx: 5, cy: 17, r: 1}], ['path', {d: 'M9 7h10M9 12h10M9 17h10'}]],
  library: [['rect', {x: 4, y: 4, width: 4, height: 16, rx: 1}], ['rect', {x: 10, y: 4, width: 4, height: 16, rx: 1}], ['path', {d: 'm16.5 5.2 3.6 14.3'}]],
  sparkle: [['path', {d: 'M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 18.5l-1.8-5.9-5.7-1.8L10.2 9z'}], ['path', {d: 'M19 3v3M17.5 4.5h3'}]],
  note: [['path', {d: 'M6 3.5h9l3.5 3.5v13.5H6z'}], ['path', {d: 'M15 3.5V7h3.5'}], ['path', {d: 'M9 12h6M9 15.5h6'}]],
  file: [['path', {d: 'M7 3.5h7l4 4v13H7z'}], ['path', {d: 'M14 3.5v4h4'}], ['circle', {cx: 11.5, cy: 14, r: 2.5}], ['path', {d: 'm13.4 15.8 1.8 1.8'}]],
  tools: [['path', {d: 'M14.5 6.5a3.5 3.5 0 0 0 4.6 4.6L20 12l-8 8-3.5-3.5 8-8z'}], ['path', {d: 'M4 20l4.5-4.5'}], ['path', {d: 'M4 4l5 5'}]],
  gear: [['circle', {cx: 12, cy: 12, r: 3.2}], ['path', {d: 'M12 2.8v2.1M12 19.1v2.1M4.9 4.9l1.5 1.5M17.6 17.6l1.5 1.5M2.8 12h2.1M19.1 12h2.1M4.9 19.1l1.5-1.5M17.6 6.4l1.5-1.5'}], ['circle', {cx: 12, cy: 12, r: 7.2, 'stroke-dasharray': '2.4 2.4'}]],
  menu: [['path', {d: 'M4 7h16M4 12h16M4 17h16'}]],
  search: [['circle', {cx: 11, cy: 11, r: 7}], ['path', {d: 'm20 20-3.5-3.5'}]],
  sun: [['circle', {cx: 12, cy: 12, r: 4}], ['path', {d: 'M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4'}]],
  moon: [['path', {d: 'M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10z'}]],
  auto: [['circle', {cx: 12, cy: 12, r: 8.5}], ['path', {d: 'M12 3.5v17a8.5 8.5 0 0 0 0-17z', fill: 'currentColor', stroke: 'none'}]],
  check: [['path', {d: 'm5 12.5 4.5 4.5L19 7.5'}]],
  'unit-complete': [['rect', {x: 4.5, y: 4, width: 15, height: 16, rx: 2}], ['path', {d: 'm8 12 2.8 2.8 5.2-5.2'}]],
  chevron: [['path', {d: 'm9 6 6 6-6 6'}]],
  arrow: [['path', {d: 'M5 12h14'}], ['path', {d: 'm13 6 6 6-6 6'}]],
  retry: [['path', {d: 'M4.5 12a7.5 7.5 0 1 0 2.2-5.3'}], ['path', {d: 'M4.5 4.5v3.8h3.8'}]],
  alert: [['circle', {cx: 12, cy: 12, r: 8.5}], ['path', {d: 'M12 7.5v5.5'}], ['path', {d: 'M12 16.2v.3'}]],
  'tool-spinner': [['path', {d: 'M20.2 12a8.2 8.2 0 1 1-2.4-5.8'}]],
  'tool-check': [['circle', {cx: 12, cy: 12, r: 8.5}], ['path', {d: 'm7.5 12.2 3 3 6-6.4'}]],
  'tool-alert': [['circle', {cx: 12, cy: 12, r: 8.5}], ['path', {d: 'M12 7.5v5.3'}], ['circle', {cx: 12, cy: 16.3, r: .55, fill: 'currentColor'}]],
  bug: [['path', {d: 'M9 8.5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z'}], ['path', {d: 'M7.5 10H4m3.5 4H3.5m13-4H20m-3.5 4h4M9 7 7 4.5m8 2.5 2-2.5M8 18l-2 2m10-2 2 2M12 5V2.5'}]],
  close: [['path', {d: 'M6 6l12 12M18 6 6 18'}]],
  plus: [['path', {d: 'M12 5v14M5 12h14'}]],
  edit: [['path', {d: 'm14.5 5.5 4 4M5 19l4.5-1L20 7.5 16.5 4 6 14.5z'}]],
  trash: [['path', {d: 'M4.5 7h15'}], ['path', {d: 'M9.5 4h5'}], ['path', {d: 'M7 7v12a1.5 1.5 0 0 0 1.5 1.5h7A1.5 1.5 0 0 0 17 19V7'}], ['path', {d: 'M10 11v5M14 11v5'}]],
  code: [['path', {d: 'm8 7-5 5 5 5m8-10 5 5-5 5m-3.5-12-3 14'}]],
  expand: [['path', {d: 'M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5'}]],
  collapse: [['path', {d: 'M4 9h5V4m11 5h-5V4M9 20v-5H4m11 5v-5h5'}]],
  swap: [['path', {d: 'M7 7h12l-3.5-3.5'}], ['path', {d: 'M17 17H5l3.5 3.5'}]],
  mic: [['rect', {x: 9, y: 3.5, width: 6, height: 10, rx: 3}], ['path', {d: 'M6 10.5a6 6 0 0 0 12 0'}], ['path', {d: 'M12 16.5v4M9 20.5h6'}]],
  copy: [['rect', {x: 9, y: 9, width: 11, height: 11, rx: 2}], ['path', {d: 'M5 15H4a1.5 1.5 0 0 1-1.5-1.5V4A1.5 1.5 0 0 1 4 2.5h9.5A1.5 1.5 0 0 1 15 4v1'}]],
  'mode-normal': [['path', {d: 'M5 5.5h14a1.5 1.5 0 0 1 1.5 1.5v7.5A1.5 1.5 0 0 1 19 16H9l-4 3.5V16H5a1.5 1.5 0 0 1-1.5-1.5V7A1.5 1.5 0 0 1 5 5.5z'}], ['path', {d: 'M8.5 10.5h7'}]],
  'mode-debate': [['path', {d: 'M12 4v16M6 20h12M4.5 8h15'}], ['path', {d: 'm4.5 8-2.2 5h4.4z'}], ['path', {d: 'm19.5 8-2.2 5h4.4z'}]],
  'mode-coach': [['circle', {cx: 12, cy: 12, r: 8.5}], ['polygon', {points: '15.2,8.8 13.4,13.4 8.8,15.2 10.6,10.6'}]],
  'mode-apply': [['path', {d: 'm8.5 8.5-4 3.5 4 3.5M15.5 8.5l4 3.5-4 3.5M13 6.5l-2 11'}]],
  'mode-guided': [['path', {d: 'M6.5 18.5h11'}], ['circle', {cx: 7.5, cy: 14.5, r: 1.5}], ['path', {d: 'M9 13.5l3-3.5 3 2 3-4.5'}], ['circle', {cx: 18, cy: 7.5, r: 1.5}]],
  'mode-case-study': [['rect', {x: 3.5, y: 7, width: 17, height: 12.5, rx: 2}], ['path', {d: 'M8.5 7V5a1 1 0 0 1 1-1h5a1 1 0 0 1 1 1v2M4 12.5h16M10.5 12.5v2h3v-2'}]],
  'mode-portfolio': [['path', {d: 'M3.5 18V6.5a2 2 0 0 1 2-2H9l2 2h6.5a2 2 0 0 1 2 2V10'}], ['path', {d: 'M5 10h14.5a1.5 1.5 0 0 1 1.4 2l-2 6a2 2 0 0 1-1.9 1.5H5a1.5 1.5 0 0 1-1.5-1.8l1-6.5A1.5 1.5 0 0 1 5 10z'}]],
  'mode-project-report': [['path', {d: 'M6 3.5h8l4 4V20H6zM14 3.5v4h4M9 16.5v-2m3 2V12m3 4.5v-3'}]],
  'mode-research-essay': [['path', {d: 'M5.5 20V4h8.5l4 4v2M14 4v4h4M8.5 9h3m-3 3.5h2M5.5 20h5'}], ['circle', {cx: 15.5, cy: 15.5, r: 3.5}], ['path', {d: 'm18 18 3 3'}]],
  'mode-oral-defense': [['rect', {x: 3.5, y: 4.5, width: 17, height: 11, rx: 1.5}], ['path', {d: 'M12 15.5v4.5M8 20h8M7.5 12l3-3 2.5 2 3.5-3'}]],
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
