/** Library: everything made for this course, playable in the app. Content-studio items
 * (narration, two-voice podcasts, image explainers, narrated slides) come with captions
 * (<track>) and a transcript; older generated videos come from the media catalogue.
 * Media elements use preload="none", so nothing downloads until the learner presses play.
 * Routes: GET /courses/<id>/content (F7), GET /courses/<id>/media, GET .../media/<vid>/video. */
import {h, replace, button, uid} from '../dom.mjs';
import {friendlyError, plainTitle} from '../api.mjs';
import {ensureC2Styles, keepFocus} from '../quiz.mjs';
import {normalizeContent, contentFileUrl, jobTitle, CANDIDATE_TEXT} from '../content-studio.mjs';
import {transcriptNodes, ensureTranscriptStyles} from '../media-cards.mjs';

export const FILTERS = Object.freeze([['all', 'Everything'], ['video', 'Videos'], ['audio', 'Listening'], ['image', 'Images']]);
const KIND = Object.freeze({narration: 'audio', podcast: 'audio', image: 'image', 'narrated-slides': 'video', video: 'video'});
const MEDIA_ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

export function normalizeMedia(raw, courseId) {
  const rows = Array.isArray(raw?.items) ? raw.items : [];
  return rows.filter(r => r && MEDIA_ID.test(String(r.id || '')) && (!r.course_id || r.course_id === courseId))
    .map((r, i) => ({id: r.id, title: plainTitle(r.title, `Video ${i + 1}`), reviewed: r.status === 'reviewed' || r.review?.decision === 'reviewed'}));
}

