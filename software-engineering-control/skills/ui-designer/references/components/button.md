# Button

This file owns the button family: six variants with their token per state, three sizes, icon-only naming,
loading, `disabled` vs `aria-disabled`, groups and toolbars, and label copy. It loads in Mode E when a
button, icon button, split button or toolbar is built, and in Mode D whenever one is written. Shared
contract, prop naming and the size scale live in `references/components.md`; values in
`references/tokens.md`; keys in `references/interaction.md`.

## 1. Button, link, or neither — the error you are about to make

**Changes the URL? Link. Changes state on this page? Button. Never a `div`.** The most common semantic
defect in generated UI, and invisible in a screenshot.

| Behaviour | Element |
|---|---|
| Navigates to a URL | `<a href>` — right-click, Cmd-click, "copy link", history, SR link list |
| Submits its form | `<button type="submit">` — Enter in a text field triggers it, as expected |
| Any other in-page action, incl. opening an overlay | `<button type="button">` — Space *and* Enter |
| Toggles a two-state thing in place | `<button aria-pressed="true\|false">` — not a checkbox |
| Looks like a link but acts, or looks like a button but navigates | appearance is CSS, role is not: use `<button variant="link">` / an `<a>` carrying the button classes |

```tsx
// WRONG
<div className="btn btn-primary" onClick={() => router.push('/billing')}>Billing</div>
<a href="#" onClick={(e) => { e.preventDefault(); setOpen(true); }}>Open settings</a>
<button className="btn" onClick={save}>Save changes</button>   {/* inside a <form> */}
// RIGHT
<a href="/billing" className={buttonClasses({ variant: 'secondary' })}>Billing</a>
<button type="button" onClick={() => setOpen(true)}>Open settings</button>
<button type="button" onClick={save}>Save changes</button>
```
*Diagnosis: line 1 has no role, no tab stop, no Space/Enter, and kills Cmd-click on a real navigation. Line 2
announces "link", goes nowhere, and appends `#` if the JS has not loaded. Line 3 omits `type`, whose HTML
default is `submit`, so it submits the surrounding form and reloads the page on top of calling `save`.*
**`type` is mandatory on every `<button>` inside a `<form>`** — the classic bug is the icon-only ✕ in a form
modal submitting the form. `audit_ui.py` catches div-as-button, not a missing `type`.

## 2. The six variants

Closed set. `components.md` §2.1 fixes `primary`/`secondary`/`ghost`/`danger`; buttons add `outline` and
`link`. No seventh. The fill-less three differ by one thing: `outline` has a border, `ghost` none, `link`
is underlined.

| `variant` | Rest | Hover | Use for | Per view |
|---|---|---|---|---|
| `primary` | `bg-accent` · `text-accent-text` | `bg-accent-hover` | the action the screen exists for | **max 1** |
| `secondary` | `bg-surface-raised` · `text-text` · `border-border` | `bg-surface-sunken` + `border-border-strong` | Cancel, Back, ordinary actions | many |
| `outline` | transparent · `text-text` · `border-border-strong` | `bg-surface-raised` | over an image, card, or colored band | many |
| `ghost` | transparent · `text-text` | `bg-surface-sunken` | toolbars, row actions, icon buttons, ✕ | many |
| `danger` | `bg-danger` · `text-accent-text` | `var(--button-danger-hover)` | the confirm step of a destructive flow | **max 1** |
| `link` | transparent · `text-accent` · underline, offset 2px | `text-accent-hover` | an action inside a sentence | rare |

All six carry `border: 1px solid transparent` at rest (§5) and `translate: 0 1px` on `:active`, except `link`.
- **`danger` needs a component token; there is no `danger-hover` semantic.** Declare it once in the button's
  own CSS: `--button-danger-hover: var(--danger-700)` light, `var(--danger-200)` dark (`tokens.md` §2
  sanctions exactly this). A raw `hover:bg-danger-700` in JSX is wrong in dark mode, where the ramp
  travels the other way.
- **`variant="link"` is not a link** — if it navigates, §1 applies and it is an `<a>`. Two `primary` buttons side by side is a design failure, not a variant question.

## 3. The three sizes

From `components.md` §4: `sm` 28px / `body-sm` / `px-2`, `md` 36px / `body` / `px-3` (default), `lg` 44px
/ `body-lg` / `px-4`. `min-height`, never `height`, so a 2-line label grows the control instead of
clipping. Density picks the default (`compact`→`sm`, `default`→`md`, `comfortable`→`lg`); a button never
hard-codes a height. Icon-only is square: 28/36/44.

