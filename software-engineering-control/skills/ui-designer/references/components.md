# Components — the index and the shared contract

This file owns everything true of *every* component: the 10-item done-gate, prop naming, the
composition threshold, the three-size scale, shared overlay behaviour, and the index of which
component families have their own file. It loads in Mode E before any file in
`references/components/`, and again whenever a component is built in Mode D. Values live in
`references/tokens.md`; states live in `references/states.md`; the affordance checklist lives
in `references/affordances.md`. This file does not repeat them — it tells you which one to open.

---

## 1. The component contract — 10 items, all blocking

A component is **not done** until all ten pass. This is Gate 2 and Gate 3 applied to one unit
of code. The specific wrong thing you are about to do: ship `default` + `hover` styled, call
it finished, and let a reviewer discover there is no disabled, loading, or 320px behaviour.

| # | Item | Passes when | Owner |
|---|---|---|---|
| 1 | **State matrix** | every row of the interactive matrix has a declared appearance, including `active`, `focus-visible`, `disabled`, `loading`, and (if applicable) `selected`, `indeterminate`, `read-only` | `references/states.md` §1 |
| 2 | **Tokens only** | zero hex, zero raw px spacing, zero raw duration, zero `bg-gray-*` in the file | `references/tokens.md` §1 |
| 3 | **Keyboard model** | every action reachable with keys alone; the exact key list is written in the component's doc comment | `references/interaction.md` |
| 4 | **Accessible name** | a screen reader announces name + role + state. Icon-only controls carry a real text label, not `title` | `references/accessibility.md` |
| 5 | **Disabled path** | disabled is announced, not focus-trapped-out silently, and the *reason* is available on hover/focus | §6.7 below |
| 6 | **Loading path** | in-flight state prevents double submit, keeps its own size, and announces via `aria-busy` or live region | `references/states.md` §3 |
| 7 | **Overflow behaviour** | longest realistic string, 2-line label, and a 47-character unbroken token all render without clipping the container | `references/affordances.md` |
| 8 | **Documented API** | every prop has a type, a default, and one line of when-to-use; the closed sets are enumerated | §2 below |
| 9 | **Focus handling** | `:focus-visible` styled with the emitted ring; focus never lost to `<body>`; overlays restore focus to the trigger | §6.4 below |
| 10 | **Tested at 320px** | renders at 320px wide with no horizontal scrollbar and no overlapping text | `references/layout.md` |

The focus style is fixed, one declaration, everywhere:

```css
:focus-visible { outline: 2px solid var(--color-focus-ring); outline-offset: 2px; }
```

Never `outline: none` without that replacement in the same rule. `outline-offset: 2px` is
load-bearing (`references/tokens.md` §3) — do not drop it to save space.

---

## 2. Naming and API conventions

### 2.1 The three prop names for appearance

Closed set. A component that needs a fourth axis is two components.

| Prop | Values (closed) | Never call it |
|---|---|---|
| `variant` | `primary` · `secondary` · `ghost` · `danger` (component may support a subset) | `type` (collides with `<button type>` and `<input type>`), `kind`, `style` |
| `size` | `sm` · `md` · `lg` | `scale`, `height`, `compact` |
| `tone` | `neutral` · `accent` · `danger` · `warn` · `ok` · `info` | `color`, `colour`, `severity`, `status` |

`variant` = how much emphasis. `tone` = which semantic meaning. `size` = the §4 scale. A
component takes `variant` **or** `tone`, rarely both: buttons take `variant`, badges take
`tone`.

```tsx
// WRONG
<Button color="blue" type="big" isDisabled={true} rounded outlined loading={false} />

// RIGHT
<Button variant="primary" size="lg" disabled />
```
*Diagnosis: `color="blue"` names a hex, so the theme cannot switch it; `type` collides with the
DOM attribute the button also needs; `isDisabled` duplicates the DOM prop name; `rounded` and
`outlined` are two more variants smuggled in as booleans; `loading={false}` and
`isDisabled={true}` write out defaults.*

