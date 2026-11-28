/** Owner tools: Share a concept (a reviewed snapshot published to KiroCrew Knowledge)
 * and review generated material before you rely on it: tutor-made exercises, videos and
 * Content-studio items. Routes: GATEWAY /publication/<id>/proposals[/<hash>[/approve]];
 * APP /courses/<id>/artifact-reviews, /artifacts/<aid>/review, /media, /media/<vid>/review,
 * /media/<vid>/delete, /content, /content/jobs/<jid>/review {decision: accept|reject}. */
import {h, replace, button, uid} from '../dom.mjs';
import {friendlyError, plainTitle} from '../api.mjs';
import {ensureC2Styles} from '../quiz.mjs';
import {normalizeContent, jobTitle, contentFileUrl, CANDIDATE_TEXT} from '../content-studio.mjs';
import {normalizeMedia} from './library.mjs';
import {createCustomSelect} from '../select-menu.mjs';

export const MAX_CONCEPTS = 10;
const HASH = /^[0-9a-f]{64}$/;
const STATUS_WORDS = Object.freeze({'awaiting-approval': ['Waiting for your approval', 'lh-tone-warning'], published: ['Published', 'lh-tone-success']});

export function emptyConcept() { return {name: '', definition: '', references: ''}; }

/** The draft as the server's exact shape: ids concept-1.., references one per line (1-8). */
export function proposalBody(draft) {
  const concepts = draft.concepts.map((c, i) => ({id: `concept-${i + 1}`, name: c.name.trim(), definition: c.definition.trim(),
    references: c.references.split('\n').map(r => r.trim()).filter(Boolean).slice(0, 8)}));
  return {title: draft.title.trim(), concepts, relations: draft.relations
    .filter(r => r.source !== r.target && r.type.trim())
    .map(r => ({source: `concept-${r.source + 1}`, target: `concept-${r.target + 1}`, type: r.type.trim(), explanation: r.explanation.trim() || r.type.trim()}))};
}

/** Why the draft cannot be sent yet, or ''. */
export function draftProblem(draft) {
  if (!draft.title.trim()) return 'Give the publication a title.';
  for (const [i, c] of draft.concepts.entries()) {
    if (!c.name.trim() || !c.definition.trim()) return `Concept ${i + 1} needs a name and a definition.`;
    if (!c.references.split('\n').some(r => r.trim())) return `Concept ${i + 1} needs at least one source reference.`;
  }
  return '';
}

/** U64: "Edit this as a new draft" refills the form from the snapshot it came from. */
export function draftFrom(proposal) {
  const concepts = (Array.isArray(proposal?.concepts) ? proposal.concepts : []).slice(0, MAX_CONCEPTS).map(c => ({name: String(c.name || ''),
    definition: String(c.definition || ''), references: (Array.isArray(c.references) ? c.references : []).join('\n')}));
  const index = new Map((proposal?.concepts || []).map((c, i) => [c.id, i]));
  const relations = (Array.isArray(proposal?.relations) ? proposal.relations : []).filter(r => index.has(r.source) && index.has(r.target))
    .map(r => ({source: index.get(r.source), target: index.get(r.target), type: String(r.type || ''), explanation: String(r.explanation || '')}));
  return {title: String(proposal?.title || ''), concepts: concepts.length ? concepts : [emptyConcept()], relations};
}

