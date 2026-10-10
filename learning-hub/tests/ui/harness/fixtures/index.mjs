/** Fixture registry for the UI harness. Each fixture module (shell.mjs here; later
 * items add reader.mjs, practice.mjs, ...) exports `name` and `routes`:
 * [{method, pattern: RegExp, handle(match, body, call) -> value | throws}].
 * Modules load by name, so a new fixture needs no edit to this file. */
const NAME = /^[a-z][a-z0-9-]{0,40}$/;

export async function loadFixtures(names = ['shell']) {
  const list = Array.isArray(names) && names.length ? names : ['shell'];
  const mods = [];
  for (const n of list) {
    if (!NAME.test(n)) throw new Error(`Bad fixture name: ${n}`);
    mods.push(await import(new URL(`./${n}.mjs`, import.meta.url).href));
  }
  return mods;
}

/** Later fixtures win, so a specific fixture can override a shell route. */
export function routeTable(mods) {
  return mods.slice().reverse().flatMap(m => (Array.isArray(m.routes) ? m.routes : []));
}

export function hiddenTokens(mods) {
  return Array.from(new Set(mods.flatMap(m => (Array.isArray(m.HIDDEN_TOKENS) ? m.HIDDEN_TOKENS : []))));
}
