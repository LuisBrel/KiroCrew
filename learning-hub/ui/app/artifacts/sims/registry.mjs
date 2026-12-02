/** Registry & hydrator for offline parameterized `lh-sim` widgets. */
import {h, replace} from '../../dom.mjs';
import {enhanceCode} from '../../render-client.mjs';
import * as sequenceTolerance from './sequence-tolerance.mjs';
import * as distanceLine from './absolute-distance-line.mjs';
import * as bayes from './bayes-explorer.mjs';
import * as conv2d from './conv2d-stepper.mjs';
import * as series from './series-ratio-plot.mjs';
import * as sqlJoin from './sql-join-explorer.mjs';
import * as funcShift from './function-shift-explorer.mjs';
import * as scopeFrame from './scope-frame-stepper.mjs';
import * as germanSyntax from './german-syntax-builder.mjs';
import * as spanishContrast from './spanish-contrast-lab.mjs';
import * as searchMdp from './search-mdp-stepper.mjs';
import * as cloudSla from './cloud-sla-architecture-sim.mjs';
import * as argMapper from './argument-evidence-mapper.mjs';
import * as commStudio from './comm-framework-studio.mjs';
import * as mroStepper from './mro-dispatch-stepper.mjs';
import * as distExplorer from './distribution-ci-explorer.mjs';

export const SIMS = Object.freeze({
  'sequence-tolerance': sequenceTolerance,
  'absolute-distance-line': distanceLine,
  'bayes-explorer': bayes,
  'conv2d-stepper': conv2d,
  'series-ratio-plot': series,
  'sql-join-explorer': sqlJoin,
  'function-shift-explorer': funcShift,
  'scope-frame-stepper': scopeFrame,
  'german-syntax-builder': germanSyntax,
  'spanish-contrast-lab': spanishContrast,
  'search-mdp-stepper': searchMdp,
  'cloud-sla-architecture-sim': cloudSla,
  'argument-evidence-mapper': argMapper,
  'comm-framework-studio': commStudio,
  'mro-dispatch-stepper': mroStepper,
  'distribution-ci-explorer': distExplorer,
});

const PREDICT_PROMPTS = Object.freeze({
  'sequence-tolerance': 'How will N change if you narrow the band?',
  'absolute-distance-line': 'Will the boundary itself satisfy this inequality?',
  'bayes-explorer': 'Predict whether P(H|E) rises or falls before adjusting prior or false-positive rate.',
  'conv2d-stepper': 'Predict the output dimensions and highlighted pixel value before stepping the kernel.',
  'series-ratio-plot': 'Predict whether the partial sums converge or diverge before changing r.',
  'sql-join-explorer': 'Predict the output row count and NULL rows before switching the join type.',
  'function-shift-explorer': 'Keep a fixed. What will happen to B and the difference in y-values when you change h?',
  'scope-frame-stepper': 'Predict which frame owns the binding or mutation before stepping.',
  'german-syntax-builder': 'Predict the finite verb position (V2 vs. verb-final) before toggling the clause.',
  'spanish-contrast-lab': 'Predict which Spanish form fits the invariant rule before revealing the contrast.',
  'search-mdp-stepper': 'Predict which node expands next (or how gamma shifts V) before stepping.',
  'cloud-sla-architecture-sim': 'Predict how adding a replica to a tier will affect end-to-end availability.',
  'argument-evidence-mapper': 'Predict which warrant or rebuttal weakens the claim before revealing links.',
  'comm-framework-studio': 'Predict how the selected framework will help you interpret or structure the example.',
  'mro-dispatch-stepper': 'Predict the C3 linearization order before stepping super().',
  'distribution-ci-explorer': 'Predict whether the interval widens or narrows before changing n or variance.',
});

