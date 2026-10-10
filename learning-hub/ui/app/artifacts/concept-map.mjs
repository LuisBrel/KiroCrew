/** Concept map: the ideas of a topic side by side, each with an explanation and example.
 * {kind:'concept-map', title, topic_id?, nodes:[{label, explanation, example?}]}
 * G1: "I can explain these" -> not-scored at stage "explanation". */
import {h, button} from '../dom.mjs';

export const kind = 'concept-map';
export const label = 'Concept map';

const ok = (v, max = 10000) => typeof v === 'string' && v.trim() && v.length <= max;

export function valid(a) {
  if (!Array.isArray(a.nodes) || !a.nodes.length || a.nodes.length > 30) return 'This concept map is empty.';
  if (!a.nodes.every(n => n && ok(n.label, 200) && ok(n.explanation) && (n.example === undefined || typeof n.example === 'string'))) return 'This concept map is incomplete.';
  return '';
}

export function outcome() { return {result: 'not-scored', stage: 'explanation'}; }

export function mount(el, a, kit) {
  const list = h('ul', {class: 'lh-map'});
  for (const node of a.nodes) {
    const text = h('div', {class: 'lh-rich'});
    list.appendChild(h('li', null, h('strong', {text: node.label}), text));
    kit.render(text, node.example ? `${node.explanation}\n\n*Example:* ${node.example}` : node.explanation);
  }
  const done = button('I can explain these', {onClick: async () => {
    done.disabled = true;
    await kit.record({...outcome(), output: 'Reviewed the concept map'});
  }});
  el.append(list, h('div', {class: 'lh-row'}, done));
}
