/** Full-screen preview of a course's built Study_Guide.html, with a save-to-device copy.
 *
 * The guide is a single self-contained page: inline CSS and JS, its own CSP, no network
 * requests. It is therefore rendered in a frame from a Blob URL built out of exactly the
 * bytes the backend served, so the guide's own interactivity (theme, reading width, diagram
 * zoom) works as it does when the file is opened on its own.
 *
 * Nothing here rewrites the guide: the app reads the file and hands back a copy, the frame
 * renders that copy, and "Save to device" writes the same bytes to the browser's downloads.
 * `sanitize()` is deliberately NOT used — it strips iframe/script/img by design and is for
 * server-returned prose fragments, not for this document.
 */
import {h, button} from './dom.mjs';
import {paths, friendlyError} from './api.mjs';

const STYLE_ID = 'lh-guide-styles';
const DOCK_WIDTH_KEY = 'learning-hub:guide-dock-width:v1';
const DOCK_MIN = 320;
const DOCK_MAX = 980;
const DOCK_DEFAULT = 520;

const CSS = `
.lh-app dialog.lh-guide-dialog{width:100vw;max-width:100vw;height:100svh;max-height:100svh;margin:0;border:0;border-radius:0;padding:0;}
.lh-app .lh-guide-dialog .lh-dlg-body{width:100%;height:100%;margin:0;padding:0;display:grid;grid-template-rows:auto minmax(0,1fr);overflow:hidden;}
.lh-app .lh-guide-dialog .lh-dlg-body>h2{margin:0;padding:10px 14px;font-size:16px;line-height:1.3;border-bottom:1px solid var(--lh-border);background:var(--lh-card);}
.lh-app .lh-guide-wrap{display:grid;grid-template-rows:auto minmax(0,1fr);min-height:0;}
.lh-app .lh-guide-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:8px 12px;border-bottom:1px solid var(--lh-border);background:var(--lh-card);}
.lh-app .lh-guide-meta{min-width:0;font-size:13px;color:var(--lh-muted);}
.lh-app .lh-guide-meta strong{color:var(--lh-text);font-weight:600;}
.lh-app .lh-guide-actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center;}
.lh-app .lh-guide-frame-host{position:relative;min-height:0;background:var(--lh-bg);}
.lh-app .lh-guide-frame{position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff;}
.lh-app .lh-guide-status{margin:0;padding:28px 18px;text-align:center;color:var(--lh-muted);font-size:14px;}
.lh-app .lh-guide-status.lh-tone-danger{color:var(--lh-danger);}
.lh-app .lh-study[data-guide-open="true"]{grid-template-columns:minmax(0,1fr) var(--lh-guide-dock-w,520px);align-items:start;}
.lh-app .lh-study[data-guide-open="true"]>.lh-study-side{grid-column:1 / -1;position:static;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));}
.lh-app .lh-guide-dock{position:sticky;top:12px;display:grid;grid-template-rows:auto minmax(0,1fr);height:min(84svh,860px);min-height:420px;padding:0;overflow:hidden;border:1px solid var(--lh-border);border-radius:var(--lh-r-card);background:var(--lh-card);box-shadow:var(--lh-shadow);}
.lh-app .lh-guide-dock[data-resizing="true"] .lh-guide-frame{pointer-events:none;}
.lh-app .lh-guide-resizer{position:absolute;left:0;top:0;bottom:0;width:10px;cursor:col-resize;z-index:5;touch-action:none;background:transparent;transition:background .15s;}
.lh-app .lh-guide-resizer::after{content:"";position:absolute;left:3px;top:50%;transform:translateY(-50%);width:3px;height:42px;border-radius:3px;background:var(--lh-border);transition:background .15s;}
.lh-app .lh-guide-resizer:hover::after,.lh-app .lh-guide-resizer:focus-visible::after,.lh-app .lh-guide-dock[data-resizing="true"] .lh-guide-resizer::after{background:var(--lh-accent);}
.lh-app .lh-guide-dock .lh-guide-bar{padding:10px 12px 10px 16px;}
.lh-app .lh-guide-dock .lh-btn{min-height:32px;padding:5px 9px;font-size:11px;}
@container (max-width:980px){
  .lh-app .lh-study[data-guide-open="true"]{grid-template-columns:minmax(0,1fr);}
  .lh-app .lh-guide-dock{position:static;height:min(76svh,680px);}
  .lh-app .lh-guide-resizer{display:none;}
}
@media (max-width:620px){
  .lh-app .lh-guide-dialog .lh-dlg-body>h2{padding:8px 12px;font-size:15px;}
  .lh-app .lh-guide-bar{padding:6px 10px;}
  .lh-app .lh-guide-meta{font-size:12px;}
}
`;

