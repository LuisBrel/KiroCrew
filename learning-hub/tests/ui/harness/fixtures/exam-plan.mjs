/** R17 K13 G8 fixture: GET/POST /practice/plan/<course> answered by the REAL backend dispatch through
 * window.lhBackend(method, path, body), a Playwright-exposed Python function (the H4 bridge shape:
 * errors come back as {__status}). Without the bridge the route answers 404, like an older server. */
export const name = 'exam-plan';

function httpError(status, text) { const e = new Error(`HTTP ${status}: ${text}`); e.status = status; return e; }

async function bridge(method, path, body) {
  if (typeof window.lhBackend !== 'function') throw httpError(404, 'no plan route');
  const out = await window.lhBackend(method, path, body ?? null);
  if (out && out.__status) throw httpError(out.__status, out.error || 'error');
  return out;
}

const PLAN = /\/practice\/plan\/[A-Za-z0-9._~-]+$/;

/** window.__planHoldGetMs holds a GET reply AFTER the backend has read it, so a test can land a newer
 * POST first and check that the older reply is not shown over it. */
async function heldGet(path) {
  const out = await bridge('GET', path, null);
  const hold = Number(window.__planHoldGetMs || 0);
  if (hold > 0) await new Promise(resolve => setTimeout(resolve, hold));
  return out;
}

export const routes = [
  {method: 'GET', pattern: PLAN, handle: m => heldGet(m.input)},
  {method: 'POST', pattern: PLAN, handle: (m, body) => bridge('POST', m.input, body)},
];