**`sm` and `md` are under 44×44 and must gain hit area, not visual size** — use the `@media (pointer:
coarse)` pseudo-element in `components.md` §4 verbatim. Two failures it introduces: two `sm` buttons 4px
apart get overlapping 44px areas and the first becomes half-tappable (space siblings ≥ 16px, or use `md`
on touch), and an `::after` already holding a caret cannot double as the hit area.
```tsx
<Button size={isTouch ? 'lg' : 'sm'} />        // WRONG: changes the visual box, so touch users
<Button size="sm" className="control-sm" />    // RIGHT: get a layout the design never specified
```

## 4. The full state matrix

Gate 2 for this component. A row you skip is a row a reviewer finds.

| State | Trigger | Appearance | Announced |
|---|---|---|---|
| `default` | rest | §2 rest | name + "button" |
| `hover` | `:hover`, not inert | §2 hover, `120ms` `--ease-enter`, `background-color`+`border-color` only | — |
| `active` | `:active` | hover fill + `translate: 0 1px` | — |
| `focus-visible` | keyboard focus | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` | — |
| `focus-visible`+`hover` | both | **both at once** — the ring never replaces the fill | — |
| `disabled` | `disabled` | `bg-surface-sunken` · `text-text-subtle` · `border-border` · `cursor: not-allowed` · no hover, no active | skipped by Tab |
| `aria-disabled` | unavailable but explainable | pixels identical to `disabled` | name + "unavailable" |
| `loading` | in flight | rest fill + spinner, `aria-busy="true"`, **identical width** | name + "busy" + live region |
| toggled on / selected | `aria-pressed="true"` | `accent-50` wash (light) / `accent-800` (dark) + `border-border-strong`, plus `z-index: 10` in a group so the ring is not clipped | + "pressed" |
| read-only | — | **does not exist for a button.** It is `disabled` or absent | — |

Two are almost always missing and both are cheap: `focus-visible + hover` (a ring replacing the fill looks
broken when a mouse user tabs back) and `aria-disabled` (§8).

## 5. Hover and active must not change the box

**The transparent-border trick: every variant carries `border: 1px solid transparent` at rest.** A variant
with no rest border that gains one on hover shifts its box 2px and nudges every sibling.
```css
/* WRONG — grows 2px on hover; the toolbar jitters */
.btn        { border: none; padding: 8px 12px; }
.btn:hover  { border: 1px solid var(--color-border-strong); }
.btn:active { padding: 9px 12px 7px; }
/* RIGHT — the box is fixed; only paint and transform change */
.btn        { border: 1px solid transparent; padding: 8px 12px; }
.btn:hover  { border-color: var(--color-border-strong); }
.btn:active { translate: 0 1px; }
```
*Diagnosis: WRONG animates `border-width` and `padding` — layout properties, so every frame reflows and
siblings move; `audit_ui.py` `MOTION003` fires. RIGHT changes `border-color` (paint) and `translate`
(compositor). The rest border is present-but-invisible, so nothing is added later.*

**Focus ring.** One declaration everywhere: `outline: 2px solid var(--color-focus-ring); outline-offset:
2px` on `:focus-visible`. The offset is load-bearing — it puts a band of `surface` between ring and fill,
which is the entire basis of the ring's 3:1 claim (`tokens.md` §3). So never `overflow: hidden` on a
button's ancestor (it clips the ring), and in a group give the focused button `z-index: 10` so its ring
draws over the neighbour's border. Never `outline: none` or `focus:ring-0`.

## 6. Icons

**An icon-only button MUST have a text accessible name.** Without one a screen reader announces "button", and
`title` is not sufficient: it does not appear on keyboard focus and is read inconsistently.
```tsx
// WRONG
<button className="btn-ghost" onClick={close}><X /></button>
<button title="Delete" onClick={del}><Trash /></button>
<button aria-label="Save"><Save /> Save changes</button>
// RIGHT
<button type="button" aria-label="Close panel" onClick={close}><X aria-hidden="true" focusable="false" /></button>
<button type="button" onClick={del}><Trash aria-hidden="true" focusable="false" />
  <span className="sr-only">Delete invoice 4021</span></button>
