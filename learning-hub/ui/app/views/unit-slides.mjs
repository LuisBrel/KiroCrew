import {h, uid} from '../dom.mjs';
import {isSafeId, plainTitle} from '../api.mjs';

function slideDeck(api, course, unit, deck) {
  const url = api.paths.unitSlideFile(course, unit, deck.id);
  const preview = `${url}#page=${deck.page}&view=FitH`;
  const title = plainTitle(deck.title, 'University slides');
  const details = h('details', {class: 'lh-unit-slide'});
  const body = h('div', {class: 'lh-unit-slide-body'},
    h('div', {class: 'lh-row'},
      h('a', {class: 'lh-btn lh-btn-sm', attrs: {href: preview, target: '_blank', rel: 'noopener',
        'aria-label': `Open PDF in a new tab: ${title}`}, text: 'Open PDF'}),
      h('a', {class: 'lh-btn lh-btn-sm', attrs: {href: url, download: '',
        'aria-label': `Download PDF: ${title}`}, text: 'Download PDF'})));
  details.append(h('summary', {text: title}), body);
  details.addEventListener('toggle', () => {
    if (!details.open || body.querySelector('iframe')) return;
    body.append(h('iframe', {class: 'lh-unit-slide-frame', attrs: {src: preview, title}}));
  });
  return details;
}

export function createUnitSlides(api) {
  const label = uid('lh-unit-slides');
  const el = h('section', {class: 'lh-unit-slides', hidden: true, attrs: {'aria-labelledby': label}});
  let selection = null;

  function clear() {
    selection = null;
    el.hidden = true;
    el.replaceChildren();
  }

  async function show(course, unit) {
    if (selection?.course === course && selection?.unit === unit) return;
    clear();
    if (!isSafeId(course) || !isSafeId(unit)) return;
    const request = selection = {course, unit};
    let result;
    try { result = await api.get(api.paths.unitSlides(course, unit)); }
    catch {
      if (selection !== request) return;
      const retry = h('button', {class: 'lh-btn lh-btn-sm', attrs: {type: 'button'}, text: 'Retry slides'});
      retry.addEventListener('click', () => { clear(); void show(course, unit); });
      el.replaceChildren(h('h2', {id: label, text: 'University slides'}),
        h('p', {text: 'The slide list could not load. You can continue with the lesson below.'}), retry);
      el.hidden = false;
      return;
    }
    if (selection !== request || result?.course_id !== course || result.unit_id !== unit
        || !Array.isArray(result.decks)) return;
    const decks = result.decks.filter(deck => isSafeId(deck?.id) && Number.isSafeInteger(deck.page) && deck.page > 0);
    const unavailable = Array.isArray(result.unavailable) ? result.unavailable.filter(deck => isSafeId(deck?.id)) : [];
    if (decks.length || unavailable.length) {
      el.replaceChildren(h('h2', {id: label, text: 'University slides'}),
        ...decks.map(deck => slideDeck(api, course, unit, deck)),
        ...unavailable.map(deck => h('p', {text: `${plainTitle(deck.title, 'University slides')} — PDF unavailable. You can continue with the lesson below.` })));
      el.hidden = false;
    }
  }

  return {el, show, clear};
}
