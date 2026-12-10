/** One renderer client (PLAN B4, a3 C36). Tutor replies, notes, .md sources and
 * artifact text all go to the app's own server renderer (POST /render, which is
 * backend/render_bridge.py over A4's engines) through api.mjs: batched per tick,
 * cached, and filtered again here before anything touches the page. When the
 * renderer cannot be reached the text shows escaped, never as raw markup (C1-C8).
 * The reader and chat stylesheet lives here too, scoped to .lh-app. */
import {h} from './dom.mjs';

export const BATCH_CHARS = 90000;   // server.py MAX_BODY is 128 KiB per request
export const BATCH_ITEMS = 100;     // render_bridge.MAX_ITEMS
const CACHE_MAX = 400;
const DENY = new Set(['script', 'style', 'link', 'iframe', 'frame', 'frameset', 'object', 'embed', 'applet', 'img',
  'image', 'picture', 'video', 'audio', 'source', 'track', 'base', 'meta', 'form', 'textarea', 'select',
  'option', 'foreignobject', 'use', 'animate', 'animatemotion', 'animatetransform', 'set', 'portal', 'template', 'noscript']);
const URL_ATTRS = new Set(['href', 'xlink:href', 'src', 'srcset', 'action', 'formaction', 'poster', 'background']);
const SAFE_URL = /^(?:#[A-Za-z0-9_.:-]{1,128}|https?:\/\/[^\s"'<>]{1,2000})$/i;
const BAD_VALUE = /javascript:|vbscript:|data:|expression\s*\(/i;
const LOCAL_URL = /url\(\s*#[A-Za-z0-9_.:-]{1,128}\s*\)/gi;
/** The only style values A4's engines write outside SVG (table/array alignment, \\boxed);
 * any other inline style outside an <svg> is dropped, so no fragment can cover the page. */
const ENGINE_STYLE = /^(?:text-align:(?:left|center|right)|border:1px solid;padding:0\.15em 0\.3em);?$/;

/** A4's SVG stylesheet: every rule scoped to .lhv, nothing that can load or escape. */
export function styleOk(css) {
  const s = String(css || '');
  if (/[@<\\]|url\s*\(|expression|behavior/i.test(s)) return false;
  if (s.replace(/[^{}]+\{[^{}]*\}/g, '').trim()) return false;
  const selectors = Array.from(s.matchAll(/([^{}]+)\{[^{}]*\}/g), m => m[1]);
  return selectors.every(sel => sel.split(',').every(part => part.trim().startsWith('.lhv')));
}

/** Server HTML -> a fragment with anything that could run, load or submit removed.
 * Parsing happens in an inert <template>, so nothing loads before it is filtered. */
export function sanitize(html, doc = document) {
  const t = doc.createElement('template');
  t.innerHTML = String(html ?? '');
  for (const el of Array.from(t.content.querySelectorAll('*'))) {
    const name = el.localName.toLowerCase();
    if (DENY.has(name) && !(name === 'style' && el.closest('svg') && styleOk(el.textContent))) { el.remove(); continue; }
    if (name === 'input' && String(el.getAttribute('type') || '').toLowerCase() !== 'checkbox') { el.remove(); continue; }
    if (name === 'button' && String(el.getAttribute('type') || '').toLowerCase() !== 'button') { el.remove(); continue; }
    for (const attr of Array.from(el.attributes)) {
      const n = attr.name.toLowerCase(), v = attr.value;
      if (n.startsWith('on') || (URL_ATTRS.has(n) && !SAFE_URL.test(v.trim()))
        || BAD_VALUE.test(v) || /url\s*\(/i.test(v.replace(LOCAL_URL, ''))
        || (n === 'style' && !el.closest('svg') && !ENGINE_STYLE.test(v.trim()))) el.removeAttribute(attr.name);
    }
    if (name === 'a' && /^https?:/i.test(el.getAttribute('href') || '')) {
      el.setAttribute('target', '_blank');
      el.setAttribute('rel', 'noopener noreferrer');
    }
  }
  return t.content;
}

/** The fallback: escaped paragraphs (or one code block), built from text nodes only. */
export function escapedFragment(text, {kind = 'markdown'} = {}, doc = document) {
  const frag = doc.createDocumentFragment();
  const s = String(text ?? '');
  if (kind === 'code') { frag.appendChild(h('pre', {class: 'md-code'}, h('code', {text: s}))); return frag; }
  if (kind === 'markdown' && /(?:`{3,}|~{3,})[ \t]*lh-scenario\b/i.test(s)) {
    frag.appendChild(h('p', {class: 'lh-truncated', attrs: {role: 'note'}, text: 'This interactive example could not be displayed.'}));
    return frag;
  }
  for (const para of s.replace(/\r\n/g, '\n').split(/\n\s*\n/)) {
    if (!para.trim()) continue;
    const p = h('p');
    para.trim().split('\n').forEach((line, i) => { if (i) p.appendChild(h('br')); p.appendChild(doc.createTextNode(line)); });
    frag.appendChild(p);
  }
  return frag;
}

function cacheKey(text, o) { return `${o.kind || 'markdown'}|${o.lang || ''}|${o.display ? 1 : 0}|${o.scenario || ''}|${text}`; }

/** Split queued texts into requests the server accepts (item and byte caps). */
export function batches(items, {maxChars = BATCH_CHARS, maxItems = BATCH_ITEMS} = {}) {
  const out = [];
  let cur = [], size = 0;
  for (const item of items) {
    const n = item.text.length;
    if (cur.length && (cur.length >= maxItems || size + n > maxChars)) { out.push(cur); cur = []; size = 0; }
    cur.push(item); size += n;
  }
  if (cur.length) out.push(cur);
  return out;
}

/** createRenderClient(api) -> {html, fragment, into}. `api` is api.mjs's createApi(). */
export function createRenderClient(api, {win = globalThis} = {}) {
  const cache = new Map();
  let queue = [], scheduled = false, n = 0;
  const stats = {requests: 0, failures: 0};

  async function send(group) {
    stats.requests += 1;
    try {
      const out = await api.render({items: group.map(i => ({id: i.id, text: i.text, ...i.opts}))});
      const byId = new Map((Array.isArray(out?.items) ? out.items : []).map(r => [r.id, r]));
      for (const i of group) {
        const r = byId.get(i.id);
        if (r && typeof r.html === 'string') {
          // The whole server render object is kept (R16: H3's offers ride on it to ctx.onReply);
          // only the per-request id is dropped, since a cached value serves many requests.
          const {id: _id, ...rest} = r;
          const value = Object.freeze({...rest, html: r.html, engine: r.engine || 'markdown', truncated: !!r.truncated,
            offers: Array.isArray(r.offers) ? r.offers : []});
          cache.set(i.key, value);
          if (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
          i.resolve(value);
        } else i.resolve(null);
      }
    } catch {
      stats.failures += 1;
      for (const i of group) i.resolve(null);
    }
  }
  function flush() {
    scheduled = false;
    const items = queue; queue = [];
    for (const group of batches(items)) send(group);
  }
  /** {html, engine, truncated} from the server renderer, or null when it is unavailable. */
  function html(text, opts = {}) {
    const s = String(text ?? '');
    const o = {kind: opts.kind || 'markdown', ...(opts.lang ? {lang: opts.lang} : {}), ...(opts.display ? {display: true} : {}),
      ...(opts.scenario ? {scenario: opts.scenario} : {})};
    const key = cacheKey(s, o);
    if (cache.has(key)) return Promise.resolve(cache.get(key));
    if (s.length > BATCH_CHARS) return Promise.resolve(null); // too large for one request: escaped
    return new Promise(resolve => {
      queue.push({id: `r${(n += 1)}`, text: s, opts: o, key, resolve});
      if (!scheduled) { scheduled = true; win.setTimeout(flush, 0); }
    });
  }
  async function fragment(text, opts = {}) {
    const r = await html(text, opts);
    return r ? sanitize(r.html) : escapedFragment(text, opts);
  }
  /** Render text into an element; data-render says which path ran ("engine"|"escaped"). */
  async function into(el, text, opts = {}) {
    return (await intoResult(el, text, opts)).el;
  }
  /** As into(), and also hand back the server's render object for this text (its html,
   * engine, truncated, offers and any other field), or null when the text showed escaped. */
  async function intoResult(el, text, opts = {}) {
    const r = await html(text, opts);
    el.replaceChildren(r ? sanitize(r.html) : escapedFragment(text, opts));
    el.dataset.render = r ? 'engine' : 'escaped';
    if (r && r.truncated) el.dataset.truncated = 'true';
    return {el, render: r};
  }
  return {html, fragment, into, intoResult, stats, cache};
}

/** Give every code block in a rendered fragment a Copy button (R15 G4). Built from DOM
 * nodes, never markup; it copies the block's text only. Without clipboard access the
 * code is selected instead, so the learner can copy it with the keyboard. */
export function enhanceCode(root, {win = globalThis, onWorksheet = null} = {}) {
  const doc = root.ownerDocument || document;
  for (const pre of Array.from(root.querySelectorAll('pre'))) {
    if (pre.closest('[data-lh-fallback="true"], .lh-code')) continue;
    const wrap = h('div', {class: 'lh-code'});
    pre.replaceWith(wrap);
    const header = h('div', {class: 'lh-code-head'});
    if (pre.dataset.lang) header.appendChild(h('span', {text: pre.dataset.lang}));
    const copy = h('button', {type: 'button', class: 'lh-copy', text: 'Copy', attrs: {'aria-label': 'Copy this code', title: 'Copy this code'}});
    const copyStatus = h('span', {class: 'lh-vh', attrs: {role: 'status'}});
    let reset;
    copy.addEventListener('click', async () => {
      const text = (pre.querySelector('code') || pre).textContent;
      let ok = false;
      try { await win.navigator.clipboard.writeText(text); ok = true; } catch { ok = false; }
      if (!ok) {
        try { const range = doc.createRange(); range.selectNodeContents(pre); const sel = win.getSelection(); sel.removeAllRanges(); sel.addRange(range); } catch { /* nothing to select */ }
      }
      copy.textContent = ok ? 'Copied' : 'Selected: copy it';
      copyStatus.textContent = copy.textContent;
      copy.dataset.state = ok ? 'copied' : 'selected';
      win.clearTimeout(reset);
      reset = win.setTimeout(() => {
        copy.textContent = 'Copy';
        copyStatus.textContent = '';
        delete copy.dataset.state;
      }, ok ? 1500 : 2000);
    });
    header.append(copy);
    if (onWorksheet && /^(?:python3?|py|sql|sqlite3?)$/i.test(pre.dataset.lang || '')) {
      const use = h('button', {type: 'button', class: 'lh-copy', text: 'Try in worksheet',
        attrs: {title: 'Open this code for editing and running'}});
      use.addEventListener('click', () => onWorksheet(pre.dataset.lang, (pre.querySelector('code') || pre).textContent));
      header.append(use);
    }
    wrap.append(header, copyStatus, pre);
  }
  return root;
}

/** Present wide reply tables as labeled rows on phones while preserving table navigation. */
export function enhanceTutorTables(root) {
  for (const table of root.querySelectorAll('.md-table > table')) {
    // Markdown cells often use a line break for multiple steps. Leave literal code
    // and formulas intact and build the break with DOM nodes after sanitizing.
    if (/<br/i.test(table.textContent)) {
      const walker = table.ownerDocument.createTreeWalker(table, NodeFilter.SHOW_TEXT);
      let node = walker.nextNode();
      while (node) {
        const text = node;
        node = walker.nextNode();
        if (text.parentElement.closest('code, pre, math, svg')) continue;
        const parts = text.data.split(/<br\s*\/?>/gi);
        if (parts.length > 1) text.replaceWith(...parts.flatMap((part, index) => index ? [h('br'), part] : [part]));
      }
    }
    const header = table.tHead?.rows[0];
    if (!header || header.cells.length < 3) continue;
    table.classList.add('lh-tutor-wide-table');
    table.setAttribute('role', 'table');
    for (const group of [table.tHead, ...table.tBodies]) {
      group.setAttribute('role', 'rowgroup');
      for (const row of group.rows) {
        row.setAttribute('role', 'row');
        for (const [index, cell] of Array.from(row.cells).entries()) {
          if (group === table.tHead) {
            cell.setAttribute('role', 'columnheader');
            cell.scope = 'col';
            continue;
          }
          cell.setAttribute('role', 'cell');
          const label = h('span', {class: 'lh-tutor-table-label', attrs: {'aria-hidden': 'true', inert: true}});
          for (const node of header.cells[index]?.childNodes ?? []) {
            label.appendChild(node.cloneNode(true));
          }
          for (const node of label.querySelectorAll('[id]')) node.removeAttribute('id');
          const value = h('div', {class: 'lh-tutor-table-value'}, ...cell.childNodes);
          cell.replaceChildren(label, value);
        }
      }
    }
  }
}

/** Add the reader/chat stylesheet once per document (constructable sheet first, so a
 * host CSP without 'unsafe-inline' styles still applies it). */
const STYLED = new WeakSet();
export function ensureStyles(root) {
  const doc = root.ownerDocument || document;
  if (STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(READER_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhReader: 'learning-hub'}, text: READER_CSS}));
  }
}


/* ------------------------------------------------------------------ stylesheet */
const CSS_RICH = `
.lh-app { --lh-tok-kw: #8a3b12; --lh-tok-str: #2f6b2a; --lh-tok-num: #7a4a00; --lh-tok-com: #5f6b66; --lh-tok-fn: #1f5f8b;
  --lh-tok-bi: #6b3fa0; --lh-tok-lit: #a3312b; --lhv-accent: var(--lh-accent); --lhv-accent-2: var(--lh-success);
  --lhv-card: color-mix(in srgb, var(--lh-text) 5%, transparent); --lhv-line: var(--lh-text); --lhv-ink: var(--lh-text); --lhv-paper: var(--lh-card);
  --lhv-tint: color-mix(in srgb, var(--lh-accent) 14%, transparent); --lhv-tint-2: color-mix(in srgb, var(--lh-success) 14%, transparent);
  --lhv-on-accent: var(--lh-on-accent); --lh-mark-bg: #fff1a8; --lh-mark-fg: #1d2321; }
.lh-app[data-theme="dark"] { --lh-tok-kw: #f2a37c; --lh-tok-str: #9fd38f; --lh-tok-num: #f2c66d; --lh-tok-com: #9aa7a1;
  --lh-tok-fn: #8cc4f0; --lh-tok-bi: #c9a6f2; --lh-tok-lit: #f59b93; --lh-mark-bg: #5c4c10; --lh-mark-fg: #fff6d5; }

.lh-app .lh-rich { line-height: 1.7; overflow-wrap: anywhere; }
.lh-app .lh-rich > :first-child { margin-top: 0; }
.lh-app .lh-rich > :last-child { margin-bottom: 0; }
.lh-app .lh-rich p { margin: 0 0 10px; }
.lh-app .lh-rich h1, .lh-app .lh-rich h2, .lh-app .lh-rich h3, .lh-app .lh-rich h4, .lh-app .lh-rich h5, .lh-app .lh-rich h6 { margin: 16px 0 6px; line-height: 1.35; }
.lh-app .lh-rich h1, .lh-app .lh-rich h2 { font: 400 20px/1.35 var(--lh-serif); }
.lh-app .lh-rich h3 { font-size: 15px; font-weight: 650; }
.lh-app .lh-rich h4, .lh-app .lh-rich h5, .lh-app .lh-rich h6 { font-size: 14px; font-weight: 650; }
.lh-app .lh-rich ul { margin: 0 0 10px; padding-left: 22px; list-style: disc; }
.lh-app .lh-rich ol { margin: 0 0 10px; padding-left: 22px; list-style: decimal; }
.lh-app .lh-rich li { margin: 8px 0; line-height: 1.75; }
.lh-app .lh-rich li > p { margin: 0 0 4px; }
.lh-app .lh-rich blockquote { margin: 10px 0; padding: 4px 14px; border-left: 3px solid var(--lh-border); color: var(--lh-muted); }
.lh-app .lh-rich a, .lh-app .lh-reader a { color: var(--lh-accent); text-underline-offset: 2px; }
.lh-app .lh-rich code, .lh-app .lh-reader code { font-family: var(--lh-mono); font-size: .9em; padding: 1px 5px; border-radius: 4px; background: var(--lh-code-bg); }
.lh-app .lh-rich pre, .lh-app .lh-reader pre { margin: 12px 0; padding: 12px 14px; overflow-x: auto; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r-md); background: var(--lh-code-bg); font: 13px/1.6 var(--lh-mono); color: var(--lh-text); tab-size: 4; white-space: pre; }
.lh-app .lh-rich pre code, .lh-app .lh-reader pre code { padding: 0; background: none; font-size: inherit; }
.lh-app pre.md-code[data-lang]::before { content: attr(data-lang); display: block; margin: -4px 0 8px; font: 650 11px/1.4 var(--lh-sans);
  letter-spacing: .8px; text-transform: uppercase; color: var(--lh-muted); }
.lh-app .tok-kw { color: var(--lh-tok-kw); font-weight: 600; }
.lh-app .tok-str { color: var(--lh-tok-str); }
.lh-app .tok-num, .lh-app .tok-dec { color: var(--lh-tok-num); }
.lh-app .tok-com { color: var(--lh-tok-com); font-style: italic; }
.lh-app .tok-fn, .lh-app .tok-key { color: var(--lh-tok-fn); }
.lh-app .tok-bi, .lh-app .tok-var { color: var(--lh-tok-bi); }
.lh-app .tok-lit { color: var(--lh-tok-lit); }
.lh-app .md-table, .lh-app .lh-reader .scroll { overflow-x: auto; margin: 10px 0; }
.lh-app .lh-rich table, .lh-app .lh-reader table { width: 100%; border-collapse: collapse; font-size: 13px; }
.lh-app .lh-rich th, .lh-app .lh-rich td, .lh-app .lh-reader th, .lh-app .lh-reader td { padding: 6px 10px; border-bottom: 1px solid var(--lh-border); text-align: left; vertical-align: top; }
.lh-app .lh-rich th, .lh-app .lh-reader th { font-weight: 650; color: var(--lh-muted); font-size: 12px; }
.lh-app .lh-tutor-table-label { display: none; }
@container (max-width: 560px) {
  .lh-app .lh-tutor-wide-table { display: block; }
  .lh-app .lh-tutor-wide-table thead {
    position: absolute; inline-size: 1px; block-size: 1px; overflow: hidden; clip-path: inset(50%);
  }
  .lh-app .lh-tutor-wide-table :is(tbody, tr) { display: block; }
  .lh-app .lh-tutor-wide-table tbody tr { padding-block: 6px; border-block-end: 1px solid var(--lh-border); }
  .lh-app .lh-tutor-wide-table tbody td {
    display: grid; grid-template-columns: minmax(0, 5.5rem) minmax(0, 1fr);
    gap: 8px; padding: 3px 4px; border: 0;
  }
  .lh-app .lh-tutor-table-label {
    display: block; color: var(--lh-muted); font-size: 12px; font-weight: 650; line-height: 1.5; text-align: start;
  }
  .lh-app .lh-tutor-table-value { text-align: start; }
}
.lh-app math { font-size: 1.12em; font-family: "STIX Two Math", "Cambria Math", "Latin Modern Math", math; line-height: 1.25; }
.lh-app math .md-math-cases mtd { padding-block: .12em; }
.lh-app math .md-math-cases mtd + mtd { padding-inline-start: .7em; }
.lh-app math mfrac > * { font-size: .88em; }
.lh-app .lh-reader .tag math { font-size: 1.02em; }
.lh-app math msub > :last-child, .lh-app math msup > :last-child,
.lh-app math munder > :last-child, .lh-app math mover > :last-child,
.lh-app math munderover > :nth-child(n+2) { font-size: .82em; }
.lh-app annotation { display: none; }
.lh-app .md-math, .lh-app .lh-reader .expr { margin: 12px 0; padding-inline: 16px; overflow-x: auto; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r-md); background: var(--lh-bg); max-width: 100%; box-sizing: border-box; }
.lh-app math[display="block"], .lh-app .md-math > math, .lh-app .lh-reader .expr math { display: block math; overflow-x: auto; font-size: 1.24em; padding: 2px 0; }
.lh-app .lh-rich math:not([display="block"]) { display: math; math-style: compact; overflow: visible; font-size: 1.04em; padding: 0; vertical-align: baseline; }
.lh-app .md-math-error { color: var(--lh-text); }
.lh-app .lh-rich mark, .lh-app .lh-reader mark { background: var(--lh-mark-bg); color: var(--lh-mark-fg); padding: 0 2px; border-radius: 3px; }
.lh-app .lh-reader mark.lh-search-hit { background: #ffe37a; color: #1d2321; box-shadow: 0 0 0 1px color-mix(in srgb, var(--lh-accent) 45%, transparent); font-weight: 600; }
.lh-app[data-theme="dark"] .lh-reader mark.lh-search-hit { background: #6b5814; color: #fff6d5; }
.lh-app .lh-truncated { color: var(--lh-muted); font-style: italic; }

/* Study reader: A3's section fragment, styled with the app tokens */
.lh-app .lh-reader { font-size: 15px; line-height: 1.75; max-width: 76ch; }
.lh-app .lh-reader .lesson > header.lh { display: none; }
.lh-app .lh-reader h4 { font: 400 20px/1.35 var(--lh-serif); margin: 24px 0 8px; }
.lh-app .lh-reader h5 { font-size: 14px; font-weight: 650; margin: 14px 0 4px; }
.lh-app .lh-reader p { margin: 0 0 12px; }
.lh-app .lh-reader ul, .lh-app .lh-reader ol { margin: 0 0 12px; padding-left: 22px; }
.lh-app .lh-reader .kv .k { font-weight: 650; margin-right: 4px; }
.lh-app .lh-reader .focus { margin: 0 0 20px; padding: 16px 20px; border: 1px solid color-mix(in srgb, var(--lh-accent) 30%, var(--lh-border));
  border-left: 4px solid var(--lh-accent); border-radius: var(--lh-r-card); background: var(--lh-soft); }
.lh-app .lh-reader .focus h5 { margin-top: 10px; }
.lh-app .lh-reader .prio { display: inline-flex; gap: 6px; align-items: center; font-size: 12px; font-weight: 650; }
.lh-app .lh-reader .prio .v { padding: 2px 9px; border-radius: var(--lh-r-sm); color: var(--lh-danger);
  background: color-mix(in srgb, var(--lh-danger) 9%, var(--lh-card)); border: 1px solid color-mix(in srgb, var(--lh-danger) 22%, var(--lh-card)); }
.lh-app .lh-reader .prio-medium .v, .lh-app .lh-reader .prio-med .v { color: var(--lh-warning);
  background: color-mix(in srgb, var(--lh-warning) 9%, var(--lh-card)); border-color: color-mix(in srgb, var(--lh-warning) 24%, var(--lh-card)); }
.lh-app .lh-reader .prio-low .v { color: var(--lh-muted); background: var(--lh-card); border-color: var(--lh-border); }
.lh-app .lh-reader .reading .chunk h5, .lh-app .lh-reader .subhead { color: var(--lh-accent); }
.lh-app .lh-reader .em { border-bottom: 2px solid color-mix(in srgb, var(--lh-warning) 60%, transparent); }
.lh-app .lh-reader .caution { margin: 16px 0; padding: 12px 16px; border: 1px solid color-mix(in srgb, var(--lh-warning) 30%, var(--lh-border));
  border-left: 4px solid var(--lh-warning); border-radius: var(--lh-r-md); background: color-mix(in srgb, var(--lh-warning) 7%, var(--lh-card)); }
.lh-app .lh-reader .caution .mistake::before { content: "✗ "; color: var(--lh-danger); font-weight: 700; }
.lh-app .lh-reader .caution .fix::before { content: "✓ "; color: var(--lh-success); font-weight: 700; }
.lh-app .lh-reader .note, .lh-app .lh-reader .grp.role-howto, .lh-app .lh-reader .grp.role-alternatives,
.lh-app .lh-reader .grp.role-exam-phrasing { margin: 16px 0; padding: 16px 18px; border-radius: var(--lh-r-card); background: var(--lh-soft); border: 1px solid var(--lh-border); min-width: 0; max-width: 100%; }
.lh-app .lh-reader .grp.role-howto { border-left: 4px solid var(--lh-accent); }
.lh-app .lh-reader .grp.role-alternatives { border-left: 4px solid var(--lh-success); }
.lh-app .lh-reader .grp.role-exam-phrasing { border-left: 4px solid var(--lh-warning); }
.lh-app .lh-reader .grp.role-howto > h4, .lh-app .lh-reader .grp.role-alternatives > h4,
.lh-app .lh-reader .grp.role-exam-phrasing > h4 { margin-top: 0; }
.lh-app .lh-reader .howto-card { margin: 12px 0; padding: 14px 16px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); display: grid; gap: 8px; min-width: 0; }
.lh-app .lh-reader .howto-title { margin: 0; font: 650 15px/1.35 var(--lh-sans); color: var(--lh-accent); }
.lh-app .lh-reader .howto-when, .lh-app .lh-reader .howto-cons, .lh-app .lh-reader .howto-sheet,
.lh-app .lh-reader .howto-fix, .lh-app .lh-reader .howto-links { margin: 0; padding: 8px 12px; border-radius: var(--lh-r-sm); background: var(--lh-soft); font-size: 13.5px; overflow-wrap: anywhere; }
.lh-app .lh-reader .howto-when > :first-child, .lh-app .lh-reader .howto-cons > :first-child,
.lh-app .lh-reader .howto-sheet > :first-child, .lh-app .lh-reader .howto-fix > :first-child,
.lh-app .lh-reader .howto-links > :first-child { margin-top: 0; }
.lh-app .lh-reader .howto-when > :last-child, .lh-app .lh-reader .howto-cons > :last-child,
.lh-app .lh-reader .howto-sheet > :last-child, .lh-app .lh-reader .howto-fix > :last-child,
.lh-app .lh-reader .howto-links > :last-child { margin-bottom: 0; }
.lh-app .lh-reader .howto-sheet { border-left: 3px solid var(--lh-accent); }
.lh-app .lh-reader .howto-fix { border-left: 3px solid var(--lh-warning); background: color-mix(in srgb, var(--lh-warning) 7%, var(--lh-card)); }
.lh-app .lh-reader .howto-steps { margin: 4px 0; padding-left: 22px; display: grid; gap: 6px; }
.lh-app .lh-reader .howto-steps > li { padding-left: 4px; overflow-wrap: anywhere; }
.lh-app .lh-reader .howto-step-title { display: block; margin-bottom: 2px; color: var(--lh-text); }
.lh-app .lh-reader .howto-step-why { margin-top: 2px; font-size: 13px; color: var(--lh-muted); }
.lh-app .lh-reader .formula, .lh-app .lh-reader .worked, .lh-app .lh-reader .lab, .lh-app .lh-reader .qa, .lh-app .lh-reader .dialogue,
.lh-app .lh-reader .visual, .lh-app .lh-reader .card { margin: 14px 0; padding: 14px 16px; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r-md); background: var(--lh-card); min-width: 0; max-width: 100%; overflow: visible; }
.lh-app .lh-reader .worked { border-left: 4px solid var(--lh-success); }
.lh-app .lh-reader .worked.is-tricky { border-left: 4px solid var(--lh-warning); }
.lh-app .lh-reader .worked .exam-phrasing { margin: 8px 0; padding: 8px 12px; border-left: 3px solid var(--lh-accent); border-radius: var(--lh-r-sm); background: var(--lh-soft); font-size: 13.5px; }
.lh-app .lh-reader .worked.is-tricky .exam-phrasing { border-left-color: var(--lh-warning); }
.lh-app .lh-reader .worked .exam-phrasing > :first-child { margin-top: 0; }
.lh-app .lh-reader .worked .exam-phrasing > :last-child { margin-bottom: 0; }
.lh-app .lh-reader .lab { border-left: 4px solid var(--lh-accent); }
.lh-app .lh-reader .labkind, .lh-app .lh-reader .qid, .lh-app .lh-reader .lbl { font-size: 11px; letter-spacing: .6px; text-transform: uppercase; color: var(--lh-muted); }
.lh-app .lh-reader figure.fig figcaption { display: flex; flex-wrap: wrap; gap: 6px 8px; align-items: baseline; margin-bottom: 10px; font-size: 13px; color: var(--lh-text); }
.lh-app .lh-reader .fignum { font-size: 11px; font-weight: 700; color: var(--lh-accent); letter-spacing: .4px; text-transform: uppercase; }
.lh-app .lh-reader .figkind { padding: 1px 8px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-pill); font-size: 11px; color: var(--lh-muted); background: var(--lh-soft); }
.lh-app .lh-reader .vt { font-weight: 650; }
.lh-app .lh-reader .readfig { margin-top: 10px; }
.lh-app .lh-reader .rf-h { font-size: 11px; font-weight: 650; text-transform: uppercase; letter-spacing: .5px; color: var(--lh-muted); margin: 0 0 2px; }
.lh-app .lh-reader .practice > h4::before { content: "✎ "; color: var(--lh-accent); }
.lh-app .lh-reader .practice .qa { background: var(--lh-bg); }
.lh-app .lh-reader .qline { font-weight: 600; }
.lh-app .lh-reader p math, .lh-app .lh-reader li math, .lh-app .lh-reader td math { math-style: compact; font-size: .98em; vertical-align: baseline; }
.lh-app .lh-reader .expr math, .lh-app .lh-reader .rwork math { math-style: normal; font-size: 1.08em; }
.lh-app .lh-reader .u0-figure { margin: 14px 0; padding: 14px 16px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); }
.lh-app .lh-reader .u0-svg-wrap { overflow-x: auto; color: var(--lh-text); }
.lh-app .lh-reader .u0-svg-wrap svg { display: block; max-width: 100%; height: auto; margin: 0 auto; }
.lh-app .lh-reader .u0-figcap { margin-top: 8px; font-size: 12.5px; color: var(--lh-muted); text-align: center; }
.lh-app .lh-reader .u0-fold > summary { font-size: 13px; padding: 6px 12px; }
.lh-app .lh-reader details { margin: 8px 0 2px; }
.lh-app .lh-reader details > summary { display: inline-flex; gap: 6px; align-items: center; padding: 4px 10px; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r-sm); background: var(--lh-card); font-size: 12px; font-weight: 600; cursor: pointer; list-style: none; }
.lh-app .lh-reader details > summary::-webkit-details-marker { display: none; }
.lh-app .lh-reader details[open] > summary { color: var(--lh-accent); border-color: var(--lh-accent); }
.lh-app .lh-reader details[open] > :not(summary) { margin: 8px 0 2px; padding: 10px 12px; border-left: 3px solid var(--lh-accent);
  background: var(--lh-card); border-radius: 0 var(--lh-r) var(--lh-r) 0; }
.lh-app .lh-reader details.hint > summary::before { content: "💡"; }
.lh-app .lh-reader details.answer > summary::before, .lh-app .lh-reader details.solution > summary::before { content: "✔"; }
.lh-app .lh-reader .visual .svg { color: var(--lh-text); overflow-x: auto; }
.lh-app .lh-reader .visual svg { display: block; max-width: 100%; height: auto; margin: 0 auto; }
.lh-app .lh-reader .visual .cap, .lh-app .lh-reader figcaption { font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-scenario { margin-block: 12px; padding: 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); overflow-wrap: anywhere; }
.lh-app .lh-scenario-title { font-weight: 700; }
.lh-app .lh-scenario details + details { margin-block-start: 6px; }
.lh-app .lh-scenario summary { box-sizing: border-box; min-height: 44px; padding: 10px 12px; cursor: pointer;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r-sm); font-weight: 650; }
.lh-app .lh-scenario details[open] > summary { border-color: var(--lh-accent); }
.lh-app .lh-scenario summary:focus-visible { outline: 2px solid var(--lh-accent); outline-offset: 2px; }
.lh-app .lh-scenario-body { padding: 6px 12px 10px; }
.lh-app .lh-scenario-body > p { white-space: pre-line; }
.lh-app .lh-scenario-swatch { width: min(100%, 12rem); height: auto; display: block; border: 1px solid var(--lh-border); border-radius: 5px; }
.lh-app .lh-proportion-controls { display: grid; gap: 6px; margin-block: 8px; }
.lh-app .lh-proportion-controls input { box-sizing: border-box; min-inline-size: 0; max-inline-size: 100%; min-block-size: 44px; }
.lh-app .lh-proportion-controls input[type=range] { inline-size: 100%; margin: 0; accent-color: var(--lh-accent); }
.lh-app .lh-proportion-controls input[type=number] { padding: 6px 10px; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r); background: var(--lh-card); color: var(--lh-text); font: inherit; }
.lh-app .lh-proportion-controls input:focus-visible { outline: 2px solid var(--lh-accent); outline-offset: 2px; }
.lh-app [data-part="proportion-result"][hidden] { display: none; }
.lh-app [data-part="proportion"] > .lh-feedback:empty { margin: 0; }
.lh-app .lh-proportion-chart { display: grid; min-inline-size: 0; gap: 6px; margin: 10px 0 0; }
.lh-app .lh-proportion-chart[hidden] { display: none; }
.lh-app .lh-proportion-plot-row { display: grid; gap: 3px; }
.lh-app .lh-proportion-track { position: relative; block-size: 4px; margin: 7px 8px; border-radius: 4px; background: var(--lh-border); }
.lh-app .lh-proportion-marker, .lh-app .lh-proportion-zero { position: absolute; top: 50%; transform: translate(-50%, -50%); }
.lh-app .lh-proportion-marker { inline-size: 14px; block-size: 14px; border-radius: 50%; background: var(--lh-accent); }
.lh-app .lh-proportion-marker[data-part="proportion-reference-marker"] { border-radius: 2px; background: var(--lh-muted); }
.lh-app .lh-proportion-zero { inline-size: 1px; block-size: 12px; background: var(--lh-muted); }
.lh-app .lh-proportion-axis { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 4px;
  margin-inline: 3px; color: var(--lh-muted); font-variant-numeric: tabular-nums; direction: ltr; }
.lh-app .lh-reader dl { margin: 6px 0 12px; }
.lh-app .lh-reader dt { font-weight: 650; }
.lh-app .lh-reader dd { margin: 0 0 8px 16px; }
.lh-app .lh-reader a.gl { color: inherit; text-decoration: none; cursor: help; }
.lh-app .lh-reader a.gl mark { border-bottom: 1px dotted currentColor; }
.lh-app .lh-reader a.ref { color: var(--lh-muted); text-decoration: none; border-bottom: 1px dashed var(--lh-muted); font-size: .9em; }
.lh-app .lh-reader .tag { display: inline-block; margin: 0 4px 4px 0; padding: 1px 8px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-pill); font-size: 11px; color: var(--lh-muted); }
.lh-app .lh-reader .tbl.role-steps td:first-child { width: 3rem; text-align: center; color: var(--lh-accent); font-weight: 700; }
.lh-app .lh-reader .cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); gap: 10px; }
.lh-app .lh-reader .facts > div { display: grid; grid-template-columns: 7.5rem 1fr; gap: 6px; }
.lh-app .lh-reader .facts dt { color: var(--lh-muted); font-size: 12px; font-weight: 600; }
.lh-app .lh-reader .facts dd { margin: 0; }
/* A3 guide fragments: guide.css layout ported onto the app tokens. Labels and values stay on one
   line unless a fragment (trap cards, symbol facts) deliberately makes the label a heading. */
