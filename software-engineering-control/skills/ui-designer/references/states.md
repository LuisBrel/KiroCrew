# States — Gate 2

This file owns **Gate 2 (state matrix complete)**: every interactive element state,
every view state, the precedence rules for when they combine, loading thresholds,
and the fill-in matrix that is the gate's artifact. It is loaded whenever a
component or view is specified, built, or critiqued — Modes C, D, E, F and G in
`SKILL.md`. Token names come from `references/tokens.md`; the per-component
matrices live in `references/components/`; the artifact you fill lives at
`assets/templates/component-spec.md`.

---

## 1. Why this gate exists

A demo is the happy path rendered once: data present, network instant, nothing
clicked twice, no name longer than "Acme Corp". A product is the same screen with
ten more branches wired up — the zero-row case, the 12 000-row case, the request
that failed, the button pressed while the last press was still in flight — and
users spend a surprising share of their time in exactly those branches. Every
state you do not specify still ships; it just ships as whatever the framework
does by default, which is usually nothing.

**The gate:** a component is not done until every row of the two matrices in §6
is filled with a token name or the literal word `n/a` plus a reason. An empty
cell fails Gate 2. `n/a` with no reason also fails.

---

## 2. Element states

Ten states. Every interactive element declares all ten. Most components use
`n/a` for three or four of them — that is fine, but it must be written down,
because "n/a" and "forgot" look identical in shipped code.

### 2.1 The control classes

Visual deltas are defined per control class so you never invent a value. Pick the
class, read the row. `accent-700`/`neutral-100` style names are ramp steps from
`references/tokens.md` §3; the semantic aliases are the sixteen names in
`references/tokens.md` §2.

| Class | default | hover | active/pressed | selected |
|---|---|---|---|---|
| **Filled primary** | bg `accent`, fg `accent-text`, `border` transparent | bg `accent-hover` | bg `accent-700`, no transform | n/a |
| **Outline secondary** | bg `surface`, fg `text`, 1px `border` | bg `neutral-100`, border → `border-strong` | bg `neutral-200` | bg `accent-50`, border → `accent`, fg `accent-700` |
| **Ghost tertiary** | bg transparent, fg `text-muted` | bg `neutral-100`, fg `text` | bg `neutral-200` | bg `accent-50`, fg `accent-700` |
| **Danger filled** | bg `danger`, fg `accent-text` | bg `danger-600` | bg `danger-700` | n/a |
| **Text input** | bg `surface`, fg `text`, 1px `border` | border → `border-strong` | n/a (caret only) | n/a |
| **List/table row** | bg `surface`, fg `text` | bg `neutral-50` | bg `neutral-100` | bg `accent-50` + inset 2px `accent` bar on the leading edge |
| **Nav item** | bg transparent, fg `text-muted` | bg `neutral-100`, fg `text` | bg `neutral-200` | bg `accent-50`, fg `accent-700`, `aria-current="page"` |

Dark theme uses the same aliases; the ramp inverts (`neutral-100` → `neutral-800`,
`accent-50` → `accent-950`). Do not write two sets of components.

Two naming traps: `accent-text` is the foreground that sits *on* `accent` (near
white in most themes) — it is not "text that is accent-colored". For accent
*coloured* text on a neutral surface use `accent-700`, which clears 4.5:1 on
`surface`. And `accent-hover` is a single token, not a rule; pressed has no alias,
so it is `accent-700` by convention.

### 2.2 The ten states

#### default
- **Definition.** Resting, enabled, not focused, not pointed at.
- **Changes.** Nothing — this is the baseline every other row is a delta from.
- **Must not change.** n/a.
- **A11y.** Accessible name present and identical to the visible label (2.5.3
  Label in Name). Role correct: a thing that activates is `<button>`, a thing
  that navigates is `<a href>`.
- **Common mistake.** Naming a control from its icon only. An icon button needs
  `aria-label` *and* a tooltip; the tooltip alone is not a name.

#### hover
- **Definition.** Pointer over the target. Pointer devices only — never the sole
  route to information or an action (1.4.13, and `references/affordances.md` §7).
- **Changes.** One background step per §2.1. Optionally `border` → `border-strong`.
  Transition `background-color 120ms ease-out` (motion `fast`).
- **Must not change.** Width, height, padding, `font-size`, `font-weight`,
  `transform`, position. No `translateY(-1px)` lift on rows or cards — it desyncs
  from the pointer and shifts neighbours in a grid.
- **A11y.** Anything revealed on hover must also appear on `:focus-visible`, must
  be dismissible with Escape, and must stay visible while the pointer is over it
  (1.4.13 Content on Hover or Focus).
- **Common mistake.** Adding a border on hover, which grows the box by 2px and
  jumps every element after it.

```css
/* WRONG — box grows 2px on hover; the row below jumps */
.card:hover { border: 1px solid var(--border-strong); }

/* RIGHT — the border exists at rest, only its colour changes */
.card       { border: 1px solid transparent; transition: border-color 120ms ease-out; }
.card:hover { border-color: var(--border-strong); }
```

#### active / pressed
- **Definition.** Held down (`:active`), or latched on for a toggle
  (`aria-pressed="true"`).
- **Changes.** Momentary: background one step darker than hover per §2.1.
  Duration `instant` (0ms) going in — a pressed state that fades in feels
  broken. Latched toggles use the **selected** treatment, not `:active`.
