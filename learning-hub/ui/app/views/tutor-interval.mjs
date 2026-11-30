/** Local practice for a single displayed inequality of the form (x-a)/(x-b) ⋚ 0. */
import {h, uid} from '../dom.mjs';

const fraction = /^\(x([+-]\d{1,3})?\)\/\(x([+-]\d{1,3})?\)(<=|>=|[<>])0$/;
const relation = {'<': '<', '<=': '≤', '>': '>', '>=': '≥'};

function readProblem(expression) {
  if (/\d\s+\d/.test(expression)) return null;
  const compact = expression.trim().replaceAll('−', '-').replace(/\s+/g, '')
    .replace(/\\(?:left|right)\b/g, '').replace(/\\(?:d|t)?frac\{(x(?:[+-]\d{1,3})?)\}\{(x(?:[+-]\d{1,3})?)\}/g, '($1)/($2)')
    .replace(/\\leq?|≤/g, '<=').replace(/\\geq?|≥/g, '>=');
  const match = fraction.exec(compact);
  if (!match) return null;
  const zero = -Number(match[1] || 0), pole = -Number(match[2] || 0);
  if (zero === pole) return null;
  return {zero, pole, op: match[3], label: compact.replace(match[3], ' ' + relation[match[3]] + ' ')};
}

function displayedProblem(root) {
  const restricted = /\b(?:assuming|provided that|restricted to|only (?:for|consider)|natural numbers?|integers?|nonnegative|nonpositive|(?:positive|negative) (?:real|values?|x\b)|x (?:is (?:positive|negative)|between|from)|(?:on|over|within|in) (?:the )?interval(?! notation))\b/i;
  const excludedValue = /\b(?:exclud(?:e|ing)|except(?: for)?|other than|apart from)\s+(?:the (?:value|number)\s+)?(?:[-+−]?\d|zero|one|two|three|four|five|six|seven|eight|nine|all |any |every |x\b)/i;
  if (restricted.test(root.textContent) || excludedValue.test(root.textContent)
      || /\bx\s*[<>≤≥∈]|[<>≤≥]\s*x\b/i.test(root.textContent)) return null;
  const expressions = [...root.querySelectorAll('math annotation[encoding="application/x-tex"], p, code')];
  const problems = new Map();
  for (const el of expressions) {
    if (el.closest('blockquote,details,table,pre') || (el.localName === 'p' && el.querySelector('math,code'))) continue;
    const expression = el.textContent.trim();
    const problem = readProblem(expression);
    if (problem) {
      const math = el.closest('math');
      if (math) problem.math = math.cloneNode(true);
      if (math || !problems.has(problem.label)) problems.set(problem.label, problem);
    }
    else if ((el.localName === 'annotation' && /[<>=≤≥≠∈]|\\(?:le|ge|ne|in|notin|lt|gt)/.test(expression))
        || /\bx\s*(?:[<>≤≥≠=∈]|is (?:positive|negative))|[<>≤≥]\s*x\b/i.test(expression)) return null;
  }
  if (problems.size === 1) return problems.values().next().value;
  return null;
}

function endpoint(value) {
  if (/^\+?(?:inf(?:inity)?|∞)$/i.test(value)) return Infinity;
  if (/^-(?:inf(?:inity)?|∞)$/i.test(value)) return -Infinity;
  if (!/^[+-]?(?:\d{1,6}(?:\.\d{1,6})?|\.\d{1,6})$/.test(value)) return NaN;
  return Number(value);
}

function parseIntervals(value) {
  const parts = value.trim().replace(/^x\s*∈\s*/i, '').replaceAll('−', '-').split(/\s*(?:∪|\\cup|union|U)\s*/i);
  if (parts.length > 8) return null;
  const intervals = [];
  for (const part of parts) {
    const m = /^([([\]])([^,;]+)[,;]([^,;]+)([)\]\[])$/.exec(part.trim());
    if (!m) return null;
    const lo = endpoint(m[2].trim()), hi = endpoint(m[3].trim());
    const left = m[1] === '[', right = m[4] === ']';
    if (!(lo <= hi) || (lo === hi && !(left && right)) ||
        (left && !Number.isFinite(lo)) || (right && !Number.isFinite(hi))) return null;
    intervals.push({lo, hi, left, right});
  }
  return intervals;
}

function contains(intervals, x) {
  return intervals.some(({lo, hi, left, right}) =>
    (x > lo || (left && x === lo)) && (x < hi || (right && x === hi)));
}

function solution({zero, pole, op}, x) {
  if (x === pole) return false;
  if (x === zero) return op.endsWith('=');
  const positive = (x > zero) === (x > pole);
  return op.startsWith('>') === positive;
}

