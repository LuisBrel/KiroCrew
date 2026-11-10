/** Library: everything made for this course, playable in the app. Content-studio items
 * (narration, two-voice podcasts, image explainers, narrated slides) come with captions
 * (<track>) and a transcript; older generated videos come from the media catalogue.
 * Media elements use preload="none", so nothing downloads until the learner presses play.
 * What was made is grouped by the part of the course it came from (GET .../content/scope
 * orders the headings; every job row carries its own scope), so "everything for Unit 1" is
 * one heading rather than a hunt.
 * Routes: GET /courses/<id>/content (F7), GET /courses/<id>/content/scope, GET /courses/<id>/media,
 * GET .../media/<vid>/video, and the course-linked Library resource import. */
import {h, replace, button, uid} from '../dom.mjs';
import {API_BASE, friendlyError, plainTitle} from '../api.mjs';
import {ensureC2Styles, keepFocus} from '../quiz.mjs';
import {normalizeContent, contentFileUrl, jobTitle, CANDIDATE_TEXT} from '../content-studio.mjs';
import {transcriptNodes, ensureTranscriptStyles} from '../media-cards.mjs';
import {createCustomSelect} from '../select-menu.mjs';

export const FILTERS = Object.freeze([
  ['all', 'Everything'], ['video', 'Videos'], ['audio', 'Listening'], ['image', 'Images'],
  ['document', 'Documents'], ['text', 'Notes & text'],
]);
const KIND = Object.freeze({narration: 'audio', podcast: 'audio', image: 'image', 'narrated-slides': 'video', video: 'video'});
const MEDIA_ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const RESOURCE_ID = /^lr-[0-9a-f]{20}$/;
/** Which part of the course a creation came from (GET courses/<id>/content/scope). The one
 *  vocabulary the scripts carry: 'course', 'unit:u<n>' or 'section:s-<n>'. */
const scopeUrl = id => `${API_BASE}/courses/${encodeURIComponent(id)}/content/scope`;

/** The guide's own unit/section tree, in the shape the grouping reads; never fatal.
 *
 *  Named apart from api.mjs's ``normalizeOutline`` on purpose: that one is the study outline the
 *  sidebar walks (ids like ``unit-1``), while these ids are the guide's own practice scopes
 *  (``u1``, ``s-1-1``) -- the ones a script actually carries. */
export function normalizeScopeOutline(raw) {
  const units = Array.isArray(raw?.units) ? raw.units : [];
  return units.map(unit => ({
    id: typeof unit?.id === 'string' ? unit.id : '',
    label: typeof unit?.label === 'string' ? unit.label : '',
    sections: (Array.isArray(unit?.sections) ? unit.sections : [])
      .filter(s => s && typeof s.id === 'string')
      .map(s => ({id: s.id, label: typeof s.label === 'string' ? s.label : ''})),
  })).filter(unit => unit.id);
}

/** What was made, grouped by the part of the course it came from.
 *
 *  Group order is the guide's own: the whole course first (everything that names no part, an
 *  older script, or a part the guide no longer lists), then each unit and, inside it, its
 *  sections, in the order the guide publishes them. An item is never dropped for naming a part
 *  the guide cannot place: it falls back under "Whole course". */
export function groupItems(items, outline) {
  const known = new Set();
  for (const unit of outline) {
    known.add(`unit:${unit.id}`);
    for (const section of unit.sections) known.add(`section:${section.id}`);
  }
  const byScope = new Map(), rest = [];
  for (const item of items) {
    const scope = typeof item.scope === 'string' ? item.scope : '';
    if (scope && scope !== 'course' && known.has(scope)) {
      if (!byScope.has(scope)) byScope.set(scope, []);
      byScope.get(scope).push(item);
    } else rest.push(item);
  }
  const groups = [];
  if (rest.length) groups.push({scope: 'course', label: 'Whole course', items: rest});
  for (const unit of outline) {
    const own = byScope.get(`unit:${unit.id}`) || [];
    if (own.length) groups.push({scope: `unit:${unit.id}`, label: unit.label, items: own});
    for (const section of unit.sections) {
      const rows = byScope.get(`section:${section.id}`) || [];
      if (rows.length) groups.push({scope: `section:${section.id}`, label: section.label, items: rows});
    }
  }
  return groups;
}