- **Must not change.** Size. `transform: scale(0.98)` is permitted only on
  filled buttons, never on rows, cards, inputs, or anything containing text the
  user is reading, and it must be inside a `prefers-reduced-motion` guard.
- **A11y.** Latched toggles set `aria-pressed="true|false"`; a segmented control
  uses `role="radiogroup"` with `aria-checked`. `:active` itself is not exposed
  to assistive tech and does not need an attribute.
- **Common mistake.** Confusing pressed (momentary) with selected (persistent),
  so the toggle looks identical whether it is on or the pointer is merely down.

#### focus-visible
- **Definition.** The element has keyboard focus and the browser has decided a
  visible indicator is warranted. Style `:focus-visible`, never bare `:focus`
  (which fires on mouse clicks too and looks like a bug).
- **Changes.** `outline: 2px solid var(--focus-ring); outline-offset: 2px;`
  Nothing else. The ring is drawn **on top of every other state**, including
  disabled and error.
- **Must not change.** Anything. `outline` is outside the box model, so it costs
  no layout. On a tight container add `scrollbar-gutter: stable` or 2px of
  padding so the ring is not clipped (2.4.11 Focus Not Obscured).
- **A11y.** 2.4.7 Focus Visible; the ring needs 3:1 against the adjacent
  background (1.4.11). On a dark surface where `focus-ring` alone is faint, add a
  second contrasting ring: `box-shadow: 0 0 0 4px var(--surface)`.
- **Common mistake.** `outline: none` with no replacement. This is the single
  most common accessibility failure in generated UI and `scripts/audit_ui.py`
  fails the build on it.

```css
/* WRONG — keyboard users lose the caret entirely */
button:focus { outline: none; }

/* RIGHT */
button:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
```

#### disabled
- **Definition.** The control exists but cannot be activated *right now*. If it
  can never be activated by this user, do not render it disabled — render the
  permission-denied state (§4.3) or omit it.
- **Changes.** bg `surface-sunken`, fg `text-subtle`, border `border`,
  `cursor: not-allowed`. No hover, no active. Icons inherit `text-subtle`.
- **Must not change.** Size, position, label text. Never use `opacity` — it
  multiplies through children, dims the focus ring and any error text with them,
  and makes contrast unpredictable per theme.
- **A11y.** Two options, and the choice matters:
  - `disabled` (native attribute) — removed from tab order, fires no events, not
    submitted with the form. Use for controls whose reason is already obvious.
  - `aria-disabled="true"` — stays focusable and discoverable, so the user can
    reach it and read why. You must then block activation in the handler yourself.
    **Default to `aria-disabled` for submit buttons and anything whose block
    reason is off-screen.** WCAG 2.2 exempts inactive controls from 1.4.3 and
    1.4.11, but still target 3:1 so the label is legible.
- **Common mistake.** A disabled submit button with no stated reason. The user
  cannot tab to it, gets no tooltip (natively disabled elements swallow pointer
  events in several browsers), and has no way to learn what is missing.

```tsx
/* WRONG — unreachable by keyboard, no reason given, tooltip never fires */
<button disabled title="Fill in all required fields">Save</button>

/* RIGHT — focusable, explains itself, activation blocked in the handler */
<button aria-disabled={!valid} aria-describedby="save-blocked"
        onClick={e => { if (!valid) { e.preventDefault(); focusFirstError(); } else save(); }}>
  Save
</button>
<p id="save-blocked" className="text-text-muted">Add a billing address to save.</p>
```

#### loading
- **Definition.** An action started from this element is in flight.
- **Changes.** Keep the label. Fill a pre-reserved 16px leading icon slot with
  the indicator. Optionally swap the label to the present participle of the verb
  (`Save` → `Saving…`) **only if you reserved the wider string's width**.
  Suppress hover and active. Do not change background.
- **Must not change.** Width or height. Replacing a label with a spinner
  collapses the button and moves everything beside it.
- **A11y.** `aria-disabled="true"` on the trigger (keeps focus where the user
  left it), and progress announced from a `role="status"` region — not from the
  button's own name, which would make the announcement fight the label. Put
  `aria-busy="true"` on the *region whose content is being replaced* (table body,
  card, list), not on the button. 4.1.3 Status Messages.
- **Common mistake.** Using the native `disabled` attribute during submit: focus
  is on the button, the button leaves the tab order, focus falls to `<body>`, and
  the keyboard user is dumped at the top of the page.

```tsx
/* WRONG — button width collapses from 96px to 36px, row reflows */
<button disabled={busy}>{busy ? <Spinner/> : "Save changes"}</button>

/* RIGHT — fixed icon slot, stable width, focus retained */
<button aria-disabled={busy} className="inline-flex h-11 items-center gap-2 px-4">
  <span className="grid h-4 w-4 place-items-center">{busy && <Spinner aria-hidden="true"/>}</span>
  Save changes
</button>
<p role="status" className="sr-only">{busy ? "Saving changes" : ""}</p>
```

#### error
- **Definition.** This element's current value or last action is invalid or failed.
- **Changes.** border → `danger` at 1px (2px only if the theme's default border
  is 2px — see `references/style-systems.md`), a `danger` message below the
  control, and a `danger` 16px icon in a reserved slot. Background stays
  `surface`. Never colour the input's text `danger` — the user's own typing must
  stay legible as `text`.
- **Must not change.** Position or size of the control. The message occupies a
  **permanently reserved** slot below the field (`min-height: 20px`), so appearing
  and disappearing never moves the next field.