.lh-app .lh-reader p.kv, .lh-app .lh-reader div.kv { display: block; white-space: normal; overflow: visible; text-overflow: clip; overflow-wrap: anywhere; }
.lh-app .lh-reader .kv > .k, .lh-app .lh-reader .kv > .v { display: inline; white-space: normal; overflow: visible; text-overflow: clip; overflow-wrap: anywhere; }
.lh-app .lh-reader .trap-cards .trap, .lh-app .lh-reader .argmap .arg { display: grid; grid-template-columns: minmax(0, 1fr); gap: 6px 14px; padding: 10px 0; border-top: 1px solid var(--lh-border); }
.lh-app .lh-reader .trap-cards > .trap:first-of-type, .lh-app .lh-reader .argmap > .arg:first-of-type { border-top: none; }
.lh-app .lh-reader .trap .kv, .lh-app .lh-reader .arg .kv { margin: 0; }
.lh-app .lh-reader .trap .k, .lh-app .lh-reader .arg .k { display: block; margin: 0 0 2px; font-size: 11px; font-weight: 650; text-transform: uppercase; letter-spacing: .5px; }
.lh-app .lh-reader .trap .mistake .k, .lh-app .lh-reader .arg .mistake .k { color: var(--lh-warning); }
.lh-app .lh-reader .trap .fix .k, .lh-app .lh-reader .arg .fix .k { color: var(--lh-success); }
.lh-app .lh-reader .arg .mistake .k::before { content: "\\2717 "; color: var(--lh-danger); font-weight: 700; }
.lh-app .lh-reader .arg .fix .k::before { content: "\\2713 "; color: var(--lh-success); font-weight: 700; }
.lh-app .lh-reader .trap-cards .mistake::before, .lh-app .lh-reader .trap-cards .fix::before,
.lh-app .lh-reader .argmap .mistake::before, .lh-app .lh-reader .argmap .fix::before { content: none; }
.lh-app .lh-reader .trap .v > :first-child, .lh-app .lh-reader .arg .v > :first-child { margin-top: 0; }
.lh-app .lh-reader .trap .v > :last-child, .lh-app .lh-reader .arg .v > :last-child { margin-bottom: 0; }
.lh-app .lh-reader .trap-seen, .lh-app .lh-reader .arg-seen { font-size: 12.5px; color: var(--lh-muted); margin: 4px 0; display: flex; flex-wrap: wrap; gap: 6px 12px; }
.lh-app .lh-reader .trap-seen p, .lh-app .lh-reader .arg-seen p { margin: 0; }
.lh-app .lh-reader .argmap { background: var(--lh-soft); border-left-color: var(--lh-accent); }
.lh-app .lh-reader .argmap .arrow { color: var(--lh-accent); font-weight: 700; font-size: 1.2rem; line-height: 1; align-self: center; }
@media (min-width: 700px) { .lh-app .lh-reader .argmap .arg { grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); align-items: start; } }
.lh-app .lh-reader .symlegend { margin: 8px 0 2px; font-size: 13.5px; }
.lh-app .lh-reader .symhead { margin: 2px 0 4px; font-weight: 650; }
.lh-app .lh-reader .symbols { display: grid; grid-template-columns: max-content 1fr; gap: 6px 14px; margin: 0; align-items: baseline; }
.lh-app .lh-reader .symrow { display: contents; }
.lh-app .lh-reader .symbols dt { text-align: right; justify-self: end; padding: 2px 8px; border-radius: var(--lh-r-sm); background: var(--lh-soft); border: 1px solid var(--lh-border); font-weight: 650; }
.lh-app .lh-reader .symbols dd { margin: 0; min-width: 0; overflow-wrap: anywhere; }
.lh-app .lh-reader .symbols dd .sf { display: block; font-size: 13px; }
.lh-app .lh-reader .sf .k { font-weight: 600; color: var(--lh-muted); margin-right: 4px; }
.lh-app .lh-reader .formula.fcard { padding: 12px 14px; min-width: 0; max-width: 100%; overflow: visible; }
.lh-app .lh-reader .fcard .fname { margin: 0 0 8px; font: 650 15.5px/1.35 var(--lh-sans); }
.lh-app .lh-reader .fcard .expr { margin: 0 0 10px; padding: 12px 16px; text-align: center; overflow-x: auto;
  max-width: 100%; background: var(--lh-soft); }