export function normalizeMedia(raw, courseId) {
  const rows = Array.isArray(raw?.items) ? raw.items : [];
  return rows.filter(r => r && MEDIA_ID.test(String(r.id || '')) && (!r.course_id || r.course_id === courseId))
    .map((r, i) => ({id: r.id, title: plainTitle(r.title, `Video ${i + 1}`), reviewed: r.status === 'reviewed' || r.review?.decision === 'reviewed'}));
}

export function normalizeLibraryResources(raw, courseId) {
  const rows = Array.isArray(raw?.resources) ? raw.resources : [];
  return rows.filter(row => row && RESOURCE_ID.test(String(row.resource_id || row.id || '')) && row.course_id === courseId)
    .map((row, index) => ({
      key: `library-${row.resource_id || row.id}`,
      resourceId: row.resource_id || row.id,
      source: 'resource',
      kind: ['audio', 'video', 'image', 'document', 'text'].includes(row.kind) ? row.kind : 'document',
      title: plainTitle(row.title, `Imported file ${index + 1}`),
      scope: typeof row.scope === 'string' ? row.scope : 'course',
      originalName: typeof row.original_name === 'string' ? row.original_name : '',
      bytes: Number(row.bytes) || 0,
      sha256: typeof row.sha256 === 'string' ? row.sha256 : '',
      createdAt: typeof row.created_at === 'string' ? row.created_at : '',
      reviewed: true,
    }));
}

