/**
 * Personal Crew panel: framework-free DOM rendering, mounted by index.mjs (the
 * KiroCrew React adapter) and by the static preview with a fixture adapter.
 *
 * Every write goes to the app's own backend routes (/api/apps/personal-crew/*),
 * which re-validate everything. Client-side checks here exist only to give fast,
 * inline feedback; the server is the authority.
 */
export const BASE = '/api/apps/personal-crew';

/* ------------------------------------------------------------------ helpers */
const SAFE_URL = /^(https?:|mailto:)/i;
/** Build an element. Text always goes in as text nodes; an href that is not http(s)/mailto is dropped. */
export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k.startsWith('on')) continue;                       // never a string event handler
    else if (k === 'href' && !SAFE_URL.test(String(v).trim())) continue;
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const PILL = {ok: 'pc-ok', enabled: 'pc-ok', resolved: 'pc-ok', warn: 'pc-warn', check: 'pc-warn', candidate: 'pc-info',
  bad: 'pc-bad', blocked: 'pc-bad', unavailable: 'pc-bad', failing: 'pc-bad', manual: 'pc-off', off: 'pc-off',
  disabled: 'pc-off', unknown: 'pc-off', info: 'pc-info', on: 'pc-warn', proposal: 'pc-aim'};
const LABEL = {ok: 'OK', warn: 'CHECK', bad: 'BLOCKED', unknown: 'NOT CHECKED'};
export const pill = (st, text) => h('span', {class: 'pc-pill ' + (PILL[st] || 'pc-off')}, text || LABEL[st] || st);
const fmtBytes = n => n == null ? '—' : n < 1024 ? n + ' B' : (n / 1024).toFixed(n < 10240 ? 1 : 0) + ' KB';
const fmtDate = s => { if (!s) return '—'; const d = new Date(s); return isNaN(d) ? String(s) : d.toLocaleString(undefined, {day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'}); };
const fmtDay = s => { if (!s) return '—'; const d = new Date(s); return isNaN(d) ? String(s) : d.toLocaleDateString(undefined, {day: 'numeric', month: 'short', year: 'numeric'}); };
const fmtBriefDate = s => {
  if (!s) return 'Time not recorded';
  const d = new Date(s);
  return isNaN(d) ? String(s) : d.toLocaleString(undefined, {weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'});
};
const relativeAge = s => {
  const t = Date.parse(s);
  if (!Number.isFinite(t)) return 'Age unavailable';
  const mins = Math.max(0, Math.round((Date.now() - t) / 60000));
  if (mins < 2) return 'Just now';
  if (mins < 60) return mins + ' min ago';
  const hrs = Math.round(mins / 60);
  if (hrs < 24) return hrs + (hrs === 1 ? ' hour ago' : ' hours ago');
  const days = Math.round(hrs / 24);
  return days + (days === 1 ? ' day ago' : ' days ago');
};
const fmtDuration = secs => {
  const n = Math.max(0, Number(secs) || 0);
  if (n < 60) return Math.round(n) + 's';
  const mins = Math.floor(n / 60);
  return mins + 'm ' + Math.round(n % 60) + 's';
};
const briefSlotNow = () => { const hour = new Date().getHours(); return hour < 12 ? 'morning' : hour < 18 ? 'afternoon' : 'night'; };
const SLOT_LABEL = {morning: 'Morning', afternoon: 'Afternoon', night: 'Night'};
const CATEGORY_LABEL = {ai: 'AI', local: 'Local', economy: 'Economy', health: 'Health', security: 'Security',
  engineering: 'Engineering', geopolitics: 'World', 'ai_news': 'AI', github: 'GitHub', research: 'Research'};
const VERIFY_LABEL = {verified_primary_source: 'Primary source', verified_provider_feed: 'Provider feed',
  verified_curated_feed: 'Curated feed', cross_checked: 'Cross-checked', unverified: 'Unverified', unknown: 'Not recorded'};
const verificationTone = value => value === 'verified_primary_source' ? 'ok' : value === 'unverified' ? 'warn' : 'info';

/** Turn an SDK/adapter error into the server's own message. */
export function errMsg(e) {
  const raw = (e && (e.message || String(e))) || 'Request failed';
  const m = /^API (\d+):\s*([\s\S]*)$/.exec(raw);
  if (m) {
    try { const j = JSON.parse(m[2]); if (j && j.error) return j.error; } catch (_) { /* not JSON */ }
    return m[2] || 'HTTP ' + m[1];
  }
  return raw;
}

/* --------------------------------------------- channel input (mirrors server) */
export const HANDLE_RE = /^@[A-Za-z0-9._-]{3,30}$/;
export const CHANNEL_RE = /^UC[A-Za-z0-9_-]{22}$/;
export function parseChannel(raw) {
  const s = String(raw == null ? '' : raw).trim();
  if (!s) return {error: 'Paste a YouTube channel address or an @handle.'};
  if (s.length > 300) return {error: 'That is too long to be a channel address.'};
  if (/\s/.test(s)) return {error: 'A channel address has no spaces.'};
  if (s.startsWith('@')) return HANDLE_RE.test(s) ? {handle: s} : {error: 'A handle is @ followed by 3–30 letters, digits, dots, dashes or underscores.'};
  if (CHANNEL_RE.test(s)) return {channel_id: s};
  const withScheme = /^[a-z][a-z0-9+.-]*:/i.test(s) ? s : 'https://' + s;
  let u;
  try { u = new URL(withScheme); } catch (_) { return {error: 'That is not a URL or an @handle.'}; }
  if (u.protocol !== 'https:' && u.protocol !== 'http:') return {error: 'Only http(s) YouTube addresses are accepted.'};
  if (u.username || u.password || u.port) return {error: 'Paste the plain channel address, without a user name or port.'};
  const host = u.hostname.toLowerCase();
  if (!['youtube.com', 'www.youtube.com', 'm.youtube.com'].includes(host)) return {error: 'Only youtube.com channel addresses are accepted.'};
  const parts = u.pathname.split('/').filter(Boolean);
  if (!parts.length) return {error: 'That is the YouTube home page, not a channel.'};
  let first;
  try { first = decodeURIComponent(parts[0]); } catch (_) { return {error: 'That address is not valid.'}; }
  if (first.startsWith('@')) return HANDLE_RE.test(first) ? {handle: first} : {error: 'The @handle in that address is not valid.'};
  if (first === 'channel') return parts[1] && CHANNEL_RE.test(parts[1]) ? {channel_id: parts[1]} : {error: 'A channel id starts with UC and is 24 characters long.'};
  if (first === 'c' || first === 'user') return {error: 'Old /c/ and /user/ links cannot be resolved offline. Open the channel and copy its @handle address.'};
  if (['watch', 'shorts', 'playlist', 'live', 'results', 'feed'].includes(first)) return {error: 'That is a video, playlist or page link. Paste the channel’s own address.'};
  return {error: 'Not a channel address. Use youtube.com/@name or youtube.com/channel/UC…'};
}

/* --------------------------------------------------------- safe markdown */
function inline(text) {
  const out = [];
  const re = /(`+)([\s\S]*?[^`])\1(?!`)|\*\*([^*]+)\*\*|__([^_]+)__|\*([^*\s][^*]*)\*|(?<![A-Za-z0-9])_([^_\s][^_]*)_(?![A-Za-z0-9])|\[([^\]]+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)|(https?:\/\/[^\s<>()]+[^\s<>().,;:!?'"])/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(document.createTextNode(text.slice(last, m.index)));
    if (m[2] !== undefined) out.push(h('code', null, m[2]));
    else if (m[3] !== undefined || m[4] !== undefined) out.push(h('strong', null, inline(m[3] ?? m[4])));
    else if (m[5] !== undefined || m[6] !== undefined) out.push(h('em', null, inline(m[5] ?? m[6])));
    else if (m[7] !== undefined) {
      out.push(SAFE_URL.test(m[8]) ? h('a', {href: m[8], target: '_blank', rel: 'noopener noreferrer'}, inline(m[7]))
        : h('span', {title: m[8]}, inline(m[7]), h('span', {class: 'pc-muted pc-small'}, ' (' + m[8] + ')')));
    } else if (m[9] !== undefined) out.push(h('a', {href: m[9], target: '_blank', rel: 'noopener noreferrer'}, m[9]));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(document.createTextNode(text.slice(last)));
  return out;
}
function splitRow(line) {
  let s = line.trim();
  if (s.startsWith('|')) s = s.slice(1);
  if (s.endsWith('|') && !s.endsWith('\\|')) s = s.slice(0, -1);
  return s.split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, '|'));
}
/** Render Markdown to DOM nodes. Never parses HTML: every byte of input ends up as text. */
export function renderMarkdown(src) {
  const frag = document.createDocumentFragment();
  let text = String(src || '').replace(/\r\n?/g, '\n');
  const fm = /^---\n([\s\S]*?)\n---[ \t]*(?:\n|$)/.exec(text);
  if (fm) {
    const dl = h('dl', {class: 'pc-fm', 'aria-label': 'Front matter'});
    let key = null, val = [];
    const flush = () => { if (key !== null) dl.append(h('dt', null, key), h('dd', null, val.join('\n').replace(/^[>|]-?\s*/, '').trim())); };
    for (const line of fm[1].split('\n')) {
      const kv = /^([A-Za-z0-9_-]+):\s?(.*)$/.exec(line);
      if (kv) { flush(); key = kv[1]; val = [kv[2]]; } else if (key !== null) val.push(line.trim());
    }
    flush();
    frag.append(dl);
    text = text.slice(fm[0].length);
  }
  const lines = text.split('\n');
  let i = 0;
  const isBlockStart = l => /^(#{1,6})\s|^(```|~~~)|^\s*([-*+]|\d+[.)])\s+|^>\s?|^\s*\|.*\|\s*$|^(-{3,}|\*{3,}|_{3,})\s*$/.test(l);
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    let m;
    if ((m = /^(```|~~~)(.*)$/.exec(line))) {
      const fence = m[1], body = [];
      i++;
      while (i < lines.length && !lines[i].startsWith(fence)) body.push(lines[i++]);
      i++;
      frag.append(h('pre', null, h('code', null, body.join('\n'))));
      continue;
    }
    if ((m = /^(#{1,6})\s+(.*?)\s*#*\s*$/.exec(line))) {
      // Shift levels down two so the page's own h2 stays the top heading; keep the look via class.
      frag.append(h('h' + Math.min(6, m[1].length + 2), {class: 'pc-md-h' + m[1].length}, inline(m[2]))); i++; continue;
    }
    if (/^(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) { frag.append(h('hr')); i++; continue; }
    if (/^\s*\|.*\|\s*$/.test(line) && i + 1 < lines.length && /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(lines[i + 1])) {
      const head = splitRow(line); i += 2;
      const rows = [];
      while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) rows.push(splitRow(lines[i++]));
      frag.append(h('div', {style: 'overflow:auto'}, h('table', null, h('thead', null, h('tr', null, head.map(c => h('th', null, inline(c))))),
        h('tbody', null, rows.map(r => h('tr', null, r.map(c => h('td', null, inline(c)))))))));
      continue;
    }
    if (/^>\s?/.test(line)) {
      const body = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) body.push(lines[i++].replace(/^>\s?/, ''));
      const q = h('blockquote'); q.append(renderMarkdown(body.join('\n'))); frag.append(q);
      continue;
    }
    if (/^\s*([-*+]|\d+[.)])\s+/.test(line)) {
      const root = {indent: -1, el: null, children: []};
      const stack = [root];
      while (i < lines.length) {
        const l = lines[i];
        const lm = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(l);
        if (!lm) {
          if (l.trim() && /^\s{2,}/.test(l) && stack.length > 1) { stack[stack.length - 1].li.append(' ', ...inline(l.trim())); i++; continue; }
          break;
        }
        const ind = lm[1].replace(/\t/g, '    ').length, ordered = /\d/.test(lm[2]);
        while (stack.length > 1 && ind <= stack[stack.length - 1].indent) stack.pop();
        const parent = stack[stack.length - 1];
        let list = parent.list;
        const host = parent.li || frag;
        if (!list || list.tagName !== (ordered ? 'OL' : 'UL') || parent.listHost !== host) {
          list = h(ordered ? 'ol' : 'ul'); host.append(list); parent.list = list; parent.listHost = host;
        }
        let content = lm[3];
        const task = /^\[([ xX])\]\s+(.*)$/.exec(content);
        const li = h('li');
        if (task) li.append(task[1].trim() ? '☑ ' : '☐ ', ...inline(task[2])); else li.append(...inline(content));
        list.append(li);
        stack.push({indent: ind, li, list: null});
        i++;
      }
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !isBlockStart(lines[i])) para.push(lines[i++]);
    if (!para.length) para.push(lines[i++]);
    frag.append(h('p', null, inline(para.join(' '))));
  }
  return frag;
}

/* ------------------------------------------------------------ diff view */
export function diffView(diffText) {
  const pre = h('div', {class: 'pc-diff', role: 'region', 'aria-label': 'Changes', tabindex: '0'});
  const lines = String(diffText || '').split('\n');
  if (!diffText) { pre.append(h('div', {class: 'pc-muted'}, 'No changes.')); return pre; }
  for (const l of lines) {
    const cls = l.startsWith('+++') || l.startsWith('---') ? 'pc-muted' : l.startsWith('@@') ? 'pc-d-hunk' : l.startsWith('+') ? 'pc-d-add' : l.startsWith('-') ? 'pc-d-del' : '';
    const sr = cls === 'pc-d-add' ? 'added: ' : cls === 'pc-d-del' ? 'removed: ' : '';
    pre.append(h('div', {class: cls}, sr ? h('span', {class: 'pc-sr'}, sr) : null, l || ' '));
  }
  return pre;
}

/* ----------------------------------------------------------------- mount */
const NAV = [
  {heading: null, items: [{id: 'overview', label: 'Overview'}, {id: 'brief', label: 'Daily brief', child: true}, {id: 'portfolio', label: 'Projects & Goals'}, {id: 'finance', label: 'Finance & Energy'}]},
  {heading: 'Briefing', items: [{id: 'sources', label: 'Sources'}, {id: 'topics', label: 'Topics'}, {id: 'discover', label: 'Discover'},
    {id: 'health', label: 'Source health'}]},
  {heading: 'Configure', items: [{id: 'skills', label: 'Skills'}, {id: 'params', label: 'Parameters'}, {id: 'edits', label: 'Your edits'}]},
  {heading: 'Status', items: [{id: 'linkedin', label: 'LinkedIn'}, {id: 'status', label: 'Mail & Browser'}]},
];
const KICKER = {};
NAV.forEach(g => g.items.forEach(i => { KICKER[i.id] = g.heading || 'Personal Crew'; }));

export function mountPanel(root, opts) {
  const api = opts.api;
  const state = {view: opts.initialView || 'overview', version: opts.version || '', alive: true, skillSel: null, badges: {},
    briefRunEpoch: 0, briefRunPoll: null};
  root.classList.add('pc');
  root.replaceChildren();
  const themeMedia = typeof matchMedia === 'function' ? matchMedia('(prefers-color-scheme: dark)') : null;
  const themeHost = root.closest('[data-theme], [data-color-theme]');
  const syncTheme = () => {
    const host = themeHost && themeHost.dataset ? (themeHost.dataset.theme || themeHost.dataset.colorTheme || '').toLowerCase() : '';
    const html = document.documentElement;
    const page = String(html.dataset.theme || html.dataset.colorTheme || html.className || '').toLowerCase();
    const mode = [host, page].find(v => v === 'dark' || v === 'light');
    root.dataset.theme = mode || (themeMedia && themeMedia.matches ? 'dark' : 'light');
  };
  syncTheme();
  const themeObs = typeof MutationObserver === 'function' ? new MutationObserver(syncTheme) : null;
  if (themeObs) {
    themeObs.observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme', 'data-color-theme', 'class']});
    if (themeHost && themeHost !== document.documentElement) {
      themeObs.observe(themeHost, {attributes: true, attributeFilter: ['data-theme', 'data-color-theme', 'class']});
    }
  }
  if (themeMedia && themeMedia.addEventListener) themeMedia.addEventListener('change', syncTheme);
  else if (themeMedia && themeMedia.addListener) themeMedia.addListener(syncTheme);
  const nav = h('nav', {class: 'pc-nav', 'aria-label': 'Personal Crew sections'});
  const main = h('main', {class: 'pc-main', tabindex: '-1', id: 'pc-main'});
  const live = h('div', {class: 'pc-sr', role: 'status', 'aria-live': 'polite'});
  const toastEl = h('div', {class: 'pc-toast', role: 'status', 'aria-live': 'polite', hidden: true});
  const frame = h('div', {class: 'pc-frame'}, nav, main, live);
  root.append(frame, toastEl);
  let toastTimer;
  const toast = (msg, bad) => {
    toastEl.textContent = msg; toastEl.hidden = false; toastEl.classList.toggle('pc-toast-bad', !!bad);
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { toastEl.hidden = true; }, bad ? 7000 : 4000);
    if (opts.notify) try { opts.notify(msg, {type: bad ? 'error' : 'success'}); } catch (_) { /* host notify optional */ }
  };
  const get = p => api.get(BASE + p);
  const post = (p, b) => api.post(BASE + p, b);

  function renderNav() {
    nav.replaceChildren(h('div', {class: 'pc-brand'}, h('span', {class: 'pc-mark', 'aria-hidden': 'true'}, 'Pc'),
      h('div', null, h('div', {class: 'pc-nav-title'}, 'Personal Crew'), h('div', {class: 'pc-nav-ver'}, (state.version ? 'v' + state.version + ' · ' : '') + 'your settings'))));
    for (const group of NAV) {
      nav.append(h('div', {class: 'pc-nav-group', role: 'group', 'aria-label': group.heading || 'Start'},
        group.heading ? h('div', {class: 'pc-nav-heading', 'aria-hidden': 'true'}, group.heading) : null,
        group.items.map(item => {
          const badge = state.badges[item.id];
          return h('button', {type: 'button', class: item.child ? 'pc-nav-child' : null,
            'aria-current': state.view === item.id ? 'page' : null,
            onclick: () => guarded(() => go(item.id, true))}, item.label,
            badge ? h('span', {class: 'pc-pill ' + (badge.cls || 'pc-warn'), 'aria-label': badge.label}, String(badge.n)) : null);
        })));
    }
    nav.append(h('div', {class: 'pc-nav-foot'}, 'Settings come from local app files. External source links open separately.'));
  }
  /** Run ``fn`` unless there are unsaved edits and Luis chooses to keep them. */
  async function guarded(fn) {
    if (state.dirty) {
      const leave = await dialog({title: 'Leave without saving?', body: h('p', null, 'Your unsaved changes to ' + state.dirty + ' will be lost.'), ok: 'Leave', danger: true, cancel: 'Keep editing'});
      if (!leave) return;
      state.dirty = null;
    }
    fn();
  }
  function go(view, focus) {
    state.briefRunEpoch++;
    clearTimeout(state.briefRunPoll);
    state.briefRunPoll = null;
    state.view = view; state.dirty = null; state.refocus = null; renderNav();
    const fn = VIEWS[view] || VIEWS.overview;
    main.replaceChildren();
    fn(main);
    if (focus) { const hd = main.querySelector('h2'); if (hd) { hd.tabIndex = -1; hd.focus(); } else main.focus(); }
    if (opts.onView) opts.onView(view);
  }
  /** Generic loader: skeleton, then render(data) or an error box with Retry. */
  function load(el, path, render, label) {
    const box = h('div', {'aria-busy': 'true'}, h('span', {class: 'pc-sr'}, 'Loading ' + (label || '') + '…'),
      h('div', {class: 'pc-skel', style: 'width:40%'}), h('div', {class: 'pc-skel'}), h('div', {class: 'pc-skel', style: 'width:80%'}));
    el.append(box);
    const run = () => get(path).then(data => {
      if (!state.alive) return;
      box.replaceWith(render(data));
      if (state.refocus) {   // put focus back on the control that triggered a reload
        const key = state.refocus;
        const put = () => { const t = root.querySelector('[data-focus="' + CSS.escape(key) + '"]'); if (t && document.activeElement !== t) t.focus(); return t; };
        // Cleared only by the load that holds the control: another section finishing first must not eat it.
        // Again on the next frame: a reopened <details> may not be focusable until it has been laid out.
        if (put()) { state.refocus = null; requestAnimationFrame(() => { if (state.alive) put(); }); }
      }
    })
      .catch(e => { if (!state.alive) return; const err = h('div', {class: 'pc-state pc-error', role: 'alert'},
        h('p', null, h('strong', null, 'Could not load ' + (label || 'this section') + '.')), h('p', {class: 'pc-mono'}, errMsg(e)),
        h('button', {class: 'pc-btn', type: 'button', onclick: () => { err.replaceWith(box); run(); }}, 'Retry')); box.replaceWith(err); });
    run();
  }
  const header = (title, lead, extra) => [h('div', {class: 'pc-head'}, h('div', {class: 'pc-kicker'}, KICKER[state.view] || 'Personal Crew'),
    h('h2', null, title, extra || null), lead ? h('p', {class: 'pc-lead'}, lead) : null)];

  /* confirm / review dialog. Resolves true on the primary action. */
  function dialog({title, body, ok = 'OK', danger = false, okDisabled = false, cancel = 'Cancel', wide = false, opener: openerIn = null}) {
    return new Promise(resolve => {
      // Safari does not focus a button on click, so callers pass the control that opened the dialog.
      const opener = openerIn || document.activeElement;
      const okBtn = h('button', {class: 'pc-btn ' + (danger ? 'pc-danger' : 'pc-primary'), type: 'button', disabled: okDisabled || null}, ok);
      const cancelBtn = h('button', {class: 'pc-btn', type: 'button'}, cancel);
      const titleId = 'pc-dlg-' + Math.random().toString(36).slice(2);
      const d = h('dialog', {class: 'pc-dialog', 'aria-labelledby': titleId, style: wide ? 'max-width:960px' : null},
        h('h3', {id: titleId}, title), h('div', null, body), h('div', {class: 'pc-row pc-dialog-actions'}, cancelBtn, okBtn));
      root.append(d);
      const done = v => { d.close(); d.remove(); if (opener && opener.isConnected) opener.focus(); resolve(v); };
      okBtn.addEventListener('click', () => done(true));
      cancelBtn.addEventListener('click', () => done(false));
      d.addEventListener('cancel', e => { e.preventDefault(); done(false); });
      d.showModal(); cancelBtn.focus();
    });
  }
  /** Preview → show diff + checks → save. `preview` and `save` return promises. */
  async function reviewAndSave({title, preview, save, after}) {
    let res;
    try { res = await preview(); } catch (e) { toast(errMsg(e), true); return false; }
    const checks = h('ul', {class: 'pc-checks'},
      (res.checks || []).map(c => h('li', null, pill(c.ok ? 'ok' : 'bad', c.ok ? 'PASS' : 'FAIL'), ' ', c.label)),
      (res.warnings || []).map(w => h('li', null, pill('warn', 'NOTE'), ' ', w)));
    const errs = res.errors || [];
    const body = h('div', null,
      errs.length ? h('div', {class: 'pc-state pc-error', role: 'alert', style: 'margin-bottom:10px'}, h('strong', null, 'This change cannot be saved:'), h('ul', null, errs.map(e => h('li', null, e)))) : null,
      checks, res.changed === false ? h('p', {class: 'pc-muted'}, 'Nothing changed.') : diffView(res.diff),
      res.size != null ? h('p', {class: 'pc-small pc-muted'}, 'New size ' + fmtBytes(res.size) + (res.cap ? ' of ' + fmtBytes(res.cap) + ' allowed' : '') + '. A backup is kept in Your edits.') : null);
    const okSave = await dialog({title, body, ok: 'Save', okDisabled: !!errs.length || res.changed === false, wide: true});
    if (!okSave) return false;
    try { const r = await save(res); toast('Saved. A backup is in Your edits.'); if (after) after(r); return true; }
    catch (e) { toast(errMsg(e), true); return false; }
  }

  /** Read a selected stored story, keeping its saved brief context visible if the publisher blocks extraction. */
  function openStoryReader(story, file, openerIn = null) {
    const opener = openerIn || document.activeElement;
    const titleId = 'pc-reader-' + Math.random().toString(36).slice(2);
    const closeBtn = h('button', {class: 'pc-reader-close', type: 'button', 'aria-label': 'Close story reader'}, '×');
    const sourceLink = story.source_ref
      ? h('a', {class: 'pc-btn', href: story.source_ref, target: '_blank', rel: 'noopener noreferrer'}, 'Open original source ↗')
      : null;
    const reading = h('div', {class: 'pc-reader-stage', 'aria-live': 'polite', 'aria-busy': 'true'},
      h('div', {class: 'pc-reader-loading'}, pill('info', 'READING'), h('span', null, 'Looking for readable text from the public source…')));
    const cat = CATEGORY_LABEL[String(story.category || '').toLowerCase()] || story.category || 'Update';
    const saved = h('section', {class: 'pc-reader-saved', 'aria-labelledby': titleId + '-saved'},
      h('div', {class: 'pc-kicker'}, 'Saved in this brief'),
      h('h4', {id: titleId + '-saved'}, 'The brief’s own summary'),
      h('div', {class: 'pc-story-tags'}, h('span', {class: 'pc-story-category'}, cat),
        pill(verificationTone(story.verification), VERIFY_LABEL[story.verification] || story.verification || 'Not recorded')),
      story.summary ? h('p', {class: 'pc-reader-summary'}, story.summary) : h('p', {class: 'pc-small pc-muted'}, 'This brief did not save a summary for the story.'),
      story.why ? h('div', {class: 'pc-story-why'}, h('strong', null, 'Why it matters. '), story.why) : null,
      story.published_at ? h('p', {class: 'pc-small pc-muted'}, 'Brief publication date: ' + fmtDate(story.published_at)) : null);
    const dlg = h('dialog', {class: 'pc-dialog pc-story-reader-dialog', 'aria-labelledby': titleId},
      h('div', {class: 'pc-story-reader-shell'},
        h('header', {class: 'pc-story-reader-head'},
          h('div', null, h('div', {class: 'pc-kicker'}, 'Story reader'), h('h3', {id: titleId}, story.title || 'Story')),
          closeBtn),
        h('div', {class: 'pc-story-reader-body'}, saved, reading),
        h('footer', {class: 'pc-story-reader-foot'},
          h('span', {class: 'pc-small pc-muted'}, 'The reader shows extracted text only. The saved brief above remains available when a publisher blocks access.'),
          sourceLink)));
    root.append(dlg);
    let closed = false;
    const close = () => {
      if (closed) return;
      closed = true;
      if (dlg.open) dlg.close();
      dlg.remove();
      if (opener && opener.isConnected) opener.focus();
    };
    closeBtn.addEventListener('click', close);
    dlg.addEventListener('cancel', event => { event.preventDefault(); close(); });
    dlg.addEventListener('click', event => { if (event.target === dlg) close(); });
    dlg.showModal();
    closeBtn.focus();

    if (!story.source_ref) {
      reading.setAttribute('aria-busy', 'false');
      reading.replaceChildren(h('div', {class: 'pc-reader-note'}, pill('off', 'NO SOURCE LINK'),
        h('p', null, 'This story was saved without a public source page. Its brief summary remains available above.')));
      return;
    }
    get('/briefing/article?file=' + encodeURIComponent(file) + '&story=' + encodeURIComponent(story.id))
      .then(result => {
        if (closed || !state.alive) return;
        reading.setAttribute('aria-busy', 'false');
        if (sourceLink && SAFE_URL.test(String(result.source_url || ''))) sourceLink.href = result.source_url;
        const meta = [
          result.byline ? 'By ' + result.byline : null,
          result.published_at ? 'Published ' + fmtDate(result.published_at) : null,
          result.fetched_at ? 'Read ' + fmtDate(result.fetched_at) : null,
        ].filter(Boolean);
        const blocks = (result.blocks || []).map(block => {
          const text = String(block && block.text || '');
          if (!text) return null;
          if (block.type === 'heading') return h('h4', {class: 'pc-reader-heading'}, text);
          if (block.type === 'list') return h('p', {class: 'pc-reader-list'}, '• ' + text);
          return h('p', null, text);
        }).filter(Boolean);
        reading.replaceChildren(h('article', {class: 'pc-reader-article', 'aria-label': 'Publisher article text'},
          h('div', {class: 'pc-kicker'}, 'Reader view · publisher text'),
          h('h4', null, result.title || story.title),
          meta.length ? h('p', {class: 'pc-small pc-muted pc-reader-meta'}, meta.join(' · ')) : null,
          h('div', {class: 'pc-reader-blocks'}, blocks),
          h('p', {class: 'pc-small pc-muted pc-reader-limits'},
            fmtBytes(result.bytes) + ' downloaded · ' + Number(result.chars || 0).toLocaleString() +
            ' characters extracted. Some page chrome, images and embedded media are omitted.')));
      })
      .catch(error => {
        if (closed || !state.alive) return;
        reading.setAttribute('aria-busy', 'false');
        reading.replaceChildren(h('div', {class: 'pc-reader-note', role: 'alert'},
          pill('warn', 'EXTRACTION UNAVAILABLE'),
          h('p', null, h('strong', null, 'The publisher’s article could not be opened here.')),
          h('p', null, errMsg(error)),
          h('p', {class: 'pc-small pc-muted'}, 'The saved brief summary and explanation above are still available. Use the original-source link when you want to read the full page.')));
      });
  }

  /* --------------------------------------------------------------- views */
  const VIEWS = {};

  VIEWS.overview = el => {
    el.append(...header('Overview', 'Your daily brief is ready below, followed by the few checks and controls that shape what Personal Crew does next.'));
    load(el, '/overview', d => {
      state.version = d.app && d.app.version || state.version;
      state.badges.edits = d.pending_edits ? {n: d.pending_edits, label: d.pending_edits + ' saved edits to review', cls: 'pc-warn'} : null;
      renderNav();
      const wrap = h('div', {class: 'pc-overview'});
      if (d.pending_edits) wrap.append(h('div', {class: 'pc-banner', role: 'note'}, h('strong', null, d.pending_edits === 1 ? '1 of your saved edits is no longer in its file. '
          : d.pending_edits + ' of your saved edits are no longer in their files. '),
        'An app update or a change made outside this page replaced ' + (d.pending_edits === 1 ? 'it' : 'them') +
        '. Review in Your edits: re-apply or discard each one. ', h('button', {class: 'pc-btn', type: 'button', onclick: () => go('edits', true)}, 'Open Your edits')));

      const warn = d.warnings || [];
      const issues = warn.filter(w => ['bad', 'blocked', 'failing', 'warn', 'check'].includes(w.status));
      const unknown = warn.filter(w => w.status === 'unknown');
      const healthy = warn.filter(w => w.status === 'ok');
      const allChecks = h('details', {class: 'pc-readiness-checks'},
        h('summary', null, h('span', null, 'Show every check'), h('span', {class: 'pc-small pc-muted'}, unknown.length + ' not checked')),
        h('div', {class: 'pc-check-list'}, warn.map(w => h('div', {class: 'pc-check-row'},
          pill(w.status), h('div', null, h('strong', null, w.what), h('p', null, w.effect),
            w.status !== 'ok' && w.fix && w.fix !== '—' ? h('p', {class: 'pc-small pc-muted'}, w.fix) : null)))));

      wrap.append(briefPreview(d.last_brief, d.briefs || []));

      const readiness = h('section', {class: 'pc-card pc-readiness', 'aria-labelledby': 'pc-readiness-title'},
        h('div', {class: 'pc-section-head'},
          h('div', null, h('div', {class: 'pc-kicker'}, 'Readiness'), h('h3', {id: 'pc-readiness-title'}, issues.length ? issues.length + (issues.length === 1 ? ' step needs attention' : ' steps need attention') : 'No blocking setup checks')),
          h('div', {class: 'pc-row'}, pill(issues.length ? 'warn' : 'ok', issues.length ? 'ACTION' : 'READY'), unknown.length ? pill('off', unknown.length + ' not checked') : null)),
        issues.length ? h('div', {class: 'pc-readiness-list'}, issues.map(w => h('div', {class: 'pc-readiness-item'},
          h('div', {class: 'pc-readiness-icon', 'aria-hidden': 'true'}, '!'),
          h('div', null, h('strong', null, w.what), h('p', null, w.effect), h('p', {class: 'pc-small pc-muted'}, w.fix))))) :
          h('p', {class: 'pc-small pc-muted'}, 'The app can open and read its local configuration. Run a brief when you want fresh sources.'),
        allChecks,
        h('div', {class: 'pc-readiness-foot'},
          h('span', null, healthy.length + ' checks passed · ' + unknown.length + ' deliberately not checked here'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => go('health', true)}, 'Source status')));

      const actions = h('section', {class: 'pc-setup-actions', 'aria-labelledby': 'pc-setup-title'},
        h('div', {class: 'pc-section-head'}, h('div', null, h('div', {class: 'pc-kicker'}, 'Set up your crew'),
          h('h3', {id: 'pc-setup-title'}, 'Three choices shape the next brief')),
        quickAction('Sources', 'Choose the feeds, pages and channels the brief reads.', 'sources', 'Manage sources'),
        quickAction('Topics', 'Set what should rise to the top and what should stay muted.', 'topics', 'Tune topics'),
        quickAction('Parameters', 'Adjust ranking, language, voice and read-only safety limits.', 'params', 'Open parameters')));
      wrap.append(h('div', {class: 'pc-overview-columns'}, readiness,
        h('div', null, actions, skillsSummary(d.skills || []))));

      wrap.append(h('details', {class: 'pc-cat pc-overview-paths'}, h('summary', null,
        h('span', {class: 'pc-cat-title'}, 'Where your data lives'), h('span', {class: 'pc-small pc-muted'}, 'App v' + (d.app ? d.app.version : '?'))),
        h('div', {class: 'pc-cat-body pc-path-list'}, (d.paths || []).map(p => h('div', {class: 'pc-row pc-between'},
          h('span', null, p.label), h('span', {class: 'pc-mono'}, p.path))))));
      return wrap;
    }, 'the overview');
  };

  VIEWS.brief = el => {
    el.append(...header('Daily brief', 'A calm, sectioned reading room for your latest saved edition: the lead story, all news, weather, changes and evidence.'));
    load(el, '/overview', d => {
      state.version = d.app && d.app.version || state.version;
      renderNav();
      return h('div', {class: 'pc-daily-brief'}, briefReader(d.last_brief, d.briefs || []));
    }, 'your daily brief');
  };

  function briefPreview(meta, history) {
    const selected = meta && meta.file || (history[0] && history[0].file) || null;
    const holder = h('div', {class: 'pc-brief-preview-content'});
    const section = h('section', {class: 'pc-brief-preview', 'aria-labelledby': 'pc-preview-title'},
      h('div', {class: 'pc-brief-preview-head'},
        h('div', null, h('div', {class: 'pc-kicker'}, 'Daily brief'),
          h('h3', {id: 'pc-preview-title'}, 'Your day, without the noise')),
        h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: () => go('brief', true)}, 'Open daily brief')),
      holder);
    if (!selected) {
      holder.append(h('div', {class: 'pc-brief-preview-empty'},
        h('p', null, 'Your first brief will appear here once sources are configured.'),
        h('div', {class: 'pc-row'},
          h('button', {class: 'pc-btn', type: 'button', onclick: () => go('sources', true)}, 'Choose sources'),
          h('button', {class: 'pc-btn', type: 'button', onclick: () => go('topics', true)}, 'Set topics'))));
      return section;
    }
    load(holder, '/briefing/brief?file=' + encodeURIComponent(selected), d => {
      const stories = d.stories || [];
      const feature = stories[0] || null;
      const verified = d.verification || {};
      const changes = d.changes || {};
      const total = d.stats && Number.isFinite(d.stats.stories) ? d.stats.stories : stories.length;
      const updated = Number(changes.new || 0) + Number(changes.updated || 0);
      const stat = (value, label) => h('div', {class: 'pc-brief-stat'}, h('strong', null, String(value)), h('span', null, label));
      return h('div', null,
        h('div', {class: 'pc-brief-preview-meta'},
          h('div', null, h('strong', null, (SLOT_LABEL[d.slot] || d.slot || 'Latest') + ' brief'),
            h('span', null, ' · ' + fmtBriefDate(d.generated_at))),
          h('div', {class: 'pc-row'},
            pill('ok', relativeAge(d.generated_at)),
            pill('info', total + (total === 1 ? ' story' : ' stories')))),
        h('div', {class: 'pc-brief-preview-grid'},
          feature ? h('article', {class: 'pc-brief-preview-lead'},
            h('div', {class: 'pc-story-tags'},
              h('span', {class: 'pc-story-category'}, CATEGORY_LABEL[String(feature.category || '').toLowerCase()] || feature.category || 'Lead'),
              pill(verificationTone(feature.verification), VERIFY_LABEL[feature.verification] || feature.verification || 'Not recorded')),
            h('h4', null, feature.title),
            feature.summary ? h('p', null, feature.summary) : null,
            feature.why ? h('p', {class: 'pc-story-why'}, h('strong', null, 'Why it matters. '), feature.why) : null,
            h('div', {class: 'pc-row'},
              h('button', {class: 'pc-btn', type: 'button', onclick: event => openStoryReader(feature, selected, event.currentTarget)}, 'Read lead in app'),
              feature.source_ref ? h('a', {class: 'pc-btn pc-ghost', href: feature.source_ref, target: '_blank', rel: 'noopener noreferrer'}, 'Open original ↗') : null))
            : h('div', {class: 'pc-state'}, 'No featured story in this edition.'),
          h('div', {class: 'pc-brief-preview-stats'},
            stat(total, 'current stories'),
            stat(d.stats && d.stats.sources || 0, 'source feeds'),
            stat(verified.verified || 0, 'verified'),
            stat(updated, 'new or changed'))),
        h('div', {class: 'pc-brief-preview-foot'},
          h('span', {class: 'pc-small pc-muted'}, history.length + (history.length === 1 ? ' saved edition' : ' saved editions') +
            (d.warnings && d.warnings.length ? ' · ' + d.warnings.length + (d.warnings.length === 1 ? ' source note' : ' source notes') : '')),
          h('span', {class: 'pc-small pc-muted'}, 'Tabs and full story reading are in Daily brief.')));
    }, 'the latest brief');
    return section;
  }

  function quickAction(title, text, view, label) {
    return h('button', {class: 'pc-quick-action', type: 'button', 'aria-label': label, onclick: () => go(view, true)},
      h('span', {class: 'pc-quick-action-copy'}, h('strong', null, title), h('span', null, text)),
      h('span', {class: 'pc-quick-action-go'}, label, ' →'));
  }

  function skillsSummary(skills) {
    const groups = {own: 'Your skills', vendor: 'Vendor', public: 'Public', shared: 'Shared setup'};
    const failed = skills.filter(s => s.status !== 'ok');
    const counts = Object.entries(groups).map(([kind, label]) => [label, skills.filter(s => s.kind === kind).length]).filter(([, n]) => n);
    return h('section', {class: 'pc-card pc-skills-summary', 'aria-labelledby': 'pc-skills-title'},
      h('div', {class: 'pc-section-head'}, h('div', null, h('div', {class: 'pc-kicker'}, 'Library'),
        h('h3', {id: 'pc-skills-title'}, skills.length + ' skills installed')),
        h('button', {class: 'pc-btn', type: 'button', onclick: () => go('skills', true)}, 'Browse skills')),
      h('div', {class: 'pc-skill-counts'}, counts.map(([label, n]) => h('span', null, h('strong', null, String(n)), label))),
      failed.length ? h('div', {class: 'pc-skill-issues'}, failed.map(s => h('button', {class: 'pc-row pc-between', type: 'button',
        onclick: () => { state.skillSel = {skill: s.key, path: s.root + '/SKILL.md'}; go('skills', true); }},
        h('span', null, s.label, h('span', {class: 'pc-small pc-muted'}, ' · ' + s.note)), pill(s.status)))) :
        h('p', {class: 'pc-small pc-muted'}, 'All skill folders and front matter pass the local checks. Code and vendor-managed files remain read-only here.'));
  }

  function briefReader(meta, history) {
    const selected = meta && meta.file || (history[0] && history[0].file) || null;
    const content = h('div', {class: 'pc-brief-content'});
    const runState = h('div', {class: 'pc-brief-run-state', role: 'status', 'aria-live': 'polite', hidden: true});
    const runButton = h('button', {class: 'pc-btn pc-primary pc-brief-run', type: 'button'}, 'Run brief');
    const epoch = state.briefRunEpoch;
    let watching = false;
    const draw = file => {
      content.replaceChildren();
      load(content, '/briefing/brief?file=' + encodeURIComponent(file), d => briefView(d, history), 'the latest brief');
    };
    const schedule = delay => {
      clearTimeout(state.briefRunPoll);
      state.briefRunPoll = setTimeout(() => pollRun(false), delay);
    };
    const renderRun = (r, showTerminal = true) => {
      const status = r && r.status || 'idle';
      const active = status === 'starting' || status === 'running';
      runButton.disabled = active;
      runButton.textContent = active ? 'Running…' : 'Run brief';
      if (status === 'idle' || (status === 'completed' && !showTerminal)) {
        runState.hidden = true;
        return;
      }
      const label = status === 'starting' ? 'STARTING' : status === 'running' ? 'RUNNING' : status === 'completed' ? 'COMPLETE' : 'FAILED';
      const tone = active ? 'warn' : status === 'completed' ? 'ok' : 'bad';
      const elapsed = r.elapsed_seconds != null ? ' · ' + fmtDuration(r.elapsed_seconds) : '';
      const finished = !active && r.finished_at ? ' · ' + relativeAge(r.finished_at).toLowerCase() : '';
      const detail = h('div', {class: 'pc-brief-run-copy'},
        h('strong', null, (SLOT_LABEL[r.slot] || 'Fresh') + ' brief'),
        h('p', null, (r.message || '') + elapsed + finished),
        active ? h('p', {class: 'pc-small pc-muted'}, 'Sources are being fetched in the background. You can leave this view.') : null);
      const log = status === 'failed' && r.log_tail
        ? h('details', {class: 'pc-brief-run-log'}, h('summary', null, 'Technical output'), h('pre', null, r.log_tail))
        : null;
      runState.replaceChildren(h('div', {class: 'pc-brief-run-head'}, pill(tone, label), detail));
      if (log) runState.append(log);
      runState.hidden = false;
    };
    const pollRun = async initial => {
      if (!state.alive || state.briefRunEpoch !== epoch) return;
      const wasWatching = watching;
      let result;
      try {
        result = await get('/briefing/run/status');
      } catch (e) {
        if (wasWatching || !initial) {
          runState.hidden = false;
          runState.replaceChildren(h('div', {class: 'pc-brief-run-head'}, pill('bad', 'STATUS UNKNOWN'),
            h('div', {class: 'pc-brief-run-copy'}, h('strong', null, 'Could not check the brief runner'),
              h('p', null, errMsg(e)))));
        }
        if (wasWatching) schedule(5000);
        return;
      }
      if (!state.alive || state.briefRunEpoch !== epoch) return;
      watching = result.status === 'starting' || result.status === 'running';
      renderRun(result, wasWatching || !initial);
      if (watching) schedule(2000);
      else if (wasWatching && result.status === 'completed') {
        toast('Fresh ' + (SLOT_LABEL[result.slot] || '').toLowerCase() + ' brief saved.');
        setTimeout(() => { if (state.alive && state.briefRunEpoch === epoch) go('brief', false); }, 650);
      }
    };
    const startRun = async () => {
      const slot = briefSlotNow();
      const choice = h('select', {id: 'pc-run-slot'},
        Object.entries(SLOT_LABEL).map(([value, label]) => h('option', {value, selected: value === slot || null}, label)));
      const ok = await dialog({
        title: 'Run a fresh brief?',
        body: h('div', null,
          h('p', null, 'This fetches every enabled source and writes a new local brief. It can take a few minutes.'),
          h('p', {class: 'pc-small pc-muted'}, 'It does not send mail, post to social media, book, pay, or change your source settings.'),
          h('label', {class: 'pc-field', for: 'pc-run-slot'}, h('span', null, 'Brief'), choice)),
        ok: 'Run brief',
      });
      if (!ok) return;
      runButton.disabled = true;
      runButton.textContent = 'Starting…';
      try {
        const result = await post('/briefing/run', {slot: choice.value});
        watching = true;
        renderRun(result, true);
        toast((SLOT_LABEL[choice.value] || 'Brief') + ' brief started.');
        schedule(1500);
      } catch (e) {
        runButton.disabled = false;
        runButton.textContent = 'Run brief';
        toast(errMsg(e), true);
        pollRun(false);
      }
    };
    runButton.addEventListener('click', startRun);
    const picker = history.length > 1 ? h('label', {class: 'pc-brief-picker'},
      h('span', null, 'Stored briefs'), h('select', {'aria-label': 'Stored briefs', onchange: e => draw(e.target.value)},
        history.map(item => h('option', {value: item.file, selected: item.file === selected || null},
          fmtDay(item.date + 'T12:00:00') + ' · ' + (SLOT_LABEL[item.slot] || item.slot))))) : null;
    if (selected) draw(selected);
    else content.append(h('div', {class: 'pc-brief-empty'},
      h('div', {class: 'pc-brief-empty-mark', 'aria-hidden': 'true'}, '○'),
      h('div', null, h('h4', null, 'Your first brief will appear here'),
        h('p', null, 'It will stay readable in the dashboard, alongside weather, the strongest stories, why each one matters, source verification and what changed since the last run.'),
        h('div', {class: 'pc-row'}, h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: () => go('sources', true)}, 'Choose sources'),
          h('button', {class: 'pc-btn', type: 'button', onclick: () => go('topics', true)}, 'Set topics')))));
    pollRun(true);
    return h('section', {class: 'pc-brief', 'aria-labelledby': 'pc-brief-title'},
      h('div', {class: 'pc-brief-head'},
        h('div', null, h('div', {class: 'pc-kicker'}, 'Latest saved brief'),
          h('h3', {id: 'pc-brief-title'}, 'Your day, without the noise')),
        h('div', {class: 'pc-row pc-brief-head-tools'}, runButton,
          history.length ? pill('info', history.length + (history.length === 1 ? ' saved brief' : ' saved briefs')) : null, picker)),
      runState, content);
  }

  function briefView(d, history) {
    const stories = d.stories || [];
    const weather = d.weather || [];
    const warnings = d.warnings || [];
    const generated = d.generated_at;
    const generatedMs = Date.parse(generated);
    const hasGenerated = Number.isFinite(generatedMs);
    const age = relativeAge(generated);
    const stale = hasGenerated && Date.now() - generatedMs > 36 * 3600 * 1000;
    const verified = d.verification || {};
    const changes = d.changes || {};
    const totalStories = d.stats && Number.isFinite(d.stats.stories) ? d.stats.stories : stories.length;
    const feature = stories[0] || null;

    const stat = (value, label) => h('div', {class: 'pc-brief-stat'}, h('strong', null, String(value)), h('span', null, label));
    const updated = Number(changes.new || 0) + Number(changes.updated || 0);
    const recs = (d.recommendations || []).length ? h('section', {class: 'pc-brief-next pc-tab-card', 'aria-labelledby': 'pc-next-title'},
      h('div', {class: 'pc-kicker'}, 'Suggested next'), h('h4', {id: 'pc-next-title'}, 'Use the brief'),
      h('div', {class: 'pc-next-list'}, d.recommendations.map((r, i) => h('div', null,
        h('span', {class: 'pc-next-number'}, String(i + 1)), h('div', null, h('strong', null, r.title), h('p', null, r.rationale)))))) : null;

    const weatherPanel = weather.length ? h('section', {class: 'pc-brief-weather pc-tab-card', 'aria-labelledby': 'pc-weather-title'},
      h('div', {class: 'pc-kicker'}, 'Weather'), h('h4', {id: 'pc-weather-title'}, 'Across your places'),
      h('div', {class: 'pc-weather-list'}, weather.map(w => {
        const temp = w.current_c == null ? '—' : Math.round(w.current_c) + '°';
        const highLow = w.high_c == null && w.low_c == null ? 'High / low unavailable' : 'H ' + (w.high_c == null ? '—' : Math.round(w.high_c) + '°') + ' · L ' + (w.low_c == null ? '—' : Math.round(w.low_c) + '°');
        const next = w.next_rain ? 'Rain ' + shortClock(w.next_rain.start) + (w.next_rain.max_mm == null ? '' : ' · ' + w.next_rain.max_mm + ' mm') : 'No rain window';
        return h('div', {class: 'pc-weather-row'}, h('span', {class: 'pc-weather-temp'}, temp),
          h('div', null, h('strong', null, w.city), h('span', null, w.conditions || highLow)),
          h('span', {class: 'pc-small pc-muted'}, w.conditions ? highLow + ' · ' + next : next));
      }))) : h('div', {class: 'pc-tab-empty'},
        h('div', {class: 'pc-kicker'}, 'Weather'), h('h4', null, 'No weather places in this brief'),
        h('p', {class: 'pc-small pc-muted'}, 'Weather appears when the briefing engine has configured places and a usable forecast.'));

    const changesPanel = h('section', {class: 'pc-brief-changes pc-tab-card', 'aria-labelledby': 'pc-changes-title'},
      h('div', {class: 'pc-kicker'}, 'Against the last run'), h('h4', {id: 'pc-changes-title'}, 'What is actually new'),
      h('div', {class: 'pc-change-stats'}, stat(changes.new || 0, 'new'), stat(changes.updated || 0, 'updated'), stat(changes.unchanged || 0, 'unchanged')),
      h('p', {class: 'pc-small pc-muted'}, changes.basis || 'No comparison basis was stored for this brief.'));

    const verificationPanel = h('section', {class: 'pc-brief-verification pc-tab-card', 'aria-labelledby': 'pc-verification-title'},
      h('div', {class: 'pc-kicker'}, 'Evidence'), h('h4', {id: 'pc-verification-title'}, 'Source verification'),
      h('div', {class: 'pc-verify-grid'}, stat(verified.verified || 0, 'verified'), stat(verified.primary || 0, 'primary'),
        stat(verified.cross_checked || 0, 'cross-checked'), stat(verified.dropped || 0, 'dropped')),
      h('p', {class: 'pc-small pc-muted'}, 'A provider or curated feed is not the same as reading the primary page. Each story keeps its own label.'));

    const categoryOrder = [];
    const categoryCounts = new Map();
    for (const story of stories) {
      const key = String(story.category || 'other').toLowerCase();
      if (!categoryCounts.has(key)) categoryOrder.push(key);
      categoryCounts.set(key, Number(categoryCounts.get(key) || 0) + 1);
    }
    let selectedCategory = 'all';
    const categoryRail = h('div', {class: 'pc-story-filters', role: 'group', 'aria-label': 'Filter stories by category'});
    const newsList = h('div', {class: 'pc-story-list pc-story-list-all'});
    const filterButtons = new Map();
    const drawNews = () => {
      const visible = selectedCategory === 'all' ? stories
        : stories.filter(story => String(story.category || 'other').toLowerCase() === selectedCategory);
      newsList.replaceChildren(...visible.map(story => briefStory(story, stories.indexOf(story) + 1, false, d.file)));
    };
    for (const [key, label, count] of [
      ['all', 'All stories', stories.length],
      ...categoryOrder.map(category => [category, CATEGORY_LABEL[category] || category, categoryCounts.get(category)]),
    ]) {
      const button = h('button', {
        class: 'pc-story-filter', type: 'button', 'aria-pressed': String(key === selectedCategory),
        onclick: () => {
          selectedCategory = key;
          for (const [filter, control] of filterButtons) control.setAttribute('aria-pressed', String(filter === key));
          drawNews();
        },
      }, label, h('span', null, String(count)));
      filterButtons.set(key, button);
      categoryRail.append(button);
    }
    drawNews();
    const newsPanel = stories.length ? h('div', null, categoryRail, newsList) : h('div', {class: 'pc-tab-empty'},
      h('div', {class: 'pc-kicker'}, 'News'), h('h4', null, 'No current stories in this brief'),
      h('p', {class: 'pc-small pc-muted'}, warnings.length ? 'The source notes in Evidence may explain why.' : 'Run a fresh brief when sources are ready.'));

    const changedStories = stories.filter(story => story.change_status === 'new' || story.change_status === 'updated').slice(0, 6);
    const changesDetail = changedStories.length ? h('div', {class: 'pc-change-list'},
      h('div', {class: 'pc-kicker'}, 'Stories marked new or updated'),
      changedStories.map(story => h('div', {class: 'pc-change-row'},
        h('strong', null, story.title),
        pill(story.change_status === 'updated' ? 'info' : 'ok', String(story.change_status || 'new').toUpperCase())))) : null;
    const changesView = h('div', {class: 'pc-brief-tab-stack'}, changesPanel, changesDetail);

    const evidenceView = h('div', {class: 'pc-brief-tab-stack'},
      verificationPanel,
      warnings.length ? h('section', {class: 'pc-brief-warnings pc-tab-card', 'aria-labelledby': 'pc-warnings-title'},
        h('div', {class: 'pc-kicker'}, 'Source notes'),
        h('h4', {id: 'pc-warnings-title'}, warnings.length + (warnings.length === 1 ? ' note' : ' notes')),
        h('ul', null, warnings.map(w => h('li', null, w)))) : h('div', {class: 'pc-tab-empty'},
          h('div', {class: 'pc-kicker'}, 'Source notes'), h('h4', null, 'No source notes were stored'),
          h('p', {class: 'pc-small pc-muted'}, 'That means nothing was reported to this reader; it is not a guarantee that every publisher was reachable.')),
      h('section', {class: 'pc-tab-card pc-evidence-path'},
        h('div', {class: 'pc-kicker'}, 'Stored evidence'),
        h('div', {class: 'pc-json-path'}, h('span', null, 'Brief file'), h('span', {class: 'pc-mono'}, d.file || 'data/briefs/')),
        h('div', {class: 'pc-json-path'}, h('span', null, 'Brief history'), h('span', null, history.length + (history.length === 1 ? ' version remains on disk' : ' versions remain on disk'))),
        d.stored_at ? h('div', {class: 'pc-json-path'}, h('span', null, 'File saved'), h('span', null, fmtDate(d.stored_at))) : null,
        totalStories > stories.length ? h('p', {class: 'pc-small pc-muted'}, 'The dashboard reader shows the first ' + stories.length + ' of ' + totalStories + ' stories. The stored JSON retains the full set.') : null,
        h('p', {class: 'pc-small pc-muted'}, 'The in-app article reader fetches only a source already attached to this stored story. It presents readable public text with links and scripts removed.')));

    const overviewView = h('div', {class: 'pc-brief-tab-stack'},
      h('div', {class: 'pc-brief-lead-grid pc-brief-lead-solo'},
        feature ? briefStory(feature, 1, true, d.file) : h('div', {class: 'pc-state'}, 'No featured story in this brief.')),
      recs);
    const tabDefs = [
      {id: 'overview', label: 'Overview', panel: overviewView},
      {id: 'news', label: 'News', count: stories.length, panel: newsPanel},
      {id: 'weather', label: 'Weather', count: weather.length, panel: weatherPanel},
      {id: 'changes', label: 'Changes', count: updated, panel: changesView},
      {id: 'evidence', label: 'Evidence', count: warnings.length, panel: evidenceView},
    ];
    const tablist = h('div', {class: 'pc-brief-tabs', role: 'tablist', 'aria-label': 'Brief sections'});
    const panels = h('div', {class: 'pc-brief-tabpanels'});
    const buttons = [];
    const selectTab = (id, moveFocus = false) => {
      tabDefs.forEach((tab, index) => {
        const selected = tab.id === id;
        buttons[index].setAttribute('aria-selected', String(selected));
        buttons[index].tabIndex = selected ? 0 : -1;
        tab.panel.hidden = !selected;
        if (selected && moveFocus) buttons[index].focus();
      });
    };
    tabDefs.forEach((tab, index) => {
      const tabId = 'pc-brief-tab-' + tab.id;
      const panelId = 'pc-brief-panel-' + tab.id;
      const button = h('button', {
        class: 'pc-brief-tab', type: 'button', role: 'tab', id: tabId, 'aria-controls': panelId,
        'aria-selected': String(index === 0), tabindex: index === 0 ? '0' : '-1',
        onclick: () => selectTab(tab.id),
        onkeydown: event => {
          let next = null;
          if (event.key === 'ArrowRight') next = (index + 1) % tabDefs.length;
          else if (event.key === 'ArrowLeft') next = (index - 1 + tabDefs.length) % tabDefs.length;
          else if (event.key === 'Home') next = 0;
          else if (event.key === 'End') next = tabDefs.length - 1;
          if (next !== null) { event.preventDefault(); selectTab(tabDefs[next].id, true); }
        },
      }, h('span', null, tab.label), tab.count != null ? h('span', {class: 'pc-brief-tab-count'}, String(tab.count)) : null);
      buttons.push(button);
      tablist.append(button);
      tab.panel.id = panelId;
      tab.panel.className = (tab.panel.className + ' pc-brief-tabpanel').trim();
      tab.panel.setAttribute('role', 'tabpanel');
      tab.panel.setAttribute('aria-labelledby', tabId);
      tab.panel.tabIndex = 0;
      tab.panel.hidden = index !== 0;
      panels.append(tab.panel);
    });

    return h('div', {class: 'pc-brief-body'},
      h('div', {class: 'pc-brief-meta'},
        h('div', null, h('strong', null, (SLOT_LABEL[d.slot] || d.slot || 'Brief') + ' brief'), h('span', null, ' · ' + fmtBriefDate(generated))),
        h('div', {class: 'pc-row'}, !hasGenerated ? pill('off', 'FRESHNESS UNKNOWN') : stale ? pill('warn', 'STALE · ' + age) : pill('ok', age),
          pill(verified.dropped ? 'info' : 'ok', totalStories + ' current'), warnings.length ? pill('warn', warnings.length + (warnings.length === 1 ? ' source note' : ' source notes')) : null)),
      h('div', {class: 'pc-brief-summary'}, stat(totalStories, 'current stories'), stat(d.stats && d.stats.sources || 0, 'source feeds'),
        stat(verified.verified || 0, 'verified'), stat(updated, 'new or changed')),
      tablist,
      panels);
  }

  function shortClock(value) {
    const d = new Date(value);
    return isNaN(d) ? String(value || '—') : d.toLocaleTimeString(undefined, {hour: '2-digit', minute: '2-digit'});
  }

  function briefStory(s, index, featured = false, file = null) {
    const cat = CATEGORY_LABEL[String(s.category || '').toLowerCase()] || s.category || 'Update';
    const open = event => openStoryReader(s, file, event.currentTarget);
    const title = h('button', {class: 'pc-story-open', type: 'button', onclick: open,
      'aria-label': 'Read story: ' + (s.title || 'Untitled update')}, s.title);
    return h('article', {class: 'pc-story' + (featured ? ' pc-story-featured' : '')},
      h('div', {class: 'pc-story-index', 'aria-hidden': 'true'}, String(index).padStart(2, '0')),
      h('div', {class: 'pc-story-body'},
        h('div', {class: 'pc-story-tags'}, h('span', {class: 'pc-story-category'}, cat),
          s.change_status === 'updated' ? pill('info', 'UPDATED') : null,
          pill(verificationTone(s.verification), VERIFY_LABEL[s.verification] || s.verification || 'Not recorded')),
        featured ? h('h4', {class: 'pc-story-title'}, title) : h('h5', {class: 'pc-story-title'}, title),
        s.summary ? h('p', {class: 'pc-story-summary'}, s.summary) : null,
        s.why ? h('p', {class: 'pc-story-why'}, h('strong', null, 'Why it matters. '), s.why) : null,
        h('div', {class: 'pc-story-meta'}, s.published_at ? h('span', null, 'Published ' + fmtDate(s.published_at)) : null,
          s.source_type ? h('span', null, 'via ' + s.source_type) : null,
          h('button', {class: 'pc-story-read', type: 'button', onclick: open}, 'Read in app'),
          s.source_ref ? h('a', {href: s.source_ref, target: '_blank', rel: 'noopener noreferrer'}, 'Open original ↗') : null)));
  }

  /* ---- Briefing: Sources */
  VIEWS.sources = el => {
    el.append(...header('Briefing sources', 'Every source the brief reads. Switch any of them off or on, and add your own: YouTube channels, RSS or Atom feeds, GitHub releases and web pages. Nothing on this page goes online; addresses are read at the next brief.'));
    const holder = h('div'); el.append(holder);
    const draw = () => { holder.replaceChildren(); load(holder, '/briefing/channels', d => channelsCard(d, draw), 'your channel list'); };
    draw();
    const reg = h('div', {class: 'pc-gap'}); el.append(reg);
    const drawSources = () => { reg.replaceChildren(); load(reg, '/briefing/sources', d => sourcesBlock(d, drawSources), 'the source list'); };
    drawSources();
  };
  function channelsCard(d, redraw) {
    const list = d.channels || [], limit = d.limit || 100, full = list.length >= limit;
    const input = h('input', {type: 'text', id: 'pc-ch-input', 'data-focus': 'ch-input', placeholder: 'youtube.com/@channel · youtube.com/channel/UC… · @handle', 'aria-describedby': 'pc-ch-hint pc-ch-err', autocomplete: 'off', spellcheck: 'false', style: 'flex:1;min-width:260px', maxlength: '300'});
    const name = h('input', {type: 'text', id: 'pc-ch-name', placeholder: 'Optional', maxlength: '120', style: 'width:200px'});
    const err = h('div', {id: 'pc-ch-err', class: 'pc-err', role: 'alert'});
    const add = h('button', {class: 'pc-btn pc-primary', type: 'submit', disabled: full || null}, 'Add channel');
    const fail = m => { err.textContent = m; input.setAttribute('aria-invalid', 'true'); input.focus(); };
    input.addEventListener('input', () => { if (err.textContent) { err.textContent = ''; input.removeAttribute('aria-invalid'); } });
    const form = h('form', {class: 'pc-card', 'aria-labelledby': 'pc-ch-h', novalidate: true, onsubmit: async e => {
      e.preventDefault();
      const r = parseChannel(input.value);
      if (r.error) return fail(r.error);
      // Same rule as the backend: a handle compared case-insensitively, a channel id exactly.
      const dup = r.handle
        ? list.some(c => (c.handle || '').toLowerCase() === r.handle.toLowerCase())
        : list.some(c => c.channel_id === r.channel_id);
      if (dup) return fail((r.handle || r.channel_id) + ' is already in your list.');
      add.disabled = true;
      try { await post('/briefing/channels', {input: input.value.trim(), name: name.value.trim()}); toast('Added ' + (name.value.trim() || r.handle || r.channel_id) + '. Its id resolves at the next brief.'); state.refocus = 'ch-input'; redraw(); }
      catch (ex) { add.disabled = false; fail(errMsg(ex)); }
    }},
      h('div', {class: 'pc-row pc-between'}, h('h3', {id: 'pc-ch-h', style: 'margin:0'}, 'YouTube channels'),
        h('span', {class: 'pc-small pc-muted'}, list.length + ' / ' + limit + ' · ' + list.filter(c => c.enabled).length + ' enabled')),
      h('div', {class: 'pc-row', style: 'margin-top:10px;align-items:flex-end'},
        h('label', {class: 'pc-field', for: 'pc-ch-input', style: 'flex:1'}, h('span', null, 'Channel address'), input),
        h('label', {class: 'pc-field', for: 'pc-ch-name'}, h('span', null, 'Display name'), name), add),
      h('div', {id: 'pc-ch-hint', class: 'pc-hint'}, full ? 'The list is full (' + limit + '). Remove a channel to add another.' : 'Accepted: youtube.com/@name (also www. and m.), youtube.com/channel/UC…, or a bare @handle.'),
      err,
      list.length ? channelTable(list, redraw) : h('div', {class: 'pc-state', style: 'margin-top:12px'}, h('p', null, 'No channels yet.'),
        h('p', {class: 'pc-small'}, 'Paste a channel address above. The brief reads the newest videos and keeps only the news in their transcripts.')),
      h('p', {class: 'pc-small pc-muted', style: 'margin:10px 0 0'}, 'Saved to ', h('span', {class: 'pc-mono'}, d.path || 'data/briefing/youtube-channels.json'), d.seeded ? ' (first opened: seeded from the registry)' : ''));
    return form;
  }
  function channelTable(list, redraw) {
    return h('div', {class: 'pc-tablecard', style: 'margin-top:12px'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Your YouTube channels'),
      h('thead', null, h('tr', null, h('th', null, 'Channel'), h('th', null, 'Handle or id'), h('th', null, 'Enabled'), h('th', null, 'Added'), h('th', null, 'Last resolve'), h('th', null, h('span', {class: 'pc-sr'}, 'Remove')))),
      h('tbody', null, list.map(c => {
        const key = c.handle || c.channel_id;
        const st = c.status || {};
        return h('tr', null,
          h('td', null, h('strong', null, c.name || key), c.source === 'default' ? h('span', {class: 'pc-small pc-muted'}, ' · default') : null),
          h('td', {class: 'pc-mono'}, h('a', {href: c.url, target: '_blank', rel: 'noopener noreferrer'}, key), c.handle && c.channel_id ? h('div', {class: 'pc-small pc-muted'}, c.channel_id) : null),
          h('td', null, h('button', {class: 'pc-switch', role: 'switch', type: 'button', 'data-focus': 'sw-' + key, 'aria-checked': String(!!c.enabled), 'aria-label': (c.enabled ? 'Disable ' : 'Enable ') + (c.name || key),
            onclick: async ev => { const b = ev.currentTarget; b.disabled = true; try { await post('/briefing/channels/enabled', {key, enabled: !c.enabled}); toast((c.enabled ? 'Disabled ' : 'Enabled ') + (c.name || key) + '.'); state.refocus = 'sw-' + key; redraw(); }
              catch (e) { b.disabled = false; toast(errMsg(e), true); } }})),
          h('td', {class: 'pc-small'}, fmtDay(c.added_at)),
          h('td', null, pill(st.state || 'unknown', st.label || 'Not yet'), st.detail ? h('div', {class: 'pc-small pc-muted'}, st.detail) : null),
          h('td', null, h('button', {class: 'pc-btn pc-ghost', type: 'button', 'aria-label': 'Remove ' + (c.name || key), onclick: async ev => {
            const ok = await dialog({title: 'Remove ' + (c.name || key) + '?', body: h('p', null, 'The brief stops reading ' + key + '. You can add it back later.'), ok: 'Remove', danger: true, opener: ev.currentTarget});
            if (!ok) return;
            try { await post('/briefing/channels/remove', {key}); toast('Removed ' + (c.name || key) + '.'); state.refocus = 'ch-input'; redraw(); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Remove')));
      }))));
  }
  /* Source switches and the sources Luis adds (data/briefing/source-overrides.json). */
  const KIND_LABEL = {rss: 'RSS', atom: 'Atom', github_releases: 'GitHub releases', web: 'Web page'};
  const normUrl = u => { try { const x = new URL(u); return x.hostname.toLowerCase().replace(/^www\./, '') + x.pathname.replace(/\/+$/, '').toLowerCase(); } catch (_) { return ''; } };
  const ghRepo = u => { const m = /^https:\/\/github\.com\/([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+?)(?:\.git)?(?:\/releases(?:\.atom)?)?\/?$/.exec(String(u || '').trim()); return m ? (m[1] + '/' + m[2]).toLowerCase() : null; };
  const dupKey = u => ghRepo(u) ? 'github:' + ghRepo(u) : normUrl(u);
  const guessKind = u => ghRepo(u) ? 'github_releases' : /(\.atom|\/atom\/?)(\?|$)/i.test(u) ? 'atom' : /(\.xml|\.rss|\/feed\/?|\/rss\/?|feeds?\.)/i.test(u) ? 'rss' : 'web';
  /** Client-side check for fast feedback; the server re-checks everything. */
  function checkSourceUrl(raw, d) {
    const s = String(raw || '').trim();
    if (!s) return 'Paste the source’s address (https://…).';
    if (/\s/.test(s)) return 'An address has no spaces.';
    let u; try { u = new URL(s); } catch (_) { return 'That is not a web address.'; }
    if (u.protocol !== 'https:') return 'Only https:// addresses are accepted.';
    if (u.username || u.password || u.port) return 'Paste the plain address, without a user name, password or port.';
    const host = u.hostname.toLowerCase();
    if (/(^|\.)youtube\.com$|^youtu\.be$/.test(host)) return 'YouTube channels go in the YouTube channels list above.';
    if (!host.includes('.') || /^\[|^\d+\.\d+\.\d+\.\d+$/.test(host) || /(\.local|\.internal|\.lan|\.localhost|\.home\.arpa)$/.test(host)) return 'Use a public web address.';
    const key = dupKey(s);
    const reg = (d.sources || []).find(x => x.url && dupKey(x.url) === key);
    if (reg) return 'That address is already in the registry as ' + reg.name + '.';
    const mine = (d.added || []).find(x => x.url && dupKey(x.url) === key);
    if (mine) return 'You already added that address as ' + mine.name + '.';
    return null;
  }
  function sourceSwitch(s, redraw) {
    if (s.locked) return h('span', {class: 'pc-lock', title: s.reason}, s.locked === 'unavailable' ? 'Unavailable' : s.locked === 'youtube' ? 'In channels' : 'Read by hand');
    return h('button', {class: 'pc-switch', role: 'switch', type: 'button', 'data-focus': 'src-' + s.id, 'aria-checked': String(!!s.on),
      'aria-label': (s.on ? 'Switch off ' : 'Switch on ') + s.name,
      onclick: async ev => { const b = ev.currentTarget; b.disabled = true;
        try { await post('/briefing/sources/toggle', {id: s.id, on: !s.on}); toast((s.on ? 'Switched off ' : 'Switched on ') + s.name + '. It applies at the next brief.'); state.refocus = 'src-' + s.id; redraw(); }
        catch (e) { b.disabled = false; toast(errMsg(e), true); } }});
  }
  function sourcesBlock(d, redraw) {
    const src = d.sources || [], cats = d.categories || {}, added = d.added || [], counts = d.counts || {};
    const order = Object.keys(cats).filter(k => k !== 'youtube' && src.some(s => s.category === k))
      .concat([...new Set(src.map(s => s.category))].filter(k => k !== 'youtube' && !(k in cats)));
    const cad = {D: 'daily', W: 'weekly', M: 'monthly'};
    const addBtn = h('button', {class: 'pc-btn', type: 'button', 'data-focus': 'src-add', disabled: d.malformed || added.length >= (d.limit || 200) || null,
      onclick: ev => addSourceDialog(d, redraw, ev.currentTarget)}, 'Add a source…');
    return h('div', null,
      h('div', {class: 'pc-row pc-between'}, h('h3', {style: 'margin:0'}, 'Other sources'),
        h('div', {class: 'pc-row'}, pill('enabled', (counts.on || 0) + ' on'), counts.changed ? pill('info', counts.changed + ' switched by you') : null,
          added.length ? pill('info', added.length + ' added by you') : null, addBtn)),
      h('p', {class: 'pc-small pc-muted', style: 'margin:6px 0 12px'}, 'Your switches and additions are saved to ', h('span', {class: 'pc-mono'}, d.path),
        '. The registry itself (', h('span', {class: 'pc-mono'}, 'skills/briefing/config/source-registry.yaml'), ') is never changed.'),
      (d.warnings || []).length ? h('div', {class: 'pc-banner', role: 'note'}, h('strong', null, d.malformed ? 'Your source file could not be used.' : 'Check these:'),
        h('ul', null, d.warnings.map(w => h('li', null, w)))) : null,
      added.length ? addedTable(added, cats, redraw) : null,
      src.length ? order.map(k => {
        const rows = src.filter(s => s.category === k), on = rows.filter(s => s.on).length;
        state.openCats = state.openCats || new Set();
        // Keep a category open across the reload a switch causes, so focus can return to that switch.
        return h('details', {class: 'pc-cat', open: state.openCats.has(k) || null, ontoggle: ev => { if (ev.currentTarget.open) state.openCats.add(k); else state.openCats.delete(k); }},
          h('summary', null, h('span', {class: 'pc-cat-title'}, cats[k] || k), h('span', {class: 'pc-small pc-muted'}, on + ' of ' + rows.length + ' on'),
            rows.some(s => s.toggle !== null && s.toggle !== undefined) ? pill('info', 'changed') : null),
          h('div', {class: 'pc-cat-body'}, h('table', null, h('caption', {class: 'pc-sr'}, cats[k] || k),
            h('thead', null, h('tr', null, h('th', null, 'On'), h('th', null, 'Source'), h('th', null, 'Registry status'), h('th', null, 'Read as'), h('th', null, 'Cadence'))),
            h('tbody', null, rows.map(s => h('tr', null, h('td', null, sourceSwitch(s, redraw)),
              h('td', null, s.url ? h('a', {href: s.url, target: '_blank', rel: 'noopener noreferrer'}, s.name || s.id) : (s.name || s.id),
                s.toggle !== null && s.toggle !== undefined ? h('span', {class: 'pc-small pc-muted'}, ' · switched ' + (s.toggle ? 'on' : 'off') + ' by you') : null,
                s.locked ? h('div', {class: 'pc-small pc-muted'}, s.reason) : s.note ? h('div', {class: 'pc-small pc-muted'}, s.note) : null),
              h('td', null, pill(s.status)), h('td', {class: 'pc-mono'}, s.fetch || '—'), h('td', {class: 'pc-small'}, cad[s.cadence] || s.cadence || '—')))))));
      }) : h('div', {class: 'pc-state'}, h('p', null, 'The registry lists no sources.')));
  }
  function addedTable(added, cats, redraw) {
    return h('div', {class: 'pc-tablecard', style: 'margin:4px 0 14px'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Sources you added'),
      h('thead', null, h('tr', null, h('th', null, 'On'), h('th', null, 'Your source'), h('th', null, 'Read as'), h('th', null, 'Category'), h('th', null, 'Added'), h('th', null, h('span', {class: 'pc-sr'}, 'Remove')))),
      h('tbody', null, added.map(e => h('tr', null,
        h('td', null, e.problem ? pill('bad', 'Skipped') : h('button', {class: 'pc-switch', role: 'switch', type: 'button', 'data-focus': 'add-' + e.id, 'aria-checked': String(!!e.enabled),
          'aria-label': (e.enabled ? 'Switch off ' : 'Switch on ') + e.name,
          onclick: async ev => { const b = ev.currentTarget; b.disabled = true;
            try { await post('/briefing/sources/enabled', {id: e.id, on: !e.enabled}); toast((e.enabled ? 'Switched off ' : 'Switched on ') + e.name + '.'); state.refocus = 'add-' + e.id; redraw(); }
            catch (x) { b.disabled = false; toast(errMsg(x), true); } }})),
        h('td', null, h('strong', null, e.name), h('div', {class: 'pc-small'}, h('a', {href: e.url, target: '_blank', rel: 'noopener noreferrer'}, e.url)),
          e.problem ? h('div', {class: 'pc-err'}, 'The brief skips it: ' + e.problem) : null),
        h('td', null, KIND_LABEL[e.kind] || e.kind), h('td', {class: 'pc-small'}, cats[e.category] || e.category), h('td', {class: 'pc-small'}, fmtDay(e.added_at)),
        h('td', null, h('button', {class: 'pc-btn pc-ghost', type: 'button', 'aria-label': 'Remove ' + e.name, onclick: async ev => {
          const ok = await dialog({title: 'Remove ' + e.name + '?', body: h('p', null, 'The brief stops reading ' + e.url + '. You can add it again later.'), ok: 'Remove', danger: true, opener: ev.currentTarget});
          if (!ok) return;
          try { await post('/briefing/sources/remove', {id: e.id}); toast('Removed ' + e.name + '.'); state.refocus = 'src-add'; redraw(); }
          catch (x) { toast(errMsg(x), true); }
        }}, 'Remove')))))));
  }
  /** One dialog for both "Add a source" and "Accept a Discover proposal": the primary click is the yes. */
  function sourceForm(d, preset) {
    const cats = d.addable_categories || Object.keys(d.categories || {}).filter(k => k !== 'youtube'), labels = d.categories || {};
    const url = h('input', {type: 'url', id: 'pc-src-url', value: preset.url || '', placeholder: 'https://example.org/feed.xml', autocomplete: 'off', spellcheck: 'false', maxlength: '2048',
      readonly: preset.fixedUrl || null, 'aria-describedby': 'pc-src-hint pc-src-err'});
    const name = h('input', {type: 'text', id: 'pc-src-name', value: preset.name || '', placeholder: 'Optional', maxlength: '120'});
    const kind = h('select', {id: 'pc-src-kind', disabled: preset.fixedKind || null}, h('option', {value: ''}, 'Detect from the address'),
      ['rss', 'atom', 'github_releases', 'web'].map(k => h('option', {value: k, selected: preset.kind === k || null}, KIND_LABEL[k])));
    const cat = h('select', {id: 'pc-src-cat'}, h('option', {value: ''}, 'Choose…'), cats.map(k => h('option', {value: k, selected: preset.category === k || null}, labels[k] || k)));
    const hint = h('div', {id: 'pc-src-hint', class: 'pc-hint'});
    const err = h('div', {id: 'pc-src-err', class: 'pc-err', role: 'alert'});
    // A GitHub address forces the category; leaving it restores Luis's own choice, so a feed is
    // never filed under GitHub releases just because a repo address was typed first.
    let forced = false, chosen = cat.value;
    cat.addEventListener('change', () => { if (!forced) chosen = cat.value; });
    const sync = () => {
      const k = kind.value || guessKind(url.value.trim());
      const gh = k === 'github_releases';
      if (gh && cats.includes('github_releases')) { if (!forced) chosen = cat.value; cat.value = 'github_releases'; cat.disabled = true; forced = true; }
      else { if (forced) { cat.value = chosen; forced = false; } cat.disabled = false; }
      hint.textContent = gh ? 'GitHub releases are always filed under “' + (labels.github_releases || 'github_releases') + '”: the brief reads the repo’s releases feed.'
        : 'Read as: ' + (KIND_LABEL[k] || k) + '. A web page is read once per brief, keeping links under its own path.';
    };
    [url, kind].forEach(x => x.addEventListener('input', () => { err.textContent = ''; url.removeAttribute('aria-invalid'); sync(); }));
    sync();
    const body = h('div', null,
      preset.note ? h('p', {class: 'pc-small pc-muted', style: 'margin-top:0'}, preset.note) : null,
      h('div', {class: 'pc-form'},
        h('label', {class: 'pc-field', for: 'pc-src-url'}, h('span', null, 'Address'), url),
        h('label', {class: 'pc-field', for: 'pc-src-name'}, h('span', null, 'Name'), name),
        h('label', {class: 'pc-field', for: 'pc-src-kind'}, h('span', null, 'Read as'), kind),
        h('label', {class: 'pc-field', for: 'pc-src-cat'}, h('span', null, 'Category'), cat)),
      hint, err);
    const values = () => ({url: url.value.trim(), name: name.value.trim(), kind: kind.value, category: cat.value});
    const fail = m => { err.textContent = m; if (/address|https|YouTube|registry|added/i.test(m)) { url.setAttribute('aria-invalid', 'true'); url.focus(); } else cat.focus(); };
    return {body, values, fail};
  }
  async function formDialog(title, okLabel, form, validate, submit, opener) {
    // A dialog that stays open on a refusal, so the message appears next to the field.
    return new Promise(resolve => {
      const okBtn = h('button', {class: 'pc-btn pc-primary', type: 'button'}, okLabel);
      const cancelBtn = h('button', {class: 'pc-btn', type: 'button'}, 'Cancel');
      const titleId = 'pc-dlg-' + Math.random().toString(36).slice(2);
      const dlg = h('dialog', {class: 'pc-dialog', 'aria-labelledby': titleId}, h('h3', {id: titleId}, title), form.body, h('div', {class: 'pc-row pc-dialog-actions'}, cancelBtn, okBtn));
      root.append(dlg);
      const done = v => { dlg.close(); dlg.remove(); if (opener && opener.isConnected) opener.focus(); resolve(v); };
      okBtn.addEventListener('click', async () => {
        const v = form.values(); const m = validate(v);
        if (m) return form.fail(m);
        okBtn.disabled = true;
        try { const r = await submit(v); done(r); } catch (e) { okBtn.disabled = false; form.fail(errMsg(e)); }
      });
      cancelBtn.addEventListener('click', () => done(null));
      dlg.addEventListener('cancel', e => { e.preventDefault(); done(null); });
      dlg.showModal(); (dlg.querySelector('input:not([readonly])') || cancelBtn).focus();
    });
  }
  async function addSourceDialog(d, redraw, opener) {
    const form = sourceForm(d, {});
    const r = await formDialog('Add a source', 'Add source', form,
      v => checkSourceUrl(v.url, d) || (!v.category && (v.kind || guessKind(v.url)) !== 'github_releases' ? 'Choose a category.' : null),
      v => post('/briefing/sources', {url: v.url, name: v.name, kind: v.kind || undefined, category: v.category || 'github_releases'}), opener);
    if (r) { const e = (r.added || [])[r.added.length - 1]; toast('Added ' + (e ? e.name : 'the source') + '. It is read at the next brief.'); state.refocus = 'src-add'; redraw(); }
  }

  /* ---- Briefing: Topics (the interests editor) */
  VIEWS.topics = el => {
    el.append(...header('Topics', 'What the brief looks for. Each keyword hit lifts a story or a transcript sentence; weight is 0 to 1. Muted terms hide anything that contains them.'));
    load(el, '/params', d => topicsEditor(d, () => go('topics')), 'your topics');
  };
  function topicsEditor(d, redraw) {
    const g = (d.groups || []).find(x => x.id === 'briefing.topics');
    if (!g) return h('div', {class: 'pc-state'}, 'Topics are not available: ' + (d.note || 'interests.yaml was not found.'));
    if (g.error) return h('div', {class: 'pc-state pc-error', role: 'alert'}, h('strong', null, 'Cannot read topics: '), g.error);
    const topics = JSON.parse(JSON.stringify(g.value.topics || []));
    let muted = [...(g.value.muted_terms || [])];
    const c = g.constraints || {};
    const listEl = h('div');
    const errEl = h('div', {class: 'pc-err', role: 'alert'});
    const drawRows = () => {
      listEl.replaceChildren(...topics.map((t, i) => {
        const nameId = 'pc-tn-' + i, wId = 'pc-tw-' + i;
        const nm = h('input', {type: 'text', id: nameId, value: t.name, maxlength: '40', oninput: e => { t.name = e.target.value.trim(); }});
        const w = h('input', {type: 'number', id: wId, value: t.weight, min: '0', max: '1', step: '0.05', oninput: e => { t.weight = e.target.value === '' ? null : Number(e.target.value); }});
        return h('div', {class: 'pc-topic', role: 'group', 'aria-label': 'Topic ' + (t.name || i + 1)},
          h('label', {class: 'pc-field', for: nameId}, h('span', null, 'Name'), nm),
          h('label', {class: 'pc-field', for: wId}, h('span', null, 'Weight'), w),
          h('div', {class: 'pc-field'}, h('span', null, 'Keywords'), chips(t.keywords, {label: 'Keywords for ' + (t.name || 'topic'), max: c.max_keywords || 40, maxLen: c.max_term_len || 60})),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', 'aria-label': 'Remove topic ' + (t.name || i + 1), style: 'margin-top:20px', onclick: () => { topics.splice(i, 1); drawRows(); }}, 'Remove'));
      }));
    };
    drawRows();
    const submit = async () => {
      errEl.textContent = '';
      const value = {topics, muted_terms: muted};
      await reviewAndSave({title: 'Review topic changes', preview: () => post('/params/preview', {id: g.id, value, base_sha: g.base_sha}),
        save: () => post('/params/save', {id: g.id, value, base_sha: g.base_sha}), after: redraw});
    };
    return h('div', null,
      h('div', {class: 'pc-card'}, h('div', {class: 'pc-row pc-between'}, h('h3', {style: 'margin:0'}, topics.length + ' topics'),
        h('span', {class: 'pc-small pc-muted pc-mono'}, g.file)), listEl,
        h('div', {class: 'pc-row', style: 'margin-top:10px'}, h('button', {class: 'pc-btn', type: 'button', disabled: topics.length >= (c.max_topics || 30) || null,
          onclick: () => { topics.push({name: '', weight: 0.5, keywords: []}); drawRows(); listEl.querySelector('.pc-topic:last-child input')?.focus(); }}, 'Add topic'))),
      h('div', {class: 'pc-card pc-gap'}, h('h3', {style: 'margin-top:0'}, 'Muted terms'), chips(muted, {label: 'Muted terms', max: c.max_muted || 50, maxLen: c.max_term_len || 60})),
      errEl,
      h('div', {class: 'pc-row pc-gap'}, h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: submit}, 'Review changes'),
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: redraw}, 'Discard changes')));
  }
  /** Editable chip list bound to an array (mutated in place). */
  function chips(arr, {label, max = 40, maxLen = 60, pattern = null, patternMsg = ''}) {
    const wrap = h('div', {class: 'pc-chips', role: 'group', 'aria-label': label});
    const err = h('div', {class: 'pc-err', role: 'alert'});
    const input = h('input', {type: 'text', 'aria-label': 'Add to ' + label, placeholder: 'Type, then Enter', maxlength: String(maxLen)});
    const draw = () => {
      wrap.replaceChildren(...arr.map((v, i) => h('span', {class: 'pc-chip'}, v, h('button', {type: 'button', 'aria-label': 'Remove ' + v, onclick: () => { arr.splice(i, 1); draw(); input.focus(); }}, '×'))), input);
    };
    const addVal = () => {
      const v = input.value.trim().replace(/,$/, '').trim();
      if (!v) return;
      if (v.length > maxLen) { err.textContent = 'At most ' + maxLen + ' characters.'; return; }
      if (pattern && !pattern.test(v)) { err.textContent = patternMsg; return; }
      if (arr.some(x => x.toLowerCase() === v.toLowerCase())) { err.textContent = '“' + v + '” is already there.'; return; }
      if (arr.length >= max) { err.textContent = 'At most ' + max + '.'; return; }
      arr.push(v); input.value = ''; err.textContent = ''; draw(); input.focus();
    };
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); addVal(); }
      else if (e.key === 'Backspace' && !input.value && arr.length) { arr.pop(); draw(); input.focus(); }
    });
    input.addEventListener('blur', addVal);
    draw();
    return h('div', null, wrap, err);
  }

  /* ---- Briefing: Discover */
  VIEWS.discover = el => {
    el.append(...header('Discover proposals', 'Sources Discover mode found on a topic and scored 0–10. Adding one here is your yes: it is added to your sources, never to the registry. To get proposals, ask the personal-assistant agent in chat: “find good sources on <topic>”. It searches the web, scores what it finds and saves the list here.'));
    const box = h('div'); el.append(box);
    const draw = () => { box.replaceChildren(); load(box, '/briefing/discover', d => discoverBlock(d, draw), 'proposals'); };
    draw();
  };
  function discoverBlock(d, redraw) {
    const props = d.proposals || [], cands = d.candidates || [];
    const catMap = Object.fromEntries((d.categories || []).map(c => [c.id, c.label]));
    const fakeView = {categories: catMap, addable_categories: (d.categories || []).map(c => c.id)};
    const stateBadge = r => r.state === 'added' ? pill('ok', 'Added') : r.state === 'excluded' ? pill('off', 'Excluded') : r.state === 'blocked' ? pill('bad', 'No feed') : r.propose ? pill('aim', 'Proposed') : pill('off', 'Low score');
    const accept = async (p, r, opener) => {
      if (r.target === 'channels') {
        const ok = await dialog({title: 'Add ' + r.name + ' to your YouTube channels?', body: h('p', null, 'The brief starts reading ' + r.url + ' at the next brief. This click is your yes.'), ok: 'Add channel', opener});
        if (!ok) return;
        try { await post('/briefing/discover/accept', {file: p.file, url: r.url}); toast('Added ' + r.name + ' to your channels.'); redraw(); } catch (e) { toast(errMsg(e), true); }
        return;
      }
      const kind = r.fetch === 'page' ? 'web' : ghRepo(r.url) ? 'github_releases' : r.fetch;
      const form = sourceForm(fakeView, {url: r.url, fixedUrl: true, name: r.name, kind, fixedKind: true,
        note: 'From “' + p.topic + '”, scored ' + (r.score == null ? '—' : r.score + '/10') + '. Choose where it belongs; adding it is your yes.'});
      const res = await formDialog('Add this source?', 'Add source', form,
        v => (!v.category && kind !== 'github_releases' ? 'Choose a category.' : null),
        v => post('/briefing/discover/accept', {file: p.file, url: r.url, name: v.name, category: v.category || 'github_releases'}), opener);
      if (res) { toast('Added ' + r.name + '. It is read at the next brief.'); redraw(); }
    };
    return h('div', null,
      props.length ? props.map(p => h('div', {class: 'pc-card', style: 'margin-bottom:16px'},
        h('div', {class: 'pc-row pc-between'}, h('h3', {style: 'margin:0'}, p.topic), h('span', {class: 'pc-small pc-muted'}, (p.scored_on ? 'scored ' + fmtDay(p.scored_on) + ' · ' : '') + p.rows.length + ' found')),
        p.error ? h('div', {class: 'pc-state pc-error', role: 'alert'}, p.file + ': ' + p.error) :
        h('div', {style: 'overflow:auto;margin-top:8px'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Proposals for ' + p.topic),
          h('thead', null, h('tr', null, h('th', null, 'State'), h('th', null, 'Source'), h('th', null, 'Score'), h('th', null, 'Read as'), h('th', null, 'Why'), h('th', null, h('span', {class: 'pc-sr'}, 'Action')))),
          h('tbody', null, p.rows.map(r => h('tr', null, h('td', null, stateBadge(r)),
            h('td', null, h('a', {href: r.url, target: '_blank', rel: 'noopener noreferrer'}, r.name)),
            h('td', {class: 'pc-small'}, r.score == null ? '—' : r.score + '/10'),
            h('td', {class: 'pc-small'}, r.target === 'channels' ? 'YouTube channel' : KIND_LABEL[r.fetch === 'page' ? 'web' : ghRepo(r.url) ? 'github_releases' : r.fetch] || r.fetch),
            h('td', {class: 'pc-small pc-muted'}, r.why || (r.reasons || []).join(' · ') || '—'),
            h('td', null, r.state === 'open' ? h('button', {class: 'pc-btn', type: 'button', onclick: ev => accept(p, r, ev.currentTarget)}, 'Add…') : null)))))))) :
        h('div', {class: 'pc-state'}, h('p', null, h('strong', null, 'No proposals yet.')),
          h('p', {class: 'pc-small'}, 'Ask the personal-assistant agent in chat: “find good sources on <topic>”. It searches the web and its scored list appears here.')),
      h('h3', null, 'Candidates in the registry'),
      h('p', {class: 'pc-small pc-muted', style: 'margin-top:-4px'}, 'Registry sources waiting to be switched on. Switching one on is your yes; it applies at the next brief.'),
      cands.length ? h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Registry candidates'),
        h('thead', null, h('tr', null, h('th', null, 'On'), h('th', null, 'Source'), h('th', null, 'Category'), h('th', null, 'Read as'))),
        h('tbody', null, cands.map(s => h('tr', null, h('td', null, sourceSwitch(s, redraw)),
          h('td', null, s.url ? h('a', {href: s.url, target: '_blank', rel: 'noopener noreferrer'}, s.name) : s.name, s.locked ? h('div', {class: 'pc-small pc-muted'}, s.reason) : null),
          h('td', {class: 'pc-small'}, catMap[s.category] || s.category), h('td', {class: 'pc-mono'}, s.fetch || '—'))))))
        : h('div', {class: 'pc-state'}, h('p', null, 'No registry candidates.')));
  }

  /* ---- Briefing: Source health */
  VIEWS.health = el => {
    el.append(...header('Source health', 'Sources that are failing or unavailable, and the warnings the last brief wrote.'));
    load(el, '/briefing/health', d => h('div', null,
      h('h3', null, 'Warnings from the last brief'),
      (d.warnings || []).length ? h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Warnings'),
        h('thead', null, h('tr', null, h('th', null, 'Warning'), h('th', null, 'From'))),
        h('tbody', null, d.warnings.map(w => h('tr', null, h('td', {class: 'pc-mono'}, w.text), h('td', {class: 'pc-small'}, w.file))))))
        : h('div', {class: 'pc-state'}, d.last_brief ? 'The last brief wrote no warnings.' : 'No brief on file yet.'),
      h('h3', null, 'Failing sources'),
      (d.failing || []).length ? h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Failing sources'),
        h('thead', null, h('tr', null, h('th', null, 'Status'), h('th', null, 'Source'), h('th', null, 'Failures in a row'), h('th', null, 'Last error'))),
        h('tbody', null, d.failing.map(f => h('tr', null, h('td', null, pill('failing')), h('td', null, f.id), h('td', null, String(f.failures)), h('td', {class: 'pc-small pc-mono'}, f.last_error || '—'))))))
        : h('div', {class: 'pc-state'}, d.health_file ? 'No source is failing.' : 'No health record yet (it is written by the next brief).'),
      h('h3', null, 'Unavailable in the registry'),
      (d.unavailable || []).length ? h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Unavailable sources'),
        h('thead', null, h('tr', null, h('th', null, 'Status'), h('th', null, 'Source'), h('th', null, 'Category'), h('th', null, 'Reason'))),
        h('tbody', null, d.unavailable.map(s => h('tr', null, h('td', null, pill('unavailable')), h('td', null, h('strong', null, s.name)), h('td', {class: 'pc-small'}, s.category), h('td', {class: 'pc-small'}, s.why || '—'))))))
        : h('div', {class: 'pc-state'}, 'Nothing is marked unavailable.')), 'source health');
  };

  /* ---- Skills browser + editor */
  VIEWS.skills = el => {
    el.append(...header('Skills', 'Read every skill in this app. You can edit your own skills’ text and config (.md, .yaml, .json). Vendor and public skills, and all code, are read-only — the reason is shown on each file.'));
    load(el, '/skills', d => skillsBrowser(d), 'the skill list');
  };
  function skillsBrowser(d) {
    const skills = d.skills || [];
    if (!skills.length) return h('div', {class: 'pc-state'}, 'No skills found.');
    const tree = h('div', {class: 'pc-tree', role: 'navigation', 'aria-label': 'Skill files'});
    const pane = h('div', {style: 'min-width:0'});
    const groups = [['own', 'Your skills'], ['vendor', 'Vendor skills · read-only'], ['public', 'Public skills · read-only'], ['shared', 'Shared setup skills · read-only']];
    let sel = state.skillSel;
    if (!sel || !skills.some(s => s.key === sel.skill)) sel = {skill: skills[0].key, path: skills[0].root + '/SKILL.md'};
    const open = {[sel.skill]: true};
    const drawTree = () => {
      tree.replaceChildren();
      for (const [kind, title] of groups) {
        const ss = skills.filter(s => s.kind === kind);
        if (!ss.length) continue;
        tree.append(h('div', {class: 'pc-dir'}, title));
        for (const s of ss) {
          const expanded = !!open[s.key];
          tree.append(h('button', {type: 'button', 'aria-expanded': String(expanded), onclick: () => { open[s.key] = !expanded; drawTree(); }},
            h('span', null, (expanded ? '▾ ' : '▸ ') + s.name), h('span', {class: 'pc-small pc-muted'}, String(s.files.length))));
          if (expanded) for (const f of s.files) {
            const cur = sel.path === f.path;
            tree.append(h('button', {type: 'button', style: 'padding-left:24px', 'aria-current': cur ? 'true' : null, title: f.path,
              onclick: () => guarded(() => { sel = {skill: s.key, path: f.path}; state.skillSel = sel; drawTree(); drawFile(); })},
              h('span', {class: 'pc-mono', style: 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap'}, f.path.slice(s.root.length + 1)),
              h('span', {class: 'pc-small pc-muted', 'aria-label': f.editable ? 'editable' : 'read-only'}, f.editable ? '✎' : '🔒')));
          }
        }
      }
    };
    const drawFile = () => { pane.replaceChildren(); load(pane, '/skills/file?path=' + encodeURIComponent(sel.path), f => fileView(f, drawFile), sel.path); };
    drawTree(); drawFile();
    return h('div', {class: 'pc-split'}, tree, pane);
  }
  function fileView(f, reload) {
    const meta = h('div', {class: 'pc-meta'}, h('span', null, fmtBytes(f.size)), f.cap ? h('span', null, 'cap ' + fmtBytes(f.cap)) : null,
      h('span', {class: 'pc-mono'}, 'sha ' + (f.sha || '').slice(0, 12)), f.modified ? h('span', null, 'edited ' + fmtDate(f.modified)) : null);
    const lock = f.editable ? null : h('span', {class: 'pc-lock'}, '🔒 Read-only: ' + f.reason);
    const body = h('div');
    const showRead = () => {
      body.replaceChildren(f.kind === 'binary' ? h('div', {class: 'pc-state'}, 'Binary or very large file: not shown.')
        : f.kind === 'markdown' ? (() => { const md = h('div', {class: 'pc-md'}); md.append(renderMarkdown(f.content)); return md; })()
          : h('pre', {class: 'pc-pre', tabindex: '0'}, f.content));
    };
    const showEdit = () => {
      const ta = h('textarea', {'aria-label': 'Edit ' + f.path, spellcheck: f.kind === 'markdown' ? 'true' : 'false'});
      ta.value = f.content;
      const count = h('span', {class: 'pc-small pc-muted'});
      const upd = () => { const n = new TextEncoder().encode(ta.value).length; count.textContent = fmtBytes(n) + (f.cap ? ' of ' + fmtBytes(f.cap) : ''); count.style.color = f.cap && n > f.cap ? 'var(--pc-bad)' : ''; state.dirty = ta.value !== f.content ? f.path : null; };
      ta.addEventListener('input', upd); upd();
      ta.addEventListener('keydown', e => { if (e.key === 'Tab' && !e.shiftKey && !e.ctrlKey && !e.metaKey && f.kind !== 'markdown') { e.preventDefault(); const s = ta.selectionStart; ta.setRangeText('  ', s, ta.selectionEnd, 'end'); upd(); } });
      body.replaceChildren(ta, h('div', {class: 'pc-row pc-between pc-gap'}, count, h('div', {class: 'pc-row'},
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => guarded(() => { showRead(); editBtn.hidden = false; editBtn.focus(); })}, 'Cancel'),
        h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: () => reviewAndSave({title: 'Review changes to ' + f.path,
          preview: () => post('/skills/file/preview', {path: f.path, base_sha: f.sha, content: ta.value}),
          save: () => post('/skills/file/save', {path: f.path, base_sha: f.sha, content: ta.value}), after: () => { state.dirty = null; reload(); }})}, 'Review changes'))));
      ta.focus();
    };
    const editBtn = f.editable && f.kind !== 'binary' ? h('button', {class: 'pc-btn', type: 'button', onclick: () => { editBtn.hidden = true; showEdit(); }}, 'Edit') : null;
    showRead();
    return h('div', null, h('div', {class: 'pc-file-head'}, h('div', null, h('h3', {style: 'margin:0', class: 'pc-mono'}, f.path), meta), h('div', {class: 'pc-row'}, lock, editBtn)), body);
  }

  /* ---- Parameters */
  VIEWS.params = el => {
    el.append(...header('Parameters', 'Friendly forms for the settings that matter. Each form writes the same file the skill reads, with the same checks, and shows you the change before it saves.'));
    load(el, '/params', d => paramsView(d, () => go('params')), 'parameters');
  };
  function paramsView(d, redraw) {
    const out = h('div');
    for (const g of d.groups || []) {
      if (g.id === 'briefing.topics') {
        out.append(h('div', {class: 'pc-card pc-gap'}, h('div', {class: 'pc-row pc-between'}, h('h3', {style: 'margin:0'}, 'Briefing topics and muted terms'),
          h('button', {class: 'pc-btn', type: 'button', onclick: () => go('topics', true)}, 'Edit in Briefing › Topics')),
          h('p', {class: 'pc-small pc-muted'}, g.error ? g.error : (g.value.topics || []).length + ' topics · ' + (g.value.muted_terms || []).length + ' muted terms')));
        continue;
      }
      out.append(paramGroup(g, redraw));
    }
    if (d.safety) out.append(safetyBlock(d.safety));
    return out;
  }
  function paramGroup(g, redraw) {
    const card = h('section', {class: 'pc-card pc-gap', 'aria-labelledby': 'pc-g-' + g.id.replace(/\W/g, '-')});
    card.append(h('div', {class: 'pc-row pc-between'}, h('h3', {style: 'margin:0', id: 'pc-g-' + g.id.replace(/\W/g, '-')}, g.title), h('span', {class: 'pc-small pc-muted pc-mono'}, g.file || '')));
    if (g.help) card.append(h('p', {class: 'pc-small pc-muted'}, g.help));
    if (g.error) { card.append(h('div', {class: 'pc-state pc-error', role: 'alert'}, g.error)); return card; }
    if (g.kind === 'link') { card.append(h('button', {class: 'pc-btn', type: 'button', onclick: () => go(g.target, true)}, g.action || 'Open')); return card; }
    const value = JSON.parse(JSON.stringify(g.value ?? null));
    const fieldsEl = h('div', {class: 'pc-grid', style: 'margin-top:10px'});
    let markdownTa = null;
    if (g.kind === 'markdown') {
      if (!g.exists) {
        card.append(h('div', {class: 'pc-state'}, h('p', null, 'Not created yet.'), h('p', {class: 'pc-small'}, 'The skill creates it from its template on first use. You can create it now from ', h('span', {class: 'pc-mono'}, g.template || 'the template'), '.'),
          g.template ? h('button', {class: 'pc-btn', type: 'button', onclick: () => reviewAndSave({title: 'Create ' + g.file, preview: () => post('/params/preview', {id: g.id, value: {from_template: true}, base_sha: null}),
            save: () => post('/params/save', {id: g.id, value: {from_template: true}, base_sha: null}), after: redraw})}, 'Create from template') : null));
        return card;
      }
      markdownTa = h('textarea', {'aria-label': g.title, style: 'min-height:320px'}); markdownTa.value = value.text || '';
      card.append(markdownTa);
    } else {
      for (const f of g.fields || []) fieldsEl.append(paramField(f, value));
      card.append(fieldsEl);
    }
    if (!g.readonly) card.append(h('div', {class: 'pc-row pc-gap'},
      h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: () => {
        const v = markdownTa ? {text: markdownTa.value} : value;
        reviewAndSave({title: 'Review: ' + g.title, preview: () => post('/params/preview', {id: g.id, value: v, base_sha: g.base_sha}),
          save: () => post('/params/save', {id: g.id, value: v, base_sha: g.base_sha}), after: redraw});
      }}, 'Review changes'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: redraw}, 'Discard changes')));
    return card;
  }
  function paramField(f, value) {
    const id = 'pc-f-' + f.key.replace(/\W/g, '-');
    const err = h('div', {class: 'pc-err', role: 'alert', id: id + '-err'});
    const help = f.help ? h('div', {class: 'pc-hint', id: id + '-hint'}, f.help) : null;
    const describedBy = [f.help ? id + '-hint' : null, id + '-err'].filter(Boolean).join(' ');
    let control;
    if (f.readonly) {
      control = h('div', {class: 'pc-v', id}, String(f.display ?? value[f.key]));
      return h('div', {class: 'pc-field'}, h('span', null, f.label), control, h('span', {class: 'pc-lock'}, '🔒 ' + f.reason), help);
    }
    if (f.type === 'bool') {
      control = h('button', {class: 'pc-switch', role: 'switch', type: 'button', id, 'aria-checked': String(!!value[f.key]), 'aria-describedby': describedBy,
        onclick: e => { value[f.key] = !value[f.key]; e.currentTarget.setAttribute('aria-checked', String(value[f.key])); }});
      return h('div', {class: 'pc-field'}, h('span', {id: id + '-l'}, f.label), (control.setAttribute('aria-labelledby', id + '-l'), control), help, err);
    }
    if (f.type === 'list') {
      if (!Array.isArray(value[f.key])) value[f.key] = [];
      const re = f.pattern ? new RegExp(f.pattern) : null;
      return h('div', {class: 'pc-field'}, h('span', null, f.label), chips(value[f.key], {label: f.label, max: f.max_items || 20, maxLen: f.max_len || 60, pattern: re, patternMsg: f.pattern_msg || 'Not a valid value.'}), help);
    }
    control = h('input', {type: 'number', id, value: value[f.key], min: f.min, max: f.max, step: f.type === 'int' ? '1' : (f.step || '0.01'), 'aria-describedby': describedBy,
      oninput: e => {
        const raw = e.target.value; const n = Number(raw);
        const bad = raw === '' || !isFinite(n) || (f.type === 'int' && !Number.isInteger(n)) || (f.min != null && n < f.min) || (f.max != null && n > f.max);
        err.textContent = bad ? 'Enter ' + (f.type === 'int' ? 'a whole number' : 'a number') + ' from ' + f.min + ' to ' + f.max + '.' : '';
        e.target.setAttribute('aria-invalid', bad ? 'true' : 'false');
        value[f.key] = raw === '' || !isFinite(n) ? raw : n;
      }});
    return h('label', {class: 'pc-field', for: id}, h('span', null, f.label), control, help, err);
  }
  function safetyBlock(s) {
    const sw = s.switch || {};
    return h('section', {class: 'pc-card pc-gap', 'aria-labelledby': 'pc-safety-h'},
      h('div', {class: 'pc-row pc-between'}, h('h3', {style: 'margin:0', id: 'pc-safety-h'}, 'Posting safety'), h('span', {class: 'pc-lock'}, '🔒 Read-only: changed only in the terminal or in a reviewed change')),
      h('p', {class: 'pc-small pc-muted'}, 'Turning the switch ON happens only in a terminal (', h('span', {class: 'pc-mono'}, 'autopost.py on'), '). No form here can switch it or loosen a limit. ', h('span', {class: 'pc-mono'}, 'autopost.py status'), ' is the authority.'),
      h('div', {class: 'pc-ro', style: 'margin-top:8px'},
        h('div', null, h('div', {class: 'pc-k'}, 'Switch'), h('div', {class: 'pc-v'}, pill(sw.on ? 'on' : 'off', sw.on ? 'ON' : 'OFF'))),
        h('div', null, h('div', {class: 'pc-k'}, 'Expires'), h('div', {class: 'pc-v'}, sw.on ? fmtDate(sw.expires_at) : '—')),
        h('div', null, h('div', {class: 'pc-k'}, 'Actions on'), h('div', {class: 'pc-v pc-small'}, sw.on && sw.actions ? sw.actions.join(', ') : '—')),
        h('div', {class: 'pc-small pc-muted', style: 'max-width:46ch'}, sw.note || '')),
      h('h4', {style: 'margin-top:14px'}, 'Limits'),
      h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Posting limits'),
        h('tbody', null, (s.caps || []).map(c => h('tr', null, h('td', null, c.label), h('td', {class: 'pc-mono'}, c.value)))))),
      h('h4', {style: 'margin-top:14px'}, 'Actions that may ever be switched on'),
      h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Eligible actions'),
        h('tbody', null, Object.entries(s.eligible || {}).map(([k, v]) => h('tr', null, h('td', {class: 'pc-mono'}, k), h('td', {class: 'pc-small'}, v)))))));
  }

  /* ---- LinkedIn */
  VIEWS.linkedin = el => {
    el.append(...header('LinkedIn', 'Drafts from the LinkedIn desk, the posting switch, and what was posted. Nothing is posted from here: ask in chat, check the draft there, and give your yes there.'));
    load(el, '/linkedin', d => {
      const sw = d.switch || {};
      return h('div', null,
        h('div', {class: 'pc-ro', role: 'group', 'aria-label': 'Posting switch (read-only)'},
          h('div', null, h('div', {class: 'pc-k'}, 'Posting switch'), h('div', {class: 'pc-v'}, pill(sw.on ? 'on' : 'off', sw.on ? 'ON' : 'OFF'))),
          h('div', null, h('div', {class: 'pc-k'}, 'Expires'), h('div', {class: 'pc-v'}, sw.on ? fmtDate(sw.expires_at) : '—')),
          h('div', null, h('div', {class: 'pc-k'}, 'Posts in the last 24 h'), h('div', {class: 'pc-v'}, String(d.posted_24h ?? 0) + ' / ' + (d.post_cap ?? 1))),
          h('div', {class: 'pc-small pc-muted', style: 'max-width:50ch'}, 'Read-only. Turning it ON happens only in the terminal with ', h('span', {class: 'pc-mono'}, 'autopost.py on'), ' (at most 24 h).')),
        h('h3', null, 'Drafts (' + (d.drafts || []).length + ')'),
        (d.drafts || []).length ? d.drafts.map(x => h('div', {class: 'pc-card', style: 'margin-bottom:10px'},
          h('div', {class: 'pc-row pc-between'}, h('div', {class: 'pc-row'}, h('strong', {class: 'pc-mono'}, x.name), h('span', {class: 'pc-mono pc-small pc-muted'}, 'sha ' + x.sha.slice(0, 12))),
            h('span', {class: 'pc-small pc-muted'}, fmtBytes(x.size) + ' · ' + fmtDate(x.modified))),
          h('div', {class: 'pc-preview', tabindex: '0', role: 'region', 'aria-label': 'Draft ' + x.name}, x.text)))
          : h('div', {class: 'pc-state'}, h('p', null, 'No drafts.'), h('p', {class: 'pc-small'}, d.drafts_dir ? 'Drafts are read from ' + d.drafts_dir + '.' : 'The LinkedIn desk has not been set up yet.')),
        h('h3', null, 'Post audit log'),
        (d.audit || []).length ? h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Post audit log'),
          h('thead', null, h('tr', null, h('th', null, 'When'), h('th', null, 'Event'), h('th', null, 'Action'), h('th', null, 'Detail'))),
          h('tbody', null, d.audit.map(a => h('tr', null, h('td', {class: 'pc-small'}, fmtDate(a.time)), h('td', null, h('strong', null, a.event)), h('td', {class: 'pc-mono'}, a.action || '—'), h('td', {class: 'pc-small'}, a.detail || '—'))))))
          : h('div', {class: 'pc-state'}, 'No posting events recorded.'));
    }, 'the LinkedIn desk');
  };

  /* ---- Mail & Browser (status only) */
  VIEWS.status = el => {
    el.append(...header('Mail & Browser', 'Status only, from data already on disk. Nothing here connects to Google or opens a browser.'));
    load(el, '/status', d => h('div', {class: 'pc-grid'}, (d.items || []).map(it => h('div', {class: 'pc-card'},
      h('h4', null, it.title, pill(it.status, it.status_label)), h('p', {class: 'pc-small'}, it.text),
      (it.facts || []).map(f => h('div', {class: 'pc-row pc-between pc-small', style: 'padding:2px 0'}, h('span', {class: 'pc-muted'}, f[0]), h('span', {class: 'pc-mono'}, f[1]))),
      it.how ? h('p', {class: 'pc-hint'}, it.how) : null))), 'status');
  };

  /* ---- Your edits (journal) */
  VIEWS.edits = el => {
    el.append(...header('Your edits', 'Every save keeps a backup and a record, so your edits survive app updates. When an app update or a change made outside this page replaces one of your edits, it is listed here to re-apply or discard.'));
    load(el, '/edits', d => editsView(d, () => go('edits')), 'your edits');
  };
  function editsView(d, redraw) {
    const pending = d.pending || [], files = d.files || [];
    state.badges.edits = pending.length ? {n: pending.length, label: pending.length + ' saved edits to review'} : null; renderNav();
    const act = async (path, body, msg, confirm, ev) => {
      if (confirm && !(await dialog({...confirm, opener: ev && ev.currentTarget}))) return;
      try { await post(path, body); toast(msg); redraw(); } catch (e) { toast(errMsg(e), true); }
    };
    return h('div', null,
      h('h3', null, 'Edits to review (' + pending.length + ')'),
      pending.length ? pending.map(p => h('div', {class: 'pc-card', style: 'margin-bottom:10px'},
        h('div', {class: 'pc-row pc-between'}, h('strong', {class: 'pc-mono'}, p.path), h('span', {class: 'pc-small pc-muted'}, 'saved ' + fmtDate(p.time) + ' on v' + p.app_version +
          (p.reason === 'outside' ? ' · changed outside this page since' : ' · replaced by an app update'))),
        p.reason === 'outside' ? h('p', {class: 'pc-small', style: 'color:var(--pc-warn)'}, 'The file was changed outside this page after your save. Re-applying replaces that change with your version; read the diff first.')
          : p.base_changed ? h('p', {class: 'pc-small', style: 'color:var(--pc-warn)'}, 'The update also changed this file. Re-applying replaces the new shipped text with yours; read the diff first.') : null,
        diffView(p.diff),
        h('div', {class: 'pc-row pc-gap'},
          h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: ev => act('/edits/reapply', {id: p.id}, 'Re-applied your edit to ' + p.path + '.', p.reason === 'outside' ? {title: 'Re-apply your version?', body: h('p', null, p.path + ' was changed outside this page after your save. Your version replaces that change.'), ok: 'Re-apply'}
            : p.base_changed ? {title: 'Re-apply over the updated file?', body: h('p', null, 'The update changed ' + p.path + ' too. Your version replaces it.'), ok: 'Re-apply'} : null, ev)}, 'Re-apply'),
          h('button', {class: 'pc-btn', type: 'button', onclick: ev => act('/edits/discard', {id: p.id}, 'Discarded. The backup is kept.', {title: 'Discard this edit?', body: h('p', null, 'The file keeps its current text. Your version stays in the backups.'), ok: 'Discard', danger: true}, ev)}, 'Discard'))))
        : h('div', {class: 'pc-state'}, 'Nothing to review: every edit you made is still in place.'),
      h('h3', null, 'Edited files (' + files.length + ')'),
      files.length ? h('div', {class: 'pc-tablecard'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Edited files'),
        h('thead', null, h('tr', null, h('th', null, 'File'), h('th', null, 'Saves'), h('th', null, 'Last saved'), h('th', null, 'Status'), h('th', null, h('span', {class: 'pc-sr'}, 'Actions')))),
        h('tbody', null, files.map(f => h('tr', null, h('td', {class: 'pc-mono'}, f.path), h('td', null, String(f.saves)), h('td', {class: 'pc-small'}, fmtDate(f.last_time)),
          h('td', null, pill(f.status === 'current' ? 'ok' : f.status === 'pending' ? 'warn' : 'off', f.status_label)),
          h('td', null, h('div', {class: 'pc-row'},
            h('button', {class: 'pc-btn', type: 'button', disabled: !f.can_undo || null, onclick: ev => act('/edits/undo', {path: f.path}, 'Undone: ' + f.path + ' is back to the version before your last save.', {title: 'Undo the last save of ' + f.path + '?', body: h('p', null, 'The file goes back to the text it had before that save. The undo is recorded in the history; Undo again goes one more save back.'), ok: 'Undo'}, ev)}, 'Undo last'),
            h('button', {class: 'pc-btn pc-ghost', type: 'button', disabled: !f.can_revert || null, onclick: ev => act('/edits/revert', {path: f.path}, f.path + ' is back to the shipped version.', {title: 'Revert ' + f.path + ' to the shipped version?', body: h('p', null, 'All your edits to this file are undone. Every version stays in the backups.'), ok: 'Revert', danger: true}, ev)}, 'Revert to shipped'))))))))
        : h('div', {class: 'pc-state'}, 'No edits yet. Saves from Skills and Parameters appear here.'),
      (d.history || []).length ? h('details', {class: 'pc-cat pc-gap'}, h('summary', null, h('span', {class: 'pc-cat-title'}, 'History'), h('span', {class: 'pc-small pc-muted'}, d.history.length + ' records')),
        h('div', {class: 'pc-cat-body'}, h('table', null, h('caption', {class: 'pc-sr'}, 'Edit history'),
          h('thead', null, h('tr', null, h('th', null, 'When'), h('th', null, 'What'), h('th', null, 'File'), h('th', null, 'Change'))),
          h('tbody', null, d.history.map(r => h('tr', null, h('td', {class: 'pc-small'}, fmtDate(r.time)), h('td', null, r.op), h('td', {class: 'pc-mono'}, r.path),
            h('td', {class: 'pc-mono pc-small'}, (r.base_sha || 'new').slice(0, 8) + ' → ' + (r.new_sha || '').slice(0, 8)))))))) : null,
      h('p', {class: 'pc-small pc-muted pc-gap'}, 'Backups and records live in ', h('span', {class: 'pc-mono'}, d.dir || 'data/edits/'), ', which an app update keeps.'));
  }

  VIEWS.portfolio = el => {
    el.append(...header('Projects & Goals', 'Deterministic WIP cap, weekly time allocation, step breakdowns, and long-horizon goals synced with Life OS and Learning Hub.'));
    let filter = 'all';
    const redraw = () => { el.querySelectorAll(':scope > *:not(.pc-head)').forEach(n => n.remove()); draw(); };
    const fmtMin = m => { const n = Number(m) || 0; return n >= 60 ? (n / 60).toFixed(n % 60 === 0 ? 0 : 1) + 'h' : n + 'm'; };

    const openSwapDialog = async (activateProj, activeList) => {
      let chosen = activeList[0] ? activeList[0].id : '';
      const body = h('div', null,
        h('p', null, 'WIP cap is ' + activeList.length + '/2 active projects. Choose which active project to pause before activating ', h('strong', null, activateProj.name), ':'),
        h('div', {class: 'pc-pf-swap-list'}, activeList.map((ap, i) =>
          h('label', {class: 'pc-row'},
            h('input', {type: 'radio', name: 'pc-swap', value: ap.id, checked: i === 0, onchange: () => { chosen = ap.id; }}),
            h('span', null, ap.name)))));
      const ok = await dialog({title: 'Swap active project', body, ok: 'Swap & Activate'});
      if (!ok || !chosen) return;
      try {
        await post('/portfolio/project/swap', {activate_id: activateProj.id, pause_id: chosen, pause_to: 'queued'});
        toast('Activated ' + activateProj.name + '.');
        redraw();
      } catch (e) { toast(errMsg(e), true); }
    };

    const openNewProjectDialog = async () => {
      const fName = h('input', {type: 'text', placeholder: 'e.g. ESP32 Voice Bridge', required: true});
      const fCat = h('select', null, ['engineering', 'research', 'kirocrew', 'hardware', 'automation', 'career'].map(c => h('option', {value: c}, c)));
      const fPrio = h('select', null, ['high', 'medium', 'low', 'critical'].map(p => h('option', {value: p}, p)));
      const fBudget = h('input', {type: 'number', value: '60', min: '0', step: '15'});
      const fEur = h('input', {type: 'number', value: '0', min: '0', step: '5'});
      const fRepo = h('input', {type: 'text', placeholder: '~/Desktop/Coding-Repositories/...'});
      const fNotes = h('textarea', {rows: '2', placeholder: 'Scope, links, or goal alignment...'});
      const body = h('div', {class: 'pc-pf-form'},
        h('label', null, 'Name', fName),
        h('div', {class: 'pc-pf-form-row'}, h('label', null, 'Category', fCat), h('label', null, 'Priority', fPrio), h('label', null, 'Weekly min', fBudget)),
        h('label', null, 'Money budget (€)', fEur),
        h('label', null, 'Repo path (optional)', fRepo),
        h('label', null, 'Notes', fNotes));
      const ok = await dialog({title: 'New project', body, ok: 'Create project'});
      if (!ok || !fName.value.trim()) return;
      try {
        await post('/portfolio/project/add', {
          name: fName.value.trim(), category: fCat.value, priority: fPrio.value,
          weekly_budget_min: Number(fBudget.value) || 0, budget_eur: Number(fEur.value) || 0,
          repo_path: fRepo.value.trim(), notes: fNotes.value.trim(),
        });
        toast('Project added.');
        redraw();
      } catch (e) { toast(errMsg(e), true); }
    };

    const openNewGoalDialog = async () => {
      const fName = h('input', {type: 'text', placeholder: 'e.g. Kubernetes CKA Exam'});
      const fCat = h('select', null, ['certification', 'career', 'education', 'skill', 'health'].map(c => h('option', {value: c}, c)));
      const fPrio = h('select', null, ['high', 'critical', 'medium', 'low'].map(p => h('option', {value: p}, p)));
      const fBudget = h('input', {type: 'number', value: '90', min: '0', step: '15'});
      const fEur = h('input', {type: 'number', value: '0', min: '0', step: '10'});
      const fNext = h('input', {type: 'text', placeholder: 'Next concrete action...'});
      const body = h('div', {class: 'pc-pf-form'},
        h('label', null, 'Goal name', fName),
        h('div', {class: 'pc-pf-form-row'}, h('label', null, 'Category', fCat), h('label', null, 'Priority', fPrio), h('label', null, 'Weekly min', fBudget)),
        h('label', null, 'Money budget (€)', fEur),
        h('label', null, 'Next action', fNext));
      const ok = await dialog({title: 'New goal', body, ok: 'Create goal'});
      if (!ok || !fName.value.trim()) return;
      try {
        await post('/portfolio/goal/add', {
          name: fName.value.trim(), category: fCat.value, priority: fPrio.value,
          weekly_budget_min: Number(fBudget.value) || 0, budget_eur: Number(fEur.value) || 0,
          next_action: fNext.value.trim(),
        });
        toast('Goal added.');
        redraw();
      } catch (e) { toast(errMsg(e), true); }
    };

    const logCostDialog = async (id, name, kind) => {
      const aIn = h('input', {type: 'number', min: '0.01', step: '1', placeholder: '25'});
      const nIn = h('input', {type: 'text', placeholder: 'e.g. Exam fee, ESP32 board, API credits'});
      const ok = await dialog({title: 'Log expense on ' + name, body: h('div', {class: 'pc-pf-form'}, h('label', null, 'Amount (€)', aIn), h('label', null, 'Note', nIn)), ok: 'Log €'});
      if (!ok || !(Number(aIn.value) > 0)) return;
      try {
        await post('/portfolio/log-cost', {id, amount_eur: Number(aIn.value), kind, note: nIn.value.trim()});
        toast('Logged €' + Number(aIn.value).toFixed(2) + '.');
        redraw();
      } catch (e) { toast(errMsg(e), true); }
    };

    const logTime = async (id, mins, kind, stepId) => {
      try {
        await post('/portfolio/log-time', {id, minutes: mins, kind, step_id: stepId || ''});
        toast('Logged +' + mins + 'm.');
        redraw();
      } catch (e) { toast(errMsg(e), true); }
    };

    function draw() {
      load(el, '/portfolio', d => {
        const s = d.summary || {};
        const gr = s.guardrail || {};
        const dimSide = !!gr.dim_side_projects;
        const wrap = h('div', {class: 'pc-pf-wrap'});

        // 1. University / Life OS Guardrail Banner
        if (gr.message) {
          wrap.append(h('div', {class: 'pc-banner ' + (dimSide ? 'pc-pf-warn-banner' : ''), role: 'note'},
            h('strong', null, dimSide ? 'Priority Guardrail: ' : 'Pace Check: '), gr.message));
        }

        // 2. Summary KPIs + Up Next Hero
        const up = s.up_next;
        const hero = h('section', {class: 'pc-card pc-pf-hero'},
          h('div', {class: 'pc-row pc-between'},
            h('div', null,
              h('div', {class: 'pc-kicker'}, 'Up Next (Deterministic)'),
              up ? h('h3', {class: 'pc-pf-hero-title'}, up.step_title) : h('h3', {class: 'pc-pf-hero-title'}, 'No unblocked step on active projects'),
              up ? h('p', {class: 'pc-small pc-muted'}, up.project_name + (up.repo_path ? ' · ' + up.repo_path : '')) : null),
            up ? h('div', {class: 'pc-row'},
              [15, 30, 60].map(m => h('button', {class: 'pc-btn pc-pf-pill-btn' + (dimSide ? ' pc-pf-dim' : ''), type: 'button', onclick: () => logTime(up.project_id, m, 'project', up.step_id)}, '+' + m + 'm')),
              h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: async () => {
                try {
                  await post('/portfolio/step/status', {project_id: up.project_id, step_id: up.step_id, status: 'done'});
                  toast('Completed "' + up.step_title + '".');
                  redraw();
                } catch (e) { toast(errMsg(e), true); }
              }}, 'Mark done')) : null));
        wrap.append(hero);

        const statsRow = h('div', {class: 'pc-pf-stats'},
          h('div', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'WIP Cap'),
            h('div', {class: 'pc-pf-stat-val'}, s.wip_active + ' / ' + s.wip_cap + ' active'),
            h('div', {class: 'pc-small pc-muted'}, (s.project_count || 0) + ' total projects')),
          h('div', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Projects Week (' + (d.week_start || '') + ')'),
            h('div', {class: 'pc-pf-stat-val'}, fmtMin(s.project_logged_week_min) + ' / ' + fmtMin(s.project_active_budget_min)),
            h('div', {class: 'pc-small pc-muted'}, 'Active weekly budget')),
          h('div', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Goals Week & Money'),
            h('div', {class: 'pc-pf-stat-val'}, fmtMin(s.goal_logged_week_min) + ' / ' + fmtMin(s.goal_budget_week_min)),
            h('div', {class: 'pc-small pc-muted'}, (s.goal_count || 0) + ' goals · €' + (s.total_spent_eur || 0) + ' / €' + (s.total_budget_eur || 0) + ' budget')));
        wrap.append(statsRow);

        // 3. Goals Section
        wrap.append(h('div', {class: 'pc-row pc-between pc-gap'},
          h('h3', {style: 'margin:0'}, 'Goals (' + (d.goals || []).length + ')'),
          h('button', {class: 'pc-btn', type: 'button', onclick: openNewGoalDialog}, '+ New goal')));

        const goalGrid = h('div', {class: 'pc-pf-grid'});
        for (const g of d.goals || []) {
          const pct = Math.max(0, Math.min(100, Number(g.progress_pct) || 0));
          const syncBadge = g.sync_error ? pill('warn', 'sync fallback') : pill(g.source_of_truth === 'local' ? 'info' : 'ok', g.source_of_truth);
          goalGrid.append(h('article', {class: 'pc-card pc-pf-card'},
            h('div', {class: 'pc-row pc-between'},
              h('strong', null, g.name),
              h('div', {class: 'pc-row'}, pill(g.priority === 'critical' ? 'bad' : g.priority === 'high' ? 'warn' : 'off', g.priority), syncBadge)),
            g.next_action ? h('p', {class: 'pc-small'}, g.next_action) : null,
            g.ects_completed != null ? h('p', {class: 'pc-small pc-mono'}, 'Degree ECTS: ' + g.ects_completed + ' / ' + g.ects_total) : null,
            h('div', {class: 'pc-pf-bar-wrap'}, h('div', {class: 'pc-pf-bar', style: 'width:' + pct + '%'})),
            h('div', {class: 'pc-row pc-between pc-small pc-muted'},
              h('span', null, pct + '% · Week ' + fmtMin(g.week_logged_min) + '/' + fmtMin(g.weekly_budget_min) + (g.budget_eur || g.spent_eur ? ' · €' + g.spent_eur + '/€' + g.budget_eur : '')),
              h('div', {class: 'pc-row'},
                [15, 30].map(m => h('button', {class: 'pc-btn pc-pf-pill-btn', type: 'button', onclick: () => logTime(g.id, m, 'goal')}, '+' + m + 'm')),
                h('button', {class: 'pc-btn pc-pf-pill-btn', type: 'button', onclick: () => logCostDialog(g.id, g.name, 'goal')}, '+€'),
                h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
                  const pIn = h('input', {type: 'number', min: '0', max: '100', value: String(pct)});
                  const eIn = h('input', {type: 'number', min: '0', step: '5', value: String(g.budget_eur || 0)});
                  const nIn = h('input', {type: 'text', value: g.next_action || ''});
                  const ok = await dialog({title: 'Update ' + g.name, body: h('div', {class: 'pc-pf-form'}, h('label', null, 'Progress %', pIn), h('label', null, 'Money budget (€)', eIn), h('label', null, 'Next action', nIn)), ok: 'Save'});
                  if (!ok) return;
                  try {
                    await post('/portfolio/goal/update', {id: g.id, progress_pct: Number(pIn.value), budget_eur: Number(eIn.value) || 0, next_action: nIn.value.trim()});
                    toast('Goal updated.'); redraw();
                  } catch (e) { toast(errMsg(e), true); }
                }}, 'Edit')))));
        }
        wrap.append(goalGrid);

        // 4. Projects Section
        const filters = ['all', 'active', 'queued', 'waiting', 'low-prio', 'done'];
        wrap.append(h('div', {class: 'pc-row pc-between pc-gap'},
          h('h3', {style: 'margin:0'}, 'Projects (' + (d.projects || []).length + ')'),
          h('div', {class: 'pc-row'},
            filters.map(f => h('button', {class: 'pc-btn' + (filter === f ? ' pc-primary' : ''), type: 'button', onclick: () => { filter = f; redraw(); }}, f)),
            h('button', {class: 'pc-btn', type: 'button', onclick: openNewProjectDialog}, '+ New project'))));

        const projList = (d.projects || []).filter(p => filter === 'all' || p.status === filter);
        const projGrid = h('div', {class: 'pc-pf-proj-list'});
        for (const p of projList) {
          const isActive = p.status === 'active';
          const statusSel = h('select', {
            'aria-label': 'Status for ' + p.name,
            onchange: async ev => {
              const targetStatus = ev.target.value;
              if (targetStatus === 'active' && !isActive && (s.wip_active >= s.wip_cap)) {
                ev.target.value = p.status;
                await openSwapDialog(p, s.active_projects || []);
                return;
              }
              try {
                await post('/portfolio/project/update', {id: p.id, status: targetStatus});
                toast(p.name + ' → ' + targetStatus);
                redraw();
              } catch (e) { ev.target.value = p.status; toast(errMsg(e), true); }
            },
          }, ['active', 'queued', 'waiting', 'paused', 'low-prio', 'done'].map(st => h('option', {value: st, selected: p.status === st}, st)));

          const stepInput = h('input', {type: 'text', placeholder: 'Add step...'});
          const fuInput = h('input', {type: 'text', placeholder: 'Add follow-up...'});

          const card = h('article', {class: 'pc-card pc-pf-proj' + (isActive ? ' pc-pf-proj-active' : '')},
            h('div', {class: 'pc-row pc-between'},
              h('div', null,
                h('div', {class: 'pc-row'},
                  h('strong', null, p.name),
                  pill(isActive ? 'ok' : p.status === 'waiting' ? 'warn' : 'off', p.status),
                  pill('info', p.category)),
                p.repo_path ? h('div', {class: 'pc-mono pc-small pc-muted'}, p.repo_path) : null,
                p.external_ref ? h('div', {class: 'pc-small pc-muted'}, 'Ref: ' + p.external_ref) : null),
              h('div', {class: 'pc-row'},
                statusSel,
                [15, 30, 60].map(m => h('button', {class: 'pc-btn pc-pf-pill-btn' + (dimSide ? ' pc-pf-dim' : ''), type: 'button', onclick: () => logTime(p.id, m, 'project')}, '+' + m + 'm')),
                h('button', {class: 'pc-btn pc-pf-pill-btn', type: 'button', onclick: () => logCostDialog(p.id, p.name, 'project')}, '+€'))),
            p.notes ? h('p', {class: 'pc-small pc-muted', style: 'margin:8px 0'}, p.notes) : null,
            h('div', {class: 'pc-small pc-mono'}, 'Steps: ' + p.steps_done + '/' + p.steps_total + ' (' + p.progress_pct + '%) · Week: ' + fmtMin(p.week_logged_min) + '/' + fmtMin(p.weekly_budget_min) + ' · Total: ' + fmtMin(p.total_logged_min) + (p.budget_eur || p.spent_eur ? ' · €' + p.spent_eur + '/€' + p.budget_eur : '')),
            h('details', {class: 'pc-pf-details', open: isActive},
              h('summary', {class: 'pc-small'}, 'Steps & Follow-ups (' + p.steps_total + ' steps, ' + (p.follow_ups || []).length + ' follow-ups)'),
              h('div', {class: 'pc-pf-steps'},
                (p.steps || []).map(st => {
                  const done = st.status === 'done';
                  const blk = (st.unresolved_blockers || []);
                  return h('div', {class: 'pc-pf-step-row'},
                    h('label', {class: 'pc-row'},
                      h('input', {type: 'checkbox', checked: done, onchange: async () => {
                        const nextSt = done ? 'todo' : 'done';
                        let fuText = '';
                        if (nextSt === 'done') {
                          const fBox = h('input', {type: 'text', placeholder: 'Optional follow-up or next step (Enter to skip)...'});
                          const ok = await dialog({title: 'Step done: ' + st.title, body: h('div', {class: 'pc-pf-form'}, h('label', null, 'Capture follow-up?', fBox)), ok: 'Save'});
                          if (!ok) { redraw(); return; }
                          fuText = fBox.value.trim();
                        }
                        try {
                          await post('/portfolio/step/status', {project_id: p.id, step_id: st.id, status: nextSt, follow_up: fuText});
                          toast('Step updated.'); redraw();
                        } catch (e) { toast(errMsg(e), true); }
                      }}),
                      h('span', {class: done ? 'pc-pf-done' : ''}, st.title)),
                    blk.length ? pill('warn', 'blocked: ' + blk.join(', ')) : null);
                }),
                h('form', {class: 'pc-row pc-pf-inline-form', onsubmit: async ev => {
                  ev.preventDefault();
                  if (!stepInput.value.trim()) return;
                  try { await post('/portfolio/step/add', {project_id: p.id, title: stepInput.value.trim()}); toast('Step added.'); redraw(); }
                  catch (e) { toast(errMsg(e), true); }
                }}, stepInput, h('button', {class: 'pc-btn', type: 'submit'}, 'Add step')),
                (p.follow_ups || []).length ? h('div', {class: 'pc-pf-fu-list'},
                  p.follow_ups.map(fu => h('label', {class: 'pc-row pc-small'},
                    h('input', {type: 'checkbox', checked: !!fu.done, onchange: async () => {
                      try { await post('/portfolio/followup/toggle', {project_id: p.id, followup_id: fu.id, done: !fu.done}); redraw(); }
                      catch (e) { toast(errMsg(e), true); }
                    }}),
                    h('span', {class: fu.done ? 'pc-pf-done' : ''}, fu.text)))) : null,
                h('form', {class: 'pc-row pc-pf-inline-form', onsubmit: async ev => {
                  ev.preventDefault();
                  if (!fuInput.value.trim()) return;
                  try { await post('/portfolio/followup/add', {project_id: p.id, text: fuInput.value.trim()}); toast('Follow-up added.'); redraw(); }
                  catch (e) { toast(errMsg(e), true); }
                }}, fuInput, h('button', {class: 'pc-btn', type: 'submit'}, 'Add follow-up')))));
          projGrid.append(card);
        }
        wrap.append(projGrid);
        return wrap;
      }, 'Projects & Goals');
    }
    draw();
  };

  VIEWS.finance = el => {
    let selectedArtifact = null;
    function draw() {
      el.replaceChildren();
      el.append(...header('Finance & Energy', 'Local-only household bills, Pepe Energy consumption, and versioned HTML reports. No financial data leaves this machine.'));
      load(el, '/finance', d => {
        const wrap = h('div', {class: 'pc-stack'});
        const topCard = h('section', {class: 'pc-card'});
        const htmlItems = (d.artifacts || []).filter(a => a.kind === 'html');
        if (!selectedArtifact && htmlItems.length) {
          selectedArtifact = htmlItems.find(a => a.id === 'personal-finance-overview.html')?.id || htmlItems[0].id;
        }
        const select = h('select', {class: 'pc-input', 'aria-label': 'Versioned artifact'},
          htmlItems.map(a => h('option', {value: a.id, selected: a.id === selectedArtifact}, `${a.id} (${a.sha256})`)));
        select.onchange = () => { selectedArtifact = select.value; draw(); };
        const refreshBtn = h('button', {type: 'button', class: 'pc-btn pc-btn-primary', onclick: async () => {
          refreshBtn.disabled = true;
          try { await post('/finance/refresh', {}); toast('Versioned artifact refreshed locally.'); draw(); }
          catch (e) { toast(errMsg(e), true); }
          finally { refreshBtn.disabled = false; }
        }}, 'Refresh artifact locally');
        topCard.append(
          h('div', {class: 'pc-section-head'},
            h('div', null, h('div', {class: 'pc-kicker'}, 'Private local ledger'), h('h3', null, 'Versioned Artifacts & Laya Scans')),
            pill(d.local_only ? 'ok' : 'warn', d.local_only ? 'LOCAL ONLY' : 'CHECK')),
          h('div', {class: 'pc-row', style: 'gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px'},
            htmlItems.length ? select : h('span', {class: 'pc-muted'}, 'No HTML artifacts generated yet.'),
            refreshBtn),
        );
        if ((d.scans || []).length) {
          const tbl = h('table', {style: 'width:100%;margin-top:12px'},
            h('thead', null, h('tr', null, ['Scan', 'Pack', 'PDFs', 'Months', 'API Routes', 'Status'].map(c => h('th', null, c)))),
            h('tbody', null, d.scans.map(s => h('tr', null,
              h('td', {class: 'pc-mono'}, s.scanned_at),
              h('td', null, s.laya_site_pack),
              h('td', {class: 'pc-mono'}, String(s.pdf_count)),
              h('td', {class: 'pc-mono'}, String(s.months_visible)),
              h('td', {class: 'pc-mono'}, String(s.api_routes)),
              h('td', null, pill(s.ok ? 'ok' : 'warn', s.ok ? 'OK' : 'INCOMPLETE'))))));
          topCard.append(tbl);
        }
        wrap.append(topCard);

        if (selectedArtifact) {
          const viewer = h('section', {class: 'pc-card'});
          const frame = h('iframe', {
            title: 'Personal Finance Overview',
            sandbox: 'allow-same-origin',
            style: 'width:100%;min-height:720px;border:1px solid var(--pc-border, #dadcd3);border-radius:8px;background:#f7f6f2'
          });
          viewer.append(h('div', {class: 'pc-kicker'}, 'Rendered report'), h('h3', null, selectedArtifact), frame);
          get('/finance/artifact?id=' + encodeURIComponent(selectedArtifact))
            .then(res => { if (state.alive && res && res.content) frame.srcdoc = res.content; })
            .catch(e => { viewer.append(h('p', {class: 'pc-muted'}, errMsg(e))); });
          wrap.append(viewer);
        }
        return wrap;
      }, 'Finance & Energy');
    }
    draw();
  };

  renderNav();
  go(state.view, false);
  get('/edits/summary').then(s => { if (state.alive && s && s.pending) { state.badges.edits = {n: s.pending, label: s.pending + ' saved edits to review'}; renderNav(); } }).catch(() => {});
  return () => {
    state.alive = false;
    clearTimeout(toastTimer);
    clearTimeout(state.briefRunPoll);
    if (themeObs) themeObs.disconnect();
    if (themeMedia && themeMedia.removeEventListener) themeMedia.removeEventListener('change', syncTheme);
    else if (themeMedia && themeMedia.removeListener) themeMedia.removeListener(syncTheme);
    root.replaceChildren();
    root.classList.remove('pc');
    delete root.dataset.theme;
  };
}
