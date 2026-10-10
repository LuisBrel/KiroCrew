# Select and menu

This file owns every popup list of choices: native `<select>`, custom single/multi-select listbox, action menu,
filterable combobox. It loads in Mode E when the request mentions a select, dropdown, picker, menu, "…" overflow,
or option list. Values come from `references/tokens.md`, focus rules from `references/interaction.md`, state names
from `references/states.md`; filter *chips* outside the menu belong to `references/affordances.md`.

## 1. Pick the pattern — native wins more often than you assume

| Situation (read down, stop at the first match) | Build |
|---|---|
| One value from ≤ 15 plain text options; no icons, descriptions or filter | **native `<select>`** |
| Rows need icons, two lines, badges, descriptions, or > 15 items with groups | **listbox** (§4, §14) |
| Rows are *verbs* — Rename, Duplicate, Delete | **menu** (§2) |
| > ~25 options and the user knows the name they want | **combobox** = input + filtered listbox (§10) |

**The failure this table prevents:** you are about to write 300 lines of custom listbox for "Status: Active /
Paused / Archived". Don't. Native `<select>` gives you, free and correct on every platform: the OS picker on iOS
and Android, form autofill, `required` validation, type-ahead, screen-reader announcement, 200% zoom,
forced-colors mode, and a popup that never lands off-screen. A custom listbox re-implements all of it, and that is
where the bugs live. Native genuinely cannot do: arbitrary markup in a row; usable multi-select (`<select
multiple>` needs Ctrl-click and fails usability testing); an in-menu filter; a checkmark you control; per-option
descriptions; virtualization; an identical popup across browsers — those are the only reasons to leave. The closed
box is fully styleable (`appearance: none` plus your own caret); the open dropdown is not, except via newer
Chromium customizable-select CSS — verify support and keep the fallback.

```html
<!-- WRONG: a div pretending to be a select -->
<div class="rounded-sm border p-2" onclick="toggleMenu()">Active ▾</div>
<!-- RIGHT -->
<label for="status" class="block text-body-sm text-text">Status</label>
<select id="status" name="status" class="h-[var(--row-height)] w-full appearance-none
        rounded-sm border border-border bg-surface px-3 text-body text-text">
  <optgroup label="Running"><option value="active">Active</option></optgroup>
  <optgroup label="Stopped"><option value="paused">Paused</option></optgroup>
</select>
```
*Diagnosis: WRONG has no role, no keyboard path, no label association, no submitted value, and a click
handler on a div — four separate `audit_ui.py` findings. `<optgroup>` is the native group header, already
announced correctly.*

## 2. Three ARIA contracts — never mix them

Choosing wrong is the most common structural error here: the visuals are nearly identical, the semantics are not.

| | **Menu** | **Listbox** | **Combobox** |
|---|---|---|---|
| Rows are | actions | values | values, filtered by typing |
| Popup role | `menu` | `listbox` | `listbox` |
| Row role | `menuitem` / `menuitemcheckbox` / `menuitemradio` | `option` | `option` |
| Trigger | `<button aria-haspopup="menu" aria-expanded>` | `<button aria-haspopup="listbox" aria-expanded aria-controls>` | `<input role="combobox" aria-expanded aria-controls aria-autocomplete="list">` |
| Selection | `aria-checked` (checkbox/radio items only) | `aria-selected` on every option | `aria-selected` |
| Multi (§7) | rare; `menuitemcheckbox` | `aria-multiselectable="true"` on the listbox | same |
| Closes on activate | always | single-select yes, multi no | single-select yes |

All three group with `role="group"` + `aria-labelledby` (§4). Two rules follow and are routinely broken.
**Never `aria-selected` on a `menuitem`** — if a row can be "the current one" it is not a menu; Compact /
Default / Comfortable is `menuitemradio` + `aria-checked`, or a listbox. **Never a `<button>` inside
`role="option"`** — the option *is* the control, and a nested button makes a tab stop the arrow model cannot
reach. Extra row actions belong in a table row.

## 3. The trigger