export function resourceSize(bytes) {
  const value = Math.max(0, Number(bytes) || 0);
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${Math.round(value / 102.4) / 10} KB`;
  return `${Math.round(value / (1024 * 1024) * 10) / 10} MB`;
}

/** One library entry from a completed content job. */
export function itemFromJob(job, scripts) {
  const script = scripts.find(s => s.id === job.script_id);
  // A deck asked for without narration is the slides backend but not a narrated slideshow: the badge
  // follows the job's own answer (backend/content/api.py:job_view), not its backend's name.
  return {key: job.job_id, source: 'content', backend: job.backend, kind: KIND[job.backend] || 'audio',
    silent: job.silent === true, title: jobTitle(job, scripts),
    reviewed: job.reviewed, language: script?.language || job.language || 'en', job,
    // Which part of the course it was made from, carried on the job row itself (content.api).
    // A job with none, or an older one, is the whole course.
    scope: typeof job.scope === 'string' ? job.scope : 'course',
    transcript: typeof job.transcript === 'string' ? job.transcript.trim() : '', alt: typeof job.alt === 'string' ? job.alt : ''};
}

function reviewPill(reviewed) {
  return h('span', {class: `lh-badge lh-pill ${reviewed ? 'lh-tone-success' : 'lh-tone-warning'}`, dataset: {part: 'review'}, text: reviewed ? 'Reviewed' : 'Not reviewed yet'});
}

function track(item) {
  if (!item.job?.outputs?.subtitles) return null;
  return h('track', {attrs: {kind: 'captions', src: contentFileUrl(item.job, 'subtitles'), srclang: item.language === 'de' ? 'de' : 'en', label: item.language === 'de' ? 'Deutsch' : 'English'}});
}

/** The transcript is part of the job view (C1), so it is fetched when first opened.
 *
 *  A read can fail while the gateway is restarting or updating the app's backend — the common
 *  case — so it is retried ONCE by itself, and if that also fails the learner gets a button
 *  rather than a dead end that only says "close and open this again". */
export function normalizeCues(raw) {
  const rows = Array.isArray(raw) ? raw : (Array.isArray(raw?.cues) ? raw.cues : []);
  return rows.filter(row => row && Number.isFinite(Number(row.start)) && typeof row.text === 'string')
    .map((row, index) => ({index, start: Math.max(0, Number(row.start)), end: Number.isFinite(Number(row.end)) ? Number(row.end) : null,
      text: row.text.trim(), speaker: typeof row.speaker === 'string' ? row.speaker : ''}))
    .filter(row => row.text);
}

export function formatAudioTime(seconds) {
  const value = Math.max(0, Math.floor(Number(seconds) || 0));
  return `${Math.floor(value / 60)}:${String(value % 60).padStart(2, '0')}`;
}

function transcript(api, item, {media = null} = {}) {
  const body = h('div', {class: 'lh-transcript', dataset: {part: 'transcript'}, attrs: {'aria-live': 'polite'}});
  const now = h('p', {class: 'lh-small', dataset: {part: 'transcript-now'}});
  const again = button('Try again', {icon: 'retry', onClick: () => load()});
  again.hidden = true;
  // Same blocks as the Create card: a heading, one section per scene, no wall of text.
  const show = (t, cues = []) => {
    again.hidden = true; ensureTranscriptStyles(body);
    if (cues.length) {
      const bySpeaker = new Map();
      replace(body,
        h('div', {class: 'lh-radio-transcript-head'},
          h('strong', {text: 'Read along'}), h('span', {class: 'lh-small', text: 'Choose a line to jump there.'})),
        h('ol', {class: 'lh-radio-lines', dataset: {part: 'radio-lines'}}, cues.map((cue, index) => {
          const label = cue.speaker ? `Host ${cue.speaker}` : (item.backend === 'podcast' ? `Turn ${index + 1}` : 'Narration');
          const b = h('button', {type: 'button', class: 'lh-radio-line', dataset: {cue: String(index), start: String(cue.start)},
            onClick: () => {
              const at = cue.start;
              if (!media) return;
              media.currentTime = Math.max(0, at);
              Promise.resolve(media.play?.()).catch(() => {});
              marks.forEach((row, i) => row.setAttribute('aria-current', i === index ? 'true' : 'false'));
              now.textContent = `Playing from ${formatAudioTime(at)}`;
            }},
          h('span', {class: 'lh-radio-time', text: formatAudioTime(cue.start)}),
          h('span', null, h('strong', {text: `${label}:`}), ` ${cue.text}`));
          bySpeaker.set(index, b);
          return h('li', null, b);
        })), now);
      const marks = Array.from(body.querySelectorAll('.lh-radio-line'));
      if (media) {
        const sync = () => {
          const t = Number(media.currentTime) || 0;
          let active = -1;
          for (let i = 0; i < cues.length; i += 1) if (t >= cues[i].start) active = i;
          marks.forEach((row, i) => row.setAttribute('aria-current', i === active ? 'true' : 'false'));
          if (active >= 0) now.textContent = `${formatAudioTime(t)} · ${cues[active].speaker ? `Host ${cues[active].speaker}` : 'Current line'}`;
        };
        media.addEventListener('timeupdate', sync);
        sync();
      }
      return;
    }
    const nodes = transcriptNodes(t, {kind: item.backend, speakers: item.speakers || []});
    if (nodes) replace(body, ...nodes); else body.textContent = t;
  };
  let wanted = false, busy = false, loaded = null;

  async function fetch() {
    const view = await api.get(api.paths.contentJob(item.job.job_id));
    item.transcript = typeof view?.transcript === 'string' ? view.transcript.trim() : '';
    let cues = [];
    if (item.job?.outputs?.cues) {
      try { cues = normalizeCues(await api.get(contentFileUrl(item.job, 'cues'))); }
      catch { cues = []; }
    }
    loaded = {text: item.transcript || 'There is no transcript for this item.', cues};
    return loaded;
  }

  async function load() {
    if (busy) return;
    busy = true; again.hidden = true; body.textContent = 'Loading the transcript…';
    try {
      const result = await fetch();
      show(result.text, result.cues);
    } catch {
      try { const result = await fetch(); show(result.text, result.cues); } // one automatic retry
      catch { body.textContent = 'The transcript could not load just now.'; again.hidden = false; }
    }
    busy = false;
  }

  if (item.kind === 'image') show(item.alt || 'No description was written for this picture.');
  else if (item.transcript) show(item.transcript);
  else body.textContent = 'Loading the transcript…';

  const details = h('details', {onToggle: e => {
    if (!e.target.open || wanted) return;
    wanted = true;
    if (!item.transcript && item.kind !== 'image') load();
  }}, h('summary', {text: item.kind === 'image' ? 'Read the description' : 'Read the transcript'}),
    body, h('p', {class: 'lh-row', dataset: {part: 'transcript-retry'}}, again));
  return details;
}

const FORMAT = Object.freeze({narration: 'Audio', podcast: 'Two voices', image: 'Picture', 'narrated-slides': 'Narrated slides'});

/** The group headings' own few rules: the item cards keep the styles they always had (`.lh-lib`),
 *  so only the new "which part this is" heading needs any. */
const SCOPE_CSS = `
.lh-app .lh-lib-group { margin: 0 0 16px; }
.lh-app dialog.lh-import-dialog { width: min(680px, calc(100vw - 32px)); }
.lh-app .lh-import-dialog input[type="file"] { width: 100%; min-height: 48px; padding: 10px; }
.lh-app .lh-lib-group + .lh-lib-group { padding-top: 4px; }
.lh-app .lh-lib-group-title { margin: 0 0 8px; font-size: .95rem; font-weight: 650; color: var(--lh-text); }
.lh-app .lh-lib-group-title::after { content: ""; display: block; height: 1px; margin-top: 6px; background: var(--lh-border); }
.lh-app .lh-radio-hero { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 16px; align-items: center; margin: 16px 0; padding: 18px; border: 1px solid color-mix(in srgb, var(--lh-accent) 28%, var(--lh-border)); border-radius: var(--lh-r-md); background: linear-gradient(125deg, var(--lh-card), var(--lh-soft)); }
.lh-app .lh-radio-hero h3 { margin: 0 0 4px; font: 400 22px/1.25 var(--lh-serif); }
.lh-app .lh-radio-audio-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.lh-app .lh-radio-transcript-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px; margin-bottom: 8px; }
.lh-app .lh-radio-lines { display: grid; gap: 4px; margin: 0; padding: 0; list-style: none; }
.lh-app .lh-radio-line { display: grid; grid-template-columns: 48px minmax(0, 1fr); gap: 9px; width: 100%; padding: 8px 9px; border: 1px solid transparent; border-radius: var(--lh-r); background: transparent; color: var(--lh-text); text-align: left; }
.lh-app .lh-radio-line:hover, .lh-app .lh-radio-line[aria-current="true"] { border-color: var(--lh-border); background: var(--lh-soft); }
.lh-app .lh-radio-line[aria-current="true"] { box-shadow: inset 3px 0 0 var(--lh-accent); }
.lh-app .lh-radio-time { color: var(--lh-muted); font-variant-numeric: tabular-nums; font-size: 12px; }
@container (max-width: 560px) { .lh-app .lh-radio-hero { grid-template-columns: minmax(0, 1fr); } }
`;
const SCOPE_STYLED = new WeakSet();
function ensureScopeStyles(root) {
  const doc = root.ownerDocument || document;
  if (SCOPE_STYLED.has(doc)) return;
  SCOPE_STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(SCOPE_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhLibraryGroups: 'learning-hub'}, text: SCOPE_CSS}));
  }
}

/** The owner's recoverable delete of one content item: confirm in the GUI, then move it to
 *  the trash. The player is paused BEFORE the request and its source released after success,
 *  because every later ranged request would re-open a path that has just moved. */
/** Ask the local recogniser what the audio actually says: word-timed subtitles and a check that the
 *  narration says its script. Nothing is sent anywhere; the job gains two files when it works. */
function captionsButton(api, courseId, item, ctx, onChecked) {
  const el = button('Check captions', {onClick: () => check()});
  el.dataset.part = 'captions';
  async function check() {
    if (el.disabled) return;                        // one shot: a second POST would rewrite the same files
    el.disabled = true;
    el.textContent = 'Listening…';
    try {
      const result = await api.post(api.paths.contentJobCaptions(courseId, item.key), {});
      const summary = result?.summary || {};
      const percent = typeof summary.ratio === 'number' ? `${Math.round(summary.ratio * 100)}%` : 'some';
      const words = summary.words_matched ?? 0;
      const expected = summary.words_expected ?? 0;
      const scenes = summary.scenes ?? 0;
      ctx.toast(summary.missing
        ? `Captions: ${words} of ${expected} words matched across ${scenes} scenes — ${summary.missing} differed.`
        : `Captions: all ${expected} words matched across ${scenes} scenes (${percent}).`);
    } catch (err) { ctx.toast(friendlyError(err)); }
    el.disabled = false;
    el.textContent = 'Check captions';
    if (onChecked) await onChecked();               // the server stays the one source of truth
  }
  return el;
}

function deleteButton(api, courseId, item, ctx, onDeleted, player) {
  // Red: the one control on a finished card that throws work away should not look like the others.
  const el = button('Delete…', {cls: 'danger', attrs: {'aria-haspopup': 'dialog'}, onClick: () => remove()});
  el.dataset.part = 'delete';                                           // targetable, like lh's other parts
  async function remove() {
    if (el.disabled) return;                                            // one shot: a double POST would 404
    const handle = ctx.dialog({
      title: `Delete "${item.title}"?`,
      description: 'This item moves to a recoverable trash folder and leaves the Library. '
        + 'You can restore it from that folder later — your script stays, so you can make it again.',
      actions: [{label: 'Keep it', value: null}, {label: 'Delete', value: 'delete', danger: true}],
      initialFocus: '.lh-dlg-actions [data-close]',
    });
    if (await handle.done !== 'delete') return;
    el.disabled = true;
    if (player && typeof player.pause === 'function') player.pause();
    try {
      await api.post(api.paths.contentJobDelete(courseId, item.key), {});
      if (player) { player.removeAttribute('src'); if (typeof player.load === 'function') player.load(); }
      ctx.toast('Moved to the trash.');
    } catch (err) { ctx.toast(friendlyError(err)); }
    await onDeleted();                                                  // the server stays the one source of truth
  }
  return el;
}

function importResourceDialog(ctx, course, outline, onImported) {
  const fileId = uid('lh-library-file'), titleId = uid('lh-library-title'), scopeId = uid('lh-library-scope');
  const status = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-live': 'polite'}});
  const title = h('input', {id: titleId, class: 'lh-input', type: 'text', attrs: {maxlength: '300',
    placeholder: 'Optional display title'}});
  const file = h('input', {id: fileId, type: 'file', class: 'lh-input',
    attrs: {accept: '.pdf,.md,.txt,.csv,.json,.docx,.pptx,.xlsx,.png,.jpg,.jpeg,.webp,.gif,' +
      '.wav,.mp3,.m4a,.mp4,.webm,.vtt,.srt'}});
  const scope = h('select', {id: scopeId, class: 'lh-select'},
    h('optgroup', {label: 'Course'}, h('option', {value: 'course', text: 'Whole course'})),
    outline.map(unit => h('optgroup', {label: unit.label || unit.id},
      h('option', {value: `unit:${unit.id}`, text: `Entire unit · ${unit.label || unit.id}`}),
      unit.sections.map(section => h('option', {value: `section:${section.id}`,
        text: `${section.label || section.id}`})))));
  const scopeControl = createCustomSelect(scope, {label: 'Link this file to', part: 'library-import-scope'});
  const add = button('Add to Library', {primary: true, icon: 'plus', onClick: () => submit()});
  let handle = null, busy = false;
  const form = h('form', {class: 'lh-stack', onSubmit: event => { event.preventDefault(); submit(); }},
    h('label', {class: 'lh-label', attrs: {for: fileId}, text: 'File'}),
    file,
    h('label', {class: 'lh-label', attrs: {for: titleId}, text: 'Title'}),
    title,
    h('label', {class: 'lh-label', attrs: {for: scopeId}, text: 'Link this file to'}),
    scopeControl.el,
    status,
    h('div', {class: 'lh-dlg-actions'},
      button('Cancel', {onClick: () => handle?.close(null)}), add));
  handle = ctx.dialog({
    title: 'Add content to the Library',
    description: 'Choose a file from this computer, give it a useful title, and link it to a course, unit or section.',
    className: 'lh-import-dialog',
    body: () => form,
    actions: [],
    initialFocus: `#${fileId}`,
  });

  async function submit() {
    if (busy) return;
    const picked = file.files?.[0];
    if (!picked) { status.textContent = 'Choose a file first.'; file.focus(); return; }
    if (typeof ctx.uploadFile !== 'function') {
      status.textContent = 'File import is available in the installed KiroCrew app.';
      return;
    }
    busy = true; add.disabled = true;
    status.textContent = 'Uploading the file…';
    try {
      const uploadPath = await ctx.uploadFile(picked);
      status.textContent = 'Linking it to your course…';
      const out = await ctx.api.post(ctx.api.paths.libraryResources(course.id), {
        upload_path: uploadPath,
        scope: scope.value || 'course',
        title: title.value.trim() || picked.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' '),
      });
      status.textContent = out?.status === 'already-imported' ? 'That file is already linked here.' : 'Added to the Library.';
      await onImported?.();
      handle.close(out?.resource?.resource_id || out?.resource?.id || null);
    } catch (err) {
      status.textContent = friendlyError(err, 'The file could not be added.');
      add.disabled = false;
    } finally { busy = false; }
  }
  return handle;
}