/** Inject the guide stylesheet once per document (constructable sheet, else a <style>). */
export function ensureStyles(doc = document) {
  if (doc.getElementById(STYLE_ID)) return;
  const style = doc.createElement('style');
  style.id = STYLE_ID;
  style.textContent = CSS;
  doc.head.appendChild(style);
}

/** A frame-ready URL for *text*; the caller revokes it when its viewer goes away. */
function htmlUrl(win, text) {
  return win.URL.createObjectURL(new win.Blob([text], {type: 'text/html;charset=utf-8'}));
}

/** Hand *text* to the browser as a download named *filename*. No clipboard, no upload. */
function saveText(win, text, filename) {
  const doc = win.document;
  const url = htmlUrl(win, text);
  const link = doc.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  link.rel = 'noopener';
  link.style.display = 'none';
  doc.body.appendChild(link);
  link.click();
  link.remove();
  win.setTimeout(() => win.URL.revokeObjectURL(url), 30000);
}

/** A compact size label for the guide bar ("1.2 MB"). */
function sizeLabel(bytes) {
  const n = Number(bytes) || 0;
  if (n >= 1048576) return `${(n / 1048576).toFixed(1)} MB`;
  if (n >= 1024) return `${Math.round(n / 1024)} KB`;
  return `${n} bytes`;
}

const flatText = v => String(v ?? '').replace(/\s+/g, ' ').trim();
const normTitle = v => flatText(v).replace(/^\d+(?:\.\d+)*[.)]?\s*/, '').toLowerCase();