.lh-app .lh-reader .fcard .fmeaning { margin: 0 0 6px; font-size: 14px; line-height: 1.6; overflow-wrap: anywhere; }
.lh-app .lh-reader .fmeaning .k { color: var(--lh-muted); font-weight: 650; margin-right: 4px; }
.lh-app .lh-reader .formula > h5 { margin: 0 0 8px; font: 650 15.5px/1.35 var(--lh-sans); }
.lh-app .lh-reader .formula > .expr { margin: 0 0 10px; padding: 12px 16px; text-align: center; overflow-x: auto; max-width: 100%; background: var(--lh-soft); }
.lh-app .lh-reader .formula > p.kv { margin: 0 0 6px; font-size: 14px; line-height: 1.6; overflow-wrap: anywhere; }
.lh-app .lh-reader .fextras { margin: 10px 0 4px; padding: 10px 14px; border-left: 3px solid var(--lh-accent); border-radius: 0 var(--lh-r-sm) var(--lh-r-sm) 0; background: var(--lh-soft); display: grid; gap: 6px; font-size: 13.5px; }
.lh-app .lh-reader .fextras > :first-child { margin-top: 0; }
.lh-app .lh-reader .fextras > :last-child { margin-bottom: 0; }
.lh-app .lh-reader .grp.role-symbols { margin: 16px 0; padding: 16px 18px; border: 1px solid var(--lh-border); border-left: 4px solid var(--lh-accent); border-radius: var(--lh-r-card); background: var(--lh-soft); }
.lh-app .lh-reader .grp.role-symbols > h4 { margin-top: 0; }
.lh-app .lh-reader .symref-table td.symref-sym { min-width: 72px; text-align: center; font-size: 16px; background: var(--lh-card); }
.lh-app .lh-reader .symref-table tbody tr:last-child td { border-bottom: none; }
.lh-app .lh-reader .symref-spoken { display: block; font-weight: 650; margin-bottom: 4px; }
.lh-app .lh-reader .symref-meaning { line-height: 1.55; }
.lh-app .lh-reader .symref-where { margin-top: 4px; font-size: 12.5px; color: var(--lh-muted); }
.lh-app .lh-reader .symref-trap { margin-top: 4px; font-size: 12.5px; color: var(--lh-warning); }
.lh-app .lh-reader .symref-where .k::after, .lh-app .lh-reader .symref-trap .k::after { content: ":"; }
.lh-app .lh-reader .symref-meaning p, .lh-app .lh-reader .symref-where p, .lh-app .lh-reader .symref-trap p { display: inline; margin: 0; }
.lh-app .lh-reader .practice > h4 { margin: 26px 0 10px; }
.lh-app .lh-reader .practice .qa { margin: 10px 0; padding: 12px 14px; min-width: 0; max-width: 100%; overflow-wrap: anywhere; }
.lh-app .lh-reader .practice .qa > :first-child { margin-top: 0; }
.lh-app .lh-reader .practice .qa > :last-child { margin-bottom: 0; }
.lh-app .lh-reader .qline { margin: 0 0 6px; font-weight: 600; overflow-wrap: anywhere; }
.lh-app .lh-reader .qline .qid { display: none; margin-right: 6px; }
.lh-app .lh-reader .qa .choices { margin: 6px 0 8px 20px; padding: 0; }
.lh-app .lh-reader .tags { display: flex; flex-wrap: wrap; gap: 4px; margin: 2px 0 8px; }
.lh-app .lh-reader .tags .tag { display: inline-flex; gap: 4px; align-items: baseline; margin: 0; padding: 1px 8px; }
.lh-app .lh-reader .tags .tag .k { margin-right: 0; font-weight: 600; }
`;

const CSS_VIEWS = `
/* Study mode */
.lh-app .lh-study { display: grid; grid-template-columns: minmax(0, 1fr) 280px; gap: 20px; align-items: start; }
.lh-app .lh-study > .lh-card { min-width: 0; }
.lh-app .lh-toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.lh-app .lh-toolbar .lh-row { gap: 8px; }
.lh-app .lh-btn[aria-pressed="true"] { background: var(--lh-soft); border-color: var(--lh-accent); color: var(--lh-accent); }
.lh-app .lh-meta { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
.lh-app .lh-reader-nav { display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; margin-top: 22px; padding-top: 16px; border-top: 1px solid var(--lh-border); }
.lh-app .lh-reader-nav .lh-btn { max-width: 48%; }
.lh-app .lh-reader-nav .lh-btn span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lh-app .lh-study-side { display: grid; gap: 16px; position: sticky; top: 12px; }
.lh-app .lh-study-side .lh-stack { display: grid; gap: 8px; }
.lh-app .lh-listen-note { margin: -8px 0 14px; }
.lh-app .lh-gloss-pop { position: absolute; z-index: 40; max-width: 22rem; padding: 10px 12px; border: 1px solid var(--lh-border);
  border-radius: var(--lh-r-md); background: var(--lh-card); color: var(--lh-text); box-shadow: 0 8px 28px #00000026; font-size: 13px; line-height: 1.5; }
.lh-app .lh-gloss-pop strong { display: block; margin-bottom: 2px; }
.lh-app .lh-study-done .lh-reader { opacity: .96; }
.lh-app .lh-reader button.zoom { margin-top: 8px; padding: 4px 10px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-sm);
  background: var(--lh-card); color: var(--lh-text); font: 600 12px/1.4 var(--lh-sans); cursor: zoom-in; }
.lh-app .lh-dialog.lh-zoom { width: min(1100px, calc(100vw - 32px)); }
.lh-app .lh-zoom-body svg { display: block; width: 100%; height: auto; color: var(--lh-text); }
.lh-app .lh-done-pill { color: var(--lh-success); }

/* Live speech narration highlighting & already-read dimming */
.lh-app .lh-reader .lh-read-seg { transition: opacity .22s ease, background-color .22s ease, color .22s ease; border-radius: 4px; }
.lh-app .lh-reader span.lh-read-seg.lh-speech-active { background: var(--lh-mark-bg); color: var(--lh-mark-fg); padding: 1px 4px; box-shadow: 0 0 0 2px color-mix(in srgb, var(--lh-accent) 35%, transparent); font-weight: 500; }
.lh-app .lh-reader :not(span).lh-read-seg.lh-speech-active { background: color-mix(in srgb, var(--lh-mark-bg) 55%, var(--lh-card)); box-shadow: inset 3px 0 0 var(--lh-accent); padding-left: 8px; border-radius: 6px; }
.lh-app .lh-reader .lh-read-seg.lh-speech-done { opacity: .42; color: var(--lh-muted); }

/* Interactive Recall Flashcard Launcher & Stage */
.lh-app .lh-recall-launcher { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin: 10px 0 14px; padding: 14px 16px; border: 1px solid color-mix(in srgb, var(--lh-accent) 32%, var(--lh-border)); border-left: 4px solid var(--lh-accent); border-radius: var(--lh-r-md); background: var(--lh-soft); }
.lh-app .lh-recall-launcher-info { display: grid; gap: 2px; min-width: 0; }
.lh-app .lh-recall-launcher-info strong { font-size: 14px; color: var(--lh-text); }
.lh-app .lh-recall-player { margin: 12px 0 18px; padding: 18px 20px; border: 1px solid color-mix(in srgb, var(--lh-accent) 40%, var(--lh-border)); border-radius: var(--lh-r-card); background: var(--lh-card); box-shadow: var(--lh-shadow); display: grid; gap: 14px; }
.lh-app .lh-recall-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; padding-bottom: 10px; border-bottom: 1px solid var(--lh-border); }
.lh-app .lh-recall-card { display: grid; gap: 14px; padding: 16px 18px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-bg); }
.lh-app .lh-recall-q { font: 400 18px/1.5 var(--lh-serif); color: var(--lh-text); overflow-wrap: anywhere; }
.lh-app .lh-recall-scratch { width: 100%; min-height: 64px; resize: vertical; }
.lh-app .lh-recall-choices { display: grid; gap: 8px; margin: 4px 0; padding: 0; list-style: none; }
.lh-app .lh-recall-choice { display: flex; align-items: flex-start; gap: 10px; width: 100%; padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-card); color: var(--lh-text); text-align: left; font: 14px/1.5 var(--lh-sans); }
.lh-app .lh-recall-choice[aria-pressed="true"] { border-color: var(--lh-accent); background: var(--lh-soft); font-weight: 600; }
.lh-app .lh-recall-a { display: grid; gap: 12px; padding: 14px 16px; border: 1px solid var(--lh-border); border-left: 4px solid var(--lh-accent); border-radius: var(--lh-r-md); background: var(--lh-soft); }
.lh-app .lh-recall-a[data-verdict="right"] { border-left-color: var(--lh-success); background: color-mix(in srgb, var(--lh-success) 8%, var(--lh-card)); }
.lh-app .lh-recall-a[data-verdict="wrong"] { border-left-color: var(--lh-warning); background: color-mix(in srgb, var(--lh-warning) 8%, var(--lh-card)); }
.lh-app .lh-recall-verdict-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.lh-app .lh-recall-explain { display: grid; gap: 8px; padding-top: 8px; border-top: 1px solid var(--lh-border); font-size: 14px; line-height: 1.65; }
.lh-app .lh-recall-foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; padding-top: 8px; border-top: 1px solid var(--lh-border); }

