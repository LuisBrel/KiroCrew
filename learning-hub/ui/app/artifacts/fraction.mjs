/** Fraction division practice: a/b ÷ c/d with the learner's own answer.
 * {kind:'fraction-division', title, topic_id, values:[a, b, c, d]} (integers 1..12)
 * G1: right -> pass, wrong -> fail; stage "guided-execution" when the hint was used,
 * else "independent-execution". */
import {h, button, uid} from '../dom.mjs';

export const kind = 'fraction-division';
export const label = 'Fraction practice';

export function valid(a) {
  const v = a.values;
  if (!Array.isArray(v) || v.length !== 4 || !v.every(n => Number.isInteger(n) && n >= 1 && n <= 12)) return 'This fraction exercise has unusable numbers.';
  return '';
}

function gcd(x, y) { x = Math.abs(x); y = Math.abs(y); while (y) [x, y] = [y, x % y]; return x || 1; }

/** The exact quotient, reduced: [numerator, denominator]. */
export function quotient([a, b, c, d]) { const n = a * d, m = b * c, g = gcd(n, m); return [n / g, m / g]; }

/** Is the typed answer equal to the quotient? Accepts "15/8", "1 7/8", "1.875" and spaces. */
export function checkAnswer(values, text) {
  const [n, m] = quotient(values);
  const s = String(text ?? '').trim().replace(/\s+/g, ' ');
  let p = s.match(/^(-?\d+) (\d+)\s*\/\s*(\d+)$/);
  if (p) { const whole = Number(p[1]), num = Number(p[2]), den = Number(p[3]); return den > 0 && (whole * den + num) * m === n * den; }
  p = s.match(/^(-?\d+)\s*\/\s*(\d+)$/);
  if (p) { const num = Number(p[1]), den = Number(p[2]); return den > 0 && num * m === n * den; }
  p = s.match(/^-?\d+(?:\.\d+)?$/);
  return p ? Math.abs(Number(s) - n / m) < 1e-9 : false;
}

export function outcome(right, hinted) { return {result: right ? 'pass' : 'fail', stage: hinted ? 'guided-execution' : 'independent-execution'}; }

export function mount(el, a, kit) {
  const [x, y, z, w] = a.values;
  let hinted = false, done = false;
  const id = uid('lh-frac');
  const problem = h('div', {class: 'lh-rich', dataset: {part: 'problem'}});
  const input = h('input', {class: 'lh-input', id, type: 'text', inputMode: 'text', autocomplete: 'off', placeholder: 'For example 3/4'});
  const hint = h('div', {class: 'lh-rich', hidden: true, dataset: {part: 'hint'}});
  const feedback = h('p', {class: 'lh-feedback', attrs: {'aria-live': 'polite'}});
  const check = button('Check my answer', {primary: true, onClick: submit});
  const hintBtn = button('Show a hint', {onClick: () => { hinted = true; hint.hidden = false; hintBtn.disabled = true; }});
  input.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); submit(); } });
  async function submit() {
    if (done || !input.value.trim()) { input.focus(); return; }
    done = true; check.disabled = true; input.disabled = true;
    const right = checkAnswer(a.values, input.value);
    const [n, m] = quotient(a.values);
    feedback.dataset.tone = right ? 'success' : 'danger';
    feedback.textContent = right ? `Right: ${n}/${m}.` : `Not quite. The answer is ${n}/${m}.`;
    await kit.record({...outcome(right, hinted), support: hinted ? ['hint'] : [], output: input.value.trim()});
  }
  el.append(problem, h('label', {class: 'lh-label', attrs: {for: id}, text: 'Your answer as a fraction'}), input, h('div', {class: 'lh-row'}, check, hintBtn), hint, feedback);
  kit.render(problem, `Work out $\\frac{${x}}{${y}} \\div \\frac{${z}}{${w}}$.`);
  kit.render(hint, `Keep the first fraction, change $\\div$ to $\\times$, and flip the second: $\\frac{${x}}{${y}} \\times \\frac{${w}}{${z}}$.`);
}