export function shareSection(ctx, state, rerender) {
  const {api, store} = ctx;
  const id = store.get().course.id;
  const head = uid('lh-share');
  const d = state.draft;
  function field(label, value, onInput, {area = false, max = 200, hint = ''} = {}) {
    const fid = uid('lh-f');
    return [h('label', {class: 'lh-label', attrs: {for: fid}, text: label}),
      h(area ? 'textarea' : 'input', {class: 'lh-input', id: fid, value, maxlength: max, placeholder: hint, onInput: e => { onInput(e.target.value); state.problem = ''; }})];
  }
  async function prepare() {
    const problem = draftProblem(d);
    if (problem) { state.problem = problem; rerender(); return; }
    state.busy = true; rerender();
    try {
      const review = await api.post(api.paths.publicationProposals(id), proposalBody(d));
      state.snapshot = HASH.test(String(review?.snapshot_hash || '')) ? review : null;
      if (!state.snapshot) state.problem = 'The snapshot could not be prepared. Try again.';
      loadSaved(ctx, state, rerender);
    } catch (err) { state.problem = friendlyError(err); }
    state.busy = false; rerender();
  }
  async function approve() {
    state.busy = true; rerender();
    try {
      await api.post(api.paths.publicationApprove(id, state.snapshot.snapshot_hash), {approved: true, snapshot_hash: state.snapshot.snapshot_hash});
      state.snapshot = await api.get(api.paths.publicationProposal(id, state.snapshot.snapshot_hash));
      ctx.toast('Published to KiroCrew Knowledge.');
      loadSaved(ctx, state, rerender);
    } catch (err) { ctx.toast(friendlyError(err)); }
    state.busy = false; rerender();
  }
  const intro = h('p', {class: 'lh-small', text: 'Publish a few concepts from this course to KiroCrew Knowledge, so other agents can use them. You review the exact snapshot before anything is published, and course tutors still cannot read Knowledge.'});
  if (state.snapshot) {
    const snap = state.snapshot, p = snap.proposal || {};
    const [label, tone] = STATUS_WORDS[snap.status] || ['Cannot be approved', 'lh-pill-grey'];
    const approveBtn = snap.status === 'awaiting-approval' ? button('Approve and publish', {primary: true, onClick: approve}) : null;
    if (approveBtn) approveBtn.disabled = state.busy;
    return h('section', {class: 'lh-card', attrs: {'aria-labelledby': head}, dataset: {part: 'share'}},
      h('div', {class: 'lh-row lh-between'}, h('h2', {id: head, text: 'Share a concept'}), h('span', {class: `lh-badge lh-pill ${tone}`, dataset: {part: 'snapshot-status'}, text: label})),
      h('p', {class: 'lh-small', text: 'This is exactly what will be published. Learning Hub may have removed private details from your draft.'}),
      h('h3', {text: plainTitle(p.title, 'Untitled publication')}),
      h('div', {class: 'lh-stack', style: {gap: '10px'}}, (p.concepts || []).map(c => h('div', {class: 'lh-concept'}, h('strong', {text: String(c.name || '')}),
        h('p', {text: String(c.definition || '')}), h('ul', {class: 'lh-small'}, (c.references || []).map(r => h('li', {text: String(r)})))))),
      snap.receipt ? h('p', {class: 'lh-small', dataset: {part: 'receipt'}, text: `Published ${new Date(snap.receipt.published_at).toLocaleString()} · ${(snap.receipt.item_ids || []).length} items in Knowledge.`}) : null,
      h('div', {class: 'lh-row', style: {'margin-top': '12px'}}, approveBtn,
        button('Edit this as a new draft', {onClick: () => { state.draft = draftFrom(p); state.snapshot = null; rerender(); }}),
        button('Back to my draft', {onClick: () => { state.snapshot = null; rerender(); }})));
  }
  const concepts = d.concepts.map((c, i) => h('fieldset', {class: 'lh-concept', dataset: {concept: String(i + 1)}},
    h('legend', {class: 'lh-label', text: `Concept ${i + 1}`}),
    field('Name', c.name, v => { c.name = v; }, {max: 160}),
    field('Definition', c.definition, v => { c.definition = v; }, {area: true, max: 4000}),
    field('Source references, one per line', c.references, v => { c.references = v; }, {area: true, max: 2000, hint: 'Textbook, unit and page'}),
    d.concepts.length > 1 ? h('div', {class: 'lh-row', style: {'margin-top': '8px'}}, button(`Remove concept ${i + 1}`, {cls: 'danger', onClick: () => {
      d.concepts.splice(i, 1);
      d.relations = d.relations.filter(r => r.source !== i && r.target !== i).map(r => ({...r, source: r.source > i ? r.source - 1 : r.source, target: r.target > i ? r.target - 1 : r.target}));
      rerender();
    }})) : null));
  // U62: relations are reachable from the form.
  const relations = d.concepts.length > 1 ? h('fieldset', {class: 'lh-concept', dataset: {part: 'relations'}},
    h('legend', {class: 'lh-label', text: 'How these concepts connect (optional)'}),
    d.relations.map((r, i) => {
      const from = h('select', {class: 'lh-select', attrs: {'aria-label': `Link ${i + 1}: from`}, onChange: e => { r.source = Number(e.target.value); }}, d.concepts.map((c, j) => h('option', {value: String(j), text: c.name || `Concept ${j + 1}`, selected: j === r.source})));
      const to = h('select', {class: 'lh-select', attrs: {'aria-label': `Link ${i + 1}: to`}, onChange: e => { r.target = Number(e.target.value); }}, d.concepts.map((c, j) => h('option', {value: String(j), text: c.name || `Concept ${j + 1}`, selected: j === r.target})));
      return h('div', {class: 'lh-field-row'},
        createCustomSelect(from, {label: `Link ${i + 1}: from`, part: `link-${i}-from`, compact: true}).el,
        h('input', {class: 'lh-input', value: r.type, maxlength: 100, placeholder: 'for example: is a special case of', attrs: {'aria-label': `Link ${i + 1}: how they connect`}, onInput: e => { r.type = e.target.value; }}),
        createCustomSelect(to, {label: `Link ${i + 1}: to`, part: `link-${i}-to`, compact: true}).el,
        button(`Remove link ${i + 1}`, {onClick: () => { d.relations.splice(i, 1); rerender(); }}));
    }),
    button('Add a link', {onClick: () => { d.relations.push({source: 0, target: 1, type: '', explanation: ''}); rerender(); }})) : null;
  const send = button(state.busy ? 'Preparing…' : 'Prepare the snapshot for review', {primary: true, onClick: prepare});
  send.disabled = state.busy;
  const add = button('Add another concept', {onClick: () => { d.concepts.push(emptyConcept()); rerender(); }});
  add.disabled = d.concepts.length >= MAX_CONCEPTS;
  return h('section', {class: 'lh-card', attrs: {'aria-labelledby': head}, dataset: {part: 'share'}},
    h('h2', {id: head, text: 'Share a concept'}), intro,
    field('Publication title', d.title, v => { d.title = v; }, {max: 160}),
    h('div', {class: 'lh-stack', style: {gap: '10px', 'margin-top': '12px'}}, concepts, relations),
    state.problem ? h('p', {class: 'lh-error-text', attrs: {role: 'alert'}, text: state.problem}) : null,
    h('div', {class: 'lh-row', style: {'margin-top': '12px'}}, add, send),
    savedList(ctx, state, rerender));
}

