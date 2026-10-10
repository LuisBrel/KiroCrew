# Affordances — Gate 3

This file owns **Gate 3 (affordance checklist)**: 72 small behaviours that are
individually trivial and collectively decide whether an interface reads as shipped
software or as a mockup. `SKILL.md` carries a condensed list; this file is the authority
and gives the implementation for every item. Load it whenever a component or view is
specified, built, or critiqued — Modes C, D, E, F and G.

Token names are the seventeen semantic aliases plus numbered ramps from
`references/tokens.md`. State-by-state visuals belong to `references/states.md`; the
keyboard model for focus movement belongs to `references/interaction.md`; WCAG mapping
belongs to `references/accessibility.md`. This file says **what must exist and how to
build it.**

---

## 0. The gate contract

Every item has an ID (`T1`, `V4`, `M7`…). To pass Gate 3, walk §9 and mark each line
`[x]`, `[n/a]` **with a reason**, or fix it. `[n/a]` with no reason fails, because
"n/a" and "forgot" look identical in shipped code.

Three rules that make the rest cheaper:

1. **Truncate in CSS, never in JavaScript.** `value.slice(0, 24) + '…'` destroys the
   full string in the DOM, which breaks copy, breaks Ctrl+F, and breaks the tooltip.
   `text-overflow: ellipsis` keeps it.
2. **The keyboard path is not optional decoration.** If a control is reachable only by
   hover or only by drag, it does not exist for a third of your users (2.1.1, 2.5.7).
3. **Prefer the platform.** `<dialog>`, `<select>`, `<details>`, the `popover`
   attribute, and `<input type="search">` already implement focus, Escape, top-layer
   stacking, and light dismiss. Reimplementing them is how those behaviours get lost.

Two mechanical gates catch a subset of this file. They are not a substitute for it:

```bash
python scripts/audit_ui.py <file-or-dir>
python scripts/tokens.py contrast --tokens assets/tokens/<theme>.json
```

---

## 1. Text, selection and copying

The single most common thing generated UI takes away from users. A user reading an
error code needs to paste it into a ticket; a user reading a container ID needs it in a
terminal. Every one of these items protects that.

### T1 — Content is selectable; only chrome is not

**Rule.** `user-select: none` appears **only** on class names that describe chrome:
buttons, tab strips, drag handles, sort headers, resize grips, menu items, the row
number gutter. Never on a container that has content inside it. Never on `body`,
`.card`, `.modal`, `.row`, or `*`.

**Why.** A user double-clicking a word in a paragraph to look it up, or dragging across
a stack trace to copy it, gets nothing and cannot tell why. There is no error message
for "selection is disabled"; the interface simply feels broken.

```css
/* WRONG — inherits down over every label, value, code block and log line */
.app, .modal, .card { user-select: none; }

/* RIGHT — an explicit, auditable allowlist of non-selectable chrome */
.btn, .tab, .menu-item, .drag-handle, .th-sort, .row-gutter,
.resize-grip, .checkbox-label-chrome { user-select: none; }
```

**Anti-pattern.** `user-select: none` on a card to stop text highlighting during a drag
interaction. Fix the drag instead: set `user-select: none` on `body` in `pointerdown`
and remove it in `pointerup`, or use `draggable="true"` which suppresses selection for
the duration of the gesture only.

### T2 — `::selection` is styled and contrast-checked

**Rule.** Style `::selection` from tokens in both themes. Selected text must clear
**4.5:1** against the selection background (1.4.3).

**Why.** The browser default selection is a saturated system blue that on a
`dark-console` or `brutalist-clarity` surface renders selected text nearly invisible —
so the user cannot see what they just selected.

```css
::selection {
  background: var(--accent-200);   /* dark theme: --accent-800 */
  color: var(--text);
}
code ::selection, pre ::selection { background: var(--accent-100); }
```

**Anti-pattern.** Setting only `background` and letting `color` inherit. On a light
accent that is fine; on a mid-ramp accent (`accent-500`) it drops body text to ~2:1.
Add both properties and run `tokens.py contrast`.

### T3 — Copy buttons on every machine-readable value

**Rule.** IDs, error codes, hashes, ARNs, API keys, URLs, SQL, JSON, log lines, and
one-time codes get a copy button **in addition to** staying selectable. The button's
accessible name says what it copies: `aria-label="Copy request ID"`, not `"Copy"`.

**Why.** Selecting a 64-character hash by dragging across a scrolling container fails
about half the time, and the user does not notice they got 61 characters until the
lookup returns nothing.

**Why "in addition".** A copy button is not a substitute for selection: users copy
*part* of a value (the account number out of an ARN), and screen-reader users navigate
the text itself.

```tsx
/* 24 lines, complete. Feedback is synchronous; announcement is separate. */
function CopyButton({ value, label }: { value: string; label: string }) {
  const [state, setState] = useState<'idle' | 'ok' | 'fail'>('idle');
  const [msg, setMsg] = useState('');

  async function copy() {
    setState('ok');                                  // optimistic: paints this frame
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(value);
      } else {
        throw new Error('no clipboard api');
      }
      setMsg(`${label} copied`);
    } catch {
      setState('fail');
      setMsg(`Copy blocked. Select the value and press Ctrl+C.`);
    }
    setTimeout(() => { setState('idle'); setMsg(''); }, 2000);
  }

  return (
    <>
      <button type="button" onClick={copy} aria-label={`Copy ${label}`}>
        {state === 'ok' ? <CheckIcon /> : <CopyIcon />}
      </button>
      <span role="status" className="sr-only">{msg}</span>
    </>
  );
}
```

Four requirements inside that snippet, all load-bearing:

| Requirement | Value | Reason |
|---|---|---|
| Visible feedback latency | **≤ 150ms** — set state before awaiting the promise | Above ~150ms the click reads as ignored (`references/states.md` §5) |
| Feedback duration | **2000ms**, then revert | Long enough to notice, short enough not to hide the next copy |
| Announcement channel | separate `role="status"` node | See below |
| Icon swap | copy → check, **same box size** | A width change shifts the row |

**Anti-pattern (the important one).** Changing the button's own label to "Copied!"
while it holds focus. The accessible name of the focused element changed, so screen
readers re-announce the button mid-interaction and the user hears "Copied button" with
no idea what happened. Keep the name stable; put the transient message in a sibling
`role="status"`.

**Anti-pattern.** `alert('Copied')`. It steals focus and requires a second click.

### T4 — Clipboard unavailable is a designed path, not a crash

**Rule.** `navigator.clipboard` requires a secure context (HTTPS or `localhost`) and
can be denied by permission policy. Ladder: (1) `navigator.clipboard.writeText`;
(2) hidden `<textarea>` + `document.execCommand('copy')` — deprecated but still
functional in every current browser; (3) select the value in place with a `Range` and
show `Press Ctrl+C` / `⌘C`.

**Why.** Internal tools served over plain HTTP on an intranet host hit rung 3 every
time. A copy button that silently does nothing there is worse than no button.

```ts
function selectInPlace(el: HTMLElement) {          // rung 3
  const r = document.createRange();
  r.selectNodeContents(el);
  const sel = window.getSelection();
  sel?.removeAllRanges();
  sel?.addRange(r);
}
```

**Anti-pattern.** A `catch {}` that swallows the rejection. The button flashes a check
mark and the clipboard still holds the previous value — the user pastes the wrong thing
into a production console.

### T5 — Truncation keeps the full value reachable and copyable

**Rule.** Truncate with CSS. Expose the full value on **hover and focus** (1.4.13), and
keep it copyable. `title` is a permitted supplement, never the only route.

**Why.** `title` does not appear on touch, is not reliably surfaced by screen readers,
and has a ~1s browser-controlled delay you cannot style. A user on an iPad has no way
to read the truncated name.

```css
.cell-truncate {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  max-width: 24ch;                     /* a real limit, not 100% of a flex child */
}
```

```html
<!-- WRONG — full value destroyed in JS: not copyable, invisible to Ctrl+F -->
<td>{{ name.slice(0, 24) + '…' }}</td>

<!-- RIGHT — DOM holds everything; CSS decides what is shown -->
<td class="cell-truncate" tabindex="0" title="acct-prod-eu-west-1-billing-rollup">
  acct-prod-eu-west-1-billing-rollup
</td>
```

For values longer than ~40 characters prefer **middle truncation** so the
discriminating tail survives: `acct-prod-eu…billing-rollup`. Do it by rendering two
spans (head `flex: 0 1 auto` with ellipsis, tail `flex: none`), not by cutting the
string.

**Anti-pattern.** `max-width: 100%` on the truncating element inside a flex row. Flex
items default to `min-width: auto`, so the cell refuses to shrink and the ellipsis
never appears. Add `min-width: 0` to the flex child.

### T6 — Number columns use tabular figures

**Rule.** `font-variant-numeric: tabular-nums` on every column of numbers, plus
`text-align: right`. Same for timers, counters, and any value that updates in place.

**Why.** Proportional digits give `1` a narrower advance than `8`, so a live counter
jitters and the decimal points in a column do not line up — the user cannot compare
magnitudes by eye, which is the entire reason the column exists.

```css
.num { font-variant-numeric: tabular-nums; text-align: right; }
```

Tailwind: `tabular-nums text-right`. Formatting rules (grouping, decimals, units,
currency) belong to `references/data-display.md`.

