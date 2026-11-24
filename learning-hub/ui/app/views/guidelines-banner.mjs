import {friendlyError} from '../api.mjs';
import {button, h, replace} from '../dom.mjs';

const WARNING = {
  stale_warn: 'The IU copy was checked at least 28 days ago. Check for a newer copy before submitting.',
  stale_expired: 'The IU copy was checked at least 42 days ago. Confirm the current rules in myCampus before using it.',
  unverified_seed: 'This copy has no verified IU freshness. Confirm the requirements in myCampus.',
};

function sourceLink(url) {
  try {
    const source = new URL(url);
    if (source.protocol === 'https:' && source.host === 'mycampus-classic.iu.org'
        && !source.username && !source.password) return source.href;
  } catch { /* A guideline without a usable official URL can still be imported. */ }
  return '';
}

export function mountGuidelinesBanner(el, {api, uploadFile, onRevision}) {
  let statuses = {}, current = '', busy = false, disposed = false;
  let detailsError = '';
  const select = h('select', {class: 'lh-select', attrs: {'aria-label': 'IU guideline'}, onChange: () => {
    current = select.value;
    hint.replaceChildren();
    draw();
  }});
  const warning = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const hint = h('div', {class: 'lh-small', attrs: {role: 'status'}});
  const source = h('input', {class: 'lh-input', type: 'url', required: true});
  const pdf = h('input', {type: 'file', accept: '.pdf,application/pdf', required: true});
  const importForm = h('form', {class: 'lh-stack', hidden: true, onSubmit: async event => {
    event.preventDefault();
    const file = pdf.files[0];
    if (!file || busy || !current) return;
    if (file.size > 8 * 1024 * 1024) {
      hint.textContent = 'Choose a PDF no larger than 8 MiB.';
      return;
    }
    const slug = current;
    await run(async () => {
      const uploadPath = await uploadFile(file);
      const revision = await api.post(api.paths.guidelinesImport(), {slug, upload_path: uploadPath, source_url: source.value});
      acceptRevision(revision);
      importForm.reset();
      importForm.hidden = true;
      hint.textContent = 'PDF imported. Confirm its provenance and current requirements in myCampus.';
    }, 'The guideline PDF could not be imported.');
  }},
  h('label', null, 'Guideline source URL', source),
  h('label', null, 'Guideline PDF', pdf),
  h('button', {type: 'submit', class: 'lh-btn primary', text: 'Import PDF'}));

  const refresh = button('Refresh', {onClick: () => run(async () => {
    const revision = await api.post(api.paths.guidelinesRefresh(), {slug: current});
    if (revision.status === 'browser_required') {
      const url = sourceLink(revision.source_url);
      source.value = url;
      replace(hint, 'Sign in to myCampus, download the guideline, then import the PDF. ',
        url ? h('a', {href: url, target: '_blank', rel: 'noopener noreferrer', text: 'Open guideline in myCampus'}) : null);
      importForm.hidden = false;
    } else {
      acceptRevision(revision);
      hint.textContent = revision.rules ? 'IU guideline refreshed.' : 'IU PDF refreshed. The new revision still needs a rules review.';
    }
  }, 'The guideline could not be refreshed. Check myCampus or import a PDF.')});
  const openImport = button('Import', {onClick: () => {
    importForm.hidden = !importForm.hidden;
    if (!importForm.hidden) source.focus();
  }});

  function acceptRevision(revision) {
    if (disposed) return;
    statuses = {...statuses, [revision.slug]: revision.staleness};
    onRevision?.(revision);
  }

  async function run(action, fallback) {
    if (busy) return;
    busy = true;
    hint.textContent = '';
    draw();
    try { await action(); }
    catch (error) { hint.textContent = friendlyError(error, fallback); }
    finally { busy = false; if (!disposed) draw(); }
  }

  function draw() {
    const slugs = [...new Set([...Object.keys(statuses), current].filter(Boolean))];
    replace(select, slugs.map(slug => h('option', {value: slug, text: slug.replaceAll('-', ' ')})));
    select.value = current;
    select.disabled = busy || !slugs.length;
    refresh.disabled = busy || !statuses[current];
    openImport.disabled = busy || !current || typeof uploadFile !== 'function';
    for (const field of importForm.elements) field.disabled = busy;
    const status = statuses[current];
    warning.textContent = detailsError || WARNING[status] || (status === 'fresh' ? 'The IU copy was checked within the last 28 days.'
      : 'No stored guideline revision is available for this assessment.');
    warning.className = WARNING[status] ? 'lh-small lh-banner warn' : 'lh-small';
  }

  replace(el, h('section', {class: 'lh-card lh-stack', dataset: {part: 'guidelines-banner'}},
    h('h3', {text: 'IU guidelines'}), select, warning,
    h('div', {class: 'lh-row', style: {'flex-wrap': 'wrap'}}, refresh, openImport), hint, importForm));
  draw();
  api.get(api.paths.guidelinesStatus()).then(result => {
    if (disposed) return;
    statuses = {...result, ...statuses};
    current ||= Object.keys(statuses)[0] || '';
    draw();
  }).catch(error => {
    if (disposed) return;
    detailsError = friendlyError(error, 'IU guideline status could not load.');
    draw();
  });
  return {
    select(slug, guideline) {
      current = slug;
      if (guideline) statuses[slug] = guideline.staleness;
      importForm.hidden = true;
      importForm.reset();
      hint.replaceChildren();
      draw();
    },
    dispose() { disposed = true; },
  };
}
