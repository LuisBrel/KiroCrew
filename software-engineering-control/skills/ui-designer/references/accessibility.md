# Accessibility — WCAG 2.2 AA as concrete requirements

This file owns the accessibility contract: which success criteria actually bite in
application UI, the native-element-first rule, accessible names, live regions, the
screen-reader model, motion and timing limits, forced-colours mode, and the manual test
pass. It loads in Mode G (audit) alongside `scripts/audit_ui.py`, and in Modes D and E
whenever a component needs a name, a role, or an announcement. Contrast *numbers* live in
`references/tokens.md` §3 and are verified by `scripts/tokens.py contrast`; this file
covers everything contrast checking cannot see.

---

## 1. The frame

| Principle | What it means for a UI author |
|---|---|
| **Perceivable** | Every piece of information survives losing one channel: no sight, no colour vision, no sound, 200% text, forced colours. |
| **Operable** | Every action is reachable and completable with a keyboard alone, with a 44px finger, with a tremor, and with no time limit. |
| **Understandable** | Labels say what a control does before it is used; errors say how to fix them; nothing changes under the user without their input. |
| **Robust** | The name, role, state and value of every control are exposed in markup, so assistive tech the author never tested still works. |

**AA is a floor, not a goal.** A screen can pass every criterion below and still be
unusable: a 4.51:1 grey on grey, a focus ring you have to hunt for, a form that announces
"edit blank" nine times, a table you can enter but cannot leave. Conformance is the
minimum the law asks for; `references/affordances.md` is the bar this desk actually ships
at. Conversely, do not treat a criterion as optional because the screen "feels fine" —
you are not the user it protects.

**The six checks that catch most real defects.** Run these before anything else; in
practice they find more than the other twenty criteria combined.

1. **Tab through the whole screen.** Can you reach every control, in the order you read
   them, and get back out of everything you entered?
2. **Watch the focus ring.** Is it visible on every stop, on every background, never
   removed, never hidden behind a sticky header?
3. **Name every control.** Would each stop announce something a stranger could act on —
   not "button", not "link", not "graphic 3f8a"?
4. **Real `<label>` on every input.** Placeholder is not a label; a `<div>` is not a
   button; a heading-styled `<div>` is not a heading.
5. **Contrast on the token pairs, both modes** — `python scripts/tokens.py contrast --tokens <file>`.
6. **320px wide at 200% text.** Does anything overlap, clip, or need horizontal scrolling?

---

## 2. The criteria that bite in app UI

Ordered by WCAG number. "Audit" = does `scripts/audit_ui.py` catch it mechanically. A
blank there means **no script will ever tell you** — it is on the manual pass in §8.