**Anti-pattern.** Tabular figures on a whole page. It makes prose look like a
spreadsheet. Scope it to the column.

### T7 — Selecting text in a row must not fire the row's click

**Rule.** A row with an `onClick` must distinguish **drag** from **click**. Suppress
the row action when either (a) the pointer moved more than **4px** between
`pointerdown` and `pointerup`, or (b) a non-collapsed selection exists inside the row
at click time.

**Why.** This is the highest-frequency version of the selection problem: a user drags
across an email subject to copy it, releases, and the app navigates to the detail view
— losing the selection and the scroll position. It happens on the first attempt, every
time, and it is invisible in a screenshot review.

```tsx
/* Complete handler. The 4px threshold absorbs trackpad tremor on a genuine click. */
const down = useRef({ x: 0, y: 0 });

<tr
  onPointerDown={(e) => { down.current = { x: e.clientX, y: e.clientY }; }}
  onClick={(e) => {
    const moved =
      Math.abs(e.clientX - down.current.x) > 4 ||
      Math.abs(e.clientY - down.current.y) > 4;
    const sel = window.getSelection();
    const selecting = !!sel && !sel.isCollapsed && sel.toString().trim() !== '';
    if (moved || selecting) return;                 // it was a selection, not a click
    open(row.id);
  }}
>
```

**Anti-pattern.** `user-select: none` on the row "to stop the accidental selection".
That trades a fixable bug for an unfixable one: now the subject line can never be
copied. This is item T1 with a different rationalisation.

**Anti-pattern.** Making the whole row a `<button>` or wrapping every cell in an
`<a>`. Both make text selection impossible and produce one tab stop per cell. Use a
link on the primary cell for keyboard and middle-click, and the row click as a pointer
convenience — see §5 R4.

### T8 — Single-click selects an atomic token

**Rule.** For a value that is only ever useful whole — an API key, a hash, a coupon
code, a one-time code — set `user-select: all` so one click selects the entire value.

**Why.** Double-click word selection breaks on `-`, `_`, `.`, `/` and `:`, so
double-clicking `sk_live_4f9a-2b7c.a11` yields `4f9a` and the user pastes a fragment.

```css
.token-atomic { user-select: all; cursor: text; }
```

**Anti-pattern.** Applying `user-select: all` to a code block or a log panel. There the
user wants *part* of the content, and one stray click now highlights 400 lines. Atomic
selection is for single short values only.

### T9 — Code, logs and diffs preserve whitespace

**Rule.** `white-space: pre-wrap` inside `<pre><code>`, `tab-size: 2`, plus
`overflow-wrap: anywhere` **only** on containers holding unbroken machine strings.
Copying must reproduce the original text, including indentation and blank lines.

**Why.** Indentation is semantic in YAML, Python, and stack traces. HTML collapses
runs of whitespace by default, so a copied YAML block pastes as one flat line and the
user has to retype it.

```css
pre, code { white-space: pre-wrap; tab-size: 2; }
.log-line { white-space: pre-wrap; overflow-wrap: anywhere; font-variant-ligatures: none; }
```

**Anti-pattern.** Line numbers as real text inside the `<pre>`. They get copied with
the code and the paste does not compile. Render them with
`counter-increment` + `::before`, or in a separate `.row-gutter` element carrying
`user-select: none` (a legitimate T1 use).

**Anti-pattern.** `word-break: break-all` on prose. It breaks ordinary English
mid-word. `overflow-wrap: anywhere` breaks only when a word cannot fit.

### T10 — Do not break Ctrl+F without replacing it

**Rule.** Windowed/virtualized lists remove off-screen rows from the DOM, so
find-in-page cannot see them. If you virtualize, you **must** ship a search field that
queries the whole dataset, reports `n of m`, and scrolls matches into view. Otherwise
do not virtualize (thresholds in §5 R8).

**Why.** A user with 4 000 rows on screen presses Ctrl+F, searches a name they know is
present, gets "no results", and concludes the data is missing.

**Two techniques that do *not* break find-in-page** and should be preferred for
collapsed content:

| Technique | Findable by Ctrl+F | Use for |
|---|---|---|
| `content-visibility: auto` | yes — the browser searches skipped subtrees | long static documents, log panels |
| `hidden="until-found"` on a collapsed region | yes — browser reveals and scrolls to the match | accordions, FAQ, collapsed diff hunks |
| `display: none` | **no** | nothing you expect users to search |
| JS windowing (react-window and equivalents) | **no** | only with the search affordance above |

**Anti-pattern.** Intercepting `Ctrl+F`/`⌘F` with `preventDefault` to open a search box
that only filters the *current page* of results. You have replaced a working tool with
a narrower one. Either search the full dataset or leave the shortcut alone.

---

## 2. Views, overlays, and closing them

Every overlay is a promise that the user can get back out. Three independent exits are
required because each fails differently: the button is discoverable, Escape is fast,
the backdrop is what people try first.

### V1 — The close-affordance contract

**Rule.** Every overlay and every dismissible view provides, at minimum:

| Exit | Required | Notes |
|---|---|---|
| Labelled close control, **top-right** | always | 32×32 visual box, **44×44 hit area**, `aria-label="Close"` — or better, `aria-label="Close billing settings"` |
| **Escape** | always | Closes the topmost overlay only (V7) |
| Backdrop click | dismissible only | **Never** with unsaved input or on a destructive confirmation (V3) |
| A verb button in the footer | forms and wizards | `Cancel` next to `Save`; `Cancel` is `Ghost tertiary`, never `Danger` |

**Why.** An overlay with a bare `✕` glyph and no `aria-label` is announced as "button"
— a screen-reader user cannot tell it from any other icon button, and the only way out
is guessing.

```html
<!-- WRONG — no accessible name; a div so no keyboard, no role; 20px hit area -->
<div class="close" onclick="hide()">✕</div>

<!-- RIGHT -->
<button type="button" class="close" aria-label="Close billing settings">
  <svg aria-hidden="true" focusable="false" width="16" height="16"><!-- ✕ --></svg>
</button>
```

```css
.close {
  position: absolute; inset-block-start: 12px; inset-inline-end: 12px;
  width: 32px; height: 32px; display: grid; place-items: center;
  border-radius: 4px; color: var(--text-muted); background: transparent;
}
.close:hover        { background: var(--neutral-100); color: var(--text); }
.close:focus-visible{ outline: 2px solid var(--focus-ring); outline-offset: 2px; }
.close::after       { content: ""; position: absolute; inset: -6px; }  /* 44×44 hit */
```

**Anti-pattern.** The `×` multiplication sign or the letter `x` as text content with no
label. Also: putting the close control at the bottom, or only in the footer, so it is
below the fold on a tall panel at 320px.

### V2 — Escape, and what it must not do

**Rule.** Escape closes the overlay. If a text field inside has an open autocomplete or
an in-progress IME composition, the first Escape closes **that** and the second closes
the overlay. Escape on a form with unsaved input runs the guard in V3 — it does not
silently discard.

```ts
dialog.addEventListener('cancel', (e) => {   // native <dialog>: Escape fires 'cancel'
  if (isDirty()) { e.preventDefault(); confirmDiscard(); }
});
```

**Anti-pattern.** `keydown` on `window` with no stack check, so Escape closes three
nested overlays at once (see V7).

### V3 — The unsaved-changes guard

**Rule.** An overlay containing user input tracks a `dirty` flag. When dirty:
backdrop click is disabled, Escape and the close button open a confirm with **three**
options — `Keep editing` (default focus), `Discard`, `Save`. Never a two-button
"Are you sure?" that offers only discard.

**Why.** The user typed 200 words into a feedback modal, brushed the trackpad, and the
backdrop click threw it away. There is no undo for text that was never committed.

```ts
const dirty = () => JSON.stringify(values) !== JSON.stringify(initialValues);
```

Comparing to the initial snapshot rather than tracking a boolean means "typed a
character then deleted it" is correctly **not** dirty.

For full-page navigation away from a dirty form use the `beforeunload` event; browsers
show their own generic string and ignore yours, so do not write custom copy for it.

**Anti-pattern.** Marking dirty on `focus` or on any keystroke including whitespace.
The user gets a confirm dialog for having clicked into a field, learns the guard is
noise, and starts dismissing it reflexively — which is when they lose real work.

### V4 — Focus in, trapped, returned

**Rule.** Three obligations, in order.

1. **On open**, move focus into the overlay: to the first *non-destructive* focusable
   control, or to the dialog container itself if it carries `tabindex="-1"`.
2. **While open**, Tab cycles inside; the background is `inert` and hidden from
   assistive tech.
3. **On close**, focus returns to the element that opened it. If that element is gone,
   focus the nearest stable ancestor heading with `tabindex="-1"`.

**Why.** Without (3), focus falls to `<body>` and a keyboard user restarts at the top
of the page — after closing a row's detail panel they must tab past the whole nav and
the whole table to get back to row 40.

```ts
const opener = document.activeElement as HTMLElement | null;
dialog.showModal();                       // top layer, background inert, Escape wired
// on close:
if (opener?.isConnected) opener.focus();
else document.getElementById('results-heading')?.focus();
```

Non-`<dialog>` implementations must add it by hand:

```html
<div role="dialog" aria-modal="true" aria-labelledby="dlg-title" tabindex="-1">
  <h2 id="dlg-title">Rotate access key</h2>
</div>
<!-- every sibling of the overlay root: -->
<main inert>…</main>
```

