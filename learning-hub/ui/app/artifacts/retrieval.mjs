/** Retrieval card: try to recall, reveal, then say honestly how it went.
 * {kind:'retrieval', title, topic_id, question, answer, explanation?}
 * G1: "I got it" -> pass, "Not yet" -> fail, both at stage "recall". */
import {h, button} from '../dom.mjs';

export const kind = 'retrieval';
export const label = 'Recall question';

export function valid(a) {
  for (const f of ['question', 'answer']) if (typeof a[f] !== 'string' || !a[f].trim() || a[f].length > 10000) return 'This recall question is incomplete.';
  if (a.explanation !== undefined && (typeof a.explanation !== 'string' || a.explanation.length > 10000)) return 'This recall question is incomplete.';
  return '';
}

/** The assessment for a self-check: never correct/incorrect (G1). */
export function outcome(gotIt) { return {result: gotIt ? 'pass' : 'fail', stage: 'recall'}; }

export function mount(el, a, kit) {
  const q = h('div', {class: 'lh-rich', dataset: {part: 'question'}});
  const typed = h('textarea', {class: 'lh-input', rows: 2, attrs: {'aria-label': 'Your answer (optional)'}, placeholder: 'Write what you remember first (optional)'});
  const answer = h('div', {class: 'lh-rich', hidden: true, dataset: {part: 'answer'}});
  const feedback = h('p', {class: 'lh-feedback', attrs: {'aria-live': 'polite'}});
  const grade = h('div', {class: 'lh-row', hidden: true});
  const reveal = button('Show the answer', {primary: true, onClick: () => {
    answer.hidden = false; grade.hidden = false; reveal.hidden = true;
    grade.querySelector('button').focus();
  }});
  async function choose(gotIt) {
    for (const b of grade.querySelectorAll('button')) b.disabled = true;
    feedback.dataset.tone = gotIt ? 'success' : 'danger';
    feedback.textContent = gotIt ? 'Well remembered.' : 'Good to know. This topic will come back in your practice.';
    await kit.record({...outcome(gotIt), output: typed.value.trim() || (gotIt ? 'Recalled it' : 'Could not recall it')});
  }
  grade.append(button('I got it', {icon: 'check', onClick: () => choose(true)}), button('Not yet', {onClick: () => choose(false)}));
  el.append(q, typed, reveal, answer, grade, feedback);
  kit.render(q, a.question);
  kit.render(answer, a.explanation ? `${a.answer}\n\n${a.explanation}` : a.answer);
}