export function entry(api, courseId, item, opts = {}) {
  const {ctx = null, onDeleted = null, onChecked = null} = opts;
  let player = null;
  let media = null;
  if (item.source === 'resource') {
    const src = api.paths.libraryResourceFile(courseId, item.resourceId);
    if (item.kind === 'audio') media = h('audio', {attrs: {controls: '', preload: 'none', 'aria-label': item.title, src}});
    if (item.kind === 'video') media = h('video', {attrs: {controls: '', preload: 'none', 'aria-label': item.title, src}});
    if (item.kind === 'image') media = h('img', {attrs: {src, alt: item.title, loading: 'lazy'}});
    player = [
      media,
      h('div', {class: 'lh-row'},
        h('a', {class: 'lh-btn', attrs: {href: src, target: '_blank', rel: 'noopener'}, text: item.kind === 'document' ? 'Open document' : 'Open file'}),
        h('a', {class: 'lh-btn', attrs: {href: src, download: item.originalName || ''}, text: 'Download'}),
        ctx && typeof item.resourceId === 'string'
          ? button('Remove from Library…', {cls: 'danger', onClick: async () => {
            const handle = ctx.dialog({
              title: `Remove "${item.title}"?`,
              description: 'The imported copy will move to the course Library trash and disappear from this view.',
              actions: [{label: 'Keep it', value: null}, {label: 'Remove', value: 'delete', danger: true}],
              initialFocus: '.lh-dlg-actions [data-close]',
            });
            if (await handle.done !== 'delete') return;
            try {
              await api.post(api.paths.libraryResourceDelete(courseId, item.resourceId), {});
              ctx.toast('Moved to the Library trash.');
              await onDeleted?.();
            } catch (err) { ctx.toast(friendlyError(err)); }
          }}) : null),
    ];
  } else if (item.source === 'media') {
    media = h('video', {attrs: {controls: '', preload: 'metadata', 'aria-label': item.title, src: api.paths.mediaVideo(courseId, item.id)}});
    player = [media, h('p', {class: 'lh-small', text: '60 FPS Full HD Master Explainer · Studio Narration & Mathematical Visuals'})];
  } else if (item.kind === 'image') {
    player = [h('img', {attrs: {src: contentFileUrl(item.job, 'image'), alt: item.alt || item.title, loading: 'lazy'}}), transcript(api, item)];
  } else {
    const tag = item.kind === 'video' ? 'video' : 'audio';
    media = h(tag, {attrs: {controls: '', preload: 'none', 'aria-label': item.title, src: contentFileUrl(item.job, item.kind === 'video' ? 'video' : 'audio')}}, track(item));
    const speed = h('select', {class: 'lh-select', style: {'max-width': '110px'}, attrs: {'aria-label': 'Playback speed'}},
      [0.75, 1, 1.25, 1.5, 1.75, 2].map(value => h('option', {value: String(value), text: `${value}×`, selected: value === 1})));
    const speedControl = createCustomSelect(speed, {label: 'Playback speed', part: 'playback-speed', compact: true});
    speed.addEventListener('change', () => { media.playbackRate = Number(speed.value) || 1; });
    const download = h('a', {class: 'lh-btn', attrs: {href: contentFileUrl(item.job, item.kind === 'video' ? 'video' : 'audio'), download: ''}, text: 'Download' });
    player = [media, h('div', {class: 'lh-radio-audio-row'}, speedControl.el, download), transcript(api, item, {media})];
  }
  const head = h('div', {class: 'lh-row'}, h('strong', {text: item.title}),
    h('span', {class: 'lh-badge', dataset: {part: 'format'},
      text: item.source === 'resource' ? ({audio: 'Imported audio', video: 'Imported video', image: 'Imported image',
        document: 'Imported document', text: 'Imported text'})[item.kind]
        : item.source === 'media' ? 'Video'
        : item.silent ? 'Slides (no narration)' : (FORMAT[item.backend] || 'Audio')}), reviewPill(item.reviewed));
  // Owner-only, and only for generated content: media items already have a delete in Owner tools.
  // A finished audio job can be listened back to: the captions check is offered where it applies.
  // A silent deck has no audio at all, so the check can only ever refuse: it is not offered there.
  const hasVoice = item.kind === 'audio' || (item.kind === 'video' && !item.silent);
  if (item.source === 'content' && ctx && onChecked && hasVoice) {
    head.appendChild(captionsButton(api, courseId, item, ctx, onChecked));
  }
  if (item.source === 'content' && ctx && onDeleted) head.appendChild(deleteButton(api, courseId, item, ctx, onDeleted, media));
  // The list rows carry the job's outputs; the link appears only once a check has written one.
  if (item.source === 'content' && item.job?.outputs?.captions_srt) {
    head.appendChild(h('a', {class: 'lh-small', attrs: {href: contentFileUrl(item.job, 'captions_srt'), download: ''},
                             text: 'Word-timed subtitles'}));
  }
  return h('li', {dataset: {item: item.key, kind: item.kind}}, head,
    item.source === 'resource' ? h('p', {class: 'lh-small', text: `${item.originalName || 'Imported file'} · ${resourceSize(item.bytes)}`}) : null,
    item.reviewed ? null : h('p', {class: 'lh-small', style: {margin: '6px 0 0'}, text: CANDIDATE_TEXT}), player);
}