| Property | Value |
|---|---|
| Height / padding | `var(--row-height)` (32/40/48 by density); `px-3`, `pr-8` to clear the caret |
| Caret / border | 16px chevron in `text-text-muted`, rotates 180° over `duration-fast` on open; `border` → `border-strong` on hover and while open |
| Focus | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` on `:focus-visible` |
| Unset / set | placeholder in `text-subtle` / the **current value** in `text` — never "1 selected" for single-select |
| Overflow | `truncate` the value span only, full text via `title`; the caret must not be pushed out |
| Width | fixed or `w-full`. **Never sized to its content** — it resizes on every change |

```tsx
// WRONG
<button className="w-auto">{value ? value : 'Select a region'}</button>
// RIGHT — section 14 reuses this markup verbatim
<button aria-haspopup="listbox" aria-expanded={open} aria-controls={listId}
        className="flex h-[var(--row-height)] w-full items-center gap-2 rounded-sm border
                   border-border bg-surface px-3 text-body hover:border-border-strong
                   focus-visible:outline-2 focus-visible:outline-offset-2
                   focus-visible:outline-focus-ring">
  <span className={`flex-1 truncate text-left ${value ? 'text-text' : 'text-text-subtle'}`}>
    {label ?? 'Select a region'}</span>
  <ChevronDown aria-hidden="true" className="size-4 shrink-0 text-text-muted" />
</button>
```
*Diagnosis: WRONG jumps width between "US" and "Asia Pacific (Tokyo)"; no `aria-expanded`, so a screen-reader
user is never told a popup exists; no truncation, so a long value breaks the row; one color for placeholder and
value, so unset looks identical to set.*

## 4. Group headers and separators

A header names a category. A separator says "different kind of thing" with no name to give. Use a header when two
words are true of every row beneath it; a separator when they are not, or when the group has one member.

**Header rules, all five load-bearing:**
1. Not focusable — no `tabindex`, no arrow stop, skipped by type-ahead.
2. Not selectable — no `aria-selected`, no click handler, no hover wash.
3. `role="group"` wraps header **and** its options; header has an `id`, group has `aria-labelledby` pointing at
   it. Without this the header is decoration and a screen-reader user hears eleven ungrouped options.
4. Never a header with zero visible options — hide the group when its rows are all filtered out.
5. Exact treatment: **uppercase, 11px, weight 600, `letter-spacing: 0.04em`, `text-subtle`, `padding: 8px 12px
   4px`.** 8px above, 4px below: the header belongs to the rows under it (`tokens.md` §7, 2:1 grouping). This is
   the one sanctioned 11px in the system, legal because it is a non-essential label at the 3:1 tier, not body
   copy (`tokens.md` §6).

```tsx
// WRONG
<div className="px-3 py-2 text-xs font-bold uppercase text-text">Recently used</div>
<div role="option" ...>us-east-1</div>
// RIGHT
<div role="group" aria-labelledby={`${uid}-g0`}>
  <div id={`${uid}-g0`} role="presentation"
       className="sticky top-0 z-raised bg-surface-raised px-3 pb-1 pt-2 text-[11px]
                  font-semibold uppercase tracking-[0.04em] text-text-subtle">Recently used</div>
  <div role="option" ...>us-east-1</div>