`inert` removes descendants from the tab order, from pointer events, and from the
accessibility tree in one attribute. Prefer it over `aria-hidden="true"`, which hides
from screen readers but leaves the content tabbable — producing focus you cannot see.

**Anti-pattern.** `autoFocus` on the destructive button of a confirm dialog. Escape is
close to Enter on the way out; focus `Cancel` and let the user reach `Delete`
deliberately.

### V5 — Scroll lock without layout shift

**Rule.** Lock the background scroll when a modal or drawer is open, and reserve the
scrollbar's width so the page does not jump. Set `scrollbar-gutter: stable` globally,
once, rather than measuring in JS.

**Why.** Removing a 15px classic scrollbar reflows the whole page left by 15px at the
moment the modal appears. Every fixed header, centred hero, and sticky column visibly
snaps sideways.

```css
html { scrollbar-gutter: stable; }        /* the gutter exists whether or not it scrolls */
html:has(dialog[open]) { overflow: hidden; }
.overlay-panel { overscroll-behavior: contain; }   /* wheel does not chain to the page */
```

If you cannot set the global gutter, compensate at lock time:

```ts
const pad = window.innerWidth - document.documentElement.clientWidth;
document.documentElement.style.paddingInlineEnd = `${pad}px`;
```

**Anti-pattern.** `position: fixed` on `body` as the lock. It resets `scrollTop` to 0,
so closing the modal returns the user to the top of a long list. (The exception is iOS
Safari, where `overflow: hidden` on `html` is not reliably honoured; there, record
`window.scrollY`, apply `position: fixed; top: -${y}px`, and restore both on close.)

### V6 — Drawer vs modal vs popover

Pick from this table. Do not invent a fourth kind, and do not use a modal because it
was easier to centre.

| | **Modal** | **Drawer / sheet** | **Popover** |
|---|---|---|---|
| Use when | one decision blocks progress; destructive confirm; ≤ 8 fields | secondary task alongside context; filters; detail of a selected row; ≥ 8 fields | small, transient: a menu, a date picker, a 2-field editor, extra info |
| Blocks the page | yes | usually not (`aria-modal` only if it does) | no |
| Max size | `min(560px, 100vw - 32px)` | 400px side / 90vh bottom sheet | ≤ 360px wide |
| Close control | ✕ top-right **and** footer `Cancel` | ✕ top-right, on the panel's inner edge | none — light dismiss is enough |
| Escape | closes | closes | closes, focus returns to trigger |
| Backdrop / outside click | only if not dirty | only if not dirty | always dismisses |
| Focus | moved in, trapped, returned | moved in, trapped if modal | moved in for menus; **not** trapped |
| Scroll lock | yes | yes when modal | no |
| Nesting | avoid; max 2 | max 1 | a menu may open one submenu |
| Platform primitive | `<dialog>` + `showModal()` | `<dialog>` + CSS transform, or `popover="manual"` | `popover="auto"` (light dismiss for free) |

Mobile rule: below the `sm` breakpoint (640px) a side drawer becomes a bottom sheet
occupying at most 90vh, with the ✕ top-right and a drag handle that has a keyboard
equivalent (§8 P8).

### V7 — Nested overlays: Escape closes the top one only

**Rule.** Maintain one stack. Escape pops exactly one level. A backdrop click on the
top overlay's backdrop closes only the top overlay.

```ts
/* Complete, framework-free. Native <dialog> gets this from the top layer for free. */
const stack: Array<() => void> = [];
export function pushOverlay(close: () => void) {
  stack.push(close);
  return () => { const i = stack.indexOf(close); if (i > -1) stack.splice(i, 1); };
}
window.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape' || stack.length === 0) return;
  e.stopPropagation();
  stack[stack.length - 1]();          // top only
});
```

**Why.** A user opens a settings modal, opens a "choose timezone" menu inside it,
presses Escape to close the menu, and the whole modal disappears along with their
edits.

**Anti-pattern.** Each overlay registering its own `window` keydown listener. All of
them fire on one Escape.

### V8 — Non-overlay views close too

**Rule.** Anything that occupies the main region and was opened by the user — a detail
pane, an inspector, a split view, a full-screen editor, an inline expanded row, a
banner, a toast, a "you are impersonating this user" bar — has a visible dismiss with a
real accessible name, and Escape when it holds focus.

**Why.** A detail pane opened from a table with no ✕ leaves the user re-loading the
page to get their full-width table back.

**Anti-pattern.** "Click the same row again to close it." That is undiscoverable and
impossible to announce. Ship the ✕ as well.

### V9 — Focus must not be hidden behind sticky chrome

**Rule.** Set `scroll-padding-block-start` on the scroll container equal to the sticky
header's height, and `scroll-margin-block-start` on focusable rows. WCAG 2.2 **2.4.11
Focus Not Obscured (Minimum)** requires the focused control not be entirely covered.

```css
.table-scroll { scroll-padding-block-start: 40px; }   /* = sticky <thead> height */
.row:focus-visible { scroll-margin-block-start: 44px; }
```

**Why.** Tabbing down a table with a 40px sticky header parks focus under the header:
the ring is invisible and the user cannot tell which row is active.

---

## 3. Menus, dropdowns, selects, comboboxes

The component families are specified in `references/components/`; this section owns the
affordances that are wrong in nearly every generated implementation.

### M1 — Group headers are labels, not options

**Rule.** Grouped options get a `role="group"` wrapper labelled by a non-focusable,
non-selectable heading. The header is skipped by Up/Down, is not matched by type-ahead,
and is not clickable.

```html
<ul role="listbox" aria-labelledby="env-label" id="env-list">
  <li role="group" aria-labelledby="grp-prod" class="menu-group">
    <div id="grp-prod" class="menu-group-header">Production</div>
    <div role="option" id="o1" aria-selected="true">eu-west-1</div>
    <div role="option" id="o2" aria-selected="false">us-east-1</div>
  </li>
</ul>
```

For a native `<select>`, this is one attribute and you get all of it free:

```html
<select><optgroup label="Production"><option>eu-west-1</option></optgroup></select>
```

**Visual treatment — exact values.** These are the defaults; deviate only if the style
system's own spec (`references/style-systems.md`) says otherwise.

```css
.menu-group-header {
  font-size: 11px; line-height: 1.2;        /* 1.2 for uppercase — craft.md §7 */
  letter-spacing: 0.06em; text-transform: uppercase;
  color: var(--text-subtle);
  padding: 8px 12px 4px;          /* 8px above, 4px below — sits with its group */
  user-select: none;              /* chrome, per T1 */
}
.menu-group + .menu-group { border-top: 1px solid var(--border); margin-top: 4px; }
.menu-group:first-child .menu-group-header { padding-top: 4px; }
```

Note what is *not* there: `font-weight`. Size and colour are already two of the three
hierarchy tools, and `craft.md` §8 caps an element at two — 11px + `text-subtle` +
bold is the three-dimension change that reads as generated. The uppercase and the
0.06em tracking are the optical correction from `craft.md` §7, not a third tool.

Separator rules: use the 1px `border` **or** the header, not both plus extra margin.
A `<hr>` between every group *and* uppercase headers *and* 12px gaps is three
separators doing one job. If there is exactly one group, drop the header entirely.

**Anti-pattern.** `<li role="option" class="header" aria-disabled="true">Production</li>`.
It is announced as "Production, dimmed, option 1 of 9", it consumes an arrow-key stop,
and type-ahead lands on it.

**Anti-pattern.** A group header that is also a "select all in group" control. If you
need that, add a real checkbox inside the header row and keep the *text* non-selectable
— then the header row is focusable and must behave like an option for keyboard.

### M2 — The in-menu filter field