/* Tutor chat */
.lh-app .lh-tutor { display: grid; grid-template-columns: minmax(0, 1fr) 260px; gap: 20px; align-items: start; }
.lh-app .lh-chat { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 12px; min-width: 0; position: relative; }
.lh-app .lh-log { display: grid; gap: 16px; align-content: start; margin: 0; padding: 4px 4px 4px 0; list-style: none; height: min(62svh, 640px); overflow-y: auto; overscroll-behavior: contain; }
.lh-app .lh-msg { display: grid; gap: 4px; max-width: 88%; min-width: 0; }
.lh-app .lh-msg.me { justify-self: end; }
.lh-app .lh-msg.tutor { max-width: 100%; }
.lh-app .lh-who { font-size: 11px; font-weight: 650; color: var(--lh-muted); }
.lh-app .lh-msg.me .lh-who { text-align: right; }
.lh-app .lh-bubble { min-width: 0; padding: 12px 15px; border: 1px solid var(--lh-border); border-radius: 14px; background: var(--lh-card); }
.lh-app .lh-msg.me .lh-bubble { background: var(--lh-soft); border-color: transparent; border-bottom-right-radius: 4px; white-space: pre-wrap; overflow-wrap: anywhere; }
.lh-app .lh-msg.tutor .lh-bubble { border-bottom-left-radius: 4px; }
.lh-app .lh-msg[data-pending="true"] .lh-bubble { opacity: .82; }
.lh-app .lh-msg .lh-state { font-size: 11px; color: var(--lh-muted); }
.lh-app .lh-tutor-reference { padding: 8px 12px; border-inline-start: 2px solid var(--lh-border);
  font-size: .875rem; line-height: 1.45; overflow-wrap: anywhere; }