| SC | Requires (plain) | Implementation | Verify | Audit |
|---|---|---|---|---|
| 1.1.1 Non-text Content | Every image, icon and chart has a text equivalent; decoration is marked as decoration | `alt` on every `<img>`; `alt=""` for decorative; accessible name on icon-only buttons; §4 | Turn off images; read the page | `A11Y001` `A11Y002` |
| 1.3.1 Info and Relationships | Structure that is visual is also in the markup | `<h1>`–`<h6>`, `<ul>`, `<table>` + `<th scope>`, `<fieldset>`/`<legend>`, `<label for>` | Screen-reader elements list; §6 | `SEM003` `SEM004` `A11Y004` |
| 1.4.3 Contrast (Minimum) | Body text 4.5:1, large text 3:1 | Semantic tokens only — `references/tokens.md` §3 | `tokens.py contrast` | partly (`TOKEN001` finds the literals) |
| 1.4.4 Resize Text | 200% text with no loss of content or function | `rem` for font sizes, no fixed heights on text containers, no `maximum-scale` | Browser zoom 200% | `ROBUST002` `ROBUST003` |
| 1.4.10 Reflow | No 2-D scrolling at 320px equivalent | Single-column below 640px, `flex-wrap`, `min-width: 0`, tables scroll horizontally in a labelled region | 1280px window at 400% zoom | `ROBUST004` |
| 1.4.11 Non-text Contrast | UI boundaries, icons, focus indicators 3:1 | `border`, `border-strong`, `focus-ring` tokens | `tokens.py contrast` | partly |
| 1.4.13 Content on Hover or Focus | Hover/focus popups are dismissable, hoverable, persistent | Escape dismisses; pointer can travel into the tooltip; it does not vanish on a timer | Hover a tooltip, press Escape, then move the mouse onto it | |
| 2.1.1 Keyboard | Everything operable by keyboard | Native `<button>`/`<a href>`/`<input>`; never a bare `<div onClick>` | Unplug the mouse | `SEM001` `SEM002` `FOCUS004` |
| 2.1.2 No Keyboard Trap | You can always Tab back out | Trap focus **only** in a modal, and only with Escape available; `inert` on the background | Tab 30 times; can you leave? | |
| 2.4.3 Focus Order | Focus order matches meaning | DOM order = reading order; never positive `tabindex`; beware CSS `order`/`row-reverse` | Tab and watch | `FOCUS002` |
| 2.4.4 Link Purpose (In Context) | Link text says where it goes | "Read the 2026 pricing change" not "click here"/"learn more" | Read links out of context | `A11Y005` |
| 2.4.6 Headings and Labels | Headings and labels describe | One `<h1>`, no skipped levels, labels are nouns for the data wanted | Elements list, headings only | `SEM003` |
| 2.4.7 Focus Visible | A visible focus indicator | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` on `:focus-visible` | Tab on every surface incl. dark and accent fills | `FOCUS001` `FOCUS003` |
| 2.4.11 Focus Not Obscured | The focused control is not hidden by sticky chrome | `scroll-margin-top` equal to the sticky header height on focusable rows | Tab into a long table under a sticky header | |
| 2.5.8 Target Size (Minimum) | 24×24 minimum; this desk requires **44×44** | Pad the hit area or use an inset pseudo-element; never grow the visual control | Measure in devtools | |
| 3.2.2 On Input | Changing a control does not change context unannounced | No auto-submit on select change, no focus jump on typing, no auto-advance between fields | Change every select and radio | |
| 3.3.1 Error Identification | Errors are identified in text | `aria-invalid="true"` + `aria-describedby` pointing at the message; text, not just a red border | Submit an empty form | partly (`CONTENT001`) |
| 3.3.2 Labels or Instructions | Inputs have labels and format hints | `<label for>`; format hint in persistent help text, not the placeholder | Read every field with no styling | `A11Y003` `A11Y004` |
| 3.3.3 Error Suggestion | Say how to fix it | "Use the format 2026-07-28" not "Invalid date" | Read every error string | `CONTENT001` |
| 4.1.2 Name, Role, Value | Every control exposes name, role, state, value | Native elements; `aria-expanded`/`aria-checked`/`aria-selected` kept in sync | Accessibility tree in devtools | `A11Y002` `A11Y006` `A11Y007` `SEM001` |
| 4.1.3 Status Messages | Status changes are announced without moving focus | `role="status"` / `role="alert"` region present before the text arrives; §5 | Screen reader on the save flow | `STATE003` |

Two notes so you do not cite the wrong thing: **4.1.1 Parsing was removed in WCAG 2.2** —
do not report duplicate IDs as a 4.1.1 failure (report them as a real bug, because
`aria-labelledby` and `<label for>` resolve to the first match). And 44×44 comes from
platform guidelines and the AAA target-size criterion, not from AA — AA asks for 24×24.
Ship 44.

---

## 3. Semantic HTML first

Every native element below is a package of role, keyboard behaviour, state and focus that
you would otherwise have to build and maintain by hand. Use the element.

| Element | You get for free | What you write instead if you use a `<div>` |
|---|---|---|
| `<button>` | role, Enter + Space activation, focusability, `disabled`, form submit | `role="button"` `tabindex="0"` + keydown for Enter *and* Space + preventDefault on Space scroll + `aria-disabled` + pointer-cancel handling |
| `<a href>` | link role, Enter, middle-click, right-click menu, status bar, drag, visited | `role="link"` + keydown + no new-tab, no copy-link, no visited state |
| `<input type="checkbox">` | checkbox role, Space, checked state, `indeterminate` | `role="checkbox"` + `aria-checked` tri-state + Space handler |
| `<input type="radio">` + `name` | radio group role, arrow-key cycling, one-tab-stop grouping | `role="radiogroup"`/`radio` + full arrow/Home/End model + roving `tabindex` |
| `<select>` | listbox, type-ahead, arrows, Home/End, native mobile picker | ~200 lines: menu, positioning, virtual focus, `aria-activedescendant` |
| `<label for>` | click-to-focus, name computation, larger hit area | `aria-labelledby` + a click handler that focuses the input |
| `<fieldset>` + `<legend>` | group name announced with each control | `role="group"` + `aria-labelledby` |
| `<table>`/`<th scope>` | table nav mode, row/column header announcement | `role="table"`/`row`/`columnheader`/`cell` on every node, and it still navigates worse |
| `<h1>`–`<h6>` | jump-by-heading navigation, outline | `role="heading"` + `aria-level` on each |
| `<ul>`/`<ol>`/`<li>` | "list, 12 items", item position | `role="list"`/`listitem` (and `list-style:none` silently strips list semantics in Safari) |
| `<dialog>` + `.showModal()` | top layer, backdrop, Escape, focus containment, background inert | manual focus trap, scroll lock, `inert`, Escape handler, z-index fight |
| `<details>`/`<summary>` | disclosure role, expanded state, Enter/Space, find-in-page | `aria-expanded` + button + panel wiring |
| `<nav>` `<main>` `<header>` `<footer>` `<aside>` | landmarks for jump navigation | `role="navigation"` etc. on each `<div>` |
| `<progress>` / `<output>` | value announcement; `<output>` is a live region by default | `role="progressbar"` + `aria-valuenow`/`min`/`max` kept in sync |

**The first rule of ARIA: do not use ARIA.** If a native element does the job, using it is
always more correct, because ARIA changes only what is *announced* — it adds no behaviour,
no keyboard handling, and no focusability. A wrong role is worse than no role: no role at
least degrades to "text", while a wrong one actively lies.

```html
<!-- WRONG -->
<div role="button" onclick="save()">Save</div>
<div role="tablist"><div role="tab">Overview</div><div role="tab">Billing</div></div>
<a href="#" role="button" aria-label="Delete" onclick="del()">Delete invoice</a>
```
*Diagnosis, one per line: (1) announces "Save, button" and does nothing on Enter or Space
— not focusable either, so a keyboard user never reaches it. (2) promises the arrow-key
tab model, delivers none of it; the screen reader now says "tab, 1 of 2" while Left/Right
do nothing, which is worse than plain links. (3) `aria-label="Delete"` overrides the
visible "Delete invoice", so voice control ("click Delete invoice") fails 2.5.3, and
`href="#"` navigates to the top of the page on Enter.*

```html
<!-- RIGHT -->
<button type="button" onclick="save()">Save</button>
<!-- tabs: use links + a real roving-tabindex implementation, or none of the role -->
<nav aria-label="Account sections">
  <a href="/overview" aria-current="page">Overview</a>
  <a href="/billing">Billing</a>