</div>
```
*Diagnosis: WRONG leaves the header outside any `role="group"`, so grouping exists only for sighted users;
`text-text` makes the header compete with its own options; symmetric `py-2` detaches it from the rows it
labels.*

**Sticky headers.** In a scrolling menu over ~240px with 3+ groups, make each header `sticky top-0` with an
**opaque** `bg-surface-raised` — transparent means options slide visibly under the text and it reads as broken. Add
`z-raised` (10). Not sticky in a menu that does not scroll: no effect, one more stacking context to debug.

**Separators.** `role="separator"` on a div with `h-px my-1 bg-border`, never focusable, never between a header and
its first row. Prefer a separator when the group is one item, when the grouping is about consequence (destructive
actions last, always separated), or when the best name you have is "Other" / "More" / "Misc".

## 5. The complete keyboard model

Implement every row. `X` = not applicable.

| Key | Closed trigger | Open listbox | Open menu | Combobox input |
|---|---|---|---|---|
| `Enter` | open, focus selected (else first) | commit active, close, focus trigger | activate, close, focus trigger | commit active, close |
| `Space` | open | commit **if the type-ahead buffer is empty**, else append `" "` | activate | append `" "`, never commits |
| `ArrowDown`/`ArrowUp` | open, focus selected (else first/last) | next / prev **enabled** option | next / prev item | open if closed, else move |
| `Home`/`End` | X | first / last enabled option | first / last item | move the caret — do not steal it |
| `PageDown`/`PageUp` | X | ±10 options | X | ±10 options |
| printable char | open + type-ahead | type-ahead (§5.1) | type-ahead | filters the list |
| `Escape` | X | **close, restore previous value**, focus trigger | close, focus trigger | 1st clears text, 2nd closes and restores |
| `Tab`/`Shift+Tab` | normal traversal | **commit active**, close, focus moves on | close, focus moves on | commit, close, move on |
| `Alt+ArrowDown` | open | X | X | open unfiltered |
| click outside | X | close, **keep the previous value** | close | close, keep previous |

**Arrows do NOT wrap in a listbox; they DO wrap in a menu.** Mechanism, not taste: a listbox is a scrolling
range, so wrapping from option 40 to option 1 teleports the viewport and the user loses their place —
desktop native `<select>` also stops at the ends, and `Home`/`End` is the explicit jump. A menu has 4–8 items
all visible with no scroll, so wrapping is the fast path to the last item and nothing moves.

**Escape restores, Tab commits, click-outside restores.** `Escape` is the universal "I did not mean to" and must
be non-destructive. `Tab` is deliberate forward progress — a user who arrowed to Paused and pressed Tab meant
Paused, and discarding it there is the most-complained-about select bug there is. Click-outside is ambiguous, so
it takes the safe reading. Use these three everywhere; do not invent a fourth.

**5.1 Type-ahead.** Buffer resets **700ms** after the last keystroke (500–1000ms is defensible; pick one number and
use it everywhere) and on close. Match is `startsWith`, case- and diacritic-insensitive, on the visible label —
not substring, which makes single keystrokes jump unpredictably. A repeated character (`p`,`p`,`p`) cycles options
starting with `p`; different characters extend the buffer. Type-ahead **moves the active option and does not
commit.** Skip disabled rows and headers. Once a filter field exists (§10) type-ahead is gone — two consumers of
one keystroke is a bug you will chase for an hour.

## 6. Selection is a check mark, not a highlight

The active-descendant highlight and the selected state must be visible at once: the user arrows past the option
they already chose (highlight moves, check stays). Selection by background color alone is erased by the highlight.

| State | Visual | ARIA |
|---|---|---|
| Selected | 16px check in the leading 20px gutter, `text-accent`; label weight 600 | `aria-selected="true"` |
| Active (keyboard or hover) | `bg-surface-sunken` full-row wash | listbox's `aria-activedescendant` = its `id` |
| Selected **and** active | both, simultaneously: check plus wash | both |
| Unselected | gutter empty but reserved, so the label never shifts | `aria-selected="false"` |

```tsx
// WRONG — selection by color alone, and lost the moment the row is hovered
<div role="option" className={sel ? 'bg-accent text-accent-text' : 'hover:bg-accent'}>
// RIGHT — section 14's `row` adds id / aria-disabled / mouse handlers to this
<div role="option" aria-selected={sel}
     className={`flex h-[var(--row-height)] cursor-default items-center gap-2 px-3 text-body
                 ${act ? 'bg-surface-sunken' : ''} ${sel ? 'font-semibold' : ''}`}>
  <Check aria-hidden="true" className={`size-4 shrink-0 text-accent ${sel ? '' : 'invisible'}`} />
  <span className="truncate" title={opt.label}>{opt.label}</span>
