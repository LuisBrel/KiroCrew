# Interaction — keyboard, focus, pointer, touch

This file owns the interaction model shared by every component: the key map, tab-stop structure,
focus management, pointer and touch behaviour, and the timing constants the whole skill quotes. It
loads in Mode E (component) and Modes F/G (critique, audit), and from any file in
`references/components/` that says "keyboard model: see interaction.md". Values here are
authoritative; `references/tokens.md` §9 owns the motion tokens these timings map onto.

## 1. Keyboard-first, and the 3-minute test

**The test.** Before calling any screen done: put the mouse away and complete the brief's primary task
using only Tab, Shift+Tab, arrows, Enter, Space and Escape. Name where focus is at every step. If you
cannot tell, or you reach a control you cannot activate, or focus lands somewhere invisible, that is a
**bug of the same severity as a crash** — not a polish item.

Three failures it catches every time, in order of frequency:

| Symptom | Root cause | Owner |
|---|---|---|
| Tab passes over the thing you need to click | `<div onClick>` — no `tabindex`, no `role` | `audit_ui.py` `SEM001` |
| Focus disappears for several Tabs | `outline:none`, or focus inside an off-screen region | `FOCUS001` |
| Tab enters a closed dropdown or hidden modal | overlay hidden with `opacity:0` rather than unmounted / `hidden` / `inert` | §4.6 |

**Do not solve this by adding `tabindex="0"` to everything** — the failure mode a weaker model reaches
for. More tab stops is worse: a 40-row table with 4 controls per row becomes 160 Tab presses. The fix
is §2's tab-stop structure: one stop per composite widget, arrows inside it.

## 2. The global key map

### 2.1 Universal meanings — never redefined

These are contracts with the user's motor memory and with their assistive technology. You do not get
to reassign them per app, per screen, or "just for this one widget".

| Key | Universal meaning | Never |
|---|---|---|
| `Tab` | next tab stop (widget, not element) | scroll, submit, indent — except in a code editor or rich-text field, where it is documented |
| `Shift+Tab` | previous tab stop | anything else |
| `Enter` | activate the default/primary action; submit a form from a single-line input | toggle a checkbox; insert a newline in a single-line field |
| `Space` | toggle the focused checkbox/switch/radio; press the focused button; page down on the document | activate a link (`Enter` only); submit a form |
| `Escape` | cancel and *revert*: close the topmost overlay, abandon the edit, restore the pre-edit value | commit; navigate back; close the app; do nothing |
| `↑` `↓` | move the active item in a vertical list, menu, listbox or grid column | scroll the page while a list has focus; change a text input's value |
| `←` `→` | move within a horizontal set (tabs, toolbar, grid row); expand/collapse a tree node; adjust a slider | move the text caret where a caret exists — the caret wins |
| `Home` / `End` | first / last item in the current widget (line start/end in a text field) | page top/bottom while a widget has focus |
| `PageUp` / `PageDown` | one visible page (~10 rows) within the focused scroller | ±1 item; navigate between views |
| `Ctrl/Cmd+Home` / `End` | first / last item in the whole data set, in a grid | — |
| printable characters | **type-ahead**: jump to the first item starting with the typed string; buffer resets after 500–1000ms (§9) | being swallowed silently; firing a shortcut while a text input can hold focus (§8) |

`Enter` activates a link; `Space` does not. Both activate a button. That asymmetry is native behaviour
— reproduce it, do not "improve" it. And `Escape` **reverts**: committing is `Enter` or a click on the
confirming control, so a dropdown that keeps the newly highlighted value after `Escape` has broken the
one key users press when they are lost.

### 2.2 Per-widget: tab stops and keys

**Column 3 is the decision most often gotten wrong.** "One stop" means the whole widget is a
single Tab position and arrows move inside it (§3); "each" means every child is its own Tab stop.