### 2.2 Booleans

- Every boolean **defaults `false`** and reads true when present: `disabled`, `loading`,
  `required`, `readOnly`, `multiple`, `dismissible`.
- Never a negative boolean — `disableClose` forces a double negative at every call site. Use
  `dismissible`, and let the component state its own default per §6.1.
- Reuse the DOM name exactly when one exists: `disabled`, not `isDisabled`. Prefix `is` only
  for concepts with no DOM analogue.
- More than **two** appearance booleans means an undeclared `variant`. Collapse them.

### 2.3 Controlled and uncontrolled — support both

Uncontrolled is what a form needs; controlled is what a filter bar needs. A component that does
only one gets wrapped in `useState` boilerplate at every call site.

```tsx
// `value` present => controlled. `defaultValue` => uncontrolled. onChange fires in BOTH.
function useControllable<T>(value: T | undefined, defaultValue: T,
                            onChange?: (v: T) => void) {
  const [inner, setInner] = React.useState(defaultValue);
  const controlled = value !== undefined;
  const commit = (next: T) => {
    if (!controlled) setInner(next);   // WRONG: putting onChange inside this branch —
    onChange?.(next);                  // the parent then never learns of the click
  };
  return [controlled ? value : inner, commit] as const;
}
```

Controlled-ness is decided once by `value !== undefined` and never flips (warn in development
if it does). `defaultValue` is read on mount only; later changes are ignored — document that.

### 2.4 Ref forwarding and rest props

Forward the ref to the element a consumer would reach for: the `<button>`, the `<input>`, the
scroll container — never to the outer wrapper `<div>` of an input, because `.focus()` and
`.select()` will silently do nothing.

```tsx
// React 19: ref is a normal prop. React 18: wrap the component in React.forwardRef.
type Props = React.ComponentPropsWithoutRef<'button'> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg';
};
function Button({ variant = 'secondary', size = 'md', className, ...rest }: Props) {
  return <button className={cn(base, styles[variant], sizes[size], className)} {...rest} />;
}
```

- Spread `...rest` on the **interactive** element so `aria-*`, `data-*`, `id`, `name`,
  `onKeyDown` and `form` land where the platform expects them.
- Components with two meaningful elements take a second escape hatch, e.g.
  `wrapperProps` / `inputProps` — not one `...rest` guessing between them.

### 2.5 className merge order

Order is base → variant → size → consumer, exactly as in the `cn(...)` call above. The
consumer's `className` goes **last**, which is necessary but not sufficient in Tailwind:
`p-2 p-6` resolves by stylesheet order, not attribute order, so `${className} px-3 py-2` is
wrong *and* a plain last-position concat still loses on conflicting utilities. Run `cn` through
a conflict-aware merge (the `tailwind-merge` family) and document which utilities are safe to
override.

### 2.6 `data-state` instead of ternary chains

Style states from attributes the DOM already carries. Ternaries in `className` scale as the
product of the states and become unreadable at three.

```tsx
// WRONG
className={`btn ${open ? 'bg-accent-hover' : ''} ${selected ? 'ring-1' : ''}
            ${loading ? 'opacity-60 pointer-events-none' : ''} ${err ? 'border-danger' : ''}`}

// RIGHT
<button data-state={open ? 'open' : 'closed'} aria-expanded={open}
        aria-selected={selected} aria-busy={loading || undefined}
        aria-invalid={err || undefined} className="btn" />
```
```css
.btn[data-state="open"]   { background: var(--color-accent-hover); }
.btn[aria-busy="true"]    { pointer-events: none; }
.btn[aria-invalid="true"] { border-color: var(--color-danger); }
```
*Diagnosis: WRONG holds truth in two places — a class list, plus the ARIA attributes it forgot
to set — so every state is visible and unannounced. RIGHT sets the accessible state once and
styles off it, which makes "styled but not announced" impossible.*

