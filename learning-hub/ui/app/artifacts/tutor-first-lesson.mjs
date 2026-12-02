/** Render the app-authored lesson from the bound signed learner row. */
import {h} from '../dom.mjs';

const short = (value, limit) => typeof value === 'string' && value.trim() && value.length <= limit;

export function normalizeFirstLesson(raw, text, course) {
  if (!raw || typeof course !== 'string' || raw.course !== course || raw.request !== text
      || !short(text, 420) || !short(raw.title, 64) || !short(raw.idea, 170)
      || !short(raw.example, 180) || !short(raw.check, 160) || !raw.check.endsWith('?')) return null;
  const {title, idea, example, check} = raw;
  const card = {title, idea, example, check};
  if (course === 'python') {
    if (!short(raw.code, 100) || !short(raw.output, 40)) return null;
    Object.assign(card, {code: raw.code, output: raw.output});
  }
  if (course === 'math-analysis') {
    if (!Array.isArray(raw.groups) || raw.groups.length !== 2
        || !raw.groups.every(size => Number.isInteger(size) && size >= 1 && size <= 8)) return null;
    card.groups = raw.groups;
  }
  return card;
}

function groupsIllustration(groups) {
  const count = groups.reduce((total, size) => total + size, 0);
  return h('div', {class: 'lh-first-lesson-groups', attrs: {
    role: 'img', 'aria-label': `${groups[0]} buttons and ${groups[1]} buttons make ${count} buttons.`,
  }}, groups.map(size => h('div', {class: 'lh-first-lesson-group', attrs: {'aria-hidden': 'true'}},
    h('div', {class: 'lh-first-lesson-buttons'}, Array.from({length: size}, () => h('span'))),
    h('span', {text: `${size} buttons`}),
  )));
}

export function appendFirstLesson(root, {title, idea, example, check, code, output, groups}) {
  root.append(h('section', {class: 'lh-card lh-stack lh-tutor-first-lesson', attrs: {'aria-label': title}},
    h('strong', {text: title}),
    h('p', {text: idea}),
    h('div', {class: 'lh-first-lesson-example'},
      groups && groupsIllustration(groups),
      h('p', {text: example}),
      code && h('pre', null, h('code', {text: code})),
      output && h('p', null, 'Output ', h('code', {text: output}))),
    h('div', {class: 'lh-first-lesson-check'}, h('strong', {text: 'Your turn'}), h('p', {text: check})),
  ));
}