.lh-app .lh-tutor-reference-label { color: var(--lh-muted); font-size: .78rem; }
.lh-app .lh-tutor-reference a { color: inherit; font-weight: 600; }
.lh-app .lh-tutor-reference p { margin: 2px 0 0; }
.lh-app .lh-tutor-reference [data-reference-id] { margin-top: 6px; }
.lh-app .lh-step { justify-self: start; max-width: 88%; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-step pre { margin: 6px 0 0; padding: 8px 10px; overflow-x: auto; border-radius: var(--lh-r); background: var(--lh-code-bg); font: 12px/1.5 var(--lh-mono); white-space: pre-wrap; }
.lh-app .lh-typing { justify-self: start; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-jump { margin-inline-start: auto; border-radius: var(--lh-r-pill); }
/* The composer bar's own rules ship with ui/app/composer.mjs (R16 H1). */
.lh-app .lh-prompts { display: flex; flex-wrap: wrap; gap: 8px; }
.lh-app .lh-chip { padding: 6px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-pill); background: var(--lh-card); color: var(--lh-text); font: 12px/1.4 var(--lh-sans); cursor: pointer; text-align: left; }
.lh-app .lh-chip:hover { border-color: var(--lh-accent); }

/* Artifacts, inline in the transcript */
.lh-app .lh-artifact { margin-top: 10px; border: 1px solid color-mix(in srgb, var(--lh-accent) 30%, var(--lh-border)); border-radius: var(--lh-r-md); background: var(--lh-soft); }
.lh-app .lh-artifact > summary { display: flex; gap: 12px; align-items: center; justify-content: space-between; padding: 12px 14px; cursor: pointer; list-style: none; }
.lh-app .lh-artifact > summary::-webkit-details-marker { display: none; }
.lh-app .lh-artifact-title { font-weight: 650; }
.lh-app .lh-artifact-body { padding: 4px 14px 14px; }
.lh-app .lh-widget { display: grid; gap: 10px; }
.lh-app .lh-widget .lh-input { max-width: 14rem; }
.lh-app .lh-widget-steps { margin: 0; padding-left: 22px; display: grid; gap: 10px; }
.lh-app .lh-widget-steps .lh-why { color: var(--lh-muted); font-size: 13px; }
.lh-app .lh-feedback { min-height: 1.5em; margin: 0; font-weight: 600; }
.lh-app .lh-feedback[data-tone="success"] { color: var(--lh-success); }
.lh-app .lh-feedback[data-tone="danger"] { color: var(--lh-danger); }
.lh-app .lh-map { display: grid; grid-template-columns: repeat(auto-fill, minmax(13rem, 1fr)); gap: 10px; margin: 0; padding: 0; list-style: none; }
.lh-app .lh-map li { padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-card); }
.lh-app .lh-story-stage svg { display: block; width: 100%; max-width: 720px; height: auto; color: var(--lh-text); }
.lh-app .lh-story-stage text { fill: currentColor; font: 13px var(--lh-sans); }

