/** End-of-session pack (R16 H4): flashcards and a short quiz from one tutor conversation,
 * saved to the course's practice deck.
 *
 * mountSessionPack(ctx) -> {destroy()} puts an "End session" button in ctx.headerSlot and
 * the pack controls in ctx.settingsSlot (Tutor settings popover). On End session, or after
 * the learner has been quiet for idle_minutes when pack_on_idle is on (never mid-turn, at
 * most once per conversation), it asks the app for a pack
 * (POST /courses/<id>/practice/pack, built offline from what this conversation covered,
 * recorded mistakes and B1's weak areas). pack="ask" opens a preview dialog where every
 * card and question can be removed before Save or Discard; pack="auto" saves at once.
 * Either way a card in the transcript (ctx.appendCard) offers "Practise now", which runs
 * the saved sets in the app's own quiz and flashcard dialogs.
 * Settings: GET/POST /tutor/settings (pack, pack_on_idle, idle_minutes; "offers" is H3's).
 * Text reaches the page through textContent only. */
import {h, button, uid, createDialogs} from '../dom.mjs';
import {API_BASE, createApi, friendlyError, isSafeId} from '../api.mjs';
import {ensureC2Styles, normalizeSets, openQuiz} from '../quiz.mjs';
import {openFlashcards} from '../flashcards.mjs';
import {createRenderClient} from '../render-client.mjs';

export const SETTINGS_PATH = `${API_BASE}/tutor/settings`;
export const DEFAULT_SETTINGS = Object.freeze({offers: 'ask', pack: 'ask', pack_on_idle: false, idle_minutes: 20});
export const IDLE_RANGE = Object.freeze([5, 120]);
/** What one pack request may carry: newest turns first, well inside the app's 128 KB body cap. */
export const LIMITS = Object.freeze({turns: 120, turnChars: 4000, totalChars: 30000});
const SECTION = /^s-[A-Za-z0-9-]{1,40}$/;
const SESSION = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/;
const SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;
const FIRED_KEY = 'learning-hub:pack-fired:v1:';
const BUSY_RECHECK_MS = 5000;
const ALREADY_HEAD = 'Already in your practice deck';
export const REASON_WORDS = Object.freeze({covered: 'This session', mistake: 'Mistake to fix', weak: 'Weak area'});
const REASON_TONE = Object.freeze({covered: 'lh-tone-accent', mistake: 'lh-tone-danger', weak: 'lh-tone-warning'});

export function packPath(courseId) {
  if (!isSafeId(courseId)) throw new TypeError('That course cannot be packed.');
  return `${API_BASE}/courses/${encodeURIComponent(courseId)}/practice/pack`;
}
export const savePath = courseId => `${packPath(courseId)}/save`;