| Widget | Role / element | Tab stops | Keys inside |
|---|---|---|---|
| Button | `<button>` | each | `Enter`, `Space` activate |
| Link | `<a href>` | each | `Enter` only |
| Checkbox / switch | `<input type=checkbox>`, `role="switch"` | each (standalone) | `Space` toggles |
| Radio group | `role="radiogroup"` / `<input type=radio name>` | **one stop** (the checked radio, or the first if none checked) | `↑↓←→` move **and select**; `Space` selects |
| Select (native) | `<select>` | each | `↑↓` change value, `Enter`/`Escape` close, type-ahead |
| Combobox / autocomplete | `role="combobox"` + popup listbox | **one stop** (the input). The listbox is never in the tab order | `↓` opens and moves active option; `Enter` commits; `Escape` closes then clears; `aria-activedescendant` (§3.2) |
| Menu / menu button | `aria-haspopup="menu"` trigger + `role="menu"` | one stop on the trigger; items are **not** tab stops | `↓`/`Enter`/`Space` open; `↑↓` move items; `→` opens submenu; `←` closes it; type-ahead; `Escape` closes and returns focus to the trigger; `Tab` closes the menu **and** moves on |
| Tabs | `role="tablist"` / `tab` / `tabpanel` | **one stop** (the selected tab), then one stop for the panel | `←→` (or `↑↓` if vertical) move; automatic activation for cheap panels, `Enter`/`Space` for expensive ones; `Home`/`End` |
| Data grid | `role="grid"` + `gridcell` | **one stop** (the last-focused cell) | `↑↓←→` per cell; `Home`/`End` row ends; `Ctrl+Home`/`End` data ends; `PageUp/Down` ~10 rows; `Enter` activates the cell's primary action; `F2` or `Enter` enters edit mode, `Escape` exits it |
| Slider | `role="slider"` / `<input type=range>` | each | `←↓` decrement by step, `→↑` increment, `PageUp/Down` by 10×step, `Home`/`End` to min/max |
| Dialog / drawer | `role="dialog" aria-modal="true"` | focus moved in on open; `Tab` cycles **within** and never escapes | `Escape` closes (unless the §5.4 unsaved-work rule applies) |
| Toolbar | `role="toolbar"` | **one stop** | `←→` across items, `Home`/`End`; disabled items are skipped but stay announced |

**Why composites get one stop.** A tab stop corresponds to a *decision*, not to a DOM node. A toolbar
is one decision ("do I want a tool?"); which tool is second-level navigation. Native OS toolbars,
radio groups and tab bars all behave this way, so it is what a screen-reader user's expectations are
calibrated to. A 12-button toolbar with 12 tab stops pushes every downstream control 12 presses
further away, forever.

**Sortable table exception.** A `role="grid"` gets one stop, but a plain sortable `<table>` whose
headers are `<button>`s inside `<th>` keeps those buttons as ordinary tab stops — there is no grid
navigation model to enter. Do not add roving tabindex to a table that is not a grid.

## 3. Roving tabindex, and when to use `aria-activedescendant` instead

### 3.1 Roving tabindex — the pattern

Exactly one child carries `tabindex="0"`; every sibling carries `tabindex="-1"`. On arrow, move
the `0`, then call `.focus()` on the new holder. **DOM focus actually moves.**

```jsx
function Toolbar({ items }) {
  const [active, setActive] = useState(0);
  const refs = useRef([]);
  const move = (next) => {
    const i = (next + items.length) % items.length;   // wrap; see rule 2
    setActive(i); refs.current[i].focus();
  };
  const keys = { ArrowRight: () => active + 1, ArrowLeft: () => active - 1,
                 Home: () => 0, End: () => items.length - 1 };
  return (
    <div role="toolbar" aria-label="Formatting" onKeyDown={(e) => {
      if (keys[e.key]) { move(keys[e.key]()); e.preventDefault(); }
    }}>
      {items.map((it, i) => (
        <button key={it.id} ref={(el) => (refs.current[i] = el)}
                tabIndex={i === active ? 0 : -1}>{it.label}</button>
      ))}
    </div>
  );
}

// WRONG — every item a tab stop, plus a document-level arrow listener
{items.map((it) => <button key={it.id} tabIndex={0}>{it.label}</button>)}
```
*Diagnosis of WRONG: two independent bugs. Every item is a tab stop, so the toolbar costs N Tab
presses; and a document-level arrow listener fires while the user is arrowing inside a text input
elsewhere on the page, hijacking the caret. Arrow handling belongs on the widget container.*

