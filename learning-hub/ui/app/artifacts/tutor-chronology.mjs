/** A local practice check for the exact dated cards bound by the Tutor gateway. */
import {button, h} from '../dom.mjs';
import {enhanceCode} from '../render-client.mjs';

const DATE = /^[1-9][0-9]{3}(?:-[0-9]{2}-[0-9]{2})?$/;
const SOURCE_DATE = /(?<![\p{L}\p{N}_/−-])[1-9][0-9]{3}(?:-[0-9]{2}-[0-9]{2})?(?![\p{L}\p{N}_/−-])/gu;

export function normalizeChronology(raw, learnerText) {
  if (!raw || !['earliest', 'latest'].includes(raw.direction) || !Array.isArray(raw.cards)
    || raw.cards.length < 2 || raw.cards.length > 5 || typeof learnerText !== 'string') return null;
  const dates = new Set();
  const cards = [];
  for (const card of raw.cards) {
    if (typeof card?.date !== 'string' || !DATE.test(card.date) || dates.has(card.date)
      || typeof card.text !== 'string' || !card.text.trim() || card.text.length > 320
      || !learnerText.includes(card.text)) return null;
    const textDates = card.text.match(SOURCE_DATE);
    if (textDates?.length !== 1 || textDates[0] !== card.date) return null;
    if (cards.length && card.date.length !== cards[0].date.length) return null;
    if (card.date.length === 10) {
      const iso = new Date(`${card.date}T00:00:00Z`);
      if (!Number.isFinite(iso.valueOf()) || iso.toISOString().slice(0, 10) !== card.date) return null;
    }
    dates.add(card.date);
    cards.push({date: card.date, text: card.text});
  }
  return {kind: 'chronology', direction: raw.direction, cards};
}

export function appendChronology(root, {cards, direction}) {
  const follows = direction === 'latest' ? (a, b) => a > b : (a, b) => a < b;
  const ordered = dates => dates.every((date, index) => index === 0 || follows(dates[index - 1], date));
  const initial = ordered(cards.map(card => card.date)) ? [cards.at(-1), ...cards.slice(0, -1)] : cards;
  const list = h('ol');
  const status = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-live': 'polite', 'aria-atomic': 'true'}});

  function updateButtons() {
    for (const li of list.children) {
      const [up, down] = li.querySelectorAll('button');
      up.setAttribute('aria-disabled', String(!li.previousElementSibling));
      down.setAttribute('aria-disabled', String(!li.nextElementSibling));
    }
  }

  for (const card of initial) {
    const item = h('li', {dataset: {date: card.date}});
    function move(up, control) {
      const neighbor = up ? item.previousElementSibling : item.nextElementSibling;
      if (!neighbor) return;
      list.insertBefore(up ? item : neighbor, up ? neighbor : item);
      updateButtons();
      if (item.ownerDocument.activeElement !== control) control.focus();
      const position = Array.from(list.children).indexOf(item) + 1;
      status.textContent = `${card.date} moved to position ${position} of ${cards.length}.`;
    }
    const up = button('Move up', {attrs: {'aria-label': `Move ${card.date} up`}, onClick: () => move(true, up)});
    const down = button('Move down', {attrs: {'aria-label': `Move ${card.date} down`}, onClick: () => move(false, down)});
    item.append(h('p', {text: card.text}), h('div', {class: 'lh-row lh-chronology-buttons'}, up, down));
    list.appendChild(item);
  }
  updateButtons();
  const check = button('Check order', {onClick: () => {
    const dates = Array.from(list.children, li => li.dataset.date);
    status.textContent = ordered(dates) ? 'Correct chronological order.' : 'The order needs another try. Move the cards and check again.';
  }});
  const label = 'Order the dated cards';
  const sequence = direction === 'latest' ? 'latest to earliest' : 'earliest to latest';
  const region = h('section', {class: 'lh-card lh-stack lh-tutor-chronology', dataset: {part: 'chronology'}, attrs: {'aria-label': label}},
    h('strong', {text: label}), h('p', {text: `Arrange the cards from ${sequence}, then check your order.`}), list, check, status);
  root.appendChild(region);
}

export function chronologyReply(root, content, spec, win) {
  if (spec) appendChronology(root, spec);
  const notes = h('div', {class: 'lh-chronology-notes-body', hidden: true},
    h('pre', {class: 'md-code'}, h('code', {text: content})));
  enhanceCode(notes, {win});
  const copy = notes.querySelector('.lh-copy');
  copy?.setAttribute('aria-label', 'Copy tutor notes');
  copy?.setAttribute('title', 'Copy tutor notes');
  const disclosure = h('details', {class: 'lh-chronology-notes'},
    h('summary', {text: 'Tutor notes'}), notes);
  disclosure.addEventListener('toggle', () => { notes.hidden = !disclosure.open; });
  root.appendChild(disclosure);
}
