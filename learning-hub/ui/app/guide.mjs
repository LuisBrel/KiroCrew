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
const CSS = `
.lh-app dialog.lh-guide-dialog{width:100vw;max-width:100vw;height:100svh;max-height:100svh;margin:0;border:0;border-radius:0;padding:0;}
.lh-app .lh-guide-dialog .lh-dlg-body{width:100%;height:100%;margin:0;padding:0;display:grid;grid-template-rows:auto minmax(0,1fr);overflow:hidden;}
.lh-app .lh-guide-dialog .lh-dlg-body>h2{margin:0;padding:10px 14px;font-size:16px;line-height:1.3;border-bottom:1px solid var(--lh-border);background:var(--lh-card);}
.lh-app .lh-guide-wrap{display:grid;grid-template-rows:auto minmax(0,1fr);min-height:0;}
.lh-app .lh-guide-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:8px 12px;border-bottom:1px solid var(--lh-border);background:var(--lh-card);}
.lh-app .lh-guide-meta{min-width:0;font-size:13px;color:var(--lh-muted);}
.lh-app .lh-guide-meta strong{color:var(--lh-text);font-weight:600;}
.lh-app .lh-guide-actions{display:flex;gap:8px;flex-wrap:wrap;}
.lh-app .lh-guide-frame-host{position:relative;min-height:0;background:var(--lh-bg);}
.lh-app .lh-guide-frame{position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff;}
.lh-app .lh-guide-status{margin:0;padding:28px 18px;text-align:center;color:var(--lh-muted);font-size:14px;}
.lh-app .lh-guide-status.lh-tone-danger{color:var(--lh-danger);}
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

/**
 * Open the full-screen study-guide preview for *courseId*.
 *
 * Resolves when the learner closes the dialog. A missing or refused guide is reported inline
 * (with the server's own sentence) and never rendered as an empty frame.
 */
export async function openGuide(ctx, courseId, {win = window, title = 'Study guide', label = ''} = {}) {
  const {api, toast} = ctx;
  ensureStyles(win.document);

  const status = h('p', {class: 'lh-guide-status', attrs: {role: 'status', 'aria-live': 'polite'},
    dataset: {part: 'guide-status'}, text: 'Loading the study guide…'});
  const host = h('div', {class: 'lh-guide-frame-host', dataset: {part: 'guide-frame'}}, status);
  const meta = h('span', {class: 'lh-guide-meta', dataset: {part: 'guide-meta'}});
  const save = button('Save to device', {icon: 'file', onClick: () => onSave()});
  save.disabled = true;
  const close = button('Close', {onClick: () => handle && handle.close(null)});
  const bar = h('div', {class: 'lh-guide-bar'}, meta, h('div', {class: 'lh-guide-actions'}, save, close));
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
    host.replaceChildren(frame);
  } catch (err) {
    if (closed) return handle.done;
    status.classList.add('lh-tone-danger');
    status.textContent = friendlyError(err) || 'The study guide could not be opened.';
    meta.textContent = 'No guide to show yet';
  }
  return handle.done;
}