Four rules that make RIGHT correct rather than nearly correct. (1) **`preventDefault()` on every key
you handle**, or `←→` also moves the caret and scrolls. (2) **Wrap for menus, toolbars and tab lists;
clamp for a data grid** — jumping from row 40 to row 1 on `↓` destroys the user's place.
(3) **`onKeyDown`**, never `onKeyPress` (deprecated) or `onKeyUp` (fires after the default action).
(4) **Persist `active` across blur and re-entry** — tabbing away and back returns to the item they
left, not to item 0. That is the whole point of the pattern.

### 3.2 `aria-activedescendant` — the other pattern

Use it when **DOM focus must stay in a text input while the "current item" moves elsewhere** — one
situation only: combobox / autocomplete / command palette, where the user types while `↓` walks the
results.

| | Roving tabindex | `aria-activedescendant` |
|---|---|---|
| Real focus lives | on the current item | stays on the input |
| Set on | each child: `tabindex` 0/-1 | the input: `aria-activedescendant="opt-7"` |
| Current item marked by | being focused | `aria-selected="true"` + a style you author |
| Use for | toolbar, tabs, menu, radio group, grid, tree | combobox, autocomplete, palette, suggestions |

Two things the browser stops doing for you — and they are the two traps of this pattern, as failing to
persist the active index is the trap of the other. **Style the active option yourself**: it is not
`:focus`, so `:focus-visible` never fires; use `[aria-selected="true"]` with a `surface-sunken` fill
*plus* a `border-strong` left edge so it is not colour-alone (1.4.1). And **scroll it into view** with
`el.scrollIntoView({ block: 'nearest' })`; `'center'` lurches on every keypress.

## 4. Focus

### 4.1 `:focus` vs `:focus-visible` vs `:focus-within`

`:focus` fires for any input method, so styling it puts a ring on every mouse click — use it for
almost nothing. **`:focus-visible` is the focus ring, always**: it fires when focus arrives *and* the
browser judges an indicator warranted (keyboard, or any focus on a text input). `:focus-within` fires
when the element or any descendant has focus — use it to lift a whole card/row/fieldset while a
control inside it is focused. `audit_ui.py` `FOCUS003` fires on `:focus` styled without
`:focus-visible`.

### 4.2 The ring spec — one style, everywhere

```css
/* WRONG */  button:focus { outline: none; }        /* WRONG */ * { outline: 0; }
/* RIGHT */  :focus-visible { outline: 2px solid var(--color-focus-ring);
                              outline-offset: 2px; }
```
*Diagnosis: `outline: none` with no replacement is the single most common accessibility failure in
generated UI — it makes the interface unusable by keyboard, because the user is navigating blind.
`audit_ui.py` `FOCUS001`, ERROR, blocking. The only legitimate `outline: none` is on a container
given a **better** indicator in the same rule, e.g. an inset accent edge on a row; if the
replacement is not in the same rule, assume there is none.*

RIGHT is the exact style `scripts/tokens.py emit` produces. Do not vary it per component. **2px**
because 1px vanishes on a busy background and on a 1× display while 3px reads as a selection; **2px
offset** because it is load-bearing (below); **`--color-focus-ring`** because the generator solved it
to ≥ 3:1 against `surface`, `surface-raised` and `surface-sunken` (`tokens.md` §3). The ring needs
**3:1 against both neighbours** — the page behind it and the control it surrounds (1.4.11, 2.4.11); a
ring touching only one is half-invisible. `outline` follows the control's `border-radius` in current
browsers, so no manual radius work.

