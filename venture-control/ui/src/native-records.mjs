/** Data boundaries used by the single dashboard. No fixtures or implicit live state. */
export function readback(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid native response');
  const allowed = new Set(['live','empty','unavailable','unconfigured']);
  if (!allowed.has(value.status)) throw new Error('Missing native readback status');
  if (value.status === 'live' || value.status === 'empty') {
    if (!Array.isArray(value.items)) throw new Error('Native response is missing items');
    if ((value.status === 'empty') !== (value.items.length === 0)) throw new Error('Contradictory native result');
    if (typeof value.origin !== 'string' || !value.origin || typeof value.observed_at !== 'string' || !Number.isFinite(Date.parse(value.observed_at))) throw new Error('Missing native provenance');
  } else if (value.items !== null) throw new Error('Unavailable data must not be represented as an empty success');
  return value;
}
export function artifactHref(slug) {
  if (typeof slug !== 'string' || !/^[a-z0-9][a-z0-9-]{0,199}$/.test(slug)) throw new Error('Invalid artifact identity');
  return '/artifacts/' + encodeURIComponent(slug);
}
export function recordPath(path, fields={}) {
  const permitted = new Set(['artifacts','tasks','sources','knowledge']);
  if (!permitted.has(path)) throw new Error('Unknown native record view');
  const q = new URLSearchParams();
  for (const [k,v] of Object.entries(fields)) if (v !== null && v !== undefined && v !== '') {
    if (typeof v !== 'string' || v.length > 512 || /[\x00-\x1f]/.test(v)) throw new Error('Invalid scope value');
    q.set(k,v);
  }
  return '/api/apps/venture-control/records/' + path + (q.size ? '?' + q.toString() : '');
}
export function parseBody(status, text) {
  // Owner-auth refusals (401/403) are plain text, not JSON: report them as such.
  if (typeof text !== 'string' || !text.trim()) throw new Error(`HTTP ${status}: empty response`);
  try { return JSON.parse(text) } catch { throw new Error(`HTTP ${status}: ${text.trim().slice(0, 200)}`) }
}
export function failure(ok, status, value, expected) {
  // null when the response is the success the caller expected, else the reason to show.
  if (ok && value && typeof value === 'object' && value.status === expected) return null;
  return value && typeof value === 'object' && typeof value.error === 'string' && value.error ? value.error : `HTTP ${status}`;
}
export function newGenerationGuard() {
  let generation=0, disposed=false;
  return {
    begin(){if(disposed) throw new Error('Disposed request owner'); return ++generation},
    accepts(token){return !disposed && token===generation},
    invalidate(){generation++},
    dispose(){disposed=true;generation++},
  };
}