</div>
```
*Diagnosis: WRONG reuses `bg-accent` for selected and hovered, so hovering any row makes it look chosen; it
conveys state by color alone (WCAG 1.4.1); it has no `aria-selected`, so the state does not exist for assistive
tech. `invisible` beats conditional rendering — the gutter stays reserved.*

## 7. Multi-select

- Rows become **checkboxes** (16px square in the leading gutter), `aria-selected` per option,
  `aria-multiselectable="true"` on the listbox. As a menu: `menuitemcheckbox` + `aria-checked`.
- The menu **stays open** on every toggle. Closing after one pick turns five choices into five round trips; it is
  the most common multi-select bug.
- Trigger: 0 → placeholder, 1 → that label, 2+ → `3 selected`. Do not comma-join values in a fixed-width trigger;
  `us-east-1, us-we…` tells the user less than a count.
- **Select all** at the top above a separator, three states: unchecked / `indeterminate` / checked. Real checkbox
  → set the `indeterminate` DOM property; custom row → `aria-checked="mixed"`. Label it `Select all (247)`.
- **Never reorder options because of selection.** Hoisting checked rows changes what is under the pointer between
  two clicks. Order is fixed at open; show choices as chips outside the menu.
- `Shift+click` selects the range from the last-clicked row — cheap, expected in data tools. Provide
  **Clear (3)** in the footer or beside the trigger; deselecting seven things one at a time is not a path.

## 8. Disabled options

Always `aria-disabled="true"` on the option, kept in the DOM; the HTML `disabled` attribute does nothing on a div.
Visual: `text-subtle`, empty gutter, no hover wash, `cursor: default`. **Listbox: arrows and type-ahead skip
disabled options. Menu: disabled items stay focusable** — a menu item's unavailability is information worth
reading, while an unpickable value is noise on the way to a pickable one. Say why in the row when it is not
obvious: `Archived (read-only)` beats a grey row (`references/content.md` owns wording). If *every* option is
disabled, disable the trigger and put the reason beside it — never open an all-grey menu.

## 9. Positioning, portal, z-index

| Concern | Rule |
|---|---|
| Anchor | left edge and width aligned to the trigger, 4px gap below it. **Never narrower than the trigger** — wider is normal when options exceed the current value |
| Max width / height | `min(560px, 100vw - 32px)`; `min(320px, space-to-edge - 16px)` then `overflow-y: auto` |
| Flip / shift | space below < 200px and space above greater → open upward, bottom edge on the trigger's top. Clamp horizontally to keep 16px viewport margin; never let the menu leave the screen |
| Ancestor scrolls | reposition **or** close — pick one. A menu floating detached mid-page is worse than either |
| Scroll into view | on every keyboard move, scroll the active option in with nearest-edge alignment, so arrowing moves one row instead of re-centering the list |
| Surface | `bg-surface-raised`, `border border-border`, `radius-md`, `shadow-md`. In dark mode the border is the only edge — shadows are `none` (`tokens.md` §8) |
| Motion | open `opacity 0→1` + `translateY(-4px)→0`, `duration-base`, `--ease-enter`; close `duration-fast`, `--ease-exit`. Never animate height or width |
| Layer | `z-overlay` (1000). A menu inside a modal still uses `z-overlay` — the modal owns the stacking context. `z-index: 9999` is a `TOKEN003` finding |
| Portal | render to `document.body` when an ancestor has `overflow: hidden/auto`, `transform`, `filter` or `contain`, or the menu is clipped. Cost: forward the label by `id` and manage focus return manually, because the DOM parent is gone |

Browsers are adding first-class anchor positioning and a top-layer popover mechanism that remove the clipping
problem without a portal. Confirm support in your target matrix; keep a measured fallback.

## 10. The in-menu filter

**Add a filter field above the options past ~10 items.** Below 10 it is one more thing to read, and type-ahead
is faster.

| Rule | Value |
|---|---|
| Field | pinned above the scroll area with a bottom `border`; `h-[var(--row-height)]`, no border of its own, placeholder `Filter regions…`, **plus** a real `aria-label` — the placeholder is not the label |
| Autofocus | yes — the one correct autofocus, since the popup exists only to be filtered |
| Match | case- and diacritic-insensitive substring on the label **plus** attached keywords (`us-east-1` should match "virginia") |
| Arrows while typing | **keep working.** Down/Up move the active option in the filtered list while the caret stays in the field — needs `aria-activedescendant` on the input, not DOM focus on the row |
| Debounce / count | none for local filtering, 200ms only if it hits the network; announce `12 of 247 options` in a polite live region |
| Never hide the selected option | if the current value does not match, keep it pinned at the top under a `Current` header, or the user cannot see what they are about to change |
| No matches / clearing | a **row**, not a toast: `No regions match "eu-west-9"` + `Clear filter` (`states.md` §4). `Escape` clears then closes; an `✕` appears once non-empty, with a 44×44 hit area |

```tsx
// WRONG
<input placeholder="Search" onChange={e => setQ(e.target.value)} />
{opts.filter(o => o.label.includes(q)).map(...)}   /* renders nothing when empty */
// RIGHT
<input value={q} onChange={e => { setQ(e.target.value); setActive(0); }}
       role="combobox" aria-label="Filter regions" aria-controls={listId}
       aria-expanded="true" aria-activedescendant={optId(active)} autoFocus
       className="h-[var(--row-height)] w-full border-b border-border bg-surface-raised
                  px-3 text-body text-text placeholder:text-text-subtle" />
{shown.length === 0 && (
  <p className="px-3 py-4 text-body-sm text-text-muted">No regions match “{q}”.</p>)}