</nav>
<button type="button" onclick="del()">Delete invoice</button>
```

Where ARIA *is* correct: naming (`aria-label`, `aria-labelledby`), describing
(`aria-describedby`), state on a native control that has no native equivalent
(`aria-expanded`, `aria-pressed`, `aria-current`, `aria-invalid`, `aria-busy`), live
regions (§5), and relationships (`aria-controls`, `aria-owns`) — always **in addition to**
a native element, never instead of one.

---

## 4. Accessible names

A control's name is computed by walking a fixed precedence list and stopping at the first
non-empty result. Know the order; most naming bugs are a lower rung being masked by a
higher one you forgot you wrote.

| # | Source | Notes |
|---|---|---|
| 1 | `aria-labelledby` | All referenced IDs, concatenated in reference order. Wins over everything, including visible text |
| 2 | `aria-label` | Wins over visible text. This is the trap below |
| 3 | Native markup | `<label for>` or a wrapping `<label>`; `alt`; `<legend>`; `<caption>`; `value` on `<input type="button">`; `<figcaption>` |
| 4 | Subtree text | Only for roles that take name-from-content: button, link, heading, option, tab, menuitem, cell, checkbox, radio, switch. **Not** `<div>`, `<span>`, `<p>`, `<section>`, or a text input |
| 5 | `title` | Fallback only. Never appears on touch, rarely on keyboard focus. Not a label |
| 6 | `placeholder` | Browser-dependent last resort on inputs. Treat as no name |

**Icon-only controls.** Two techniques, both correct; pick per case.

```html
<!-- RIGHT: aria-label, when no text should be visible -->
<button type="button" aria-label="Close dialog">
  <svg aria-hidden="true" focusable="false" width="16" height="16">…</svg>