function normalizeSpec(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const {sim_id, id, sim, widget, kind, type, version = 1, params, state, config, title, caption, description,
    worksheet_seed, predict_prompt, predict, prompt, ...flat} = raw;
  const simId = sim_id ?? [id, sim, widget, kind, type].find(alias => Object.hasOwn(SIMS, alias));
  if (version !== 1 || typeof simId !== 'string' || !Object.hasOwn(SIMS, simId)) return null;

  const container = params ?? state ?? config;
  if (container !== undefined && (typeof container !== 'object' || Array.isArray(container))) return null;
  const values = container ? {...container} : Object.fromEntries(Object.entries(flat).filter(([, value]) =>
    value === null || ['string', 'number', 'boolean'].includes(typeof value)));
  if (simId === 'absolute-distance-line') {
    if (!Number.isFinite(values.center) || Math.abs(values.center) > 1000 || !Number.isFinite(values.radius)
        || values.radius < 0 || values.radius > 1000 || !['lt', 'le', 'gt', 'ge'].includes(values.relation)) return null;
  } else if (simId === 'sequence-tolerance') {
    values.preset ??= 'reciprocal';
    if (values.practice !== undefined) {
      if (!sequenceTolerance.validSequencePractice(values)) return null;
    } else {
      values.epsilon ??= 0.1;
      if (!['reciprocal', 'alternating_reciprocal', 'alternating'].includes(values.preset)
        || !Number.isFinite(values.epsilon) || values.epsilon < 0.01 || values.epsilon > 1
        || Math.abs(values.epsilon * 100 - Math.round(values.epsilon * 100)) > 1e-8) return null;
    }
  } else if (simId === 'series-ratio-plot') {
    values.n_terms = values.n_terms ?? values.n ?? 16;
    if (!Number.isInteger(values.n_terms) || values.n_terms < 1 || values.n_terms > 40) return null;
  } else if (simId === 'function-shift-explorer') {
    const params = funcShift.sampleParams(values);
    if (!params) return null;
    Object.assign(values, params);
  } else if (simId === 'sql-join-explorer') {
    values.join_type = String(values.join_type ?? values.join ?? 'INNER').trim().toUpperCase();
    if (!['INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS'].includes(values.join_type)) return null;
  } else if (simId === 'conv2d-stepper') {
    if (![1, 2].includes(values.stride ?? 1) || ![0, 1].includes(values.padding ?? 0)) return null;
  } else if (simId === 'search-mdp-stepper' && values.mode === 'mdp') {
    if (![2, 3, 4].includes(values.rows ?? 3) || ![2, 3, 4].includes(values.cols ?? 4)) return null;
  }

  return {
    sim_id: simId, params: values, worksheet_seed,
    title: typeof title === 'string' && title.trim() ? title : simId.replace(/(^|-)(\w)/g, (_, dash, ch) => `${dash ? ' ' : ''}${ch.toUpperCase()}`),
    caption: caption ?? description,
    predict_prompt: [predict_prompt, predict, prompt].find(value => typeof value === 'string' && value.trim()),
  };
}

function showSimFallback(host) {
  const raw = host.dataset.simSpec;
  delete host.dataset.simSpec;
  host.dataset.hydrated = 'error';
  host.dataset.lhFallback = 'true';
  host.dataset.part = 'sim-error';
  host.classList.replace('lh-sim-host', 'lh-sim-error');
  replace(host,
    h('p', {class: 'lh-truncated', attrs: {role: 'note'}, text: 'Interactive simulator block could not be shown.'}),
    h('details', null, h('summary', {text: 'Details'}),
      h('pre', {class: 'md-code', dataset: {lang: 'lh-sim'}}, h('code', {text: raw}))),
  );
}

function attachPredictBar(host, spec) {
  if (spec.sim_id === 'spanish-contrast-lab' && spec.params.scene) return;
  if (!host?.ownerDocument || host.querySelector('[data-part="sim-predict"]')) return;
  const doc = host.ownerDocument;
  const promptText = String(spec?.predict_prompt || PREDICT_PROMPTS[spec?.sim_id] || 'Predict the next state before stepping.');
  const wrap = doc.createElement('div');
  wrap.className = 'lh-sim-predict';
  wrap.dataset.part = 'sim-predict';

  const label = doc.createElement('div');
  label.className = 'lh-sim-predict-prompt';
  label.textContent = promptText;

  const row = doc.createElement('div');
  row.className = 'lh-sim-predict-row';

  const input = doc.createElement('input');
  input.type = 'text';
  input.className = 'lh-input lh-sim-predict-input';
  input.placeholder = 'Your prediction';
  input.setAttribute('aria-label', `Prediction before stepping: ${promptText}`);

  const btn = doc.createElement('button');
  btn.type = 'button';
  btn.className = 'lh-btn lh-btn-sm';
  btn.textContent = 'Lock prediction';
  btn.addEventListener('click', () => {
    const locked = wrap.dataset.locked === 'true';
    if (!locked && !input.value.trim()) {
      input.focus();
      return;
    }
    wrap.dataset.locked = locked ? 'false' : 'true';
    input.readOnly = !locked;
    btn.textContent = locked ? 'Lock prediction' : 'Edit prediction';
  });

  row.append(input, btn);
  wrap.append(label, row);
  // Introduce the model before asking the learner to predict its behavior.
  host.insertBefore(wrap, host.firstElementChild?.nextElementSibling || null);
}

