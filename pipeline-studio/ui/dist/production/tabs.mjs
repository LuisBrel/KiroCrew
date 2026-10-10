/** Pipeline Studio 2.0 - the production tab lists' one keyboard and ARIA pattern (R31 U).
 *
 * No DOM types, no imports: node loads this module directly (tests/test_ui_tabs.py).
 * A tab (role=tab) shows its state with aria-selected only, never aria-pressed; navigation
 * elsewhere in the app uses aria-current. Only the selected tab is in the Tab order
 * (tabIndex 0, the others -1), and the arrow keys rove: Left and Right move to the previous or
 * next tab and wrap, Home and End jump to the first or last, and the tab that receives focus is
 * selected (automatic activation). The lists are horizontal, so Up and Down do nothing.
 */
const STEP = Object.freeze({ArrowRight: 1, ArrowLeft: -1});

/** The tab id a key moves to from `current`, or null when the key is not a roving key. */
export function nextTab(ids, current, key) {
  if (!ids.length) return null;
  if (key === 'Home') return ids[0];
  if (key === 'End') return ids[ids.length - 1];
  const step = STEP[key];
  if (!step) return null;
  const at = Math.max(0, ids.indexOf(current));
  return ids[(at + step + ids.length) % ids.length];
}

/** The props every tab button carries: its role, its state and its place in the Tab order. */
export function tabProps(id, current) {
  return {role: 'tab', 'aria-selected': id === current, tabIndex: id === current ? 0 : -1, 'data-tab': id};
}

/** The tablist's onKeyDown: select the next tab and move focus to it. */
export function tabListKeyDown(ids, current, select) {
  return event => {
    const next = nextTab(ids, current, event.key);
    if (next === null) return;
    event.preventDefault();
    select(next);
    const target = event.currentTarget && typeof event.currentTarget.querySelector === 'function'
      ? event.currentTarget.querySelector(`[data-tab="${next}"]`) : null;
    if (target && typeof target.focus === 'function') target.focus();
  };
}
