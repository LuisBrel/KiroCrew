/** Registry & hydrator for offline parameterized `lh-sim` widgets. */
import * as bayes from './bayes-explorer.mjs';
import * as conv2d from './conv2d-stepper.mjs';
import * as series from './series-ratio-plot.mjs';
import * as sqlJoin from './sql-join-explorer.mjs';
import * as funcShift from './function-shift-explorer.mjs';
import * as scopeFrame from './scope-frame-stepper.mjs';

export const SIMS = Object.freeze({
  'bayes-explorer': bayes,
  'conv2d-stepper': conv2d,
  'series-ratio-plot': series,
  'sql-join-explorer': sqlJoin,
  'function-shift-explorer': funcShift,
  'scope-frame-stepper': scopeFrame,
});

export function hydrateSimulators(root, deps = {}) {
  for (const host of Array.from(root.querySelectorAll('.lh-sim-host[data-sim-spec]'))) {
    if (host.dataset.hydrated === 'true') continue;
    let spec = null;
    try { spec = JSON.parse(host.dataset.simSpec); } catch { spec = null; }
    const engine = spec && SIMS[spec.sim_id];
    if (!engine) continue;
    host.dataset.hydrated = 'true';
    engine.mount(host, spec, deps);
  }
}