Use `aria-*` when a matching ARIA state exists (`expanded`, `selected`, `checked`, `current`,
`invalid`, `busy`, `pressed`, `disabled`). Use `data-state` only for states ARIA has no word
for: `data-state="entering|open|exiting|closed"`, `data-side="top|bottom"`,
`data-orientation`, `data-density`. Never `data-state="disabled"` on top of a real `disabled`.

---

## 3. Composition over configuration

`Card` with 12 props is a template engine with bad syntax. `Card` + `CardHeader` + `CardBody`
+ `CardFooter` is four components a consumer can rearrange.

**The split threshold — split when either is true:** (1) more than **6 props**, excluding
`className`, `children`, `ref` and DOM pass-through; or (2) **any prop renders arbitrary
content** — a `ReactNode`, a render function, an array of objects the component maps over. That
prop is a slot pretending to be configuration.

```tsx
// WRONG
<Card title="Sync status" subtitle="Last 24h" icon={<Cloud/>} badge="3 failed"
      badgeTone="danger" actions={[{label:'Retry',onClick:r},{label:'Logs',href:'/l'}]}
      footer={<Meta/>} collapsible defaultCollapsed dense bordered />

// RIGHT
<Card>
  <CardHeader>
    <Cloud aria-hidden="true" />
    <CardTitle>Sync status</CardTitle>
    <CardDescription>Last 24h</CardDescription>
    <Badge tone="danger">3 failed</Badge>
    <CardActions><Button onClick={r}>Retry</Button><Button asChild>…</Button></CardActions>
  </CardHeader>
  <CardBody>…</CardBody>
</Card>
```
*Diagnosis: WRONG is 11 props and three of them (`icon`, `actions`, `footer`) render arbitrary
content, so the first consumer who wants the badge before the title, or two subtitles, forks
the component. `actions` as an array also re-implements `<Button>` badly — no ref, no variant,
no loading state.*

Where configuration still wins: **leaves.** `Button`, `Badge`, `Input`, `Checkbox` take props,
not slots, because there is nothing inside to rearrange. The split rule applies to containers.
Two supporting conventions: parents publish shared state (density, selected tab id) through
React **context** so a consumer never wires ids by hand; and a sub-component rendered outside
its parent **fails loudly in development** ("`CardTitle` must be rendered inside `Card`")
rather than rendering a broken fragment.

---

## 4. The size scale — three sizes, everywhere

Every control that has a height uses exactly these. No fourth size, no `xs`.

| `size` | Height | Font | Horizontal padding | Icon | Gap icon→label | Use for |
|---|---:|---|---:|---:|---:|---|
| `sm` | 28px | `body-sm` 13px | `space-2` = 8px | 14px | `space-1` 4px | toolbars, table row actions, `compact` density, filter chips |
| `md` | 36px | `body` 14px | `space-3` = 12px | 16px | `space-2` 8px | **default.** forms, dialogs, most app UI |
| `lg` | 44px | `body-lg` 16px | `space-4` = 16px | 20px | `space-2` 8px | primary CTA, marketing, mobile-consumer, kiosk |

Icon-only controls are square: 28×28, 36×36, 44×44. The height token is `min-height`, not
`height`, so a 2-line label grows the control instead of clipping.

**How `sm` and `md` still meet the 44×44 touch minimum.** Expand the *hit area* with a
pseudo-element; do not grow the visual control.

```css
.control-sm { position: relative; }                 /* visual box stays 28px */
@media (pointer: coarse) {
  .control-sm::after {                              /* hit area only, invisible */
    content: ""; position: absolute;
    left: 50%; top: 50%; translate: -50% -50%;
    width: max(100%, 44px); height: 44px;
  }
}
```