</button>

<!-- RIGHT: visually-hidden text, when the string should be translatable with the copy -->
<button type="button">
  <svg aria-hidden="true" focusable="false" width="16" height="16">…</svg>
  <span class="visually-hidden">Close dialog</span>
</button>

<!-- WRONG -->
<button type="button" title="Close"><svg><title>x</title>…</svg></button>
```
*Diagnosis: `title` is rung 5 and never surfaces for a touch or keyboard user; the SVG is
missing `aria-hidden`, so its `<title>` leaks into the name and some browsers announce
"x" twice; and "Close" alone does not say what closes.*

**The `aria-label`-overrides-visible-text trap.** `aria-label` does not add to the name, it
*replaces* it. So `<button aria-label="Submit">Save changes</button>` announces "Submit",
which means a voice-control user saying "click Save changes" gets nothing (2.5.3 Label in
Name). Rule: **if the control has visible text, do not put `aria-label` on it.** If the
visible text is too terse ("Edit" in row 4 of a table), extend it rather than replace it:

```html
<!-- RIGHT: visible text stays, the row context is appended -->
<button type="button">Edit<span class="visually-hidden"> — invoice INV-2291</span></button>
<!-- also RIGHT: aria-labelledby that includes the visible label first -->
<button type="button" id="e4" aria-labelledby="e4 r4-name">Edit</button>
```

**Images, three cases and no fourth.**

| Case | Markup | Rule |
|---|---|---|
| Decorative (texture, divider, redundant icon next to a label) | `<img alt="" …>` or `<svg aria-hidden="true" focusable="false">` | `alt` must be **present and empty**. A missing `alt` makes the screen reader read the filename |
| Informative (screenshot, photo carrying content, status icon with no adjacent text) | `alt` describes the information, not the picture | No "image of", no "graphic". Under ~150 characters |
| Functional (image inside a link or button) | `alt` describes the **action or destination** | `<a href="/home"><img alt="Home" …></a>`, not `alt="company logo"` |

Complex images — a chart, a diagram, a table rendered as a picture — take a short `alt`
naming what it is plus the takeaway, and the data itself somewhere real: a visible caption,
an adjacent `<table>`, or a text summary referenced with `aria-describedby`. "Chart" is
not an `alt`; "Revenue by month, 2026: rose from 1.2M in January to 3.4M in June" is.

**Text inputs.** Always a real `<label for>`. If the design has no room for a visible
label, the label goes in a visually-hidden span — it does not become a placeholder, and it
does not become `aria-label` unless the field genuinely has no visible text anywhere
(a search box whose only affordance is a magnifier icon).

---

## 5. Live regions

A live region announces a change without moving focus. It works only if the **container
exists in the DOM before the text is inserted** — creating the element and its text in the
same tick announces nothing in most screen readers.

| | `role="status"` | `role="alert"` |
|---|---|---|
| Implied `aria-live` | `polite` | `assertive` |
| Implied `aria-atomic` | `true` | `true` |
| Behaviour | Queued; waits for the user to stop | Interrupts mid-word |
| Use for | Result counts, save confirmations, copy-to-clipboard, filter applied, async completion, "3 of 40 uploaded" | Validation summary on a failed submit, session expiring, connection lost, destructive-action failure |

**Announce these:** the number of results after a search or filter change; "Saved" /
"Changes discarded"; validation errors after a submit attempt; completion or failure of
anything asynchronous the user is waiting on; a step change in a multi-step flow;
progress at coarse intervals (every 10%, not every frame).

**Do not announce these:** anything the user just typed; hover states; every keystroke of
a live-filtering input (debounce to ~500ms and announce the count once); decorative
transitions; a value that is already inside the focused control; anything on page load —
an `alert` that fires at load is read over the page title. And never put a live region
around a large container: `aria-atomic="true"` on a whole table means every re-render reads
the entire table.

```html
<!-- RIGHT: region present at first paint, empty; JS writes text into it -->
<p role="status" class="visually-hidden" id="ann"></p>
<div role="alert" id="formErrors"></div>
```

```js
// WRONG — the element and its text arrive together; most SRs say nothing
document.body.insertAdjacentHTML('beforeend', '<p role="status">Saved</p>');