- **A11y.** `aria-invalid="true"` on the control plus
  `aria-describedby="<message id>"`. The message must be text in the DOM, not a
  `title` and not colour alone (1.4.1, 3.3.1). Validation on blur announces
  through `aria-live="polite"`; validation triggered by submit uses
  `role="alert"` on the summary and moves focus to it. 3.3.3 requires the message
  to say how to fix it.
- **Common mistake.** "Invalid input." Name the rule and the fix: "Card number
  must be 16 digits. You entered 15."

#### selected / checked
- **Definition.** Persistent state the user set: a checked box, a chosen radio,
  the current tab, a selected row, an active nav item.
- **Changes.** Per §2.1 selected column, **plus a non-colour marker**: a check
  glyph, a filled dot, or a 2px inset bar. Colour alone fails 1.4.1 and vanishes
  for the ~8% of men with red-green colour vision deficiency.
- **Must not change.** `font-weight`, size, padding. Bolding a selected tab
  widens it and shifts every tab after it. If the design calls for bold-when-
  selected, reserve the bold width.
- **A11y.** Match the attribute to the role: `aria-checked` for
  `checkbox`/`radio`/`switch`/`menuitemcheckbox`, `aria-selected` for
  `option`/`tab`/`row`/`gridcell`, `aria-current="page"` for navigation,
  `aria-pressed` for toggle buttons. Native `<input type="checkbox">` needs none
  of these.
- **Common mistake.** A highlighted row with no check mark, so a screenshot,
  a printout, or a greyscale display carries no selection information.

```css
/* RIGHT — reserve the bold width so the tab does not resize when selected */
.tab::after { content: attr(data-label); font-weight: 600;
              display: block; height: 0; overflow: hidden; visibility: hidden; }
```

#### indeterminate
- **Definition.** A tri-state control whose value is neither on nor off: a parent
  checkbox over a partly-selected list; a sort column with no direction yet; a
  progress bar with unknown total.
- **Changes.** A dash or minus glyph (never an empty box, never a check), bg
  `accent`, fg `accent-text` — the same weight as checked, since the state is
  "some", not "none".
- **Must not change.** The control's size or the row height.
- **A11y.** Native checkbox: set the DOM property `el.indeterminate = true` (there
  is no HTML attribute) — the accessibility tree then reports *mixed*
  automatically, and CSS `:indeterminate` matches. Custom `role="checkbox"`: set
  `aria-checked="mixed"`. Tailwind exposes the `indeterminate:` variant.
- **Common mistake.** No defined click behaviour from mixed. Specify the cycle:
  **mixed → all checked → all unchecked → all checked.** Mixed is never a state
  the user can return to by clicking.

#### read-only
- **Definition.** Real data the user may read, select, and copy but not edit.
  Distinct from disabled: disabled means "not applicable now", read-only means
  "yours to read, not to change".
- **Changes.** bg `surface-sunken`, fg **`text`** (not `text-subtle` — this is
  live data), border `border`, no hover, no focus-within emphasis. Caret visible
  on focus, text selectable, copy button where the value is an ID or a key.
- **Must not change.** Size or label position.
- **A11y.** Native `readonly` attribute: focusable, selectable, **submitted with
  the form**, maps to the read-only accessibility state automatically. For custom
  widgets use `aria-readonly="true"`. CSS `:read-only` matches.
- **Common mistake.** Using `disabled` for read-only fields. The value drops out
  of the form payload, leaves the tab order, cannot be copied, and renders at
  disabled contrast, so users retype data they can see on screen (3.3.7
  Redundant Entry).

### 2.3 Precedence when states combine

Rank order for **visual treatment**. The highest-ranked active state owns the
background and foreground; lower ones contribute nothing to those two properties.

```text
1  disabled          highest — owns bg + fg
2  loading / busy
3  read-only
4  error             owns the border, never the bg
5  selected / checked / indeterminate
6  active / pressed
7  hover
8  default           lowest
```

**Focus-visible is orthogonal and is never suppressed.** It draws its outline on
top of all eight, including disabled, including error. There is no combination in
which the focus ring is hidden.

| Combination | Resolution |
|---|---|
| disabled + hover | Disabled only. No background change, no tooltip that depends on hover, `cursor: not-allowed`. |
| disabled + focus-visible | Both. Only reachable when `aria-disabled` is used; ring must clear 3:1 against `surface-sunken`. |
| disabled + selected | Disabled bg/fg **plus** the selection marker at `text-subtle`. Never drop the marker — the semantics are still true and `aria-checked` still says so. |
| disabled + error | Do not disable a control that has an error; the user cannot fix it. During a whole-form submit, keep error borders and messages at full `danger` while the fields go `aria-disabled`. |
| loading + hover | Loading. Hover suppressed so the control does not look clickable. |
| loading + active | Loading. Second and later presses are swallowed by the handler, not just visually. |
| loading + focus-visible | Both. Focus stays exactly where it was. |
| loading + error | Never simultaneous. Clear the previous error at request start; render the new one only after the request settles. |
| error + focus-visible | Both. `danger` border inside, `focus-ring` outline outside at `outline-offset: 2px` so the two do not merge into one ambiguous band. |
| error + hover | Both. Hover background still applies; the `danger` border wins the border. |
| selected + hover | Both. Hover moves the background one step *from the selected background* (`accent-50` → `accent-100`), not back to the neutral hover. |
| selected + error | Both. Common in multi-select forms where one chosen item is invalid. |
| read-only + hover | No hover unless the element still does something (copy, expand). If nothing happens on click, nothing changes on hover. |
| indeterminate + disabled | Disabled bg/fg, dash glyph retained at `text-subtle`, `aria-checked="mixed"` unchanged. |