export function normalizeSectionSpec(sec) {
  if (!sec) return null;
  if (typeof sec === 'string') {
    const raw = sec.trim().replace(/^#/, '');
    if (!raw) return null;
    const numMatch = raw.match(/^s-(\d+)-(\d+(?:-\d+)*)$/i) || raw.match(/^sec-(\d+)-(\d+(?:-\d+)*)$/i);
    return {
      id: raw,
      number: numMatch ? `${numMatch[1]}.${numMatch[2].replace(/-/g, '.')}` : '',
      title: '',
      unitId: '',
      unitTitle: '',
      targetId: '',
    };
  }
  if (typeof sec !== 'object') return null;
  const id = flatText(sec.id || sec.sectionId || '').replace(/^#/, '');
  let number = flatText(sec.number || '');
  if (!number && id) {
    const m = id.match(/^s-(\d+)-(\d+(?:-\d+)*)$/i) || id.match(/^sec-(\d+)-(\d+(?:-\d+)*)$/i);
    if (m) number = `${m[1]}.${m[2].replace(/-/g, '.')}`;
  }
  const title = flatText(sec.title || '');
  if (!number && title) {
    const tm = title.match(/^(\d+(?:\.\d+)+)\b/);
    if (tm) number = tm[1];
  }
  return {
    id,
    number,
    title,
    unitId: flatText(sec.unitId || '').replace(/^#/, ''),
    unitTitle: flatText(sec.unitTitle || ''),
    targetId: flatText(sec.targetId || '').replace(/^#/, ''),
  };
}

function findGuideTarget(doc, spec) {
  if (!doc || !spec) return null;
  const candidates = [];
  if (spec.id) {
    candidates.push(spec.id);
    if (/^sec-/i.test(spec.id)) candidates.push(spec.id.replace(/^sec-/i, 's-'));
  }
  if (spec.number) {
    const sId = `s-${spec.number.replace(/\./g, '-')}`;
    if (!candidates.includes(sId)) candidates.push(sId);
  }
  for (const cid of candidates) {
    const byId = doc.getElementById(cid);
    if (byId) return byId;
  }
  if (spec.number) {
    for (const a of doc.querySelectorAll('#toc a.tl')) {
      const tn = flatText(a.querySelector('.tn')?.textContent || '');
      if (tn && tn === spec.number) {
        const sid = (a.getAttribute('data-sid') || a.getAttribute('href') || '').replace(/^#/, '');
        const hit = sid ? doc.getElementById(sid) : null;
        if (hit) return hit;
      }
    }
    for (const lesson of doc.querySelectorAll('article.lesson')) {
      const num = flatText(lesson.querySelector('.lh .num')?.textContent || '');
      if (num && num === spec.number) return lesson;
    }
  }
  if (spec.title) {
    const want = normTitle(spec.title);
    if (want) {
      for (const a of doc.querySelectorAll('#toc a.tl')) {
        const tt = normTitle(a.querySelector('.tt')?.textContent || a.textContent || '');
        if (tt && (tt === want || tt.includes(want) || want.includes(tt))) {
          const sid = (a.getAttribute('data-sid') || a.getAttribute('href') || '').replace(/^#/, '');
          const hit = sid ? doc.getElementById(sid) : null;
          if (hit) return hit;
        }
      }
      for (const el of doc.querySelectorAll('article.lesson, section.unit, section[id], article[id]')) {
        const heading = normTitle(
          el.querySelector('.lh .ttl, .lh h3, .uh h2, h2, h3')?.textContent || ''
        );
        if (heading && (heading === want || heading.includes(want) || want.includes(heading))) {
          return el;
        }
      }
    }
  }
  if (spec.unitId) {
    const uCandidates = [spec.unitId];
    const um = spec.unitId.match(/(\d+)$/);
    if (um) uCandidates.push(`u${um[1]}`);
    for (const uid of uCandidates) {
      const uEl = doc.getElementById(uid);
      if (uEl) return uEl;
    }
  }
  return null;
}

/**
 * Scroll a Study Guide iframe to the section described by *sec*, opening any collapsed
 * ancestor <details> and syncing the guide's own table-of-contents highlight.
 */
export function scrollFrameToSection(frame, sec) {
  const spec = normalizeSectionSpec(sec);
  if (!frame || !spec) return false;
  let doc = null, fwin = null;
  try {
    doc = frame.contentDocument;
    fwin = frame.contentWindow;
  } catch { return false; }
  if (!doc || !doc.body) return false;

  const specificEl = spec.targetId ? doc.getElementById(spec.targetId) : null;
  const sectionEl = findGuideTarget(doc, spec) || (specificEl ? specificEl.closest('article.lesson, section.unit') : null);
  const scrollEl = specificEl || sectionEl;
  if (!scrollEl) return false;

  // Ensure any collapsed <details> ancestors are open so the target can be seen.
  let cur = scrollEl;
  while (cur && cur !== doc.body) {
    if (cur.tagName === 'DETAILS' && !cur.open) cur.open = true;
    cur = cur.parentElement;
  }

  const lessonEl = sectionEl || scrollEl.closest('article.lesson, section.unit') || scrollEl;
  const activeId = lessonEl.id || scrollEl.id || spec.id || '';

  for (const prev of doc.querySelectorAll('[data-lh-active-section]')) {
    if (prev !== lessonEl) delete prev.dataset.lhActiveSection;
  }
  if (lessonEl.dataset) lessonEl.dataset.lhActiveSection = 'true';
  frame.dataset.activeSection = activeId;

  // Synchronize Study_Guide.html's own TOC drawer (#toc) if present.
  if (activeId) {
    for (const a of doc.querySelectorAll('#toc a.tl')) {
      const sid = (a.getAttribute('data-sid') || a.getAttribute('href') || '').replace(/^#/, '');
      if (sid === activeId) {
        a.setAttribute('aria-current', 'location');
        const tu = a.closest('li.tu');
        if (tu) {
          tu.classList.add('open');
          const tog = tu.querySelector('.tu-tog');
          if (tog) tog.setAttribute('aria-expanded', 'true');
        }
      } else {
        a.removeAttribute('aria-current');
      }
    }
  }

  try {
    const bar = doc.querySelector('.bar');
    const barH = (bar && typeof bar.getBoundingClientRect === 'function' && bar.getBoundingClientRect().height) || 52;
    const offset = barH + 12;
    const rect = typeof scrollEl.getBoundingClientRect === 'function' ? scrollEl.getBoundingClientRect() : null;
    if (fwin && typeof fwin.scrollTo === 'function' && rect && (rect.width > 0 || rect.height > 0 || rect.top !== 0)) {
      const currentY = fwin.scrollY ?? fwin.pageYOffset ?? doc.documentElement?.scrollTop ?? 0;
      fwin.scrollTo({top: Math.max(0, Math.round(currentY + rect.top - offset)), behavior: 'auto'});
    } else if (typeof scrollEl.scrollIntoView === 'function') {
      scrollEl.scrollIntoView({block: 'start'});
    }
  } catch { /* ignore scroll errors in headless environments */ }
  return true;
}

function bindFrameNavigation(frame, initialSection, onSelectSection) {
  if (!frame) return;
  frame.addEventListener('load', () => {
    const pending = frame._lhTargetSection || initialSection;
    if (pending) scrollFrameToSection(frame, pending);
    let doc = null;
    try { doc = frame.contentDocument; } catch { doc = null; }
    if (!doc || typeof onSelectSection !== 'function') return;
    doc.addEventListener('click', e => {
      const a = e.target?.closest?.('a[href^="#"]');
      if (!a) return;
      const rawId = (a.getAttribute('data-sid') || a.getAttribute('href') || '').replace(/^#/, '').trim();
      const ref = a.getAttribute('data-ref') || '';
      if (!rawId && !ref) return;
      const target = rawId ? doc.getElementById(rawId) : null;
      const lesson = (target?.closest?.('article.lesson')) || (target?.matches?.('article.lesson') ? target : null);
      const unit = (target?.closest?.('section.unit')) || (target?.matches?.('section.unit') ? target : null);
      const number = flatText(
        a.querySelector?.('.tn')?.textContent
        || lesson?.querySelector?.('.lh .num')?.textContent
        || ''
      );
      const title = flatText(
        a.querySelector?.('.tt')?.textContent
        || lesson?.querySelector?.('.lh .ttl')?.textContent
        || ''
      );
      const sectionId = lesson?.id || (/^s-/i.test(rawId) ? rawId : '');
      const unitId = unit?.id || a.closest?.('li.tu')?.getAttribute?.('data-unit') || (/^u\d+/i.test(rawId) ? rawId : '');
      if (sectionId || number || title || ref || unitId) {
        onSelectSection({id: sectionId || rawId, number, title, ref, unitId});
      }
    });
  });
}

/**
 * Open the full-screen study-guide preview for *courseId*.
 *
 * Resolves when the learner closes the dialog. A missing or refused guide is reported inline
 * (with the server's own sentence) and never rendered as an empty frame.
 */
export async function openGuide(ctx, courseId, {win = window, title = 'Study guide', label = '', section = null, onDock = null, onSelectSection = null} = {}) {
  const {api, toast} = ctx;
  ensureStyles(win.document);

  const status = h('p', {class: 'lh-guide-status', attrs: {role: 'status', 'aria-live': 'polite'},
    dataset: {part: 'guide-status'}, text: 'Loading the study guide…'});
  const host = h('div', {class: 'lh-guide-frame-host', dataset: {part: 'guide-frame'}}, status);
  const meta = h('span', {class: 'lh-guide-meta', dataset: {part: 'guide-meta'}});
  const save = button('Save to device', {icon: 'file', onClick: () => onSave()});
  save.disabled = true;
  const dock = typeof onDock === 'function'
    ? button('Side panel', {icon: 'layers', title: 'Move the study guide into a resizable side panel beside your Study view',
        onClick: () => { if (handle) handle.close('dock'); onDock(); }})
    : null;
  const close = button('Close', {onClick: () => handle && handle.close(null)});
  const bar = h('div', {class: 'lh-guide-bar'}, meta, h('div', {class: 'lh-guide-actions'}, save, dock, close));
  const wrap = h('div', {class: 'lh-guide-wrap'}, bar, host);

  let handle = null, text = '', filename = '', url = '', closed = false;
  handle = ctx.dialog({title, className: 'lh-guide-dialog', body: () => wrap,
    initialFocus: '.lh-guide-actions .lh-btn'});

  function onSave() {
    if (!text) return;
    try {
      saveText(win, text, filename || 'Study_Guide.html');
      toast('Study guide saved to your downloads');
    } catch {
      toast('This browser would not start the download');
    }
  }

  handle.done.then(() => {
    closed = true;
    if (url) { try { win.URL.revokeObjectURL(url); } catch { /* already gone */ } url = ''; }
  });

  try {
    const data = await api.get(paths.guide(courseId));
    if (closed) return handle.done;
    if (!data || typeof data.html !== 'string' || !data.html) {
      throw new Error('The study guide came back empty');
    }
    text = data.html;
    filename = typeof data.filename === 'string' && data.filename ? data.filename : 'Study_Guide.html';
    // The visible line names the course, never the internal id or file name: ids stay in
    // URLs and data attributes (cf. the reader's own rule).
    meta.replaceChildren(h('strong', {text: label || 'Full study guide'}), ` — ${sizeLabel(data.bytes)}`,
      data.guide === 'published' ? ' · published copy' : ' · built copy');
    save.disabled = false;
    url = htmlUrl(win, text);
    const frame = h('iframe', {class: 'lh-guide-frame', dataset: {part: 'guide-frame-body'},
      attrs: {src: url, title: `${title} for ${courseId}`, referrerpolicy: 'no-referrer'}});
    frame._lhTargetSection = normalizeSectionSpec(section);
    bindFrameNavigation(frame, frame._lhTargetSection, onSelectSection);
    host.replaceChildren(frame);
  } catch (err) {
    if (closed) return handle.done;
    status.classList.add('lh-tone-danger');
    status.textContent = friendlyError(err) || 'The study guide could not be opened.';
    meta.textContent = 'No guide to show yet';
  }
  return handle.done;
}

function clampDockWidth(px) {
  const n = Number(px);
  if (!Number.isFinite(n)) return DOCK_DEFAULT;
  return Math.max(DOCK_MIN, Math.min(DOCK_MAX, Math.round(n)));
}

function readDockWidth(storage) {
  try {
    const v = Number(storage?.getItem(DOCK_WIDTH_KEY));
    return Number.isFinite(v) && v >= DOCK_MIN ? clampDockWidth(v) : DOCK_DEFAULT;
  } catch { return DOCK_DEFAULT; }
}

function writeDockWidth(storage, px) {
  try { storage?.setItem(DOCK_WIDTH_KEY, String(clampDockWidth(px))); } catch { /* ignore */ }
}

/**
 * Create a resizable side-panel Study Guide dock for the Study view.
 * Allows learners to open the Study Guide right beside the lesson, drag or click to make it
 * wider or narrower, or pop it out to full screen.
 */
export function createGuideDock(ctx, {container, win = window, storage = null, onStateChange = null, onFullScreen = null, onSelectSection = null} = {}) {
  const {api, toast} = ctx;
  ensureStyles(win.document);

  let isOpen = false, currentCourse = '', currentLabel = '', loadSeq = 0;
  let text = '', filename = '', url = '';
  let currentSection = null, activeFrame = null;
  let widthPx = readDockWidth(storage);

  const status = h('p', {class: 'lh-guide-status', attrs: {role: 'status', 'aria-live': 'polite'},
    dataset: {part: 'guide-dock-status'}, text: 'Loading the study guide…'});
  const host = h('div', {class: 'lh-guide-frame-host', dataset: {part: 'guide-dock-frame'}}, status);
  const meta = h('span', {class: 'lh-guide-meta', dataset: {part: 'guide-dock-meta'}, text: 'Study guide'});

  const narrowerBtn = button('Narrower', {attrs: {'data-part': 'guide-narrow', title: 'Make study guide panel narrower'},
    onClick: () => applyWidth(widthPx - 90)});
  const widerBtn = button('Expand', {attrs: {'data-part': 'guide-expand', title: 'Make study guide panel wider'},
    onClick: () => applyWidth(widthPx + 90)});
  const fullBtn = button('Full screen', {icon: 'book', attrs: {'data-part': 'guide-fullscreen', title: 'Open study guide in full screen'},
    onClick: () => {
      const cid = currentCourse, lbl = currentLabel, sec = currentSection;
      close();
      if (typeof onFullScreen === 'function') onFullScreen(cid, lbl, sec);
    }});
  const saveBtn = button('Save to device', {icon: 'file', attrs: {'data-part': 'guide-dock-save'}, onClick: () => {
    if (!text) return;
    try {
      saveText(win, text, filename || 'Study_Guide.html');
      toast('Study guide saved to your downloads');
    } catch {
      toast('This browser would not start the download');
    }
  }});
  saveBtn.disabled = true;
  const closeBtn = button('Close', {icon: 'close', attrs: {'data-part': 'guide-dock-close', title: 'Close study guide side panel'},
    onClick: () => close()});

  const resizer = h('div', {class: 'lh-guide-resizer', dataset: {part: 'guide-resizer'},
    attrs: {role: 'separator', 'aria-orientation': 'vertical', 'aria-label': 'Resize study guide side panel', tabindex: '0',
      title: 'Drag left or right to resize the study guide panel'}});

  const bar = h('div', {class: 'lh-guide-bar'},
    meta,
    h('div', {class: 'lh-guide-actions'}, narrowerBtn, widerBtn, fullBtn, saveBtn, closeBtn));
  const dock = h('aside', {class: 'lh-card lh-guide-dock', hidden: true, dataset: {part: 'guide-dock'},
    attrs: {'aria-label': 'Study guide side panel'}}, resizer, bar, host);

  function applyWidth(nextPx) {
    widthPx = clampDockWidth(nextPx);
    if (container) container.style.setProperty('--lh-guide-dock-w', `${widthPx}px`);
    writeDockWidth(storage, widthPx);
  }
  applyWidth(widthPx);

  resizer.addEventListener('keydown', e => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); applyWidth(widthPx + 40); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); applyWidth(widthPx - 40); }
  });

  resizer.addEventListener('pointerdown', e => {
    e.preventDefault();
    const startX = e.clientX;
    const startW = dock.getBoundingClientRect().width || widthPx;
    dock.dataset.resizing = 'true';
    try { resizer.setPointerCapture(e.pointerId); } catch { /* ignore */ }
    const onMove = ev => {
      const delta = startX - ev.clientX;
      const maxAllowed = container ? Math.max(DOCK_MIN, Math.min(DOCK_MAX, container.getBoundingClientRect().width - 340)) : DOCK_MAX;
      applyWidth(Math.min(maxAllowed, startW + delta));
    };
    const onUp = () => {
      delete dock.dataset.resizing;
      resizer.removeEventListener('pointermove', onMove);
      resizer.removeEventListener('pointerup', onUp);
      resizer.removeEventListener('pointercancel', onUp);
    };
    resizer.addEventListener('pointermove', onMove);
    resizer.addEventListener('pointerup', onUp);
    resizer.addEventListener('pointercancel', onUp);
  });

  function revokeUrl() {
    if (url) { try { win.URL.revokeObjectURL(url); } catch { /* ignore */ } url = ''; }
  }

  async function loadForCourse(courseId, label = '') {
    if (!courseId) return;
    currentCourse = courseId;
    currentLabel = label || currentLabel;
    const seq = ++loadSeq;
    revokeUrl();
    text = '';
    activeFrame = null;
    saveBtn.disabled = true;
    status.classList.remove('lh-tone-danger');
    status.textContent = 'Loading the study guide…';
    host.replaceChildren(status);
    meta.replaceChildren(h('strong', {text: currentLabel || 'Study guide'}));
    try {
      const data = await api.get(paths.guide(courseId));
      if (!isOpen || seq !== loadSeq) return;
      if (!data || typeof data.html !== 'string' || !data.html) {
        throw new Error('The study guide came back empty');
      }
      text = data.html;
      filename = typeof data.filename === 'string' && data.filename ? data.filename : 'Study_Guide.html';
      meta.replaceChildren(h('strong', {text: currentLabel || 'Study guide'}), ` — ${sizeLabel(data.bytes)}`);
      saveBtn.disabled = false;
      url = htmlUrl(win, text);
      const frame = h('iframe', {class: 'lh-guide-frame', dataset: {part: 'guide-dock-frame-body'},
        attrs: {src: url, title: `Study guide side panel for ${courseId}`, referrerpolicy: 'no-referrer'}});
      frame._lhTargetSection = currentSection;
      activeFrame = frame;
      bindFrameNavigation(frame, currentSection, onSelectSection);
      host.replaceChildren(frame);
    } catch (err) {
      if (!isOpen || seq !== loadSeq) return;
      status.classList.add('lh-tone-danger');
      status.textContent = friendlyError(err) || 'The study guide could not be opened.';
      meta.textContent = 'No guide to show yet';
    }
  }

  function syncSection(sec) {
    const spec = normalizeSectionSpec(sec);
    currentSection = spec;
    if (spec?.id) dock.dataset.activeSection = spec.id;
    else delete dock.dataset.activeSection;
    if (activeFrame) {
      activeFrame._lhTargetSection = spec;
      scrollFrameToSection(activeFrame, spec);
    }
  }

  function open(courseId, label = '', section = null) {
    isOpen = true;
    dock.hidden = false;
    if (container) container.dataset.guideOpen = 'true';
    if (section) syncSection(section);
    applyWidth(widthPx);
    if (typeof onStateChange === 'function') onStateChange(true);
    if (courseId && courseId === currentCourse && activeFrame) {
      if (currentSection) scrollFrameToSection(activeFrame, currentSection);
    } else {
      loadForCourse(courseId, label);
    }
  }

  function close() {
    if (!isOpen && dock.hidden) return;
    isOpen = false;
    loadSeq += 1;
    activeFrame = null;
    dock.hidden = true;
    if (container) delete container.dataset.guideOpen;
    revokeUrl();
    host.replaceChildren(status);
    if (typeof onStateChange === 'function') onStateChange(false);
  }

  function toggle(courseId, label = '', section = null) {
    if (isOpen) close();
    else open(courseId, label, section);
  }

  function syncCourse(courseId, label = '') {
    currentLabel = label || currentLabel;
    if (isOpen && courseId && courseId !== currentCourse) loadForCourse(courseId, label);
  }

  return {
    el: dock,
    open,
    close,
    toggle,
    syncCourse,
    syncSection,
    isOpen: () => isOpen,
    setWidth: applyWidth,
    dispose() { close(); },
  };
}