function matches(problem, intervals) {
  // Membership is constant between every two consecutive candidate endpoints.
  const boundaries = [problem.zero, problem.pole, ...intervals.flatMap(i => [i.lo, i.hi])].filter(Number.isFinite);
  const points = [...new Set(boundaries)].sort((a,b) => a-b);
  const sample = [points[0]-1, points.at(-1)+1, ...points,
    ...points.slice(1).map((p,i) => (p+points[i])/2)];
  return sample.every(x => solution(problem,x) === contains(intervals,x));
}

function plot(problem) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  const ends = [problem.zero, problem.pole].sort((a,b) => a-b);
  svg.setAttribute('viewBox', '0 0 340 70');
  svg.setAttribute('role', 'img');
  svg.setAttribute('class', 'lh-sim-svg');
  const sides = problem.op.startsWith('>') ? 'outside the two marked points' : 'between the two marked points';
  const zeroState = problem.op.endsWith('=') ? 'included' : 'excluded';
  svg.setAttribute('aria-label', `Solution number line, shaded ${sides}. ${problem.pole} is excluded. ${problem.zero} is ${zeroState}.`);
  function draw(tag, attrs, text = '') {
    const node = document.createElementNS(ns, tag);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key, value);
    node.textContent = text;
    svg.append(node);
  }
  draw('line', {x1:13,x2:327,y1:30,y2:30,stroke:'currentColor'});
  const positions = [13,100,240,327];
  const probes = [ends[0]-1,(ends[0]+ends[1])/2,ends[1]+1];
  probes.forEach((x,i) => {
    if (!solution(problem,x)) return;
    draw('line',{x1:positions[i],x2:positions[i+1],y1:30,y2:30,stroke:'var(--lh-accent, currentColor)','stroke-width':5});
    if (i === 0 || i === 2) draw('path', {d:i === 0 ? 'M20 24 L13 30 L20 36' : 'M320 24 L327 30 L320 36',
      fill:'none',stroke:'var(--lh-accent, currentColor)','stroke-width':3});
  });
  ends.forEach((x,i) => {
    draw('circle',{cx:positions[i+1],cy:30,r:5,stroke:'currentColor','stroke-width':2,
      fill:solution(problem,x) ? 'currentColor' : 'var(--lh-card, Canvas)'});
    draw('text',{x:positions[i+1],y:57,'text-anchor':'middle',fill:'currentColor'},String(x));
  });
  return svg;
}

export function appendIntervalPractice(root, solo = false) {
  const problem = displayedProblem(root);
  if (!problem) return;
  // In a requested solo exercise, even an otherwise good explanation can contain the answer.
  // Preserve the original notes and expose them on request after the first valid attempt.
  const notes = solo ? h('details', null, h('summary', {text: 'Read the tutor’s original notes'}), ...root.childNodes) : null;
  const fieldId = uid('lh-interval'), equationId = uid('lh-interval-equation'), syntaxId = uid('lh-interval-syntax');
  const field = h('input', {id:fieldId, type:'text', class:'lh-input', maxLength:160,
    attrs:{autocomplete:'off', autocapitalize:'off', spellcheck:'false','aria-describedby':equationId + ' ' + syntaxId}});
  const feedback = h('p', {class:'lh-small', attrs:{role:'status'}});
  const figure = h('div');
  const form = h('form', {class:'lh-sim lh-interval-practice',dataset:{part:'interval-practice'}},
    h('label', {attrs:{for:fieldId}}, h('strong',{text:solo ? 'Solve the inequality' : 'Check your interval'})),
    h('div', {id:equationId, class:'lh-interval-equation', attrs:{role:'group', 'aria-label':problem.label + ', for real x'}},
      problem.math || h('span', {class:'lh-mono-num', text:problem.label}), h('small', {text:'for real x'})), field,
    h('p',{id:syntaxId,class:'lh-small',text:'Use ( ) or [ ] for endpoints, inf for infinity, and U for a union.'}),
    h('button',{type:'submit',class:'lh-btn primary',text:'Check interval'}),feedback,figure);
  field.addEventListener('input', () => { feedback.textContent = ''; figure.replaceChildren(); });
  form.addEventListener('submit', event => {
    event.preventDefault();
    const intervals = parseIntervals(field.value);
    figure.replaceChildren();
    if (!intervals) {
      feedback.textContent = 'Enter interval notation, such as (a,b] with numbers in place of a and b.';
      return;
    }
    if (notes && !notes.parentNode) form.after(notes);
    if (matches(problem, intervals)) {
      feedback.textContent = 'Correct. Your interval includes exactly the values that satisfy the inequality.';
      figure.append(plot(problem));
    } else if (contains(intervals, problem.pole)) {
      feedback.textContent = 'Your interval includes a value where the denominator is zero. Revise that part and try again.';
    } else {
      feedback.textContent = 'Check the sign on each part of the number line and whether the numerator’s zero is included.';
    }
  });
  root.append(form);
}