**Why the offset makes one ring colour work on a filled control.** No colour holds 3:1 against both
white and the middle of its own accent ramp. The 2px offset inserts a band of `surface` between ring
and fill, so the ring's only adjacent colour is `surface` — which is why `tokens.py` checks
`focus-ring` against the three surfaces and not against `accent`. Delete the offset and the ring on a
primary button drops to ~1.1:1, making the WCAG claim false.

### 4.3 Order, and `tabindex`

- **Tab order is DOM order.** Match the DOM to the visual order; never patch it with `tabindex`.
  `flex-direction: row-reverse`, `order: -1` and grid placement all produce a visual order that
  disagrees with the DOM — a 2.4.3 (Focus Order) failure, invisible in a screenshot.
- **Never a positive `tabindex`.** It jumps to the front of the *entire document's* order and every
  later addition must be renumbered. `audit_ui.py` `FOCUS002`, ERROR.
- **`tabindex="0"`** adds to the natural order — only for a custom widget with a `role`.
  **`tabindex="-1"`** is script-focusable but not Tab-reachable: correct for roving-tabindex
  siblings, a dialog container, a heading focused after a route change, a live-region target.

### 4.4 Managing focus on change

| Event | Move focus to | Never (and what breaks) |
|---|---|---|
| Overlay opens | the first interactive element — or the dialog's `<h2>` with `tabindex="-1"` if the first control is destructive | leaving focus on the trigger behind the backdrop |
| Overlay closes | **back to the trigger** that opened it | document top: the user loses their place entirely |
| Route change (SPA) | the new view's `<h1>` with `tabindex="-1"`; announce the title | nothing: the URL changed, the screen reader did not notice |
| Content replaced in place (filter, tab switch) | keep focus where it is; announce the count in a `role="status"` region | re-focusing the container, which re-reads everything |
| Item deleted from a list | the **next** item; if it was last, the **previous**; if now empty, the container or the Add button | `document.body`: focus falls to nowhere, Tab restarts from the page top |
| Inline edit saved | the element that replaced the input | a detached node |
| Async content arrives (results, notification, refresh) | **nowhere — do not steal focus.** Announce via `aria-live="polite"` | `.focus()` on new content: interrupts typing, moves the caret mid-word |
| Submit fails validation | the first invalid field; announce the count | the top of the form |

```jsx
// RIGHT — delete moves focus to a real neighbour
function remove(index) {
  const next = rows[index + 1] ?? rows[index - 1] ?? null;
  setRows(rows.filter((_, i) => i !== index));
  requestAnimationFrame(() =>
    (next ? rowRefs.current[next.id] : addButtonRef.current)?.focus());
}
```
*The `requestAnimationFrame` is not decoration: the node you are focusing does not exist until the
render commits, so a synchronous `.focus()` after `setRows` focuses nothing and falls to `<body>`.*

### 4.5 Skip links

One skip link, first in the DOM, hidden until focused, and **visible** when focused (hidden and
never revealed is the usual bug). Add a second ("skip to results") only where a repeated block runs
longer than ~10 tab stops, such as a filter sidebar.

```css
.skip-link { position: absolute; left: var(--space-4); top: -100%; z-index: var(--z-toast); }
.skip-link:focus-visible { top: var(--space-2); }   /* visible, not merely focusable */
```

### 4.6 Two clipping traps

**`overflow: hidden` clips the ring.** A 2px outline at 2px offset needs 4px outside the control's
box; inside a clipping card, scroller or table cell it is cut off. `audit_ui.py` `FOCUS005` flags
the shape. Three fixes, in order: give the scroller `padding: var(--space-1)` so the ring has room
inside the clip; use `overflow: clip` with `overflow-clip-margin: 4px`, which clips but allows that
margin; or for a full-bleed row replace the outline with `box-shadow: inset 0 0 0 2px
var(--color-focus-ring)` in the same rule (drawn inside, so no offset needed).