<button type="button"><Save aria-hidden="true" focusable="false" /> Save changes</button>
```
*Diagnosis: line 1 announces "button" and nothing more. Line 2 leans on `title`, invisible to keyboard
users. Line 3's `aria-label` **overrides** the visible "Save changes", so voice-control users say what
they see and nothing happens (2.5.3 Label in Name). Never `aria-label` a button with visible text.*

- Decorative icons take `aria-hidden="true"` plus, for inline `<svg>`, `focusable="false"` — including in
  icon+label buttons, where the icon is duplicate information.
- Gap icon→label: `space-1` (4px) at `sm`, `space-2` (8px) at `md`/`lg`. Icons 14/16/20px. 4px beside a
  16px icon reads as collided; 12px breaks the pair.
- The name must be **unique per row**: twenty buttons named "Delete" are twenty identical accessibility-
  tree entries — append the row subject with `sr-only`. `user-select: none` on a button is the sanctioned
  exception (chrome, not content); never let it inherit into page copy.

## 7. Loading — the width must not change

Three mandatory properties: width unchanged, state announced, second activation impossible. **Keep the
width by stacking both labels in one grid cell** — the cell sizes to the widest child, and `visibility:
hidden` hides one while it still occupies space.
```css
.btn { display: inline-grid; place-items: center; }
.btn > * { grid-area: 1 / 1; }                        /* stack; box = widest child */
.btn[aria-busy="true"]       > .btn__label { visibility: hidden; }
.btn:not([aria-busy="true"]) > .btn__busy  { visibility: hidden; }
```
```tsx
// WRONG
<button disabled={loading} onClick={save}>{loading ? <Spinner/> : 'Save changes'}</button>
// RIGHT
<button type="button" aria-busy={loading || undefined} aria-disabled={loading || undefined}
        onClick={(e) => { if (loading) { e.preventDefault(); return; } save(); }}>
  <span className="btn__label">Save changes</span>
  <span className="btn__busy" aria-hidden="true"><Spinner /> Saving…</span>
  {loading && <span role="status" className="sr-only">Saving changes</span>}
</button>
```
*Diagnosis: WRONG has three defects. (a) It swaps a 96px label for a 16px spinner, so the button
collapses and every sibling slides. (b) `disabled` removes the button from the tab order **while it is
focused**, so focus falls to `<body>` and the keyboard user loses their place. (c) Nothing is announced
— a screen-reader user hears silence and presses Enter again.*

**In flight uses `aria-disabled` + a handler guard, not `disabled`** (staying focusable is the point of §8),
and **the guard is a ref, not state**: a double-click fires two handlers before React re-renders, so `if
(inFlightRef.current) return; inFlightRef.current = true;` prevents the duplicate request. **Under ~150ms
show nothing** — a spinner appearing and vanishing in 80ms reads as a glitch. An indeterminate spinner is
one of the few loops allowed to keep running under reduced motion: it alone carries "still working".

## 8. `disabled` vs `aria-disabled`

| | `disabled` | `aria-disabled="true"` |
|---|---|---|
| In tab order | no | **yes** |
| Announced | often skipped silently | name + role + "unavailable" |
| Fires pointer events | no (so no tooltip from the element) | yes |
| Blocks the action | the browser does it | **you must, in the handler** |
| Submits the form | never | yes, unless you `preventDefault()` |

**Keep it focusable (`aria-disabled`) when the user needs the reason:** in flight (§7); a submit blocked by
validation; the only control in a toolbar (real `disabled` strands roving tabindex with no valid stop);
anything whose reason lives in a tooltip. **Use real `disabled`** for structurally inert controls and
inside `<fieldset disabled>`.
```tsx
// WRONG — unreachable, so the user never learns what is wrong
<button disabled={!form.valid}>Publish</button>
// RIGHT
<button type="button" aria-disabled={!form.valid || undefined}
        aria-describedby={!form.valid ? 'publish-why' : undefined}
        onClick={(e) => { if (!form.valid) { e.preventDefault(); focusFirstError(); return; } publish(); }}>Publish</button>
