/** Career paths & Skill roadmaps tab (top-level section right after Degree). */
import {button, h} from '../dom.mjs';
import {mountLearningPaths} from './learning-paths.mjs';

export function mount(el, ctx) {
  const hero = h('section', {class: 'lh-card lh-paths-hero', dataset: {part: 'paths-hero'}},
    h('div', {class: 'lh-paths-hero-head'},
      h('div', null,
        h('div', {class: 'lh-kicker', text: 'Career & skill structure'}),
        h('h2', {text: 'Career paths & skill roadmaps'}),
        h('p', {class: 'lh-small', text: 'Inspect target roles, required skills, structured learning stages, portfolio projects, and topic roadmaps — then jump straight to any lesson in Study.'})),
      button('Review degree plan', {icon: 'cap', onClick: () => ctx.navigate({view: 'degree'})})));
  const body = h('div', {class: 'lh-stack', dataset: {part: 'learning-paths-page'}});
  el.append(h('div', {class: 'lh-stack'}, hero, body));
  return mountLearningPaths(body, ctx, {defaultSelected: true, routeView: 'paths'});
}