**Hidden things must be truly hidden.** An overlay animated out with `opacity: 0` or
`transform: translateX(100%)` is still focusable, so Tab walks into an invisible drawer. Unmount it,
or use `hidden` / `display: none` / `visibility: hidden` (all three leave the tab order), or mark the
background region `inert` while a modal is open. `opacity: 0` and `pointer-events: none` do **not**
remove anything from the tab order.

## 5. Pointer

### 5.1 44×44 targets without growing the control

A 32px compact button still needs 44px of hit area. Expand the hit area, not the visual box.

```css
/* RIGHT — 32px visual, 44px hit area, no layout shift */
.icon-btn { position: relative; width: 32px; height: 32px; }
.icon-btn::after { content: ''; position: absolute; inset: -6px; }  /* 32+6+6 = 44 */

/* WRONG */ .icon-btn { width: 32px; height: 32px; padding: 6px; }
```
*Diagnosis: padding grows the rendered box to 44px, so the dense toolbar it lives in reflows and the
visual rhythm breaks. The pseudo-element extends only the pointer region. Keep ≥ 8px between adjacent
expanded targets or their hit areas overlap and the wrong one wins.* `44px` is a deliberate
`TOKEN002` exemption (`tokens.md` §7), not off-scale by accident.

### 5.2 Hover intent

**Open after 100ms of hover, close 300ms after unhover.** 100ms is under the perceived-instant
threshold (§9) so it still feels immediate, but a pointer merely crossing the trigger never opens it;
300ms is the travel time needed to leave the trigger and reach the panel.

**The diagonal problem.** A submenu opens to the right; the user moves diagonally toward an item in
it and crosses a *sibling* menu item on the way, and naive code closes the submenu mid-travel. Two
acceptable fixes: (1) the 300ms close delay, cancelled when the pointer enters the panel;
(2) hovering a sibling *schedules* the switch rather than performing it. Never use an invisible
triangular bridge element — it sits over real content and eats clicks. And never open on hover
*only*; hover-opened menus need a click/Enter path too (§6.1).

### 5.3 click vs mousedown vs pointerdown

| Use | For |
|---|---|
| `click` | **default for every activation.** It also fires for `Enter`/`Space` on a `<button>`, so one handler serves keyboard and mouse |
| `pointerdown` / `mousedown` | starting a drag, marquee selection or press-and-hold. Also *closing* an open popover, so an outside click dismisses before activating what is under it |
| `pointerup` | never as the primary activation — it fires even when the press started elsewhere |

```jsx
// WRONG
<div onMouseDown={submit}>Save</div>
```
*Diagnosis: three failures at once. Non-interactive element (`SEM001`: no role, not focusable), no
keyboard path, and `mousedown` fires before the user can abort by dragging off the control — the
escape hatch every native button gives them.*

### 5.4 Double-click, right-click, drag

- **Double-click is never the only path.** Undiscoverable, and unreachable on touch or with a
  motor impairment. Ship it as an *accelerator* for something a single click already reaches.
- **Right-click:** where the platform trained the user to expect a context menu (file row, canvas
  node, table row), provide one — reachable also from a visible `⋯` button and from `Shift+F10` / the
  Menu key. Never suppress the browser's context menu on text, links or images; users need Copy and
  Open-in-new-tab.
- **Drag always has a keyboard alternative.** Mandatory (2.1.1, 2.5.7). Reordering: focus the item,
  `Space` to pick up, `↑↓` to move, `Space` to drop, `Escape` to cancel, with a `role="status"`
  announcement per move ("Row 3 of 12, moved to position 4"). Drag-to-upload: a real
  `<input type="file">`. Drag-resize: `←→` on a focused `role="separator"`.