<p id="publish-why" className="text-caption text-text-muted">Add a title to publish.</p>
```
*Diagnosis: WRONG is skipped by Tab, announces nothing, and offers no reason — the user tabs past a dead
control. RIGHT is focusable, announced as unavailable with a reason, and activating it moves focus to
the blocking field.* Disabled text is `text-subtle` on `surface-sunken`, held to 3:1 even though WCAG
exempts inert controls: a reason nobody can read is not a reason.

## 9. Label copy

**Verb + object, sentence case, ≤ 3 words, comprehensible read alone** (2.4.4).

| Wrong | Right | Why |
|---|---|---|
| `Submit` | `Save changes` | names the mechanism, not the outcome |
| `OK` | `Delete project` | on a confirmation, `OK` forces a re-read of the body |
| `Click here` | `Download invoice` | must make sense out of context in a link list |
| `Save Changes` | `Save changes` | Title Case is a marketing tic |
| `Yes` / `No` | `Discard draft` / `Keep editing` | paired verbs remove yes/no ambiguity |
| `Continue to the next step` | `Continue` | ≤ 3 words; the heading carries context |
| `Delete` ×20 rows | `Delete` + `sr-only` " invoice 4021" | 20 identical accessible names |
| `Saving…` replacing the label | keep both, stacked (§7) | otherwise the width jumps |
| `Export ⌘E` | `Export…` + a `<kbd>` slot | `…` means "asks for more input", never loading |

## 10. Groups, split buttons, toolbars

**Button group** (joined, each independent): rest `border: 1px solid transparent` (§5) plus `margin-left:
-1px` after the first to collapse the doubled border; radius `sm` on the outer corners only; `position:
relative` + `z-index: 10` on `:hover` and `:focus-visible`. Never `overflow: hidden` on the group.

**Segmented control** (one of N): `role="group"` with `aria-pressed` per toggle, or `role="tablist"` if it
swaps panels — pick by whether it switches views. Selected needs the `accent` wash **and** `aria-pressed`.

**Split button** = two adjacent buttons, not one with two hit zones: the default action, plus a `sm` caret
with `aria-haspopup="menu"`, `aria-expanded`, and its own name ("More export options", not "Toggle"). Both
halves need 44px of hit area; a 20px caret is the most-missed touch failure here. Menu behaviour:
`references/components/select-menu.md`.

**Toolbar** = `role="toolbar"`, **one tab stop**, roving tabindex: focused button `tabindex="0"`, all others
`tabindex="-1"`; ArrowLeft/Right move (Up/Down when `aria-orientation="vertical"`), Home/End jump to the
ends, Tab leaves. Ten default buttons is ten tab stops and is wrong. Full model: `interaction.md`.

## 11. Destructive actions

**Undo beats confirmation:** perform it, show a toast with an `Undo` button for 8s. Confirm only when the
action is irreversible or affects other people — and then confirm is `variant="danger"` repeating verb +
object (`Delete 3 projects`, never `OK`), `Cancel` is `secondary` and holds initial focus, and there is
**no backdrop dismissal and no Escape-to-confirm**. For mass destruction require typing the resource
name, keeping confirm `aria-disabled` with a reason until it matches. `components/modal-dialog.md`.

## 12. Reference implementation — React + Tailwind

```tsx
import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { cn } from '@/lib/cn';   // conflict-aware merge — components.md §2.5
const VARIANT = {
  primary:   'bg-accent text-accent-text hover:bg-accent-hover',
  secondary: 'bg-surface-raised text-text border-border hover:bg-surface-sunken hover:border-border-strong',
  outline:   'text-text border-border-strong hover:bg-surface-raised',
  ghost:     'text-text hover:bg-surface-sunken',
  danger:    'bg-danger text-accent-text hover:bg-[var(--button-danger-hover)]',
  link:      'text-accent underline underline-offset-2 hover:text-accent-hover',
} as const;
const SIZE = { sm: 'min-h-7 px-2 text-body-sm gap-1', md: 'min-h-9 px-3 text-body gap-2',
               lg: 'min-h-11 px-4 text-body-lg gap-2' } as const;
const BASE = 'relative inline-grid place-items-center rounded-sm border border-transparent ' +
  'font-semibold select-none cursor-pointer focus-visible:outline-2 focus-visible:z-raised ' +
  'focus-visible:outline-offset-2 focus-visible:outline-focus-ring ' +
  'transition-[background-color,border-color,color] duration-fast ease-enter ' +
  // :hover and [aria-disabled] tie on specificity, so hover is restated last
  'aria-disabled:bg-surface-sunken aria-disabled:text-text-subtle aria-disabled:border-border ' +
  'aria-disabled:cursor-not-allowed aria-disabled:hover:bg-surface-sunken';
