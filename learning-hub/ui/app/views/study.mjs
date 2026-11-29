/** Study mode (PLAN B4): one section at a time, from the published guide (F5) or, until
 * C3 publishes, A3's render_section over the course contract; the server decides
 * which (backend/render_bridge.py study_section). The reader shows A3's fragment with
 * its focus box and inline hints and answers. Glossary terms open a definition in place. Ids stay in
 * URLs and data attributes; the learner only ever reads titles and sentences. */
import {h, replace, button, uid, bar, focusables} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {findSection, nextSection, readLocalStudyDone, writeLocalStudyDone, applyDoneTicks, outlineStats, writeCourseProgress, resolveSectionBySpec} from '../store.mjs';
import {friendlyError} from '../api.mjs';
import {createUnitSlides} from './unit-slides.mjs';
import {sanitize, ensureStyles} from '../render-client.mjs';
import {openGuide, createGuideDock} from '../guide.mjs';
import {createLessonFind} from '../lesson-find.mjs';
import {mountListeningStudios} from '../listening-studio.mjs';
import {askTutor, recordReview, GRADES} from '../quiz.mjs';
import {copyGeminiLivePrompt} from '../voice-prompt.mjs';
import {SYNTEA_SORT_OPTIONS, filterSynteaQuestions, computeDeckStats, loadSynteaRun, saveSynteaRun, createSynteaQuestionCard, openSynteaDeck, renderRichInto} from '../syntea-deck.mjs';

const RECALL_KEY = 'learning-hub:study-recall:v1:';
const EXAM_EX_KEY = 'learning-hub:study-exam-ex:v1:';
const MATH_CHIPS = ['lim', '∞', '→', '≤', '≥', '∀', '∃', '∑', '∈', 'ℝ', '≠', '√'];
const PRIORITY = [[/^high|critical|foundational/i, 'High priority', 'danger'], [/^med/i, 'Medium priority', 'warning'], [/^low/i, 'Lower priority', '']];

/* ----- practice cards: ask the tutor about this one (never the answer) ----- */
const ASK_CHARS = 300;
const SKIP_SPEECH_SEL = 'details, annotation, svg, .lh-vh, header.lh, script, style, [data-part="practice-ask"], [data-part="recall-launcher"], [data-part="recall-player"], [data-part="listening-studios"], [data-part="listening-jump"]';
const flat = v => String(v ?? '').replace(/\s+/g, ' ').trim();
const readableText = node => {
  if (!node) return '';
  if (typeof node.cloneNode !== 'function') return flat(node.textContent || '');
  const copy = node.cloneNode(true);
  copy.querySelectorAll?.('annotation').forEach(a => a.remove());
  return flat(copy.textContent || '');
};

/** The item id a practice card names: the guide's own qid, else the card's data-atom. */
export function practiceItemId(qa) {
  const qid = flat(qa?.querySelector?.('.qid')?.textContent || '');
  return qid || flat(qa?.getAttribute?.('data-atom') || '');
}

/** The card's own Type tag ("explain"), when the guide printed one. */
export function practiceType(qa) {
  for (const tag of (qa?.querySelectorAll?.('.tags .tag') || [])) {
    if (/^type$/i.test(flat(tag.querySelector('.k')?.textContent || ''))) return flat(tag.querySelector('.v')?.textContent || '');
  }
  return '';
}

/** The button's own name, so the item id stays in the label when the guide prints one. */
export function practiceAskLabel(qa) {
  const id = practiceItemId(qa);
  return id ? `Ask the tutor about ${id}` : 'Ask the tutor about this question';
}

/** The tutor request for one practice card, built when the learner clicks it: names the
 * item, quotes the question (bounded) and asks for a hint or first step, never the answer. */
export function practiceAskText(qa, title) {
  const id = practiceItemId(qa);
  const question = readableText(qa?.querySelector?.('.q'));
  const quoted = question.length > ASK_CHARS ? `${question.slice(0, ASK_CHARS - 1).trimEnd()}…` : question;
  const type = practiceType(qa);
  const where = flat(title) || 'this section';
  const head = id ? `Practice item "${id}" in "${where}"` : `Practice item in "${where}"`;
  const asks = 'Please give me a hint or the first step, and check my thinking after — do not give me the answer yet.';
  return `${head}${quoted ? `: "${quoted}"` : ''}\n${type ? `This is ${/^[aeiou]/i.test(type) ? 'an' : 'a'} '${type}' question. ` : ''}${asks}`;
}

function safeStorage(win) { try { return win.localStorage || null; } catch { return null; } }

/** Sections the learner ticked on this device, per course. */
export const readDone = (storage, course) => readLocalStudyDone(storage, course);
export const writeDone = (storage, course, set) => writeLocalStudyDone(storage, course, set);

export function readRecallProgress(storage, course, sectionId) {
  try {
    const raw = JSON.parse(storage?.getItem(RECALL_KEY + course) || '{}');
    return raw && typeof raw === 'object' ? (raw[sectionId] || {}) : {};
  } catch { return {}; }
}

export function writeRecallProgress(storage, course, sectionId, progress) {
  try {
    const raw = JSON.parse(storage?.getItem(RECALL_KEY + course) || '{}');
    const updated = {...(raw && typeof raw === 'object' ? raw : {}), [sectionId]: progress};
    storage?.setItem(RECALL_KEY + course, JSON.stringify(updated));
    return true;
  } catch { return false; }
}