```
*Diagnosis: WRONG is case-sensitive (`includes` misses "US-East"), renders literally nothing on a no-match
query so the menu looks broken, uses a placeholder as the label, leaves the active index pointing at a
filtered-out row, and gives the keyboard user no route to the results.*

**Virtualize above ~100 options:** render a windowed slice, hold the container height with a spacer, and scroll the
window *before* setting `aria-activedescendant` so the id always resolves to a mounted node. **State the cost:
browser `Ctrl+F` can no longer find an option**, because it is not in the DOM — which is why the in-menu filter is
mandatory once you virtualize. It replaces `Ctrl+F`.

## 11. Mobile

Three patterns, by option shape. **Plain values, any count → native `<select>`**: the OS picker is thumb-reachable
and free. **Rich rows, ≤ 8 → bottom sheet**: 48px rows, 16px gutters, a drag handle, `Cancel` in the header. **Rich
rows > 8, or filterable → full-screen panel**, filter at the top, keyboard already up. Never render a 240px desktop
popup on a 360px screen: it lands under the thumb, rows are 32px, and the page behind it scrolls. Rows are **44×44
minimum** hit area on touch at every density (`tokens.md` §7). A bottom sheet locks background scroll and pads its
footer with `env(safe-area-inset-bottom)`.

## 12. Async option lists — every state below is required

| State | What renders |
|---|---|
| Loading, first open | open **immediately** at a fixed 3-row height with skeleton rows at the final row height. Never a spinner over a collapsed box, never delay the open — the user pressed the trigger and needs feedback inside 150ms |
| Loading, refresh | the cached options plus a 2px indeterminate bar under the filter. Do not blank the list |
| Error | one row: `Could not load regions.` + `Retry`. Menu stays open, trigger keeps its value, do not close and toast |
| Empty | truly zero → `No regions available yet` + the action that creates one, if there is one. Filtered to nothing → §10, a *different* message with `Clear filter` |
| Slow | skeleton holds; at 10s switch to the error row. A skeleton that never resolves reads as a frozen app |

If the options are cheap and known at build time, fetch them **before** the trigger is opened. A picker that
hangs 400ms on every open is worse than a 4KB payload.

## 13. State matrix

Gate 2 needs every cell. `—` = cannot occur.

| | Trigger | Option row | Filter field | Popup |
|---|---|---|---|---|
| default | `border`, value or placeholder | `text`, gutter reserved | placeholder `text-subtle` | `surface-raised` + `border` + `shadow-md` |
| hover / pressed | `border-strong`, no fill change | `bg-surface-sunken` wash, plus the check if selected | — | — |
| focus-visible | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` | ring on the **listbox**; row shows via wash + `aria-activedescendant` | same outline, inset 2px so it is not clipped | — |
| disabled | `text-subtle` on `surface-sunken`, `aria-disabled`, no popup | `text-subtle`, no wash, arrows skip (listbox) | disabled while loading | — |
| loading / error | caret → 16px spinner, still interactive; on error `border-danger` + a message under the trigger | skeleton row, then the retry row | usable, unchanged | fixed 3-row height |
| selected / open | the value, or `N selected` for multi; while open `border-strong`, `aria-expanded="true"`, caret rotated | check + weight 600 + `aria-selected="true"` | autofocused | mounted, positioned, flipped if needed |
| indeterminate / read-only | read-only: plain text, no caret, no popup | indeterminate: select-all only, `aria-checked="mixed"` | — | — |
| empty set / overflow | empty: disabled + reason. Long value: truncates, full text on hover/focus | one line, `title` carries the full text | hidden when empty | one explanatory row; else `max-h` + scroll + sticky headers |

