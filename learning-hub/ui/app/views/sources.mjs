/** Sources (PLAN B4; a3 C24, C25): search and read the course books and handouts.
 * Markdown sources render through the one server renderer; the chunks read so far are
 * rendered together, so a table or code fence that crosses a chunk boundary stays whole
 * once both halves are loaded. Other sources (PDF text, plain text) show as text. */
import {h, replace, button, uid} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {friendlyError, isSafeId} from '../api.mjs';
import {createRenderClient, escapedFragment, ensureStyles} from '../render-client.mjs';

export const CHUNK = 12000; // learning_hub.read_source accepts limit 1..12000

export function isMarkdown(name) { return /\.(md|markdown)$/i.test(String(name || '')); }

/** Search results, read tolerantly: [{sourceId, page, excerpt}]. */
export function normalizeMatches(raw) {
  const rows = Array.isArray(raw) ? raw : (raw?.matches || raw?.results || []);
  return (Array.isArray(rows) ? rows : []).filter(r => r && isSafeId(r.source_id ?? r.id)).map(r => ({
    sourceId: r.source_id ?? r.id, page: Number.isInteger(r.page) && r.page > 0 ? r.page : 1,
    excerpt: String(r.excerpt ?? r.text ?? r.snippet ?? '').slice(0, 600)}));
}

export function mount(el, ctx, {win = window} = {}) {
  const {api, store} = ctx;
  ensureStyles(el);
  const render = createRenderClient(api, {win});
  const searchId = uid('lh-src-q');
  let open = null, seq = 0;

  const query = h('input', {id: searchId, class: 'lh-input', type: 'search', autocomplete: 'off', placeholder: 'For example: ratio test'});
  const results = h('div', {attrs: {'aria-live': 'polite'}, dataset: {part: 'source-results'}});
  const form = h('form', {class: 'lh-row', attrs: {role: 'search'}}, h('label', {class: 'lh-vh', attrs: {for: searchId}, text: 'Search the course sources'}), query,
    button('Search', {icon: 'search', primary: true, attrs: {type: 'submit'}}));
  const list = h('ul', {class: 'lh-units', dataset: {part: 'source-list'}});
  const title = h('h2', {text: 'Choose a source'});
  const where = h('p', {class: 'lh-small'});
  const body = h('div', {class: 'lh-rich', dataset: {part: 'source-text'}});
  const more = h('div', {class: 'lh-row'});
  const reader = h('section', {class: 'lh-card', attrs: {'aria-label': 'Source text'}}, title, where, body, more);
  const side = h('aside', {class: 'lh-stack lh-study-side'},
    h('section', {class: 'lh-card'}, h('h2', {text: 'Search'}), form, results),
    h('section', {class: 'lh-card'}, h('h2', {text: 'Course sources'}), list));
  el.appendChild(h('div', {class: 'lh-study lh-sources'}, reader, side));

  form.addEventListener('submit', async e => {
    e.preventDefault();
    const q = query.value.trim();
    if (!q) return;
    const s = store.get();
    replace(results, h('p', {class: 'lh-small', text: 'Searching…'}));
    try {
      const matches = normalizeMatches(await api.get(api.paths.search(s.course.id, q)));
      const names = new Map(sources(s).map(x => [x.id, x.name]));
      replace(results, matches.length ? h('ul', {class: 'lh-weak'}, matches.map(m => h('li', null,
        h('strong', {text: names.get(m.sourceId) || 'Course source'}), h('div', {class: 'lh-why', text: m.excerpt}),
        button(`Open page ${m.page}`, {onClick: () => openSource(m.sourceId, m.page)}))))
        : h('p', {class: 'lh-small', text: 'Nothing in the course sources matches that.'}));
    } catch (err) { replace(results, h('p', {class: 'lh-small', text: friendlyError(err)})); }
  });

  function sources(s) { return (Array.isArray(s.course.detail?.sources) ? s.course.detail.sources : []).filter(x => x && isSafeId(x.id)); }

  function renderList(s) {
    const rows = sources(s);
    replace(list, rows.length ? rows.map(x => h('li', null, x.status === 'registered'
      ? h('button', {type: 'button', class: 'lh-unit-row', onClick: () => openSource(x.id, 1)}, h('span', {text: x.name || 'Course source'}), h('span', {class: 'lh-small', text: 'Open'}))
      : h('div', {class: 'lh-unit-row'}, h('span', {text: x.name || 'Course source'}), h('span', {class: 'lh-small', text: 'Not added yet'}))))
      : h('li', {class: 'lh-small', text: 'This course has no sources added yet.'}));
  }

  async function show() {
    const text = open.chunks.join('');
    if (isMarkdown(open.name)) await render.into(body, text);
    else body.replaceChildren(escapedFragment(text, {kind: 'text'}));
    where.textContent = open.pageCount > 1 ? `Page ${open.page} of ${open.pageCount}` : '';
    replace(more,
      open.hasMore ? button('Show more of this page', {primary: true, onClick: () => fetchChunk()}) : null,
      open.page > 1 ? button('Previous page', {icon: 'chevron', onClick: () => openSource(open.id, open.page - 1)}) : null,
      open.page < open.pageCount && !open.hasMore ? button('Next page', {icon: 'arrow', onClick: () => openSource(open.id, open.page + 1)}) : null);
  }

  async function fetchChunk() {
    const mine = ++seq, s = store.get();
    try {
      const r = await api.get(api.paths.source(s.course.id, open.id, {page: open.page, offset: open.offset, limit: CHUNK}));
      if (mine !== seq) return;
      open.chunks.push(String(r?.text ?? ''));
      open.offset += CHUNK; open.hasMore = !!r?.has_more; open.pageCount = Number(r?.page_count) || 1;
      await show();
    } catch (err) {
      if (mine !== seq) return;
      replace(more, h('p', {class: 'lh-small', text: friendlyError(err)}), button('Try again', {icon: 'retry', onClick: () => fetchChunk()}));
    }
  }

  function openSource(id, page) {
    const s = store.get();
    const entry = sources(s).find(x => x.id === id);
    open = {id, name: entry?.name || '', page, offset: 0, chunks: [], hasMore: false, pageCount: 1};
    title.textContent = entry?.name || 'Course source';
    replace(body, h('div', {class: 'lh-skeleton', attrs: {'aria-label': 'Opening the source'}}, h('span'), h('span')));
    fetchChunk();
  }

  function onState(s, prev) {
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    if (!prev || s.course !== prev.course) renderList(s);
    if (prev && s.course.id !== prev.course?.id) { open = null; title.textContent = 'Choose a source'; body.replaceChildren(); more.replaceChildren(); where.textContent = ''; results.replaceChildren(); }
  }
  const off = store.subscribe(onState);
  onState(store.get(), null);
  if (!open) body.replaceChildren(h('p', {class: 'lh-small'}, icon('file'), ' Pick a source on the right, or search across all of them.'));
  return () => { off(); };
}