**Rule.** Add a filter input inside the menu when options **exceed 10**. Below 10 it is
clutter; above ~100 add virtualization too (and T10's search obligation).

Requirements, all of them:

| Requirement | Value |
|---|---|
| Autofocus on open | yes — this is the one autofocus that is always correct (§8 P9) |
| Placeholder | `Filter regions` (name the noun), and a real `<label>` in `sr-only` |
| Arrow keys | move through the **options**, not the text caret. The input keeps focus; use `aria-activedescendant` |
| Match rule | case-insensitive substring on the visible label; do not fuzzy-match by default |
| Group headers | hidden when the group has no matches |
| Selected item | always shown even if it does not match the query, in a pinned "Selected" group |
| Zero matches | `No regions match "eu-wesr"` + a `Clear filter` button. Never a blank box |
| Clear affordance | `<input type="search">` (native ✕ in most browsers) or an explicit ✕ at 44×44 |
| Debounce | **none** — filtering is local and synchronous. Debounce is for network calls (§4 F4) |
| Preserved on close | no — reset the query on close, keep the selection |

```html
<div role="combobox" aria-expanded="true" aria-haspopup="listbox" aria-controls="env-list">
  <label class="sr-only" for="env-filter">Filter regions</label>
  <input id="env-filter" type="search" role="combobox" aria-autocomplete="list"
         aria-controls="env-list" aria-activedescendant="o2" autocomplete="off" />
</div>
```

**Anti-pattern.** The filter input swallowing ArrowDown so the caret moves and the
option list never highlights. The input must `preventDefault` on
ArrowUp/ArrowDown/Home/End/Enter and forward them to the list, while leaving
ArrowLeft/ArrowRight/Backspace to the caret.

**Anti-pattern.** Filtering the selected item out of view, so the menu shows nine
options and none of them appears chosen — the user re-picks and loses their setting.

### M3 — The keyboard model

One table. Implement every row. This is the ARIA listbox/combobox model and users
already know it from the OS.

| Key | Closed trigger | Open menu |
|---|---|---|
| `Enter` / `Space` | open | commit the active option, close, return focus to the trigger |
| `ArrowDown` | open, active = selected or first | next option; skip group headers, disabled options and separators |
| `ArrowUp` | open, active = last | previous option |
| `Home` / `End` | — | first / last option |
| `PageDown` / `PageUp` | — | ±10 options |
| printable char | open + start type-ahead | append to the type-ahead buffer, jump to the first label starting with it; buffer clears after **1000ms** |
| `Escape` | — | close, **restore the value that was selected on open**, focus the trigger |
| `Tab` | move on | **commit** the active option, close, move focus to the next control |
| `Alt+ArrowDown` | open | — |
| outside pointerdown | — | close and commit (single-select) |

Two rows people get wrong: **Escape restores** (it is a cancel, not a commit) and
**Tab commits** (matching the native `<select>` on Windows). If you cannot support
both, support Escape-restores — losing a change is worse than making an extra one.

**Anti-pattern.** Wrapping arrow navigation from the last option back to the first in
a long list. In a 200-option list the user overshoots the end and is silently teleported
to the top. Clamp at the ends; wrap only for ≤ 10 items where the whole set is visible.

### M4 — Selected is marked with a glyph, not only a highlight

**Rule.** The selected option shows a check mark (or a leading 2px `accent` bar) in
addition to `aria-selected="true"`. Reserve the 16px check slot on **every** row so
selecting does not shift the labels.

**Why.** WCAG **1.4.1 Use of Color**: a highlight tint alone is invisible to a
colour-blind user, and it is also indistinguishable from the *keyboard-active* row,
which is a different thing entirely. Highlight = "where the keyboard is". Check =
"what is chosen".

```css
.option        { display: grid; grid-template-columns: 16px 1fr auto; gap: 8px; }
.option-check  { visibility: hidden; }
.option[aria-selected="true"] .option-check { visibility: visible; }
.option[data-active="true"]   { background: var(--neutral-100); }  /* keyboard cursor */
```

**Anti-pattern.** Using the same background for "selected" and "hovered", so moving the
mouse makes the user's actual selection unfindable.

### M5 — Multi-select conventions

| Aspect | Requirement |
|---|---|
| Row control | a real checkbox (or `role="option" aria-selected` with a check box glyph) |
| Menu role | `role="listbox" aria-multiselectable="true"` |
| Click behaviour | toggles; the menu **stays open** |
| Trigger label | ≤ 2 chosen → the names (`Open, In review`); ≥ 3 → `3 statuses selected` |
| Select all | a checkbox above the list; **indeterminate** when a subset is chosen (`el.indeterminate = true` and `aria-checked="mixed"`) |
| Clear | `Clear` next to Select all, not a separate footer |
| Commit | live for filters; a footer `Apply` only when the query is expensive — and then Escape must revert |
| Order | chosen items are **not** re-sorted to the top while the menu is open; that makes the list jump under the pointer |

```ts
selectAll.indeterminate = chosen.length > 0 && chosen.length < options.length;
selectAll.checked = chosen.length === options.length;
```

**Anti-pattern.** Closing the menu after each pick, so choosing four statuses takes
eight clicks.

**Anti-pattern.** A trigger reading `Status` after four statuses were chosen. The
filter is silently active and the user is looking at a subset of their data with no
indication why.

### M6 — The trigger shows the value

**Rule.** Once a choice exists the trigger shows it, with the field name kept visible
as a `<label>` above or as a prefix (`Region: eu-west-1`). The chevron never replaces
the value, and the value truncates with T5's rules rather than expanding the trigger.

**Anti-pattern.** A trigger that keeps saying `Select a region` after a region was
selected because the placeholder and the value share one slot.

### M7 — Positioning, flipping, and max height

**Rule.**
- Anchor below the trigger, aligned to its start edge, 4px gap.
- **Flip** to above when the space below is less than the menu's height and the space
  above is greater.
- **Shift** along the inline axis to stay ≥ 8px inside the viewport; never let the menu
  render partly off-screen.
- **Match the trigger width** for selects (`min-width: 100%`); size to content for
  action menus, capped at 360px.
- `max-height: min(320px, calc(100vh - 96px))`, then scroll inside.
- Below the `sm` breakpoint (640px), a menu with > 6 options becomes a bottom sheet.

Behaviourally: measure the trigger rect and the viewport on open **and** on scroll or
resize while open, then choose a placement. Chromium's CSS anchor positioning
(`anchor-name`, `position-anchor`, `position-try-fallbacks`) does this declaratively but
is not available in every engine as of this writing — if you use it, keep a measured
fallback. A popover with `popover="auto"` gets top-layer stacking and light dismiss but
**not** flipping.

**Keyboard scroll rule.** When the active option changes by keyboard, call
`el.scrollIntoView({ block: 'nearest' })`. `'nearest'` scrolls only when the option is
actually out of view; `'center'` re-centres on every arrow press, which makes the whole
list slide under the pointer.

**Anti-pattern.** `position: absolute` inside a container with `overflow: hidden`. The
menu is clipped at the card edge and the last three options cannot be reached. Render
into the top layer (`<dialog>`, `popover`) or a portal at `<body>`.

### M8 — Native `<select>` vs custom

Choose native unless a row in the right column applies. Native wins more often than
generated code assumes.

| Native `<select>` wins when | Build a custom listbox when |
|---|---|
| ≤ 15 plain text options | you need icons, avatars, secondary lines, or badges per option |
| mobile is a primary target (OS wheel/sheet is better than anything you will build) | you need multi-select without Ctrl+click |
| the form must work with no JS | you need an in-menu filter (M2) |
| you need zero a11y risk — keyboard, type-ahead, screen reader all correct already | you need option grouping *with* per-group actions |
| a rush deadline: a mediocre custom select is worse than a plain native one | you need > 100 options with virtualization |

Native limits you must accept if you choose it: the option list cannot be styled beyond
`color`/`background-color` in most engines, and no rich content. `appearance: none` on
the *trigger* is fine and expected; it does not affect the popup.

---

## 4. Filters, search, sorting

### F1 — Active filters are removable chips with counts

**Rule.** Every active filter is visible as a chip outside the filter panel, in the
result header. Each chip states field + operator + value and has its own remove
control with an accessible name. One `Clear all` appears when ≥ 2 filters are active.

**Why.** A user comes back to a tab after lunch, sees 12 rows, and has no idea a status
filter is on. Filters hidden inside a collapsed panel are the most common cause of
"the data is missing" support tickets.

```html
<div class="filter-bar">
  <h2 class="sr-only">Active filters</h2>
  <span class="chip">
    Status: Open, In review <span class="chip-count">2</span>
    <button type="button" aria-label="Remove filter Status">✕<!-- 44px hit --></button>
  </span>
  <button type="button" class="btn-ghost">Clear all</button>
</div>
```

```css
.chip {
  display: inline-flex; align-items: center; gap: 8px;
  height: 24px; padding: 0 4px 0 8px; border-radius: 4px;
  background: var(--surface-sunken); border: 1px solid var(--border);
  font-size: 13px; color: var(--text);
}
.chip-count { color: var(--text-muted); font-variant-numeric: tabular-nums; }
```

**Anti-pattern.** A chip whose remove button is a bare `×` with no label: a screen
reader announces "Status: Open, In review button" and the user cannot tell removal from
editing.

### F2 — Chip overflow

**Rule.** Show at most **two rows** of chips (or the first 4 chips on one row), then
`+3 more` as a button that expands in place. Never let the chip bar push the table
below the fold, and never horizontally scroll the chip bar on desktop — a chip the user
cannot see is the same problem F1 exists to solve.

**Anti-pattern.** Truncating the chip *label* to `Stat…: Op…`. Truncate the *list*,
keep each visible chip readable.

### F3 — Shareable state goes in the URL; the rest does not

**Rule.**

| In the URL (query params) | Never in the URL |
|---|---|
| active filters, search query, sort field + direction | auth tokens, session IDs, anything secret |
| page number / cursor, page size | which accordion is open, hover state, focus |
| selected tab, selected entity id | scroll offset, transient toasts, in-flight loading flags |
| date range (absolute ISO dates, not `last7d` if the link must be reproducible) | unsaved draft form content — that belongs in local state |
| view mode (`?view=table`) | personal data typed into an unrelated field — URLs leak via logs and `Referer` |

**Why.** Two people debugging the same incident need to send each other the same
filtered view. If it is not in the URL, they send a screenshot instead.

```ts
const p = new URLSearchParams(location.search);
p.set('status', 'open,in_review');
p.set('sort', '-updated_at');
history.replaceState(null, '', `?${p}`);   // replaceState while typing…
// …pushState once, on an explicit filter commit, so Back returns to the prior view
```

**Anti-pattern.** `pushState` on every keystroke. The user presses Back and steps
backwards through twelve characters of their own search query.

### F4 — Debounce search-as-you-type at 250–300ms

**Rule.** Default **300ms** for a network-backed search, **250ms** if the endpoint
p95 is under 100ms. Minimum query length 2 characters (3 for a large corpus). Cancel
the in-flight request and drop out-of-order responses.

**Why not less.** A fast typist leaves ~125–200ms between keystrokes, so a 100ms
debounce fires a request for nearly every character: 14 requests for one word, 13 of
them discarded, and the list flickers through 13 intermediate result sets. **Why not
more:** past ~400ms the pause between typing and results reads as the app being stuck.

**Local filtering (M2) is not debounced at all** — it is synchronous and instant.

```ts
/* Guard against out-of-order responses, not just extra requests. */
let seq = 0;
const run = debounce(async (q: string) => {
  const mine = ++seq;
  const r = await search(q, { signal: ctrl.signal });
  if (mine === seq) setResults(r);       // stale response discarded
}, 300);
```

Announce the outcome once, after settling, in a `role="status"`: `12 results`. Do not
announce per keystroke (§7 U6).

**Anti-pattern.** Clearing the visible results to a spinner on every keystroke. Keep
the previous results on screen with `aria-busy="true"` on the region; replace them when
the new set arrives. Content that vanishes while you type is the worst version of this.

### F5 — Filtered-to-nothing is its own state

**Rule.** Zero results *because of filters* is a different view from zero results
*because there is no data* (`references/states.md` §4). It must: name the query and the
active filters, offer `Clear all filters` as a real button, and — when cheap —
suggest the nearest non-empty alternative (`3 results without the date filter`).

```html
<!-- WRONG — identical to first-run empty; offers nothing -->
<p>No items found.</p>

<!-- RIGHT -->
<h3>No invoices match “acme” with Status: Paid</h3>
<p>4 invoices match “acme” across all statuses.</p>
<button type="button">Clear status filter</button>
<button type="button" class="btn-ghost">Clear all filters</button>
```

**Anti-pattern.** An illustration and "Nothing here yet!" for a filtered-empty view. It
tells the user the data does not exist when in fact they filtered it out.

### F6 — Sort indication

**Rule.** `aria-sort="ascending" | "descending" | "none"` on the sorted `<th>`, a
direction glyph on **that** column only, and a low-contrast neutral glyph on hover for
sortable-but-unsorted columns so sortability is discoverable. The header is a `<button>`
inside the `<th>`, not a `<th onClick>`.

**Rule.** **One sorted column at a time** by default. Multi-sort requires an explicit
affordance — Shift+click adding a level *plus* a visible ordinal (`1↑ 2↓`) — because an
invisible secondary sort is indistinguishable from random order.

```html
<th scope="col" aria-sort="descending">
  <button type="button">Updated <span aria-hidden="true">↓</span></button>
</th>
```

**Anti-pattern.** Sorting on a hidden default (`created_at desc`) while every column
shows `aria-sort="none"`. The user cannot tell what order they are looking at.

### F7 — Result count with total

**Rule.** Always render `12 of 340` (filtered of total), not `12 results`. When the
total is unknown or expensive, say so: `12 of many` or `12+`. On the last page of a
paginated set show `321–340 of 340`.

**Why.** `12 results` cannot answer the only question the user has: did my filter work,
or is the data missing?

**Anti-pattern.** A count that reflects the current page (`Showing 25 items`) with no
total, so the user cannot tell page 1 of 14 from the whole dataset.

### F8 — Scroll position on filter change

**Rule.**
- Changing a filter, the search query, or the sort → scroll the **results region** to
  its top; keep the filter bar and the page header exactly where they are.
- Changing pages → same.
- Navigating to a detail view and back → **restore** the previous scroll offset and the
  previously focused row.
- Live data arriving above the viewport → do not move the scroll; show
  `3 new items` as a button that scrolls on click.

**Anti-pattern.** `window.scrollTo(0, 0)` on filter change, which throws the user to
the top of the page so they have to scroll back down to the filter they just used.

**Anti-pattern.** Keeping the scroll offset at row 400 after a filter cuts the set to
18 rows, leaving the user staring at an empty region below the content.

---

## 5. Tables and lists

Layout, formatting and number/date rules live in `references/data-display.md`. These are
the affordances.

### R1 — Sticky header, and sticky first column when it scrolls horizontally

**Rule.** `position: sticky` on `<thead> th` whenever the body scrolls. When horizontal
scrolling exists, the identifying first column sticks too, with a right border to mark
the seam and a `z-index` that puts the header/column intersection on top.

```css
thead th { position: sticky; top: 0; z-index: 2; background: var(--surface); }
tbody th[scope="row"] {
  position: sticky; left: 0; z-index: 1;
  background: var(--surface); border-inline-end: 1px solid var(--border);
}
thead th:first-child { z-index: 3; }        /* the corner cell */
```

The opaque `background` is mandatory: a transparent sticky header shows the rows
sliding underneath it.

**Anti-pattern.** A sticky header with no `scroll-padding-block-start` on the scroller,
so keyboard focus lands underneath it (V9).

### R2 — Row hover and selected-row are visually different

**Rule.** Hover = `neutral-50`. Selected = `accent-50` **plus** a 2px inset `accent`
bar on the leading edge **plus** a checked checkbox. Selected + hover =
`accent-100`, bar retained.

**Why.** With one shared tint, moving the mouse across a table makes the user's
selection untraceable — and 1.4.1 forbids conveying selection by colour alone anyway.

```css
tr:hover              { background: var(--neutral-50); }
tr[aria-selected="true"] {
  background: var(--accent-50);
  box-shadow: inset 2px 0 0 var(--accent);
}
tr[aria-selected="true"]:hover { background: var(--accent-100); }
```

### R3 — Zebra **or** borders, never both

**Rule.** Pick one, from the data shape:

| Choose | When |
|---|---|
| Horizontal 1px `border` rows, no zebra | ≤ 6 columns, or the row is scannable left-to-right. Default. |
| Zebra (`surface-sunken` on even rows), no row borders | ≥ 7 columns, or a wide table where the eye must track one row across the screen |

Never vertical grid lines on every column *plus* zebra *plus* row borders. That is
three separators for one job and it makes the numbers harder to read, not easier.

### R4 — A keyboard path to every row action

**Rule.** Row actions must be reachable without hover. Three permitted patterns:

1. Actions always visible (best for ≤ 2 actions and ≤ 20 rows).
2. Actions revealed on `:hover` **and** `:focus-within`, with an always-visible
   overflow `⋯` menu button as the keyboard and touch route.
3. One `⋯` menu per row, always visible, containing everything.

**Why hover-only fails.** It fails for keyboard (no hover event), for touch (no hover
state — a tap either does nothing or fires the row click), and for screen readers (the
buttons are in the DOM but the user never learns they exist).

```css
.row-actions { visibility: hidden; }
tr:hover .row-actions,
tr:focus-within .row-actions { visibility: visible; }
.row-actions .overflow { visibility: visible; }   /* the always-present route */
@media (hover: none) { .row-actions { visibility: visible; } }
```

Use `visibility`, not `display: none` — a hidden-by-display button is untabbable, so
`:focus-within` can never fire.

**Anti-pattern.** `opacity: 0` for the resting state. The buttons stay clickable while
invisible, so a click meant for the row fires `Delete`.

### R5 — Alignment

| Content | Alignment | Extra |
|---|---|---|
| Text, names, labels | left (`start`) | truncate per T5 |
| Integers, currency, percentages | right (`end`) | `tabular-nums`; unit in the header, not every cell |
| Dates and timestamps | left | one fixed format per column (`2026-07-28` or `28 Jul 2026`, never mixed); relative time only with the absolute value in `title` |
| IDs, hashes, codes | left | monospace; `user-select: all` per T8 |
| Status | left | glyph + text, never colour alone |
| Row actions | right | fixed width so the column does not resize per row |
| Column header | matches its cells | a right-aligned number column gets a right-aligned header |

**Anti-pattern.** Centring numbers. Centred digits align on nothing, so the column
cannot be scanned for magnitude.

### R6 — Minimum column widths

**Rule.** Every column declares a minimum. Defaults: 64px for a numeric column, 96px
for a short text column, 160px for a name, 40px for a checkbox or icon column, 88px for
a row-actions column. Use `table-layout: fixed` with explicit widths, or `min-width` on
the cells, and let the table scroll horizontally rather than collapsing.

**Why.** `table-layout: auto` with eight columns at 400px gives you a 12px-wide column
containing a vertical stack of single characters.

**Anti-pattern.** Hiding columns silently below `md`. If a column is dropped at a
breakpoint, say so and provide a way to see it (row expansion or a column picker).

### R7 — Column resize and reorder

**Rule.** Only build these if the archetype needs them (`data-tool`, `internal-admin`
— see `references/purpose.md` §3). If you do:

- The resize grip is 8px wide with `cursor: col-resize` and a 44px-tall hit area, and
  has a keyboard equivalent: focus the header, `Shift+ArrowLeft/Right` resizes by 16px.
- Resizing does not re-sort. Grabbing the grip must not fire the header's sort button —
  guard with the 4px movement threshold from T7.
- Widths and order persist per user per table, and there is a `Reset columns` control.
- Reorder needs the drag alternative from §8 P8 (`Move left` / `Move right` in the
  header menu).

**Anti-pattern.** Drag-to-reorder with no keyboard path (2.5.7 Dragging Movements).

### R8 — Pagination vs infinite scroll vs virtualization

Decide by row count and task, not by preference.

| Total rows | Task | Pattern |
|---|---|---|
| ≤ 100 | anything | render all rows; client-side sort and filter; no pagination |
| 100 – 1 000 | find, compare, act | **pagination**, page size 25 / 50 / 100, server-side sort; page number in the URL (F3) |
| > 1 000 | find a specific row | pagination + search. Do not make the user scroll to find things |
| > 1 000 | scan/compare across many rows | **virtualization** + the mandatory full-dataset search from T10 + a jump-to-row control |
| unbounded, chronological, no end state | browse a feed | infinite scroll with a **`Load more` button** as well, and a fixed footer for the links that would otherwise be unreachable |

Infinite scroll is forbidden when the page has a footer the user needs, when the user
must be able to return to a position (use pagination + URL), or when a total count
matters. Every infinite list still needs the `n of m` from F7 and must announce each
appended batch once via `role="status"` (`20 more loaded, 60 of 340`).

### R9 — Bulk selection and the action bar

**Rule.**
- A header checkbox selects the visible page and goes **indeterminate** for a subset.
- After a page-select, offer the explicit escalation: `All 25 on this page selected.
  Select all 340?` Never let one click silently select 340 rows.
- The action bar is **persistent** (sticky at the bottom of the region, or replacing the
  toolbar), states the count (`3 selected`), and has a `Clear selection` control.
- Selection survives sorting and paging within the session; it is **cleared** by a
  filter change, and the clearing is announced.
- Destructive bulk actions name the number and the noun in the button and in the
  confirm: `Delete 3 invoices`, never `Delete`.

```html
<div role="region" aria-label="Bulk actions" class="action-bar">
  <span role="status">3 selected</span>
  <button type="button">Export 3</button>
  <button type="button" class="btn-danger">Delete 3 invoices…</button>
  <button type="button" class="btn-ghost">Clear selection</button>
</div>
```

**Anti-pattern.** An action bar that overlays the last table row. Add
`padding-block-end` equal to the bar's height on the scroll container.

### R10 — List semantics and per-row tab stops

**Rule.** A table is `<table>` with `<th scope>`; a list is `<ul>`/`<li>`. One tab stop
per row, not one per cell: put the tab stop on the primary link, and make secondary
actions reachable by `ArrowRight`/`ArrowLeft` inside the row, or accept one extra stop
for the `⋯` menu. For a grid where every cell is interactive use `role="grid"` and the
full two-dimensional arrow model (`references/interaction.md`).

**Anti-pattern.** `<div class="table">` with `<div class="row">`. Screen readers lose
row/column position and the "row 12 of 340, column 3" announcement disappears. If you
must use divs, add `role="table" / "row" / "columnheader" / "cell"` to all of them —
partial application is worse than none.

---

## 6. Forms

Full validation and multi-step protocol in `references/forms.md`. The affordances:

### O1 — A real `<label>` for every input

**Rule.** `<label for>` or a wrapping `<label>`. A placeholder is not a label
(3.3.2). An `aria-label` is acceptable only where a visible label genuinely cannot
exist (a search field with an adjacent icon, a table cell input) — and then the visible
text, if any, must be contained in the accessible name (2.5.3 Label in Name).

```html
<!-- WRONG — the label vanishes on first keystroke; fails at 200% zoom and for AT -->
<input placeholder="Email address" />

<!-- RIGHT — placeholder shows the format, label states the field -->
<label for="email">Email address</label>
<input id="email" type="email" inputmode="email" autocomplete="email"
       placeholder="you@example.com" />
```

**Anti-pattern.** A floating label that animates into the placeholder position and
renders at 11px with `text-subtle` — that is a 2.5:1 label. If you float it, the resting
label must clear 4.5:1.

### O2 — Error timing

| Moment | Validate | Reason |
|---|---|---|
| On keystroke | **only** to *clear* an existing error, and for live constraints the user asked for (password strength, character count) | Validating while typing marks `a@` invalid before the user reaches `.com` |
| On blur | the field just left | The user finished; correcting now is cheap |
| On submit | every field | The last field never blurred |
| After a failed submit | on keystroke, per field | Re-showing an error the user is actively fixing is noise |

Move focus to the first invalid field on failed submit, and mark it
`aria-invalid="true"` with `aria-describedby` pointing at the message.

```html
<input id="port" aria-invalid="true" aria-describedby="port-err" />
<p id="port-err" class="err">Enter a number between 1 and 65535. You entered 70000.</p>
```

`aria-describedby` is the reliable association; `aria-errormessage` is correct per ARIA
but is not consistently supported — do not rely on it alone.

### O3 — Error copy states the fix

**Rule.** Every message contains: what is wrong, what is required, and — where it
helps — what was received. Never "Invalid input", "Error", "Something went wrong", or a
bare regex.

| Wrong | Right |
|---|---|
| `Invalid email` | `Email needs an @ and a domain, like you@example.com` |
| `Password too weak` | `Use at least 12 characters. You have 8.` |
| `Invalid date` | `Use YYYY-MM-DD, for example 2026-07-28` |
| `Field required` | `Enter the project name` |
| `Something went wrong` | `Could not save: the project name is already taken. Try another name.` |

### O4 — Required marking

**Rule.** Mark the **required** fields. When most fields are required, mark the
*optional* ones instead. Pick one convention per form and state it in one line above
the form. The marker is text or a glyph plus the `required` attribute — a red asterisk
alone conveys the requirement by colour and shape only (1.4.1).

```html
<label for="name">Project name <span class="req" aria-hidden="true">*</span></label>
<input id="name" required aria-required="true" />
<!-- and once above the form: --> <p class="hint">* Required</p>
```

### O5 — Submit disables and narrates

**Rule.** On submit: keep the button's width fixed, swap in the reserved 16px spinner
slot, change the label to a present participle (`Saving…`), set `aria-disabled="true"`
rather than `disabled`, and guard the handler against double submission.

**Why `aria-disabled`.** A truly `disabled` button loses focus, which drops the keyboard
user out of the form at the exact moment the status message appears — and a `disabled`
element cannot be the target of the announcement.

**Anti-pattern.** Disabling submit until the form is valid. The user cannot find out
what is wrong: nothing has been validated because nothing has blurred. Keep submit
enabled, validate on submit, focus the first error.

### O6 — Never lose input

**Rule.** A failed submit re-renders with **every** value intact, including file
selections named in text (`invoice.pdf — reselect to change`) and multi-step answers.
Passwords may be cleared only if a policy requires it, and then say so. WCAG 2.2
**3.3.7 Redundant Entry**: do not ask for the same information twice in one process.

**Anti-pattern.** A server-rendered form that returns a fresh empty form with an error
banner on top.

### O7 — Mobile keyboard attributes

Get these right and the mobile experience improves more than any visual change.

| Field | `type` | `inputmode` | `autocomplete` |
|---|---|---|---|
| Email | `email` | `email` | `email` |
| Phone | `tel` | `tel` | `tel` |
| Quantity, port, PIN | `text` | `numeric` | — |
| Price | `text` | `decimal` | — |
| Card number | `text` | `numeric` | `cc-number` |
| One-time code | `text` | `numeric` | `one-time-code` |
| Search | `search` | `search` | `off` |
| URL | `url` | `url` | `url` |
| Name | `text` | — | `given-name` / `family-name` / `name` |
| Street | `text` | — | `address-line1` |
| Postal code | `text` | — | `postal-code` |
| New password | `password` | — | `new-password` |
| Current password | `password` | — | `current-password` |

Add `enterkeyhint="search" | "send" | "next" | "done"` so the Enter key is labelled
correctly. Use `type="text" inputmode="numeric"` rather than `type="number"` for codes
and identifiers: `type="number"` adds a spinner, silently drops leading zeros, and
scroll-wheel over the field changes the value. `autocomplete` is also WCAG **1.3.5
Identify Input Purpose**.

### O8 — Inline vs summary errors

**Rule.**
- ≤ 6 fields on one screen: inline only, focus the first invalid field.
- > 6 fields, multi-column, or multi-step: inline **and** a summary at the top —
  `role="alert"`, a heading (`3 problems to fix`), and one in-page link per error that
  moves focus to the field.
- Multi-step: the step indicator marks which steps contain errors.

**Anti-pattern.** A summary with no links, so the user reads "Postal code is invalid"
and then scrolls a 40-field form hunting for it.

### O9 — Unsaved changes on navigate

Same guard as V3, applied to route changes and tab switches inside the app. See V3 for
the dirty-check implementation and the three-button confirm.

---

## 7. Feedback, time and undo

### U1 — The two latency thresholds

`references/states.md` §5 owns the full table. The two numbers to hold: show nothing
under **150ms**; use skeletons past **1s**; once shown, keep an indicator for at least
**300ms**. Past **10s** show progress and a working Cancel.

### U2 — Skeletons match the final layout

**Rule.** Same row height, same row count as the page size, same column widths, same
avatar diameter, same number of text lines. Fill: static `surface-sunken` at
`radius sm` (4px). Any pulse is a style-system decision and must be suppressed under
`prefers-reduced-motion: reduce`.

**Anti-pattern.** Three grey rounded rectangles standing in for a 7-column table. The
layout visibly re-flows when data arrives, which is the shift U3 exists to prevent.

### U3 — Reserve the space

**Rule.** `width`/`height` or `aspect-ratio` on every image and embed. Fixed slots for
banners, badges, validation messages, and counts. `min-height` on regions whose content
arrives late. Target: zero visible movement between skeleton, empty, error and content.

```css
.avatar { width: 32px; height: 32px; }            /* attributes too, on the <img> */
.field-error { min-height: 20px; }                /* the message slot always exists */
.hero-img { aspect-ratio: 16 / 9; width: 100%; }
```

**Anti-pattern.** Inserting the error message into the flow, pushing the submit button
down 20px — right as the user clicks it, so the click lands on the field below.

### U4 — Toast vs inline vs banner

| | **Inline** | **Toast** | **Banner** |
|---|---|---|---|
| Use for | field errors; the result of an action on a specific object | confirmation of a completed action; undo | page/account-level conditions: offline, degraded, trial ending, read-only mode |
| Position | adjacent to the thing | bottom-start on desktop, top on mobile (below the notch) | top of the content region, in a reserved slot |
| Duration | until fixed | **4000ms**; **10000ms** if it carries Undo; never auto-dismiss an error | until the condition ends or the user dismisses |
| Announcement | `aria-describedby` on the field | `role="status"` (success), `role="alert"` (failure) | `role="status"`, or `role="alert"` if it appeared in response to an action |
| Dismiss | n/a | pause on hover/focus; a ✕; Escape while focused | ✕ with a real label, if dismissible |
| Max on screen | n/a | **3**, then queue | 1 |

**Rules that hold across all three.** Never use a toast for anything the user must act
on — it disappears, and on a 4s timer a screen-reader user may never reach the button.
Never use a toast for a validation error; put it at the field. Never stack toasts
infinitely; queue past 3.

### U5 — Undo beats confirm

**Rule.** Default to **do it now, offer Undo for 10 seconds** in a toast, plus a
durable route (trash, activity log, version history) after the toast expires.

Confirm is **required** only for this closed list:

1. Irreversible with no recovery window (a hard delete with no trash).
2. Visible to other people the instant it happens (send, publish, message, invite,
   comment).
3. Costs money or consumes quota.
4. Changes access, permissions, keys, or security posture.
5. Bulk operations over **20** items, or over any number when they cannot be undone
   individually.
6. Legally or contractually binding.

When confirming: title names the object and the action (`Delete invoice INV-2291?`),
the body says what becomes unrecoverable and what does not, the primary button repeats
the verb + count (`Delete invoice`), Cancel is focused, and backdrop click is disabled
(V1, V3). For type 1 and 4, require typing the object's name to enable the button —
and only there; anywhere else it is friction the user learns to type past.

**Never both silent and permanent.** An action that is neither confirmed, undoable,
nor logged is a bug regardless of how small it looks.

**Anti-pattern.** A confirm dialog on every row delete in a list where deletes are
common. Users click through it without reading within a day, so it stops being a
safeguard while still costing a click. Undo would have actually protected them.

### U6 — `aria-live`: what to announce, and what not to

| Situation | Channel |
|---|---|
| Async success (`Saved`, `Copied`) | `role="status"` (implicit `aria-live="polite"`) |
| Async failure, submission blocked | `role="alert"` (implicit `assertive`) |
| Result count after search settles | `role="status"`, once, debounced with the query |
| Progress on a long task | `role="status"`, throttled to every 10% or 5s |
| Content batch appended | `role="status"`: `20 more loaded, 60 of 340` |
| Anything the user just typed | **nothing** |
| Hover, focus moves, decorative motion | **nothing** |
| A message that already received focus | **nothing** — it is read by the focus move; announcing again double-speaks |

**Rule.** The live region must exist in the DOM **before** the text is inserted, empty.
Inserting a node that already has `role="status"` and text often announces nothing,
because the region was not being observed when the text arrived.

```html
<!-- rendered on mount, empty -->
<div role="status" class="sr-only" id="live-polite"></div>
```

**Anti-pattern.** `aria-live="assertive"` on a search-results container. Every
keystroke interrupts the screen reader mid-word and the user cannot hear what they are
typing.

### U7 — Optimistic updates say when they fail

**Rule.** An optimistic change that fails must revert the value, explain **in place**
(not only in a toast), and keep the user's intent for one-click retry. Detail and the
worked example are in `references/states.md` §7.

---

## 8. Input, pointer and platform

### P1 — 44×44 hit targets without visual bulk

**Rule.** Touch targets are **≥ 44×44px**. This is the house rule and it is stricter
than WCAG AA, which requires 24×24 (2.5.8 Target Size (Minimum)); 44px matches 2.5.5
(AAA) and both major platform guidelines. Adjacent targets keep ≥ 8px of separation.

Two ways to reach it. Use padding when the visual box can grow; use the pseudo-element
when it cannot (a 32px icon button in a `compact` table row):

```css
/* (a) padding — the visual box is the hit box */
.btn { min-height: 44px; padding: 12px 16px; }

/* (b) pseudo-element expansion — 32px visual box, 44px hit area */
.icon-btn { position: relative; width: 32px; height: 32px; }
.icon-btn::after { content: ""; position: absolute; inset: -6px; }
```

The `::after` box must not be given a background, and the parent must not have
`overflow: hidden`. Related: the density table in `references/purpose.md` §5 declares
`compact` (32px controls) pointer-only for exactly this reason.

**Anti-pattern.** A 16px `✕` on a chip. Reachable with a mouse, a coin-flip with a
thumb, and the miss deletes the wrong filter.

### P2 — No hover-only affordances

**Rule.** Nothing is available only on hover. Hover may *reveal* something that is also
reachable by focus, by an always-visible control, or by a tap. Information (a full
value, a definition, a status reason) is never hover-only, because touch has no hover.

Test: `@media (hover: none)` — everything still reachable? Then unplug the mouse and
Tab — still reachable?

WCAG **1.4.13 Content on Hover or Focus** additionally requires that any hover-revealed
content be dismissible with Escape, hoverable (the pointer can move onto it without it
vanishing), and persistent until dismissed or the trigger loses hover/focus.

**Anti-pattern.** A tooltip as the only carrier of a truncated value (T5) or of an
icon-only button's meaning.

### P3 — `:focus-visible` is styled and never removed

**Rule.** Exactly one focus style for the whole app, from tokens: 2px solid
`focus-ring`, `outline-offset: 2px`, at **≥ 3:1** against both the adjacent background
and the component (1.4.11, 2.4.7). `outline: none` never appears without a replacement
in the same rule.

```css
:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
  border-radius: inherit;
}
/* on an accent-filled button, the ring needs the surface behind it to read */
.btn-primary:focus-visible { outline-color: var(--focus-ring); box-shadow: 0 0 0 4px var(--surface); }
```

Use `:focus-visible` (not `:focus`) so a mouse click on a button does not leave a ring —
but keep `:focus` styling for text inputs, where the caret alone is too subtle. This is
the most common accessibility failure in generated UI; `scripts/audit_ui.py` fails the
build on a bare `outline: none`.

### P4 — `prefers-reduced-motion`

**Rule.** One global guard, plus removal of any parallax, auto-playing carousel,
looping pulse, or large-area transform. Reduce to opacity-only or none — do not merely
shorten. Motion tokens: instant 0, fast 120ms, base 180ms, slow 240ms; nothing over
300ms (`references/motion.md`).

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important; animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important; scroll-behavior: auto !important;
  }
}
```

### P5 — `prefers-color-scheme`

**Rule.** Both themes are generated from one token set (`references/tokens.md`), both
pass contrast, and a user override persists. Default to the OS preference; do not force
dark on a `swiss-utility` or `warm-editorial` product because dark looked better in a
screenshot.

```css
:root { color-scheme: light dark; }   /* fixes native scrollbars, form controls, canvas */
```

`color-scheme` is what makes the browser's own widgets, the caret, and the default
scrollbar match — without it a dark theme has a white scrollbar.

### P6 — 200% zoom and reflow

**Rule.** Usable at 200% text zoom (1.4.4) with no loss of content or function, and
reflowable to a 320px-wide viewport with no two-dimensional scrolling (1.4.10 — 400%
zoom at 1280px is the same requirement). Consequences: size containers in `rem` for
type, avoid fixed `height` on anything containing text (`min-height` instead), and never
`overflow: hidden` on a container whose text can grow.

Check both axes: 320px wide **and** 2560px wide (cap the measure — see
`references/typography.md` — do not stretch a paragraph to 2400px).

### P7 — Safe areas and viewport units

**Rule.** On mobile, pad fixed bottom bars and full-height sheets with the safe-area
insets, and use `100dvh` rather than `100vh` so the dynamic browser chrome does not
crop the content.

```html
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
```

```css
.bottom-bar { padding-block-end: max(12px, env(safe-area-inset-bottom)); }
.sheet      { max-height: 90dvh; }
```

**Anti-pattern.** `100vh` on an iOS sheet: the last 60px, usually the primary button,
sits under the browser toolbar.

### P8 — Drag always has a keyboard alternative

**Rule.** Every drag interaction (reorder, resize, kanban move, slider, file drop) has
a single-pointer and keyboard route — WCAG 2.2 **2.5.7 Dragging Movements**.

| Drag interaction | Required alternative |
|---|---|
| Reorder a list | `Move up` / `Move down` in each row's `⋯` menu, **or** Space to pick up → arrows to move → Space to drop → Escape to cancel, with each move announced |
| Move between columns | a `Move to…` menu naming the destinations |
| Resize a pane or column | arrow keys on the focused grip, 16px per press |
| File drop zone | a real `<input type="file">` button — always, drop zone or not |
| Slider | `<input type="range">`, or arrows/Home/End with `aria-valuenow`/`valuetext` |

**Anti-pattern.** A kanban board where moving a card is drag-only. Nobody with a
tremor, a trackball, or a keyboard can use it.

### P9 — Autofocus: exactly when

| Autofocus | Situation |
|---|---|
| **Yes** | the in-menu filter field (M2); a single-purpose page whose only job is one field (login, a dedicated search page); a modal whose sole content is one input; the first field of a wizard step the user just advanced into |
| **No** | any page with content above the field (focus scrolls the page and hides the heading); mobile, where the keyboard covers 40% of the screen and the context with it; a destructive confirm — focus `Cancel`; any field below the fold |

For a modal, focus the dialog container (`tabindex="-1"`) rather than the first input
when the dialog has explanatory text the user needs to read first — otherwise a screen
reader starts at the input and the user never hears the warning.

### P10 — Right-click where a context menu is expected

**Rule.** Leave the browser context menu alone, with three exceptions: a file/tree
explorer, a canvas or node editor, and a data grid where power users expect one. When
you do override it, every item must also be available from an always-visible `⋯`
button, and the menu must open from the keyboard via **Shift+F10** and the
`ContextMenu` key. Never suppress `contextmenu` to "protect" content.

```ts
el.addEventListener('contextmenu', (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY); });
el.addEventListener('keydown', (e) => {
  if (e.key === 'ContextMenu' || (e.shiftKey && e.key === 'F10')) { e.preventDefault(); openMenuAtFocus(); }
});
```

### P11 — Pointer, keyboard and IME details that break things

- **Do not act on `keydown` for text input if an IME is composing.** Check
  `event.isComposing` before treating Enter as submit; otherwise Japanese and Chinese
  users submit the form while choosing characters.
- **Buttons activate on `keyup` for Space and `keydown` for Enter** — use a real
  `<button>` and this is free. A `div` with `onClick` gets neither (`audit_ui.py` flags
  it).
- **Never a positive `tabindex`.** `tabindex="1"` puts the element before everything
  else on the page in the tab order (2.4.3). Only `0` and `-1`.
- **`cursor: pointer` on buttons and links only.** Not on cards, not on `<td>`; a
  pointer cursor over non-clickable text is a false affordance. Text gets
  `cursor: text`, disabled gets `cursor: not-allowed`.
- **Middle-click and Ctrl+click must open a new tab** on anything that navigates —
  which requires a real `<a href>`, not `onClick={() => navigate()}`.
- **Sticky hover on touch.** After a tap, `:hover` styles can persist on mobile. Wrap
  hover rules in `@media (hover: hover)`.

---

## 9. Printable checklist

Paste into the PR description. Every line gets `[x]` or `[n/a] — reason`. An unchecked
line blocks Gate 3.

```markdown
### Gate 3 — affordances   (T text · V views · M menus · F filters · R tables · O forms · U feedback · P platform)
- [ ] T1  `user-select: none` only on named chrome classes — no container, no `*`; `::selection` styled ≥4.5:1 in both themes
- [ ] T3  copy button on every ID/code/hash/key/log line, named ("Copy request ID"), feedback ≤150ms in a sibling `role="status"`
- [ ] T4  the button's own label never changes; clipboard fallback = execCommand → select-in-place + "Press Ctrl+C"; no silent catch
- [ ] T5  truncation in CSS not JS; full value on hover AND focus; still selectable and copyable; `min-width: 0` on flex children
- [ ] T6  number columns `tabular-nums` + right-aligned; atomic values `user-select: all`; code/logs `white-space: pre-wrap`
- [ ] T7  row click suppressed when the pointer moved >4px or a selection exists — not "fixed" with `user-select: none`
- [ ] T10 Ctrl+F intact, or virtualization ships a full-dataset search with n-of-m; `hidden="until-found"` for collapsed regions
- [ ] V1  labelled close top-right (32px box, 44×44 hit) + Escape + footer Cancel; no bare `✕` glyph, no `<div onclick>`
- [ ] V2  Escape closes the topmost overlay only (one shared stack); an inner popup absorbs the first press
- [ ] V3  dirty overlay: backdrop dismiss disabled; 3-option confirm (Keep editing focused / Discard / Save); dirty = diff vs initial
- [ ] V4  focus moved in on open, background `inert`, returned to the trigger on close (fallback: a `tabindex="-1"` heading)
- [ ] V5  scroll locked with `scrollbar-gutter: stable`, zero horizontal shift; `scroll-padding-block-start` = sticky header (2.4.11)
- [ ] V6  modal / drawer / popover picked from the V6 table; drawer → bottom sheet ≤90dvh below 640px
- [ ] V8  non-overlay views too (detail pane, inspector, impersonation banner) have a labelled dismiss, not "click the row again"
- [ ] M1  group headers `role="group"`+`aria-labelledby`, non-focusable, non-selectable, 11px uppercase `text-subtle`, 8px top pad
- [ ] M2  filter field when >10 options: autofocused, arrows forwarded to the list, selected item pinned, "No X match …" + Clear
- [ ] M3  keyboard table implemented in full: arrows / Home / End / PageUp-Down / type-ahead (1s) / Enter / Escape-restores / Tab-commits
- [ ] M4  selected marked by a check in a reserved 16px slot, distinct from the keyboard-active row; trigger shows the chosen value
- [ ] M5  multi-select: checkboxes, menu stays open, count in the trigger, select-all `indeterminate`, no re-sorting while open
- [ ] M7  flips and shifts at viewport edges; `max-height: min(320px, 100vh - 96px)`; `scrollIntoView({block:'nearest'})`
- [ ] M8  native `<select>` unless a row in the M8 table justifies custom; custom menus render to the top layer, not inside `overflow: hidden`
- [ ] F1  active filters as chips with counts and labelled remove buttons; one Clear all; overflow capped at 2 rows with "+N more"
- [ ] F3  filters / query / sort / page / view in the URL; no secrets, no scroll or accordion state; `pushState` only on commit
- [ ] F4  search debounce 250–300ms, min 2 chars, stale responses discarded, previous results kept with `aria-busy`
- [ ] F5  filtered-empty ≠ first-run empty: names the query and filters, offers Clear, suggests the nearest non-empty set
- [ ] F6  `aria-sort` on exactly one column, header is a `<button>`, sortability discoverable; count reads "12 of 340"
- [ ] F8  filter change scrolls the results region to top (not the page); back restores offset and focused row
- [ ] R1  sticky header with opaque background; sticky first column when horizontal scroll exists; corner cell on top
- [ ] R2  hover ≠ selected; selected also carries a bar and a checkbox; zebra OR row borders, never both
- [ ] R4  row actions reachable by keyboard and touch — `visibility` + `:focus-within` + an always-visible `⋯`, never `opacity: 0`
- [ ] R5  text left, numbers right, dates one fixed format, headers match their cells; every column has a min width
- [ ] R8  pagination / infinite / virtualization chosen by the R8 row-count rule; batches announced once
- [ ] R9  bulk bar persistent with count and Clear; "select all 340" is an explicit second step; real `<table>`/`<ul>` semantics
- [ ] O1  real `<label>` everywhere; placeholder is not a label; floating labels clear 4.5:1 at rest
- [ ] O2  errors on blur and on submit, cleared on keystroke; focus the first invalid field; `aria-invalid` + `aria-describedby`
- [ ] O3  every message names the constraint and the fix — no "Invalid input"; required marked in text as well as colour
- [ ] O5  submit keeps its width, says "Saving…", uses `aria-disabled`, guards double submit; never disabled-until-valid
- [ ] O6  no input lost on failure (3.3.7); `type`/`inputmode`/`autocomplete`/`enterkeyhint` per the O7 table
- [ ] O8  >6 fields: inline errors plus a linked `role="alert"` summary; unsaved-changes guard on route change
- [ ] U1  nothing <150ms, skeleton >1s matching the real layout, 300ms minimum visible, progress + working Cancel >10s
- [ ] U3  space reserved: image dimensions, error slots, `min-height` regions — zero shift between skeleton, empty, error, content
- [ ] U4  toast / inline / banner per the U4 table; toast 4s, 10s with Undo; errors never toast-only; max 3 stacked
- [ ] U5  undo by default; confirm only for the six listed cases; nothing both silent and permanent
- [ ] U6  live regions pre-rendered empty; polite vs assertive correct; keystrokes and focus moves not announced
- [ ] P1  ≥44×44 targets ≥8px apart; pseudo-element expansion where the visual box must stay 32px
- [ ] P2  nothing hover-only (1.4.13 dismissible / hoverable / persistent); `:focus-visible` styled ≥3:1, no bare `outline: none`
- [ ] P4  `prefers-reduced-motion` guard; `color-scheme: light dark`; both themes pass contrast; no motion over 300ms
- [ ] P6  usable at 200% zoom, 320px→2560px, no fixed heights around text; `viewport-fit=cover`, safe-area padding, `dvh` not `vh`
- [ ] P8  every drag has a keyboard alternative (2.5.7); autofocus only in the P9 "yes" cases
- [ ] P11 no positive `tabindex`; `isComposing` checked before Enter; real `<a href>` for navigation; `cursor: pointer` on controls only
- [ ] `python scripts/audit_ui.py <path>` and `python scripts/tokens.py contrast --tokens assets/tokens/<theme>.json` both exit 0
```