## 14. Worked example — single-select listbox with group headers

Tokens only. `optId`, `enabled` and the type-ahead buffer are the three usually omitted. Two blocks are referenced
rather than repeated: the trigger is §3's RIGHT block, each option row's visuals are §6's.

```tsx
import { useEffect, useId, useRef, useState } from 'react';
type Opt = { value: string; label: string; group: string; disabled?: boolean };
const HEAD = 'sticky top-0 bg-surface-raised px-3 pb-1 pt-2 text-[11px] font-semibold ' +
             'uppercase tracking-[0.04em] text-text-subtle';

export function Select({ options, value, onChange, labelId, placeholder = 'Select…' }:
  { options: Opt[]; value: string | null; onChange: (v: string) => void;
    labelId: string; placeholder?: string }) {
  const uid = useId(), listId = `${uid}-list`, optId = (i: number) => `${uid}-o${i}`;
  const [open, setOpen] = useState(false), [active, setActive] = useState(0);
  const btn = useRef<HTMLButtonElement>(null), list = useRef<HTMLDivElement>(null);
  const buf = useRef({ s: '', at: 0 });
  const enabled = options.flatMap((o, i) => (o.disabled ? [] : [i]));   // arrows skip disabled
  const sel = options.findIndex(o => o.value === value);
  const groups = [...new Set(options.map(o => o.group))];
  const first = () => (sel >= 0 ? sel : enabled[0]);

  useEffect(() => {   // focus the list, then keep the active row on screen (nearest = one row)
    if (!open) return;
    list.current?.focus();
    document.getElementById(optId(active))?.scrollIntoView({ block: 'nearest' });
  }, [open, active]);

  const openAt = (i: number) => { setActive(i); setOpen(true); };
  const close = (commit: number | null) => {        // null = Escape / outside: restore
    if (commit !== null && !options[commit].disabled) onChange(options[commit].value);
    setOpen(false); buf.current.s = ''; btn.current?.focus();
  };
  const step = (d: 1 | -1) => {                     // clamped, not wrapped — section 5
    const p = enabled.indexOf(active);
    setActive(enabled[Math.min(Math.max(p + d, 0), enabled.length - 1)] ?? active);
  };
  const onKey = (e: React.KeyboardEvent) => {       // the section 5 table, in code
    const k = e.key;
    if (k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); step(k === 'ArrowUp' ? -1 : 1); }
    else if (k === 'Home') { e.preventDefault(); setActive(enabled[0]); }
    else if (k === 'End') { e.preventDefault(); setActive(enabled[enabled.length - 1]); }
    else if (k === 'Enter' || (k === ' ' && !buf.current.s)) { e.preventDefault(); close(active); }
    else if (k === 'Escape') { e.preventDefault(); close(null); }     // restores
    else if (k === 'Tab') { close(active); }                          // commits, focus moves on
    else if (k.length === 1) {                                       // type-ahead, 700ms buffer
      const now = Date.now();
      buf.current.s = (now - buf.current.at < 700 ? buf.current.s : '') + k.toLowerCase();
      buf.current.at = now;
      const hit = enabled.find(i => options[i].label.toLowerCase().startsWith(buf.current.s));
      if (hit !== undefined) setActive(hit);                          // moves, never commits
    }
  };
  const row = (o: Opt, i: number) => (              // section 6's row + wiring
    <div key={o.value} id={optId(i)} role="option" aria-selected={i === sel}
      aria-disabled={o.disabled || undefined}
      onMouseEnter={() => !o.disabled && setActive(i)}
      onMouseDown={e => { e.preventDefault(); if (!o.disabled) close(i); }}
      className={`…section 6, plus ${o.disabled ? 'text-text-subtle' : 'text-text'}…`} />);

  return (
    <div className="relative">
      {/* trigger: section 3's button + ref={btn} aria-labelledby={labelId}
          aria-controls={open ? listId : undefined} onClick={() => openAt(first())}
          onKeyDown ArrowDown/ArrowUp → e.preventDefault(); openAt(first()) */}
      {open && <>
        <div className="fixed inset-0 z-overlay" onMouseDown={() => close(null)} />
        <div ref={list} id={listId} role="listbox" tabIndex={-1} aria-labelledby={labelId}
          aria-activedescendant={optId(active)} onKeyDown={onKey}
          className="absolute left-0 top-[calc(100%+4px)] z-overlay max-h-80 w-full min-w-full
            overflow-y-auto rounded-md border border-border bg-surface-raised py-1 shadow-md
            focus-visible:outline-none">
          {groups.map((g, gi) => (
            <div key={g} role="group" aria-labelledby={`${uid}-g${gi}`}>
              <div id={`${uid}-g${gi}`} role="presentation" className={HEAD}>{g}</div>
              {options.map((o, i) => (o.group === g ? row(o, i) : null))}
            </div>))}
        </div></>}
    </div>);
}
```
Choices a reviewer will ask about: `onMouseDown` + `preventDefault` instead of `onClick`, so the listbox never
loses DOM focus mid-interaction; the full-screen sibling div catches outside clicks without a document listener;
`aria-labelledby={labelId}` on both trigger and listbox, so the popup stays named even when portalled away.

