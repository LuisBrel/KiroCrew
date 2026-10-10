/** Worked steps: given, required, then one step at a time with the reason for each.
 * {kind:'worked-steps', title, topic_id?, given, required, steps:[{formula, why}], answer, check?}
 * Every text, formulas included, goes through the one renderer (fixes a3 C29).
 * G1: "I could explain each step" -> not-scored at stage "explanation". */
import {h, button} from '../dom.mjs';

export const kind = 'worked-steps';
export const label = 'Worked steps';

const ok = (v, max = 10000) => typeof v === 'string' && v.trim() && v.length <= max;

export function valid(a) {
  if (!ok(a.given) || !ok(a.required) || !ok(a.answer)) return 'These worked steps are incomplete.';
  if (!Array.isArray(a.steps) || !a.steps.length || a.steps.length > 30) return 'These worked steps are incomplete.';
  if (!a.steps.every(s => s && ok(s.formula) && (s.why === undefined || typeof s.why === 'string'))) return 'These worked steps are incomplete.';
  if (a.check !== undefined && typeof a.check !== 'string') return 'These worked steps are incomplete.';
  return '';
}

export function outcome() { return {result: 'not-scored', stage: 'explanation'}; }

export function mount(el, a, kit) {
  const given = h('div', {class: 'lh-rich'}), required = h('div', {class: 'lh-rich'});
  const list = h('ol', {class: 'lh-widget-steps'});
  const end = h('div', {class: 'lh-rich', hidden: true, dataset: {part: 'answer'}});
  const counter = h('p', {class: 'lh-small', attrs: {'aria-live': 'polite'}});
  const finish = h('div', {class: 'lh-row', hidden: true});
  let shown = 0;
  const next = button('Show the next step', {primary: true, onClick: step});
  function step() {
    if (shown >= a.steps.length) return;
    const s = a.steps[shown];
    const formula = h('div', {class: 'lh-rich'}), why = h('div', {class: 'lh-rich lh-why'});
    list.appendChild(h('li', null, formula, s.why ? why : null));
    kit.render(formula, s.formula);
    if (s.why) kit.render(why, s.why);
    shown += 1;
    counter.textContent = `Step ${shown} of ${a.steps.length}`;
    if (shown === a.steps.length) { next.hidden = true; end.hidden = false; finish.hidden = false; }
  }
  finish.append(button('I could explain each step', {onClick: async e => {
    e.currentTarget.disabled = true;
    await kit.record({...outcome(), output: 'Followed the worked steps'});
  }}));
  el.append(h('p', {class: 'lh-kicker', text: 'Given'}), given, h('p', {class: 'lh-kicker', text: 'Find'}), required, list, counter, next, end, finish);
  kit.render(given, a.given);
  kit.render(required, a.required);
  kit.render(end, a.check ? `**Answer:** ${a.answer}\n\n**Check:** ${a.check}` : `**Answer:** ${a.answer}`);
}