export async function loadSaved(ctx, state, rerender) {
  const id = ctx.store.get().course.id;
  try { const r = await ctx.api.get(ctx.api.paths.publicationProposals(id)); state.saved = (Array.isArray(r?.proposals) ? r.proposals : []).filter(p => HASH.test(String(p.snapshot_hash || ''))); state.savedError = ''; }
  catch (err) { state.savedError = friendlyError(err); } // U61: shown, never swallowed
  rerender();
}

function savedList(ctx, state, rerender) {
  const id = ctx.store.get().course.id;
  const open = async hash => { try { state.snapshot = await ctx.api.get(ctx.api.paths.publicationProposal(id, hash)); } catch (err) { ctx.toast(friendlyError(err)); } rerender(); };
  return h('div', {style: {'margin-top': '18px'}, dataset: {part: 'saved'}}, h('h3', {text: 'Saved snapshots'}),
    state.savedError ? h('div', {attrs: {role: 'alert'}}, h('p', {class: 'lh-error-text', text: state.savedError}), button('Try again', {icon: 'retry', onClick: () => loadSaved(ctx, state, rerender)}))
      : (state.saved || []).length ? h('ul', {class: 'lh-sets'}, state.saved.map(p => {
        const [label, tone] = STATUS_WORDS[p.status] || ['Saved', 'lh-pill-grey'];
        return h('li', null, h('div', {class: 'lh-row lh-between'}, h('strong', {text: plainTitle(p.title, 'Untitled publication')}), h('span', {class: `lh-badge lh-pill ${tone}`, text: label})),
          button('Review this snapshot', {onClick: () => open(p.snapshot_hash)}));
      })) : h('p', {class: 'lh-small', text: 'No snapshots yet.'}));
}

export const ARTIFACT_KINDS = Object.freeze({'fraction-division': 'Fraction exercise', 'worked-steps': 'Worked steps', 'concept-map': 'Concept map',
  retrieval: 'Recall question', 'visual-story': 'Visual story'});
const DECISION = Object.freeze({reviewed: ['Reviewed', 'lh-tone-success'], candidate: ['Not reviewed yet', 'lh-tone-warning']});

/** A few lines of an exercise, so the owner can judge it without opening the tutor. */
export function artifactPreview(a) {
  const lines = [];
  const add = (label, v) => { if (typeof v === 'string' && v.trim()) lines.push(`${label}: ${v.trim().length > 300 ? v.trim().slice(0, 297) + '…' : v.trim()}`); };
  add('Question', a.question); add('Answer', a.answer); add('Given', a.given); add('Required', a.required); add('Summary', a.summary);
  if (Array.isArray(a.steps)) lines.push(`${a.steps.length} ${a.steps.length === 1 ? 'step' : 'steps'}`);
  if (Array.isArray(a.nodes)) lines.push(`${a.nodes.length} ideas: ${a.nodes.slice(0, 6).map(n => n && n.label).filter(Boolean).join(', ')}`);
  return lines;
}