// RIGHT
document.getElementById('ann').textContent = '12 results';
```

**Re-announcing identical text.** A live region fires on *change*. Setting `"Saved"` twice
in a row announces once. Two reliable fixes, in order of preference:

```js
// 1. Clear, then set on the next frame pair.
const el = document.getElementById('ann');
el.textContent = '';
requestAnimationFrame(() => requestAnimationFrame(() => { el.textContent = 'Saved'; }));

// 2. Alternate between two identical regions, writing to them in turn.
```
Do **not** append an incrementing number or a stray character — some screen readers read
it aloud ("Saved 4"). In React, the equivalent of fix 1 is to render `''` then the message
in a following effect; changing the element's `key` remounts it and breaks the region.

---

## 6. The screen-reader mental model

A screen-reader user is reading a linearised, one-dimensional version of the page through
a ~40-character window. Three navigation modes, and your markup decides how well each works:

1. **Browse / virtual-cursor mode.** Arrow keys walk every node in DOM order, including
   text that is not focusable. This is where reading order, `alt` text and hidden
   duplicates show up. Layout that reorders visually (CSS `order`, `grid-row`,
   `flex-direction: row-reverse`) does not reorder here — the two diverge silently.
2. **Focus / forms mode.** Tab moves between interactive elements only. This is the mode
   your keyboard test exercises. Space, arrows and typing are consumed by the control.
3. **Jump-by-type.** A rotor or elements list: all headings, all landmarks, all links, all
   form fields, all tables. This is how a returning user actually navigates — not by
   reading top to bottom.

**Consequence: headings and landmarks ARE the navigation.** A page whose only heading is
its title forces mode 1 through everything. So:

- Exactly **one `<h1>`** per page, and it names the page — not the product.
- **No skipped levels.** `<h2>` then `<h4>` reads as a missing section. If a heading looks
  too big, change the type token, not the level (`references/tokens.md` §6).
- Every major region gets a landmark: one `<main>`, `<nav>` (labelled with `aria-label` if
  there are two), `<header>`, `<footer>`, `<aside>`, and `<section aria-labelledby>` for a
  named panel. An unlabelled `<section>` is not a landmark and adds nothing.
- A **skip link** as the first focusable element: `<a href="#main" class="skip-link">Skip
  to content</a>`, visually hidden until focused, targeting `<main id="main" tabindex="-1">`.
- Nothing important is hidden from mode 3: `aria-hidden="true"` on a container hides
  everything inside it, focusable children included. `audit_ui.py` `A11Y006`.

**The visually-hidden class — use exactly this.**

```css
.visually-hidden {
  position: absolute;
  width: 1px; height: 1px;
  margin: -1px; padding: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}
/* Reveal on focus for skip links */
.skip-link:focus-visible {
  position: static; width: auto; height: auto;
  margin: 0; overflow: visible; clip-path: none;
}
```
*Never `display: none`, `visibility: hidden`, or `hidden` — those remove the text from the
accessibility tree entirely, which is the opposite of the intent. Never `width: 0;
height: 0` — some screen readers skip zero-area boxes, hence 1px. Never `text-indent:
-9999px` — it creates a 9999px scrollable overflow in RTL. Never `font-size: 0` — it can
collapse the announcement. `white-space: nowrap` is load-bearing: without it a long string
wraps inside a 1px box and some engines drop it.*

---

## 7. Motion and timing

**`prefers-reduced-motion: reduce` is a vestibular-disorder accommodation, not a
preference for less polish.** Remove *movement*; keep *feedback*.

| Remove | Keep |
|---|---|
| Parallax, scroll-jacking, `scroll-behavior: smooth` | Instant scroll to the same position |
| Translate or scale entrances over ~8px / ~5% | Opacity crossfade, ≤ 120ms |
| Bounce, spring, overshoot, elastic easing | `--ease-enter` / `--ease-exit` at 0ms |
| Looping and infinite animation (`audit_ui.py` `MOTION004`) | A static or text progress indicator |
| Auto-advancing carousels and marquees | The same content, paged by a button |
| Animated route/page transitions | The new view, immediately |

The token mechanism: `references/tokens.md` §9 collapses `--duration-fast/base/slow` to
`0ms` inside the media query. **Collapse durations; do not delete the transition** — a
deleted rule means some components never apply their end state at all.

```css
/* RIGHT */
@media (prefers-reduced-motion: reduce) {
  :root { --duration-fast: 0ms; --duration-base: 0ms; --duration-slow: 0ms; }
  *, *::before, *::after { animation-iteration-count: 1 !important; }
}
/* WRONG */
@media (prefers-reduced-motion: reduce) { * { animation: none !important;
                                              transition: none !important; } }
