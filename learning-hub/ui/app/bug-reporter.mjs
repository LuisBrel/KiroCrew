import {h, button} from './dom.mjs';
import {icon} from './icons.mjs';

const LIMIT = 50;
const EVENT = 'learning-hub:api-error';

function safeText(value, max = 500) {
  return String(value ?? '').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').slice(0, max);
}
const xmlEscape = value => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function screenshotPng(app, win) {
  try {
    if (!app || !win?.XMLSerializer || !win?.Blob || !win?.URL?.createObjectURL) return Promise.resolve(null);
    const clone = app.cloneNode(true);
    clone.querySelectorAll('dialog,[data-screenshot-ignore="true"]').forEach(node => node.remove());
    const styles = Array.from(win.document.styleSheets).map(sheet => {
      try { return Array.from(sheet.cssRules || [], rule => rule.cssText).join('\n'); }
      catch { return ''; }
    }).filter(Boolean).join('\n');
    const bounds = app.getBoundingClientRect();
    const scale = Math.min(1, 1400 / Math.max(1, bounds.width), 1800 / Math.max(1, bounds.height));
    const width = Math.max(1, Math.ceil(bounds.width * scale));
    const height = Math.max(1, Math.ceil(bounds.height * scale));
    const markup = new win.XMLSerializer().serializeToString(clone);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:html="http://www.w3.org/1999/xhtml" width="${width}" height="${height}"><foreignObject width="100%" height="100%"><html:div xmlns="http://www.w3.org/1999/xhtml"><html:style>${xmlEscape(styles)}</html:style>${markup}</html:div></foreignObject></svg>`;
    const url = win.URL.createObjectURL(new win.Blob([svg], {type: 'image/svg+xml;charset=utf-8'}));
    return new Promise(resolve => {
      const image = new win.Image();
      image.onload = () => {
        try {
          const canvas = win.document.createElement('canvas');
          canvas.width = width; canvas.height = height;
          canvas.getContext('2d').drawImage(image, 0, 0, width, height);
          const dataUrl = canvas.toDataURL('image/png');
          resolve(dataUrl.length <= 2_000_022 ? dataUrl : null);
        } catch { resolve(null); }
        finally { win.URL.revokeObjectURL(url); }
      };
      image.onerror = () => { win.URL.revokeObjectURL(url); resolve(null); };
      image.src = url;
    });
  } catch { return Promise.resolve(null); }
}

export function installBugReporter({root, api, store, dialog, toast, chatSession, win = window} = {}) {
  const entries = [];
  const push = (kind, message, detail = {}) => {
    entries.push({at: new Date().toISOString(), kind: safeText(kind, 40), message: safeText(message), ...detail});
    if (entries.length > LIMIT) entries.splice(0, entries.length - LIMIT);
  };
  const originalError = win.console?.error;
  let wrappedError;
  if (typeof originalError === 'function') {
    wrappedError = function(...args) {
      try { push('console.error', args.map(v => v instanceof Error ? `${v.name}: ${v.message}` : (typeof v === 'string' ? v : JSON.stringify(v))).join(' ')); } catch { push('console.error', 'Console error'); }
      return originalError.apply(this, args);
    };
    win.console.error = wrappedError;
  }
  const onError = event => push('window.error', event?.message || event?.error?.message || 'Uncaught window error');
  const onRejection = event => push('unhandledrejection', event?.reason?.message || event?.reason || 'Unhandled promise rejection');
  const onApiError = event => {
    const d = event?.detail || {};
    push('api', `${d.method || 'request'} ${d.path || ''}: ${d.message || 'failed'}`, {status: Number(d.status) || 0});
  };
  win.addEventListener('error', onError);
  win.addEventListener('unhandledrejection', onRejection);
  win.addEventListener(EVENT, onApiError);

  async function open() {
    const png = await screenshotPng(root, win);
    const s = store?.get?.() || {};
    const route = s.route || {};
    const course = s.courses?.list?.find(c => c.id === route.course);
    let tutorMode = null;
    if (route.view === 'tutor' && route.course) {
      try {
        const candidate = chatSession?.(route.course)?.state?.().tutorMode;
        if (typeof candidate === 'string' && /^[a-z_]+$/.test(candidate)) tutorMode = candidate;
      } catch { /* a mode is optional when the tutor session is not mounted */ }
    }
    const modeLabel = safeText(tutorMode || 'normal');
    const context = {
      route: safeText([route.view, route.unit, route.section].filter(Boolean).join(' / ') || win.location?.pathname || 'unknown'),
      course: safeText(course?.title || route.course || 'none'),
      mode: modeLabel,
    };
    const summary = entries.slice(-12).map(item => `[${item.at}] ${item.kind}${item.status ? ` (${item.status})` : ''}: ${item.message}`).join('\n') || 'No errors captured in this session.';
    const preview = png
      ? h('img', {class: 'lh-bug-preview', src: png, alt: 'Screenshot of the current Learning Hub screen'})
      : h('p', {class: 'lh-small', text: 'Screenshot preview is unavailable in this browser.'});
    const description = h('textarea', {class: 'lh-input lh-bug-description', rows: 5, maxlength: 4000,
      placeholder: 'What happened, and what did you expect?', attrs: {'aria-label': 'Describe the issue', required: true}});
    const submit = button('Send bug report', {icon: 'arrow', primary: true, cls: 'lh-bug-submit', disabled: true, onClick: async () => {
      if (!description.value.trim()) { description.focus(); return; }
      submit.disabled = true;
      submit.querySelector('span')?.replaceChildren(win.document.createTextNode('Sending…'));
      try {
        await api.post(api.paths.bugReports(), {
          description: safeText(description.value, 4000),
          route: safeText(context.route, 1024), course_id: route.course || null, tutor_mode: tutorMode,
          screenshot_data_url: png,
          logs: entries.slice(-12).map(entry => ({...entry, message: safeText(entry.message, 300)})),
        });
        handle.close('sent');
        toast?.('Bug report sent. Thank you.');
      } catch (error) {
        submit.disabled = !description.value.trim();
        submit.querySelector('span').textContent = 'Try again';
        toast?.(`Bug report could not be sent: ${safeText(error?.message || 'request failed', 180)}`);
      }
    }});
    description.addEventListener('input', () => { submit.disabled = !description.value.trim(); });
    const cancel = button('Cancel', {onClick: () => handle.close('cancel')});
    const body = h('div', {class: 'lh-bug-report'},
      h('div', {class: 'lh-bug-context'}, h('span', {text: `Route: ${context.route}`}), h('span', {text: `Course: ${context.course}`}), h('span', {text: `Mode: ${context.mode}`})),
      preview,
      h('label', {class: 'lh-label', text: 'What happened?'}), description,
      h('details', {class: 'lh-bug-logs'}, h('summary', {text: `Captured diagnostics (${entries.length} total)`}), h('pre', {text: summary})),
      h('div', {class: 'lh-row lh-bug-actions'}, cancel, submit));
    const handle = dialog({
      title: 'Report a bug',
      description: png
        ? 'A screenshot and recent diagnostics will be included with your description.'
        : 'Current screen context and recent diagnostics will be included with your description.',
      body: () => body,
      actions: [],
      className: 'lh-bug-dialog',
    });
  }

  const trigger = h('button', {type: 'button', class: 'lh-bug-btn', attrs: {title: 'Report a bug', 'aria-label': 'Report a bug'}, onClick: open}, icon('bug', {className: 'lh-icon'}));
  trigger.openBugReport = open;
  trigger.dispose = () => {
    win.removeEventListener('error', onError);
    win.removeEventListener('unhandledrejection', onRejection);
    win.removeEventListener(EVENT, onApiError);
    if (wrappedError && win.console.error === wrappedError) win.console.error = originalError;
  };
  return trigger;
}
