/** Exact Spanish cards from authenticated learner text, with local per-card checking. */
import {button, h} from '../dom.mjs';

// Keep this intentionally limited physical-place grammar aligned with backend/tutor_ser_estar.py.
const feminine = '(?:biblioteca|escuela|estación|casa|farmacia|plaza|oficina|cafetería|iglesia|tienda|universidad|entrada|calle)';
const masculine = '(?:museo|hospital|edificio|parque|colegio|jardín|centro|puente|hotel|barrio|río)';
const femalePlace = new RegExp(`^la ${feminine}$`, 'u');
const malePlace = new RegExp(`^el ${masculine}$`, 'u');
const location = new RegExp(`^(?:(?:al lado|cerca|lejos|enfrente|delante|detrás) (?:de la ${feminine}|del ${masculine})|` +
  `(?:frente|junto) (?:a la ${feminine}|al ${masculine})|en (?:la ${feminine}|el ${masculine}))$`, 'u');
const sizes = {f: new Set(['grande', 'pequeña', 'amplia', 'estrecha']), m: new Set(['grande', 'pequeño', 'amplio', 'estrecho'])};
const quotes = /«([^«»\r\n]{1,120})»|“([^“”\r\n]{1,120})”|"([^"\r\n]{1,120})"/gu;
const option = '(?:«(?:es|está)»|“(?:es|está)”|"(?:es|está)")';
const optionPair = new RegExp(String.raw`^botones?\s+${option}\s*(?:y|o|,)\s*${option}$`, 'iu');
const request = /^(?:tarjetas? (?:para completar|con huecos)|completa\w* (?:estas|las) tarjetas?)$/iu;
const timing = /^(?:s[oó]lo cuando (?:yo )?(?:elija|seleccione|pulse|haga clic)|(?:al|tras|despu[eé]s de) (?:elegir|seleccionar|pulsar|hacer clic))$/iu;
const ambiguous = /\b(?:eventos?|exposici[oó]n|inauguraci[oó]n|concierto|espect[aá]culo|se celebra|tiene lugar|hoy|por ahora|en este momento|temporalmente|parece|despu[eé]s de la reforma)\b/iu;
const fold = text => text.normalize('NFC').trim().toLowerCase().replace(/\s+/gu, ' ');
const quoted = text => Array.from(text.matchAll(quotes), match => match[1] ?? match[2] ?? match[3]);

function classify(sentence) {
  const parts = fold(sentence).replace(/\.$/u, '').split(' ___ ');
  if (parts.length !== 2) return null;
  const [subject, phrase] = parts;
  const gender = femalePlace.test(subject) ? 'f' : malePlace.test(subject) ? 'm' : null;
  if (!gender) return null;
  if (location.test(phrase)) return 'location';
  return sizes[gender].has(phrase) ? 'size' : null;
}

export function normalizeSerEstar(raw, text) {
  if (typeof text !== 'string' || text.length > 1600 || !Array.isArray(raw?.cards) || raw.cards.length < 2 || raw.cards.length > 4
      || ambiguous.test(text) || ![[raw.request, request], [raw.options, optionPair], [raw.timing, timing]]
        .every(([fragment, pattern]) => typeof fragment === 'string' && pattern.test(fragment) && text.includes(fragment))) return null;
  const buttons = quoted(raw.options).map(fold);
  const cards = quoted(text).filter(value => value.includes('___'));
  if (buttons.length !== 2 || new Set(buttons).size !== 2 || cards.length !== raw.cards.length
      || (text.match(/___/gu) || []).length !== cards.length || new Set(cards.map(fold)).size !== cards.length
      || !cards.every((card, index) => card === raw.cards[index])) return null;
  const cues = cards.map(classify);
  if (cues.includes(null)) return null;
  return {buttons, cards: cards.map((text, index) => ({text, cue: cues[index]}))};
}

const explanations = {
  location: {answer: 'está', explanation: 'Usamos «está» para decir dónde se encuentra un lugar.'},
  size: {answer: 'es', explanation: 'Usamos «es» para describir una característica, como el tamaño.'},
};

export function appendSerEstar(root, {buttons, cards}) {
  const title = 'Completa con es o está';
  root.appendChild(h('section', {class: 'lh-card lh-stack lh-tutor-ser-estar', dataset: {part: 'spanish-ser-estar'},
    attrs: {lang: 'es', 'aria-label': title}}, h('strong', {text: title}), cards.map(({text, cue}, index) => {
    const {answer, explanation} = explanations[cue];
    const feedback = h('p', {class: 'lh-ser-estar-feedback', attrs: {role: 'status', 'aria-atomic': 'true'}});
    const choices = buttons.map(value => button(value, {
      attrs: {'aria-pressed': 'false'},
      onClick: () => {
        choices.forEach((choice, i) => choice.setAttribute('aria-pressed', String(buttons[i] === value)));
        const sentence = text.replace('___', answer).trim().replace(/\.$/u, '');
        feedback.textContent = `${value === answer ? 'Correcto.' : 'No es correcto.'} ${sentence}. ${explanation}`;
      },
    }));
    return h('fieldset', null, h('legend', {text: `Tarjeta ${index + 1}`}), h('p', {text}),
      h('div', {class: 'lh-row lh-ser-estar-choices'}, choices), feedback);
  })));
}
