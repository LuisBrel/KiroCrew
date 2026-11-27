/** Registry & hydrator for offline parameterized `lh-sim` widgets. */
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
  'bayes-explorer': 'Predict whether P(H|E) rises or falls before adjusting prior or false-positive rate.',
  'conv2d-stepper': 'Predict the output dimensions and highlighted pixel value before stepping the kernel.',
  'series-ratio-plot': 'Predict whether the partial sums converge or diverge before changing r.',
  'sql-join-explorer': 'Predict the output row count and NULL rows before switching the join type.',
  'function-shift-explorer': 'Predict the direction of the vertex/asymptote shift before moving the sliders.',
  'scope-frame-stepper': 'Predict which frame owns the binding or mutation before stepping.',
  'german-syntax-builder': 'Predict the finite verb position (V2 vs. verb-final) before toggling the clause.',
  'spanish-contrast-lab': 'Predict which Spanish form fits the invariant rule before revealing the contrast.',
  'search-mdp-stepper': 'Predict which node expands next (or how gamma shifts V) before stepping.',
  'cloud-sla-architecture-sim': 'Predict whether serial or parallel redundancy raises availability before toggling.',
  'argument-evidence-mapper': 'Predict which warrant or rebuttal weakens the claim before revealing links.',
  'comm-framework-studio': 'Predict which of the 4 ears or ZOPA bounds is triggered before switching.',
  'mro-dispatch-stepper': 'Predict the C3 linearization order before stepping super().',
  'distribution-ci-explorer': 'Predict whether the interval widens or narrows before changing n or variance.',
});

function attachPredictBar(host, spec) {
  if (!host?.ownerDocument || host.querySelector('[data-part="sim-predict"]')) return;
  const doc = host.ownerDocument;
  const promptText = String(spec?.predict_prompt || PREDICT_PROMPTS[spec?.sim_id] || 'Predict the next state before stepping.');
  const wrap = doc.createElement('div');
  wrap.className = 'lh-sim-predict';
  wrap.dataset.part = 'sim-predict';

  const label = doc.createElement('div');
  label.className = 'lh-sim-predict-prompt';
  label.textContent = `Predict first: ${promptText}`;

  const row = doc.createElement('div');
  row.className = 'lh-sim-predict-row';

  const input = doc.createElement('input');
  input.type = 'text';
  input.className = 'lh-input lh-sim-predict-input';
  input.placeholder = 'Write a 1-line prediction before stepping…';
  input.setAttribute('aria-label', 'Prediction before stepping');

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
  host.prepend(wrap);
}

export function hydrateSimulators(root, deps = {}) {
  for (const host of Array.from(root.querySelectorAll('.lh-sim-host[data-sim-spec]'))) {
    if (host.dataset.hydrated === 'true') continue;
    let spec = null;
    try { spec = JSON.parse(host.dataset.simSpec); } catch { spec = null; }
    const engine = spec && SIMS[spec.sim_id];
    if (!engine) continue;
    try {
      engine.mount(host, spec, deps);
      attachPredictBar(host, spec);
      host.dataset.hydrated = 'true';
    } catch {
      host.dataset.hydrated = 'error';
    }
  }
}