Three ways this goes wrong: **adjacent controls overlap** (two `sm` buttons 4px apart get
intersecting 44px areas and the first becomes half-tappable — on coarse pointers use `md`/`lg`
or space siblings ≥ 16px); **a clipping ancestor** with `overflow: hidden` eats the invisible
area; and **an `::after` already carrying a check mark or caret** cannot double as the hit
area — use `::before` for one of them and say which in the doc.

`references/purpose.md` maps archetype → density; density picks the default size (`compact`
→ `sm`, `default` → `md`, `comfortable` → `lg`), and a component never hard-codes 40px.

---

## 5. The component index

Five families have their own file. **Only these five exist — do not cite any other path
under `references/components/`.**

| Family | File | Purpose | The 3 riskiest details |
|---|---|---|---|
| Button | `references/components/button.md` | the emphasis ladder and the in-flight action | loading must not change width; icon-only needs a real name; `<a>` vs `<button>` by whether it navigates |
| Select / menu | `references/components/select-menu.md` | choose one or many from a list, plus action menus | full keyboard model incl. type-ahead; Escape restores the previous value; group headers non-focusable |
| Modal / dialog | `references/components/modal-dialog.md` | interruption that owns focus | focus trap + return; no backdrop dismiss with unsaved input; scroll lock without layout shift |
| Table | `references/components/table.md` | dense tabular data with sort, select, row actions | sticky header + min column widths; the two different empty states; keyboard path to every row action |
| Form layout | `references/components/form-layout.md` | label/field/error geometry and submit flow | validate on blur not keystroke; error next to the field and announced; nothing lost on failed submit |

Everything below has **no file, and needs none.** This file plus `references/states.md` and
`references/affordances.md` are sufficient to build them — the risks column is the part that is
easy to miss, not a summary.

| Family | The 3 riskiest details |
|---|---|
| Input | real `<label>` (never placeholder-as-label); correct `type`/`autocomplete`/`inputMode` so mobile keyboards match; error text wired with `aria-describedby` + `aria-invalid` |
| Combobox | free text vs constrained choice must be explicit; `aria-expanded` + `aria-controls` on the input, active option via `aria-activedescendant`; async results need a "no matches" and a loading row that is announced |
| Checkbox / radio | indeterminate is a third state and only exists on checkboxes; label click target includes the text; radios share one `name` and Arrow keys move within the group while Tab leaves it |
| Toggle / switch | it commits immediately or it is a checkbox — pick one and never both; on/off must not rely on colour alone; optimistic flip needs a revert path with a message |
| Drawer / sheet | same focus + Escape contract as modal; swipe-to-dismiss needs a button equivalent; respect safe-area insets on the edge it docks to |
| Popover / tooltip | tooltip on hover **and** focus, never as the only carrier of essential info; flip and shift when near a viewport edge; a tooltip is never focusable and never contains a control (that is a popover) |
| List | one keyboard model (roving tabindex) not one tab stop per row; per-row actions need a non-hover path; virtualization changes the announced count — expose a real total |
| Tabs | `role="tablist"` with Arrow keys and one tab stop; selected panel is `aria-labelledby` its tab; overflow needs scroll or a "more" menu, never wrapping into two rows silently |
| Navigation | current page marked with `aria-current="page"`, not colour; a skip link to main; mobile disclosure returns focus to the toggle on close |
| Breadcrumb / pagination | breadcrumb last item is current and not a link; page controls need names ("Page 3", not "3"); a total count and a "showing X–Y of Z" line |
| Toast / alert | live region politeness: `polite` for status, `assertive` only for errors; auto-dismiss pauses on hover/focus and never applies to errors; stack cap ~3 then collapse |
| Badge / tag | tone plus a word or icon, never tone alone; removable tags need a labelled remove button and a focus destination after removal; long values truncate, do not shrink the font |
| Card / surface | one elevation level at a time; a whole-card link needs a real anchor, not a click handler on a `div`; nested raised surfaces are the tell |
| Date / time | always show the format hint and accept typing, not calendar-only; state the timezone and store ISO-8601; the calendar grid needs Arrow/PageUp/PageDown and an announced month change |
| File upload | drag-and-drop needs a visible file input fallback; show size/type limits *before* selection and validate after; per-file progress, per-file error, and a cancel |
| Search / filter | active filters as removable chips + one Clear all; state in URL query params when shareable; empty-because-filtered is a different message from empty-because-new |
| Empty / error | say what to do next, not just what is missing; distinguish retryable from permanent; a permanent error surfaces a copyable error code |
| Skeleton / progress | skeleton matches the final layout so nothing shifts; only after ~150ms, so fast loads do not flash; indeterminate spinners get an accessible name |
| Avatar / media | initials fallback needs contrast checked like text; `<img>` always has width/height (or `aspect-ratio`) to reserve space; decorative images take `alt=""`, meaningful ones take real text |
| Command palette | reachable without the shortcut (a visible button too); results grouped with headers and a keyboard-only path; Escape closes and returns focus to the invoker |

