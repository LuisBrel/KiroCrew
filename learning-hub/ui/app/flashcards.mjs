/** Flashcards in a native <dialog>: recall, show the answer, then say how well you
 * knew it. Again / Hard / Good / Easy become SM-2 grades 1 / 3 / 4 / 5 on the card's
 * shared schedule (B1), so a flashcard and the quiz question of the same guide atom
 * move together. Due cards come first. */
import {h, replace, button} from './dom.mjs';
import {friendlyError} from './api.mjs';
import {recordReview, nextReviewText, richInto, roundOf, GRADES} from './quiz.mjs';

export const RATES = Object.freeze([
  {label: 'Again', grade: GRADES.again, title: 'I did not know it. Show it again soon.'},
  {label: 'Hard', grade: GRADES.hard, title: 'I got there, with effort.'},
  {label: 'Good', grade: GRADES.good, title: 'I knew it.'},
  {label: 'Easy', grade: GRADES.easy, title: 'I knew it at once.'},
]);
export const DECK_SIZE = 20;

export function openFlashcards(ctx, set, {scopeWords = '', onDone = null, size = DECK_SIZE} = {}) {
  const items = roundOf(set.items, size);
  const total = items.length;
  const results = [];
  let index = 0;
  const count = h('p', {class: 'lh-small', dataset: {part: 'card-count'}});
  const front = h('div', {class: 'lh-face lh-front', dataset: {part: 'card-front'}});
  const back = h('div', {class: 'lh-face lh-back', attrs: {'aria-hidden': 'true'}, dataset: {part: 'card-back'}});
  const card = h('div', {class: 'lh-flip', dataset: {part: 'card'}}, front, back);
  const hint = h('p', {class: 'lh-small', style: {'margin-top': '6px', 'text-align': 'center'},
    text: 'Tap card or press Space to flip · 1–4 to rate'});
  const live = h('p', {class: 'lh-vh', attrs: {'aria-live': 'polite'}});
  const saveNote = h('p', {class: 'lh-small', attrs: {'aria-live': 'polite'}});
  const flip = button('Show answer', {primary: true, cls: 'lh-card-flip'});
  const rateButtons = RATES.map(r => button(r.label, {attrs: {title: r.title}, onClick: () => grade(r)}));
  const rate = h('div', {class: 'lh-rate', hidden: true, attrs: {role: 'group', 'aria-label': 'How well did you know it?'}, dataset: {part: 'rate'}}, rateButtons);
  const closeBtn = h('button', {type: 'button', class: 'lh-btn', text: 'Close', dataset: {close: ''}});
  const stage = h('div', null, count, card, hint, live, saveNote);
  const actions = h('div', {class: 'lh-dlg-actions lh-split'}, closeBtn, h('div', {class: 'lh-row'}, flip, rate));
  const where = scopeWords ? ` · ${scopeWords}` : '';
  // A never-seen card is due at once but it is not a review: count the two apart (R17 K5).
  const due = items.filter(i => i.due && i.status !== 'new').length;
  const fresh = items.filter(i => i.status === 'new').length;
  const handle = ctx.dialog({
    title: 'Recall, then check',
    description: `Flashcards${where} · ${total} ${total === 1 ? 'card' : 'cards'}${due ? `, ${due} due today` : ''}${fresh ? `, ${fresh} new` : ''}`,
    body: () => h('div', {dataset: {part: 'flashcards'}}, stage, actions),
    actions: [], className: 'lh-cards-dialog',
  });
  closeBtn.addEventListener('click', () => handle.close(null));
  handle.dialog.addEventListener('keydown', onKeydown);
  handle.done.then(() => {
    handle.dialog.removeEventListener('keydown', onKeydown);
    if (onDone) onDone(results);
  });

  function canFlip() {
    return !flip.hidden && !card.classList.contains('flipped');
  }

  function canRate() {
    return !rate.hidden && card.classList.contains('flipped') && rateButtons.every(b => !b.disabled);
  }

  function onKeydown(e) {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target.closest?.('input, textarea, select, [contenteditable]')) return;
    if (e.key === ' ' || e.key === 'Enter') {
      const control = e.target.closest?.('button, [role="button"], a[href], summary');
      if (!canFlip() || (control && control !== flip)) return;
      e.preventDefault();
      flip.click();
    } else if (/^[1-4]$/.test(e.key) && canRate()) {
      e.preventDefault();
      rateButtons[Number(e.key) - 1].click();
    }
  }

  card.addEventListener('click', e => {
    if (!canFlip() || e.target.closest('a, button, input, textarea, summary') || window.getSelection()?.toString()) return;
    flip.click();
  });

  let touchStart = null;
  card.addEventListener('touchstart', e => {
    touchStart = null;
    if (!canRate() || e.touches.length !== 1) return;
    const touch = e.touches[0];
    if (touch.clientX < 24 || touch.clientX > window.innerWidth - 24) return;
    touchStart = touch;
  }, {passive: true});
  card.addEventListener('touchend', e => {
    const start = touchStart;
    touchStart = null;
    const touch = e.changedTouches[0];
    if (!start || !touch || start.identifier !== touch.identifier || !canRate()) return;
    const dx = touch.clientX - start.clientX;
    const dy = touch.clientY - start.clientY;
    if (Math.abs(dx) >= 60 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      if (e.cancelable) e.preventDefault();
      grade(dx < 0 ? RATES[0] : RATES[2]);
    }
  }, {passive: false});
  card.addEventListener('touchcancel', () => { touchStart = null; }, {passive: true});

  function show() {
    const item = items[index];
    touchStart = null;
    count.textContent = `Card ${index + 1} of ${total}`;
    card.classList.remove('flipped');
    front.removeAttribute('aria-hidden');
    back.setAttribute('aria-hidden', 'true');
    richInto(ctx, front, item.prompt);
    richInto(ctx, back, item.answer || 'No answer is written for this card yet.');
    live.textContent = '';
    flip.hidden = false; rate.hidden = true;
    rateButtons.forEach(b => { b.disabled = false; });
    flip.focus();
  }

  flip.addEventListener('click', () => {
    if (!canFlip()) return;
    card.classList.add('flipped');
    front.setAttribute('aria-hidden', 'true');
    back.removeAttribute('aria-hidden');
    live.textContent = `Answer: ${items[index].answer || 'not written yet'}`;
    flip.hidden = true; rate.hidden = false;
    rateButtons[2].focus();
  });

  async function grade(r) {
    const item = items[index];
    rateButtons.forEach(b => { b.disabled = true; });
    const row = {cardId: item.cardId, grade: r.grade, ok: r.grade >= GRADES.hard, saved: false, label: r.label};
    results.push(row);
    saveNote.textContent = 'Saving…';
    try {
      const out = await recordReview(ctx.api, item.cardId, r.grade, set?.id);
      row.saved = true;
      saveNote.textContent = nextReviewText(out?.schedule);
    } catch (err) {
      saveNote.textContent = `This card was not saved. ${friendlyError(err)}`;
    }
    index += 1;
    if (index < total) show(); else summary();
  }

  function summary() {
    const again = results.filter(r => r.grade === GRADES.again).length;
    const head = h('h3', {text: `You reviewed ${total} ${total === 1 ? 'card' : 'cards'}`, attrs: {tabindex: '-1'}, dataset: {part: 'cards-result'}});
    replace(stage, head,
      h('p', {text: again ? `${again} marked Again will come back sooner.` : 'Nothing marked Again. Nice work.'}),
      h('p', {class: 'lh-small', text: results.some(r => !r.saved) ? 'Some cards were not saved.' : 'Your reviews are saved.'}));
    flip.hidden = true; rate.hidden = true;
    closeBtn.textContent = 'Done';
    head.focus();
  }

  if (total) show(); else { replace(stage, h('p', {text: 'This deck has no cards yet.'})); flip.hidden = true; }
  return handle;
}
