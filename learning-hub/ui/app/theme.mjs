/** Appearance (style-ref §2): data-appearance = stored choice auto|light|dark,
 * data-theme = resolved light|dark. Auto follows the KiroCrew host theme when the
 * adapter reports one (data-host-theme), otherwise the operating system. */
export const STORAGE_KEY = 'learning-hub:ui:v1';
export const APPEARANCES = Object.freeze(['auto', 'light', 'dark']);
export const ON_ACCENT = Object.freeze(['#ffffff', '#16271b']);

export function readPref(storage) {
  try {
    const saved = JSON.parse(storage?.getItem(STORAGE_KEY) || 'null');
    if (saved && APPEARANCES.includes(saved.appearance)) return saved.appearance;
  } catch { /* unreadable or denied storage: stay on auto */ }
  return 'auto';
}

export function writePref(storage, pref) {
  try {
    const saved = JSON.parse(storage?.getItem(STORAGE_KEY) || 'null');
    storage?.setItem(STORAGE_KEY, JSON.stringify({...(saved && typeof saved === 'object' ? saved : {}), appearance: pref}));
    return true;
  } catch { return false; }
}

/** Host modes may be theme names such as "kiro-dark"; anything naming dark is dark. */
export function normalizeHostTheme(mode) {
  if (typeof mode !== 'string' || !mode) return '';
  return /dark/i.test(mode) ? 'dark' : 'light';
}

export function resolveTheme(pref, hostTheme, osDark) {
  if (pref === 'light' || pref === 'dark') return pref;
  return normalizeHostTheme(hostTheme) || (osDark ? 'dark' : 'light');
}

/** #rgb, #rrggbb, #rrggbbaa, rgb()/rgba() -> [r, g, b] in 0..255, else null. */
export function parseColor(value) {
  const s = String(value || '').trim().toLowerCase();
  let m = s.match(/^#([0-9a-f]{3,8})$/);
  if (m) {
    let hex = m[1];
    if (hex.length === 3 || hex.length === 4) hex = hex.slice(0, 3).split('').map(c => c + c).join('');
    if (hex.length !== 6 && hex.length !== 8) return null;
    return [0, 2, 4].map(i => parseInt(hex.slice(i, i + 2), 16));
  }
  m = s.match(/^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/);
  if (m) return [m[1], m[2], m[3]].map(n => Math.max(0, Math.min(255, Math.round(Number(n)))));
  return null;
}

export function luminance(rgb) {
  const [r, g, b] = rgb.map(v => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a, b) {
  const la = luminance(a), lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

/** The label colour with the higher contrast on an accent (a host may set any accent). */
export function pickOnAccent(accent, candidates = ON_ACCENT) {
  const rgb = parseColor(accent);
  if (!rgb) return null;
  let best = null, score = -1;
  for (const c of candidates) { const k = contrast(rgb, parseColor(c)); if (k > score) { best = c; score = k; } }
  return best;
}

export function createTheme(root, {win = window, storage = null, onChange = null} = {}) {
  const mq = typeof win.matchMedia === 'function' ? win.matchMedia('(prefers-color-scheme: dark)') : null;
  let pref = readPref(storage);
  function apply() {
    root.dataset.appearance = pref;
    root.dataset.theme = resolveTheme(pref, root.dataset.hostTheme, mq ? mq.matches : false);
    root.style.removeProperty('--lh-on-accent');
    if (pref === 'auto' && root.dataset.hostTheme) {
      // Auto inherits the host accent, so re-pick the label colour against it.
      const label = pickOnAccent(win.getComputedStyle(root).getPropertyValue('--lh-accent'));
      if (label) root.style.setProperty('--lh-on-accent', label);
    }
    if (onChange) onChange({pref, theme: root.dataset.theme});
  }
  const onMq = () => apply();
  if (mq && mq.addEventListener) mq.addEventListener('change', onMq);
  const observer = typeof win.MutationObserver === 'function' ? new win.MutationObserver(apply) : null;
  if (observer) observer.observe(root, {attributes: true, attributeFilter: ['data-host-theme']});
  apply();
  return {
    pref: () => pref,
    theme: () => root.dataset.theme,
    set(next) { if (!APPEARANCES.includes(next)) return; pref = next; writePref(storage, pref); apply(); },
    dispose() { if (mq && mq.removeEventListener) mq.removeEventListener('change', onMq); if (observer) observer.disconnect(); },
  };
}