```
*Diagnosis: the WRONG block kills `transition` wholesale, so any component that relies on
`transitionend` to unmount a panel leaves the panel on screen forever; and `animation:
none` on a spinner removes the only signal that work is in progress.*

**Timing limits.**

- Anything that moves, blinks or scrolls automatically, lasts **over 5 seconds**, and sits
  alongside other content needs a visible pause/stop/hide control. A 3-second entrance
  animation is fine; a looping hero video is not.
- **No flashing above 3 flashes per second**, in any region. This is a seizure risk, not a
  taste question. If a loading state strobes because renders are fast, throttle the render.
- **Any time limit is adjustable**: turn it off, extend it to 10× the default, or warn at
  least 20 seconds before expiry with a one-action extension. A session timeout that logs
  the user out mid-form and discards their input is the canonical failure. Exceptions are
  narrow: real-time events and limits over 20 hours.
- **Never convey information by colour or shape alone** (this is the criterion most often
  broken by a "clean" design). A red border with no message, a green dot with no label, a
  chart with a colour-only legend, a required field marked only by a red asterisk with no
  key. Pair colour with an icon, a word, a pattern, or a direct label —
  `references/tokens.md` §3 and `references/content.md`.

---

## 8. Testing

### The 20-minute manual pass, in this order

| # | Check | Minutes | Pass condition |
|---|---|---|---|
| 1 | **Keyboard only.** Hands off the mouse. Tab, Shift+Tab, Enter, Space, arrows, Escape through the primary flow | 5 | Every control reachable; order matches reading order; focus visible at every stop; every overlay opens, traps, and closes on Escape returning focus to its trigger; no dead end |
| 2 | **200% browser zoom** | 2 | No clipping, no overlap, no scrollbar inside a text block, all controls still reachable |
| 3 | **400% zoom in a 1280px window** (≈320px reflow) | 2 | Single column, no horizontal scroll except inside an intentionally scrollable table/code block |
| 4 | **Screen reader on the primary flow** — NVDA on Windows, VoiceOver on macOS/iOS, TalkBack on Android, Orca on Linux | 6 | Every stop announces name + role + state; no filenames read; no duplicate announcements; the async result is announced |
| 5 | **Contrast** — `python scripts/tokens.py contrast --tokens <file>`, then eyeball hover, disabled, selected and placeholder | 2 | Exit 0; state pairs checked, not just default |
| 6 | **Reduced motion** — OS setting on, reload | 1 | Nothing translates or loops; everything still reaches its end state |
| 7 | **Forced colours** — Windows Contrast Themes, or Chrome/Edge devtools `forced-colors: active` | 2 | §9's six checks |

Do them in this order because each one finds a class of defect that makes the next cheaper
to run: a screen-reader pass over markup with unreachable controls just re-finds step 1.

### What automation gets, and what it never gets

`scripts/audit_ui.py` and browser-extension checkers together catch roughly **30–40%** of
real accessibility defects — the mechanical ones, and only those.

| Automation catches | Automation cannot ever catch |
|---|---|
| Missing `alt`, missing labels, removed outlines, positive `tabindex`, `aria-hidden` on focusable nodes, invalid ARIA names, div-as-button, skipped heading levels, faked lists, hard-coded colours, off-scale spacing, layout-property animation, missing reduced-motion guard | Whether the `alt` text is *correct*; whether focus order matches meaning; whether the focus ring is *findable*; whether a name describes the action; whether an error says how to fix it; whether a keyboard trap exists; whether an announcement fires at the right moment; whether a colour-only signal has a text pair; whether reflow at 320px is *usable*; whether the reading order in a CSS-reordered grid still makes sense |

So: a green automated report is the start of the manual pass, never the end of it. Two
specific ways a clean report hides a broken screen — `alt="image"` on all 40 images passes
`A11Y001`, and a focus ring styled `outline: 2px solid transparent` passes `FOCUS001`.

---

## 9. Forced-colours mode

Windows Contrast Themes (and `@media (forced-colors: active)`) replace your palette with
the user's small system palette. `color`, `background-color`, `border-color` and
`outline-color` are forced; `box-shadow` and `text-shadow` are **dropped**. Six things
break, with the fix for each.

| # | What breaks | Why | Fix |
|---|---|---|---|
| 1 | Anything distinguished only by `background-color` — selected row, active tab, primary vs secondary button | All backgrounds collapse to the same system colour | Add a `border`, an underline, a checkmark, or `Highlight`/`HighlightText` inside the media query |
| 2 | Separation done with `box-shadow` — dropdowns, modals, cards, and focus rings implemented as a shadow | Shadows are removed entirely | 1px `border` on every overlay; focus ring as `outline`, which survives |
| 3 | Icons as `background-image`, or SVG with a hard-coded `fill` | The image keeps its own colours against a forced background; contrast becomes accidental | Inline SVG with `fill="currentColor"` / `stroke="currentColor"` |
| 4 | Custom checkboxes, radios, toggles drawn from divs and background colours | The checked state is a background colour, so checked and unchecked look identical | Use the native input, or add a glyph/`border` that is not colour-dependent |
| 5 | A semi-transparent modal scrim | Transparency is lost; the dialog reads as inline content | 1px `border` plus `surface-raised` on the dialog; do not rely on the scrim to define the edge |
| 6 | Charts and multi-series data viz | Every series forces to the same colour | `forced-color-adjust: none` on the plot area **plus** direct labels or patterns, so it still works if the author palette is unreadable |

```css
/* RIGHT: opt into the system palette where you need a specific role */
@media (forced-colors: active) {
  .card, .menu, .dialog { border: 1px solid CanvasText; }
  .row[aria-selected="true"] { background: Highlight; color: HighlightText; }
  :focus-visible { outline-color: Highlight; }
  [disabled], [aria-disabled="true"] { color: GrayText; }
}
```
`forced-color-adjust: none` is an opt-**out** of the user's accommodation. Use it only
where colour is the content (a chart, a colour picker, a brand swatch), and re-specify
readable colours by hand when you do.

---

## 10. Pre-ship checklist — 25 items, ordered by how often they fail

Tick every line. An unticked line is a known defect, not an open question.

1. `:focus-visible` styled on every interactive element as `outline: 2px solid
   var(--color-focus-ring); outline-offset: 2px`; no bare `outline: none` anywhere.
2. Every input has a real `<label for>` (or a visually-hidden one). No placeholder-as-label.
3. Every icon-only control has an accessible name that says the action.
4. Every `<img>` has an `alt`; decorative ones have `alt=""`; decorative SVG has
   `aria-hidden="true" focusable="false"`.
5. No `<div onClick>` — native `<button>` / `<a href>` everywhere.
6. Every error message says how to fix it, sits next to its field, and is wired with
   `aria-invalid` + `aria-describedby`.
7. `python scripts/tokens.py contrast --tokens <file>` exits 0, light **and** dark.
8. Nothing is conveyed by colour alone: every status colour carries an icon or a word.
9. Tab order matches reading order; no positive `tabindex`.
10. Every overlay: focus moves in on open, is contained while open, Escape closes, focus
    returns to the trigger.
11. One `<h1>`; no skipped heading levels; headings are not chosen for size.
12. `<main>`, `<nav>`, `<header>`, `<footer>` present; a skip link is the first tab stop.
13. Async results announced through a `role="status"` region that existed before the text.
14. Errors on submit announced through a `role="alert"` region.
15. Reduced motion respected by collapsing durations to 0ms, not by deleting transitions.
16. Touch targets ≥ 44×44 px, including in `compact` density.
17. 200% text zoom: nothing clips, nothing overlaps; no `maximum-scale` in the viewport meta.
18. 320px reflow: single column, no horizontal scroll outside a labelled scroll region.
19. Disabled state is not opacity alone — it has a colour and a cursor, and stays ≥ 3:1
    where it carries meaning (`audit_ui.py` `STATE001`).
20. Text truncated with an ellipsis exposes the full value on hover **and** focus, and
    stays selectable.
21. Hover/focus popups are dismissable with Escape, hoverable, and do not disappear on a
    timer.
22. No auto-submit, no focus jump, no auto-advance on input.
23. `aria-expanded` / `aria-checked` / `aria-selected` / `aria-current` reflect real state.
24. Forced-colours pass: §9's six checks.
25. `python scripts/audit_ui.py <dir>` exits 0, and the manual pass in §8 has actually been
    run — not reasoned about.