- **Text selection vs drag, by distance.** Where a region is both selectable and draggable, do not
  start the drag on `pointerdown` — start once the pointer has moved **≥ 5px** while held, and
  below that let the browser select text. A dedicated grip (`⠿`) is better and simpler.
- **`user-select: none` is for chrome only** — buttons, tab labels, drag grips, resize handles, menu
  items. Never on `body`, on content, or on anything holding IDs, error codes, hashes, log lines or
  table cells. `audit_ui.py` `SEL001`, ERROR (SKILL.md Gate 3).
- **Click-outside dismisses a *dismissible* overlay only** (dropdown, popover, non-destructive
  sheet). It must not dismiss a destructive confirmation or a form with unsaved input; those close
  via an explicit Cancel, the ✕, or `Escape` with a confirm. A misplaced click must not be able to
  destroy typed work.

## 6. Touch and mobile

### 6.1 No hover-only affordances

A control that only appears on hover does not exist on a touch screen, nor for a keyboard user.

```jsx
// WRONG — the row's delete button is hover-only
<td><button className="opacity-0 group-hover:opacity-100">Delete</button></td>

// RIGHT — visible on touch, revealed on hover, always revealed on focus
<td><button className="opacity-100 md:opacity-0 md:group-hover:opacity-100
                       md:group-focus-within:opacity-100 focus-visible:opacity-100">
      Delete</button></td>
```
*Diagnosis: WRONG is invisible on every touch device and reachable-but-invisible by keyboard
(`opacity: 0` is still focusable, §4.6). RIGHT is always visible below `md`, and on pointer devices
reveals on hover **and** on focus-within, so tabbing into the row shows it.*

### 6.2 Scroll, swipe, and long-press

| Concern | Rule |
|---|---|
| Horizontal swipe inside a vertical scroller | `touch-action: pan-x` on the carousel, `pan-y` on the page scroller. Without it the browser guesses and the wrong axis frequently wins |
| Scrollable panel inside a scrollable page | `overscroll-behavior: contain` on the inner one, so hitting its end does not scroll the page behind it |
| Swipe-to-delete / archive | needs a non-gesture equivalent (a `⋯` row menu). Gestures are accelerators, never the only path |
| Long-press | ~500ms. Keyboard equivalent `Shift+F10` / Menu key; mouse equivalent right-click. Suppress the iOS callout with `-webkit-touch-callout: none` **only** when replacing it with your own menu |
| `:active` on touch | there is no hover, so `:active` is the *only* press feedback. Style it: a `surface-sunken` fill or `transform: scale(0.98)` at `fast` (120ms). Without it, taps feel unregistered |
| 300ms tap delay | already gone with a correct `<meta name="viewport" content="width=device-width, initial-scale=1">`. Do not add a tap-delay library, and never `user-scalable=no` (`ROBUST003`) |

### 6.3 Safe-area insets

Any fixed element at a screen edge must clear the notch, the home indicator and rounded corners.
Requires `viewport-fit=cover` in the viewport meta.

```css
.bottom-bar {
  position: fixed; inset-inline: 0; bottom: 0;
  padding-bottom: max(var(--space-3), env(safe-area-inset-bottom));
  padding-left:  max(var(--space-4), env(safe-area-inset-left));
}
```
*The `max()` is the point: `env()` alone is 0 on a device with no inset, so the bar loses its
padding entirely.*

### 6.4 The on-screen keyboard

Opening the keyboard shrinks the visible area, and browsers disagree on whether `100vh` changes
with it. Four consequences you must handle:

