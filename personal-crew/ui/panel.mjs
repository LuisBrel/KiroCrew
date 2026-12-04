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

/** Parse JSON, caption cues or pasted transcript text without inventing times. */
export function parseTranscriptSegments(input) {
  const text = String(input || '').trim();
  if (!text) throw new Error('Paste timestamped text, WebVTT, SRT or a JSON array.');
  if (text.startsWith('[') && /^\[\s*[\{\]]/.test(text)) {
    let data;
    try { data = JSON.parse(text); } catch (_) { throw new Error('Transcript JSON is invalid.'); }
    if (!Array.isArray(data)) throw new Error('Transcript JSON must be an array.');
    return data;
  }
  if (/^WEBVTT(?:\s|$)/.test(text) || /^\s*(?:\d{2}:)?\d{2}:\d{2}[,.]\d{3}\s+-->/m.test(text)) {
    const normalized = text.replace(/\r\n?/g, '\n');
    const webvtt = /^WEBVTT(?:[ \t]|\n|$)/.test(normalized);
    const blocks = normalized.split(/\n[ \t]*\n/);
    if (webvtt) blocks.shift();
    const timing = /^(?:(\d{2,}):)?(\d{2}):(\d{2})[,.](\d{3})\s+-->\s+(?:(\d{2,}):)?(\d{2}):(\d{2})[,.](\d{3})(?:\s+.*)?$/;
    const millis = parts => {
      const [hours, minutes, seconds, fraction] = parts.map(v => Number(v || 0));
      const value = ((hours * 60 + minutes) * 60 + seconds) * 1000 + fraction;
      if (minutes > 59 || seconds > 59 || value > 86400000)
        throw new Error('Caption timestamps must be valid and within one day.');
      return value;
    };
    const rows = [];
    for (const block of blocks) {
      const lines = block.split('\n');
      if (webvtt && /^(?:NOTE(?:\s|$)|STYLE\s*$|REGION\s*$)/.test(lines[0])) continue;
      const index = lines[0].includes('-->') ? 0 : 1;
      const match = timing.exec((lines[index] || '').trim());
      if (!match || (index && (!lines[0].trim() || (!webvtt && !/^\d+$/.test(lines[0].trim())))))
        throw new Error('Each caption cue needs a valid start and end timestamp.');
      const start = millis(match.slice(1, 5)), end = millis(match.slice(5, 9));
      if (end <= start) throw new Error('A caption cue must end after it starts.');
      const entities = {amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0', lrm: '\u200e', rlm: '\u200f'};
      const caption = lines.slice(index + 1).join(' ').replace(/<[^>]*>/g, '')
        .replace(/&(#(?:x[0-9a-f]+|\d+)|[a-z]+);/gi, (original, entity) => {
          if (entity[0] !== '#') return entities[entity] ?? original;
          const number = entity[1].toLowerCase() === 'x' ? parseInt(entity.slice(2), 16) : parseInt(entity.slice(1), 10);
          return number > 0 && number <= 0x10ffff && !(number >= 0xd800 && number <= 0xdfff)
            ? String.fromCodePoint(number) : '\ufffd';
        }).replace(/\s+/g, ' ').trim();
      if (!caption) throw new Error('Each caption cue needs text.');
      rows.push({start_ms: start, text: caption});
    }
    if (!rows.length) throw new Error('No timestamped caption cues were found.');
    return rows;
  }
  const rows = [];
  let current = null;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line) continue;
    const match = /^(?:\[)?(\d{1,2}:\d{2}(?::\d{2})?)(?:\])?(?:\s+|$)(.*)$/.exec(line);
    if (match) {
      if (current && !current.text) throw new Error('Each timestamp needs transcript text.');
      const parts = match[1].split(':').map(Number);
      if (parts[parts.length - 1] > 59 || (parts.length === 3 && parts[1] > 59))
        throw new Error('Use valid timestamps such as 1:23 or 01:02:03.');
      const seconds = parts.length === 3 ? parts[0] * 3600 + parts[1] * 60 + parts[2] : parts[0] * 60 + parts[1];
      if (seconds > 86400) throw new Error('Transcript timestamps must be within one day.');
      current = {start_ms: seconds * 1000, text: match[2].trim()};
      rows.push(current);
    } else {
      if (!current) throw new Error('Start each excerpt with a timestamp such as 0:00.');
      current.text = (current.text ? current.text + ' ' : '') + line;
    }
  }
  if (!rows.length || rows.some(row => !row.text)) throw new Error('Each timestamp needs transcript text.');
  return rows;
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
  {heading: 'Personal Crew Radar', items: [{id: 'radar-research', label: 'Research'}, {id: 'radar-youtube', label: 'YouTube'}, {id: 'radar-people', label: 'People to connect'}]},
  {heading: 'Briefing', items: [{id: 'sources', label: 'Sources'}, {id: 'topics', label: 'Topics'}, {id: 'discover', label: 'Discover'},
    {id: 'health', label: 'Source health'}]},
  {heading: 'Configure', items: [{id: 'skills', label: 'Skills'}, {id: 'params', label: 'Parameters'}, {id: 'edits', label: 'Your edits'}]},
  {heading: 'Status', items: [{id: 'linkedin', label: 'LinkedIn'}, {id: 'status', label: 'Mail & Browser'}]},
];
const KICKER = {};
NAV.forEach(g => g.items.forEach(i => { KICKER[i.id] = g.heading || 'Personal Crew'; }));