## 15. What a headless library replaces

If the project already depends on a headless primitive (Radix Select/DropdownMenu, Headless UI Listbox/Menu,
Ariakit, React Aria `useSelect`), **use it.** It replaces §5's key handler, §9's positioning and flipping, the
portal, the focus return, and the `aria-activedescendant` bookkeeping — roughly the top two thirds of §14 — and it
is tested against real screen readers on browsers you do not have. It does **not** give you, and you still own:
the header treatment in §4, check-plus-highlight in §6, trigger truncation in §3, filter behaviour in §10, disabled
copy in §8, the async states in §12, and every value from a token. Those are the parts a reviewer notices. Do not
add a dependency for a 3-option select — that is what §1 row 1 is for.

## 16. Checklist — 14 items

| # | Item | §|
|---|---|---|
| 1 | Pattern chosen from the table, with native `<select>` ruled out for a stated reason | 1 |
| 2 | Right ARIA family; no `aria-selected` on a `menuitem`, no button inside an option | 2 |
| 3 | Trigger has `aria-haspopup` + `aria-expanded`, shows the current value once chosen, truncates without pushing the caret out, never resizes with its content | 3 |
| 4 | Every group is `role="group"` + `aria-labelledby`; headers 11px/600/uppercase/`text-subtle` at `8px 12px 4px`, not focusable, not selectable, hidden when all their rows are filtered | 4 |
| 5 | Sticky headers (opaque, `z-raised`) on a scrolling menu with 3+ groups; separators `role="separator"`, destructive actions last behind one | 4 |
| 6 | Enter/Space open, arrows clamp in a listbox and wrap in a menu, Home/End, PageUp/PageDown, 700ms type-ahead that moves but never commits | 5 |
| 7 | Escape closes and restores; Tab commits and moves on; click-outside restores; focus returns to the trigger on every close path | 5 |
| 8 | Selection is a check mark **plus** `aria-selected`, with a separate active-row wash; both show at once | 6 |
| 9 | Multi-select stays open, trigger reads `N selected`, select-all has an indeterminate state, a clear-all exists, options never reorder under the user | 7 |
| 10 | Disabled options keep `aria-disabled` and stay in the DOM; skipped by arrows in a listbox, focusable in a menu; the reason is visible when not obvious | 8 |
| 11 | Past ~10 options: filter field, autofocused, labelled, arrows still working, no-matches row, selected option never filtered out of sight. Past ~100: virtualized, `Ctrl+F` loss stated | 10 |
| 12 | Never narrower than the trigger, `max-height` + scroll, flips near the bottom edge, active option scrolled into view on every keyboard move, `z-overlay`, portalled if clipped | 9 |
| 13 | Mobile path decided; async loading, error and both empty rows built | 11, 12 |
| 14 | The state matrix has no empty cell and `python scripts/audit_ui.py <dir>` exits 0 | 13 |