---

## 3. View states

Twelve states per view or per data-bearing region. `SKILL.md` Gate 2 enumerates
eleven; the twelfth — **empty (permission denied)** — is broken out here because
its copy and its available action differ from every other empty (§4.3).

The column that gets skipped is the third one. **An error state with no retry is
a dead end**, and a dead end is a support ticket. Every row below has an exit.

| # | View state | Occurs when | The user must be able to, from here | Copy pattern | Layout stability |
|---|---|---|---|---|---|
| 1 | **empty (first-run)** | Request succeeded, zero rows, no filters applied, user has write access | Create the first item; learn what the thing is for | `No {plural} yet` / one sentence of purpose / primary button `{Verb} {singular}` | Region holds its normal `min-height`; the page does not become shorter than the loading skeleton |
| 2 | **empty (filtered)** | Request succeeded, zero rows, at least one filter or search term active | See which filters are applied and clear them individually or all at once | `No {plural} match these filters` / `0 of {total}` / chips for each active filter / `Clear all filters` | Filter bar stays in place and stays interactive; it is never inside the swapped region |
| 3 | **loading (first paint)** | No cached data exists for this region | Read the page chrome, use navigation, cancel by leaving | No prose. Skeleton only. If over 10s, add `Still loading {thing}…` | Skeleton geometry equals final geometry: same row height, same column widths, same card count as the page size |
| 4 | **loading (refresh)** | Data already on screen is being revalidated | Keep reading and interacting with the stale data | 2px `accent` progress bar at the top edge of the region, or `Updated {HH:MM}` going muted. Never a blocking overlay | Nothing is removed or dimmed; stale rows stay in place; new rows append without scroll jump |
| 5 | **partial** | Some sub-requests succeeded, others failed | Use what loaded; retry only the failed part | `{N} of {M} sections loaded.` + inline `Retry` scoped to each failed block | Failed blocks keep their reserved height and show the inline error inside it |
| 6 | **error (retryable)** | Network failure, timeout, 5xx, 429 | Retry without losing input or scroll position; copy the error code | `Couldn't load {thing}.` / one clause of cause / `Try again` / `Code {id}` (selectable, with a copy button) | Occupies the same box the content would have; the surrounding layout does not resize |
| 7 | **error (permanent)** | 404, 403 on a resource, validation of a saved record, deleted item | Take the one path that exists: go back, change the input, or contact support with the code | `{Thing} no longer exists.` / `It was deleted on {YYYY-MM-DD}.` / `Back to {list}` — **no** `Try again` button | Same as 6. Do not render a retry control that cannot work |
| 8 | **offline** | `navigator.onLine === false`, or N consecutive request failures | Keep reading cached data; see that writes are queued; retry manually | `You're offline. Showing data from {HH:MM}.` / `{N} changes will be sent when you reconnect.` / `Retry now` | Banner lives in a permanently reserved slot in the app shell, not injected above content |
| 9 | **success** | A write settled successfully | Undo it; keep any identifier it produced | `{Thing} {verb-ed}.` + `Undo` where reversible. Result identifiers stay on screen | In-place confirmation on the affected item; if a toast, it is an overlay and shifts nothing |
| 10 | **too much data** | Result set exceeds the render budget (default 100 rows / 500 points) | See the true total; narrow the set; page through; export everything | `Showing {shown} of {total}. Narrow the filters or export all {total}.` | Pagination or virtualization from the start. `tabular-nums` on counts so the number does not jitter as it updates |
| 11 | **content overflow** | A string, label, or cell exceeds its box; 2-line labels; RTL text | Read the full value: hover, focus, or expand — and copy it | Truncate with a real ellipsis. Title attribute is not enough; provide a focusable disclosure | Fixed `min-width` per column; `min-width: 0` on flex children so truncation happens instead of overflow; 2-line clamp with reserved height |
| 12 | **empty (permission denied)** | 403 on the collection, or role lacks read scope | Find out who can grant access, and request it | `You don't have access to {thing}.` / `Ask {owner or role} for the {permission} permission.` / `Request access` | Same box as content; never a redirect that loses the URL the user was trying to reach |

Three cross-cutting rules for all twelve:

1. **One region, one state.** A region is in exactly one of the twelve at a time.
   Two spinners in one area, or a skeleton beside an error, means two components
   are each managing their own state without a shared reducer.
2. **Announce transitions.** Arrival of content, an error, or a success goes into
   a live region: `role="status"` (polite) for loading and success, `role="alert"`
   (assertive) for errors that need action now. 4.1.3 Status Messages.
3. **Never lose input.** A failed submit re-renders the form with every value the
   user typed, the scroll position, and focus in the first invalid field. 3.3.7.

Overflow specifics — the four cases in row 11, with values:

| Case | Requirement |
|---|---|
| Long single-line string | `overflow: hidden; text-overflow: ellipsis; white-space: nowrap;` plus `min-width: 0` on the flex/grid child. Full value on hover **and** `:focus-visible`, dismissible with Escape (1.4.13). |
| Two-line label | `-webkit-line-clamp: 2` with `display: -webkit-box`; reserve `min-height` for two lines so single-line siblings align. |
| RTL | Use logical properties (`margin-inline-start`, `padding-inline-end`, `inset-inline-start`, `text-align: start`). Zero physical `left`/`right` in component CSS. Icons that encode direction (chevrons, arrows) mirror; icons that do not (search, trash) never mirror. |
| 200% text zoom / 320px width | Content reflows without 2-D scrolling (1.4.10 Reflow) and survives 1.4.12 Text Spacing. No fixed pixel heights on anything containing text. |

---

## 4. The four empty states

They look alike in a wireframe and are entirely different products. Choosing the
wrong one is the most common content failure in generated UI.

Discriminator, in order — run it top to bottom:

```text
request failed?              -> §4.4 error, NOT empty
403 / no read scope?         -> §4.3 permission denied
any filter or query active?  -> §4.2 filtered to nothing
otherwise                    -> §4.1 first-run
```

### 4.1 First-run empty — teach, then one action

Contains exactly: a heading, one sentence, **one** primary button, and at most one
secondary text link. No illustration is required; if the style system includes
one, it is decorative and gets `aria-hidden="true"`.

```text
RIGHT
  No invoices yet
  Invoices you create appear here with their payment status.
  [ Create invoice ]   Import from CSV

WRONG
  Nothing to see here!
  [ Get started ]
```
Diagnosis of the wrong version: the heading is a joke instead of a fact, the body
never says what an invoice is for, and `Get started` does not name what it starts.

### 4.2 Filtered to nothing — show the filter and offer to clear it

The filter controls stay mounted and interactive. Show the count against the
total so the user can see the filter is the cause.

```text
RIGHT
  No invoices match these filters
  0 of 1,284 invoices
  Filters:  [ Status: Overdue × ]  [ Client: Acme × ]  [ Date: last 7 days × ]
  [ Clear all filters ]

WRONG
  No invoices yet
  [ Create invoice ]
```
Diagnosis: identical copy to first-run, so the user believes their 1,284 invoices
are gone and the offered action creates a 1,285th instead of removing the filter.

### 4.3 Permission denied — name the permission and the person

Never the generic first-run copy, and never a bare "Access denied". State the
resource, the missing permission by its real name, and who can grant it.

```text
RIGHT
  You don't have access to Billing
  Viewing invoices needs the billing:read permission.
  Workspace owner: dana@example.com
  [ Request access ]   Code PERM-403-BILLING   [copy]

WRONG
  Access denied
  [ Go back ]
```
Diagnosis: the wrong version does not say which permission, who grants it, or how
to ask, so the only path forward is a support ticket. Keep the error code
selectable and copyable per `references/affordances.md` §2.

### 4.4 Error masquerading as empty — the worst of the four

A request that fails and returns `[]` renders as "No items yet". The user then
believes their data is deleted. This is a data-loss-grade bug in the UI layer.

```tsx
/* WRONG — a rejected request and a genuinely empty list are indistinguishable */
const { data } = useQuery(...);
if (!data?.length) return <Empty />;

/* RIGHT — error, then loading, then the two empties, then content */
if (error)            return <ErrorRetryable error={error} onRetry={refetch} />;
if (isLoading)        return <Skeleton rows={pageSize} />;
if (!data.length)     return hasActiveFilters
                        ? <EmptyFiltered filters={filters} onClear={clearAll} />
                        : <EmptyFirstRun onCreate={create} />;
return <List items={data} />;
```

That five-branch order is the required shape for every data-bearing region.
`scripts/audit_ui.py` flags a component that renders an empty state without an
error branch in scope.

---

## 5. Loading strategy by duration

Exact thresholds. Measure from the user's action, not from the request's start.

| Elapsed | Show | Why |
|---|---|---|
| **0 – 150ms** | **Nothing.** Do not mount a spinner you will unmount 40ms later. | Under ~150ms the change reads as instant; a flashed indicator reads as a glitch. |
| **150ms – 1s** | Inline indicator **on the trigger**: the reserved 16px icon slot from §2.6, `aria-disabled="true"`. Nothing else moves. | The user is still looking at the thing they clicked. |
| **1s – 10s** | Skeleton in the destination region, matching the final layout. Trigger indicator stays. | Attention has moved to where the content will land; a spinner over a blank box gives no shape. |
| **> 10s** | Progress (determinate if a total is known, otherwise a labelled indeterminate bar) **plus a working Cancel**. | Past ~10s the user needs an estimate and an exit. |

Rules that apply at every tier:

- **Minimum display time 300ms.** Once an indicator is visible, keep it visible
  for at least 300ms even if the response arrives in 20ms. A 40ms flash is more
  disorienting than a slightly longer wait. Implement as a floor on the *hide*,
  never as a delay on the *show*.
- **Never move focus when content arrives.** Not to the first row, not to the
  heading, not to the container. The one exception: if the element that currently
  has focus is about to be removed from the DOM, move focus to the nearest stable
  ancestor with `tabindex="-1"` *before* removing it — otherwise focus falls to
  `<body>` and the keyboard user restarts at the top of the page.
- **Never shift layout.** The skeleton reserves the real height. Images carry
  `width`/`height` or `aspect-ratio`. Banners live in reserved slots.
  Target: zero visible movement between skeleton and content.