@container (max-width: 980px) { .lh-app .lh-study, .lh-app .lh-tutor { grid-template-columns: 1fr; } .lh-app .lh-study-side { position: static; } }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-log { scroll-behavior: auto; } }
@media (forced-colors: active) { .lh-app .lh-reader .focus, .lh-app .lh-bubble, .lh-app .lh-artifact, .lh-app .md-math { border: 1px solid CanvasText; } .lh-app mark { forced-color-adjust: none; } }
@media print { .lh-app .lh-toolbar, .lh-app .lh-study-side, .lh-app .lh-reader-nav { display: none; } }
`;

const CSS_CHAT = `
/* Tutor chat, R15 G4: header tools, quick actions, history, code copy, diagrams */
.lh-app .lh-chat-head { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: flex-start; justify-content: space-between; }
.lh-app .lh-chat-head h2 { margin: 0; }
.lh-app .lh-chat-tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.lh-app .lh-model-note { min-height: 0; margin: 0 4px; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-model-note:empty { display: none; }
.lh-app .lh-msg[data-stopped="true"] .lh-bubble { border-style: dashed; }
.lh-app .lh-msg .lh-state[data-state="stopped"] { color: var(--lh-warning); font-weight: 600; }
.lh-app .lh-stopped { justify-self: start; font-size: 12px; color: var(--lh-warning); }
.lh-app .lh-stopped[data-marked="true"] { display: none; }
.lh-app .lh-settings-empty { margin: 0; font-size: 13px; color: var(--lh-muted); }
.lh-app .lh-settings-slot:not(:empty) + .lh-settings-empty { display: none; }
.lh-app .lh-chat-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.lh-app .lh-chat-actions .lh-btn { padding: 6px 12px; font-size: 13px; border-radius: var(--lh-r-pill); }
.lh-app .lh-msg.tutor .lh-bubble { box-shadow: 0 1px 2px #0000000f; }
.lh-app .lh-bubble[data-streaming="true"]::after { content: ""; display: inline-block; width: .55em; height: 1.05em; margin-left: 2px;
  vertical-align: text-bottom; background: var(--lh-accent); opacity: .7; animation: lh-caret 1s steps(2) infinite; }
.lh-app .lh-typing { display: inline-flex; gap: 8px; align-items: center; padding: 8px 12px; border: 1px dashed var(--lh-border); border-radius: 14px; }
.lh-app .lh-typing::before { content: "• • •"; letter-spacing: 2px; color: var(--lh-accent); animation: lh-pulse 1.4s ease-in-out infinite; }
@keyframes lh-caret { to { opacity: 0; } }
@keyframes lh-pulse { 50% { opacity: .35; } }
.lh-app .lh-code { min-width: 0; margin: 12px 0; overflow: hidden; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-code-bg); }
.lh-app .lh-code-head { display: flex; align-items: center; gap: 8px; padding: 5px 8px 5px 14px; border-bottom: 1px solid var(--lh-border); }
.lh-app .lh-code-head span { margin-right: auto; font: 650 11px/1.4 var(--lh-sans); letter-spacing: .8px; text-transform: uppercase; color: var(--lh-muted); }
.lh-app .lh-code > pre { margin: 0; border: 0; border-radius: 0; }
.lh-app .lh-code > pre.md-code[data-lang]::before { display: none; }
.lh-app .lh-copy { padding: 3px 9px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-sm);
  background: var(--lh-card); color: var(--lh-text); font: 600 11px/1.4 var(--lh-sans); cursor: pointer; opacity: .85; }
