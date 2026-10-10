/** Artifact widgets (PLAN B4; a3 §2; A4 §3.2 G1). Five kinds, one module each, every
 * one exporting {kind, label, valid(a), mount(el, a, kit) -> dispose?}.
 * kit = {render, record}: render(el, text) draws text through the one renderer;
 * record({result, stage, support, output}) stores an assessment the protocol accepts.
 * G1: a result is pass, fail or not-scored, never correct/incorrect/unassessed, and
 * every attempt names one of the protocol's seven stages. */
import {h} from '../dom.mjs';
import {paths, friendlyError, isSafeId} from '../api.mjs';
import * as fraction from './fraction.mjs';
import * as workedSteps from './worked-steps.mjs';
import * as conceptMap from './concept-map.mjs';
import * as retrieval from './retrieval.mjs';
import * as visualStory from './visual-story.mjs';

/** learning-protocol/scripts/tutor_handoff.py RESULTS and STAGES, verbatim. */
export const RESULTS = Object.freeze(['pass', 'partial', 'fail', 'not-scored']);
export const STAGES = Object.freeze(['recognition', 'recall', 'explanation', 'guided-execution',
  'independent-execution', 'transfer', 'delayed-retention']);
export const MAX_TEXT = 10000;
export const MAX_PARTS = 30;
export const WIDGETS = Object.freeze(Object.fromEntries([fraction, workedSteps, conceptMap, retrieval, visualStory].map(m => [m.kind, m])));

export function shortText(value, max = MAX_TEXT) { return typeof value === 'string' && value.trim().length > 0 && value.length <= max; }

/** The widget for an artifact, or null with the reason a learner can read. */
export function widgetFor(artifact) {
  if (!artifact || typeof artifact !== 'object') return {widget: null, reason: 'This exercise is empty.'};
  const widget = WIDGETS[artifact.kind];
  if (!widget) return {widget: null, reason: 'This kind of exercise cannot be shown here yet.'};
  const problem = widget.valid(artifact);
  return problem ? {widget: null, reason: problem} : {widget, reason: ''};
}

/** The POST /courses/<id>/attempts body. Throws on anything the protocol would refuse. */
export function attemptBody({sessionId, topicId, result, stage, support = [], output}) {
  if (!RESULTS.includes(result)) throw new TypeError(`result must be one of ${RESULTS.join(', ')}`);
  if (!STAGES.includes(stage)) throw new TypeError(`stage must be one of ${STAGES.join(', ')}`);
  if (!isSafeId(sessionId) || !isSafeId(topicId)) throw new TypeError('session and topic ids are required');
  const list = (Array.isArray(support) ? support : []).filter(x => typeof x === 'string' && x).slice(0, 30).map(x => x.slice(0, 500));
  const text = String(output ?? '').trim().slice(0, 4000) || 'Answered in Learning Hub';
  return {session_id: sessionId, topic_id: topicId, learner_output: text, result, support_used: list, stage};
}

/** An open session for practice on this topic (the app's resume route opens one). */
export async function ensureSession(api, courseId, topicId) {
  const r = await api.post(paths.resume(courseId), {mode: 'practice', topic_id: topicId});
  if (!r || !isSafeId(r.session_id)) throw new Error('No practice session could be opened.');
  return r.session_id;
}

/** record() for one artifact: attempt, then the learner's own confirmation. */
export function createRecorder(api, courseId, artifact, {sessionId = null} = {}) {
  let session = sessionId;
  return async function record({result, stage, support = [], output = ''}) {
    const topicId = isSafeId(artifact?.topic_id) ? artifact.topic_id : null;
    if (!topicId) return {state: 'not-linked', message: 'This exercise is not linked to a topic, so it is not added to your progress.'};
    try {
      if (!session) session = await ensureSession(api, courseId, topicId);
      const body = attemptBody({sessionId: session, topicId, result, stage, support, output});
      const out = await api.post(paths.attempts(courseId), body);
      const attemptId = out?.attempt?.id;
      if (isSafeId(attemptId)) await api.post(paths.confirmAttempt(courseId, attemptId), {});
      return {state: 'recorded', message: result === 'not-scored' ? 'Saved to your progress.' : 'Saved to your progress and weak spots.', body};
    } catch (err) {
      return {state: 'failed', message: `This try was not saved. ${friendlyError(err)}`};
    }
  };
}

/** Mount one artifact: title, the widget, and a status line for what was recorded. */
export function renderArtifact(el, artifact, {api, courseId, render, sessionId = null}) {
  const {widget, reason} = widgetFor(artifact);
  const status = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'record-status'}});
  if (!widget) { el.replaceChildren(h('p', {class: 'lh-small', text: reason})); return () => {}; }
  const recorder = createRecorder(api, courseId, artifact, {sessionId});
  const kit = {
    render: (target, text) => render.into(target, text),
    record: async attempt => {
      status.textContent = 'Saving…';
      const r = await recorder(attempt);
      status.textContent = r.message;
      status.dataset.state = r.state;
      return r;
    },
  };
  const body = h('div', {class: 'lh-widget', dataset: {kind: artifact.kind}});
  el.replaceChildren(body, status);
  const dispose = widget.mount(body, artifact, kit);
  return typeof dispose === 'function' ? dispose : () => {};
}

/** A collapsible card for the transcript; the widget mounts on first open. */
export function artifactCard(artifact, deps) {
  const {widget} = widgetFor(artifact);
  const label = widget ? widget.label : 'Exercise';
  const title = shortText(artifact?.title, 200) ? artifact.title : label;
  const inner = h('div', {class: 'lh-artifact-body'});
  const card = h('details', {class: 'lh-artifact', dataset: {artifact: artifact?.id || '', kind: artifact?.kind || ''}},
    h('summary', null,
      h('div', null, h('div', {class: 'lh-artifact-title', text: title}), h('div', {class: 'lh-small', text: `${label} · made during this answer`})),
      h('span', {class: 'lh-btn primary', attrs: {'aria-hidden': 'true'}, text: 'Open'})),
    inner);
  let dispose = null;
  card.addEventListener('toggle', () => { if (card.open && !dispose) dispose = renderArtifact(inner, artifact, deps); });
  card.dispose = () => { if (dispose) dispose(); };
  return card;
}