type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof VARIANT;
  size?: keyof typeof SIZE; loading?: boolean; busyLabel?: string; icon?: ReactNode };

export const Button = forwardRef<HTMLButtonElement, Props>(function Button(
  { variant = 'secondary', size = 'md', loading = false, busyLabel = 'Working…',
    icon, type = 'button', disabled, className, children, onClick, ...rest }, ref) {
  const inert = disabled === true || loading;
  return (
    <button ref={ref} type={type} disabled={disabled === true && !loading}
      aria-busy={loading || undefined} aria-disabled={inert || undefined}
      onClick={(e) => { if (inert) { e.preventDefault(); return; } onClick?.(e); }}
      className={cn(BASE, VARIANT[variant], SIZE[size], className /* consumer last, §2.5 */)}
      {...rest}>
      <span className={cn('col-start-1 row-start-1 inline-flex items-center gap-[inherit]',
                          loading && 'invisible')}>
        {icon ? <span aria-hidden="true" className="shrink-0">{icon}</span> : null}{children}
      </span>
      <span aria-hidden="true"
            className={cn('col-start-1 row-start-1', !loading && 'invisible')}>{busyLabel}</span>
      {loading ? <span role="status" className="sr-only">{busyLabel}</span> : null}
    </button>);
});
```

Not optional: `type = 'button'` defaults away the HTML `submit` (§1); `disabled={disabled === true &&
!loading}` keeps a loading button focusable while a genuinely disabled one stays inert (§7–8); the
`aria-disabled:hover:` override exists because source order, not class order, decides a tie. Put `:active
{ translate: 0 1px }` in the component's CSS per §5, and verify the arbitrary-value and stacked-variant
syntax against the project's Tailwind version.

## 13. Plain HTML + CSS core

The `:not([aria-disabled="true"])` on each hover and active rule keeps an unavailable button inert-looking yet focusable (§8).
```html
<button type="button" class="btn btn--primary">Save changes</button>
<button type="button" class="btn btn--ghost btn--icon" aria-label="Close panel">
  <svg width="16" height="16" aria-hidden="true" focusable="false"><!-- path --></svg></button>
```
```css
.btn { display: inline-grid; place-items: center; min-height: 36px; font-weight: 600;
  padding-inline: var(--space-3); font-size: var(--font-size-body); line-height: 1.2;
  border: 1px solid transparent; border-radius: var(--radius-sm); cursor: pointer;
  user-select: none; transition: background-color var(--duration-fast) var(--ease-enter),
                                 border-color var(--duration-fast) var(--ease-enter); }
.btn:focus-visible { outline: 2px solid var(--color-focus-ring); outline-offset: 2px; }
.btn:active:not([aria-disabled="true"]) { translate: 0 1px; }
.btn--icon { inline-size: 36px; padding-inline: 0; }
.btn--primary { background: var(--color-accent); color: var(--color-accent-text); }
.btn--primary:hover:not([aria-disabled="true"]) { background: var(--color-accent-hover); }
.btn--ghost:hover:not([aria-disabled="true"]) { background: var(--color-surface-sunken); }
.btn:disabled, .btn[aria-disabled="true"] { background: var(--color-surface-sunken); cursor:
  not-allowed; color: var(--color-text-subtle); border-color: var(--color-border); }
```

## 14. Checklist

1. Navigation is `<a href>`, action is `<button>`, and no `div` has an `onClick`.
2. Every `<button>` inside a `<form>` declares `type`.
3. One `primary` per view; at most one `danger`.
4. Rest carries `border: 1px solid transparent`; no hover, focus or press changes the box size.
5. `:focus-visible` is `outline: 2px solid var(--color-focus-ring); outline-offset: 2px`, unclipped.
6. Every icon-only button has a text name; no `aria-label` overrides visible text; icons `aria-hidden`.
7. Loading keeps the width, sets `aria-busy`, announces via a live region, cannot double-fire (ref guard).
8. Unavailable-but-explainable uses `aria-disabled` + handler guard + reason; real `disabled` only for
   structurally inert controls.
9. Labels are verb + object, sentence case, ≤ 3 words, unique per row; no `Submit`, `OK`, `Click here`.
10. `sm`/`md` have 44×44 hit area on coarse pointers; toolbars are one tab stop with arrow keys; and
    `python scripts/audit_ui.py` plus `tokens.py contrast` both exit 0.