function formatClock(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

function buildHighlightedTextNodes(text, terms = []) {
  const raw = String(text ?? '');
  const cleanTerms = Array.from(new Set(
    (Array.isArray(terms) ? terms : [])
      .map(t => String(t || '').trim())
      .filter(t => t.length >= 4 || (t.length >= 2 && /^[A-Z0-9]+$/.test(t))),
  )).sort((a, b) => b.length - a.length).slice(0, 8);
  if (!raw || !cleanTerms.length) return [raw];
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const rx = new RegExp(`(?<!\\w)(${cleanTerms.map(esc).join('|')})(?!\\w)`, 'gi');
  const out = [];
  let last = 0;
  for (const m of raw.matchAll(rx)) {
    const idx = m.index ?? 0;
    if (idx > last) out.push(raw.slice(last, idx));
    out.push(h('mark', {class: 'lh-podcast-hl', text: m[0]}));
    last = idx + m[0].length;
  }
  if (last < raw.length) out.push(raw.slice(last));
  return out.length ? out : [raw];
}

function openRadioScriptDialog(ctx, {courseId, episode, initialOnlyKey = false} = {}) {
  const doc = document;
  const hostRoot = doc.querySelector('.lh-app') || doc.body;
  const existing = hostRoot.querySelector('dialog.lh-radio-dialog');
  if (existing) existing.remove();

  const opener = doc.activeElement;
  let onlyKey = Boolean(initialOnlyKey);
  let searchTxt = '';
  let loadedEp = episode && Array.isArray(episode.turns) && episode.turns.length ? episode : null;
  let loadState = loadedEp ? 'ready' : 'loading';
  let loadErr = '';
  let keyCursor = -1;

  const titleEl = h('h2', {
    class: 'lh-deck-title',
    id: 'lh-radio-dlg-title',
    attrs: {tabindex: '-1'},
    text: `Radio Syntea · Ep. ${episode?.episode_number || ''} — ${episode?.title || 'Podcast Script'}`,
  });
  const metaBadges = h('div', {class: 'lh-row lh-deck-header-meta'},
    episode?.coursebook_cycle ? h('span', {class: 'lh-badge lh-tone-accent', text: `Cycle ${episode.coursebook_cycle}`}) : null,
    episode?.duration_seconds ? h('span', {class: 'lh-badge lh-mono-num', text: `${Math.floor(episode.duration_seconds / 60)}m`}) : null,
    h('button', {
      type: 'button',
      class: 'lh-icon-btn',
      attrs: {'aria-label': 'Close Script Reader', title: 'Close (Esc)'},
      onClick: () => closeDlg(),
      text: '×',
    }));

  const headerZone = h('header', {class: 'lh-deck-header'},
    h('div', {class: 'lh-deck-header-row'}, titleEl, metaBadges));

  const btnAll = button('Full Script', {
    cls: 'lh-deck-filter-chip',
    onClick: () => { onlyKey = false; syncToolbar(); renderTurns(); },
  });
  const btnKey = button('Important Parts Only', {
    cls: 'lh-deck-filter-chip',
    onClick: () => { onlyKey = true; syncToolbar(); renderTurns(); },
  });
  const searchIn = h('input', {
    type: 'search',
    class: 'lh-syntea-search',
    placeholder: 'Search script or concept…',
    onInput: e => { searchTxt = e.target.value; renderTurns(); },
  });
  const filterZone = h('div', {class: 'lh-deck-filters lh-radio-dlg-toolbar'},
    btnAll, btnKey, searchIn);
  const stageZone = h('div', {class: 'lh-deck-stage lh-radio-dlg-stage'});
  const footStatus = h('span', {class: 'lh-small', text: ''});
  const nextKeyBtn = button('Next Key Part →', {
    cls: 'lh-btn-sm',
    onClick: () => {
      const keyNodes = Array.from(stageZone.querySelectorAll('.lh-radio-turn.is-key'));
      if (!keyNodes.length) return;
      keyCursor = (keyCursor + 1) % keyNodes.length;
      const target = keyNodes[keyCursor];
      target.scrollIntoView({behavior: 'smooth', block: 'center'});
      target.classList.add('is-pulse');
      setTimeout(() => target.classList.remove('is-pulse'), 900);
    },
  });
  const footerZone = h('footer', {class: 'lh-deck-footer'},
    nextKeyBtn,
    footStatus,
    button('Close', {primary: true, onClick: () => closeDlg()}));

  const dialog = h('dialog', {
    class: 'lh-dialog lh-deck-dialog lh-radio-dialog',
    attrs: {'aria-labelledby': 'lh-radio-dlg-title', 'aria-modal': 'true'},
  }, headerZone, filterZone, stageZone, footerZone);

  function resolvedTurns() {
    if (loadedEp?.turns?.length) return loadedEp.turns;
    const hls = Array.isArray(episode?.highlights) ? episode.highlights : [];
    if (hls.length) {
      return hls.map((hl, i) => ({
        turn_index: hl.turn_index ?? i,
        speaker: hl.speaker || 'Guest',
        time_sec: hl.time_sec || 0,
        text: hl.text || '',
        is_key: true,
        matched_terms: hl.matched_terms || [],
      }));
    }
    return (Array.isArray(episode?.key_insights) ? episode.key_insights : []).map((txt, i) => ({
      turn_index: i,
      speaker: 'Guest',
      time_sec: 0,
      text: txt,
      is_key: true,
      matched_terms: [],
    }));
  }

  function syncToolbar() {
    const all = resolvedTurns();
    const keyCount = all.filter(t => t.is_key).length;
    btnAll.classList.toggle('primary', !onlyKey);
    btnAll.setAttribute('aria-pressed', String(!onlyKey));
    btnAll.querySelector('span').textContent = `Full Script (${all.length})`;
    btnKey.classList.toggle('primary', onlyKey);
    btnKey.setAttribute('aria-pressed', String(onlyKey));
    btnKey.querySelector('span').textContent = `Important Parts Only (${keyCount})`;
  }

  function renderTurns() {
    if (loadState === 'loading') {
      replace(stageZone, h('p', {class: 'lh-small', text: 'Loading full Radio Syntea episode transcript…'}));
      footStatus.textContent = '';
      nextKeyBtn.disabled = true;
      return;
    }
    const all = resolvedTurns();
    const needle = flat(searchTxt).toLowerCase();
    const visible = all.filter(t => {
      if (onlyKey && !t.is_key) return false;
      if (needle && !String(t.text || '').toLowerCase().includes(needle)
        && !String(t.speaker || '').toLowerCase().includes(needle)) return false;
      return true;
    });
    keyCursor = -1;
    nextKeyBtn.disabled = !visible.some(t => t.is_key);
    footStatus.textContent = loadState === 'error'
      ? `Showing ${visible.length} key highlights (full script unavailable)`
      : `Showing ${visible.length} of ${all.length} turns`;

    if (!visible.length) {
      replace(stageZone, h('div', {class: 'lh-card'},
        h('p', {class: 'lh-small', text: 'No transcript turns match this filter.'}),
        onlyKey ? button('Show Full Script', {primary: true, onClick: () => { onlyKey = false; syncToolbar(); renderTurns(); }}) : null));
      return;
    }

    const cards = visible.map(t => {
      const sp = String(t.speaker || 'Host');
      const terms = Array.isArray(t.matched_terms) ? t.matched_terms : [];
      return h('article', {
        class: `lh-radio-turn is-${sp.toLowerCase()}${t.is_key ? ' is-key' : ''}`,
      },
        h('div', {class: 'lh-radio-turn-head'},
          h('div', {class: 'lh-row', style: {gap: '6px', alignItems: 'center'}},
            h('span', {class: `lh-badge ${sp === 'Guest' ? 'lh-tone-accent' : ''}`.trim(), text: sp}),
            t.time_sec > 0 ? h('span', {class: 'lh-badge lh-mono-num', text: formatClock(t.time_sec)}) : null,
            t.is_key ? h('span', {class: 'lh-badge lh-tone-success', text: 'Key Part'}) : null),
          terms.length ? h('div', {class: 'lh-row', style: {gap: '4px'}},
            ...terms.slice(0, 3).map(term => h('span', {class: 'lh-badge', text: term}))) : null),
        h('p', {class: 'lh-radio-turn-text'}, ...buildHighlightedTextNodes(t.text, terms)));
    });
    replace(stageZone, ...(loadErr ? [h('p', {class: 'lh-small', text: loadErr})] : []), ...cards);
  }

  async function fetchFull() {
    if (loadedEp) {
      syncToolbar();
      renderTurns();
      return;
    }
    if (!ctx?.api || !episode?.episode_number) {
      loadState = 'ready';
      syncToolbar();
      renderTurns();
      return;
    }
    try {
      const full = await ctx.api.get(ctx.api.paths.examPrepPodcast(courseId, episode.episode_number));
      if (full && Array.isArray(full.turns) && full.turns.length) {
        loadedEp = full;
        loadState = 'ready';
      } else {
        loadState = 'ready';
      }
    } catch (err) {
      loadState = 'error';
      loadErr = friendlyError(err, 'Could not load full transcript; showing highlighted excerpts.');
    }
    syncToolbar();
    renderTurns();
  }

  let closed = false;
  function closeDlg() {
    if (closed) return;
    closed = true;
    dialog.removeEventListener('keydown', onKey);
    if (dialog.open && typeof dialog.close === 'function') dialog.close();
    dialog.remove();
    if (opener && opener.isConnected && typeof opener.focus === 'function') opener.focus({preventScroll: true});
  }
  function onKey(e) {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeDlg(); }
    else if (e.key === 'Tab') {
      const items = focusables(dialog);
      if (!items.length) { e.preventDefault(); return; }
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && (doc.activeElement === first || !dialog.contains(doc.activeElement))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }
  dialog.addEventListener('cancel', e => { e.preventDefault(); closeDlg(); });
  dialog.addEventListener('mousedown', e => { if (e.target === dialog) closeDlg(); });
  dialog.addEventListener('keydown', onKey);

  syncToolbar();
  renderTurns();
  hostRoot.appendChild(dialog);
  if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
  titleEl.focus({preventScroll: true});
  fetchFull();
}

function openRecallDeckDialog(ctx, {
  deck,
  title,
  sectionTitle,
  courseId,
  persistDeck,
  markVerdict,
  copyFn,
  onClose,
}) {
  const doc = document;
  const hostRoot = doc.querySelector('.lh-app') || doc.body;
  const existing = hostRoot.querySelector('dialog.lh-recall-dialog');
  if (existing) existing.remove();

  const opener = doc.activeElement;
  let filterMode = 'all';
  let currentIdx = Math.max(0, deck.findIndex(d => d.verdict === null));

  function filtered() {
    if (filterMode === 'unanswered') return deck.filter(d => d.verdict === null);
    if (filterMode === 'wrong') return deck.filter(d => d.verdict === 'wrong');
    if (filterMode === 'right') return deck.filter(d => d.verdict === 'right');
    return deck;
  }

  const titleEl = h('h2', {
    class: 'lh-deck-title',
    id: 'lh-recall-dlg-title',
    dataset: {part: 'recall-dlg-heading'},
    attrs: {tabindex: '-1'},
    text: title,
  });
  const countPill = h('span', {class: 'lh-badge lh-mono-num', text: ''});
  const rightPill = h('span', {class: 'lh-badge lh-tone-success lh-mono-num', hidden: true, text: ''});
  const wrongPill = h('span', {class: 'lh-badge lh-tone-warning lh-mono-num', hidden: true, text: ''});
  const closeBtn = h('button', {
    type: 'button',
    class: 'lh-icon-btn',
    attrs: {'aria-label': 'Close Recall Flashcards', title: 'Close (Esc)'},
    onClick: () => closeDlg(),
    text: '×',
  });
  const progressHost = h('div', {class: 'lh-deck-progress'});
  const headerZone = h('header', {class: 'lh-deck-header'},
    h('div', {class: 'lh-deck-header-row'},
      titleEl,
      h('div', {class: 'lh-row lh-deck-header-meta'}, countPill, rightPill, wrongPill, closeBtn)),
    progressHost);

  const filterZone = h('div', {class: 'lh-deck-filters', attrs: {role: 'toolbar', 'aria-label': 'Filter recall cards'}});
  const stageZone = h('div', {class: 'lh-deck-stage', dataset: {part: 'recall-dlg-stage'}});

  const prevBtn = button('Prev', {icon: 'chevron', cls: 'lh-deck-nav-btn', onClick: () => goTo(currentIdx - 1)});
  const jumpSelect = h('select', {
    class: 'lh-select lh-deck-jump',
    attrs: {'aria-label': 'Jump to recall card'},
    onChange: e => goTo(Number(e.target.value) || 0),
  });
  const restartBtn = button('Restart', {
    icon: 'retry',
    cls: 'lh-btn-sm',
    onClick: () => {
      deck.forEach(d => { d.verdict = null; d.revealed = false; d.pickedChoice = -1; d.scratch = ''; });
      persistDeck();
      filterMode = 'all';
      currentIdx = 0;
      renderFilters();
      renderStage();
    },
  });
  const nextBtn = button('Next', {icon: 'arrow', primary: true, cls: 'lh-deck-nav-btn', onClick: () => goTo(currentIdx + 1)});
  const footerZone = h('footer', {class: 'lh-deck-footer'},
    prevBtn,
    h('div', {class: 'lh-deck-footer-mid'}, jumpSelect, restartBtn),
    nextBtn);

  const dialog = h('dialog', {
    class: 'lh-dialog lh-deck-dialog lh-recall-dialog',
    attrs: {'aria-labelledby': 'lh-recall-dlg-title', 'aria-modal': 'true'},
  }, headerZone, filterZone, stageZone, footerZone);

  function renderFilters() {
    const unans = deck.filter(d => d.verdict === null).length;
    const wrong = deck.filter(d => d.verdict === 'wrong').length;
    const right = deck.filter(d => d.verdict === 'right').length;
    const chips = [
      ['all', `All (${deck.length})`],
      ['unanswered', `Unanswered (${unans})`],
      ['wrong', `To Review (${wrong})`],
      ['right', `Got Right (${right})`],
    ].map(([id, lbl]) => button(lbl, {
      primary: filterMode === id,
      cls: 'lh-deck-filter-chip',
      attrs: {'aria-pressed': String(filterMode === id)},
      onClick: () => { filterMode = id; currentIdx = 0; renderFilters(); renderStage(); },
    }));
    replace(filterZone, ...chips);
  }

  function syncTopStats(list) {
    const rightCount = deck.filter(d => d.verdict === 'right').length;
    const wrongCount = deck.filter(d => d.verdict === 'wrong').length;
    const total = list.length;
    countPill.textContent = total ? `${Math.min(currentIdx + 1, total)} / ${total}` : '0 / 0';
    rightPill.hidden = rightCount === 0;
    rightPill.textContent = `${rightCount} right`;
    wrongPill.hidden = wrongCount === 0;
    wrongPill.textContent = `${wrongCount} to review`;
    const pct = total ? Math.round(((Math.min(currentIdx + 1, total)) / total) * 100) : 0;
    replace(progressHost, bar(pct, {label: 'Recall progress'}));
  }

  function renderStage() {
    const list = filtered();
    if (currentIdx >= list.length) currentIdx = Math.max(0, list.length - 1);
    syncTopStats(list);

    jumpSelect.replaceChildren();
    list.forEach((d, i) => {
      const opt = doc.createElement('option');
      opt.value = String(i);
      const statusMark = d.verdict === 'right' ? '✓ ' : (d.verdict === 'wrong' ? '✗ ' : '');
      opt.textContent = `${statusMark}Card ${i + 1}/${list.length}${d.typeLabel ? ` · ${d.typeLabel}` : ''}`;
      if (i === currentIdx) opt.selected = true;
      jumpSelect.appendChild(opt);
    });
    jumpSelect.disabled = list.length <= 1;
    prevBtn.disabled = currentIdx <= 0;
    nextBtn.disabled = list.length === 0 || currentIdx >= list.length - 1;

    if (!list.length) {
      replace(stageZone, h('div', {class: 'lh-card lh-deck-empty'},
        h('h3', {text: 'No recall cards in this filter'}),
        h('p', {class: 'lh-small', text: 'Switch back to All to review the full recall deck.'}),
        button('Show All Cards', {primary: true, onClick: () => { filterMode = 'all'; currentIdx = 0; renderFilters(); renderStage(); }})));
      return;
    }

    const item = list[currentIdx];
    const cardHead = h('div', {class: 'lh-row lh-between', style: {alignItems: 'center', gap: '8px'}},
      h('div', {class: 'lh-row', style: {gap: '6px'}},
        h('span', {class: 'lh-badge lh-tone-accent', text: `Card ${currentIdx + 1} of ${list.length}`}),
        item.typeLabel ? h('span', {class: 'lh-badge', text: `Type: ${item.typeLabel}`}) : null),
      h('div', {class: 'lh-row', style: {gap: '6px'}},
        button('Ask tutor', {icon: 'chat', cls: 'lh-btn-sm', onClick: () => {
          closeDlg();
          askTutor(ctx, courseId, practiceAskText(item.qa, sectionTitle));
        }}),
        button('Copy', {icon: 'copy', cls: 'lh-btn-sm', onClick: () => copyFn(flat(item.qClone.textContent || ''), 'Question copied.')})));

    const qBox = h('div', {class: 'lh-recall-q'}, item.qClone.cloneNode(true));
    const choiceList = item.choices.length
      ? h('ul', {class: 'lh-recall-choices'}, item.choices.map((cNode, cIdx) =>
          h('li', null, h('button', {
            type: 'button',
            class: 'lh-recall-choice',
            attrs: {'aria-pressed': String(item.pickedChoice === cIdx)},
            onClick: () => { item.pickedChoice = cIdx; item.revealed = true; persistDeck(); renderStage(); },
          }, h('strong', {text: `${String.fromCharCode(65 + cIdx)}.`}), typeof cNode === 'string' ? h('span', {text: cNode}) : cNode.cloneNode(true)))))
      : h('textarea', {
          class: 'lh-input lh-recall-scratch',
          placeholder: 'Write or think through your answer before checking…',
          value: item.scratch,
          onInput: e => { item.scratch = e.target.value; persistDeck(); },
        });

    const hintBox = item.hintBody.length
      ? h('details', {class: 'lh-hint'}, h('summary', {text: 'Need a hint first?'}), ...item.hintBody.map(n => n.cloneNode(true)))
      : null;

    const revealRow = !item.revealed
      ? h('div', {class: 'lh-row', style: {gap: '8px'}},
          button('Check answer & explanation', {icon: 'check', primary: true, attrs: {'data-part': 'recall-reveal'},
            onClick: () => { item.revealed = true; persistDeck(); renderStage(); }}),
          button('Ask the tutor for a hint', {icon: 'chat', attrs: {'data-part': 'recall-tutor-hint'},
            onClick: () => { closeDlg(); askTutor(ctx, courseId, practiceAskText(item.qa, sectionTitle)); }}))
      : null;

    const answerStage = item.revealed ? h('div', {class: 'lh-recall-a', dataset: {verdict: item.verdict || 'pending'}},
      h('div', {class: 'lh-recall-verdict-row'},
        h('strong', {text: item.verdict === 'right' ? '✓ Marked as right — great recall!'
          : item.verdict === 'wrong' ? '✗ Needs review — see why below or ask the tutor:'
          : 'Did your answer match the key idea?'}),
        h('div', {class: 'lh-row', style: {gap: '6px'}},
          button('I got it right', {icon: 'check', primary: item.verdict === 'right', attrs: {'data-part': 'recall-right'},
            onClick: async () => { await markVerdict(item, 'right'); renderFilters(); renderStage(); }}),
          button('I got it wrong · Explain why', {primary: item.verdict === 'wrong', attrs: {'data-part': 'recall-wrong'},
            onClick: async () => { await markVerdict(item, 'wrong'); renderFilters(); renderStage(); }}))),
      h('div', {class: 'lh-recall-explain'}, ...item.ansNodes.map(n => n.cloneNode(true))),
      h('div', {class: 'lh-row'},
        button('Ask the tutor to explain this', {icon: 'chat', attrs: {'data-part': 'recall-tutor'},
          onClick: () => { closeDlg(); askTutor(ctx, courseId, practiceAskText(item.qa, sectionTitle)); }}))) : null;

    replace(stageZone, h('div', {class: 'lh-recall-card'}, cardHead, qBox, choiceList, hintBox, revealRow, answerStage));
    stageZone.scrollTop = 0;
  }

  function goTo(idx) {
    const list = filtered();
    if (!list.length) return;
    currentIdx = Math.max(0, Math.min(list.length - 1, idx));
    renderStage();
  }

  let closed = false;
  function closeDlg() {
    if (closed) return;
    closed = true;
    dialog.removeEventListener('keydown', onKey);
    if (dialog.open && typeof dialog.close === 'function') dialog.close();
    dialog.remove();
    if (opener && opener.isConnected && typeof opener.focus === 'function') opener.focus({preventScroll: true});
    onClose?.();
  }

  function onKey(e) {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeDlg(); return; }
    if (e.key === 'Tab') {
      const items = focusables(dialog);
      if (!items.length) { e.preventDefault(); return; }
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && (doc.activeElement === first || !dialog.contains(doc.activeElement))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
      return;
    }
    const tag = doc.activeElement?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); goTo(currentIdx - 1); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); goTo(currentIdx + 1); }
    else if (e.key === 'r' || e.key === 'R') {
      const item = filtered()[currentIdx];
      if (item) { e.preventDefault(); item.revealed = !item.revealed; persistDeck(); renderStage(); }
    }
  }

  dialog.addEventListener('cancel', e => { e.preventDefault(); closeDlg(); });
  dialog.addEventListener('mousedown', e => { if (e.target === dialog) closeDlg(); });
  dialog.addEventListener('keydown', onKey);

  renderFilters();
  renderStage();
  hostRoot.appendChild(dialog);
  if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
  titleEl.focus({preventScroll: true});
  return {close: closeDlg};
}

/** The outline with local ticks applied; the same object when nothing changes. */
export const withTicks = (outline, done) => applyDoneTicks(outline, done);

/** Previous and next section across units, from the outline the sidebar shows. */
export function neighbours(outline, sectionId) {
  const flat = (outline?.units || []).flatMap(u => u.sections.map(s => ({unit: u, section: s})));
  const i = flat.findIndex(x => x.section.id === sectionId);
  return i < 0 ? {prev: null, next: null} : {prev: flat[i - 1] || null, next: flat[i + 1] || null};
}

/** Plain text to read aloud: the lesson without hidden answers, math sources or drawings. */
export function listenText(root) {
  const copy = root.cloneNode(true);
  copy.querySelectorAll(SKIP_SPEECH_SEL).forEach(n => n.remove());
  copy.querySelectorAll('p, li, h4, h5, dt, dd, tr').forEach(n => n.append('. '));
  return copy.textContent.replace(/\s+/g, ' ').replace(/(\.\s*){2,}/g, '. ').trim();
}

/** Speech chunks short enough for every browser voice (some stop at ~250 characters). */
export function speechChunks(text, max = 220) {
  const out = [];
  for (const sentence of String(text || '').match(/[^.!?]+[.!?]*\s*/g) || []) {
    let s = sentence.trim();
    while (s.length > max) { const cut = s.lastIndexOf(' ', max) > 40 ? s.lastIndexOf(' ', max) : max; out.push(s.slice(0, cut)); s = s.slice(cut).trim(); }
    if (s) out.push(s);
  }
  return out;
}

export function priorityBadge(value) {
  const hit = PRIORITY.find(([rx]) => rx.test(String(value || '')));
  return hit ? h('span', {class: `lh-badge${hit[2] ? ' lh-tone-' + hit[2] : ''}`, text: hit[1]}) : null;
}