---

## 6. Shared behaviours

**6.1 Dismissal.** Every overlay's close contract — which of ✕ / Escape / backdrop / outside
click applies, and when backdrop dismissal is forbidden — is owned by
`references/affordances.md`. Do not re-derive it per component; open that file.

**6.2 Portals.** Render overlays into a single container appended to `<body>`
(`#overlay-root`), not next to the trigger. Reason: an ancestor with `overflow: hidden`,
`transform`, `filter`, `contain` or `position: relative` will clip or re-parent the stacking
context, and the dropdown gets cut off inside a scrolling table. Portalled content still needs
`aria-controls`/`aria-labelledby` back to its trigger, because the DOM relationship is gone.
Z-index comes from the six layers in `references/tokens.md` §8 — a portal does not exempt you.

**6.3 Positioning and flipping.** Preferred side, then flip on the cross axis when there is
not room, then shift along the main axis, then clamp. Keep ≥ 8px (`space-2`) from every
viewport edge; match the trigger width for selects via `min-width` so a long option can
exceed it. Expose the resolved side as `data-side` so the arrow and entrance transform follow
it. Reposition on scroll and resize; close instead of chasing when the trigger scrolls out of
view. A positioning library or a measured `getBoundingClientRect` fallback is expected.

**6.4 Focus management.** Five rules:
1. On open, move focus **into** the overlay: the first field for a form, the least destructive
   button for a confirmation, the container itself (`tabIndex={-1}`) when there is nothing to
   type into. Never leave it on the trigger behind a backdrop.
2. While open, modals and drawers confine focus — make the rest of the page non-interactive
   with the `inert` attribute where available, otherwise cycle Tab/Shift+Tab inside. Non-modal
   popovers do **not** trap: Tab moves out and closes them.
3. On close, return focus to the trigger. If the trigger is gone (a deleted row), move to the
   nearest stable ancestor and announce where you landed.
4. Never `autofocus` into a mid-page control on load, and never focus something that scrolls
   the page unexpectedly.
5. Focus is never lost to `<body>` — the most common overlay bug: after close, Tab restarts
   from the top of the document.

**6.5 `aria-live`.** One `polite` region and one `assertive` region, mounted at app root
*before* the message exists — a region injected at the same time as its text is not reliably
announced. `polite` for saved/loaded/counts, `assertive` for validation failures and lost
connections. Never put a live region on a whole results container; announce a short summary
("12 results") and let the list be read on demand.

**6.6 Id generation.** Use React's `useId` (React 18+) and derive: `const id = useId()`, then
`` `${id}-error` ``. Never a module-level counter (breaks server-render hydration), never
`Math.random()` (changes every render), never a hard-coded id (duplicates on a second
instance). Point `aria-describedby` at the help text *and* the error id, space-separated, and
drop the error id when there is no error.