function pill(decision) { const [label, tone] = DECISION[decision === 'reviewed' ? 'reviewed' : 'candidate']; return h('span', {class: `lh-badge lh-pill ${tone}`, dataset: {part: 'decision'}, text: label}); }

export function reviewSection(ctx, state, rerender) {
  const {api, store} = ctx;
  const s = store.get(), id = s.course.id;
  const head = uid('lh-review');
  const r = state.reviews;
  async function decide(kind, key, decision) {
    const path = kind === 'artifact' ? api.paths.artifactReview(id, key) : kind === 'media' ? api.paths.mediaReview(id, key)
      : `${api.paths.contentJob(key)}/review`;
    try {
      await api.post(path, {decision});
      ctx.toast({reviewed: 'Marked as reviewed.', accept: 'Marked as reviewed.', reject: 'Marked as not usable. It stays in Owner tools for reference.'}[decision] || 'Set back to not reviewed.');
      loadReviews(ctx, state, rerender);
    } catch (err) { ctx.toast(friendlyError(err)); }
  }
  function toggle(kind, key, decision) {
    return decision === 'reviewed' ? button('Set back to not reviewed', {onClick: () => decide(kind, key, 'candidate')})
      : button('Mark as reviewed', {primary: true, onClick: () => decide(kind, key, 'reviewed')});
  }
  /** Generated items leave "candidate" for good: accept (reviewed) or reject (not usable). */
  function contentButtons(job) {
    const accept = button('Mark as reviewed', {primary: !job.reviewed, onClick: () => decide('content', job.job_id, 'accept')});
    const reject = button('Mark as not usable', {onClick: () => decide('content', job.job_id, 'reject')});
    return job.reviewed ? [reject] : job.rejected ? [accept] : [accept, reject];
  }
  async function remove(clip) {
    const handle = ctx.dialog({title: `Delete "${clip.title}"?`, description: 'The video moves to a recoverable trash folder and leaves the Library. You can restore it from that folder later.',
      actions: [{label: 'Keep it', value: null}, {label: 'Delete video', value: 'delete', primary: true}], initialFocus: '.lh-dlg-actions [data-close]'});
    if (await handle.done !== 'delete') return;
    try { await api.post(api.paths.mediaDelete(id, clip.id), {}); ctx.toast('Video moved to the trash.'); loadReviews(ctx, state, rerender); }
    catch (err) { ctx.toast(friendlyError(err)); }
  }
  const body = [];
  if (!r || r.state === 'loading') body.push(h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading items to review'}}, h('span'), h('span')));
  else {
    const artifacts = Array.isArray(s.course.detail?.artifacts) ? s.course.detail.artifacts.filter(a => a && typeof a.id === 'string') : [];
    body.push(h('h3', {text: 'Exercises your tutor made'}));
    body.push(artifacts.length ? h('ul', {class: 'lh-sets', dataset: {part: 'artifacts'}}, artifacts.map((a, i) => {
      const rev = r.artifacts.get(a.id);
      const lines = artifactPreview(a);
      return h('li', {dataset: {artifact: a.id}},
        h('div', {class: 'lh-row lh-between'}, h('div', null, h('strong', {text: plainTitle(a.title, `Exercise ${i + 1}`)}), h('div', {class: 'lh-small', text: ARTIFACT_KINDS[a.kind] || 'Exercise'})), pill(rev?.decision)),
        lines.length ? h('details', {class: 'lh-hint'}, h('summary', {text: 'What it contains'}), h('ul', {class: 'lh-small'}, lines.map(l => h('li', {text: l})))) : null,
        rev?.decision === 'reviewed' && rev.at ? h('p', {class: 'lh-small', text: `Reviewed ${new Date(rev.at).toLocaleDateString()}`}) : null,
        h('div', {class: 'lh-row', style: {'margin-top': '8px'}}, toggle('artifact', a.id, rev?.decision)));
    })) : h('p', {class: 'lh-small', text: 'Your tutor has not made any exercises for this course yet.'}));
    body.push(h('h3', {style: {'margin-top': '18px'}, text: 'Videos'}));
    body.push(r.mediaError ? h('p', {class: 'lh-error-text', text: r.mediaError}) : r.media.length ? h('ul', {class: 'lh-sets', dataset: {part: 'media'}}, r.media.map(m => h('li', {dataset: {clip: m.id}},
      h('div', {class: 'lh-row lh-between'}, h('strong', {text: m.title}), pill(m.reviewed ? 'reviewed' : 'candidate')),
      h('video', {attrs: {controls: '', preload: 'none', 'aria-label': m.title, src: api.paths.mediaVideo(id, m.id)}, style: {'max-width': '480px', width: '100%', 'margin-top': '8px'}}),
      h('div', {class: 'lh-row', style: {'margin-top': '8px'}}, toggle('media', m.id, m.reviewed ? 'reviewed' : 'candidate'), button('Delete…', {onClick: () => remove(m)})))))
      : h('p', {class: 'lh-small', text: 'No videos for this course.'}));
    const made = r.content.jobs.filter(j => j.status === 'completed');
    body.push(h('h3', {style: {'margin-top': '18px'}, text: 'Made in the Content studio'}));
    body.push(made.length ? h('ul', {class: 'lh-sets', dataset: {part: 'content'}}, made.map(j => h('li', {dataset: {job: j.job_id}},
      h('div', {class: 'lh-row lh-between'}, h('strong', {text: jobTitle(j, r.content.scripts)}),
        j.rejected ? h('span', {class: 'lh-badge lh-pill lh-pill-grey', dataset: {part: 'decision'}, text: 'Marked not usable'}) : pill(j.reviewed ? 'reviewed' : 'candidate')),
      j.reviewed || j.rejected ? null : h('p', {class: 'lh-small', text: CANDIDATE_TEXT}),
      h('div', {class: 'lh-row'}, contentButtons(j),
        h('a', {class: 'lh-btn', href: contentFileUrl(j, 'receipt'), target: '_blank', rel: 'noopener', text: 'Open the receipt'})))))
      : h('p', {class: 'lh-small', text: 'Nothing made yet.'}));
  }
  return h('section', {class: 'lh-card', attrs: {'aria-labelledby': head}, dataset: {part: 'review'}},
    h('h2', {id: head, text: 'Review generated material'}),
    h('p', {class: 'lh-small', text: 'Check each item against your sources. Reviewed items show as reviewed to the learner; the rest stay marked "not reviewed yet".'}), body);
}

export async function loadReviews(ctx, state, rerender) {
  const {api, store} = ctx;
  const id = store.get().course.id;
  state.reviews = state.reviews && state.reviews.id === id ? {...state.reviews} : {id, state: 'loading', artifacts: new Map(), media: [], content: {jobs: [], scripts: []}};
  rerender();
  const [revs, media, content] = await Promise.allSettled([api.get(api.paths.artifactReviews(id)), api.get(api.paths.media(id)), api.get(api.paths.content(id))]);
  if (store.get().course.id !== id) return;
  state.reviews = {id, state: 'ready',
    artifacts: new Map((revs.status === 'fulfilled' && Array.isArray(revs.value?.items) ? revs.value.items : []).filter(x => x && typeof x.artifact_id === 'string').map(x => [x.artifact_id, x])),
    media: media.status === 'fulfilled' ? normalizeMedia(media.value, id) : [], mediaError: media.status === 'rejected' ? friendlyError(media.reason) : '',
    content: content.status === 'fulfilled' ? normalizeContent(content.value) : {jobs: [], scripts: []}};
  rerender();
}

export function mount(el, ctx) {
  ensureC2Styles(el);
  const {store} = ctx;
  const byCourse = new Map();
  const box = h('div', {class: 'lh-stack lh-owner'});
  el.appendChild(box);
  const stateFor = id => { if (!byCourse.has(id)) byCourse.set(id, {draft: {title: '', concepts: [emptyConcept()], relations: []}, snapshot: null, saved: null, savedError: '', problem: '', busy: false, reviews: null, loaded: false}); return byCourse.get(id); };
  function render() {
    const s = store.get();
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    const state = stateFor(s.course.id);
    if (!state.loaded) { state.loaded = true; loadSaved(ctx, state, render); loadReviews(ctx, state, render); }
    // Keep focus in the field being typed in across a structural re-render.
    const active = el.ownerDocument.activeElement;
    const path = active && box.contains(active) ? Array.from(box.querySelectorAll('input,textarea,select,button')).indexOf(active) : -1;
    replace(box, h('div', null, h('h2', {text: 'Owner tools', style: {margin: '0 0 4px'}}),
      h('p', {class: 'lh-small', style: {margin: '0'}, text: 'Tools for you as the owner of these courses. Learners never see this page.'})),
      shareSection(ctx, state, render), reviewSection(ctx, state, render));
    if (path >= 0) { const again = box.querySelectorAll('input,textarea,select,button')[path]; if (again) again.focus(); }
  }
  const off = store.subscribe((s, prev) => {
    if (s.route.view === 'owner' && prev.route.view !== 'owner' && s.course.id) { const st = byCourse.get(s.course.id); if (st) loadReviews(ctx, st, render); }
    if (s.course !== prev.course || s.route.course !== prev.route.course) render();
  });
  render();
  return () => off();
}