.lh-app .lh-copy:hover, .lh-app .lh-copy:focus-visible { opacity: 1; border-color: var(--lh-accent); }
.lh-app .lh-copy[data-state="copied"] { color: var(--lh-success); }
.lh-app .lh-rich figure.lh-visual { margin: 12px 0; padding: 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); }
.lh-app .lh-rich figure.lh-visual .svg { color: var(--lh-text); overflow-x: auto; }
.lh-app .lh-rich figure.lh-visual svg { display: block; max-width: 100%; height: auto; margin: 0 auto; }
.lh-app .lh-rich figure.lh-visual figcaption { margin-top: 6px; font-size: 12px; color: var(--lh-muted); text-align: center; }
/* Debate turns (R17 K9, G2): render_bridge draws an lh-debate block as these cards. */
.lh-app .lh-rich .lh-debate { display: grid; gap: 10px; margin: 12px 0; }
.lh-app .lh-rich .lh-debate-sides { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr)); gap: 10px; }
.lh-app .lh-rich :is(.lh-debate-card, .lh-debate-turn, .lh-debate-verdict) { min-width: 0; margin: 0; padding: 10px 14px;
  border: 1px solid var(--lh-border); border-radius: var(--lh-r-md); background: var(--lh-card); overflow-wrap: anywhere; }
