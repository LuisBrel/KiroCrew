/** Registry & hydrator for offline parameterized `lh-sim` widgets. */
import * as bayes from './bayes-explorer.mjs';
import * as conv2d from './conv2d-stepper.mjs';
import * as series from './series-ratio-plot.mjs';
import * as sqlJoin from './sql-join-explorer.mjs';
import * as funcShift from './function-shift-explorer.mjs';
import * as scopeFrame from './scope-frame-stepper.mjs';
import * as germanSyntax from './german-syntax-builder.mjs';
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
  'search-mdp-stepper': searchMdp,
  'cloud-sla-architecture-sim': cloudSla,
  'argument-evidence-mapper': argMapper,
  'comm-framework-studio': commStudio,
  'mro-dispatch-stepper': mroStepper,
  'distribution-ci-explorer': distExplorer,
});

export function hydrateSimulators(root, deps = {}) {
  for (const host of Array.from(root.querySelectorAll('.lh-sim-host[data-sim-spec]'))) {
    if (host.dataset.hydrated === 'true') continue;
    let spec = null;
    try { spec = JSON.parse(host.dataset.simSpec); } catch { spec = null; }
    const engine = spec && SIMS[spec.sim_id];
    if (!engine) continue;
    try {
      engine.mount(host, spec, deps);
      host.dataset.hydrated = 'true';
    } catch {
      host.dataset.hydrated = 'error';
    }
  }
}