| Problem | Fix |
|---|---|
| Full-height layout collapses or the submit button goes off-screen | never `100vh` on mobile — use `100dvh`, which shrinks with the keyboard |
| The focused field ends up behind the keyboard | on `focus`, `el.scrollIntoView({ block: 'nearest' })`. `'nearest'` does not yank a field that is already visible |
| A fixed footer bar sits on top of the keyboard | make it non-fixed while the form has `:focus-within`, or position it against `window.visualViewport` by listening for its `resize` event where that object exists |
| The wrong keyboard appears | `type="email"` / `"tel"`; `inputmode="numeric"` for a code (keeps leading zeros, unlike `type="number"`), `"decimal"` for money; `enterkeyhint="search"`/`"send"`/`"done"`; a correct `autocomplete` token (`one-time-code`, `postal-code`, `current-password`) |

## 7. Gate hover styles on capability, not width

```css
/* WRONG — device width as a proxy for "has a mouse" */
@media (min-width: 1024px)               { .row:hover { background: var(--color-surface-raised); } }
/* RIGHT — capability query */
@media (hover: hover) and (pointer: fine) { .row:hover { background: var(--color-surface-raised); } }
```
*Diagnosis: width is the wrong proxy in both directions. A 1024px tablet and a touch-screen kiosk get
hover styles that stick after a tap (the "sticky hover" bug — the row stays highlighted until the user
taps elsewhere), and a 900px-wide desktop window with a real mouse gets none at all.*

`(hover: hover)` is true when the primary input can hover — gate all `:hover` styling on it.
`(pointer: fine)` is true for a mouse, trackpad or stylus: gate dense hit targets and small controls on
it. `(pointer: coarse)` is true for a finger: use it for 44px targets and taller rows. Avoid
`(any-hover: hover)` — a hybrid laptop matches both, so branching on it decides nothing.

Tailwind gates its `hover:` variant on hover capability and has pointer-precision variants in current
versions; check what the project's version supports before using a variant name, and fall back to a
plain media query if unsure. **Layout branches on width (`references/layout.md`); input affordances
branch on capability.** Design for touch at every width; hover is the enhancement on top.

## 8. Keyboard shortcuts

**When an app earns them.** All three must hold, or shortcuts are clutter: sessions longer than ~20
minutes; a repeated action performed more than ~10 times per session; a visible, mouse-reachable path
to the same action, always. Editor, dark-console, data-tool and internal-admin archetypes qualify;
marketing, docs, kiosk and mobile-consumer do not (`references/purpose.md`). **Use the conventions
below, do not invent.** `Cmd` on macOS, `Ctrl` elsewhere — detect, do not guess, and label to match.

| Binding | Action | | Binding | Action |
|---|---|---|---|---|
| `Cmd/Ctrl+K` | command palette / global search | | `?` | show the shortcut list |
| `/` | focus the page search field (bare key) | | `g` then `h`/`s`/`p` | "go to" a top-level view |
| `Cmd/Ctrl+S` | save, where save is explicit | | `j` / `k` | next / previous item in a list |
| `Cmd/Ctrl+Z` / `Shift+…+Z` | undo / redo | | `Cmd/Ctrl+Enter` | submit the multi-line form |

**Never bind a bare letter while a text input can hold focus.** This is the specific bug: the
user types "j" into a search box and the app navigates. Guard every bare-key handler:

```js
const TYPING = ['INPUT', 'TEXTAREA', 'SELECT'];
const isTypingTarget = (el) =>
  el instanceof HTMLElement && (TYPING.includes(el.tagName) || el.isContentEditable);

document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;   // let modified combos through
  if (isTypingTarget(e.target)) return;             // the guard
  if (e.key === 'j') { focusNextItem(); e.preventDefault(); }
});
```

**Discoverability.** A shortcut nobody knows about is dead code. Three cheap mechanisms: show the
binding in the menu item or tooltip that already exists for that action (`Save  ⌘S`, right-aligned, in
`text-subtle`); a `?` overlay listing every binding grouped by area; `aria-keyshortcuts="Control+K"` on
the control so assistive technology can announce it. Never override a browser or OS binding
(`Cmd/Ctrl+T`, `+W`, `+N`, `+L`, `+Q`).