- **Skeleton geometry is copied, not approximated.** Same row height, same number
  of rows as the page size, same column widths, same avatar diameter, same number
  of text lines. Three grey rounded rectangles where a table will appear is not a
  skeleton.
- **Default skeleton fill is static `surface-sunken`** with `radius sm` (4px).
  Whether a looping pulse is permitted at all is decided by the style system —
  see `references/motion.md`. If used, it must be disabled under
  `prefers-reduced-motion: reduce`.
- **Cancel must abort.** A Cancel that only hides the indicator while the write
  continues is worse than no Cancel. Abort the request and restore the previous
  UI state; say which happened.
- **Refresh is not first paint.** If stale data is on screen, tier 3 does not
  apply — you are in view state 4, and the old rows stay put.

```tsx
/* WRONG — spinner mounts for 30ms on a warm cache, then flashes away */
{isFetching && <Spinner />}

/* RIGHT — 150ms before showing, 300ms minimum on screen */
const show = useDelayedFlag(isFetching, { showAfter: 150, minVisible: 300 });
{show && <Skeleton rows={pageSize} />}
```

---

## 6. The state matrix

### 6.1 Template — copy this into the States section of `assets/templates/component-spec.md`

```markdown
### Element states — <component>
| State | Occurs when | Visual delta (tokens only) | Size/position delta | A11y attribute | Announced text |
|---|---|---|---|---|---|
| default          |  |  | baseline |  | — |
| hover            |  |  | none |  | — |
| active/pressed   |  |  | none |  | — |
| focus-visible    |  |  | none |  | — |
| disabled         |  |  | none |  |  |
| loading          |  |  | none |  |  |
| error            |  |  | none |  |  |
| selected/checked |  |  | none |  |  |
| indeterminate    |  |  | none |  |  |
| read-only        |  |  | none |  |  |

### View states — <view or region>
| State | Occurs when | Exit action available | Copy (exact) | Reserved space |
|---|---|---|---|---|
| empty (first-run)      |  |  |  |  |
| empty (filtered)       |  |  |  |  |
| empty (permission)     |  |  |  |  |
| loading (first paint)  |  |  |  |  |
| loading (refresh)      |  |  |  |  |
| partial                |  |  |  |  |
| error (retryable)      |  |  |  |  |
| error (permanent)      |  |  |  |  |
| offline                |  |  |  |  |
| success                |  |  |  |  |
| too much data          |  |  |  |  |
| content overflow       |  |  |  |  |
```

Every cell filled. `n/a` requires a reason in the same cell: `n/a — buttons are
never read-only; use disabled`.

### 6.2 Worked example — primary Button

| State | Occurs when | Visual delta (tokens only) | Size/position delta | A11y attribute | Announced text |
|---|---|---|---|---|---|
| default | Resting, enabled | bg `accent`, fg `accent-text`, `border` 1px transparent, `radius md`, height 44px, px `4` (16px) | baseline | `<button type="submit">` | — |
| hover | Pointer over, not busy, not disabled | bg → `accent-hover`, `120ms ease-out` | none | — | — |
| active/pressed | Pointer down | bg → `accent-700`, `0ms` in | none (no scale) | — | — |
| focus-visible | Keyboard focus | `outline: 2px solid focus-ring; outline-offset: 2px` | none | — | — |
| disabled | Form invalid | bg `surface-sunken`, fg `text-subtle`, border `border`, `cursor: not-allowed`, hover+active suppressed | none | `aria-disabled="true"` + `aria-describedby="save-blocked"` | reason text read on focus |
| loading | Submit in flight | reserved 16px leading slot filled; label `Save changes` unchanged; hover+active suppressed; bg unchanged | none — width fixed by the reserved slot | `aria-disabled="true"`; `aria-busy="true"` on the form region | `role="status"`: `Saving changes` |
| error | Last submit failed | Button returns to default; error renders in the form's reserved message slot, border of the failed field → `danger` | none | `role="alert"` on the summary; `aria-invalid` on fields | `Couldn't save. Card number must be 16 digits.` |
| selected/checked | n/a — a submit button has no persistent on state. A toggle button uses `aria-pressed` and the §2.1 selected row | | | | |
| indeterminate | n/a — no tri-state | | | | |
| read-only | n/a — buttons are never read-only; when the action is unavailable use disabled or omit the button | | | | |

```tsx
/* Colour utilities below come from `scripts/tokens.py emit --format tailwind`. */
<button
  type="submit"
  aria-disabled={busy || !valid}
  className="inline-flex h-11 items-center gap-2 rounded-md border border-transparent
             bg-accent px-4 text-accent-text transition-colors duration-[120ms] ease-out
             hover:bg-accent-hover active:bg-accent-700
             focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2
             focus-visible:outline-focus-ring
             aria-disabled:cursor-not-allowed aria-disabled:border-border
             aria-disabled:bg-surface-sunken aria-disabled:text-text-subtle
             aria-disabled:hover:bg-surface-sunken"
>
  <span className="grid h-4 w-4 place-items-center">{busy && <Spinner aria-hidden="true" />}</span>
  Save changes