export function mount(el, ctx, {win = window} = {}) {
  const {api, store, navigate, toast, studyTools, studyMedia, findTools} = ctx;
  ensureStyles(el);
  const lessonFind = createLessonFind(el);
  const storage = safeStorage(win);
  const speech = win.speechSynthesis && typeof win.SpeechSynthesisUtterance === 'function' ? win.speechSynthesis : null;
  const isFileHarness = win.location?.protocol === 'file:';
  let seq = 0, shownKey = '', speaking = false, speakRunId = 0, activeAudio = null;
  let listeningStudios = null;
  let narrationReady = null, voiceCfgCache = null, disposed = false, pop = null, data = null, pendingAnchor = null;

  const onVoiceChanged = () => { voiceCfgCache = null; narrationReady = null; };
  try { win.addEventListener?.('learning-hub:voice-settings-changed', onVoiceChanged); } catch { /* ignore */ }

  const listen = button('Listen', {icon: 'listen', attrs: {'aria-label': 'Listen', 'aria-pressed': 'false', title: 'Read this section aloud with live text highlighting'}, onClick: toggleListen});
  if (!speech && isFileHarness) listen.disabled = true;
  const tick = button('Mark section as done', {icon: 'check', cls: 'lh-complete-section',
    attrs: {'aria-label': 'Mark section as done', 'aria-pressed': 'false', title: 'Mark or unmark this section as completed'}, onClick: toggleTick});
  const tickUnit = button('Complete unit', {icon: 'unit-complete', cls: 'lh-complete-unit',
    attrs: {'aria-label': 'Complete unit', 'aria-pressed': 'false', title: 'Mark or unmark every section in this unit as completed'}, onClick: toggleUnitTick});
  studyTools?.replaceChildren(tick, tickUnit);
  findTools?.append(lessonFind.trigger);
  const studyWrap = h('div', {class: 'lh-study'});

  function sectionSpec(hit, targetId = '') {
    if (!hit?.section) return null;
    const num = hit.section.number || `${hit.unit?.number || (Number(hit.unitIndex) + 1)}.${Number(hit.sectionIndex) + 1}`;
    return {
      id: hit.section.id,
      number: String(num),
      title: hit.section.title || '',
      unitId: hit.unit?.id || '',
      unitTitle: hit.unit?.title || '',
      targetId: targetId || '',
    };
  }

  function handleGuideSelectSection(spec) {
    const s = store.get();
    const match = resolveSectionBySpec(s.course?.outline, spec);
    if (!match) return;
    if (s.route.unit !== match.unit.id || s.route.section !== match.section.id || s.route.view !== 'study') {
      navigate({unit: match.unit.id, section: match.section.id, view: 'study'});
    }
  }

  const dockToggle = button('Guide panel', {icon: 'panel', attrs: {'aria-label': 'Guide panel', 'aria-pressed': 'false', 'data-part': 'guide-side-toggle',
    title: 'Open or close the study guide in a resizable side panel beside your lesson'},
    onClick: () => {
      const s = store.get();
      guideDock.toggle(s.course.id, s.course.detail?.title || '', sectionSpec(current(s)));
    }});
  const guideDock = createGuideDock(ctx, {
    container: studyWrap,
    win,
    storage,
    onStateChange: open => dockToggle.setAttribute('aria-pressed', String(open)),
    onSelectSection: handleGuideSelectSection,
    onFullScreen: (cid, lbl, sec) => openGuide(ctx, cid || store.get().course.id, {
      win, title: 'Study guide', label: lbl || store.get().course.detail?.title || '',
      section: sec || sectionSpec(current(store.get())),
      onSelectSection: handleGuideSelectSection,
      onDock: () => guideDock.open(cid || store.get().course.id, lbl || store.get().course.detail?.title || '', sec || sectionSpec(current(store.get()))),
    }),
  });
  const preview = button('Study guide', {icon: 'book', attrs: {'aria-label': 'Study guide'}, title: 'Open this course’s full study guide',
    onClick: () => {
      const s = store.get();
      const sec = sectionSpec(current(s));
      openGuide(ctx, s.course.id, {
        win, title: 'Study guide', label: s.course.detail?.title || '',
        section: sec,
        onSelectSection: handleGuideSelectSection,
        onDock: () => guideDock.open(s.course.id, s.course.detail?.title || '', sec),
      });
    }});
  studyMedia?.replaceChildren(listen, preview, dockToggle);
  const meta = h('div', {class: 'lh-meta', dataset: {part: 'meta'}});
  const tabBar = h('div', {class: 'lh-study-tabs', attrs: {role: 'tablist', 'aria-label': 'Study workspace sections'}});
  const paneLesson = h('div', {class: 'lh-study-pane', id: uid('lh-study-pane'), attrs: {role: 'tabpanel'}, dataset: {pane: 'lesson'}});
  const paneWorked = h('div', {class: 'lh-study-pane', id: uid('lh-study-pane'), attrs: {role: 'tabpanel'}, dataset: {pane: 'worked'}, hidden: true});
  const paneExercises = h('div', {class: 'lh-study-pane', id: uid('lh-study-pane'), attrs: {role: 'tabpanel'}, dataset: {pane: 'exercises'}, hidden: true});
  const paneSyntea = h('div', {class: 'lh-study-pane', id: uid('lh-study-pane'), attrs: {role: 'tabpanel'}, dataset: {pane: 'syntea'}, hidden: true});
  tabBar.addEventListener('keydown', e => {
    const tabs = Array.from(tabBar.querySelectorAll('[role="tab"]'));
    const cur = tabs.indexOf(e.target.closest?.('[role="tab"]'));
    if (cur < 0) return;
    let next = -1;
    if (e.key === 'ArrowRight') next = (cur + 1) % tabs.length;
    else if (e.key === 'ArrowLeft') next = (cur - 1 + tabs.length) % tabs.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = tabs.length - 1;
    if (next >= 0) {
      e.preventDefault();
      tabs[next].focus();
      setStudyTab(tabs[next].dataset.tab);
    }
  });
  let activeStudyTab = 'lesson';
  let synteaSeq = 0;
  let synteaInFlight = false;
  let lastSynteaHit = null;
  let lastSynteaPill = null;
  let synteaSectionCtrl = null;
  let resumeDeckState = null;
  let conceptPop = null;
  let appliedSynteaJumpSeq = 0;
  const synteaCache = new Map(); // courseId -> {overview, byKey: Map}
  const synteaRunsByCourse = new Map(); // courseId -> Map(qid -> state)
  function getCourseRun(courseId) {
    if (!courseId) return new Map();
    if (!synteaRunsByCourse.has(courseId)) {
      synteaRunsByCourse.set(courseId, loadSynteaRun(storage, courseId));
    }
    return synteaRunsByCourse.get(courseId);
  }
  function persistCourseRun(courseId) {
    if (!courseId) return;
    saveSynteaRun(storage, courseId, getCourseRun(courseId));
  }
  const listenNote = h('p', {class: 'lh-small lh-listen-note', hidden: true, dataset: {part: 'listen-note'}});
  const reader = h('div', {class: 'lh-reader', attrs: {tabindex: '-1', 'aria-live': 'off'}, dataset: {part: 'reader'}});
  const nav = h('nav', {class: 'lh-reader-nav', attrs: {'aria-label': 'Previous and next section'}});
  const status = h('div', {attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'status'}});
  const card = h('article', {class: 'lh-card', attrs: {'aria-label': 'Study'}},
    studyMedia ? null : h('div', {class: 'lh-toolbar'}, listen, preview, dockToggle), listenNote, meta, tabBar, status, reader, nav);
  const unitSlides = createUnitSlides(api);
  card.insertBefore(unitSlides.el, tabBar);
  const upNext = h('div', {class: 'lh-card', dataset: {part: 'up-next'}});
  const practise = h('div', {class: 'lh-card'}, h('h2', {text: 'Practise this section'}),
    h('p', {class: 'lh-small', text: 'Questions and cards built from this section, or a question of your own for the tutor.'}),
    h('div', {class: 'lh-stack'},
      button('Practice this section', {icon: 'target', primary: true, onClick: () => navigate({view: 'practice'})}),
      button('Exam-style exercises', {icon: 'sparkle', onClick: () => { setStudyTab('exercises'); card.scrollIntoView({behavior: 'smooth', block: 'start'}); }}),
      button('Ask the tutor about it', {icon: 'chat', onClick: () => navigate({view: 'tutor'})}),
      button('Practise aloud in Gemini Live', {icon: 'mic', attrs: {'data-part': 'study-live-prompt',
        title: 'Open and copy a Gemini Live voice-tutor prompt for this exact section'},
        onClick: () => copyGeminiLivePrompt(ctx)})));
  const side = h('aside', {class: 'lh-study-side', attrs: {'aria-label': 'Next steps'}}, practise, upNext);
  studyWrap.append(card, guideDock.el, side);
  el.append(lessonFind.bar, studyWrap);

  function cleanNodeSpeechText(node) {
    const copy = node.cloneNode(true);
    copy.querySelectorAll(SKIP_SPEECH_SEL).forEach(n => n.remove());
    return copy.textContent.replace(/\s+/g, ' ').trim();
  }

  function clearSpeechClasses({resetDone = false} = {}) {
    for (const seg of reader.querySelectorAll('.lh-speech-active')) seg.classList.remove('lh-speech-active');
    if (resetDone) {
      for (const seg of reader.querySelectorAll('.lh-speech-done')) seg.classList.remove('lh-speech-done');
    }
  }

  function prepareSpeechSegments() {
    clearSpeechClasses({resetDone: true});
    const segments = [];
    const blocks = Array.from(reader.querySelectorAll('p, li, h4, h5, dt, dd, tr')).filter(b => {
      if (b.closest(SKIP_SPEECH_SEL)) return false;
      return !b.querySelector('p, li, h4, h5, dt, dd, tr');
    });
    for (const block of blocks) {
      const txt = cleanNodeSpeechText(block);
      const chunks = speechChunks(txt, 220);
      if (!chunks.length) continue;
      if (block.childElementCount === 0 && chunks.length > 1) {
        block.replaceChildren();
        chunks.forEach((chunk, idx) => {
          if (idx > 0) block.appendChild(el.ownerDocument.createTextNode(' '));
          const span = h('span', {class: 'lh-read-seg', text: chunk});
          block.appendChild(span);
          segments.push({text: chunk, el: span});
        });
      } else {
        block.classList.add('lh-read-seg');
        for (const chunk of chunks) segments.push({text: chunk, el: block});
      }
    }
    return segments;
  }

  function markSpeechSegment(segments, activeIndex) {
    for (let j = 0; j < segments.length; j += 1) {
      const node = segments[j]?.el;
      if (!node) continue;
      node.classList.remove('lh-speech-active');
      if (j < activeIndex) node.classList.add('lh-speech-done');
      else node.classList.remove('lh-speech-done');
    }
    const active = segments[activeIndex]?.el;
    if (active) {
      active.classList.remove('lh-speech-done');
      active.classList.add('lh-speech-active');
      if (typeof active.getBoundingClientRect === 'function' && typeof active.scrollIntoView === 'function') {
        const r = active.getBoundingClientRect();
        if (r.top < 70 || r.bottom > (win.innerHeight || 900) - 70) {
          try { active.scrollIntoView({block: 'nearest', behavior: 'smooth'}); } catch { /* ignore */ }
        }
      }
    }
  }

  function finishSpeechSegments(segments) {
    for (const s of segments) {
      if (s?.el) {
        s.el.classList.remove('lh-speech-active');
        s.el.classList.add('lh-speech-done');
      }
    }
  }

  function stopSpeaking({clearDone = false} = {}) {
    speakRunId += 1;
    if (activeAudio) {
      try { activeAudio.pause(); activeAudio.src = ''; } catch { /* ignore */ }
      activeAudio = null;
    }
    if (speech && speaking) {
      try { speech.cancel(); } catch { /* ignore */ }
    }
    speaking = false;
    clearSpeechClasses({resetDone: clearDone});
    listen.setAttribute('aria-pressed', 'false');
    listen.setAttribute('aria-label', 'Listen');
    listen.querySelector('span').textContent = 'Listen';
  }

  async function resolveNeuralVoice(lang) {
    const fallback = lang === 'de'
      ? {engine: 'qwen3-tts-local', voice: 'Serena'}
      : {engine: 'kokoro-mlx-local', voice: 'af_heart'};
    if (!voiceCfgCache) {
      try { voiceCfgCache = await api.get(api.paths.contentSettings()); } catch { voiceCfgCache = null; }
    }
    const settings = voiceCfgCache?.settings?.narration;
    const rawEngines = voiceCfgCache?.engines;
    const engines = Array.isArray(rawEngines)
      ? Object.fromEntries(rawEngines.map(row => [row.engine, row]))
      : (rawEngines || {});
    if (settings) {
      const eng = settings.engine;
      const v = lang === 'de' ? settings.voice_de : settings.voice_en;
      if (eng && eng !== 'macos-say' && v && engines[eng]?.state === 'ready' && (engines[eng]?.languages || []).includes(lang)) {
        return {engine: eng, voice: v};
      }
    }
    if (lang === 'en' && engines['kokoro-mlx-local']?.state === 'ready') {
      const voices = engines['kokoro-mlx-local']?.voices?.en || [];
      return {engine: 'kokoro-mlx-local', voice: voices.includes('af_heart') ? 'af_heart' : (voices[0] || 'af_heart')};
    }
    if (lang === 'de' && engines['qwen3-tts-local']?.state === 'ready') {
      const voices = engines['qwen3-tts-local']?.voices?.de || [];
      return {engine: 'qwen3-tts-local', voice: voices.includes('Serena') ? 'Serena' : (voices[0] || 'Serena')};
    }
    return fallback;
  }

  async function synthesizeNeuralChunk(text, lang, cfg, runId) {
    const started = await api.post(api.paths.contentPreviews(), {
      engine: cfg.engine,
      voice: cfg.voice,
      language: lang,
      text: String(text || '').slice(0, 290),
    });
    const id = started?.preview?.preview_id;
    if (!id) throw new Error('No preview id');
    for (let tries = 0; tries < 80; tries += 1) {
      if (disposed || !speaking || runId !== speakRunId) return null;
      const seen = await api.get(api.paths.contentPreview(id));
      const st = seen?.preview?.state;
      if (st === 'ready') return api.paths.contentPreviewAudio(id);
      if (st === 'failed') throw new Error(seen?.preview?.error || 'Preview failed');
      await new Promise(r => win.setTimeout(r, 220));
    }
    throw new Error('Preview timed out');
  }

  function speakWithBrowser(segments, startIndex = 0, runId = speakRunId) {
    if (!speech) { stopSpeaking(); return; }
    speech.cancel();
    markSpeechSegment(segments, startIndex);
    for (let i = startIndex; i < segments.length; i += 1) {
      const u = new win.SpeechSynthesisUtterance(segments[i].text);
      u.lang = ['german', 'german-c1'].includes(store.get().course.id) ? 'de' : ((el.closest('[lang]')?.getAttribute('lang')) || 'en');
      u.onstart = () => {
        if (speaking && runId === speakRunId) markSpeechSegment(segments, i);
      };
      u.onend = () => {
        if (!speaking || runId !== speakRunId) return;
        if (i + 1 < segments.length) markSpeechSegment(segments, i + 1);
        else { finishSpeechSegments(segments); stopSpeaking(); }
      };
      speech.speak(u);
    }
  }

  async function speakWithNeuralModel(segments, runId) {
    const lang = ['german', 'german-c1'].includes(store.get().course.id) ? 'de' : 'en';
    const cfg = await resolveNeuralVoice(lang);
    if (disposed || !speaking || runId !== speakRunId) return;
    let nextAudioPromise = synthesizeNeuralChunk(segments[0].text, lang, cfg, runId);
    for (let i = 0; i < segments.length; i += 1) {
      if (disposed || !speaking || runId !== speakRunId) return;
      markSpeechSegment(segments, i);
      let audioUrl = null;
      try {
        audioUrl = await nextAudioPromise;
      } catch {
        if (speaking && runId === speakRunId && speech) {
          speakWithBrowser(segments, i, runId);
        } else if (speaking && runId === speakRunId) {
          stopSpeaking();
        }
        return;
      }
      if (disposed || !speaking || runId !== speakRunId || !audioUrl) return;
      if (i + 1 < segments.length) {
        nextAudioPromise = synthesizeNeuralChunk(segments[i + 1].text, lang, cfg, runId);
      }
      await new Promise((resolve, reject) => {
        const audio = new win.Audio(audioUrl);
        activeAudio = audio;
        audio.onended = () => { activeAudio = null; resolve(); };
        audio.onerror = err => { activeAudio = null; reject(err); };
        const p = audio.play();
        if (p && typeof p.catch === 'function') p.catch(reject);
      }).catch(() => {
        if (speaking && runId === speakRunId && speech) speakWithBrowser(segments, i, runId);
        else if (speaking && runId === speakRunId) stopSpeaking();
      });
      if (!speaking || runId !== speakRunId) return;
    }
    if (speaking && runId === speakRunId) {
      finishSpeechSegments(segments);
      stopSpeaking();
    }
  }

  function toggleListen() {
    if (speaking) { stopSpeaking(); return; }
    listeningStudios?.stop();
    const rawChunks = speechChunks(listenText(reader));
    if (!rawChunks.length) return;
    const prepared = prepareSpeechSegments();
    const segments = prepared.length ? prepared : rawChunks.map(text => ({text, el: null}));
    const runId = ++speakRunId;
    speaking = true;
    listen.setAttribute('aria-pressed', 'true');
    listen.setAttribute('aria-label', 'Stop reading');
    listen.querySelector('span').textContent = 'Stop reading';
    const useBrowserDirectly = isFileHarness || Array.isArray(speech?.spoken) || (!narrationReady && !!speech && narrationReady !== null);
    if (useBrowserDirectly) {
      const browserSegs = Array.isArray(speech?.spoken)
        ? rawChunks.map((text, idx) => ({text, el: segments[Math.min(idx, segments.length - 1)]?.el || null}))
        : segments;
      speakWithBrowser(browserSegs, 0, runId);
    } else {
      speakWithNeuralModel(segments, runId);
    }
  }

  function current(s) {
    const hit = s.course.state === 'ready' && s.route.unit ? findSection(s.course.outline, s.route.unit, s.route.section) : null;
    return hit && hit.section ? hit : null;
  }

  function renderTick(s) {
    const hit = current(s);
    const done = !!hit?.section.done;
    tick.setAttribute('aria-pressed', String(done));
    tick.setAttribute('aria-label', done ? 'Done' : 'Mark section as done');
    tick.querySelector('span').textContent = done ? 'Done' : 'Mark section as done';
    tick.disabled = !hit;
    const unitSections = hit?.unit?.sections || [];
    const unitDone = unitSections.length > 0 && unitSections.every(x => !!x.done);
    tickUnit.setAttribute('aria-pressed', String(unitDone));
    tickUnit.setAttribute('aria-label', unitDone ? 'Unit completed' : 'Complete unit');
    tickUnit.querySelector('span').textContent = unitDone ? 'Unit completed' : 'Complete unit';
    tickUnit.disabled = !hit || !unitSections.length;
  }
  function persistDoneSections(s, sectionIds, done, doneMessage) {
    const ids = (sectionIds || []).filter(Boolean);
    if (!s?.course?.id || !s?.course?.outline || !ids.length) return;
    const local = readDone(storage, s.course.id);
    for (const id of ids) {
      if (done) local.add(id); else local.delete(id);
    }
    writeDone(storage, s.course.id, local);
    const idSet = new Set(ids);
    const units = s.course.outline.units.map(u => {
      const touched = u.sections.some(x => idSet.has(x.id));
      return touched ? {...u, sections: u.sections.map(x => (idSet.has(x.id) ? {...x, done: !!done, local: true} : x))} : u;
    });
    const nextOutline = {...s.course.outline, units};
    writeCourseProgress(storage, s.course.id, outlineStats(nextOutline));
    store.set({course: {...s.course, outline: nextOutline}});
    toast(doneMessage);
    if (api?.post && api.paths?.doneSections) {
      api.post(api.paths.doneSections(s.course.id), {section_ids: ids, done: !!done})
        .then(resp => {
          if (disposed || !resp) return;
          const doneCount = typeof resp.sections_done === 'number'
            ? resp.sections_done
            : (Array.isArray(resp.done_sections) ? resp.done_sections.length : null);
          if (doneCount === null) return;
          const cur = store.get();
          const list = (cur.courses?.list || []).map(c => (c.id !== s.course.id ? c : {
            ...c,
            sectionsDone: Number(doneCount),
            sectionsTotal: Number(resp.sections_total ?? c.sectionsTotal ?? 0),
            status: ((resp.sections_total ?? c.sectionsTotal) && doneCount >= (resp.sections_total ?? c.sectionsTotal)) ? 'completed' : c.status,
          }));
          store.set({courses: {...cur.courses, list}});
        })
        .catch(() => { /* local ticks are saved and synced on next load */ });
    }
  }
  function toggleTick() {
    const s = store.get(), hit = current(s);
    if (!hit) return;
    const nextDone = !hit.section.done;
    persistDoneSections(s, [hit.section.id], nextDone, nextDone ? 'Section marked as done.' : 'Section marked as not done.');
  }
  function toggleUnitTick() {
    const s = store.get(), hit = current(s);
    const unitSections = hit?.unit?.sections || [];
    if (!hit || !unitSections.length) return;
    const unitDone = unitSections.every(x => !!x.done);
    const nextDone = !unitDone;
    const title = hit.unit?.title || 'Unit';
    persistDoneSections(
      s,
      unitSections.map(x => x.id),
      nextDone,
      nextDone ? `${title} marked as done.` : `${title} marked as not done.`,
    );
  }

  function renderSide(s, hit) {
    const {prev, next} = neighbours(s.course.outline, hit.section.id);
    replace(nav,
      prev ? button(prev.section.title, {icon: 'chevron', cls: 'lh-prev', attrs: {title: `Previous: ${prev.section.title}`}, onClick: () => navigate({unit: prev.unit.id, section: prev.section.id})}) : h('span'),
      next ? button(next.section.title, {icon: 'arrow', primary: true, cls: 'lh-next', attrs: {title: `Next: ${next.section.title}`}, onClick: () => navigate({unit: next.unit.id, section: next.section.id})}) : h('span'));
    replace(upNext, h('p', {class: 'lh-kicker', text: 'Up next'}),
      next ? [h('h3', {text: next.section.title}), h('p', {class: 'lh-small', text: next.unit.id === hit.unit.id ? 'Later in this unit' : `Next unit · ${next.unit.title}`}),
        button('Continue', {icon: 'arrow', onClick: () => navigate({unit: next.unit.id, section: next.section.id})})]
        : h('p', {class: 'lh-small', text: 'This is the last section of the course.'}));
  }

  function closePop() { if (pop) { pop.remove(); pop = null; } }
  function focusAnchor(id) {
    const target = Array.from(reader.querySelectorAll('[id]')).find(n => n.id === id);
    if (!target) return false;
    if (paneWorked.contains(target)) setStudyTab('worked');
    else if (paneExercises.contains(target)) setStudyTab('exercises');
    if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
    target.scrollIntoView({block: 'center'});
    target.focus({preventScroll: true});
    return (target.ownerDocument || win.document).activeElement === target;
  }
  reader.addEventListener('click', e => {
    const zoom = e.target.closest('button.zoom');
    if (zoom && reader.contains(zoom)) {
      const svg = zoom.closest('.visual, figure')?.querySelector('svg');
      if (svg) ctx.dialog({title: svg.querySelector('title')?.textContent || 'Diagram', className: 'lh-zoom',
        body: () => h('div', {class: 'lh-reader lh-zoom-body'}, svg.cloneNode(true))});
      return;
    }
    const a = e.target.closest('a[href^="#"]');
    if (!a || !reader.contains(a)) return;
    e.preventDefault(); // in-guide anchors must never move the app's own hash route
    const id = a.getAttribute('href').slice(1);
    const entry = data?.glossary?.[id];
    closePop();
    if (entry) {
      pop = h('div', {class: 'lh-gloss-pop', attrs: {role: 'dialog', 'aria-label': entry.term}, dataset: {part: 'glossary'}},
        h('strong', {text: entry.term}), h('span', {text: entry.definition || 'No definition is given for this term.'}));
      const box = card.getBoundingClientRect(), r = a.getBoundingClientRect();
      pop.style.left = `${Math.max(8, r.left - box.left)}px`; pop.style.top = `${r.bottom - box.top + 6}px`;
      card.style.position = 'relative'; card.appendChild(pop);
      const popBox = pop.getBoundingClientRect();
      pop.style.left = `${Math.max(8, Math.min(parseFloat(pop.style.left), box.width - popBox.width - 8))}px`;
      const below = r.bottom - box.top + 6;
      if (below + popBox.height > box.height - 8) {
        pop.style.top = `${Math.max(8, r.top - box.top - popBox.height - 6)}px`;
      }
      return;
    }
    if (focusAnchor(id)) {
      if (guideDock.isOpen()) {
        const hit = current(store.get());
        if (hit) guideDock.syncSection(sectionSpec(hit, id));
      }
      return;
    }
    const ref = a.getAttribute('data-ref') || '';
    const numMatch = flat(a.textContent || '').match(/\b(\d+(?:\.\d+)+)\b/);
    const match = resolveSectionBySpec(store.get().course?.outline, {
      id,
      ref,
      number: numMatch ? numMatch[1] : '',
    });
    if (match) {
      pendingAnchor = {course: store.get().course.id, section: match.section.id, id};
      guideDock.syncSection(sectionSpec(match, id));
      navigate({unit: match.unit.id, section: match.section.id, view: 'study'});
    }
  });
  function closeConceptPop() {
    if (conceptPop) { conceptPop.remove(); conceptPop = null; }
  }
  function openConceptPopover(markEl, rawQuery) {
    closeConceptPop();
    const query = flat(rawQuery || markEl?.dataset?.conceptQuery || markEl?.textContent || '');
    if (!query) return;
    const ctrl = synteaSectionCtrl;
    const pool = ctrl?.getAllLoadedQuestions?.() || [];
    const matched = filterSynteaQuestions(pool, {conceptQuery: query});
    const mcqs = matched.filter(q => q.question_type === 'mcq');
    const oes = matched.filter(q => q.question_type === 'open_ended');
    const doc = el.ownerDocument;
    conceptPop = h('div', {
      class: 'lh-concept-pop',
      attrs: {role: 'dialog', 'aria-label': `Syntea questions for ${query}`},
      dataset: {part: 'concept-pop'},
    },
      h('div', {class: 'lh-row lh-between'},
        h('strong', {text: query}),
        button('×', {cls: 'lh-btn-sm', attrs: {'aria-label': 'Close concept popup'}, onClick: closeConceptPop})),
      h('p', {class: 'lh-small', style: {margin: '0'},
        text: matched.length
          ? `${matched.length} matching Syntea questions (${mcqs.length} MCQ · ${oes.length} Open-Ended)`
          : 'No exact concept match in this section yet — open all section/course Syntea Qs:'}),
      h('div', {class: 'lh-row', style: {gap: '6px', flexWrap: 'wrap'}},
        matched.length ? button(`Launch Card Deck (${matched.length})`, {
          icon: 'sparkle', primary: true, cls: 'lh-btn-sm',
          onClick: () => { closeConceptPop(); ctrl?.openDeck({conceptQuery: query, filterMode: 'all'}); },
        }) : button('Open Section Card Deck', {
          icon: 'sparkle', primary: true, cls: 'lh-btn-sm',
          onClick: () => { closeConceptPop(); ctrl?.openDeck({filterMode: 'all'}); },
        }),
        oes.length ? button(`Open-Ended (${oes.length})`, {
          cls: 'lh-btn-sm',
          onClick: () => { closeConceptPop(); ctrl?.openDeck({conceptQuery: query, filterMode: 'open_ended'}); },
        }) : null,
        mcqs.length ? button(`MCQs (${mcqs.length})`, {
          cls: 'lh-btn-sm',
          onClick: () => { closeConceptPop(); ctrl?.openDeck({conceptQuery: query, filterMode: 'mcq'}); },
        }) : null,
        ctrl ? button('Open in Syntea Tab', {
          cls: 'lh-btn-sm',
          onClick: () => {
            closeConceptPop();
            ctrl.applyFilterAndOpen({conceptQuery: matched.length ? query : '', searchText: matched.length ? '' : query, filterMode: 'all'});
          },
        }) : null));
    const box = card.getBoundingClientRect(), r = markEl.getBoundingClientRect();
    card.style.position = 'relative';
    conceptPop.style.left = `${Math.max(8, r.left - box.left)}px`;
    conceptPop.style.top = `${r.bottom - box.top + 6}px`;
    card.appendChild(conceptPop);
    const popBox = conceptPop.getBoundingClientRect();
    conceptPop.style.left = `${Math.max(8, Math.min(parseFloat(conceptPop.style.left), box.width - popBox.width - 8))}px`;
    if (r.bottom - box.top + 6 + popBox.height > box.height - 8) {
      conceptPop.style.top = `${Math.max(8, r.top - box.top - popBox.height - 6)}px`;
    }
    doc.defaultView?.requestAnimationFrame?.(() => { conceptPop?.querySelector('button')?.focus?.({preventScroll: true}); });
  }
  paneLesson.addEventListener('click', e => {
    const mk = e.target.closest?.('mark.lh-concept-mark');
    if (!mk) return;
    e.preventDefault();
    e.stopPropagation();
    openConceptPopover(mk, mk.dataset.conceptQuery || mk.textContent);
  });
  paneLesson.addEventListener('keydown', e => {
    const mk = e.target.closest?.('mark.lh-concept-mark');
    if (!mk || (e.key !== 'Enter' && e.key !== ' ')) return;
    e.preventDefault();
    openConceptPopover(mk, mk.dataset.conceptQuery || mk.textContent);
  });
  const onKey = e => { if (e.key === 'Escape') { closePop(); closeConceptPop(); } };
  const onDocClick = e => {
    if (pop && !pop.contains(e.target) && !e.target.closest('a.gl')) closePop();
    if (conceptPop && !conceptPop.contains(e.target) && !e.target.closest('mark.lh-concept-mark')) closeConceptPop();
  };
  el.ownerDocument.addEventListener('keydown', onKey);
  el.ownerDocument.addEventListener('click', onDocClick);

  function showMessage(title, text, actions, state) {
    lessonFind.setPane(null);
    reader.replaceChildren(); meta.replaceChildren(); listen.disabled = true;
    replace(status, h('section', {class: state === 'error' ? 'lh-banner error' : 'lh-empty', dataset: {state}},
      icon(state === 'error' ? 'alert' : 'book', {size: 24}), h('div', null, h('h2', {text: title}), h('p', {text}), h('div', {class: 'lh-row'}, actions))));
  }


  function setStudyTab(nextTab) {
    activeStudyTab = nextTab;
    stopSpeaking({clearDone: true});
    if (nextTab !== 'lesson') listeningStudios?.stop();
    paneLesson.hidden = activeStudyTab !== 'lesson';
    paneWorked.hidden = activeStudyTab !== 'worked';
    paneExercises.hidden = activeStudyTab !== 'exercises';
    paneSyntea.hidden = activeStudyTab !== 'syntea';
    syncLessonFind();
    for (const btn of tabBar.querySelectorAll('[role="tab"]')) {
      const sel = btn.dataset.tab === activeStudyTab;
      btn.setAttribute('aria-selected', String(sel));
      btn.tabIndex = sel ? 0 : -1;
      btn.classList.toggle('is-active', sel);
    }
    if (activeStudyTab === 'syntea' && lastSynteaHit && !synteaInFlight && paneSyntea.dataset.state !== 'ready') {
      loadSynteaSectionPane(lastSynteaHit, lastSynteaPill);
    }
  }

  function syncLessonFind() {
    lessonFind.setPane(reader.querySelector(':scope > .lh-study-pane:not([hidden])'));
  }

  function renderLessonConceptBar(query, resumeInfo = null) {
    const existingBar = paneLesson.querySelector('[data-part="syntea-concept-bar"]');
    if (existingBar) existingBar.remove();
    if (!query && !resumeInfo) return;
    const ctrl = synteaSectionCtrl;
    const pool = ctrl?.getAllLoadedQuestions?.() || [];
    const matched = query ? filterSynteaQuestions(pool, {conceptQuery: query}) : [];
    const mcqs = matched.filter(q => q.question_type === 'mcq').length;
    const oes = matched.filter(q => q.question_type === 'open_ended').length;

    const barEl = h('div', {class: 'lh-concept-bar', dataset: {part: 'syntea-concept-bar'}},
      h('div', {class: 'lh-concept-bar-info'},
        h('span', {class: 'lh-badge lh-tone-accent', text: `Highlighted: ${query || 'Concept'}`}),
        matched.length
          ? h('span', {class: 'lh-small lh-mono-num', text: `${matched.length} Syntea Qs (${mcqs} MCQ · ${oes} Open-Ended)`})
          : h('span', {class: 'lh-small', text: 'Click any yellow highlight to inspect related Syntea questions'})),
      h('div', {class: 'lh-row', style: {gap: '6px', flexWrap: 'wrap'}},
        resumeInfo
          ? button(`Resume Card Deck (${(resumeInfo.startIndex ?? 0) + 1} / ${resumeInfo.questions?.length || ''})`, {
              icon: 'sparkle', primary: true, cls: 'lh-btn-sm',
              onClick: () => {
                const r = resumeInfo;
                resumeDeckState = null;
                ctrl?.reopenDeck(r);
              },
            })
          : (matched.length ? button(`Practice ${matched.length} Qs in Deck`, {
              icon: 'sparkle', primary: true, cls: 'lh-btn-sm',
              onClick: () => ctrl?.openDeck({conceptQuery: query, filterMode: 'all'}),
            }) : null),
        oes > 0 ? button(`Open-Ended (${oes})`, {
          cls: 'lh-btn-sm',
          onClick: () => ctrl?.openDeck({conceptQuery: query, filterMode: 'open_ended'}),
        }) : null,
        ctrl && matched.length ? button('Open in Syntea Tab', {
          cls: 'lh-btn-sm',
          onClick: () => ctrl.applyFilterAndOpen({conceptQuery: query, filterMode: 'all'}),
        }) : null,
        button('Clear', {
          cls: 'lh-btn-sm',
          onClick: () => { resumeDeckState = null; clearSearchHighlights(); },
        })));
    const radar = paneLesson.querySelector('[data-part="syntea-lesson-radar"]');
    if (radar) radar.after(barEl);
    else paneLesson.prepend(barEl);
  }

  function highlightConceptInLesson(rawQuery, {resumeInfo = null} = {}) {
    const q = String(rawQuery || '').trim();
    if (!q) return;
    if (resumeInfo) resumeDeckState = resumeInfo;
    setStudyTab('lesson');
    clearSearchHighlights();
    const doc = el.ownerDocument;
    const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    let rx = new RegExp(escaped, 'gi');
    const walker = doc.createTreeWalker(paneLesson, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const p = node.parentElement;
        if (!p || p.closest('script, style, svg, [data-part="syntea-lesson-radar"], [data-part="syntea-concept-bar"], .lh-lesson-bridge')) return NodeFilter.FILTER_REJECT;
        return rx.test(node.nodeValue || '') ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      },
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    // Fallback to first meaningful keyword >= 4 chars if full formula name wasn't matched verbatim
    if (!nodes.length) {
      const tok = (q.match(/[A-Za-z]{4,}/g) || [])[0];
      if (!tok) {
        renderLessonConceptBar(q, resumeInfo || resumeDeckState);
        toast?.(`Opened Lesson tab for "${q}".`);
        return;
      }
      rx = new RegExp(tok.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
      const w2 = doc.createTreeWalker(paneLesson, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
          const p = node.parentElement;
          if (!p || p.closest('script, style, svg, [data-part="syntea-lesson-radar"], [data-part="syntea-concept-bar"], .lh-lesson-bridge')) return NodeFilter.FILTER_REJECT;
          return rx.test(node.nodeValue || '') ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
        },
      });
      while (w2.nextNode()) nodes.push(w2.currentNode);
    }
    const marks = [];
    for (const node of nodes.slice(0, 12)) {
      const txt = node.nodeValue || '';
      rx.lastIndex = 0;
      const frag = doc.createDocumentFragment();
      let pos = 0;
      for (const m of txt.matchAll(rx)) {
        const idx = m.index ?? 0;
        if (idx > pos) frag.appendChild(doc.createTextNode(txt.slice(pos, idx)));
        const mk = doc.createElement('mark');
        mk.className = 'lh-search-hit lh-concept-mark';
        mk.setAttribute('role', 'button');
        mk.setAttribute('tabindex', '0');
        mk.setAttribute('title', `Click to practice Syntea MCQs & Open-Ended Qs for "${q}"`);
        mk.dataset.conceptQuery = q;
        mk.textContent = m[0];
        marks.push(mk);
        frag.appendChild(mk);
        pos = idx + m[0].length;
      }
      if (pos < txt.length) frag.appendChild(doc.createTextNode(txt.slice(pos)));
      node.parentNode?.replaceChild(frag, node);
    }
    renderLessonConceptBar(q, resumeInfo || resumeDeckState);
    if (marks[0]) {
      let d = marks[0].closest?.('details');
      while (d) { d.open = true; d = d.parentElement?.closest?.('details'); }
      win?.requestAnimationFrame?.(() => { marks[0].scrollIntoView?.({behavior: 'smooth', block: 'center'}); });
    }
  }

  let appliedSearchSeq = 0;
  function clearSearchHighlights() {
    closeConceptPop();
    const barEl = paneLesson.querySelector('[data-part="syntea-concept-bar"]');
    if (barEl) barEl.remove();
    for (const m of Array.from(reader.querySelectorAll('mark.lh-search-hit'))) {
      const parent = m.parentNode;
      if (!parent) continue;
      parent.replaceChild(el.ownerDocument.createTextNode(m.textContent || ''), m);
      parent.normalize?.();
    }
  }

  function _fieldSelectorsFor(fieldName) {
    const map = {
      worked_examples: '.worked',
      how_to_guides: '.role-howto, .howto-card',
      symbol_reference: '.role-symbols, .symref-table',
      formulas: '.formula',
      traps: '.caution, .trap-cards',
      watch_out: '.caution, .trap-cards',
      definitions: '.deflist, dl',
      recall_questions: '.practice',
      practice_problems: '.practice',
      exercises: '.practice',
    };
    return map[fieldName] || '';
  }

  function applySearchJump(jump, hit) {
    if (!jump || !jump.query || !hit?.section?.id) return;
    if (jump.sectionId && jump.sectionId !== hit.section.id) return;
    if (jump.seq && jump.seq === appliedSearchSeq) return;
    appliedSearchSeq = jump.seq || Date.now();
    clearSearchHighlights();
    const targetTab = (jump.tab === 'worked' || jump.tab === 'exercises') ? jump.tab : 'lesson';
    setStudyTab(targetTab);
    const pane = targetTab === 'worked' ? paneWorked : targetTab === 'exercises' ? paneExercises : paneLesson;
    const doc = el.ownerDocument;
    const rawTerms = Array.from(new Set(String(jump.query || '').trim().split(/\s+/).filter(t => t.length >= 2)));
    if (!rawTerms.length && String(jump.query || '').trim()) rawTerms.push(String(jump.query || '').trim());
    if (!rawTerms.length || !doc.createTreeWalker) return;
    const pat = `(${rawTerms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).sort((a, b) => b.length - a.length).join('|')})`;
    const testRx = new RegExp(pat, 'i');
    const rx = new RegExp(pat, 'gi');
    const skipTags = new Set(['SCRIPT', 'STYLE', 'DEFS', 'ANNOTATION', 'MARK', 'BUTTON', 'INPUT', 'TEXTAREA', 'SELECT', 'OPTION']);
    const walker = doc.createTreeWalker(pane, 4 /* NodeFilter.SHOW_TEXT */, {
      acceptNode(node) {
        let p = node.parentElement;
        while (p && p !== pane) {
          if (skipTags.has(p.tagName?.toUpperCase()) || p.closest?.('svg, .katex-mathml')) return 2;
          p = p.parentElement;
        }
        return node.nodeValue && testRx.test(node.nodeValue) ? 1 : 3;
      },
    });
    const textNodes = [];
    while (walker.nextNode()) textNodes.push(walker.currentNode);
    const allMarks = [];
    for (const node of textNodes) {
      const txt = node.nodeValue || '';
      rx.lastIndex = 0;
      const frag = doc.createDocumentFragment();
      let pos = 0;
      for (const m of txt.matchAll(rx)) {
        const idx = m.index ?? 0;
        if (idx > pos) frag.appendChild(doc.createTextNode(txt.slice(pos, idx)));
        const mk = doc.createElement('mark');
        mk.className = targetTab === 'lesson' ? 'lh-search-hit lh-concept-mark' : 'lh-search-hit';
        if (targetTab === 'lesson') {
          mk.setAttribute('role', 'button');
          mk.setAttribute('tabindex', '0');
          mk.setAttribute('title', `Click to inspect Syntea questions matching "${jump.query}"`);
          mk.dataset.conceptQuery = String(jump.query);
        }
        mk.textContent = m[0];
        allMarks.push(mk);
        frag.appendChild(mk);
        pos = idx + m[0].length;
      }
      if (pos < txt.length) frag.appendChild(doc.createTextNode(txt.slice(pos)));
      node.parentNode?.replaceChild(frag, node);
    }
    const fieldSel = _fieldSelectorsFor(jump.field);
    const targetMark = (fieldSel && allMarks.find(mk => mk.closest?.(fieldSel))) || allMarks[0] || null;
    if (targetMark) {
      let d = targetMark.closest?.('details');
      while (d) { d.open = true; d = d.parentElement?.closest?.('details'); }
      win?.requestAnimationFrame?.(() => { targetMark.scrollIntoView?.({behavior: 'smooth', block: 'center'}); });
    }
  }

  function copySync(text, msg = 'Copied.') {
    const val = String(text || '').trim();
    if (!val) return false;
    const doc = el.ownerDocument;
    const navObj = doc?.defaultView?.navigator;
    if (navObj?.clipboard?.writeText) {
      try { navObj.clipboard.writeText(val).catch(() => {}); } catch { /* ignore */ }
    }
    const ta = doc.createElement('textarea');
    ta.value = val;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;font-size:16px';
    doc.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = doc.execCommand('copy'); } catch { ok = false; }
    ta.remove();
    toast?.(ok ? msg : 'Select the text to copy.');
    return ok;
  }

  function readExamScratch(courseId, sectionId) {
    try {
      const raw = JSON.parse(storage?.getItem(EXAM_EX_KEY + courseId) || '{}');
      return Array.isArray(raw?.[sectionId]) ? raw[sectionId] : [];
    } catch { return []; }
  }
  function writeExamScratch(courseId, sectionId, list) {
    try {
      const raw = JSON.parse(storage?.getItem(EXAM_EX_KEY + courseId) || '{}');
      storage?.setItem(EXAM_EX_KEY + courseId, JSON.stringify({...(raw || {}), [sectionId]: list}));
    } catch { /* ignore */ }
  }

  function buildExamBoard(hit) {
    const courseId = store.get().course.id;
    const sectionId = hit.section.id;
    const sectionTitle = hit.section.title;
    let items = readExamScratch(courseId, sectionId);
    const board = h('section', {class: 'lh-exam-board', dataset: {part: 'exam-board'}});
    const listWrap = h('div', {class: 'lh-exam-list'});
    let adding = false;

    function renderBoard() {
      const addForm = adding ? (() => {
        const qIn = h('textarea', {class: 'lh-input lh-exam-attempt', rows: 2, placeholder: 'Paste or type an exam-style exercise from the tutor…'});
        return h('div', {class: 'lh-exam-ex-card'},
          qIn,
          h('div', {class: 'lh-row', style: {'margin-top': '8px'}},
            button('Save exercise', {primary: true, onClick: () => {
              const p = qIn.value.trim();
              if (!p) return;
              items = [{id: `${sectionId}.ex.${Date.now()}`, prompt: p, attempt: '', verdict: ''}, ...items].slice(0, 15);
              writeExamScratch(courseId, sectionId, items);
              adding = false;
              renderBoard();
            }}),
            button('Cancel', {onClick: () => { adding = false; renderBoard(); }})));
      })() : null;

      replace(listWrap, addForm, ...(items.length ? items.map((ex, idx) => {
        const ta = h('textarea', {
          class: 'lh-input lh-exam-attempt', rows: 3,
          placeholder: 'Write your step-by-step working or final answer…',
          value: ex.attempt || '',
          onInput: e => { ex.attempt = e.target.value; writeExamScratch(courseId, sectionId, items); },
        });
        const chips = h('div', {class: 'lh-math-chips'}, MATH_CHIPS.map(sym => h('button', {
          type: 'button', class: 'lh-math-chip', text: sym,
          onClick: () => {
            const st = ta.selectionStart ?? ta.value.length;
            const en = ta.selectionEnd ?? ta.value.length;
            ta.value = ta.value.slice(0, st) + sym + ta.value.slice(en);
            ex.attempt = ta.value;
            ta.focus();
            try { ta.setSelectionRange(st + sym.length, st + sym.length); } catch { /* ignore */ }
            writeExamScratch(courseId, sectionId, items);
          },
        })));
        const promptEl = h('div', {class: 'lh-exam-prompt'});
        renderRichInto(ctx, promptEl, ex.prompt);
        return h('article', {class: 'lh-exam-ex-card', dataset: {verdict: ex.verdict || ''}},
          h('div', {class: 'lh-exam-ex-head'},
            h('span', {class: 'lh-badge lh-tone-success', text: `Exercise ${idx + 1}`}),
            button('Copy', {icon: 'copy', onClick: () => copySync(ex.prompt, 'Exercise copied.')})),
          promptEl,
          ta, chips,
          h('div', {class: 'lh-exam-ex-actions'},
            button('Check with Tutor', {icon: 'chat', primary: true, onClick: () => {
              const ans = flat(ex.attempt);
              const msg = ans
                ? `Exam exercise (${sectionTitle}): "${ex.prompt}"\n\nMy solution:\n${ex.attempt}\n\nPlease check every step against exam grading standards and show what to fix.`
                : `Exam exercise (${sectionTitle}): "${ex.prompt}"\n\nGuide me through the first step without giving the final answer.`;
              askTutor(ctx, courseId, msg);
            }}),
            button('Remove', {onClick: () => {
              items = items.filter(x => x.id !== ex.id);
              writeExamScratch(courseId, sectionId, items);
              renderBoard();
            }})));
      }) : [h('p', {class: 'lh-small', text: 'Ask the tutor for exam-style exercises or add one here to solve inline (also synced on iPhone).'})]));

      replace(board,
        h('div', {class: 'lh-exam-board-head'},
          h('div', null,
            h('h4', {text: 'Exam-Style Exercises'}),
            h('p', {class: 'lh-small', text: 'Request exam-phrased problems from the tutor, solve inline, or copy questions.'})),
          h('div', {class: 'lh-row lh-exam-controls'},
            button('Ask tutor for exam exercises', {icon: 'sparkle', primary: true, onClick: () => {
              askTutor(ctx, courseId, `Give me 3 university exam-style exercises for "${sectionTitle}" (section ${sectionId}) phrased exactly like an exam (with points and command verbs like Prove, Determine, or Show that). Wait for my attempt before revealing the full solutions.`);
            }}),
            button('Add / paste exercise', {icon: 'note', onClick: () => { adding = !adding; renderBoard(); }}))),
        listWrap);
    }
    renderBoard();
    return board;
  }

  async function loadSynteaSectionPane(hit, synteaCountPill) {
    const mySynteaSeq = ++synteaSeq;
    synteaInFlight = true;
    paneSyntea.dataset.state = 'loading';
    lastSynteaHit = hit;
    lastSynteaPill = synteaCountPill;
    const courseId = store.get()?.course?.id;
    const sectionId = hit?.section?.id || '';
    const rawSecNum = String(hit?.section?.number || '').trim();
    const titleNumMatch = String(hit?.section?.title || '').trim().match(/^(\d+\.\d+)\b/);
    const idNum = sectionId.replace(/^section-|^sec-|^s-/i, '').replace(/-/g, '.');
    const sectionNum = rawSecNum || (titleNumMatch ? titleNumMatch[1] : (/^\d+\.\d+$/.test(idNum) ? idNum : (`${hit?.unit?.number || (Number(hit?.unitIndex) + 1)}.${Number(hit?.sectionIndex) + 1}`)));
    const unitNum = String(hit?.unit?.number || (sectionNum.includes('.') ? sectionNum.split('.')[0] : (Number(hit?.unitIndex) + 1))).trim();
    const sectionTitle = hit?.section?.title || sectionNum;
    if (!courseId || !api) {
      synteaInFlight = false;
      paneSyntea.dataset.state = 'error';
      replace(paneSyntea, h('div', {class: 'lh-card'},
        h('h3', {text: 'Syntea & Exam questions unavailable'}),
        h('p', {class: 'lh-small', text: 'Select a course section connected to the Learning Hub backend to load Syntea Mock Exam and Cycle Quiz questions.'})));
      return;
    }

    let cached = synteaCache.get(courseId);
    if (!cached) {
      cached = {overview: null, byKey: new Map()};
      synteaCache.set(courseId, cached);
    }

    try {
      const [overview, secResp] = await Promise.all([
        cached.overview ? Promise.resolve(cached.overview) : api.get(api.paths.examPrepOverview(courseId)),
        cached.byKey.has(`sec:${sectionNum}`)
          ? Promise.resolve(cached.byKey.get(`sec:${sectionNum}`))
          : api.get(api.paths.examPrepQuestions(courseId, {mode: 'all', section: sectionNum, limit: 250})),
      ]);
      cached.overview = overview;
      let secQuestions = Array.isArray(secResp?.questions) ? secResp.questions : [];
      cached.byKey.set(`sec:${sectionNum}`, {questions: secQuestions});

      // Fallback: if this section has 0 direct matches (e.g. an advanced unit), also pre-load the unit or course pool so the tab opens with real questions immediately!
      let defaultScope = 'section';
      if (secQuestions.length === 0 && overview?.has_syntea_data) {
        const uKey = `unit:Unit ${unitNum}`;
        if (!cached.byKey.has(uKey)) {
          const uResp = await api.get(api.paths.examPrepQuestions(courseId, {mode: 'all', unit: `Unit ${unitNum}`, limit: 300}));
          cached.byKey.set(uKey, {questions: Array.isArray(uResp?.questions) ? uResp.questions : []});
        }
        const unitQs = cached.byKey.get(uKey)?.questions || [];
        if (unitQs.length > 0) {
          defaultScope = 'unit';
        } else {
          if (!cached.byKey.has('all')) {
            const allResp = await api.get(api.paths.examPrepQuestions(courseId, {mode: 'all', limit: 300}));
            cached.byKey.set('all', {questions: Array.isArray(allResp?.questions) ? allResp.questions : []});
          }
          defaultScope = 'course';
        }
      }

      if (disposed || mySynteaSeq !== synteaSeq) return;

      if (!overview?.has_syntea_data) {
        if (synteaCountPill) synteaCountPill.hidden = true;
        paneSyntea.dataset.state = 'ready';
        replace(paneSyntea, h('div', {class: 'lh-card'},
          h('h3', {text: 'No Syntea Exam-Prep Data Imported for This Course Yet'}),
          h('p', {class: 'lh-small', text: 'Run import_syntea_analysis.py to populate deduplicated Syntea Mock Exam & Cycle Quiz questions, hints, and open-ended answer blueprints.'})));
        return;
      }

      const displayCount = secQuestions.length > 0 ? secQuestions.length : (overview?.counts?.total || 0);
      if (synteaCountPill) {
        synteaCountPill.textContent = String(displayCount);
        synteaCountPill.hidden = displayCount === 0;
      }

      // Signal section exam importance & yield badge in the top meta bar
      const totalCourseQs = Math.max(1, Number(overview?.counts?.total || 1));
      const secSharePct = Math.round((secQuestions.length / totalCourseQs) * 1000) / 10;
      const oldMetaBadge = meta.querySelector('[data-part="syntea-importance-badge"]');
      if (oldMetaBadge) oldMetaBadge.remove();
      if (secQuestions.length > 0) {
        const mockInSec = secQuestions.filter(q => (q.source_modes || []).includes('mock_exam')).length;
        const yieldLabel = secQuestions.length >= 45 || mockInSec >= 15
          ? 'High Exam Yield'
          : (secQuestions.length >= 20 ? 'Core Exam Section' : 'Tested on Syntea');
        const badgeEl = h('button', {
          type: 'button',
          class: 'lh-badge lh-tone-accent',
          dataset: {part: 'syntea-importance-badge'},
          style: 'cursor:pointer;border:1px solid var(--lh-accent);font-family:var(--lh-mono);',
          title: 'Click to open Syntea Mock Exam & Cycle Quiz questions for this section',
          onClick: () => setStudyTab('syntea'),
          text: `🎯 ${yieldLabel}: ${secQuestions.length} Syntea Qs (${mockInSec} Mock · ${secSharePct}% of course bank)`,
        });
        meta.appendChild(badgeEl);
      }

      const runMap = getCourseRun(courseId);
      const isMathCourse = /math|stat|calc|prob/i.test(String(courseId));
      let scopeMode = defaultScope; // 'section' | 'unit' | 'course'
      let filterMode = 'all';       // 'all' | 'mock' | 'cycle' | 'mcq' | 'open_ended' | 'unanswered'
      let sortMode = 'default';     // 'default' | 'most_appeared' | 'least_appeared' | 'hardest' | 'easiest'
      let conceptFilter = '';
      let searchTxt = '';
      let pageLimit = 20;
      let activeQuestions = defaultScope === 'section'
        ? secQuestions
        : (defaultScope === 'unit'
            ? (cached.byKey.get(`unit:Unit ${unitNum}`)?.questions || [])
            : (cached.byKey.get('all')?.questions || []));

      function getAllLoadedQuestions() {
        const byId = new Map();
        for (const list of [secQuestions, cached.byKey.get(`unit:Unit ${unitNum}`)?.questions || [], cached.byKey.get('all')?.questions || []]) {
          for (const item of list) {
            if (item?.question_id && !byId.has(item.question_id)) byId.set(item.question_id, item);
          }
        }
        return byId.size ? Array.from(byId.values()) : activeQuestions;
      }

      function filteredList() {
        return filterSynteaQuestions(activeQuestions, {
          filterMode,
          sortMode,
          searchText: searchTxt,
          conceptQuery: conceptFilter,
          runMap,
        });
      }

      async function ensureScopeLoaded(scope) {
        if (scope === 'section') return secQuestions;
        if (scope === 'unit') {
          const uKey = `unit:Unit ${unitNum}`;
          if (!cached.byKey.has(uKey)) {
            const r = await api.get(api.paths.examPrepQuestions(courseId, {mode: 'all', unit: `Unit ${unitNum}`, limit: 300}));
            cached.byKey.set(uKey, {questions: Array.isArray(r?.questions) ? r.questions : []});
          }
          return cached.byKey.get(uKey).questions;
        }
        if (!cached.byKey.has('all')) {
          const r = await api.get(api.paths.examPrepQuestions(courseId, {mode: 'all', limit: 300}));
          cached.byKey.set('all', {questions: Array.isArray(r?.questions) ? r.questions : []});
        }
        return cached.byKey.get('all').questions;
      }

      function openDeckModal({
        conceptQuery = conceptFilter,
        filter = 'all',
        sort = sortMode,
        scope = scopeMode,
        startQuestionId = '',
        startIndex = null,
        explicitQuestions = null,
      } = {}) {
        const pool = explicitQuestions || (conceptQuery ? getAllLoadedQuestions() : activeQuestions);
        const scopeLabel = conceptQuery
          ? `Concept: ${conceptQuery}`
          : (scope === 'section' ? `Section ${sectionNum}: ${sectionTitle}` : scope === 'unit' ? `Unit ${unitNum}` : 'Whole Course');
        openSynteaDeck(ctx, {
          title: `Syntea Card Deck · ${scopeLabel}`,
          questions: pool,
          scopePools: explicitQuestions ? null : {
            section: secQuestions,
            unit: cached.byKey.get(`unit:Unit ${unitNum}`)?.questions || null,
            course: cached.byKey.get('all')?.questions || null,
          },
          initialScope: scope,
          initialFilter: filter,
          initialSort: sort,
          conceptQuery,
          startQuestionId,
          startIndex,
          courseId,
          sectionNum,
          runMap,
          showMathChips: isMathCourse,
          onSaveRun: () => {
            persistCourseRun(courseId);
            syncScoreAndButtons();
          },
          onHighlightInLesson: (query, _q, resumeInfo) => {
            highlightConceptInLesson(query, {resumeInfo});
          },
        });
      }

      // 1. Add button to .lh-lesson-bridge at the bottom of Lesson
      const bridge = paneLesson.querySelector('.lh-lesson-bridge');
      if (bridge && !bridge.querySelector('[data-part="bridge-syntea"]')) {
        bridge.appendChild(button(`Syntea Card Deck (${secQuestions.length})`, {
          icon: 'sparkle',
          attrs: {'data-part': 'bridge-syntea'},
          onClick: () => openDeckModal({scope: defaultScope}),
        }));
      }

      // 2. Inject "Syntea & Coursebook Knowledge Locator" radar banner at the top of Lesson
      const oldRadar = paneLesson.querySelector('[data-part="syntea-lesson-radar"]');
      if (oldRadar) oldRadar.remove();
      if (secQuestions.length > 0) {
        const mockCnt = secQuestions.filter(q => (q.source_modes || []).includes('mock_exam')).length;
        const cycCnt = secQuestions.filter(q => (q.source_modes || []).includes('cycle_quiz')).length;
        const oeCnt = secQuestions.filter(q => q.question_type === 'open_ended').length;
        const cbSec = secQuestions[0]?.coursebook_section || `Section ${sectionNum}`;
        const pages = secQuestions[0]?.page_refs || [];
        const pageStr = pages.length === 2 ? ` (Course Book pp. ${pages[0]}–${pages[1]})` : (pages.length === 1 ? ` (Course Book p. ${pages[0]})` : '');
        const formulaCounts = new Map();
        for (const q of secQuestions) {
          const fn = q.guide_formula_name;
          const hq = q.highlight_query || fn;
          if (fn) {
            const cur = formulaCounts.get(fn) || {name: fn, query: hq, count: 0, mcq: 0, oe: 0, apps: 0};
            cur.count += 1;
            if (q.question_type === 'open_ended') cur.oe += 1;
            else cur.mcq += 1;
            cur.apps += Number(q.appearance_count || 1);
            formulaCounts.set(fn, cur);
          }
        }
        const topConcepts = Array.from(formulaCounts.values()).sort((a, b) => b.apps - a.apps).slice(0, 6);
        const secMeta = (overview?.sections || []).find(s => String(s.guide_section_number) === String(sectionNum));
        const secPodcasts = Array.isArray(secMeta?.radio_podcasts) ? secMeta.radio_podcasts : [];

        const renderPodcastCard = ep => {
          const hls = Array.isArray(ep.highlights) && ep.highlights.length
            ? ep.highlights
            : (Array.isArray(ep.key_insights) ? ep.key_insights.map(ins => ({speaker: 'Guest', time_sec: 0, text: ins, matched_terms: []})) : []);
          const mins = Math.floor((ep.duration_seconds || 0) / 60);
          return h('article', {class: 'lh-radio-ep-card'},
            h('div', {class: 'lh-radio-ep-head'},
              h('div', {class: 'lh-radio-ep-title'},
                h('div', {class: 'lh-row', style: {gap: '6px', marginBottom: '4px'}},
                  h('span', {class: 'lh-badge lh-tone-accent', text: `Ep. ${ep.episode_number} · Cycle ${ep.coursebook_cycle}`}),
                  h('span', {class: 'lh-badge lh-mono-num', text: `${mins}m · ${ep.turn_count || hls.length} turns`})),
                h('strong', {text: `${ep.cycle_title}: ${ep.title}`})),
              h('div', {class: 'lh-row', style: {gap: '6px'}},
                button(`Read Full Script (${ep.turn_count || ''})`, {
                  icon: 'book', primary: true, cls: 'lh-btn-sm',
                  onClick: () => openRadioScriptDialog(ctx, {courseId, episode: ep, initialOnlyKey: false}),
                }),
                button('Important Parts Only', {
                  cls: 'lh-btn-sm',
                  onClick: () => openRadioScriptDialog(ctx, {courseId, episode: ep, initialOnlyKey: true}),
                }))),
            hls.length ? h('div', {class: 'lh-radio-hl-list'},
              ...hls.map(hl => h('div', {class: 'lh-radio-hl-item'},
                h('div', {class: 'lh-row', style: {gap: '6px', marginBottom: '3px'}},
                  h('span', {class: `lh-badge ${hl.speaker === 'Guest' ? 'lh-tone-accent' : ''}`.trim(), text: hl.speaker || 'Guest'}),
                  hl.time_sec > 0 ? h('span', {class: 'lh-badge lh-mono-num', text: formatClock(hl.time_sec)}) : null,
                  ...(Array.isArray(hl.matched_terms) ? hl.matched_terms.slice(0, 3).map(t => h('span', {class: 'lh-badge lh-tone-success', text: t})) : [])),
                h('p', {class: 'lh-radio-hl-text'}, ...buildHighlightedTextNodes(hl.text, hl.matched_terms))))) : null);
        };

        const radar = h('section', {class: 'lh-card lh-syntea-radar', dataset: {part: 'syntea-lesson-radar'}},
          h('div', {class: 'lh-syntea-radar-head'},
            h('div', null,
              h('strong', {text: `Syntea & Coursebook Knowledge Locator · ${cbSec}${pageStr}`}),
              h('p', {class: 'lh-small', style: {margin: '4px 0 0 0'},
                text: `${secQuestions.length} Syntea Qs map here · ${mockCnt} Mock Exam · ${cycCnt} Cycle Quiz · ${oeCnt} Open-Ended${secMeta?.exam_weight_pct ? ` · ${secMeta.exam_weight_pct}% exam weight` : ''}`})),
            h('div', {class: 'lh-row', style: {gap: '6px'}},
              button(`Launch Card Deck (${secQuestions.length})`, {
                icon: 'sparkle', primary: true,
                onClick: () => openDeckModal({scope: 'section', explicitQuestions: secQuestions}),
              }),
              button('Syntea Tab', {
                icon: 'target',
                onClick: () => setStudyTab('syntea'),
              }))),
          topConcepts.length ? h('div', {class: 'lh-radar-concepts-wrap'},
            h('p', {class: 'lh-radar-legend'},
              h('span', null, h('strong', {text: 'Left:'}), ' highlight concept in this lesson'),
              h('span', {text: '·'}),
              h('span', null, h('strong', {text: 'Right:'}), ' practice its Syntea exam questions')),
            h('div', {class: 'lh-syntea-radar-chips'},
              ...topConcepts.map(c => h('div', {class: 'lh-concept-split'},
                h('button', {
                  type: 'button',
                  class: 'lh-concept-split-hl',
                  attrs: {title: `Highlight "${c.name}" in Lesson and click any mark to practice its questions`},
                  onClick: () => highlightConceptInLesson(c.query),
                },
                  h('span', {class: 'lh-concept-split-tag', text: '🔍 Highlight'}),
                  h('span', {class: 'lh-concept-split-name', text: c.name})),
                h('button', {
                  type: 'button',
                  class: 'lh-concept-split-qs',
                  attrs: {title: `Practice ${c.count} Syntea Qs (${c.mcq} MCQ · ${c.oe} Open-Ended)`},
                  onClick: () => openDeckModal({conceptQuery: c.query, explicitQuestions: filterSynteaQuestions(secQuestions, {conceptQuery: c.query})}),
                  text: `Practice · ${c.mcq} MCQ · ${c.oe} OE →`,
                }))))) : null,
          secPodcasts.length ? h('details', {class: 'lh-radio-drawer'},
            h('summary', {class: 'lh-radio-drawer-summary'},
              h('span', {text: `Radio Syntea Podcast · Key Highlights & Full Script (${secPodcasts.length} ${secPodcasts.length === 1 ? 'episode' : 'episodes'})`})),
            h('div', {class: 'lh-stack', style: {marginTop: '10px', gap: '10px'}},
              ...secPodcasts.map(renderPodcastCard))) : null);
        paneLesson.prepend(radar);
      }

      // 3. Inject Syntea Exam & Quiz launcher banner inside Exercises & Recall
      const oldExBanner = paneExercises.querySelector('[data-part="syntea-exercises-banner"]');
      if (oldExBanner) oldExBanner.remove();
      if (secQuestions.length > 0) {
        const mcqCnt = secQuestions.filter(q => q.question_type === 'mcq').length;
        const oeCnt = secQuestions.filter(q => q.question_type === 'open_ended').length;
        const exBanner = h('section', {class: 'lh-card lh-syntea-radar', dataset: {part: 'syntea-exercises-banner'}},
          h('div', {class: 'lh-syntea-radar-head'},
            h('div', null,
              h('h4', {style: {margin: '0 0 4px 0'}, text: `Syntea Mock Exam & Cycle Quiz Bank (${secQuestions.length} Qs · Section ${sectionNum})`}),
              h('p', {class: 'lh-small', style: {margin: '0'},
                text: `${mcqCnt} MCQs + ${oeCnt} Open-Ended questions with 4-step answer format blueprints, fail traps, and Course Book locations.`})),
            h('div', {class: 'lh-row', style: {gap: '6px'}},
              button(`Launch Card Deck (${secQuestions.length})`, {
                icon: 'sparkle', primary: true,
                onClick: () => openDeckModal({scope: 'section', explicitQuestions: secQuestions}),
              }),
              button('Open Syntea Tab', {
                onClick: () => setStudyTab('syntea'),
              }))));
        paneExercises.prepend(exBanner);
      }

      // 4. Mount persistent paneSyntea shell (zero full-pane teardown -> zero scroll jump & search focus loss)
      const headingEl = h('h3', {style: {margin: '0 0 4px 0', fontFamily: 'var(--lh-serif)'}});
      const subHeadEl = h('p', {class: 'lh-small', style: {margin: '0'}});
      const scoreBadgeEl = h('span', {class: 'lh-badge lh-tone-accent lh-mono-num'});
      const deckLaunchBtn = button('Launch Card Deck', {
        icon: 'sparkle', primary: true,
        onClick: () => openDeckModal({scope: scopeMode, filter: filterMode, sort: sortMode, conceptQuery: conceptFilter}),
      });
      const resetBtn = button('Reset Test Run', {
        cls: 'lh-btn-sm',
        onClick: () => {
          for (const q of filteredList()) runMap.delete(q.question_id);
          persistCourseRun(courseId);
          renderCardsList();
          syncScoreAndButtons();
        },
      });
      const scopeSeg = h('div', {class: 'lh-syntea-seg', attrs: {role: 'group', 'aria-label': 'Question scope'}});
      const scopeBtns = [
        ['section', `This Section (${sectionNum}) · ${secQuestions.length}`],
        ['unit', `Unit ${unitNum}`],
        ['course', `All Course (${overview?.counts?.total || ''})`],
      ].map(([sid, lbl]) => button(lbl, {
        cls: `lh-syntea-seg-btn${scopeMode === sid ? ' is-active' : ''}`,
        onClick: () => switchScope(sid),
      }));
      scopeSeg.append(...scopeBtns);

      const sortSelect = h('select', {
        class: 'lh-select lh-syntea-sort-select',
        attrs: {'aria-label': 'Sort questions'},
        onChange: e => {
          sortMode = e.target.value || 'default';
          pageLimit = 20;
          renderCardsList();
          syncScoreAndButtons();
        },
      }, ...SYNTEA_SORT_OPTIONS.map(([sid, slbl]) => h('option', {value: sid, text: slbl})));
      sortSelect.value = sortMode;

      const scopeAndSortRow = h('div', {class: 'lh-syntea-controls-row'},
        scopeSeg,
        h('label', {class: 'lh-syntea-sort-wrap'},
          h('span', {class: 'lh-small', text: 'Sort'}),
          sortSelect));

      const conceptChipRow = h('div', {class: 'lh-row', hidden: true, style: {gap: '6px', marginTop: '8px'}});
      const filterRow = h('div', {class: 'lh-syntea-filter-row'});
      const searchInput = h('input', {
        type: 'search',
        class: 'lh-syntea-search',
        placeholder: 'Search questions or formulas…',
        value: searchTxt,
        onInput: e => {
          searchTxt = e.target.value;
          pageLimit = 20;
          renderCardsList();
          syncScoreAndButtons();
        },
      });
      const filterDefs = [
        ['all', 'All'],
        ['mock', 'Mock Exam'],
        ['cycle', 'Cycle Quiz'],
        ['mcq', 'Multi-Choice'],
        ['open_ended', 'Open-Ended'],
        ['unanswered', 'Unanswered'],
      ];
      const filterBtns = filterDefs.map(([fid, lbl]) => button(lbl, {
        cls: `lh-syntea-filter-pill${filterMode === fid ? ' lh-syntea-pill-on' : ''}`,
        onClick: () => {
          filterMode = fid;
          pageLimit = 20;
          syncFilterPills();
          renderCardsList();
          syncScoreAndButtons();
        },
      }));
      filterRow.append(
        h('div', {class: 'lh-syntea-filter-chips'}, ...filterBtns),
        searchInput);

      const headerCard = h('section', {class: 'lh-card lh-syntea-header-card'},
        h('div', {class: 'lh-row lh-between', style: {alignItems: 'flex-start', gap: '12px'}},
          h('div', null, headingEl, subHeadEl),
          h('div', {class: 'lh-row', style: {gap: '8px', alignItems: 'center'}},
            scoreBadgeEl,
            resetBtn,
            deckLaunchBtn)),
        scopeAndSortRow,
        conceptChipRow,
        filterRow);
      const cardsHost = h('div', {class: 'lh-syntea-cards-host'});
      const loadMoreWrap = h('div', {class: 'lh-row', style: {justifyContent: 'center', marginTop: '6px'}});
      const paneShell = h('div', {class: 'lh-syntea-pane-shell'}, headerCard, cardsHost, loadMoreWrap);

      function syncHeaderMeta() {
        const scopeTitle = scopeMode === 'section'
          ? `Section ${sectionNum}: ${sectionTitle}`
          : (scopeMode === 'unit' ? `Unit ${unitNum}` : 'Whole Course');
        headingEl.textContent = `Syntea Exam & Quiz Bank · ${scopeTitle}`;
        const sat = overview?.meta?.saturation;
        if (sat && sat.mock_exam_runs) {
          subHeadEl.textContent = `Saturated across ${sat.mock_exam_runs} Mock Exam runs (${sat.mock_exam_unique_questions || overview?.counts?.mock_exam || 0} unique Mock Qs) + ${sat.cycle_quiz_runs || overview?.meta?.total_runs?.cycle_quiz || 0} Cycle Quiz runs (${overview?.counts?.total || activeQuestions.length} deduplicated questions).`;
        } else {
          subHeadEl.textContent = `${overview?.counts?.total || activeQuestions.length} deduplicated Syntea questions (${overview?.counts?.mcq ?? 0} MCQ · ${overview?.counts?.open_ended ?? 0} Open-Ended · ${overview?.counts?.with_rubric ?? 0} with Blueprints).`;
        }
        scopeBtns.forEach((b, i) => {
          const sid = ['section', 'unit', 'course'][i];
          const active = scopeMode === sid;
          b.classList.toggle('is-active', active);
          b.setAttribute('aria-pressed', String(active));
        });
        if (conceptFilter) {
          conceptChipRow.hidden = false;
          replace(conceptChipRow,
            button(`Concept Filter: ${conceptFilter} ×`, {
              cls: 'lh-btn-sm lh-deck-filter-chip is-concept-active',
              onClick: () => { conceptFilter = ''; pageLimit = 20; syncHeaderMeta(); renderCardsList(); syncScoreAndButtons(); },
            }),
            button('Back to highlighted Lesson →', {
              cls: 'lh-btn-sm',
              onClick: () => highlightConceptInLesson(conceptFilter),
            }));
        } else {
          conceptChipRow.hidden = true;
          conceptChipRow.replaceChildren();
        }
      }

      function syncFilterPills() {
        filterBtns.forEach((b, i) => {
          b.classList.toggle('lh-syntea-pill-on', filterMode === filterDefs[i][0]);
        });
      }

      function syncScoreAndButtons() {
        const list = filteredList();
        const stats = computeDeckStats(list, runMap);
        scoreBadgeEl.textContent = `Test Run: ${stats.correct} / ${stats.answered} right`;
        resetBtn.hidden = stats.answered === 0;
        const deckSpan = deckLaunchBtn.querySelector('span');
        if (deckSpan) deckSpan.textContent = `Launch Card Deck (${list.length} Qs)`;
      }

      function renderCardsList() {
        const list = filteredList();
        const visible = list.slice(0, pageLimit);
        const nodes = visible.map((q, idx) => createSynteaQuestionCard(q, {
          idx,
          ctx,
          courseId,
          sectionNum,
          runMap,
          showMathChips: isMathCourse,
          mode: 'list',
          onStateChange: () => {
            persistCourseRun(courseId);
            syncScoreAndButtons();
          },
          onHighlightInLesson: query => highlightConceptInLesson(query),
          onOpenInDeck: item => openDeckModal({
            scope: scopeMode,
            filter: filterMode,
            sort: sortMode,
            conceptQuery: conceptFilter,
            startQuestionId: item.question_id,
          }),
        }));
        replace(cardsHost, ...(nodes.length ? nodes : [h('p', {class: 'lh-small', text: 'No questions match the current filter.'})]));
        const remaining = list.length - visible.length;
        if (remaining > 0) {
          replace(loadMoreWrap,
            button(`Show ${Math.min(20, remaining)} more (${remaining} remaining)`, {
              onClick: () => { pageLimit += 20; renderCardsList(); },
            }),
            button(`Practice all ${list.length} in Card Deck`, {
              icon: 'sparkle', primary: true,
              onClick: () => openDeckModal({scope: scopeMode, filter: filterMode, sort: sortMode, conceptQuery: conceptFilter}),
            }));
        } else {
          loadMoreWrap.replaceChildren();
        }
      }

      async function switchScope(nextScope) {
        scopeMode = nextScope;
        pageLimit = 20;
        try {
          activeQuestions = await ensureScopeLoaded(nextScope);
          if (disposed || mySynteaSeq !== synteaSeq) return;
          syncHeaderMeta();
          renderCardsList();
          syncScoreAndButtons();
        } catch (err) {
          if (disposed || mySynteaSeq !== synteaSeq) return;
          paneSyntea.dataset.state = 'error';
          replace(paneSyntea, h('div', {class: 'lh-card'},
            h('h3', {text: 'Could not switch Syntea question scope'}),
            h('p', {class: 'lh-small', text: friendlyError(err)}),
            h('div', {class: 'lh-row', style: {marginTop: '8px'}},
              button('Retry', {primary: true, onClick: () => switchScope(nextScope)}))));
        }
      }

      synteaSectionCtrl = {
        getAllLoadedQuestions,
        openDeck: ({conceptQuery = '', filterMode: fm = 'all'} = {}) => openDeckModal({
          conceptQuery,
          filter: fm,
          scope: conceptQuery ? scopeMode : 'section',
        }),
        reopenDeck: r => openSynteaDeck(ctx, {
          ...r,
          runMap,
          showMathChips: isMathCourse,
          onSaveRun: () => { persistCourseRun(courseId); syncScoreAndButtons(); },
          onHighlightInLesson: (query, _q, resumeInfo) => highlightConceptInLesson(query, {resumeInfo}),
        }),
        applyFilterAndOpen: ({conceptQuery = '', searchText = '', filterMode: fm = 'all'} = {}) => {
          conceptFilter = conceptQuery;
          searchTxt = searchText;
          searchInput.value = searchText;
          filterMode = fm;
          pageLimit = 20;
          syncHeaderMeta();
          syncFilterPills();
          renderCardsList();
          syncScoreAndButtons();
          setStudyTab('syntea');
        },
      };

      paneSyntea.dataset.state = 'ready';
      syncHeaderMeta();
      syncFilterPills();
      renderCardsList();
      syncScoreAndButtons();
      replace(paneSyntea, paneShell);

      // Consume pending exam-prep -> study deep link if present
      const pendingJump = store.get()?.reading?.synteaJump;
      if (pendingJump && pendingJump.seq !== appliedSynteaJumpSeq) {
        appliedSynteaJumpSeq = pendingJump.seq;
        if (pendingJump.openDeck) {
          openDeckModal({
            conceptQuery: pendingJump.conceptQuery || '',
            startQuestionId: pendingJump.questionId || '',
            scope: secQuestions.length ? 'section' : defaultScope,
          });
        } else if (pendingJump.query) {
          highlightConceptInLesson(pendingJump.query);
        }
      }
    } catch (err) {
      if (disposed || mySynteaSeq !== synteaSeq) return;
      paneSyntea.dataset.state = 'error';
      replace(paneSyntea, h('div', {class: 'lh-card'},
        h('h3', {text: 'Could not load Syntea & Exam questions'}),
        h('p', {class: 'lh-small', text: friendlyError(err)}),
        h('div', {class: 'lh-row', style: {marginTop: '8px'}},
          button('Retry loading questions', {primary: true, onClick: () => loadSynteaSectionPane(hit, synteaCountPill)}))));
    } finally {
      if (mySynteaSeq === synteaSeq) synteaInFlight = false;
    }
  }

  function showSection(s, hit, result) {
    data = result;
    synteaSectionCtrl = null;
    resumeDeckState = null;
    closeConceptPop();
    status.replaceChildren();
    const frag = sanitize(result.html, el.ownerDocument);
    const workedNodes = Array.from(frag.querySelectorAll('section.grp.role-worked'));
    workedNodes.forEach(n => n.remove());
    const practiceNodes = Array.from(frag.querySelectorAll('section.practice'));
    practiceNodes.forEach(n => n.remove());

    const workedCount = workedNodes.reduce((acc, sec) => acc + Math.max(1, sec.querySelectorAll('.worked, .ex, article').length), 0);
    const recallCount = practiceNodes.reduce((acc, sec) => acc + sec.querySelectorAll('.qa').length, 0);

    paneLesson.replaceChildren(frag);
    if (Array.isArray(result.listening_studios) && result.listening_studios.length) {
      listeningStudios = mountListeningStudios(paneLesson, result.listening_studios, {
        source: id => api.paths.studyListening(s.course.id, hit.section.id, id),
        onPlay: () => stopSpeaking(),
        saveResult: (id, body) => api.post(api.paths.studyListeningResult(s.course.id, hit.section.id, id), body),
      });
      if (listeningStudios.size) {
        const lessonHeader = paneLesson.querySelector('article.lesson > header.lh');
        const jump = h('div', {class: 'lh-row'},
          button('Listening practice', {onClick: () => listeningStudios?.focus(), attrs: {'data-part': 'listening-jump'}}));
        if (lessonHeader) lessonHeader.after(jump);
        else paneLesson.prepend(jump);
      }
    }
    if (workedCount > 0 || recallCount > 0) {
      paneLesson.appendChild(h('div', {class: 'lh-lesson-bridge'},
        workedCount > 0 ? button(`Worked examples (${workedCount})`, {icon: 'arrow', onClick: () => setStudyTab('worked')}) : null,
        button(`Exercises & Recall (${recallCount})`, {icon: 'target', primary: workedCount === 0, onClick: () => setStudyTab('exercises')})));
    }
    paneWorked.replaceChildren(...(workedNodes.length
      ? workedNodes
      : [h('div', {class: 'lh-empty'}, h('p', {text: 'No worked examples in this section yet.'}),
          button('Open Exercises & Recall', {primary: true, onClick: () => setStudyTab('exercises')}))]));
    paneExercises.replaceChildren(buildExamBoard(hit), ...practiceNodes);
    paneSyntea.dataset.state = 'loading';
    paneSyntea.replaceChildren(h('p', {class: 'lh-small', text: 'Loading Syntea & Exam questions for this section…'}));
    reader.replaceChildren(paneLesson, paneWorked, paneExercises, paneSyntea);
    reader.dataset.source = result.source || '';

    const synteaCountPill = h('span', {class: 'lh-tab-pill', dataset: {part: 'syntea-count-pill'}, hidden: true, text: '0'});
    lastSynteaHit = hit;
    lastSynteaPill = synteaCountPill;
    replace(tabBar,
      h('button', {type: 'button', class: 'lh-study-tab is-active', dataset: {tab: 'lesson'}, attrs: {role: 'tab', 'aria-selected': 'true', 'aria-controls': paneLesson.id, tabindex: '0'}, onClick: () => setStudyTab('lesson')},
        h('span', {text: 'Lesson'})),
      h('button', {type: 'button', class: 'lh-study-tab', dataset: {tab: 'worked'}, attrs: {role: 'tab', 'aria-selected': 'false', 'aria-controls': paneWorked.id, tabindex: '-1'}, onClick: () => setStudyTab('worked')},
        h('span', {text: 'Worked examples'}),
        workedCount > 0 ? h('span', {class: 'lh-tab-pill', text: String(workedCount)}) : null),
      h('button', {type: 'button', class: 'lh-study-tab', dataset: {tab: 'exercises'}, attrs: {role: 'tab', 'aria-selected': 'false', 'aria-controls': paneExercises.id, tabindex: '-1'}, onClick: () => setStudyTab('exercises')},
        h('span', {text: 'Exercises & Recall'}),
        recallCount > 0 ? h('span', {class: 'lh-tab-pill', text: String(recallCount)}) : null),
      h('button', {type: 'button', class: 'lh-study-tab', dataset: {tab: 'syntea'}, attrs: {role: 'tab', 'aria-selected': 'false', 'aria-controls': paneSyntea.id, tabindex: '-1'}, onClick: () => setStudyTab('syntea')},
        h('span', {text: 'Syntea & Exam Qs'}),
        synteaCountPill));
    setStudyTab('lesson');
    const readiness = result.section?.readiness;
    const accuracy = readiness?.independent_accuracy;
    const practiceScope = ['german', 'german-c1', 'spanish'].includes(s.course.id) ? ' written' : '';
    const readinessText = typeof accuracy === 'number'
      ? `Independent${practiceScope} accuracy ${(accuracy * 100).toFixed(1).replace(/\.0$/, '')}% · ${Math.round(readiness.target_accuracy * 100)}% target`
      : `Independent${practiceScope} check pending`;
    const readinessStage = readiness?.stage?.replaceAll('-', ' ');
    const companion = result.section?.specialist_companion;
    replace(meta, priorityBadge(result.section?.priority),
      h('span', {class: 'lh-badge', text: `Section ${hit.sectionIndex + 1} of ${hit.unit.sections.length}`}),
      s.course.id === 'german' && companion?.course_id === 'german-c1'
        ? button(`Specialist C1 lesson: ${companion.title}`, {icon: 'arrow', attrs: {'data-part': 'specialist-companion'},
          onClick: () => navigate({course: companion.course_id, unit: companion.unit_id, section: companion.section_id, view: 'study'})})
        : null,
      readiness ? h('span', {class: 'u0-readiness-badge', dataset: {status: readiness.status},
        text: readinessStage ? `${readinessStage} · ${readinessText}` : readinessText}) : null,
      result.source === 'contract' ? h('span', {class: 'lh-badge', attrs: {title: 'Shown from the course contract until the reading guide is published'}, text: 'Draft reading view'}) : null);
    addPracticeAsk(hit);
    enhanceRecallSections(hit);
    loadSynteaSectionPane(hit, synteaCountPill);
    applySearchJump(s.reading?.searchJump, hit);
    listen.disabled = !speech && isFileHarness;
    const anchor = result.anchor || (pendingAnchor?.course === s.course.id && pendingAnchor?.section === hit.section.id ? pendingAnchor.id : '');
    pendingAnchor = null;
    if (anchor) focusAnchor(anchor);
  }

  /** One secondary "Ask the tutor" per practice question card, after its Answer fold.
   * Added to the live reader only: the sanitized fragment (and the guide file) stay as served. */
  function addPracticeAsk(hit) {
    const title = hit?.section?.title || '';
    for (const qa of reader.querySelectorAll('section.practice .qa')) {
      if (qa.querySelector('[data-part="practice-ask"]')) continue;   // already added
      const ask = button('Ask the tutor', {icon: 'chat',
        attrs: {'data-part': 'practice-ask', 'aria-label': practiceAskLabel(qa)},
        onClick: () => askTutor(ctx, store.get().course.id, practiceAskText(qa, title))});
      const cp = button('Copy', {icon: 'copy', onClick: () => copySync(flat(qa.querySelector('.qline, .q')?.textContent || qa.textContent), 'Question copied.')});
      const row = h('div', {class: 'lh-row', style: {'margin-top': '8px'}}, ask, cp);
      const fold = qa.querySelector('details.answer');
      if (fold) fold.after(row); else qa.appendChild(row);
    }
  }

  /** Interactive "Start Recalling" pop-up flashcard deck for every Recall / Practice section. */
  function enhanceRecallSections(hit) {
    const sectionTitle = hit?.section?.title || '';
    const sectionId = hit?.section?.id || '';
    const courseId = store.get()?.course?.id || '';
    const saved = readRecallProgress(storage, courseId, sectionId);

    for (const sec of reader.querySelectorAll('section.practice')) {
      if (sec.querySelector('[data-part="recall-launcher"]')) continue;
      const qas = Array.from(sec.querySelectorAll(':scope > .qa'));
      if (!qas.length) continue;
      const heading = sec.querySelector(':scope > h4');
      const headingText = flat(heading?.textContent || 'Recall');
      const deck = qas.map((qa, idx) => {
        const cardId = practiceItemId(qa) || `q-${idx}`;
        const prior = saved[cardId] || {};
        const qClone = (qa.querySelector('.qline .q') || qa.querySelector('.qline'))?.cloneNode(true) || h('span', {text: `Question ${idx + 1}`});
        qClone.querySelectorAll?.('.qid').forEach(n => n.remove());
        const typeLabel = practiceType(qa) || flat(qa.querySelector('.tags .tag .v')?.textContent || '');
        const choices = Array.from(qa.querySelectorAll('.choices li')).map(li => {
          const span = h('span');
          for (const ch of Array.from(li.childNodes)) span.appendChild(ch.cloneNode(true));
          return span;
        });
        const hintEl = qa.querySelector('details.hint');
        const hintBody = hintEl ? Array.from(hintEl.children).filter(c => c.localName !== 'summary').map(c => c.cloneNode(true)) : [];
        const ansEl = qa.querySelector('details.answer, details.solution');
        const ansNodes = ansEl ? Array.from(ansEl.children).filter(c => c.localName !== 'summary').map(c => c.cloneNode(true)) : [];
        return {
          qa,
          idx,
          cardId,
          qClone,
          typeLabel,
          choices,
          hintBody,
          ansNodes,
          verdict: prior.verdict ?? null,
          revealed: !!prior.revealed,
          pickedChoice: prior.pickedChoice ?? -1,
          scratch: prior.scratch ?? '',
        };
      });

      function persistDeck() {
        const prog = {};
        for (const d of deck) {
          if (d.verdict !== null || d.revealed || d.pickedChoice !== -1 || d.scratch) {
            prog[d.cardId] = {
              verdict: d.verdict,
              revealed: d.revealed,
              pickedChoice: d.pickedChoice,
              scratch: d.scratch,
            };
          }
        }
        writeRecallProgress(storage, courseId, sectionId, prog);
      }

      async function markVerdict(item, verdict) {
        item.verdict = verdict;
        persistDeck();
        syncLauncherMeta();
        if (item.cardId && ctx?.api) {
          const grade = verdict === 'right' ? GRADES.good : GRADES.again;
          try { await recordReview(ctx.api, item.cardId, grade); } catch { /* ignore offline/preview */ }
        }
      }

      const statusBadge = h('span', {class: 'lh-badge lh-tone-accent lh-mono-num', hidden: true, text: ''});
      function syncLauncherMeta() {
        const rightCount = deck.filter(d => d.verdict === 'right').length;
        const wrongCount = deck.filter(d => d.verdict === 'wrong').length;
        const answered = rightCount + wrongCount;
        if (answered > 0) {
          statusBadge.hidden = false;
          statusBadge.textContent = `${rightCount}/${deck.length} right${wrongCount ? ` · ${wrongCount} to review` : ''}`;
        } else {
          statusBadge.hidden = true;
        }
      }
      syncLauncherMeta();

      const startBtn = button('Start Recalling', {
        icon: 'cards',
        primary: true,
        attrs: {'data-part': 'start-recall', 'aria-haspopup': 'dialog'},
        onClick: () => openRecallDeckDialog(ctx, {
          deck,
          title: `${headingText} Flashcards · ${sectionTitle || `${deck.length} Questions`}`,
          sectionTitle,
          courseId,
          persistDeck,
          markVerdict,
          copyFn: copySync,
          onClose: syncLauncherMeta,
        }),
      });
      const launcher = h('div', {class: 'lh-recall-launcher', dataset: {part: 'recall-launcher'}},
        h('div', {class: 'lh-recall-launcher-info'},
          h('strong', {text: `${headingText} flashcards · ${deck.length} ${deck.length === 1 ? 'question' : 'questions'}`}),
          h('span', {class: 'lh-small', text: 'Open a focused pop-up flashcard deck — test yourself one card at a time, track right/review, or ask the tutor.'})),
        h('div', {class: 'lh-row', style: {gap: '8px', alignItems: 'center'}}, statusBadge, startBtn));

      const refGrid = h('div', {class: 'lh-recall-ref-grid', dataset: {part: 'recall-ref-grid'}});
      if (heading) {
        heading.after(launcher);
        launcher.after(refGrid);
      } else {
        sec.prepend(refGrid);
        sec.prepend(launcher);
      }
      for (const qa of qas) refGrid.appendChild(qa);
    }
  }

  async function probeNarration() {
    if (narrationReady !== null) return;
    narrationReady = false;
    try {
      const raw = await api.get(api.paths.contentBackends());
      const rows = Array.isArray(raw) ? raw : (raw?.backends || []);
      narrationReady = rows.some(r => r && r.backend === 'narration' && r.state === 'ready');
    } catch { narrationReady = false; }
    if (disposed) return;
    listenNote.hidden = !narrationReady && !!speech;
    replace(listenNote, narrationReady
      ? ['A narrated recording of a section can be made in ', button('Content studio', {cls: 'lh-linkish', onClick: () => navigate({view: 'studio'})})]
      : (speech ? [] : ['This browser has no built-in voice, so Listen is not available here.']));
  }

  async function load(s) {
    lessonFind.setPane(null);
    let hit = current(s);
    const unresolved = !hit && s.route.unit === 'unit-0-foundations' && s.route.section;
    const mine = ++seq;
    if (pendingAnchor && (pendingAnchor.course !== s.course.id || pendingAnchor.section !== s.route.section)) pendingAnchor = null;
    listeningStudios?.dispose();
    listeningStudios = null;
    stopSpeaking({clearDone: true}); closePop();
    side.hidden = !hit;
    if (!hit && !unresolved) {
      data = null; nav.replaceChildren(); upNext.replaceChildren();
      const unitFirst = s.route.unit ? findSection(s.course.outline, s.route.unit, null)?.unit?.sections?.[0] : null;
      const fallbackNext = !unitFirst ? nextSection(s.course.outline) : null;
      const targetSec = unitFirst || fallbackNext?.section || null;
      const targetUnit = s.route.unit || fallbackNext?.unit?.id || null;
      showMessage('Pick a section to study', 'Choose a section in the sidebar. Study shows one section at a time, with its hints and answers.',
        targetSec ? [button(`Start with ${targetSec.title}`, {icon: 'arrow', primary: true, onClick: () => navigate({unit: targetUnit, section: targetSec.id, view: 'study'})})] : [], 'pick');
      return;
    }
    if (hit) renderSide(s, hit);
    reader.replaceChildren(); meta.replaceChildren();
    replace(status, h('div', {class: 'lh-skeleton', attrs: {'aria-label': `Opening ${hit?.section.title || 'section'}`}}, h('span'), h('span'), h('span')));
    let result;
    try { result = await api.get(api.paths.studySection(s.course.id, s.route.section)); }
    catch (err) {
      if (disposed || mine !== seq) return;
      pendingAnchor = null;
      const missing = err?.kind === 'not-found';
      showMessage(missing ? 'This section is not ready to read yet' : 'This section could not open',
        missing ? 'Its reading guide has not been published. The tutor can still explain it, and practice still works.' : friendlyError(err),
        [missing ? null : button('Try again', {icon: 'retry', primary: true, onClick: () => load(store.get())}),
          button('Ask the tutor about it', {icon: 'chat', onClick: () => navigate({view: 'tutor'})})], missing ? 'not-published' : 'error');
      return;
    }
    if (disposed || mine !== seq) return;
    if (!result || result.state !== 'ready' || typeof result.html !== 'string') {
      pendingAnchor = null;
      showMessage('This section is not ready to read yet', 'Its reading guide has not been published. The tutor can still explain it, and practice still works.',
        [button('Ask the tutor about it', {icon: 'chat', primary: true, onClick: () => navigate({view: 'tutor'})})], 'not-published');
      return;
    }
    if (!hit) {
      hit = findSection(s.course.outline, s.route.unit, result.section?.id);
      if (!hit?.section) {
        showMessage('This section is not ready to read yet', 'Its reading guide could not be resolved.', [], 'not-published');
        return;
      }
      pendingAnchor = result.anchor ? {course: s.course.id, section: hit.section.id, id: result.anchor} : null;
      navigate({unit: hit.unit.id, section: hit.section.id, view: 'study'}, {replace: true});
      return;
    }
    showSection(s, hit, result);
  }

  /** Local ticks survive a course reload: re-apply them to a fresh outline. */
  function keepTicks(s) {
    if (s.course.state !== 'ready' || !s.course.outline) return false;
    const next = withTicks(s.course.outline, readDone(storage, s.course.id));
    if (next !== s.course.outline) { store.set({course: {...s.course, outline: next}}); return true; }
    return false;
  }

  function onState(s, prev) {
    const inStudy = s.route.view === 'study' && s.course.state === 'ready' && s.course.id === s.route.course;
    if (studyTools) studyTools.hidden = !inStudy || !current(s);
    if (studyMedia) studyMedia.hidden = !inStudy || !current(s);
    if (!inStudy) {
      lessonFind.setPane(null);
      unitSlides.clear();
      if (shownKey) { shownKey = ''; seq++; }
      listeningStudios?.dispose();
      listeningStudios = null;
    }
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    guideDock.syncCourse(s.course.id, s.course.detail?.title || '');
    if ((!prev || s.course.outline !== prev.course?.outline) && keepTicks(s)) return;
    renderTick(s);
    if (s.route.view !== 'study') { pendingAnchor = null; if (speaking && s.route !== prev?.route) stopSpeaking(); return; }
    const hit = current(s);
    unitSlides.show(s.course.id, hit?.unit.id || s.route.unit);
    const key = `${s.course.id}/${s.route.unit || '-'}/${s.route.section || '-'}`;
    if (key !== shownKey) {
      shownKey = key;
      guideDock.syncSection(sectionSpec(hit));
      load(s);
    } else if (hit) {
      syncLessonFind();
      if (s.course.outline !== prev.course?.outline) renderSide(s, hit);
      if (s.reading?.resyncSeq !== prev?.reading?.resyncSeq) guideDock.syncSection(sectionSpec(hit));
      if (s.reading?.searchJump && s.reading?.searchJump !== prev?.reading?.searchJump) applySearchJump(s.reading.searchJump, hit);
      if (s.reading?.synteaJump && s.reading?.synteaJump !== prev?.reading?.synteaJump && s.reading.synteaJump.seq !== appliedSynteaJumpSeq) {
        const sj = s.reading.synteaJump;
        appliedSynteaJumpSeq = sj.seq;
        if (sj.openDeck && synteaSectionCtrl) {
          synteaSectionCtrl.openDeck({conceptQuery: sj.conceptQuery || '', filterMode: 'all'});
        } else if (sj.query) {
          highlightConceptInLesson(sj.query);
        }
      }
    }
    probeNarration();
  }
  const unsubscribe = store.subscribe(onState);
  onState(store.get(), null);
  return () => {
    lessonFind.dispose();
    lessonFind.trigger.remove();
    if (studyTools) { studyTools.hidden = true; studyTools.replaceChildren(); }
    if (studyMedia) { studyMedia.hidden = true; studyMedia.replaceChildren(); }
    unitSlides.clear();
    listeningStudios?.dispose();
    disposed = true; unsubscribe(); stopSpeaking({clearDone: true}); closePop(); closeConceptPop(); guideDock.dispose();
    try { win.removeEventListener?.('learning-hub:voice-settings-changed', onVoiceChanged); } catch { /* ignore */ }
    el.ownerDocument.removeEventListener('keydown', onKey);
    el.ownerDocument.removeEventListener('click', onDocClick);
  };
}
