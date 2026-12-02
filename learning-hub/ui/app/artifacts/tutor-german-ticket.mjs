/** Native ticket practice for a signed request for exactly one gated destination question. */
import {button, h} from '../dom.mjs';

const scene = /^(?:fahrkarten|ticket)[- ]?schalter$/iu;
const single = '(?:„einfach“|«einfach»|“einfach”|"einfach")';
const returned = '(?:„hin und zurück“|«hin und zurück»|“hin und zurück”|"hin und zurück")';
const fareOptions = new RegExp(`^schaltfl[aä]chen?[, :]+(?:${single} (?:und|oder) ${returned}|${returned} (?:und|oder) ${single})$`, 'iu');
const ask = /^(?:danach|anschlie(?:ß|ss)end|nach (?:der|meiner) wahl|nach (?:dem|einem) klick)\b[^.!?\n]{0,28}?\b(?:(?:genau|nur) )?eine (?:kurze |einzige )?frage\b[^.!?\n]{0,42}?\bnach (?:meinem|dem|unserem) ziel$/iu;
const learner = /^(?:schreib(?:e)? (?:die antwort des lernenden|meine antwort) nicht vor|lass mich selbst antworten|keine beispielantwort)$/iu;
const decline = new RegExp(String.raw`\b(?:plain[- ]text|text[- ]only|nur (?:als )?(?:klartext|text)|nur im chat|manuell|`
  + String.raw`(?:ohne|keine?) (?:schaltfl[aä]chen|buttons|widgets?|artefakte?)|(?:no|without) (?:an? )?(?:widgets?|artifacts?|buttons?)|`
  + String.raw`nur (?:den |als )?(?:html[ -]?|quell)code|ich m[oö]chte kein (?:interaktives fenster|panel)|`
  + String.raw`[uü]bersetz\w*|erkl[aä]r\w*|korrigier\w*|zus[aä]tzlich|auf (?:englisch|spanisch))\b|`
  + String.raw`(?:^|[.!?;]\s*)kein (?:interaktives fenster|panel)\b`, 'iu');

export function normalizeGermanTicket(raw, text) {
  if (typeof text !== 'string' || text.length > 1600 || /```|~~~/.test(text) || decline.test(text) || !raw) return null;
  const fragments = [[raw.scene, scene], [raw.fares, fareOptions], [raw.ask, ask], [raw.learner, learner]];
  let previous = -1;
  for (const [fragment, pattern] of fragments) {
    if (typeof fragment !== 'string' || !pattern.test(fragment) || text.split(fragment).length !== 2) return null;
    const offset = text.indexOf(fragment);
    if (offset <= previous) return null;
    previous = offset;
  }
  const phrase = raw.fares.toLowerCase();
  const fares = phrase.indexOf('einfach') < phrase.indexOf('hin und zurück')
    ? ['einfach', 'hin und zurück'] : ['hin und zurück', 'einfach'];
  return {fares};
}

export function appendGermanTicket(root, {fares}) {
  const question = h('p', {class: 'lh-ticket-question', attrs: {role: 'status', 'aria-atomic': 'true'}});
  const controls = fares.map(fare => button(fare, {
    attrs: {'aria-pressed': 'false'},
    onClick: () => {
      controls.forEach((choice, index) => choice.setAttribute('aria-pressed', String(fares[index] === fare)));
      if (!question.textContent) question.textContent = 'Wohin möchten Sie fahren?';
    },
  }));
  const title = 'Am Fahrkartenschalter';
  root.appendChild(h('section', {class: 'lh-card lh-stack lh-tutor-ticket', dataset: {part: 'german-ticket-counter'},
    attrs: {lang: 'de', 'aria-label': title}}, h('strong', {text: title}),
    h('div', {class: 'lh-row lh-ticket-choices', attrs: {role: 'group', 'aria-label': 'Fahrkarte wählen'}}, controls), question));
}