export function mount(el, ctx) {
  ensureC2Styles(el);
  ensureScopeStyles(el);
  const {api, store, navigate} = ctx;
  const head = uid('lh-lib');
  const cache = new Map();
  let filter = 'all';
  const card = h('section', {class: 'lh-card', attrs: {'aria-labelledby': head}, dataset: {part: 'library'}});
  el.appendChild(card);

  async function load(id) {
    cache.set(id, {state: 'loading', items: cache.get(id)?.items || []});
    render();
    const [content, media, scope, resources] = await Promise.allSettled([
      api.get(api.paths.content(id)), api.get(api.paths.media(id)), api.get(scopeUrl(id)),
      api.get(api.paths.libraryResources(id)),
    ]);
    const c = content.status === 'fulfilled' ? normalizeContent(content.value) : {jobs: [], scripts: []};
    const items = c.jobs.filter(j => j.status === 'completed' && !j.rejected).map(j => itemFromJob(j, c.scripts))
      .concat(media.status === 'fulfilled' ? normalizeMedia(media.value, id).map(m => ({key: `m-${m.id}`, source: 'media', kind: 'video', ...m})) : [])
      .concat(resources.status === 'fulfilled' ? normalizeLibraryResources(resources.value, id) : []);
    const failed = content.status === 'rejected' && media.status === 'rejected' && resources.status === 'rejected';
    // The outline the groups are ordered by. It is a grouping hint, never a gate: a route that
    // cannot answer leaves one "Whole course" group rather than hiding anything.
    const outline = scope.status === 'fulfilled' ? normalizeScopeOutline(scope.value) : [];
    cache.set(id, {state: failed ? 'error' : 'ready', items, outline, error: failed ? friendlyError(content.reason) : '',
      partial: content.status === 'rejected' || media.status === 'rejected' || resources.status === 'rejected'});
    render();
  }

  function render() { keepFocus(el, draw); }
  function draw() {
    const s = store.get();
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    const c = cache.get(s.course.id);
    if (!c) { load(s.course.id); return; }
    const top = [h('h2', {id: head, text: 'Library'}),
      h('p', {class: 'lh-small', text: 'Everything made for or linked to this course. Audio and video play here; imported files keep their course, unit or section link.'}),
      h('div', {class: 'lh-row'},
        button('Add content', {icon: 'plus', primary: true, onClick: () => importResourceDialog(ctx, s.course,
          c.outline || [], () => load(s.course.id))}))];
    if (c.state === 'loading' && !c.items.length) { replace(card, top, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading the library'}}, h('span'), h('span'))); return; }
    if (c.state === 'error') {
      replace(card, top, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'library-error'}},
        h('div', null, h('p', {text: `The library could not load. ${c.error}`}), button('Try again', {icon: 'retry', onClick: () => load(s.course.id)}))));
      return;
    }
    const shown = c.items.filter(i => filter === 'all' || i.kind === filter);
    const groups = groupItems(shown, c.outline || []);
    const radio = c.items.filter(i => i.kind === 'audio' && i.backend === 'podcast');
    replace(card, top,
      h('section', {class: 'lh-radio-hero', dataset: {part: 'radio-hero'}},
        h('div', null,
          h('p', {class: 'lh-kicker', text: 'On-demand audio'}),
          h('h3', {text: 'Course Radio'}),
          h('p', {class: 'lh-small', text: radio.length
            ? `${radio.length} episode${radio.length === 1 ? '' : 's'} ready. Short, source-grounded teaching conversations grouped by course section.`
            : 'Make a short, source-grounded two-host episode only when you want one. Choose the model, length and voices before rendering.'})),
        h('div', {class: 'lh-row'},
          button('Create an episode', {icon: 'sparkle', primary: true, onClick: () => {
            store.set({studioIntent: {backend: 'podcast', style: 'radio-feature'}});
            navigate({view: 'studio'});
          }}),
          radio.length ? button('Show episodes', {onClick: () => { filter = 'audio'; render(); }}) : null)),
      h('div', {class: 'lh-row', attrs: {role: 'group', 'aria-label': 'Show'}, dataset: {part: 'filters'}}, FILTERS.map(([key, label]) =>
        button(label, {attrs: {'aria-pressed': String(filter === key)}, onClick: () => { filter = key; render(); }}))),
      c.partial ? h('p', {class: 'lh-small', text: 'Part of the library could not load just now. What did load is shown below.'}) : null,
      shown.length ? h('div', {style: {'margin-top': '14px'}, dataset: {part: 'items'}},
        groups.map(g => h('section', {class: 'lh-lib-group', dataset: {part: 'group', scope: g.scope}},
          h('h3', {class: 'lh-lib-group-title', dataset: {part: 'group-title'}, text: g.label}),
          h('ul', {class: 'lh-lib'}, g.items.map(i => entry(api, s.course.id, i, {ctx, onDeleted: () => load(s.course.id),
                                                                                  onChecked: () => load(s.course.id)}))))))
        : h('div', {class: 'lh-empty', style: {'margin-top': '14px'}, dataset: {state: 'empty'}},
          h('h3', {text: c.items.length ? 'Nothing of this kind yet' : 'Nothing here yet'}),
          h('p', {text: 'Add a file from this computer, or make narration, a podcast, a picture or narrated slides in the Content studio.'}),
          h('div', {class: 'lh-row'},
            button('Add content', {icon: 'plus', onClick: () => importResourceDialog(ctx, s.course, c.outline || [],
              () => load(s.course.id))}),
            button('Open the Content studio', {icon: 'sparkle', onClick: () => navigate({view: 'studio'})}))));
  }

  const off = store.subscribe((s, prev) => {
    if (s.course !== prev.course || s.route !== prev.route) {
      if (s.route.view === 'library' && prev.route.view !== 'library' && s.course.state === 'ready' && cache.has(s.course.id)) load(s.course.id);
      render();
    }
  });
  render();
  return () => off();
}