export function hydrateSimulators(root, deps = {}) {
  for (const host of Array.from(root.querySelectorAll('.lh-sim-host[data-sim-spec]'))) {
    if (host.dataset.hydrated === 'true') continue;
    try {
      const spec = normalizeSpec(JSON.parse(host.dataset.simSpec));
      if (!spec) { showSimFallback(host); continue; }
      SIMS[spec.sim_id].mount(host, spec, deps);
      if (spec.sim_id !== 'sequence-tolerance' || !spec.params.practice) attachPredictBar(host, spec);
      host.dataset.hydrated = 'true';
      host.dataset.simMounted = 'true';
    } catch {
      showSimFallback(host);
    }
  }
}

function removePlaceholder(root, simId) {
  for (const paragraph of root.querySelectorAll('p')) {
    if (paragraph.closest('blockquote,pre,details') || [...paragraph.children].some(el => el.tagName !== 'BR')) continue;
    const text = paragraph.textContent.trim();
    if (!text.startsWith('<lh-sim')) continue;
    const marker = /^<lh-sim\s+name=(["'])([a-z-]+)\1\s*>\s*<\/lh-sim>$/.exec(text);
    if (marker?.[2] === simId) { paragraph.remove(); continue; }
    const body = /^<lh-sim>\s*(\{[\s\S]*\})\s*<\/lh-sim>$/.exec(text);
    if (!body) continue;
    try {
      const parsed = JSON.parse(body[1]);
      if ((parsed.sim_id || parsed.simulator || parsed.id) === simId) paragraph.remove();
    } catch { /* Preserve unrelated text. */ }
  }
}

export function appendFormattedExplorer(root, result) {
  if (!result || !Object.hasOwn(SIMS, result.sim_id)) return;
  const hosts = [...root.querySelectorAll('.lh-sim-host[data-sim-spec]')];
  if (hosts.length >= 2 || hosts.some(host => {
    try { return JSON.parse(host.dataset.simSpec).sim_id === result.sim_id; } catch { return false; }
  })) return;
  if (result.status === 'unavailable') {
    removePlaceholder(root, result.sim_id);
    root.append(h('p', {class: 'lh-small', text: 'Interactive example unavailable for this reply.'}));
    return;
  }
  const spec = result.status === 'ready' && normalizeSpec(result.spec);
  if (!spec || spec.sim_id !== result.sim_id) return;
  removePlaceholder(root, result.sim_id);
  root.append(h('section', {class: 'lh-sim lh-sim-host',
    dataset: {part: 'sim-host', simSpec: JSON.stringify(spec)}}));
}

const SIMULATOR_ID_ATTRIBUTE = /^(?:name|type|sim_id|simulator|sim|id|kind|widget)$/i;

function typedConv2dPlaceholder(node) {
  if ([...node.children].some(child => child.tagName !== 'BR')) return false;
  const marker = /^<lh-sim\s+((?:[a-z][\w-]*\s*=\s*(?:"[^"<>]*"|'[^'<>]*')\s*)+)>\s*<\/lh-sim>$/i.exec(node.textContent.trim());
  if (!marker) return false;
  const aliases = [...marker[1].matchAll(/([a-z][\w-]*)\s*=\s*(["'])([\s\S]*?)\2/gi)]
    .filter(match => SIMULATOR_ID_ATTRIBUTE.test(match[1]));
  return aliases.length === 1 && aliases[0][3] === 'conv2d-stepper';
}

function literalSimulatorSource(node, rawReply) {
  if (!/^<(?:lh-sim|simulator)(?=[\s>])/.test(node.textContent.trimStart())) return null;
  const parts = [];
  for (const child of node.childNodes) {
    if (child.nodeType === 3) parts.push(child.textContent);
    else if (child.localName === 'br') parts.push('\n');
    else if (child.localName === 'math') {
      // The renderer retains the original mathematical text in its annotation.
      const annotation = child.querySelector('annotation[encoding="application/x-tex"]');
      if (!annotation) return null;
      parts.push(annotation.textContent);
    } else return null;
  }
  const source = parts.join('').trim();
  const outer = /^<(lh-sim|simulator)(?:\s[^<>]*)?>\s*(\S[\s\S]*)<\/\1>$/.exec(source);
  if (!outer || /<\?|<!/.test(source)) return null;
  const [whole, tag, body] = outer;
  if (tag === 'simulator' && !/^\{[\s\S]*\}$/.test(body.trim())) return null;
  const tags = new RegExp(`<\\/?${tag}(?=[\\s>])`, 'g');
  if (whole.match(tags)?.length !== 2) return null;
  // Markdown may remove indentation in a paragraph. Use the matched wire block for Copy.
  const paragraph = new RegExp(String.raw`(?:^|\r?\n[ \t]*\r?\n)[ \t]*(<${tag}(?:\s[^<>]*)?>[\s\S]*?<\/${tag}>)(?=[ \t]*(?:\r?\n[ \t]*\r?\n|\s*$))`, 'g');
  const indentation = text => text.replace(/[ \t]*\r?\n[ \t]*/g, '\n');
  const matches = new Set([...rawReply.matchAll(paragraph)].map(match => match[1])
    .filter(candidate => indentation(candidate) === indentation(source)));
  return matches.size === 1 ? matches.values().next().value : null;
}

function nestedConv2dSource(node, rawReply) {
  const source = literalSimulatorSource(node, rawReply);
  if (!source) return null;
  const win = node.ownerDocument.defaultView;
  const parsed = new win.DOMParser().parseFromString(source, 'text/xml');
  const root = parsed.documentElement;
  if (root.localName !== 'lh-sim' || parsed.querySelector('parsererror') || !root.children.length) return null;
  const identifiers = [root, ...root.querySelectorAll('simulator')].flatMap(el =>
    [...el.attributes].filter(attr => SIMULATOR_ID_ATTRIBUTE.test(attr.name)).map(attr => attr.value));
  return identifiers.length && identifiers.every(id => id === 'conv2d-stepper') ? source : null;
}

function isGeneratedHtmlSource(source) {
  if (/^(?:<!doctype\s+html\s*>\s*)?<html(?:\s[^>]*)?>[\s\S]*<body(?:\s[^>]*)?>[\s\S]*<\/body>\s*<\/html>$/i.test(source)) return true;
  // A substantial HTML fragment with both a script and controls can also implement its own stepper.
  return source.length >= 600 && source.split('\n').length >= 8
    && /<script\b[^>]*>[\s\S]*<\/script>/i.test(source)
    && /<(?:button|input|select|canvas|svg)\b/i.test(source);
}

function discloseWorkedSource(block, title) {
  const disclosure = h('details', {dataset: {part: 'worked-visual-source'}}, h('summary', {text: title}));
  block.replaceWith(disclosure);
  disclosure.append(block);
  return disclosure;
}

function discloseSimulatorText(node, source) {
  const pre = h('pre', {class: 'md-code', dataset: {lang: 'xml'}}, h('code', {text: source}));
  node.replaceWith(pre);
  enhanceCode(discloseWorkedSource(pre, 'Generated simulator source'), {win: pre.ownerDocument.defaultView});
}

const SOURCE_EXAMPLE = /\b(?:source code|literal (?:markup|tags?|xml|html)|(?:markup|xml|html|code) (?:example|snippet)|(?:copy|paste|inspect|edit)\b[^.!?\n]{0,42}\b(?:source|markup|code|xml|html))\b/i;

/** Keep an escaped unsuccessful model block as source alongside its actual teaching. */
export function discloseUnavailableSimulatorSources(root, rawReply) {
  for (const paragraph of root.querySelectorAll(':scope > p')) {
    if (SOURCE_EXAMPLE.test(paragraph.previousElementSibling?.textContent || '')) continue;
    const source = literalSimulatorSource(paragraph, rawReply);
    if (!source) continue;
    paragraph.before(h('p', {class: 'lh-small', dataset: {part: 'sim-source-unavailable'},
      attrs: {role: 'note'}, text: 'This simulator block could not be displayed.'}));
    discloseSimulatorText(paragraph, source);
  }
}

function presentConv2d(root, visual, rawReply) {
  let placed = false;
  for (const node of root.querySelectorAll('p, pre.md-code[data-lang="html"]')) {
    if (node.closest('blockquote,details')) continue;
    if (node.tagName === 'P') {
      const source = node.parentElement === root ? nestedConv2dSource(node, rawReply) : null;
      if (source) {
        if (!placed) node.before(visual);
        placed = true;
        discloseSimulatorText(node, source);
        continue;
      }
      if (!typedConv2dPlaceholder(node)) continue;
      if (!placed) node.before(visual);
      placed = true;
      node.hidden = true;
      continue;
    }
    const source = node.querySelector('code')?.textContent.trim() || '';
    if (!isGeneratedHtmlSource(source)) continue;
    const block = node.closest('.lh-code') || node;
    if (!placed) block.before(visual);
    placed = true;
    discloseWorkedSource(block, 'Generated HTML source');
  }
}

/** Reuse a matching card or add the app's exact learner-selected inputs. */
export function appendWorkedVisual(root, raw, rawReply = '') {
  const target = normalizeSpec(raw);
  const visualTypes = {
    'absolute-distance-line': {title: 'Distance on the number line', params: ['center', 'radius', 'relation']},
    'sequence-tolerance': {title: 'Sequence tolerance chart', params: ['epsilon', 'preset', 'practice']},
    'function-shift-explorer': {title: 'Compare samples on a fixed curve', params: ['preset', 'a', 'h'], preferLearnerValues: true},
    'spanish-contrast-lab': {title: 'Práctica de tiempos pasados', params: ['focus', 'scene'], preferLearnerValues: true},
    'cloud-sla-architecture-sim': {title: 'Availability of the required tiers', params: ['preset', 'topology', 'tiers'], preferLearnerValues: true},
    'conv2d-stepper': {title: 'Cross-correlation without flipping', params: ['input', 'kernel', 'stride', 'padding'], preferLearnerValues: true},
  };
  if (!target || !Object.hasOwn(visualTypes, target.sim_id)) return;
  if (target.sim_id === 'spanish-contrast-lab' && (target.params.focus !== 'past_aspect'
      || typeof target.params.scene !== 'string' || !target.params.scene.trim() || target.params.scene.length > 280)) return;
  const {title, params, preferLearnerValues} = visualTypes[target.sim_id];
  const sequencePractice = target.sim_id === 'sequence-tolerance' && !!target.params.practice;
  removePlaceholder(root, target.sim_id);
  for (const host of root.querySelectorAll('.lh-sim-host[data-sim-spec]')) {
    try {
      const rawExisting = JSON.parse(host.dataset.simSpec);
      const existing = normalizeSpec(rawExisting);
      if ((preferLearnerValues || sequencePractice) && (rawExisting.sim_id === target.sim_id || existing?.sim_id === target.sim_id)) {
        // Use the values taken directly from the learner's request.
        host.remove();
        continue;
      }
      if (existing?.sim_id === target.sim_id && params.every(key => existing.params[key] === target.params[key])) return;
    } catch { /* The existing renderer handles invalid blocks. */ }
  }
  const spec = {sim_id: target.sim_id, title, params: Object.fromEntries(params.map(key => [key, target.params[key]]))};
  const visual = h('aside', {dataset: {part: 'worked-visual'}, attrs: {'aria-label': 'Learning Hub visual'}},
    h('p', {class: 'lh-small', text: 'Interactive visual from Learning Hub'}),
    h('section', {class: 'lh-sim lh-sim-host', dataset: {part: 'sim-host', simSpec: JSON.stringify(spec)}}));
  if (sequencePractice) root.prepend(visual);
  else root.append(visual);
  if (target.sim_id === 'conv2d-stepper') presentConv2d(root, visual, rawReply);
}