## 9. The timing constants

Every number the skill quotes for time. Use these; do not invent a duration.

| Constant | Value | Why exactly this |
|---|---:|---|
| Perceived-instant | **100ms** | below it, a response feels caused by the user's own action. The hover-open delay (§5.2) hides here on purpose |
| Loading-indicator threshold | **150ms** | above this a wait is noticed. Show progress; below it an indicator flashes and reads as a glitch |
| Transitions | **120 / 180 / 240ms** | `fast` = hover, ring, press, colour; `base` = dropdown, tooltip, accordion, toast; `slow` = modal, drawer, sheet. Nothing over 300ms (`tokens.md` §9) |
| Search / filter debounce | **250–300ms** | roughly one inter-keystroke interval for a fluent typist: one request per word, not per letter. Below 200ms you re-query mid-word; above 400ms it feels laggy |
| Type-ahead buffer reset | **500–1000ms** (use 800ms) | long enough to type "prin" as one string, short enough that a pause then "t" starts fresh. Native `<select>` behaviour |
| Long-press | **500ms** | platform convention for both iOS and Android context menus |
| Skeleton threshold | **1s** | under 1s a skeleton appears and vanishes as a flicker; over 1s a spinner on a blank page reads as broken. Skeletons match the final layout so nothing shifts |
| Toast auto-dismiss | **4–6s** | 4s for a confirmation, 6s if it carries an Undo. Anything with an action the user must take does not auto-dismiss at all |
| Progress + cancel | **10s** | past 10s, show determinate progress *and* a Cancel. An indeterminate spinner at 10s is indistinguishable from a hang |
| Optimistic rollback | **≤ 5s** | if the server has not confirmed in 5s, stop pretending: surface the failure with a Retry |

The double-click window is OS-owned (~500ms) — never reimplement it, use the `dblclick` event. Under
`prefers-reduced-motion: reduce` the three transition durations collapse to `0ms`; the debounce,
threshold and dismissal timings are unchanged, because they are not motion.

## 10. Interaction audit checklist

Fifteen yes/no items, each checkable in under a minute. A "no" is blocking.

1. **3-minute test passed** (§1): primary task completed with no mouse.
2. **Focus visible at every stop** — 2px/2px/`--color-focus-ring`, not clipped (§4.6).
3. **No `outline: none`** without a replacement indicator in the same rule (`FOCUS001`).
4. **No positive `tabindex`** (`FOCUS002`), and DOM order matches visual order.
5. **Composites are one tab stop** with arrow navigation (§2.2). No 12-stop toolbars.
6. **`Escape` closes the topmost overlay and reverts**; focus returns to the trigger.
7. **Every hover-only affordance has a non-hover path** and is visible on touch (§6.1).
8. **Every drag has a keyboard alternative**; every double-click has a single-click path (§5.4).
9. **Hover styles gated on `(hover: hover)`**, not on a width breakpoint (§7).
10. **Hit areas ≥ 44×44px**, measured, with ≥ 8px between expanded neighbours (§5.1).
11. **Focus after mutation defined**: delete → next item, route → `<h1>`, async → nowhere (§4.4).
12. **No focus stealing** by anything the user did not initiate.
13. **Nothing focusable inside a closed overlay** — unmounted, `hidden`, or `inert` (§4.6).
14. **No bare-letter shortcut fires while a text input has focus** (§8); no OS binding overridden.
15. **Every timing is a §9 constant**; reduced motion collapses the three durations to 0ms.

Then run the mechanical gate, which catches the subset a script can see:

```bash
python scripts/audit_ui.py src/          # FOCUS001-005, SEM001-005, SEL001-003, MOTION001-004
python scripts/audit_ui.py --explain FOCUS005
```

Items 1, 5, 6, 8, 11, 12 and 14 are **not** script-checkable — they are exactly what the 3-minute
test exists to catch, which is why §1 opens this file.