</button>
```

### 6.3 Worked example — Data Table

Three interactive elements, then the twelve view states. Row height 44px at
default density; see `references/data-display.md` for density variants.

**Element states**

| State | Row | Sortable column header | Row checkbox |
|---|---|---|---|
| default | bg `surface`, fg `text`, `border` bottom 1px | fg `text-muted`, 600 weight, sort glyph slot reserved 16px, bg `surface-sunken`, sticky top | 20px box, border `border-strong`, bg `surface` |
| hover | bg → `neutral-50`; row actions become visible **and** are already reachable by Tab | bg → `neutral-100`, fg → `text`, inactive sort glyph appears at `text-subtle` | border → `accent` |
| active/pressed | bg → `neutral-100` | bg → `neutral-200` | bg → `accent-50` |
| focus-visible | `outline: 2px solid focus-ring; outline-offset: -2px` (inset, so the ring is not clipped by the scroll container) | same, inset | `outline: 2px solid focus-ring; outline-offset: 2px` |
| disabled | Row not selectable: checkbox `aria-disabled="true"`, fg stays `text` (the data is still readable), `title` reason on the checkbox wrapper | n/a — a column with one sort order is not disabled, it is unsorted | bg `surface-sunken`, border `border`, glyph `text-subtle` |
| loading | Row being saved: reserved 16px trailing slot shows the indicator; values stay at full contrast; row does not move | header stays interactive; `aria-busy="true"` on `<tbody>` | indicator replaces the glyph inside the same 20px box |
| error | Row-level failure: leading 2px inset `danger` bar, message in the row's reserved detail slot, `Retry` inline | n/a | border → `danger`, `aria-invalid="true"` |
| selected/checked | bg `accent-50`, leading 2px inset `accent` bar, `aria-selected="true"` on the `<tr>` | Sorted: fg `text`, glyph solid at `accent`, `aria-sort="ascending"`/`"descending"` | check glyph, bg `accent`, fg `accent-text`, `aria-checked="true"` |
| indeterminate | n/a | n/a — unsorted columns use `aria-sort="none"`, which is a distinct value, not mixed | Header checkbox with some rows selected: dash glyph, bg `accent`; `el.indeterminate = true`; click → select all → clear all |
| read-only | Computed column: fg `text`, bg `surface-sunken` on the cell only, no edit affordance, value still selectable and copyable | n/a | Rendered as a static check glyph at `text-muted`, no input element, `aria-disabled` not used |

**View states**

| State | Occurs when | Exit action available | Copy (exact) | Reserved space |
|---|---|---|---|---|
| empty (first-run) | 0 rows, 0 filters, write access | Create | `No invoices yet` / `Invoices you create appear here with their payment status.` / `[ Create invoice ]` | Body holds 10×44px = 440px min-height |
| empty (filtered) | 0 rows, ≥1 filter | Remove one filter; clear all | `No invoices match these filters` / `0 of 1,284 invoices` / chips / `[ Clear all filters ]` | Filter bar and header row stay mounted |
| empty (permission) | 403 on the collection | Request access; copy code | `You don't have access to Billing` / `Viewing invoices needs the billing:read permission.` / `[ Request access ]` / `Code PERM-403-BILLING` | Same 440px box |
| loading (first paint) | No cached page | Leave; use nav | none (skeleton only) | 10 skeleton rows at exactly 44px, column widths from the real grid template |
| loading (refresh) | Revalidating page 1 | Keep reading; sort; select | 2px `accent` bar on the header's bottom edge; `Updated 14:32` | Zero change to existing rows |
| partial | Rows loaded, aggregate footer failed | Retry the footer only | `Totals unavailable.` `[ Retry ]` | Footer keeps its 44px |
| error (retryable) | Timeout / 5xx | Retry; copy code | `Couldn't load invoices.` / `The request timed out after 30s.` / `[ Try again ]` / `Code REQ-504-8f21` | Same 440px box; header row stays |
| error (permanent) | 404 on the parent workspace | Navigate back | `This workspace no longer exists.` / `It was deleted on 2026-06-14.` / `[ Back to workspaces ]` | Same box, no retry control |
| offline | `navigator.onLine === false` | Read cached rows; retry | `You're offline. Showing data from 14:32.` / `2 changes will be sent when you reconnect.` / `[ Retry now ]` | Banner in the shell's reserved slot |
| success | Bulk action settled | Undo | `3 invoices marked paid.` `[ Undo ]` | In-row confirmation; toast is an overlay |
| too much data | > 100 rows in the result | See total; page; narrow; export | `Showing 100 of 12,480. Narrow the filters or export all 12,480.` | Pagination bar always mounted; counts use `tabular-nums` |
| content overflow | Client name 84 chars; RTL locale | Read full value on hover or focus; copy | Truncate at the column's `min-width`; focusable disclosure shows the full string | `min-width` per column; `min-width: 0` on cell content; logical properties throughout |

---

## 7. Optimistic updates

An optimistic update renders the result before the server confirms it. It removes
a wait; it also creates a moment where the screen is lying. Both facts govern the
rules.

### 7.1 When it is allowed

All five must hold. If any fails, do the plain loading tier from §5.

1. **Reversible.** You can restore the exact prior state from data you already
   hold in the client.
2. **Local effect.** Only this item changes. No cascade to other rows, no
   recomputed totals you cannot also predict.
3. **Low failure rate.** Under ~1% in practice. If it fails often, the rollback
   *is* the experience.
4. **The user stays on screen.** You can render the failure in the same place the
   optimistic change appeared. Never optimistic across a navigation.
5. **Nobody else has acted on it yet.** Nothing was sent, charged, published, or
   shown to another person.

