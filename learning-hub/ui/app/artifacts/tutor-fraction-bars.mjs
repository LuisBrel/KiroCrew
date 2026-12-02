/** Compare fractions from a signed learner request without solving their sum. */
import {button, h} from '../dom.mjs';

const request = /\b(?:show|draw|make|display|use)\b[^.!?;\n]{0,80}?\b(?:fraction|same[- ]siz(?:e|ed)|same[- ]length|equal[- ]siz(?:e|ed)|equal[- ]length) bars?\b/gi;
const operand = String.raw`([0-9]{1,2})[ \t]*/[ \t]*([0-9]{1,2})`;
const sum = new RegExp(String.raw`(?<![\w/.-])${operand}[ \t]*\+[ \t]*${operand}(?![\w/]|\.\d)`, 'g');
const decline = /\b(?:plain[- ]text|text[- ]only|only (?:as text|in (?:plain )?text|in (?:this )?chat|the code)|manual(?:ly| mode)|(?:no|without) (?:any |an? )?(?:widgets?|artifacts?|visuals?|diagrams?|bars?|fraction bars?)|(?:don['’]t|do not) (?:show|draw|make|display|use)[^.!?;\n]{0,42}?\bbars?\b|html|svg|source code)\b|```|~~~/i;
const common = /\b(?:switch|toggle|repartition|show)\b[^.!?;\n]{0,60}?\b(?:common[- ]denominator|matching[- ]sized pieces|matching partitions)\b/i;
const independent = /\b(?:let me try|on my own|no hints?|without (?:any )?hints?|leave (?:the |both |my )?(?:sum|answer|common denominator)|(?:don['’]t|do not) (?:give|show|tell|reveal))\b/i;
const operators = /^[+\-−×÷*/=^]$/;

export function normalizeFractionBars(raw, text) {
  if (typeof text !== 'string' || text.length > 900 || decline.test(text) || typeof raw?.common !== 'boolean'
      || (text.match(/[0-9]+[ \t]*\/[ \t]*[0-9]+/g) || []).length !== 2) return null;
  const requests = [...text.matchAll(request)], expressions = [...text.matchAll(sum)];
  if (requests.length !== 1 || expressions.length !== 1 || requests[0][0] !== raw.request
      || expressions[0][0] !== raw.expression) return null;
  const [expression, ...operands] = expressions[0];
  const {index} = expressions[0];
  if (operators.test(text.slice(0, index).trimEnd().slice(-1))
      || operators.test(text.slice(index + expression.length).trimStart()[0] || '')) return null;
  const [n1, d1, n2, d2] = operands.map(Number);
  if (!(0 < n1 && n1 < d1 && d1 <= 12 && 0 < n2 && n2 < d2 && d2 <= 12 && d1 !== d2)) return null;
  let aligned = d1;
  while (aligned <= 24 && aligned % d2 !== 0) aligned += d1;
  return {values: [[n1, d1], [n2, d2]],
    aligned: raw.common && common.test(text) && !independent.test(text) && aligned <= 24 ? aligned : null};
}

function fractionRow(numerator, denominator) {
  const name = `${numerator}/${denominator}`;
  const bar = h('div', {class: 'lh-fraction-bar', attrs: {
    role: 'img', 'aria-label': `${name}. ${numerator} of ${denominator} equal pieces shaded.`,
  }}, Array.from({length: denominator}, (_, index) =>
    h('span', {class: index < numerator ? 'is-shaded' : '', attrs: {'aria-hidden': 'true'}})));
  bar.style.setProperty('--lh-fraction-parts', denominator);
  return h('div', {class: 'lh-fraction-example'}, h('span', {text: `${name} · ${denominator} equal pieces`}), bar);
}

export function appendFractionBars(root, {values, aligned}) {
  const title = 'Fraction bars';
  const bars = h('div', {class: 'lh-stack', attrs: {'aria-live': 'polite'}});
  const practice = values.map(pair => pair.join('/')).join(' + ');
  let matching = false;
  function update() {
    bars.replaceChildren(...values.map(([n, d]) => matching ? fractionRow(n * aligned / d, aligned) : fractionRow(n, d)));
  }
  const card = h('section', {class: 'lh-card lh-stack lh-tutor-fraction-bars', attrs: {'aria-label': title}},
    h('strong', {text: title}),
    h('div', {text: 'Both bars are the same size. The bottom number tells you how many equal pieces make one whole.'}),
    bars);
  if (aligned) {
    const toggle = button('Show matching partitions', {attrs: {'aria-pressed': 'false'}, onClick: () => {
      matching = !matching;
      toggle.setAttribute('aria-pressed', String(matching));
      update();
    }});
    card.append(toggle);
  }
  card.append(h('div', {text: `Your turn: ${practice}`}));
  update();
  root.append(card);
}