**6.7 Disabled path.** A disabled control must still explain itself. Native `disabled` removes
the element from tab order, so a hover-only tooltip never reaches a keyboard user: either keep
it focusable with `aria-disabled="true"` and swallow activation, or put the reason in adjacent
always-visible text. Disabled fills use `surface-sunken` with `text-subtle` — verify 3:1, never
below. Prefer *not disabling*: a submit that says what is missing beats a dead button.

**6.8 Controlled-value restoration on cancel.** Any editor with a commit step snapshots the
pre-edit value **on open** (not on first keystroke) and restores it on Escape or Cancel — a
select restores the previous option, an inline cell the original text, a dialog every field. If
the restore would discard typed input, warn first (`references/affordances.md`).

---

## 7. Reach for the platform first

In order. Stop at the first rung that works.

1. **Native element.** `<button>`, `<a href>`, `<input>`, `<select>`, `<details>`,
   `<dialog>` with `showModal()`, `<progress>`, `<table>`. Free keyboard, focus, form
   participation, IME, and platform behaviour you will not reproduce.
2. **Native + light styling.** Style the native control rather than rebuilding it. A styled
   `<select>` beats a custom listbox for a 6-option field.
3. **A headless accessible primitive library** already in the project. Do not add a dependency
   to reach this rung without asking.
4. **Custom.** Only for the six cases below.

**The six cases where custom is genuinely justified:**

| # | Case | Why native cannot |
|---|---|---|
| 1 | Rich option rows — icon, two lines, a badge, a keyboard hint | `<option>` renders text only |
| 2 | Search/filter inside the menu, or grouped-and-filtered options | no native affordance for it |
| 3 | Virtualization for 100+ options or 1000+ rows | native renders everything |
| 4 | Multi-select that must show removable chips in the trigger | `<select multiple>` is a scrolling box users do not understand |
| 5 | Async loading — options fetched on open or per keystroke | no native loading or "no matches" state |
| 6 | A composite widget with no native equivalent at all: combobox, tree, data grid with in-cell editing, command palette, split pane, drag-reorder list | there is no element |

Not reasons: "the native one looks different across platforms" (that is `native-platform`
working), "we need a custom arrow" (style the native one), "the design has rounded corners" (a
radius is not a rewrite). If you build custom you have inherited the entire keyboard and ARIA
contract — write it in the doc comment first, then implement it.

---

## 8. Testing a component — 8 checks

Run all eight, in this order, before calling it done. Record the result; "looks right" is not
a result.

| # | Check | How | Fails when |
|---|---|---|---|
| 1 | **Keyboard only** | unplug the mouse. Tab to it, operate it, leave it | any action unreachable; focus invisible; focus lost after close |
| 2 | **Screen reader name / role / state** | read the accessibility tree (browser devtools) or a screen reader | name is "button"; state (expanded/selected/invalid) missing; error text not announced |
| 3 | **200% zoom** | browser zoom 200% at 1280px | text clipped, controls overlap, sticky header eats the content |
| 4 | **320px** | narrow the viewport to 320px | horizontal scrollbar, truncated action, modal wider than the screen |
| 5 | **Longest string** | 47-character unbroken token, a 2-line label, a 4-digit count | container grows off-screen, label collides with the badge, button width jumps |
| 6 | **Disabled interaction** | click it, Tab to it, hit Enter | it activates anyway; no explanation available; disabled text under 3:1 |
| 7 | **Rapid double-activation** | double-click submit; press Enter twice fast | two requests sent; two dialogs stacked; loading state races the result |
| 8 | **Reduced motion** | OS reduce-motion on | animation still runs, or the state change stops happening at all (durations must collapse to 0ms, not be deleted) |

Then the mechanical gate, which is not optional:

```bash
python scripts/audit_ui.py src/components/
python scripts/tokens.py contrast --tokens assets/tokens/app.json
```

Both exit 0. `audit_ui.py --explain <RULE_ID>` for the rationale behind a finding. A finding
is fixed in the component or the token file — never by adding an exemption.