**Never optimistic, without exception:** payments and refunds; sending an email,
message, or post; publishing; hard deletes; permission and role grants; anything
that triggers an external side effect; anything the user cannot undo. **An
unreversible action is never optimistic** — for those, show the §5 indicator and
confirm from the server's answer. Destructive actions follow the confirm-or-undo
rule in `SKILL.md` Gate 3.

Standard allowlist: star/favourite, checkbox in a list, reorder by drag, rename
in place, add a comment, mark as read, soft-archive with Undo.

### 7.2 Indicating pending

| Do | Do not |
|---|---|
| Render the new value at **full contrast** — it is the value the user chose | Dim the row (`opacity`) — it reads as disabled and hides the value they need to verify |
| Add a marker in a **reserved** 16px slot: a small clock or indicator glyph at `text-subtle` | Insert the marker inline, pushing the text sideways |
| Optionally `border-color` → `border-strong`, or a dashed leading border | Change bg, size, position, or sort order until the server confirms |
| Keep the item in place even if the new value would re-sort the list; re-sort after confirmation | Re-sort immediately, so the row the user just clicked jumps off screen |
| `aria-busy="true"` on the item's container | Announce every pending write — it floods the screen reader |
| After 5s with no answer, upgrade to the explicit §5 tier-3 treatment; at 10s treat as failed | Leave a pending marker on screen indefinitely |

### 7.3 Rolling back visibly

Silent rollback is the failure mode that destroys trust: the user sees their
change appear, look away, and later find it gone with no explanation.

Required on failure:
1. Revert the value to the pre-action state.
2. Show the error **attached to the item**, not only in a corner toast. A toast
   may accompany it; a toast alone is not sufficient because the user may have
   scrolled away, and 2.2.1 makes an auto-dismissing message a poor carrier for
   information the user must act on.
3. Offer `Retry` on that item, with the user's intended value preserved so retry
   does not require re-entry (3.3.7).
4. Do **not** move focus. If focus is inside the reverted item, leave it there.
5. Announce once through `role="alert"`.

```tsx
/* WRONG — the change vanishes and nothing says why */
toggleStar(id);
mutate(id).catch(() => toggleStar(id));

/* RIGHT — revert, explain in place, keep the intent for retry */
const prev = item.starred;
setStarred(id, !prev);
mutate(id).catch(() => {
  setStarred(id, prev);
  setRowError(id, { message: "Couldn't save the star. You're offline.",
                    retry: () => mutate(id) });
});
```

Copy pattern for a rolled-back write:
`Couldn't {verb} {thing}. {One-clause cause.} [ Try again ]`
Example: `Couldn't rename the invoice. The server rejected the name as duplicate.
[ Try again ]`

---

## 8. Self-audit — 20 questions before claiming Gate 2

Answer each with a file and line, or a matrix cell. "Probably" is a no. A single
no means Gate 2 has not passed.

**Element states**
1. Does every interactive element have all ten rows filled, with a reason on each `n/a`?
2. Is `:focus-visible` styled with a visible 2px ring at ≥3:1, and is `outline: none` absent from the whole diff?
3. Is disabled expressed with `surface-sunken`/`text-subtle`/`border` tokens and **no** `opacity`?
4. For every disabled control, can the user find out why — reachable label, `aria-describedby`, or nearby text?
5. Does any state change width, height, padding, `font-weight`, or position? (Check hover borders and selected bold specifically.)
6. Do buttons keep their width while loading, with the indicator in a pre-reserved slot?
7. Is every selected or checked state marked by a glyph or bar as well as colour (1.4.1)?
8. Do tri-state controls set `aria-checked="mixed"` or the `indeterminate` DOM property, and is the click cycle from mixed written down?
9. Are read-only fields using `readonly` (submitted, focusable, copyable) rather than `disabled`?
10. Does the precedence table in §2.3 resolve every combination this component can actually reach — especially disabled+selected and loading+focus?

**View states**
11. Does every data-bearing region implement the five-branch order: error → loading → empty-filtered → empty-first-run → content?
12. Do the first-run, filtered, and permission-denied empties have **different** copy and **different** actions?
13. Does every error state offer a concrete exit — retry, back, change input, or request access — and no retry button on a permanent error?
14. Is every error code selectable, copyable, and adjacent to a copy button?
15. Does the skeleton match the final layout row-for-row and column-for-column, at the real row height?
16. Is there zero layout shift between loading, empty, error, and content? (Same reserved box, images with dimensions, banners in fixed slots.)
17. Are loading, success, and error announced through `role="status"` or `role="alert"` (4.1.3), exactly once each?
18. Does focus stay put when content arrives, and is there a `tabindex="-1"` fallback for the case where the focused element is removed?
19. Do the long-string, two-line-label, RTL, 200%-zoom, and 320px-width cases each have a specified behaviour — with logical properties, not `left`/`right`?
20. Is every optimistic write reversible, and does its failure path revert the value, explain in place, and offer retry without re-entry?

Then run the mechanical gate — the questions above are not a substitute for it:

```bash
python scripts/audit_ui.py <file-or-dir>
python scripts/tokens.py contrast --tokens assets/tokens/<theme>.json
```

Both must exit 0. Contrast is checked for **every state pair**, not just default:
disabled foreground on `surface-sunken`, hover foreground on `neutral-100`,
`danger` border on `surface`, `focus-ring` on both `surface` and `accent`. See
`references/accessibility.md` for the WCAG mapping and `references/critique.md`
for the interaction-states lens that reviews this file's output independently.