/** One library entry from a completed content job. */
export function itemFromJob(job, scripts) {
  const script = scripts.find(s => s.id === job.script_id);
  return {key: job.job_id, source: 'content', backend: job.backend, kind: KIND[job.backend] || 'audio', title: jobTitle(job, scripts),
    reviewed: job.reviewed, language: script?.language || job.language || 'en', job,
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
function transcript(api, item) {
  const body = h('div', {class: 'lh-transcript', dataset: {part: 'transcript'}, attrs: {'aria-live': 'polite'}});
  const again = button('Try again', {icon: 'retry', onClick: () => load()});
  again.hidden = true;
  // Same blocks as the Create card: a heading, one section per scene, no wall of text.
  const show = t => { again.hidden = true; ensureTranscriptStyles(body);
    const nodes = transcriptNodes(t, {kind: item.backend, speakers: item.speakers || []});
    if (nodes) replace(body, ...nodes); else body.textContent = t; };
  let wanted = false, busy = false;

  async function fetch() {
    const view = await api.get(api.paths.contentJob(item.job.job_id));
    item.transcript = typeof view?.transcript === 'string' ? view.transcript.trim() : '';
    return item.transcript || 'There is no transcript for this item.';
  }

  async function load() {
    if (busy) return;
    busy = true; again.hidden = true; body.textContent = 'Loading the transcript…';
    try {
      show(await fetch());
    } catch {
      try { show(await fetch()); }                            // one automatic retry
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

export function entry(api, courseId, item, opts = {}) {
  const {ctx = null, onDeleted = null, onChecked = null} = opts;
  let player = null;
  let media = null;
  if (item.source === 'media') {
    media = h('video', {attrs: {controls: '', preload: 'none', 'aria-label': item.title, src: api.paths.mediaVideo(courseId, item.id)}});
    player = [media, h('p', {class: 'lh-small', text: 'This older video has no captions or transcript.'})];
  } else if (item.kind === 'image') {
    player = [h('img', {attrs: {src: contentFileUrl(item.job, 'image'), alt: item.alt || item.title, loading: 'lazy'}}), transcript(api, item)];
  } else {
    const tag = item.kind === 'video' ? 'video' : 'audio';
    media = h(tag, {attrs: {controls: '', preload: 'none', 'aria-label': item.title, src: contentFileUrl(item.job, item.kind === 'video' ? 'video' : 'audio')}}, track(item));
    player = [media, transcript(api, item)];
  }
  const head = h('div', {class: 'lh-row'}, h('strong', {text: item.title}),
    h('span', {class: 'lh-badge', text: item.source === 'media' ? 'Video' : (FORMAT[item.backend] || 'Audio')}), reviewPill(item.reviewed));
  // Owner-only, and only for generated content: media items already have a delete in Owner tools.
  // A finished audio job can be listened back to: the captions check is offered where it applies.
  if (item.source === 'content' && ctx && onChecked && (item.kind === 'audio' || item.kind === 'video')) {
    head.appendChild(captionsButton(api, courseId, item, ctx, onChecked));
  }
  if (item.source === 'content' && ctx && onDeleted) head.appendChild(deleteButton(api, courseId, item, ctx, onDeleted, media));
  // The list rows carry the job's outputs; the link appears only once a check has written one.
  if (item.source === 'content' && item.job?.outputs?.captions_srt) {
    head.appendChild(h('a', {class: 'lh-small', attrs: {href: contentFileUrl(item.job, 'captions_srt'), download: ''},
                             text: 'Word-timed subtitles'}));
  }
  return h('li', {dataset: {item: item.key, kind: item.kind}}, head,
    item.reviewed ? null : h('p', {class: 'lh-small', style: {margin: '6px 0 0'}, text: CANDIDATE_TEXT}), player);
}

export function mount(el, ctx) {
  ensureC2Styles(el);
  const {api, store, navigate} = ctx;
  const head = uid('lh-lib');
  const cache = new Map();
  let filter = 'all';
  const card = h('section', {class: 'lh-card', attrs: {'aria-labelledby': head}, dataset: {part: 'library'}});
  el.appendChild(card);

  async function load(id) {
    cache.set(id, {state: 'loading', items: cache.get(id)?.items || []});
    render();
    const [content, media] = await Promise.allSettled([api.get(api.paths.content(id)), api.get(api.paths.media(id))]);
    const c = content.status === 'fulfilled' ? normalizeContent(content.value) : {jobs: [], scripts: []};
    const items = c.jobs.filter(j => j.status === 'completed' && !j.rejected).map(j => itemFromJob(j, c.scripts))
      .concat(media.status === 'fulfilled' ? normalizeMedia(media.value, id).map(m => ({key: `m-${m.id}`, source: 'media', kind: 'video', ...m})) : []);
    const failed = content.status === 'rejected' && media.status === 'rejected';
    cache.set(id, {state: failed ? 'error' : 'ready', items, error: failed ? friendlyError(content.reason) : '',
      partial: content.status === 'rejected' || media.status === 'rejected'});
    render();
  }

  function render() { keepFocus(el, draw); }
  function draw() {
    const s = store.get();
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    const c = cache.get(s.course.id);
    if (!c) { load(s.course.id); return; }
    const top = [h('h2', {id: head, text: 'Library'}),
      h('p', {class: 'lh-small', text: 'Everything made for this course. Audio and video play here, with captions and a transcript.'})];
    if (c.state === 'loading' && !c.items.length) { replace(card, top, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading the library'}}, h('span'), h('span'))); return; }
    if (c.state === 'error') {
      replace(card, top, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'library-error'}},
        h('div', null, h('p', {text: `The library could not load. ${c.error}`}), button('Try again', {icon: 'retry', onClick: () => load(s.course.id)}))));
      return;
    }
    const shown = c.items.filter(i => filter === 'all' || i.kind === filter);
    replace(card, top,
      h('div', {class: 'lh-row', attrs: {role: 'group', 'aria-label': 'Show'}, dataset: {part: 'filters'}}, FILTERS.map(([key, label]) =>
        button(label, {attrs: {'aria-pressed': String(filter === key)}, onClick: () => { filter = key; render(); }}))),
      c.partial ? h('p', {class: 'lh-small', text: 'Part of the library could not load just now. What did load is shown below.'}) : null,
      shown.length ? h('ul', {class: 'lh-lib', style: {'margin-top': '14px'}, dataset: {part: 'items'}},
        shown.map(i => entry(api, s.course.id, i, {ctx, onDeleted: () => load(s.course.id),
                                                    onChecked: () => load(s.course.id)})))
        : h('div', {class: 'lh-empty', style: {'margin-top': '14px'}, dataset: {state: 'empty'}},
          h('h3', {text: c.items.length ? 'Nothing of this kind yet' : 'Nothing here yet'}),
          h('p', {text: 'Make narration, a podcast, a picture or narrated slides in the Content studio.'}),
          button('Open the Content studio', {icon: 'sparkle', onClick: () => navigate({view: 'studio'})})));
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