.lh-app .lh-rich .lh-debate-card[data-side="position"] { border-top: 3px solid var(--lh-accent); }
.lh-app .lh-rich .lh-debate-card[data-side="counter"] { border-top: 3px solid var(--lh-warning); }
.lh-app .lh-rich .lh-debate .lh-debate-k { margin: 0 0 6px; font: 650 11px/1.4 var(--lh-sans); letter-spacing: .5px; text-transform: uppercase; color: var(--lh-muted); }
.lh-app .lh-rich .lh-debate-claim { margin: 0 0 6px; }
.lh-app .lh-rich .lh-debate-body > :first-child { margin-top: 0; }
.lh-app .lh-rich .lh-debate-body > :last-child { margin-bottom: 0; }
.lh-app .lh-rich .lh-debate-turn { border-style: dashed; border-color: color-mix(in srgb, var(--lh-accent) 55%, var(--lh-border)); background: var(--lh-soft); }
.lh-app .lh-rich .lh-debate-hint { margin: 6px 0 0; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-rich .lh-debate-rating { margin: 0 0 6px; }
.lh-app .lh-rich .lh-debate-verdict[data-rating="strong"] { border-color: color-mix(in srgb, var(--lh-success) 45%, var(--lh-border)); }
.lh-app .lh-rich .lh-debate-verdict[data-rating="strong"] .lh-badge { color: var(--lh-success); }
.lh-app .lh-rich .lh-debate-verdict[data-rating="partial"] { border-color: color-mix(in srgb, var(--lh-warning) 45%, var(--lh-border)); }
.lh-app .lh-rich .lh-debate-verdict[data-rating="partial"] .lh-badge { color: var(--lh-warning); }
.lh-app .lh-rich .lh-debate-verdict[data-rating="weak"] { border-color: color-mix(in srgb, var(--lh-danger) 45%, var(--lh-border)); }
.lh-app .lh-rich .lh-debate-verdict[data-rating="weak"] .lh-badge { color: var(--lh-danger); }
.lh-app .lh-history { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; max-height: 40svh; overflow-y: auto; }
.lh-app .lh-history button { display: grid; width: 100%; gap: 2px; padding: 8px 10px; border: 1px solid var(--lh-border); border-radius: var(--lh-r);
  background: var(--lh-card); color: var(--lh-text); font: 13px/1.4 var(--lh-sans); text-align: left; cursor: pointer; }
.lh-app .lh-history button:hover { border-color: var(--lh-accent); }
.lh-app .lh-history button[aria-current="true"] { border-color: var(--lh-accent); background: var(--lh-soft); }
.lh-app .lh-history .when { font-size: 11px; color: var(--lh-muted); }
.lh-app .lh-weak-list { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
.lh-app .lh-weak-list li { display: grid; gap: 6px; padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-bubble[data-streaming="true"]::after, .lh-app .lh-typing::before { animation: none; } }
`;

export const READER_CSS = CSS_RICH + CSS_VIEWS + CSS_CHAT;