/* ----- the H4 stylesheet: an adopted sheet, theme variables from lh.css ----- */
export const PACK_CSS = `
.lh-app .lh-pack-end { white-space: nowrap; }
.lh-app .lh-pack-end[aria-busy="true"] { cursor: progress; }
.lh-app .lh-pack-settings { margin: 0; padding: 10px 0 0; border: 0; display: grid; gap: 8px; min-width: 0; }
.lh-app .lh-pack-settings legend { padding: 0; font-weight: 650; font-size: 13px; color: var(--lh-text); }
.lh-app .lh-pack-settings label { display: flex; gap: 8px; align-items: center; font-size: 13px; color: var(--lh-text); cursor: pointer; }
.lh-app .lh-pack-settings input[type="radio"], .lh-app .lh-pack-settings input[type="checkbox"] { width: 16px; height: 16px; margin: 0; flex: none; accent-color: var(--lh-accent); }
.lh-app .lh-pack-settings input[type="text"] { width: 4.5em; min-height: 32px; padding: 4px 6px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-sm); background: var(--lh-bg); color: var(--lh-text); font: inherit; }
.lh-app .lh-pack-settings input:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: 2px; }
.lh-app .lh-pack-settings .lh-pack-note { margin: 0; min-height: 1.4em; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-pack-settings .lh-pack-note[data-tone="error"] { color: var(--lh-danger); }
.lh-app .lh-pack-dialog { width: min(680px, calc(100vw - 32px)); }
.lh-app .lh-pack-summary { margin: 0 0 12px; font-size: 13px; color: var(--lh-muted); }
.lh-app .lh-pack-group { margin-top: 14px; }
.lh-app .lh-pack-group h3 { margin: 0 0 8px; font-size: 14px; font-weight: 650; }
.lh-app .lh-pack-group h3:focus { outline: 0; }
.lh-app .lh-pack-list { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
.lh-app .lh-pack-item { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; align-items: start; padding: 10px 12px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-bg); }
.lh-app .lh-pack-q { font-weight: 600; font-size: 14px; line-height: 1.45; white-space: pre-line; overflow-wrap: anywhere; }
.lh-app .lh-pack-a { grid-column: 1; font-size: 13px; line-height: 1.45; color: var(--lh-muted); overflow-wrap: anywhere; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.lh-app .lh-pack-meta { grid-column: 1; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-pack-remove { grid-column: 2; grid-row: 1 / span 3; align-self: center; }
.lh-app .lh-pack-empty { margin: 0; font-size: 13px; color: var(--lh-muted); }
.lh-app .lh-pack-error { margin: 12px 0 0; color: var(--lh-danger); font-size: 13px; }
/* One scroll (the dialog) and the Save / Discard bar always in view at its foot. */
.lh-app .lh-pack-dialog .lh-pack-bar { position: sticky; bottom: 0; z-index: 1; margin: 18px -28px -22px; padding: 14px 28px 18px; background: var(--lh-card); }
@media (max-width: 620px) { .lh-app .lh-pack-dialog .lh-pack-bar { margin: 18px -20px -18px; padding: 12px 20px 16px; } }
.lh-app .lh-pack-card { display: grid; gap: 8px; padding: 14px 16px; border: 1px solid var(--lh-border); border-left: 3px solid var(--lh-accent); border-radius: var(--lh-r-md); background: var(--lh-soft); color: var(--lh-text); }
.lh-app .lh-pack-card[data-state="empty"] { border-left-color: var(--lh-border); background: var(--lh-card); }
.lh-app .lh-pack-card h3 { margin: 0; font-size: 15px; font-weight: 650; }
.lh-app .lh-pack-card p { margin: 0; font-size: 13px; line-height: 1.5; }
.lh-app .lh-pack-card .lh-row { display: flex; flex-wrap: wrap; gap: 8px; }
@media (forced-colors: active) { .lh-app .lh-pack-item, .lh-app .lh-pack-card { border: 1px solid CanvasText; } }
`;
const STYLED = new WeakSet();
function ensurePackStyles(doc) {
  if (STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(PACK_CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    doc.head.appendChild(h('style', {dataset: {lhH4: 'learning-hub'}, text: PACK_CSS}));
  }
}

/* ----- pure helpers (exported for the tests) ----- */

/** Settings from the server, with any missing or bad value replaced by its default. */
export function normalizeSettings(raw) {
  const s = raw && typeof raw === 'object' ? raw : {};
  const minutes = Number.isInteger(s.idle_minutes) && s.idle_minutes >= IDLE_RANGE[0] && s.idle_minutes <= IDLE_RANGE[1] ? s.idle_minutes : DEFAULT_SETTINGS.idle_minutes;
  return {
    offers: ['off', 'ask', 'auto'].includes(s.offers) ? s.offers : DEFAULT_SETTINGS.offers,
    pack: s.pack === 'auto' ? 'auto' : 'ask',
    pack_on_idle: s.pack_on_idle === true,
    idle_minutes: minutes,
  };
}

/** Is the tutor mid-turn? Then the pack waits. */
export function isBusy(state) {
  if (!state || typeof state !== 'object') return true;
  if (state.awaiting || state.sending || state.running || state.lock || state.modelBusy) return true;
  if (Array.isArray(state.pending) && state.pending.length) return true;
  const rows = Array.isArray(state.rows) ? state.rows : [];
  return rows.length > 0 && rows[rows.length - 1].role === 'streaming';
}

/** The finished turns of a conversation, newest kept when the limits bite. */
export function turnsFrom(state, limits = LIMITS) {
  const rows = (Array.isArray(state?.rows) ? state.rows : [])
    .filter(r => r && (r.role === 'user' || r.role === 'assistant') && typeof r.content === 'string' && r.content.trim());
  const out = [];
  let total = 0;
  for (let i = rows.length - 1; i >= 0 && out.length < limits.turns; i -= 1) {
    const text = rows[i].content.slice(0, limits.turnChars);
    if (total + text.length > limits.totalChars) break;
    total += text.length;
    out.unshift({role: rows[i].role, text});
  }
  return out;
}

/** One key per conversation, for "at most once". */
export function conversationKey(courseId, state) {
  const id = state?.sessionId || state?.slot || '';
  return id ? `${courseId}|${id}` : '';
}

/** The pack request body for this conversation. */
export function packBody(ctx, state) {
  const body = {turns: turnsFrom(state)};
  if (typeof state?.sessionId === 'string' && SESSION.test(state.sessionId)) body.session_id = state.sessionId;
  if (typeof state?.slot === 'string' && SLOT.test(state.slot)) body.slot = state.slot;
  if (typeof ctx.sectionId === 'string' && SECTION.test(ctx.sectionId)) body.section_id = ctx.sectionId;
  if (typeof ctx.sectionTitle === 'string' && ctx.sectionTitle.trim()) body.section_title = ctx.sectionTitle.trim().slice(0, 300);
  return body;
}

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

export function summaryText(cards, questions) {
  const all = cards.concat(questions);
  const by = r => all.filter(i => i.origin === r).length;
  const parts = [by('covered') ? `${by('covered')} from this session` : '', by('mistake') ? plural(by('mistake'), 'mistake to fix', 'mistakes to fix') : '',
    by('weak') ? `${by('weak')} from your weak areas` : ''].filter(Boolean);
  return `${plural(cards.length, 'flashcard', 'flashcards')} and ${plural(questions.length, 'question', 'questions')}${parts.length ? ` · ${parts.join(' · ')}` : ''}`;
}

/* ----- the module ----- */

export function mountSessionPack(ctx) {
  const doc = ctx.root?.ownerDocument || document;
  const win = ctx.win || doc.defaultView;
  const appRoot = ctx.root?.closest?.('.lh-app') || ctx.root || doc.body;
  ensurePackStyles(doc);
  ensureC2Styles(appRoot);
  const api = ctx.api && ctx.api.paths ? ctx.api : createApi(ctx.api, {win});
  const dialogs = createDialogs(appRoot);
  const renderer = createRenderClient(api, {win});
  const practiceCtx = {api, dialog: dialogs, render: text => renderer.fragment(text), toast: () => {}, navigate: () => {}};
  const now = () => (win.Date ? win.Date.now() : Date.now());
  let settings = {...DEFAULT_SETTINGS}, destroyed = false, firing = false, timer = 0, pollTimer = 0;
  let lastActivity = now();
  const cleanups = [];

  /* End session */
  const endBtn = button('End session', {icon: 'check', cls: 'lh-pack-end',
    attrs: {title: 'Make flashcards and a short quiz from this conversation', 'aria-describedby': undefined}});
  endBtn.dataset.part = 'end-session';
  endBtn.addEventListener('click', () => trigger('manual'));
  if (ctx.headerSlot) ctx.headerSlot.appendChild(endBtn);

  /* Pack settings (inside the Tutor settings popover) */
  const name = uid('lh-pack-mode');
  const noteId = uid('lh-pack-note');
  const modeAsk = h('input', {type: 'radio', name, value: 'ask', dataset: {part: 'pack-mode-ask'}});
  const modeAuto = h('input', {type: 'radio', name, value: 'auto', dataset: {part: 'pack-mode-auto'}});
  const idleBox = h('input', {type: 'checkbox', dataset: {part: 'pack-idle'}, attrs: {'aria-describedby': noteId}});
  const idleMin = h('input', {type: 'text', maxLength: 3, size: 3, pattern: '[0-9]{1,3}',
    dataset: {part: 'pack-idle-minutes'}, attrs: {'aria-label': 'Minutes of quiet before the pack is offered', inputmode: 'numeric'}});
  const note = h('p', {id: noteId, class: 'lh-pack-note', attrs: {'aria-live': 'polite'}, dataset: {part: 'pack-settings-note'}});
  const fieldset = h('fieldset', {class: 'lh-pack-settings', dataset: {part: 'pack-settings'}},
    h('legend', {text: 'End-of-session pack'}),
    h('label', null, modeAsk, h('span', {text: 'Let me check the cards before they are saved'})),
    h('label', null, modeAuto, h('span', {text: 'Save them to my practice deck straight away'})),
    h('label', null, idleBox, h('span', {text: 'Make a pack when I have been quiet for'}), idleMin, h('span', {text: 'minutes'})),
    note);
  if (ctx.settingsSlot) ctx.settingsSlot.appendChild(fieldset);

  function drawSettings() {
    modeAsk.checked = settings.pack === 'ask';
    modeAuto.checked = settings.pack === 'auto';
    idleBox.checked = settings.pack_on_idle;
    idleMin.value = String(settings.idle_minutes);
    idleMin.disabled = !settings.pack_on_idle;
  }

  async function saveSetting(change) {
    const before = settings;
    settings = {...settings, ...change};
    drawSettings();
    note.dataset.tone = '';
    note.textContent = 'Saving…';
    try {
      settings = normalizeSettings(await api.post(SETTINGS_PATH, change));
      note.textContent = 'Saved.';
    } catch (err) {
      settings = before;
      note.dataset.tone = 'error';
      note.textContent = `That change was not saved. ${friendlyError(err)}`;
    }
    if (destroyed) return;
    drawSettings();
    schedule();
  }
  modeAsk.addEventListener('change', () => { if (modeAsk.checked) saveSetting({pack: 'ask'}); });
  modeAuto.addEventListener('change', () => { if (modeAuto.checked) saveSetting({pack: 'auto'}); });
  idleBox.addEventListener('change', () => saveSetting({pack_on_idle: idleBox.checked}));
  idleMin.addEventListener('change', () => {
    const n = Number(idleMin.value);
    if (!Number.isInteger(n) || n < IDLE_RANGE[0] || n > IDLE_RANGE[1]) {
      note.dataset.tone = 'error';
      note.textContent = `Choose a whole number of minutes from ${IDLE_RANGE[0]} to ${IDLE_RANGE[1]}.`;
      idleMin.value = String(settings.idle_minutes);
      return;
    }
    saveSetting({idle_minutes: n});
  });
  drawSettings();
  // Kept, so a pack started before this read lands still follows the stored choice (R17 K5).
  const settingsRead = api.get(SETTINGS_PATH).then(raw => { if (!destroyed) { settings = normalizeSettings(raw); drawSettings(); schedule(); } })
    .catch(() => { if (!destroyed) { note.textContent = 'Using the default pack settings.'; } });

  /* state of the conversation */
  const state = () => { try { return ctx.session?.state?.() || null; } catch { return null; } };
  const busy = () => isBusy(state());
  function syncButton() {
    if (destroyed) return;
    const s = state();
    const wait = isBusy(s);
    // While the pack is being made the button stays focusable (aria-disabled), so focus is
    // not dropped to the page and returns here when the preview dialog closes.
    endBtn.disabled = wait && !firing;
    if (firing) endBtn.setAttribute('aria-disabled', 'true'); else endBtn.removeAttribute('aria-disabled');
    endBtn.title = firing ? 'Making your pack…' : (wait ? 'Wait for the tutor to finish answering, then end the session.'
      : 'Make flashcards and a short quiz from this conversation');
  }
  if (ctx.session && typeof ctx.session.subscribe === 'function') {
    const off = ctx.session.subscribe(() => syncButton());
    if (typeof off === 'function') cleanups.push(off);
  } else {
    pollTimer = win.setInterval(syncButton, 1000);
  }
  syncButton();

  /* at most once per conversation (kept for the browser tab, so a reopened conversation does not repeat it) */
  const storage = (() => { try { return win.sessionStorage || null; } catch { return null; } })();
  const fired = key => { try { return !!key && storage?.getItem(FIRED_KEY + key) === '1'; } catch { return false; } };
  const markFired = key => { try { if (key) storage?.setItem(FIRED_KEY + key, '1'); } catch { /* storage denied */ } };
  const keyNow = () => conversationKey(ctx.courseId, state());
  let firedHere = false;

  /* idle trigger */
  const onActivity = () => { lastActivity = now(); };
  for (const type of ['keydown', 'pointerdown', 'input']) {
    ctx.root?.addEventListener?.(type, onActivity, true);
    cleanups.push(() => ctx.root?.removeEventListener?.(type, onActivity, true));
  }
  if (typeof ctx.onReply === 'function') {
    const off = ctx.onReply(() => { lastActivity = now(); syncButton(); schedule(); });
    if (typeof off === 'function') cleanups.push(off);
  }
  function schedule() {
    win.clearTimeout(timer);
    timer = 0;
    if (destroyed || !settings.pack_on_idle || firedHere || fired(keyNow())) return;
    const wait = lastActivity + settings.idle_minutes * 60000 - now();
    timer = win.setTimeout(checkIdle, Math.max(1000, wait));
  }
  function checkIdle() {
    timer = 0;
    if (destroyed || !settings.pack_on_idle || firedHere || fired(keyNow())) return;
    const left = lastActivity + settings.idle_minutes * 60000 - now();
    if (left > 0) { schedule(); return; }
    if (busy() || firing) { timer = win.setTimeout(checkIdle, BUSY_RECHECK_MS); return; }  // never mid-turn
    if (!turnsFrom(state()).length) { lastActivity = now(); schedule(); return; }        // nothing said yet
    trigger('idle');
  }
  schedule();

  /* the pack itself */
  async function trigger(source) {
    if (destroyed || firing) return;
    const s = state();
    if (isBusy(s)) { syncButton(); return; }
    firing = true;
    endBtn.setAttribute('aria-busy', 'true');
    endBtn.querySelector('span').textContent = 'Making your pack…';
    syncButton();
    let stage = 'build';
    try {
      const key = conversationKey(ctx.courseId, s);
      const preview = await api.post(packPath(ctx.courseId), packBody(ctx, s));
      if (destroyed) return;
      if (!preview || preview.state !== 'ready') {
        if (source === 'manual') ctx.appendCard(emptyCard(preview?.message || 'Nothing to pack yet.', 'empty',
          preview?.reason === 'already-in-deck' ? ALREADY_HEAD : ''));
        else { lastActivity = now(); }
        return;
      }
      firedHere = true;
      markFired(key);
      stage = 'save';
      await settingsRead;   // a stored Auto wins even when End session beat the settings read (R17 K5)
      if (destroyed) return;
      if (settings.pack === 'auto') await saveAndShow(preview, preview.cards, preview.questions);
      else if (source === 'idle') ctx.appendCard(readyCard(preview));   // never pop a dialog over the learner unasked
      else openPreview(preview);
    } catch (err) {
      // A failed build on the idle path stays quiet; a failed save is always reported.
      if (!destroyed && (source === 'manual' || stage === 'save')) ctx.appendCard(emptyCard(`The pack could not be ${stage === 'save' ? 'saved' : 'made'}. ${friendlyError(err)}`, 'error'));
    } finally {
      firing = false;
      if (!destroyed) {
        endBtn.removeAttribute('aria-busy');
        endBtn.querySelector('span').textContent = 'End session';
        syncButton();
        schedule();
      }
    }
  }

  function saveBody(preview, cards, questions) {
    const body = {cards, questions};
    for (const key of ['session_id', 'slot', 'section_id']) if (preview[key]) body[key] = preview[key];
    return body;
  }

  async function saveAndShow(preview, cards, questions) {
    const out = await api.post(savePath(ctx.courseId), saveBody(preview, cards, questions));
    if (!destroyed) ctx.appendCard(savedCard(out));
    return out;
  }

  /* the preview dialog (pack = ask) */
  function openPreview(preview) {
    const lists = {cards: preview.cards.slice(), questions: preview.questions.slice()};
    const summary = h('p', {class: 'lh-pack-summary', attrs: {'aria-live': 'polite'}, dataset: {part: 'pack-summary'}});
    const error = h('p', {class: 'lh-pack-error', attrs: {role: 'alert'}, hidden: true, dataset: {part: 'pack-error'}});
    const save = button('Save to my deck', {primary: true, cls: 'lh-pack-save'});
    save.dataset.part = 'pack-save';
    const discard = h('button', {type: 'button', class: 'lh-btn', text: 'Discard', dataset: {part: 'pack-discard', close: ''}});
    const groups = {};
    function group(kind, heading) {
      const headId = uid('lh-pack-h');
      const head = h('h3', {id: headId, attrs: {tabindex: '-1'}});
      const list = h('ul', {class: 'lh-pack-list', attrs: {'aria-labelledby': headId}, dataset: {part: `pack-${kind}`}});
      groups[kind] = {head, list, heading};
      return h('section', {class: 'lh-pack-group'}, head, list);
    }
    function item(kind, it) {
      const label = it.prompt.split('\n')[0].slice(0, 120);
      const remove = button('Remove', {icon: 'close', cls: 'lh-pack-remove', attrs: {'aria-label': `Remove “${label}”`}});
      const li = h('li', {class: 'lh-pack-item', dataset: {item: it.card_id || it.item_id, origin: it.origin || 'covered'}},
        h('div', {class: 'lh-pack-q', text: it.prompt}),
        h('div', {class: 'lh-pack-a', text: it.answer}),
        h('div', {class: 'lh-pack-meta'},
          h('span', {class: `lh-badge lh-pill ${REASON_TONE[it.origin] || REASON_TONE.covered}`, text: REASON_WORDS[it.origin] || REASON_WORDS.covered}),
          it.why ? h('span', {text: it.why}) : null),
        remove);
      remove.addEventListener('click', () => {
        const all = Array.from(groups[kind].list.querySelectorAll('.lh-pack-remove'));
        const at = all.indexOf(remove);
        lists[kind] = lists[kind].filter(x => x !== it);
        li.remove();
        draw();
        const rest = Array.from(groups[kind].list.querySelectorAll('.lh-pack-remove'));
        (rest[at] || rest[at - 1] || groups[kind].head).focus();
      });
      return li;
    }
    function draw() {
      for (const [kind, g] of Object.entries(groups)) {
        g.head.textContent = `${g.heading} (${lists[kind].length})`;
        if (!lists[kind].length && !g.list.querySelector('.lh-pack-empty')) {
          g.list.appendChild(h('li', {class: 'lh-pack-empty', text: kind === 'cards' ? 'No flashcards left.' : 'No questions left.'}));
        }
      }
      summary.textContent = summaryText(lists.cards, lists.questions);
      const none = !lists.cards.length && !lists.questions.length;
      save.disabled = none;
      save.title = none ? 'Everything was removed, so there is nothing to save.' : '';
    }
    const handle = dialogs({
      title: 'Your session pack',
      description: 'Flashcards and a short quiz from this conversation. Remove anything you do not want, then save the rest to your practice deck.',
      className: 'lh-pack-dialog', actions: [], initialFocus: 'h2',
      body: () => h('div', {dataset: {part: 'pack-preview'}}, summary,
        group('cards', 'Flashcards'), group('questions', 'Quiz questions'), error,
        h('div', {class: 'lh-dlg-actions lh-split lh-pack-bar'}, discard, save)),
    });
    for (const kind of ['cards', 'questions']) for (const it of lists[kind]) groups[kind].list.appendChild(item(kind, it));
    draw();
    handle.done.then(() => {
      const active = doc.activeElement;
      if (!destroyed && endBtn.isConnected && (!active || active === doc.body)) endBtn.focus({preventScroll: true});
    });
    discard.addEventListener('click', () => handle.close('discard'));
    save.addEventListener('click', async () => {
      save.disabled = true;
      save.setAttribute('aria-busy', 'true');
      error.hidden = true;
      try {
        const out = await api.post(savePath(ctx.courseId), saveBody(preview, lists.cards, lists.questions));
        handle.close('saved');
        if (!destroyed) ctx.appendCard(savedCard(out));
      } catch (err) {
        error.textContent = `The pack was not saved. ${friendlyError(err)}`;
        error.hidden = false;
        save.disabled = false;
        save.removeAttribute('aria-busy');
        save.focus();
      }
    });
    return handle;
  }

  /* transcript cards */
  function emptyCard(message, tone = 'empty', heading = '') {
    return h('article', {class: 'lh-pack-card', attrs: {'aria-label': 'Session pack'}, dataset: {part: 'pack-card', state: tone}},
      h('h3', {text: heading || (tone === 'error' ? 'No pack this time' : 'Nothing to pack yet')}), h('p', {text: message}));
  }

  function readyCard(preview) {
    const open = button('Check the cards', {primary: true});
    open.dataset.part = 'pack-review';
    const title = h('h3', {text: 'Your session pack is ready'});
    const line = h('p', {text: `${summaryText(preview.cards, preview.questions)}. Check them, then save them to your practice deck.`});
    const card = h('article', {class: 'lh-pack-card', attrs: {'aria-label': 'Session pack'}, dataset: {part: 'pack-card', state: 'ready'}},
      title, line, h('div', {class: 'lh-row'}, open));
    // Once saved, this pack is in the deck: stop offering it, or a second Save reads "already in your deck" (R17 K5).
    open.addEventListener('click', () => {
      openPreview(preview).done.then(reason => {
        if (reason !== 'saved' || destroyed) return;
        open.remove();
        title.textContent = 'Your session pack is saved';
        line.textContent = 'It is in your practice deck now. The card below has the details.';
      });
    });
    return card;
  }

  function savedCard(out) {
    const shaped = normalizeSets({sets: out?.sets || []}).sets;
    const flash = shaped.find(s => s.kind === 'flashcards') || null;
    const quiz = shaped.find(s => s.kind === 'quiz') || null;
    if (!flash && !quiz) return emptyCard('Everything from this session is already in your practice deck.', 'empty', ALREADY_HEAD);
    const lines = [`${plural(flash ? flash.count : 0, 'flashcard', 'flashcards')} and ${plural(quiz ? quiz.count : 0, 'question', 'questions')} from this session are in your practice deck. Find them any time in Practice, under Your saved sets.`];
    if (out.skipped) lines.push(`${plural(out.skipped, 'card was', 'cards were')} already in your deck, so ${out.skipped === 1 ? 'it was' : 'they were'} not added again.`);
    const first = flash || quiz;
    const now_ = button('Practise now', {primary: true, icon: first.kind === 'quiz' ? 'target' : 'note'});
    now_.dataset.part = 'pack-practise';
    now_.addEventListener('click', () => practise(first));
    const second = flash && quiz ? button('Quiz me on it', {icon: 'target'}) : null;
    if (second) { second.dataset.part = 'pack-quiz'; second.addEventListener('click', () => practise(quiz)); }
    return h('article', {class: 'lh-pack-card', attrs: {'aria-label': 'Session pack saved'}, dataset: {part: 'pack-card', state: 'saved'}},
      h('h3', {text: 'Saved to your practice deck'}), lines.map(t => h('p', {text: t})), h('div', {class: 'lh-row'}, now_, second));
  }

  function practise(set) {
    const run = set.kind === 'flashcards' ? openFlashcards : openQuiz;
    return run(practiceCtx, set, {scopeWords: 'this session'});
  }

  return {
    destroy() {
      if (destroyed) return;
      destroyed = true;
      win.clearTimeout(timer);
      win.clearInterval(pollTimer);
      for (const fn of cleanups.splice(0)) { try { fn(); } catch { /* already gone */ } }
      dialogs.closeAll();
      endBtn.remove();
      fieldset.remove();
    },
    /** For tests and H1: run the pack as if End session was pressed. */
    trigger: () => trigger('manual'),
  };
}