export function mountPanel(root, opts) {
  const api = opts.api;
  const state = {view: opts.initialView || 'overview', version: opts.version || '', alive: true, skillSel: null, badges: {}, radarYtTab: 'discover',
    navigationEpoch: 0, radarLibraryRequestId: 0, radarLibraryBusy: false,
    radarPlaylistRequestIds: {}, radarWriteBusy: false, selectedBriefFile: null,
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
    state.navigationEpoch++;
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
    const navigationEpoch = state.navigationEpoch;
    const current = () => state.alive && state.navigationEpoch === navigationEpoch && box.isConnected;
    const run = () => get(path).then(data => {
      if (!current()) return;
      box.replaceWith(render(data));
      if (state.refocus) {   // put focus back on the control that triggered a reload
        const key = state.refocus;
        const put = () => { const t = root.querySelector('[data-focus="' + CSS.escape(key) + '"]'); if (t && document.activeElement !== t) t.focus(); return t; };
        // Cleared only by the load that holds the control: another section finishing first must not eat it.
        // Again on the next frame: a reopened <details> may not be focusable until it has been laid out.
        if (put()) { state.refocus = null; requestAnimationFrame(() => { if (current()) put(); }); }
      }
    })
      .catch(e => { if (!current()) return; const err = h('div', {class: 'pc-state pc-error', role: 'alert'},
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
      story.why ? h('div', {class: 'pc-story-why'}, h('strong', null, briefWhyLabel(story)), story.why) : null,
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
      const selectedBrief = state.selectedBriefFile;
      state.selectedBriefFile = null;
      return h('div', {class: 'pc-daily-brief'}, briefReader(
        selectedBrief ? {file: selectedBrief} : d.last_brief, d.briefs || []));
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
            feature.why ? h('p', {class: 'pc-story-why'}, h('strong', null, briefWhyLabel(feature)), feature.why) : null,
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
        h('strong', null, r.mode === 'radar_research' ? 'Radar research' : (SLOT_LABEL[r.slot] || 'Fresh') + ' brief'),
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
        toast(result.mode === 'radar_research' ? 'Radar research brief saved.' : 'Fresh ' + (SLOT_LABEL[result.slot] || '').toLowerCase() + ' brief saved.');
        if (result.brief_file) state.selectedBriefFile = result.brief_file;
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

  function briefWhyLabel(story) {
    if (story.why_source === 'model' && story.why_kind === 'source_excerpt') return 'Source excerpt · verify source. ';
    if (story.why_source === 'model') return 'Why it matters · model draft, verify source. ';
    if (story.why_source === 'summary') return 'Source summary. ';
    return 'Brief note · verify source. ';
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
        s.why ? h('p', {class: 'pc-story-why'}, h('strong', null, briefWhyLabel(s)), s.why) : null,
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
        h('p', {class: 'pc-small'}, 'Paste a channel address above. The brief reviews visible video cards; transcripts can be added separately.')),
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

  /* ---- Personal Crew Radar: public research, YouTube viewer tools, people review */
  VIEWS['radar-research'] = el => {
    el.append(...header('Personal Crew Radar · Research', 'Public research and project sources, with the historical Radar reports kept readable. LinkedIn is not used as a research source.'));
    const actions = h('div', {class: 'pc-row pc-radar-actions'},
      h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: async ev => {
        ev.currentTarget.disabled = true;
        try {
          const result = await post('/briefing/run', {slot: 'radar-research'});
          toast(result && result.status === 'running' ? 'Public research brief started.' : 'Public research request accepted.');
          go('brief', true);
        } catch (e) { toast(errMsg(e), true); ev.currentTarget.disabled = false; }
      }}, 'Refresh public research'),
      h('span', {class: 'pc-small pc-muted'}, 'Runs the reviewed Radar research lane with public sources.'));
    el.append(actions);
    load(el, '/radar/research', d => {
      const wrap = h('div', {class: 'pc-grid pc-radar-grid'});
      const publicBriefs = h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Public-source research'),
        h('h3', null, 'Radar research history'),
        (d.briefs || []).length ? (d.briefs || []).map(b => h('div', {class: 'pc-radar-list-row'},
          h('div', null, h('strong', null, b.slot || 'Brief'), h('div', {class: 'pc-small pc-muted'}, fmtDate(b.generated_at || b.at || b.date))),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => {
            state.selectedBriefFile = b.file;
            go('brief', true);
          }}, 'Open brief'))) :
          h('p', {class: 'pc-muted'}, 'No saved public briefs yet.'));
      wrap.append(publicBriefs);
      const old = h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Preserved history'),
        h('h3', null, 'Historical AI Radar reports'),
        h('p', {class: 'pc-small pc-muted'}, 'These reports are preserved from earlier Radar runs. They remain available as history; new Radar collection uses public feeds.'),
        (d.reports || []).length ? (d.reports || []).map(report => h('div', {class: 'pc-radar-list-row'},
          h('div', null, h('strong', null, report.title), h('div', {class: 'pc-small pc-muted'}, fmtDate(report.modified))),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
            const opener = ev.currentTarget;
            try {
              const saved = await get('/radar/research/report?file=' + encodeURIComponent(report.file));
              const frame = h('iframe', {class: 'pc-radar-report-frame', title: report.title,
                sandbox: ''});
              frame.srcdoc = '<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; font-src \'none\'; connect-src \'none\'; media-src \'none\'; frame-src \'none\'; form-action \'none\'; base-uri \'none\'">' + saved.content;
              await dialog({title: report.title, body: frame, ok: 'Close', cancel: 'Close', opener, wide: true});
            } catch (e) { toast(errMsg(e), true); }
          }}, 'Read report'))) : h('p', {class: 'pc-muted'}, 'No historical Radar HTML reports found.'));
      wrap.append(old);
      wrap.append(radarTranscriptCard(d.transcripts || [], d.transcript_cleanup_pending || []));
      wrap.append(radarJobsCard(d.jobs));
      return wrap;
    }, 'Radar research');
  };

  const radarApi = async (action, args = {}, apply = false) => {
    const navigationEpoch = state.navigationEpoch;
    try { return await post('/radar/youtube/ego', {action, args, apply}); }
    catch (e) {
      const message = errMsg(e);
      if (state.alive && state.navigationEpoch === navigationEpoch && message.startsWith('Ego Lite handed the page to you for review.')) {
        await dialog({title: 'Review the open page', body: h('p', null, message), ok: 'Close', cancel: 'Close'});
      }
      throw e;
    }
  };
  async function radarRead(action, args = {}, ev) {
    const opener = ev && ev.currentTarget;
    const navigationEpoch = state.navigationEpoch;
    try {
      const result = await radarApi(action, args, false);
      if (!state.alive || state.view !== 'radar-youtube' || state.navigationEpoch !== navigationEpoch) return null;
      const rows = (result.results || []).slice(0, 25).map(row => h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, row.title || 'Untitled'), h('div', {class: 'pc-small pc-muted'}, [row.type, row.channel, row.metadata].filter(Boolean).join(' · '))),
        row.url ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen(row.native_url ? 'open_saved_target' : row.type === 'video' ? 'video' : row.type === 'playlist' ? 'open_playlist' : 'channel', row.native_url ? {target_url: row.native_url} : row.type === 'video' ? {video_id: row.id} : row.type === 'playlist' ? {playlist_id: row.id} : {target: row.id}, ev)}, 'Open exact page in Ego Lite') : null));
      const body = h('div', {class: 'pc-radar-review'},
        h('p', {class: 'pc-small pc-muted'}, 'Source: Ego Lite through Laya · visible page only · partial result set' + (result.source_tab ? ' · ' + result.source_tab + ' tab' : '')),
        h('p', null, result.summary ? 'Local model draft · verify in Ego Lite: ' + result.summary : 'No summary was available.'),
        rows.length ? h('div', {class: 'pc-radar-results'}, rows) : h('p', {class: 'pc-small pc-muted'}, 'No visible rows were extracted; this does not prove the page is empty.'));
      await dialog({title: 'YouTube page read', body, ok: 'Close', cancel: 'Close', wide: true, opener});
      return result;
    } catch (e) { toast(errMsg(e), true); return null; }
  }
  async function radarOpen(action, args = {}, ev) {
    try {
      const result = await radarApi(action, args, true);
      if (result && result.handed_off && result.verified) toast('Ego Lite opened the exact YouTube page and handed it to you.');
      else toast('Ego Lite could not verify the exact YouTube page.', true);
      return result;
    } catch (e) { toast(errMsg(e), true); return null; }
  }
  function radarJobsCard(jobs) {
    const labels = {research: 'Research', youtube_uploads: 'YouTube upload checks',
      channel_discovery: 'Channel discovery', networking: 'People to connect'};
    return h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Schedules'),
      h('h3', null, 'Independent Radar lanes'),
      h('p', {class: 'pc-small pc-muted'}, 'The host may delay scheduled starts. Check KiroCrew Schedules for the current job state.'),
      ...(jobs || []).map(job => {
        const states = {awaiting_manual_review: ['info', 'AWAITING MANUAL REVIEW'],
          stale_manual_review: ['warn', 'STALE · RE-RUN REVIEW'],
          approved_ready: ['manual', 'REVIEWED · CHECK SCHEDULES'],
          paused_manual_review: ['manual', 'PAUSED · REVIEW REQUIRED'],
          failed: ['off', 'FAILED · REVIEW'], paused: ['manual', 'PAUSED'], success: ['ok', 'SUCCESS'], enabled: ['ok', 'ENABLED']};
        const [tone, label] = states[job.status] || [job.enabled ? 'ok' : 'manual', job.enabled ? 'ENABLED' : 'PAUSED'];
        const row = h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, labels[job.id] || job.id),
          h('div', {class: 'pc-small pc-muted'}, [job.cadence, job.timezone].filter(Boolean).join(' · '))),
        h('div', null, pill(tone, label),
          h('div', {class: 'pc-small pc-muted'}, job.last_successful_run ? 'Last success ' + fmtDate(job.last_successful_run) : 'No successful run yet')));
        if (job.status === 'awaiting_manual_review' && job.last_run_id) {
          const runId = job.last_run_id;
          const artifactUrl = BASE + '/radar/jobs/artifact?lane=' + encodeURIComponent(job.id) + '&run_id=' + encodeURIComponent(runId);
          row.append(h('div', {class: 'pc-row pc-gap'},
            h('a', {class: 'pc-btn pc-ghost', href: artifactUrl, target: '_blank', rel: 'noopener noreferrer'}, 'Open run report ↗'),
            h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: async ev => {
              try {
                const artifact = await get('/radar/jobs/artifact?lane=' + encodeURIComponent(job.id) + '&run_id=' + encodeURIComponent(runId));
                const body = h('div', {class: 'pc-radar-review'},
                  h('p', null, 'Review the source results in this artifact. Approval records your review; the lane stays paused until you resume it in KiroCrew Schedules.'),
                  h('pre', {style: 'max-height:55vh;overflow:auto'}, JSON.stringify(artifact, null, 2).slice(0, 30000)),
                  h('a', {class: 'pc-btn pc-ghost', href: artifactUrl, target: '_blank', rel: 'noopener noreferrer'}, 'Open the complete report ↗'));
                if (await dialog({title: 'Review ' + (labels[job.id] || job.id) + ' run', body,
                    ok: 'Approve reviewed run', cancel: 'Keep paused', opener: ev.currentTarget})) {
                  await post('/radar/jobs/approve', {lane: job.id, run_id: runId, note: 'Reviewed in Personal Crew Radar'});
                  toast('Manual run reviewed. Resume or pause this lane in KiroCrew Schedules.');
                  go(state.view, false);
                }
              } catch (e) { toast(errMsg(e), true); }
            }}, 'Review run')));
        }
        return row;
      }));
  }
  function radarTranscriptCard(transcripts, pendingCleanup) {
    let video, title, language, provenance, summary, segments;
    let sourceCoverage = 'unknown', readVideoId = null;
    const form = h('form', {class: 'pc-radar-create', onsubmit: async ev => {
      ev.preventDefault();
      if (readVideoId && video.value.trim() !== readVideoId)
        return toast('The video ID changed after the read. Restore it, or clear the transcript and read again.', true);
      if (readVideoId && provenance.value !== 'youtube_visible_review')
        return toast('A transcript read from YouTube must be saved as visible review-only text. Clear the text to import a different source.', true);
      let parsed;
      try { parsed = parseTranscriptSegments(segments.value); } catch (e) { return toast(errMsg(e), true); }
      try {
        const existing = (transcripts || []).find(item => item.video_id === video.value.trim() &&
          String(item.language || '').toLowerCase() === language.value.trim().toLowerCase());
        if (existing && !await dialog({title: 'Replace saved transcript?',
          body: h('p', null, 'This replaces the saved transcript and summary for ' + (existing.title || existing.video_id) + ' (' + existing.language + ').'),
          ok: 'Replace transcript', cancel: 'Keep existing', danger: true})) return;
        const saved = await post('/radar/transcripts/import', {video_id: video.value.trim(), title: title.value.trim(),
          language: language.value.trim(), provenance: provenance.value, source_coverage: sourceCoverage, summary: summary.value.trim(), segments: parsed,
          replace: !!existing});
        toast(saved.storage_cleanup === 'pending' ? 'Transcript saved; an older private file needs cleanup.' : 'Transcript saved privately.'); go('radar-research', false);
      } catch (e) { toast(errMsg(e), true); }
    }},
      h('label', null, 'Video ID', video = h('input', {required: '', maxlength: '11', placeholder: '11-character YouTube ID'})),
      h('label', null, 'Title', title = h('input', {maxlength: '300'})),
      h('label', null, 'Language (use und when unknown)', language = h('input', {required: '', maxlength: '35', placeholder: 'en, es-ES or und'})),
      h('label', null, 'Transcript source', provenance = h('select', {required: ''},
        h('option', {value: 'user_supplied'}, 'User-supplied'), h('option', {value: 'creator_provided'}, 'Creator-provided'), h('option', {value: 'authorized'}, 'Authorized'),
        h('option', {value: 'youtube_visible_review'}, 'Visible on YouTube · manual review only'))),
      h('label', null, 'Your summary (optional)', summary = h('textarea', {maxlength: '6000', rows: '3'})),
      h('label', null, 'Timestamped transcript or JSON segments', segments = h('textarea', {required: '', rows: '6', placeholder: 'Paste timestamped text, WebVTT, SRT or JSON segments',
        oninput: ev => { if (!ev.currentTarget.value.trim()) { sourceCoverage = 'unknown'; readVideoId = null; } }})),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
        const button = ev.currentTarget;
        if (!/^[A-Za-z0-9_-]{11}$/.test(video.value.trim())) return toast('Enter the exact 11-character video ID first.', true);
        if (segments.value.trim() && !await dialog({title: 'Replace unsaved transcript text?',
          body: h('p', null, 'Reading the video replaces the text currently in this form.'),
          ok: 'Read video transcript', cancel: 'Keep text', opener: button})) return;
        const requestedVideo = video.value.trim(), priorText = segments.value;
        button.disabled = true;
        try {
          const result = await radarApi('transcript', {video_id: requestedVideo});
          if (!result || result.video_id !== requestedVideo || !Array.isArray(result.segments) || !result.segments.length)
            throw new Error('No verified transcript segments were returned for this video.');
          if (video.value.trim() !== requestedVideo || segments.value !== priorText)
            return toast('The video or transcript text changed during the read. Nothing was replaced.', true);
          segments.value = JSON.stringify(result.segments, null, 2);
          sourceCoverage = 'partial'; readVideoId = requestedVideo;
          provenance.value = 'youtube_visible_review';
          if (!language.value.trim()) language.value = 'und';
          toast('Visible segments loaded for manual review. Language and complete coverage are unverified.');
        } catch (e) { toast(errMsg(e), true); }
        finally { button.disabled = false; }
      }}, 'Read visible transcript with Ego Lite'),
      h('button', {class: 'pc-btn pc-primary', type: 'submit'}, 'Save transcript locally'));
    const rows = (transcripts || []).map(item => {
      const query = h('input', {type: 'search', maxlength: '120', placeholder: 'Find a phrase in this transcript'});
      const matches = h('div', {class: 'pc-radar-results'});
      const search = h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
        if (!query.value.trim()) return;
        try {
          const result = await get('/radar/transcripts/search?video_id=' + encodeURIComponent(item.video_id) + '&language=' + encodeURIComponent(item.language) + '&q=' + encodeURIComponent(query.value.trim()));
          matches.replaceChildren(...(result.matches || []).map(hit => h('div', {class: 'pc-radar-list-row'},
            h('span', {class: 'pc-mono'}, hit.time), h('span', null, hit.text),
            h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('video', {video_id: item.video_id, t: Math.floor(hit.start_ms / 1000)})}, 'Open at time in Ego Lite'))));
          if (!result.matches.length) matches.replaceChildren(h('p', {class: 'pc-small pc-muted'}, 'No matching segments.'));
        } catch (e) { toast(errMsg(e), true); }
      }}, 'Search segments');
      return h('article', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, item.title || item.video_id),
          h('div', {class: 'pc-small pc-muted'}, (item.language === 'und' ? 'Language unknown (und)' : item.language) + ' · ' + (item.provenance === 'youtube_visible_review' ? 'YouTube visible · manual review only' : item.provenance) + ' · ' + item.segment_count + ' segments · source coverage ' + (item.source_coverage === 'partial' ? 'partial' : 'unknown') + ' · ' + fmtDate(item.imported_at)),
          item.summary ? h('p', {class: 'pc-small'}, item.summary) : null,
          item.draft_summary ? h('p', {class: 'pc-small'}, 'Local model draft (' + (item.draft_coverage === 'full' ? 'all saved text' : 'excerpt of saved text') + '): ' + item.draft_summary) : null),
        h('div', {class: 'pc-radar-transcript-search'}, query, search, matches),
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
          const button = ev.currentTarget; button.disabled = true;
          try { await post('/radar/transcripts/summarize', {video_id: item.video_id, language: item.language});
            toast('Local summary draft saved.'); go('radar-research', false); }
          catch (e) { toast(errMsg(e), true); button.disabled = false; }
        }}, 'Draft summary locally'),
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
          if (!await dialog({title: 'Delete saved transcript?', body: h('p', null, 'This removes the local transcript notes for ' + (item.title || item.video_id) + '.'),
              ok: 'Delete transcript', cancel: 'Keep transcript', danger: true})) return;
          try { const result = await post('/radar/transcripts/delete', {id: item.id});
            toast(result.storage_cleanup === 'pending' ? 'Removed from Radar; a private file still needs cleanup.' : 'Transcript removed locally.'); go('radar-research', false); }
          catch (e) { toast(errMsg(e), true); }
        }}, 'Delete local transcript'));
    });
    return h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Transcripts'), h('h3', null, 'Saved transcript notes'),
      h('p', {class: 'pc-small pc-muted'}, 'Paste a visible, creator-provided, authorized or user-supplied transcript. Radar does not download captions.'),
      form, rows.length ? rows : h('p', {class: 'pc-small pc-muted'}, 'No local transcripts saved yet.'),
      ...pendingCleanup.map(id => h('div', {class: 'pc-radar-list-row'},
        h('span', {class: 'pc-small'}, 'A deleted transcript still has private files awaiting cleanup (' + id + ').'),
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
          try { const result = await post('/radar/transcripts/delete', {id});
            toast(result.storage_cleanup === 'pending' ? 'Private file cleanup is still pending.' : 'Private transcript files removed.');
            go('radar-research', false);
          } catch (e) { toast(errMsg(e), true); }
        }}, 'Retry transcript cleanup'))));
  }
  async function radarWrite(action, args, ev) {
    if (state.radarWriteBusy) return null;
    state.radarWriteBusy = true;
    const opener = ev && ev.currentTarget || null;
    try {
      const nativeRename = action === 'playlist_update' && typeof args.title === 'string'
        && !Object.prototype.hasOwnProperty.call(args, 'description') && !Object.prototype.hasOwnProperty.call(args, 'privacy');
      const nativeRemove = action === 'playlist_remove' && typeof args.video_id === 'string';
      const nativeAdd = action === 'playlist_add' && typeof args.video_id === 'string';
      const nativeCopy = action === 'playlist_copy' && typeof args.video_id === 'string';
      const nativeMove = action === 'playlist_move' && typeof args.video_id === 'string';
      const nativeTransfer = nativeCopy || nativeMove;
      const nativeReorder = action === 'playlist_reorder' && typeof args.video_id === 'string' && ['top', 'bottom'].includes(args.position);
      if (action === 'subscribe' || action === 'unsubscribe' || nativeRename || nativeAdd || nativeRemove || nativeReorder || nativeTransfer) {
        const prepared = await post('/radar/youtube/native-preview', {action, args});
        if (!state.alive || state.view !== 'radar-youtube') return null;
        const intent = prepared && prepared.intent;
        if (!prepared || prepared.status !== 'prepared' || typeof prepared.id !== 'string' || typeof prepared.digest !== 'string'
            || !intent || intent.action !== (nativeRename ? 'playlist_rename' : nativeReorder ? 'playlist_move_' + args.position : action) || !intent.account || !intent.target || !intent.target_label
            || (nativeTransfer ? (!intent.current || !intent.proposed || intent.current.source_id !== args.source_playlist_id
                || intent.target !== args.destination_playlist_id || intent.current.video_id !== args.video_id
                || !intent.current.source || !intent.current.destination || !intent.proposed.destination
                || intent.current.source.privacy !== 'private' || intent.current.destination.privacy !== 'private'
                || intent.proposed.destination.privacy !== 'private' || !Array.isArray(intent.current.source.video_ids)
                || !Array.isArray(intent.current.destination.video_ids) || !Array.isArray(intent.proposed.destination.video_ids)
                || !intent.current.source.video_ids.includes(args.video_id)
                || intent.proposed.destination.video_ids.filter(id => !intent.current.destination.video_ids.includes(id)).join('') !== args.video_id
                || (nativeMove && (!intent.proposed.source || intent.proposed.source.privacy !== 'private'
                  || !Array.isArray(intent.proposed.source.video_ids)
                  || JSON.stringify(intent.proposed.source.video_ids) !== JSON.stringify(intent.current.source.video_ids.filter(id => id !== args.video_id)))))
              : nativeAdd ? (!intent.current || !intent.proposed || intent.current.privacy !== 'private' || intent.proposed.privacy !== 'private'
                || !Array.isArray(intent.current.video_ids) || !Array.isArray(intent.proposed.video_ids)
                || intent.proposed.video_ids.filter(id => !intent.current.video_ids.includes(id)).join('') !== args.video_id)
              : nativeReorder ? (!intent.current || !intent.proposed || intent.current.privacy !== 'private' || intent.proposed.privacy !== 'private'
                || !Array.isArray(intent.current.video_ids) || !Array.isArray(intent.proposed.video_ids)
                || (args.position === 'top' ? intent.proposed.video_ids[0] : intent.proposed.video_ids[intent.proposed.video_ids.length - 1]) !== args.video_id)
              : nativeRemove ? (!intent.current || !intent.proposed || intent.current.privacy !== 'private' || intent.proposed.privacy !== 'private'
                || !Array.isArray(intent.current.video_ids) || !Array.isArray(intent.proposed.video_ids)
                || intent.current.video_ids.filter(id => !intent.proposed.video_ids.includes(id)).join('') !== args.video_id)
              : nativeRename ? (!intent.current || !intent.proposed || intent.current.privacy !== 'private' || intent.proposed.privacy !== 'private'
                || typeof intent.current.title !== 'string' || typeof intent.proposed.title !== 'string')
              : (!['Subscribe', 'Subscribed'].includes(intent.current) || !['Subscribe', 'Subscribed'].includes(intent.proposed)))) {
          toast('The signed-in account and exact target could not be verified. No change was made.', true);
          return null;
        }
        const details = h('div', {class: 'pc-radar-review'},
          h('p', null, 'Review this single YouTube change. Radar will recheck the account and target, apply it through Ego Lite, and verify the result after reloading.'),
          h('div', {class: 'pc-radar-review-row'}, h('strong', null, 'Signed-in account'), h('pre', null, intent.account)),
          nativeTransfer ? h('div', {class: 'pc-radar-review-row'}, h('strong', null, 'Source private playlist'), h('pre', null, intent.current.source_label + ' · ' + intent.current.source_id + '\n' + intent.current.source.video_ids.join(', '))) : null,
          h('div', {class: 'pc-radar-review-row'}, h('strong', null, nativeTransfer ? 'Destination private playlist' : nativeRename || nativeAdd || nativeRemove || nativeReorder ? 'Private playlist' : 'Channel'), h('pre', null, intent.target_label + ' · ' + intent.target)),
          h('div', {class: 'pc-radar-review-row'}, h('strong', null, 'Current → proposed'), h('pre', null,
            nativeTransfer ? (nativeMove ? 'Move video ' : 'Copy video ') + args.video_id + '\nDestination: ' + intent.current.destination.video_ids.join(', ') + '\n→ ' + intent.proposed.destination.video_ids.join(', ') + (nativeMove ? '\nVerify the destination copy before removing the source.\nSource: ' + intent.current.source.video_ids.join(', ') + '\n→ ' + intent.proposed.source.video_ids.join(', ') : '\nSource remains unchanged.') :
            nativeAdd || nativeRemove || nativeReorder ? (nativeAdd ? 'Add video ' : nativeRemove ? 'Remove video ' : 'Move video to ' + args.position + ': ') + args.video_id + '\n' + intent.current.video_ids.join(', ') + '\n→ ' + intent.proposed.video_ids.join(', ')
              : nativeRename ? intent.current.title + ' → ' + intent.proposed.title : intent.current + ' → ' + intent.proposed)),
          h('p', {class: 'pc-small pc-muted'}, 'This preview expires after five minutes.'));
        const yes = await dialog({title: nativeMove ? 'Review playlist move' : nativeCopy ? 'Review playlist copy' : nativeAdd ? 'Review playlist addition' : nativeReorder ? 'Review playlist order' : nativeRemove ? 'Review playlist removal' : nativeRename ? 'Review playlist rename' : 'Review YouTube subscription', body: details,
          ok: nativeMove ? 'Move video' : nativeCopy ? 'Copy video' : nativeAdd ? 'Add video' : nativeReorder ? 'Move video' : nativeRemove ? 'Remove video' : nativeRename ? 'Rename playlist' : action === 'subscribe' ? 'Subscribe' : 'Unsubscribe', cancel: 'Keep current state',
          danger: action === 'unsubscribe' || nativeRemove || nativeMove, wide: true, opener});
        if (!yes || !state.alive || state.view !== 'radar-youtube') return null;
        const result = await post('/radar/youtube/native-apply', {id: prepared.id, digest: prepared.digest});
        if (result && result.status === 'verified') {
          toast(nativeMove ? 'Video move verified after reload.' : nativeCopy ? 'Video copy verified after reload.' : nativeAdd ? 'Video addition verified after reload.' : nativeReorder ? 'Playlist order verified after reload.' : nativeRemove ? 'Video removal verified after reload.' : nativeRename ? 'Playlist rename verified after reload.' : 'YouTube subscription change verified after reload.');
          go('radar-youtube', false);
        } else if (result && result.status === 'aborted') {
          toast('The account or channel changed before the action. No change was made.', true);
        } else if (result && result.status === 'partial') {
          toast('The copy was verified and the source remains. Open Review changes to continue the move.', true);
          go('radar-youtube', false);
        } else {
          toast('The outcome is uncertain. Open Review changes to recheck before trying another change.', true);
        }
        return result;
      }
      const preview = await radarApi(action, args, false);
      if (!state.alive || state.view !== 'radar-youtube') return null;
      const valid = preview && preview.mode === 'manual_preview' && preview.verified === true
        && typeof preview.target === 'object' && typeof preview.target.url === 'string'
        && preview.proposed && typeof preview.proposed === 'object'
        && preview.current && typeof preview.current === 'object';
      if (!valid) {
        toast('Ego Lite did not return a complete exact-target preview. No change was made.', true);
        return null;
      }
      const details = h('div', {class: 'pc-radar-review'},
        h('p', null, 'Radar will not change YouTube. After you confirm, Ego Lite opens this exact page and hands it to you for the final native action.'),
        h('div', {class: 'pc-radar-review-row'}, h('strong', null, 'Exact target'), h('pre', null, preview.target.url)),
        action === 'subscribe' || action === 'unsubscribe' ? h('div', {class: 'pc-radar-review-row'},
          h('strong', null, 'Visible subscription button · account not verified'),
          h('pre', null, ['Subscribe', 'Subscribed'].includes(preview.current.subscription_button) ? preview.current.subscription_button : 'Unknown · check in Ego Lite')) : null,
        h('div', {class: 'pc-radar-review-row'}, h('strong', null, 'Local model draft · check in Ego Lite'), h('pre', null, preview.current.observed || 'No page details were available.')),
        h('div', {class: 'pc-radar-review-row'}, h('strong', null, 'Proposed action'), h('pre', null, JSON.stringify(preview.proposed, null, 2))),
        action === 'playlist_move' ? h('p', {class: 'pc-small'}, 'Copy the exact item first. Verify it is in the destination playlist before removing it from the source.') : null,
        h('p', {class: 'pc-small pc-muted'}, 'Confirm your signed-in YouTube account and the exact target inside Ego Lite. Radar has not verified account identity or performed the change.'));
      const yes = await dialog({title: 'Review YouTube action', body: details,
        ok: 'Open exact page in Ego Lite', cancel: 'Keep current state',
        danger: action.includes('delete') || action.includes('remove'), wide: true, opener});
      if (!yes || !state.alive || state.view !== 'radar-youtube') return null;
      const result = await radarApi(action, args, true);
      if (!state.alive) return result;
      if (result && result.mode === 'awaiting_user' && result.handed_off === true && result.review_id) {
        toast('Ego Lite opened the exact page and handed it to you. No YouTube control was clicked by Radar.');
        go('radar-youtube', false);
        return result;
      }
      toast('Ego Lite did not verify the exact target handoff. No YouTube change was made.', true);
      return null;
    } catch (e) {
      toast(errMsg(e) + ' Check the visible Ego Lite page before retrying.', true);
      return null;
    } finally {
      state.radarWriteBusy = false;
    }
  }

  function accountControls(host) {
    host.append(h('section', {class: 'pc-card pc-radar-account'},
      h('div', null, h('div', {class: 'pc-kicker'}, 'YouTube account'),
        h('p', {class: 'pc-small pc-muted'}, 'Automated action reviews check the visible account in Ego Lite and save its handle privately with the reviewed action.')),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
        const button = ev.currentTarget;
        button.disabled = true;
        try {
          const data = await radarApi('account');
          toast('Ego Lite read the visible YouTube account page. Check the current account again before any action.');
          go('radar-youtube', false);
        } catch (e) { toast(errMsg(e), true); }
        finally { button.disabled = false; }
      }}, 'Read account page with Ego Lite')));
  }

  VIEWS['radar-youtube'] = el => {
    el.append(...header('Personal Crew Radar · YouTube', 'Discover channels, organize your viewer library and review changes one exact target at a time. Account state is read only when you ask for it.'));
    load(el, '/radar/youtube', d => {
      const wrap = h('div', {class: 'pc-radar-wrap'});
      accountControls(wrap, () => go('radar-youtube', false));
      wrap.append(radarJobsCard(d.jobs));
      const tabs = h('div', {class: 'pc-brief-tabs', role: 'tablist', 'aria-label': 'YouTube views'},
        ['discover', 'library', 'review'].map((id, i) => h('button', {class: 'pc-brief-tab', role: 'tab',
          'aria-selected': state.radarYtTab === id ? 'true' : 'false', onclick: () => { state.radarYtTab = id; go('radar-youtube', false); }},
          ['Discover', 'Library', 'Review changes'][i])));
      wrap.append(tabs);
      if (state.radarYtTab === 'discover') renderYtDiscover(wrap, d);
      else if (state.radarYtTab === 'library') renderYtLibrary(wrap, d);
      else renderYtReview(wrap, d);
      return wrap;
    }, 'YouTube controls');
  };

  function renderYtDiscover(wrap, data) {
    let channelTarget, channelTab;
    const channelForm = h('form', {class: 'pc-radar-create', onsubmit: async ev => {
      ev.preventDefault();
      const button = channelForm.querySelector('button[type="submit"]');
      button.disabled = true;
      try { await radarRead('channel_videos', {target: channelTarget.value.trim(), tab: channelTab.value, limit: 25}, ev); }
      finally { button.disabled = false; }
    }},
      h('label', null, 'Channel handle or ID', channelTarget = h('input', {required: '', maxlength: '40', placeholder: '@channel or UC…'})),
      h('label', null, 'Channel tab', channelTab = h('select', null,
        h('option', {value: 'videos'}, 'Videos'), h('option', {value: 'shorts'}, 'Shorts'), h('option', {value: 'streams'}, 'Live'))),
      h('button', {class: 'pc-btn pc-primary', type: 'submit'}, 'Read channel tab'));
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Channel formats'),
      h('h3', null, 'Inspect a channel tab'), channelForm,
      h('p', {class: 'pc-small pc-muted'}, 'Reads only visible cards. Upload checks rotate Videos, Shorts and Live across runs. Check KiroCrew Schedules for the live schedule state; layouts can vary by channel.')));
    let adviceTarget, adviceGoal;
    const adviceForm = h('form', {class: 'pc-radar-create', onsubmit: async ev => {
      ev.preventDefault();
      const button = adviceForm.querySelector('button[type="submit"]');
      button.disabled = true;
      try { await radarApi('channel_advice', {target: adviceTarget.value.trim(), goal: adviceGoal.value.trim()}); }
      catch (e) { toast(errMsg(e), true); }
      finally { button.disabled = false; }
    }},
      h('label', null, 'Channel for advice', adviceTarget = h('input', {required: '', maxlength: '40', placeholder: '@channel or UC…'})),
      h('label', null, 'What are you looking for?', adviceGoal = h('input', {required: '', maxlength: '300', placeholder: 'For example, a skywatching guide for December'})),
      h('button', {class: 'pc-btn pc-ghost', type: 'submit'}, 'Get review-only suggestion'));
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Human review'),
      h('h3', null, 'Find a video on a channel'), adviceForm,
      h('p', {class: 'pc-small pc-muted'}, 'Opens the channel page in Ego Lite and may suggest a visible link. The suggestion is unverified; review the current page yourself. Radar will not open a suggested video.')));
    let q, kind;
    let searchRequestId = 0;
    const form = h('form', {class: 'pc-radar-search', onsubmit: async ev => {
      ev.preventDefault();
      const query = q.value.trim();
      if (!query) return;
      const requestId = ++searchRequestId;
      const navigationEpoch = state.navigationEpoch;
      const current = () => state.alive && state.view === 'radar-youtube'
        && state.navigationEpoch === navigationEpoch && requestId === searchRequestId && results.isConnected;
      results.replaceChildren(h('p', {class: 'pc-muted'}, 'Searching YouTube…'));
      try {
        const type = kind.value;
        const found = await radarApi('search', {query, type, max: 25});
        if (!current()) return;
        const activeMutes = data.mutes || [];
        const muted = (targetKind, key) => activeMutes.some(m => m.active && m.kind === targetKind &&
          (m.key === key || (targetKind === 'channel' && (data.channels || []).some(ch => {
            const matches = [ch.radar_key, ch.channel_id, ch.handle].filter(Boolean)
              .some(identity => String(identity).toLowerCase() === String(key).toLowerCase());
            return matches && (ch.muted || ch.radar_key === m.key
              || String(ch.handle || '').toLowerCase() === String(m.key).toLowerCase());
          }))));
        const visibleResults = (found.results || []).filter(row => (type === 'video' || row.type === type)
          && !muted(row.type === 'channel' ? 'channel' : 'video', row.id || ''));
        const hiddenMutes = (found.results || []).length - visibleResults.length;
        results.replaceChildren(h('p', {class: 'pc-small pc-muted'}, visibleResults.length + ' visible results · partial page' + (hiddenMutes ? ' · ' + hiddenMutes + ' hidden by local mutes' : '')),
          found.summary ? h('p', {class: 'pc-radar-ego-summary'}, 'Local model draft · verify in Ego Lite: ' + found.summary) : null,
          ...visibleResults.map(row => {
            const key = row.id || '';
            const known = row.type === 'channel' && (data.channels || []).find(ch => ch.radar_key === key || ch.channel_id === key || (ch.handle || '').toLowerCase() === key.toLowerCase());
            const card = h('article', {class: 'pc-card pc-radar-result'},
              h('div', {class: 'pc-row pc-between'}, h('div', null, h('h4', null, row.title || 'Untitled'),
                h('p', {class: 'pc-small pc-muted'}, [row.channel, row.metadata].filter(Boolean).join(' · '))),
                row.url ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen(
                  row.native_url ? 'open_saved_target' : row.type === 'video' ? 'video' : row.type === 'playlist' ? 'open_playlist' : 'channel',
                  row.native_url ? {target_url: row.native_url} : row.type === 'video' ? {video_id: row.id} : row.type === 'playlist' ? {playlist_id: row.id} : {target: row.id})}, row.type === 'video' ? 'Open video / transcript in Ego Lite' : 'Open source in Ego Lite') : null),
              row.type === 'channel' ? h('div', {class: 'pc-row pc-gap'},
                pill(known && known.tracked ? 'ok' : 'manual', known && known.tracked ? 'TRACKED' : 'NOT TRACKED'),
                pill(known && known.muted ? 'off' : 'manual', known && known.muted ? 'MUTED IN RADAR' : 'NOT MUTED')) : null,
              row.description ? h('p', {class: 'pc-small'}, row.description.slice(0, 350)) : null,
              h('div', {class: 'pc-row pc-gap'},
                row.type === 'channel' && key ? h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: async () => {
                  try { await post('/radar/youtube/tracking', {key, name: row.title || key, tracked: true}); toast('Channel tracked in Radar.'); go('radar-youtube', false); }
                  catch (e) { toast(errMsg(e), true); }
                }}, 'Track in Radar') : null,
                row.type === 'channel' && key ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => {
                  radarWrite('subscribe', {channel: key}, ev);
                }}, 'Review subscribe') : null,
                row.type === 'channel' && key ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('bell_settings', {channel: key}, ev)}, 'Review notification bell') : null,
                row.type === 'video' && key ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
                  try { await post('/radar/youtube/feedback', {kind: 'video', target: key, action: 'not_interested', proposed: true}); toast('Not interested added to Review changes.'); go('radar-youtube', false); }
                  catch (e) { toast(errMsg(e), true); }
                }}, 'Review not interested') : null,
                row.type === 'channel' && key ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
                  try { await post('/radar/youtube/feedback', {kind: 'channel', target: key, action: 'dont_recommend_channel', proposed: true}); toast('Don’t recommend channel added to Review changes.'); go('radar-youtube', false); }
                  catch (e) { toast(errMsg(e), true); }
                }}, 'Review don’t recommend') : null,
                key && row.type === 'video' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
                  try { await post('/radar/youtube/mute', {kind: 'video', target: key, title: row.title || '', reason: 'Muted from Discover'}); toast('Muted in Radar only.'); go('radar-youtube', false); }
                  catch (e) { toast(errMsg(e), true); }
                }}, 'Mute in Radar') : null,
                row.type === 'video' && state.radarLibrary && (state.radarLibrary.playlists || []).length ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => {
                  const playlists = state.radarLibrary.playlists;
                  const choice = prompt('Playlist ID to add this video to:\n' + playlists.map(p => p.title + ' · ' + p.playlistId).join('\n'));
                  if (choice) {
                    const destination = playlists.find(item => item.playlistId === choice.trim());
                    if (!destination) return toast('Choose one of the owned playlists shown in the prompt.', true);
                    radarWrite('playlist_add', {playlist_id: destination.playlistId, video_id: row.id}, ev);
                  }
                }}, 'Review add to playlist') : null));
            return card;
          }));
      } catch (e) { if (current()) results.replaceChildren(h('p', {class: 'pc-state pc-error'}, errMsg(e))); }
    }},
      h('label', null, 'Search', q = h('input', {type: 'search', maxlength: '200', placeholder: 'AI engineering, research channels…'})),
      h('label', null, 'Type', kind = h('select', null, ['video', 'channel', 'playlist'].map(x => h('option', {value: x}, x)))),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
        const name = prompt('Name this saved filter:'); if (!name || !name.trim()) return;
        const filters = {query: q.value.trim(), type: kind.value};
        try { await post('/radar/youtube/filter', {name: name.trim(), filters}); toast('Filter saved locally.'); go('radar-youtube', false); }
        catch (e) { toast(errMsg(e), true); }
      }}, 'Save filter'),
      h('button', {class: 'pc-btn pc-primary', type: 'submit'}, 'Search'));
    const results = h('div', {class: 'pc-radar-results', 'aria-live': 'polite'});
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Discover'), h('h3', null, 'Search YouTube'),
      form, h('p', {class: 'pc-small pc-muted'}, 'Search runs in the visible Ego Lite browser through Laya. Results contain only fields visible on the current page; the list is partial.'), results));
    const savedFilters = (data.filters || []).map(f => {
      const spec = f.filters || {};
      const unsupported = Object.keys(spec).filter(key => !['query', 'type'].includes(key) && spec[key] !== '' && spec[key] != null);
      const runnable = !unsupported.length && typeof spec.query === 'string' && !!spec.query.trim()
        && ['video', 'channel', 'playlist'].includes(spec.type || 'video');
      return h('div', {class: 'pc-radar-list-row'},
      h('div', null, h('strong', null, f.name), h('div', {class: 'pc-small pc-muted'}, spec.query || 'No query'),
        !runnable ? h('div', {class: 'pc-small pc-warn'}, unsupported.length
          ? 'Unavailable in the visible Ego Lite search: ' + unsupported.join(', ')
          : 'Unavailable: this saved filter has no valid visible-search query/type.') : null),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', disabled: !runnable, onclick: () => {
        if (!runnable) return;
        q.value = spec.query; kind.value = spec.type || 'video';
        form.requestSubmit();
      }}, runnable ? 'Run visible search' : 'Unavailable'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
        try { await post('/radar/youtube/filter/delete', {id: f.id}); toast('Saved filter removed.'); go('radar-youtube', false); }
        catch (e) { toast(errMsg(e), true); }
      }}, 'Remove filter'));
    });
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Saved locally'), h('h3', null, 'Saved filters'),
      savedFilters.length ? savedFilters : h('p', {class: 'pc-small pc-muted'}, 'No saved filters yet.')));
    const discoveries = (data.discoveries || []).filter(row => !row.muted);
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Channel discovery'),
      h('h3', null, discoveries.length + ' saved public search results'),
      discoveries.length > 30 ? h('p', {class: 'pc-small pc-muted'},
        'Showing the first 30 of ' + discoveries.length + ' saved discoveries.') : null,
      discoveries.length ? discoveries.slice(0, 30).map(ch => h('article', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, ch.name),
          h('div', {class: 'pc-small pc-muted'}, [ch.filter, fmtDate(ch.discovered_at), ch.incomplete ? 'partial search results' : ''].filter(Boolean).join(' · ')),
          ch.description ? h('p', {class: 'pc-small'}, ch.description) : null),
        h('div', {class: 'pc-row pc-gap'},
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/tracking', {key: ch.key, name: ch.name, tracked: true}); toast('Channel tracked in Radar.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Track'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/mute', {kind: 'channel', target: ch.key, title: ch.name, reason: 'Muted from discovery'}); toast('Muted in Radar only.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Mute in Radar'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/discovery/dismiss', {key: ch.key}); toast('Discovery removed from the local list.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Dismiss'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('channel', {target: ch.key})}, 'Open channel in Ego Lite')))) :
        h('p', {class: 'pc-small pc-muted'}, 'Save a channel-type filter and run the weekly channel discovery lane to keep a local shortlist here.')));
    const track = (data.channels || []).filter(ch => ch.tracked);
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Tracked channels'), h('h3', null, track.length + ' in Radar'),
      track.length ? track.map(ch => h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, ch.name), h('div', {class: 'pc-small pc-muted'}, (ch.handle || ch.channel_id) + (ch.group ? ' · ' + ch.group : '')),
          ...[['videos', 'Videos'], ['shorts', 'Shorts'], ['streams', 'Live']].map(([tab, label]) =>
            h('div', {class: 'pc-small pc-muted'}, (ch.last_tab_checks || {})[tab] ? 'Last ' + label + ' check ' + fmtDate(ch.last_tab_checks[tab]) : label + ' check time unknown'))),
        h('span', null, ch.muted ? pill('off', 'MUTED') : pill('ok', 'TRACKED')))) : h('p', {class: 'pc-muted'}, 'Track a channel from search or the current channel list below.')));
    if ((data.channels || []).length) wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Known and tracked channels'),
      h('div', {class: 'pc-radar-list'}, data.channels.map(ch => h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, ch.name), h('div', {class: 'pc-small pc-muted'}, ch.handle || ch.channel_id)),
        h('div', {class: 'pc-row pc-gap'},
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/tracking', {key: ch.radar_key, name: ch.name || '', tracked: !ch.tracked}); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, ch.tracked ? 'Untrack' : 'Track'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            const group = prompt('Local topic group (leave empty to clear):', ch.group || '');
            if (group === null) return;
            try { await post('/radar/youtube/group', {key: ch.radar_key, group}); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Set group'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/mute', {kind: 'channel', target: ch.radar_key, title: ch.name, reason: 'Muted from channel list'}); toast('Muted in Radar only.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, ch.muted ? 'Update mute' : 'Mute in Radar'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('bell_settings', {channel: ch.channel_id || ch.handle || ch.radar_key}, ev)}, 'Review notification bell')))))));
  }

  function syncYtLibraryButton() {
    root.querySelectorAll('[data-radar-library-read]').forEach(button => {
      button.disabled = state.radarLibraryBusy;
      button.setAttribute('aria-busy', String(state.radarLibraryBusy));
      button.textContent = state.radarLibraryBusy ? 'Reading YouTube library…' : 'Read subscriptions and playlists with Ego Lite';
    });
  }

  async function loadYtLibrary() {
    if (state.radarLibraryBusy) return;
    state.radarLibraryBusy = true;
    syncYtLibraryButton();
    const navigationEpoch = state.navigationEpoch;
    const requestId = ++state.radarLibraryRequestId;
    const current = () => state.alive && state.view === 'radar-youtube'
      && state.navigationEpoch === navigationEpoch && state.radarLibraryRequestId === requestId;
    try {
      // Laya/Ego Lite work is serialized because both tasks use the same visible browser.
      const subs = await radarApi('subscriptions', {max: 50});
      if (!current()) return;
      const playlists = await radarApi('playlists', {max: 50});
      if (!current()) return;
      state.radarLibrary = {subscriptions: subs.subscriptions || [], playlists: playlists.playlists || [],
        subscriptionsSummary: subs.summary || '', playlistsSummary: playlists.summary || '', incomplete: true};
      state.radarPlaylistItems = {};
      go('radar-youtube', false);
    } catch (e) { if (current()) toast(errMsg(e), true); }
    finally { state.radarLibraryBusy = false; syncYtLibraryButton(); }
  }

  function renderYtLibrary(wrap, data) {
    const controls = h('div', {class: 'pc-row pc-gap'},
      h('button', {class: 'pc-btn pc-primary', type: 'button', 'data-radar-library-read': '',
        disabled: state.radarLibraryBusy, 'aria-busy': String(state.radarLibraryBusy), onclick: () => loadYtLibrary()},
        state.radarLibraryBusy ? 'Reading YouTube library…' : 'Read subscriptions and playlists with Ego Lite'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('subscriptions')}, 'Manage subscriptions in Ego Lite'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('playlists')}, 'Open playlists in Ego Lite'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarRead('watch_later', {}, ev)}, 'Read visible Watch Later'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarRead('liked', {}, ev)}, 'Read visible liked videos'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarRead('history', {}, ev)}, 'Read visible watch history'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('watch_later')}, 'Watch Later ↗'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('liked')}, 'Liked videos ↗'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('history')}, 'Watch history ↗'));
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Library'), h('h3', null, 'Your YouTube library'),
      h('p', {class: 'pc-small pc-muted'}, 'All reads open YouTube in Ego Lite through Laya. Results are bounded to visible cards and marked partial. Confirm the signed-in account in Ego Lite before any native action.'), controls));
    if (!state.radarLibrary) {
      wrap.append(h('section', {class: 'pc-card'}, h('p', {class: 'pc-muted'}, 'Read the visible subscriptions and playlist pages to load a local review list.')));
      return;
    }
    const lib = state.radarLibrary;
    wrap.append(h('div', {class: 'pc-banner', role: 'note'}, 'These are visible-page results, not a complete library snapshot. Confirm the exact account and item in Ego Lite before acting.'));
    let title, description;
    const createForm = h('form', {class: 'pc-radar-create', onsubmit: async ev => {
      ev.preventDefault();
      await radarWrite('playlist_create', {title: title.value.trim(), description: description.value.trim(), privacy: 'private'}, ev);
    }},
      h('label', null, 'Private playlist name', title = h('input', {required: '', maxlength: '120'})),
      h('label', null, 'Description', description = h('textarea', {maxlength: '5000', rows: '2'})),
      h('button', {class: 'pc-btn pc-primary', type: 'submit'}, 'Review private playlist'));
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Create'), h('h3', null, 'New playlist'), createForm));
    const subscriptions = lib.subscriptions || [];
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Subscriptions'), h('h3', null, subscriptions.length + ' visible channels · partial page'),
      lib.subscriptionsSummary ? h('p', {class: 'pc-small pc-muted'}, 'Local model draft of the initial view · verify in Ego Lite: ' + lib.subscriptionsSummary) : null,
      subscriptions.length ? subscriptions.map(sub => h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, sub.title || sub.channelId || 'Channel'), h('div', {class: 'pc-small pc-muted'}, sub.channelId || 'No stable visible channel ID')),
        sub.channelId ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('unsubscribe', {channel: sub.channelId}, ev)}, 'Review unsubscribe') : null))
        : h('p', {class: 'pc-small pc-muted'}, 'No subscription cards were extracted. Manage the visible list in Ego Lite.')));
    const playlists = lib.playlists || [];
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Playlists'), h('h3', null, playlists.length + ' visible playlists · partial page'),
      lib.playlistsSummary ? h('p', {class: 'pc-small pc-muted'}, 'Local model draft of the initial view · verify in Ego Lite: ' + lib.playlistsSummary) : null,
      playlists.length ? playlists.map(pl => playlistCard(pl, playlists)) : h('p', {class: 'pc-small pc-muted'}, 'No playlist cards were extracted. Open the visible playlist library in Ego Lite.')));
  }

  function playlistCard(pl, playlists = []) {
    const card = h('article', {class: 'pc-radar-playlist'});
    const playlistId = pl.playlistId || pl.id;
    const tools = h('div', {class: 'pc-row pc-gap'},
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('open_playlist', {playlist_id: playlistId})}, 'Open in Ego Lite'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
        try {
          const detail = await radarApi('playlist_items', {playlist_id: playlistId, max: 25});
          state.radarPlaylistItems = {...(state.radarPlaylistItems || {}), [playlistId]: detail};
          go('radar-youtube', false);
        } catch (e) { toast(errMsg(e), true); }
      }}, 'Read visible contents'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
        const name = prompt('New playlist name:', pl.title || ''); if (name === null) return;
        await radarWrite('playlist_update', {playlist_id: playlistId, title: name}, ev);
      }}, 'Rename'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
        const description = prompt('Playlist description:'); if (description === null) return;
        await radarWrite('playlist_update', {playlist_id: playlistId, description}, ev);
      }}, 'Edit description'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => {
        const privacy = prompt('Set privacy to private, unlisted or public:');
        if (!privacy) return;
        if (!['private', 'unlisted', 'public'].includes(privacy)) return toast('Choose private, unlisted or public.', true);
        radarWrite('playlist_update', {playlist_id: playlistId, privacy}, ev);
      }}, 'Set privacy'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('playlist_delete', {playlist_id: playlistId}, ev)}, 'Review delete'),
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
        const input = h('input', {maxlength: '11', placeholder: '11-character YouTube ID', 'aria-label': 'Video ID'});
        const yes = await dialog({title: 'Add a video', body: h('label', null, 'Exact YouTube video ID', input),
          ok: 'Review video', cancel: 'Cancel', opener: ev.currentTarget});
        if (!yes) return;
        const videoId = input.value.trim();
        if (!/^[A-Za-z0-9_-]{11}$/.test(videoId)) return toast('Enter an exact 11-character YouTube video ID.', true);
        await radarWrite('playlist_add', {playlist_id: playlistId, video_id: videoId}, ev);
      }}, 'Review add video'));
    card.append(h('div', {class: 'pc-row pc-between'},
      h('div', null, h('h4', null, pl.title || 'Untitled playlist'),
        h('p', {class: 'pc-small pc-muted'}, (pl.items ?? 'Unknown') + ' videos · ' + (pl.privacy || 'privacy unknown') + ' · visible data only')),
      tools));
    const detail = state.radarPlaylistItems && state.radarPlaylistItems[playlistId];
    if (detail) {
      card.append(h('p', {class: 'pc-small pc-muted'}, 'Visible contents are partial; positions and playlist-item IDs are not inferred.'));
      const itemRows = (detail.items || []).slice(0, 25).map(item => {
        const videoId = item.videoId || item.id;
        const actions = h('div', {class: 'pc-row pc-gap'},
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('video', {video_id: videoId})}, 'Open video in Ego Lite'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('playlist_remove', {playlist_id: playlistId, video_id: videoId}, ev)}, 'Review remove'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('playlist_reorder', {playlist_id: playlistId, video_id: videoId, position: 'top'}, ev)}, 'Move to top'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite('playlist_reorder', {playlist_id: playlistId, video_id: videoId, position: 'bottom'}, ev)}, 'Move to bottom'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
            const destinations = playlists.filter(dest => (dest.playlistId || dest.id) !== playlistId);
            if (!destinations.length) return toast('Read or create another playlist first.', true);
            const picker = h('select', {'aria-label': 'Destination playlist'}, destinations.map(dest =>
              h('option', {value: dest.playlistId || dest.id}, (dest.title || 'Playlist') + ' · ' + (dest.playlistId || dest.id))));
            const yes = await dialog({title: 'Choose destination playlist', body: h('label', null, 'Destination', picker),
              ok: 'Review copy', cancel: 'Cancel', opener: ev.currentTarget});
            if (!yes) return;
            const destination = destinations.find(dest => (dest.playlistId || dest.id) === picker.value);
            if (destination) await radarWrite('playlist_copy', {source_playlist_id: playlistId,
              destination_playlist_id: destination.playlistId || destination.id, video_id: videoId}, ev);
          }}, 'Review copy'),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
            const destinations = playlists.filter(dest => (dest.playlistId || dest.id) !== playlistId);
            if (!destinations.length) return toast('Read or create another playlist first.', true);
            const picker = h('select', {'aria-label': 'Destination playlist'}, destinations.map(dest =>
              h('option', {value: dest.playlistId || dest.id}, (dest.title || 'Playlist') + ' · ' + (dest.playlistId || dest.id))));
            const yes = await dialog({title: 'Choose destination playlist', body: h('label', null, 'Destination', picker),
              ok: 'Review move', cancel: 'Cancel', opener: ev.currentTarget});
            if (!yes) return;
            const destination = destinations.find(dest => (dest.playlistId || dest.id) === picker.value);
            if (destination) await radarWrite('playlist_move', {source_playlist_id: playlistId,
              destination_playlist_id: destination.playlistId || destination.id, video_id: videoId}, ev);
          }}, 'Review move'));
        return h('div', {class: 'pc-radar-list-row'},
          h('div', null, h('strong', null, item.title || videoId), h('div', {class: 'pc-small pc-muted'}, videoId || 'Video ID unavailable')),
          actions);
      });
      if (itemRows.length) card.append(...itemRows);
      else card.append(h('p', {class: 'pc-small pc-muted'}, 'No video cards were extracted from this visible page.'));
    }
    return card;
  }

  function renderYtReview(wrap, data) {
    const card = h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Review changes'),
      h('h3', null, 'Radar mutes and YouTube feedback'),
      h('p', {class: 'pc-small'}, 'Radar mutes are local. YouTube changes are opened in Ego Lite for your final native action; saved statuses distinguish pending handoffs from owner-reported completion.'));
    const native = data.native_transactions || [];
    if (native.length) {
      card.append(h('h4', null, 'Unresolved automated changes'));
      for (const item of native) {
        card.append(h('div', {class: 'pc-radar-list-row'},
          h('div', null, h('strong', null, item.target_label || item.target || 'YouTube target'),
            h('div', {class: 'pc-small pc-muted'}, [item.action, item.account, item.status].filter(Boolean).join(' · ')),
            h('div', {class: 'pc-small'}, item.status === 'partial'
              ? 'The copy is verified and the source remains. Continue only after reviewing the exact move.' : item.status === 'executing'
              ? 'The action is still running or was interrupted. Do not repeat it.'
              : 'The outcome is uncertain. Rechecking only reads YouTube; it will not repeat the change.')),
          ['uncertain', 'executing'].includes(item.status) && item.recoverable ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try {
              const result = await post('/radar/youtube/native-reconcile', {id: item.id});
              toast(result.status === 'verified' ? 'The proposed state was verified.' : result.status === 'partial' ? 'The copy is verified and the source remains. Review the move to continue.' : 'The original state was verified. Create a new preview to try again.');
              go('radar-youtube', false);
            } catch (e) { toast(errMsg(e), true); }
          }}, 'Recheck in Ego Lite') : null,
          item.status === 'partial' && item.action === 'playlist_move' && item.digest ? h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: async ev => {
            if (state.radarWriteBusy) return;
            const body = h('div', null,
              h('p', null, 'Radar will recheck both playlists and remove the source item only if the destination copy still matches.'),
              h('pre', null, 'Account: ' + item.account + '\nSource: ' + item.source_label + ' · ' + item.source_id + '\nDestination: ' + item.target_label + ' · ' + item.target + '\nVideo: ' + item.video_id));
            const yes = await dialog({title: 'Continue playlist move', body, ok: 'Continue move', cancel: 'Keep both copies', danger: true, opener: ev.currentTarget});
            if (!yes || !state.alive || state.view !== 'radar-youtube') return;
            state.radarWriteBusy = true;
            try {
              const result = await post('/radar/youtube/native-continue', {id: item.id, digest: item.digest});
              toast(result.status === 'verified' ? 'Video move verified after reload.' : result.status === 'partial' ? 'The copy remains; the source was not removed.' : 'The outcome is uncertain. Recheck before another write.', result.status !== 'verified');
              go('radar-youtube', false);
            } catch (e) { toast(errMsg(e), true); }
            finally { state.radarWriteBusy = false; }
          }}, 'Review and continue move') : null,
          item.status === 'partial' && item.action === 'playlist_move' && item.digest ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
            const body = h('p', null, 'Recheck both playlists and close this move while keeping video ' + item.video_id + ' in both. No source item will be removed.');
            if (!await dialog({title: 'Keep both copies?', body, ok: 'Keep both copies', cancel: 'Cancel', opener: ev.currentTarget})) return;
            try {
              await post('/radar/youtube/native-keep-copy', {id: item.id, digest: item.digest});
              toast('Both copies verified; the move was closed.'); go('radar-youtube', false);
            } catch (e) { toast(errMsg(e), true); }
          }}, 'Keep both copies') : null));
      }
    }
    const activeMutes = (data.mutes || []).filter(m => m.active);
    if (activeMutes.length) {
      for (const m of activeMutes) card.append(h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, m.title || m.key), h('div', {class: 'pc-small pc-muted'}, m.kind + ' · Radar only')),
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
          try { await post('/radar/youtube/unmute', {kind: m.kind, target: m.key}); go('radar-youtube', false); }
          catch (e) { toast(errMsg(e), true); }
        }}, 'Unmute')));
    } else card.append(h('p', {class: 'pc-muted'}, 'No active Radar mutes.'));
    for (const r of (data.review || [])) {
      const actions = h('div', {class: 'pc-row pc-gap'},
        r.status === 'proposed' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: ev => radarWrite(
          r.kind === 'video' ? 'not_interested' : 'dont_recommend_channel',
          r.kind === 'video' ? {target: r.target} : {channel: r.target}, ev)}, 'Review exact action in Ego Lite') : null,
        r.status === 'proposed' ? h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: async () => {
          try { await post('/radar/youtube/feedback', {kind: r.kind, target: r.target, action: r.action, proposed: false}); toast('Recorded as owner-reported; Radar did not verify the account change.'); go('radar-youtube', false); }
          catch (e) { toast(errMsg(e), true); }
        }}, 'Mark owner-reported') : pill('manual', 'OWNER REPORTED'));
      card.append(h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, r.action.replaceAll('_', ' ')), h('div', {class: 'pc-small pc-muted'}, r.kind + ' · ' + r.target + ' · ' + r.status)), actions));
    }
    const accountActions = data.account_actions || [];
    card.append(h('h3', null, 'YouTube account actions'));
    if (!accountActions.length) card.append(h('p', {class: 'pc-small pc-muted'}, 'No account-action handoffs are waiting for review.'));
    for (const item of accountActions.slice(0, 100)) {
      const moving = item.action === 'playlist_move';
      const stage = item.move_stage || 'awaiting_copy';
      const moveStep = stage === 'awaiting_copy' ? ['copy_reported', 'I copied the video', 'Confirm you copied the exact video to the destination playlist in the correct YouTube account.'] :
        stage === 'copy_reported' ? ['destination_reported', 'I checked the destination', 'Confirm you opened the destination playlist in the correct account and verified the exact video is present. Keep the source item until this check is complete.'] :
        ['owner_reported', 'I removed the source item', 'Confirm you checked the correct account and both playlists, and removed the exact source item only after verifying the destination copy.'];
      const report = async (status) => {
        try { await post('/radar/youtube/action/review', {id: item.id, status}); toast('Saved as owner-reported; Radar did not perform or verify the change.'); go('radar-youtube', false); }
        catch (e) { toast(errMsg(e), true); }
      };
      const actions = h('div', {class: 'pc-row pc-gap'},
        h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('open_saved_target', {target_url: item.target_url})}, 'Open exact target in Ego Lite'),
        moving && /^[A-Za-z0-9_-]{2,64}$/.test(item.proposed?.destination_playlist_id || '') ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('open_playlist', {playlist_id: item.proposed.destination_playlist_id})}, 'Open destination in Ego Lite') : null,
        item.status === 'pending' ? h('button', {class: 'pc-btn pc-primary', type: 'button', onclick: () => {
          if (!moving || window.confirm(moveStep[2])) report(moving ? moveStep[0] : 'owner_reported');
        }}, moving ? moveStep[1] : 'Mark owner-reported') : null,
        item.status === 'pending' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
          if (!moving || stage === 'awaiting_copy' || window.confirm('Stop this review? Any changes you already made remain on YouTube.')) await report('skipped');
        }}, moving ? 'Stop review' : 'Mark not done') : pill(item.status === 'owner_reported' ? 'manual' : 'info', item.status.replaceAll('_', ' ')));
      card.append(h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, item.action.replaceAll('_', ' ')),
          h('div', {class: 'pc-small pc-muted'}, item.target_url),
          h('pre', {class: 'pc-small'}, JSON.stringify(item.proposed || {}, null, 2)),
          moving ? h('div', {class: 'pc-small'}, 'Move progress (owner-reported, not verified by Radar): ' + stage.replaceAll('_', ' ')) : null,
          h('div', {class: 'pc-small pc-muted'}, item.status + ' · ' + fmtDate(item.updated_at))), actions));
    }
    const uploads = data.upload_alerts || [];
    card.append(h('h3', null, 'Upload alerts'),
      ...(uploads.length ? uploads.map(item => h('div', {class: 'pc-radar-list-row'},
        h('div', null, h('strong', null, item.title || item.video_id),
          h('div', {class: 'pc-small pc-muted'}, [item.channel_id, item.published_at, item.status].filter(Boolean).join(' · ')),
          item.status === 'candidate' ? h('div', {class: 'pc-small'}, 'Freshness is unverified; no notification was queued.' + (item.observed_age ? ' Visible metadata: ' + item.observed_age : '')) : null,
          item.notification_status === 'uncertain' ? h('div', {class: 'pc-small'}, 'Notification delivery is unconfirmed. Check your notifications before choosing whether to retry.') : null,
          ...(item.highlights || []).slice(0, 3).map(line => h('div', {class: 'pc-small'}, line))),
        h('div', {class: 'pc-row pc-gap'},
          item.notification_status === 'uncertain' && item.status === 'new' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/upload/review', {video_id: item.video_id, status: 'notification_confirmed'}); toast('Delivery marked as confirmed.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'I received the notification') : null,
          item.notification_status === 'uncertain' && item.status === 'new' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
            if (!await dialog({title: 'Retry notification?', body: h('p', null, 'Delivery is unconfirmed. Retrying may send a duplicate if the first notification arrived.'),
              ok: 'Queue retry', cancel: 'Keep for review', opener: ev.currentTarget})) return;
            try { await post('/radar/youtube/upload/review', {video_id: item.video_id, status: 'notification_retry'}); toast('Notification queued for the next upload check.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Retry notification') : null,
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('video', {video_id: item.video_id})}, 'Open video in Ego Lite'),
          item.status === 'candidate' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/upload/review', {video_id: item.video_id, status: 'new'}); toast('Notification queued for the next upload check.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Queue notification') : null,
          item.status === 'new' || item.status === 'candidate' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try { await post('/radar/youtube/upload/review', {video_id: item.video_id, status: 'reviewed'}); toast('Upload alert reviewed.'); go('radar-youtube', false); }
            catch (e) { toast(errMsg(e), true); }
          }}, 'Mark reviewed') : null,
          item.status !== 'muted' ? h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try {
              await post('/radar/youtube/upload/review', {video_id: item.video_id, status: 'muted'});
              toast('Upload muted in Radar only.'); go('radar-youtube', false);
            } catch (e) { toast(errMsg(e), true); }
          }}, 'Mute in Radar') : h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
            try {
              await post('/radar/youtube/upload/review', {video_id: item.video_id, status: 'new'});
              toast('Upload restored to Radar.'); go('radar-youtube', false);
            } catch (e) { toast(errMsg(e), true); }
          }}, 'Restore')))) : [h('p', {class: 'pc-small pc-muted'}, 'No saved upload alerts yet.')]));
    const propose = h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async () => {
      const target = (prompt('Exact YouTube video ID or channel ID to review:') || '').trim(); if (!target) return;
      const kind = /^UC[A-Za-z0-9_-]{22}$/.test(target) || /^@[A-Za-z0-9._-]{3,30}$/.test(target) ? 'channel' : 'video';
      const action = kind === 'channel' ? 'dont_recommend_channel' : 'not_interested';
      try { await post('/radar/youtube/feedback', {kind, target, action, proposed: true}); toast('Recommendation action added to review.'); go('radar-youtube', false); }
      catch (e) { toast(errMsg(e), true); }
    }}, 'Propose recommendation cleanup');
    card.append(h('div', {class: 'pc-row pc-gap', style: 'margin-top:12px'}, propose,
      h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: () => radarOpen('history')}, 'Open YouTube history in Ego Lite')),
      h('p', {class: 'pc-small pc-muted'}, 'For a transcript, open a video and use YouTube’s Show transcript control. Radar does not download captions automatically; scheduled processing is limited to authorized or user-supplied transcript files.'));
    wrap.append(card);
    const matrix = data.capabilities || [];
    const matrixRows = matrix.map(m => h('tr', null,
      h('td', null, m.area + ' · ' + m.id), h('td', {class: 'pc-small'}, m.route),
      h('td', {class: 'pc-small'}, m.undo)));
    const table = h('table', null,
      h('thead', null, h('tr', null, ['Control', 'Route', 'Status', 'Undo / limit'].map(x => h('th', null, x)))),
      h('tbody', null, matrixRows));
    wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Capability matrix'), h('h3', null, matrix.length + ' controls and limits'), h('div', {class: 'pc-tablecard'}, table)));
  }

  VIEWS['radar-people'] = el => {
    el.append(...header('Personal Crew Radar · People to connect', 'A short, sourced shortlist across applied AI peers, career contacts and research collaborators. You review each person; invitations stay in LinkedIn for you to send.'));
    load(el, '/radar/people', d => {
      const wrap = h('div', {class: 'pc-radar-wrap'});
      wrap.append(radarJobsCard(d.jobs));
      wrap.append(h('div', {class: 'pc-card pc-radar-note'}, h('strong', null, 'Public sources only. '), d.policy,
        h('p', {class: 'pc-small pc-muted'}, 'Maximum six new recommendations per week. A supplied profile link is marked unverified until you open it.')));
      if (d.queued_proposals && d.queued_proposals.status === 'pending') wrap.append(h('div', {class: 'pc-banner', role: 'note'},
        d.queued_proposals.count + (d.queued_proposals.count === 1 ? ' proposal' : ' proposals') + ' queued privately. They can be imported when the weekly limit allows and the networking lane runs. Check its schedule and review status above.'));
      else if (d.queued_proposals && d.queued_proposals.status === 'unavailable') wrap.append(h('div', {class: 'pc-banner', role: 'note'},
        'The private proposal queue could not be read. Review the networking lane before running it.'));
      const candidates = d.candidates || [];
      const fresh = candidates.filter(c => c.decision === 'new');
      if (!fresh.length) wrap.append(h('div', {class: 'pc-state'}, h('p', null, 'No new candidates are waiting for review.'),
        h('p', {class: 'pc-small'}, 'The public-source discovery lane is staged; its weekly schedule remains paused until one manual run is reviewed. Saved decisions remain in Radar memory.')));
      const labels = {applied_ai_peer: 'Applied AI peer', career_contact: 'Career contact', research_collaborator: 'Research collaborator'};
      for (const person of candidates) wrap.append(h('article', {class: 'pc-card pc-radar-person'},
        h('div', {class: 'pc-row pc-between'}, h('div', null, h('div', {class: 'pc-kicker'}, labels[person.category] || person.category), h('h3', null, person.name), person.topic ? h('div', {class: 'pc-small pc-muted'}, 'Laya topic · ' + person.topic) : null), pill(person.decision === 'new' ? 'info' : 'ok', (person.decision || 'new').replaceAll('_', ' '))),
        h('p', null, person.bio_is_legacy_draft ? h('strong', null, 'Earlier local model draft · verify source: ') : null, person.mini_bio), person.local_summary_draft ? h('p', null, h('strong', null, 'Local model draft · verify source: '), person.local_summary_draft) : null, h('p', null, h('strong', null, 'Why this fits: '), person.fit),
        (person.possible_duplicates || []).length ? h('p', {class: 'pc-small pc-muted'},
          'Possible duplicate: ', person.possible_duplicates.map(other => other.name + ' (' + other.decision.replaceAll('_', ' ') + ')').join(', '),
          '. Check the source and each decision; records have not been merged.') : null,
        person.starter ? h('p', null, h('strong', null, 'Conversation starter: '), person.starter) : null,
        h('p', {class: 'pc-small pc-muted'}, person.source_note || 'Source'),
        h('div', {class: 'pc-row pc-gap'},
          h('a', {class: 'pc-btn pc-ghost', href: person.source_url, target: '_blank', rel: 'noopener noreferrer'}, 'Source ↗'),
          person.profile_url ? h('a', {class: 'pc-btn pc-ghost', href: person.profile_url, target: '_blank', rel: 'noopener noreferrer'}, 'Open profile · verify ↗') : null,
          person.public_identity_url ? h('a', {class: 'pc-btn pc-ghost', href: person.public_identity_url, target: '_blank', rel: 'noopener noreferrer'}, 'Open GitHub profile · verify ↗') : null,
          ...(['saved', 'skipped', 'already_connected'].includes(person.decision) ? [] : [
            ['saved', 'Save'], ['skipped', 'Skip'], ['already_connected', 'Already connected']].map(([decision, label]) => h('button', {class: 'pc-btn ' + (decision === 'saved' ? 'pc-primary' : 'pc-ghost'), type: 'button', onclick: async () => {
              try { await post('/radar/people/decision', {id: person.id, decision}); toast('Review decision saved.'); go('radar-people', false); }
              catch (e) { toast(errMsg(e), true); }
            }}, label))))));
      const saved = d.saved || [];
      wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Saved'),
        h('h3', null, saved.length + ' saved people'),
        saved.length ? saved.map(person => h('article', {class: 'pc-radar-person'},
          h('div', {class: 'pc-row pc-between'}, h('div', null,
            h('div', {class: 'pc-kicker'}, labels[person.category] || person.category), h('h4', null, person.name), person.topic ? h('div', {class: 'pc-small pc-muted'}, 'Laya topic · ' + person.topic) : null), pill('ok', 'SAVED')),
          h('p', null, person.bio_is_legacy_draft ? h('strong', null, 'Earlier local model draft · verify source: ') : null, person.mini_bio), person.local_summary_draft ? h('p', null, h('strong', null, 'Local model draft · verify source: '), person.local_summary_draft) : null, h('p', null, h('strong', null, 'Why this fits: '), person.fit),
          person.starter ? h('p', null, h('strong', null, 'Conversation starter: '), person.starter) : null,
          h('p', {class: 'pc-small pc-muted'}, person.source_note || 'Source'),
          h('a', {class: 'pc-btn pc-ghost', href: person.source_url, target: '_blank', rel: 'noopener noreferrer'}, 'Source ↗'),
          person.profile_url ? h('a', {class: 'pc-btn pc-ghost', href: person.profile_url, target: '_blank', rel: 'noopener noreferrer'}, 'Open profile · verify ↗') : null,
          person.public_identity_url ? h('a', {class: 'pc-btn pc-ghost', href: person.public_identity_url, target: '_blank', rel: 'noopener noreferrer'}, 'Open GitHub profile · verify ↗') : null)) :
          h('p', {class: 'pc-small pc-muted'}, 'People you save will stay here across weekly runs.')));
      const resolved = d.resolved || [];
      wrap.append(h('section', {class: 'pc-card'}, h('div', {class: 'pc-kicker'}, 'Resolved'),
        h('h3', null, resolved.length + ' resolved people'),
        resolved.length ? resolved.map(person => h('article', {class: 'pc-row pc-between pc-radar-person'},
          h('div', null, h('strong', null, person.name), h('p', {class: 'pc-small pc-muted'}, (person.decision || '').replaceAll('_', ' '))),
          h('button', {class: 'pc-btn pc-ghost', type: 'button', onclick: async ev => {
            const button = ev.currentTarget;
            button.disabled = true;
            try { await post('/radar/people/archive', {ids: [person.id]}); toast('Resolved card archived privately.'); go('radar-people', false); }
            catch (e) { toast(errMsg(e), true); button.disabled = false; }
          }}, 'Archive'))) : h('p', {class: 'pc-small pc-muted'}, 'Skipped and already-connected decisions stay here until you archive them.'),
        h('p', {class: 'pc-small pc-muted'}, (d.archived_count || 0) + ' archived records remain in private Radar memory.')));
      return wrap;
    }, 'networking candidates');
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
