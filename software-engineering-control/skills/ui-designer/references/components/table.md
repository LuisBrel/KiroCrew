# Data tables

This file owns every decision in a row-and-column data display: markup, sticky edges, column sizing, alignment, row
states, selection, sorting, row actions, volume strategy, loading, empty states, mobile, persistence. It loads in
Mode E whenever the request involves a table, grid, list-of-records, or "show me the data". Tokens:
`references/tokens.md`. States: `references/states.md`. Keyboard: `references/interaction.md`.

Tables are the component models get most wrong, because the happy path — twelve short rows of clean data — hides
every failure. Design for 340 rows, one 61-character name, a null, and a keyboard.

## 1. Markup: a real `<table>`, and what a div grid costs

```tsx
// WRONG
<div className="grid grid-cols-4">
  <div className="font-semibold">Name</div><div className="font-semibold">Status</div>
  {rows.map(r => <><div>{r.name}</div><div>{r.status}</div></>)}</div>
// RIGHT
<table className="w-full table-fixed border-separate border-spacing-0 text-body-sm">
  <caption className="sr-only">Deployments, sorted by started descending</caption>
  <thead><tr><th scope="col" className="text-left">Name</th>
             <th scope="col" className="text-left">Status</th></tr></thead>
  <tbody>{rows.map(r => (<tr key={r.id}>
    <th scope="row" className="text-left font-normal">{r.name}</th>
    <td>{r.status}</td></tr>))}</tbody></table>
```

*Diagnosis: the div grid loses the header/cell relationship, so a screen reader reads 24 unlabelled strings with no
"Status, column 2 of 4, row 12 of 340". It also loses `aria-sort`, `scope`, `colSpan`, and pasting into a spreadsheet
(a real table pastes as cells). It gains nothing.*

| Requirement | Markup |
|---|---|
| Read-only data; sortable, selectable, clickable rows | plain `<table>`. **Default** |
| Cell-level arrow-key focus, inline editing, spreadsheet paste | `role="grid"` |

**`role="grid"` is a promise, not a label.** It obliges you to ship one tab stop for the whole table, arrow keys
moving a roving `tabindex` cell to cell, Home/End to row ends, Ctrl+Home/End to the corners, Enter to edit, Escape to
cancel. Without that it is worse than no role: assistive tech stops announcing a table *and* the promised keys do
nothing. Not building a spreadsheet? Skip it.

Also: `<caption>` always, `sr-only` when a visible heading already names the table — then the caption carries the
current sort, which a heading cannot. `scope="row"` with `font-normal` on the one cell that identifies the row.
`aria-rowcount` plus per-row `aria-rowindex` **only** when the DOM lacks rows; otherwise the browser is already
correct. Never nest a table in a cell — use an expandable row (§9).

## 2. Sticky header, sticky first column, and the border bug

**`border-collapse: collapse` and `position: sticky` are incompatible.** Collapsed borders belong to
the table, not the cell, so a sticky `<th>` scrolls its own bottom border away and rows show through
the 1px gap.

```css
/* WRONG */
table { border-collapse: collapse; }
thead th { position: sticky; top: 0; }        /* border vanishes on scroll */
/* RIGHT */
table { border-collapse: separate; border-spacing: 0; }
thead th { position: sticky; top: 0; z-index: var(--z-sticky);   /* 100 */
  background: var(--color-surface-sunken);                       /* opaque — required */
  box-shadow: inset 0 -1px 0 var(--color-border); }               /* the "border" */
tbody td, tbody th { box-shadow: inset 0 -1px 0 var(--color-border); }
```

Four more rules, each a separate bug if missed. The header must be **opaque** — `bg-white/80` lets rows bleed through
at 1.2:1. **`overflow: hidden` on an ancestor kills `sticky`**: it resolves against the nearest scrolling ancestor, so
the wrapper added for rounded corners sticks the header to something that never scrolls. **No resting shadow** — a
`shadow-sm` header looks detached, so default to the inset border alone and add a shadow only when toggled by an
`IntersectionObserver` on a 1px sentinel above the table. And **`scroll-margin-top`** on rows equal to header height,
or "scroll into view" hides the row under it.

**Sticky first column** — only when horizontal scroll genuinely exists (§12 option 1). Layers: every `thead th` is
`sticky top-0` at `z-sticky` (100); each `tbody` first cell is `sticky left-0` at `z-raised` (10); the header's own
first cell inherits the `thead` rule and already wins at 100, so **do not invent a 7th layer.** The frozen cell needs
an opaque background *matching its row state* (apply the selected wash to it too, or it reads as unselected) and a
seam: `inset -1px 0 0 var(--color-border)` at rest plus `4px 0 6px -4px rgba(16,22,26,.14)` while `scrollLeft > 0`.
Dark mode: drop the shadow, keep the seam.

## 3. Column sizing

| | `table-layout: auto` | `table-layout: fixed` |
|---|---|---|
| Widths from | every cell's content | `<colgroup>` / first row |
| Long value | stretches its column, squeezes others | truncates in place |
| Page 2 with other data | **columns jump** | identical |
| Use when | ≤ 30 rows, unknown content, no sticky column | paginated, virtualized, resizable, or sticky-column |

Default to `fixed` with an explicit `<colgroup>`, then: a **min-width per column** so nothing collapses to nothing
(44px checkbox, 80px short enum, 120px date, 160px name); **exactly one column flexes** — `width: auto` on the longest
free-text column, because two flexing columns means neither is predictable; `%` for a container-filling table and `px`
inside a horizontal scroller, never mixed in one `<colgroup>`; truncate on the cell (`overflow-hidden text-ellipsis
whitespace-nowrap` plus `title`) while keeping the text selectable (§14). Two-line wrapping is fine in `comfortable`,
forbidden in `compact` where uneven row heights break virtualization.

## 4. Alignment — a closed set, no judgement calls

| Content | Align | Extra |
|---|---|---|
| Text, names, enums, tags | left | header matches the cell |
| Numbers, money, %, counts, durations, bytes | **right** | `tabular-nums`, same decimal places down the column |
| Dates and timestamps | left | **one absolute format per table**, never mixed relative/absolute |
| Status / boolean | left | icon **plus** a word — never color alone |
| Checkbox | center | 44px column |
| Row actions | right | last column, fixed width |

```tsx
// WRONG
<td className="text-right">{r.cost.toFixed(2)}</td>   <td>{formatDistanceToNow(r.at)} ago</td>
// RIGHT
<td className="text-right tabular-nums">{usd.format(r.cost)}</td>   <td><time dateTime={r.at}>{dt.format(new Date(r.at))}</time></td>
```

*Diagnosis: without `tabular-nums` a right-aligned price column is visibly ragged, because proportional `1` is narrower
than `8`. Relative dates cannot be compared between rows, cannot be sorted by eye, and change meaning while the page
sits open — if relative time matters put it in the `title` of the absolute value, not the reverse.* Header alignment
always matches its column; a right-aligned number column under a left-aligned header is the commonest table
typography error.

## 5. Row state matrix

`selected` must not equal `hover`, or a user with 3 rows selected who moves the mouse cannot tell
which 3.

| State | Background | Edge | Motion | Notes |
|---|---|---|---|---|
| default | `surface` | `inset 0 -1px 0 border` | — | |
| hover | `neutral-100` (dark `neutral-800`) | unchanged | `background-color 120ms ease-out` | pointer only; suppress under `(hover: none)` |
| selected | `accent-50` (dark `accent-900`) | `inset 2px 0 0 accent` | 120ms | `aria-selected` only inside `role="grid"`; otherwise the checkbox's `checked` *is* the state |
| selected + hover | `accent-100` (dark `accent-800`) | `inset 2px 0 0 accent` | 120ms | must differ from both parents |
| focus-visible | unchanged | `outline: 2px solid var(--color-focus-ring); outline-offset: -2px` | none | negative offset so the scroll container cannot clip it |
| pressed | `neutral-200` | unchanged | `instant` 0ms | clickable rows only |
| disabled | `surface`, text `text-subtle` | unchanged | none | `aria-disabled="true"`, checkbox `disabled`, no hover, text still selectable |
| read-only | `surface`, text `text` | unchanged | — | **not** disabled: readable and sortable, just not editable. No dimming |
| newly added | `ok-50` → `surface` | `inset 2px 0 0 ok` | hold 1200ms then 240ms `ease-in` | under reduced-motion skip the fade, show a persistent "New" chip |
| error | `danger-50` | `inset 2px 0 0 danger` | none | reason as text in a cell or detail row; no `aria-invalid` on `<tr>` |
| pending write | `surface` at `opacity: .6` | unchanged | none | `aria-busy="true"` on the `<tr>` |
| expanded | `surface-raised` | no bottom border (joins its detail row) | 180ms | `aria-expanded` on the toggle button |

Ramp steps are legal here — washes with no contrast requirement of their own; text on top still comes from a
semantic token. **Zebra vs borders: pick one, never both.** Default is horizontal rules only. Add zebra
(`surface-raised` on `:nth-child(even)`) only when there are ≥ 6 columns *and* no selected-row wash, because
zebra + selection + hover is three competing backgrounds and the user decodes none of them. Vertical rules only
in `technical-dense` and `brutalist-clarity`.

## 6. Selection

```tsx
// WRONG
<td><input type="checkbox" onChange={() => toggle(r.id)} /></td>
<th><input type="checkbox" checked={all} onChange={selectAll} /></th>
// RIGHT
<td className="w-11 text-center"><input type="checkbox" checked={sel.has(r.id)}
  aria-label={`Select ${r.name}`} onChange={e => toggle(r.id, (e.nativeEvent as MouseEvent).shiftKey)} /></td>
<th scope="col" className="w-11 text-center"><input type="checkbox" checked={allOnPage}
  ref={el => { if (el) el.indeterminate = someOnPage; }}
  aria-label="Select all rows on this page" onChange={toggleAllOnPage} /></th>
```

*Diagnosis: an unlabelled checkbox is announced "checkbox, unchecked" 340 times with no clue what it selects.
`indeterminate` is a DOM property, not an attribute — `<input indeterminate>` and `indeterminate={true}` in JSX both do
nothing, which is why the ref assigns it. Without it, "3 of 40 selected" shows an unchecked header box that
selects-all-and-discards your 3 on first click.*

| Behaviour | Rule |
|---|---|
| Header checkbox scope | **current page only**, and the label says so |
| Select every match | a separate control appearing once a selection exists: "Select all 340 matching". Never the header box's silent job |
| Indeterminate | header box is indeterminate at 1..n-1 of the page |
| Count | "12 of 340 selected" in a `role="status"`, `Intl.NumberFormat` grouping |
| Bulk actions | a **persistent** bar (sticky bottom, or under the header) with the count, 1–3 actions, "Clear selection". Never a hover menu |
| Shift-click range | anchor = last row toggled without Shift. Shift+click sets every row between anchor and target to the anchor's **new** state — do not toggle each. Shift+Space does the same from the keyboard |
| Escape | clears the selection while the bulk bar has focus |

**What selection survives — pick one and say it in the UI.** *A — id set (default):* a `Set` of ids in state or the
URL, surviving paging, sorting, refresh; the count comes from the set, and a bulk action must warn that it hits rows
off screen. *B — page-scoped:* clears on page, sort, or filter change, legal only if you announce it ("Selection
cleared"). Silently keeping hidden rows selected while showing "3 selected" is the bug both models prevent.

## 7. Sorting

```tsx
// WRONG: <th onClick={() => sort('name')}>Name {dir === 'asc' ? '▲' : '▼'}</th>
// RIGHT
<th scope="col" aria-sort={active ? (dir === 'asc' ? 'ascending' : 'descending') : 'none'}>
  <button type="button" onClick={() => sortBy('name')} className="inline-flex h-11 w-full items-center gap-2
    text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring">
    Name<span aria-hidden="true">{active ? (dir === 'asc' ? '↑' : '↓') : '↕'}</span></button></th>
```

*Diagnosis: `onClick` on a `<th>` is unreachable by keyboard, has no role, no focus ring, no announced state.
And the ternary indicator lies — it draws ▲ or ▼ on every column, so all six look sorted.*

| Question | The answer for this desk |
|---|---|
| Multi-column sort? | **No — one column at a time.** Only on explicit request, via Shift+click, with visible "1↑ 2↓" order badges |
| Third click clears? | **No.** Cycle ascending → descending → ascending. A third state is undiscoverable and reads as broken. Offer "Reset" only when a meaningful default order exists (manual rank) |
| First click direction | text → ascending; numbers, dates, counts → **descending**. That is what "sort by date" means |
| Indicator | arrow **plus** `aria-sort`. Unsorted sortable columns show a `text-subtle` `↕` on hover/focus only, so the sorted column is the only solid arrow |
| Non-sortable columns | plain `<th>` text: no button, no `aria-sort` at all — not `aria-sort="none"` |
| Keyboard | header content is a `<button>`; Enter and Space sort; ring is `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` |
| Nulls | last in both directions, rendered as an em dash, never blank |
| Announcement | update the `<caption>` or a `role="status"` line to "Sorted by Name ascending" — `aria-sort` alone is not reliably announced on change |
| Where | client-side under 1000 rows; server-side above, URL as source of truth (`?sort=name&dir=asc`) |

## 8. Counts, and the two empty states

Show **"N of M"** with grouping: `1,240 of 12,908`. When N equals M show only the total (`12,908 deployments`) —
"12,908 of 12,908" reads as a bug. Put it above the table, left-aligned with column 1.

| | First-run empty (M = 0) | Filtered to nothing (M > 0, N = 0) |
|---|---|---|
| Header row | **hidden** — nothing to sort | **visible** — the user needs the columns and the sort |
| Filter chips | hidden | visible, still removable |
| Heading | "No deployments yet" | "No deployments match these filters" |
| Body | one sentence on what will appear here | echo the filters: "status: failed, last 7 days" |
| Action | the real create/import button | **"Clear all filters"** as the primary button |
| Count line | omitted | "0 of 340" |

Reusing one empty state for both is the failure: a user who filtered to nothing and is told "Get started by creating
your first deployment" believes their data is gone.

## 9. Row actions, and expandable rows

**Hover-only reveal fails three ways:** no hover on touch, so the action is unreachable; keyboard focus does
not trigger `:hover`, so a Tab user sees an empty column; and the column jumps 0 → 2 buttons on mouse-in.

| Pattern | Use when | Requirements |
|---|---|---|
| **A. Always-visible icon buttons**, last column | 1–2 actions | ≥ 44×44 hit area each, `aria-label` naming the row ("Retry api-gateway"), fixed column width |
| **B. Always-visible overflow `⋯` menu** | 3+ actions, or actions varying per row | `aria-label="Actions for api-gateway"`, `aria-haspopup="menu"`, `aria-expanded`; `role="menu"` with the full keyboard model; destructive item last, separated, `danger` |
| **C. Selection + bulk bar** (§6) | the action applies to many rows | still needs A or B for single-row actions |

The one permitted refinement: keep the buttons **rendered** and fade opacity `.55 → 1` on `:hover`, `:focus-within`, and
for selected rows — never `display: none`. Under `@media (hover: none)` force full opacity. Nothing moves; nothing is
unreachable.

```tsx
<td className="w-11"><button type="button" aria-expanded={open} aria-controls={`d-${r.id}`}
  aria-label={`${open ? 'Collapse' : 'Expand'} details for ${r.name}`} onClick={onToggle}>
  <Chevron aria-hidden="true" className={open ? 'rotate-90' : ''} /></button></td>
{open && <tr id={`d-${r.id}`}><td colSpan={COLS} className="bg-surface-raised p-4">…</td></tr>}   {/* colSpan = ALL columns */}
```

The toggle is a `<button>` in a fixed first column, never the whole row (a row click that both navigates and expands is
ambiguous). `colSpan` must equal the **total** column count including checkbox and actions columns. The chevron rotates
over `180ms ease-out`. The parent row drops its bottom border while expanded so the pair reads as one unit. Expansion
does not persist across pages, and collapsing must not move the page — anchor scroll to the parent row.

## 10. How many rows, and how

| Rows | Strategy | Also required |
|---|---|---|
| < 100 | render all | nothing. Do not paginate 40 rows |
| 100–1 000 | paginate **or** virtualize | page sizes 25/50/100, default 50, page in the URL |
| > 1 000 | **virtualize** + server-side sort, filter, page | `aria-rowcount`/`aria-rowindex`, uniform row heights, a search field |
| unbounded feed, no comparison | infinite scroll | feeds only — never with a footer, a total, or select-all |

**Infinite scroll costs three things**, so it is the wrong default here: the footer becomes unreachable, position is lost
on back-navigation, and there is no "page 7 of 12" to share. A "Load more" button gives the pattern without the trap.

**Virtualization breaks Ctrl+F.** Only rendered rows exist in the DOM, so find-in-page silently misses 990 of 1000 rows
and reports nothing for data that is right there. Apply at least the first two mitigations: (1) an always-present search
input above the table, focused by `/` and Cmd/Ctrl+K, searching **server-side across all rows** with a match count;
(2) state the scope beside it — "Searches all 12,908 rows"; (3) overscan 5–10 rows past the viewport; (4) an "Export
CSV" escape hatch for print and audit; (5) hijacking Cmd/Ctrl+F is acceptable **only** if your search covers all rows
and is discoverable, otherwise you removed a feature.

## 11. Loading and refresh are two different states

**First paint:** skeleton rows *inside* the real table using the real `<colgroup>`, so nothing shifts when data lands.
Count = min(page size, 8). Each cell holds a `neutral-200` bar at 60–90% of the column width, varied per column so it
reads as text and not a barcode. Pulse `opacity 1 → .6` over 1000ms; remove the pulse under
`prefers-reduced-motion: reduce`. `aria-busy="true"` on the table plus "Loading deployments" in an `sr-only`
`role="status"`.

```tsx
// WRONG — refresh: {isFetching ? <Skeleton rows={8} /> : <Rows data={data} />}
// RIGHT — refresh
<tbody aria-busy={isFetching} className={isFetching ? 'opacity-60 pointer-events-none' : ''}><Rows data={data} /></tbody>
```

*Diagnosis: swapping the tbody for a skeleton remounts every row, so `scrollTop` resets to 0, the open expanded row
closes, and any state keyed by position is lost. Dimming preserves identity — place, selection and expansion all
survive.* The refresh indicator lives in one fixed spot (next to the count line), never as a full-table overlay, and
nothing under 150ms shows one at all.

## 12. Mobile — four options, and when each is right

A table is a 2-D comparison instrument; a phone is 320–430px. Choose one. Do not shrink the font.

| Option | Right when | Cost / requirement |
|---|---|---|
| **1. Horizontal scroll of the real table** | ≥ 4 columns all needed, values scanned across | sticky first column (§2), edge shadow while `scrollLeft > 0`, focusable labelled scroll container (below) |
| **2. Column priority** | 5–12 columns with one clear primary | hide priority ≥ 3 under 768px, ≥ 2 under 640px; row tap opens a detail view with **all** fields. Hidden data with no path to it is data loss |
| **3. Card per row** | ≤ 5 fields, consumer/mobile-first, cross-row comparison is not the job | primary field as heading, rest as label/value pairs; keep sort and filter controls. You lose column comparison — say so |
| **4. Transposed (field per row)** | exactly one record is shown | two columns: label, value. Not a list view |

```tsx
// WRONG: <div className="overflow-x-auto"><table className="min-w-[900px]">…</table></div>
// RIGHT
<div role="region" aria-label="Deployments table, scrollable" tabIndex={0}
  className="overflow-x-auto focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2
  focus-visible:outline-focus-ring"><table className="min-w-[900px]">…</table></div>
```

*Diagnosis: a bare `overflow-x-auto` div is not focusable, so a keyboard-only user can never reach columns 5–8 —
unreachable content, a 2.1.1 failure.* Also: cell padding drops to `space-2` (8px) under 640px, row height stays ≥ 44px
even in `compact`, and the actions column becomes one overflow button.

## 13. Density, resize, reorder, hide, persistence

Row height / font / cell padding-X per density: **compact** 32 / 13 / 8px, **default** 40 / 14 / 12px,
**comfortable** 48 / 16 / 16px. Driven by `data-density` (`tokens.md` §11), not per-table CSS. Apply
`--row-height` as `min-height` on cell content, never `height` on `<tr>` — a two-line cell overflows invisibly.

**Resize:** an 8px grab area on the header's right edge (`cursor: col-resize`) containing a focusable
`role="separator"` with `aria-orientation="vertical"` and `aria-label="Resize Name column"`. Left/Right change width
by 8px, Shift+arrow by 32px, Home resets; clamp to the column min-width and 60% of the container; double-click fits to
content. Mouse-only resize is an accessibility failure. **Reorder** is drag-and-drop, so it needs a non-drag
equivalent: Move up / Move down in a "Columns" menu. **Hide** lives in that same menu as checkboxes, with a count in
the trigger ("Columns (7 of 11)") and a Reset item. Never allow hiding the `scope="row"` column.

**Persistence** splits by shareability: sort, filters, page, page size and search go in **URL query params**, because a
pasted link must reproduce the view; column widths, order, visibility and density go in `localStorage` under
`table:<id>:v1`, being per-device and too long for a URL; selection stays in memory (model B) or in the URL for ≤ 20 ids
(model A) and **never** in `localStorage`, where a stale selection acting on new data is dangerous. Validate persisted
layout on read — drop unknown column ids, add new columns, clamp widths, bump `v1` when the column set changes.

## 14. Clickable rows that do not break text selection

```tsx
// WRONG: <tr onClick={() => navigate(r.href)} className="cursor-pointer">
// RIGHT
<tr className="group cursor-pointer"
  onPointerDown={e => { down.current = { x: e.clientX, y: e.clientY }; }}
  onClick={e => {
    const d = down.current;
    if (d && (Math.abs(e.clientX - d.x) > 4 || Math.abs(e.clientY - d.y) > 4)) return;
    if (!window.getSelection()?.isCollapsed) return;
    if ((e.target as HTMLElement).closest('a,button,input,label,[role="menu"]')) return;
    navigate(r.href);
  }}>
  <th scope="row"><a href={r.href} className="group-hover:underline">{r.name}</a></th>
```

*Diagnosis: the WRONG row navigates the instant the mouse is released after dragging across a UUID, so the value can
never be copied — and the same handler fires from the delete button inside the row. RIGHT needs all four guards: a 4px
drag-distance threshold, a live-selection check, a nested-control check, and a real `<a>` in the identifying cell so
Tab reaches it, Enter opens it, and Cmd-click opens a new tab. A row click alone gives keyboard users nothing.*

Never `user-select: none` on a table — restrict it to header buttons and drag handles. For IDs, hashes and error codes
add a copy button beside the truncated value (`aria-label="Copy deployment id"`, swaps to a check for 1200ms, announces
"Copied" via `role="status"`) and keep the text selectable anyway: a copy button is an addition, not a replacement.

## 15. Worked example — sortable, selectable, sticky header, both empties

```tsx
import { useMemo, useRef, useState } from 'react';
type Row = { id: string; name: string; status: 'ok' | 'failed'; cost: number; at: string };
const nf = new Intl.NumberFormat('en-US');
const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
const dt = new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeStyle: 'short' });
const CELL = 'px-3 shadow-[inset_0_-1px_0_var(--color-border)]';
const RING = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring';
const BTN = `min-h-11 rounded-sm bg-accent px-4 text-body text-accent-text hover:bg-accent-hover ${RING}`;
const HEAD = 'sticky top-0 z-sticky bg-surface-sunken shadow-[inset_0_-1px_0_var(--color-border)]';
export function DeploymentsTable({ rows, total, hasFilters, onClearFilters, onCreate }: {
  rows: Row[]; total: number; hasFilters: boolean; onClearFilters: () => void; onCreate: () => void }) {
  const [sort, setSort] = useState<{ key: keyof Row; dir: 'asc' | 'desc' }>({ key: 'at', dir: 'desc' });
  const [sel, setSel] = useState<Set<string>>(new Set());
  const anchor = useRef<string | null>(null);
  const sorted = useMemo(() => [...rows].sort((a, b) => {
    const x = a[sort.key], y = b[sort.key];
    if (x == null) return 1; if (y == null) return -1;         // nulls last in both directions
    const c = x < y ? -1 : x > y ? 1 : 0; return sort.dir === 'asc' ? c : -c;
  }), [rows, sort]);
  const allOnPage = sorted.length > 0 && sorted.every(r => sel.has(r.id));
  const someOnPage = !allOnPage && sorted.some(r => sel.has(r.id));
  function toggle(id: string, shift: boolean) {                // Shift = range at the anchor's new state
    setSel(prev => {
      const next = new Set(prev), on = !prev.has(id); let ids = [id];
      if (shift && anchor.current) {
        const [a, b] = [sorted.findIndex(r => r.id === anchor.current),
                        sorted.findIndex(r => r.id === id)].sort((p, q) => p - q);
        ids = sorted.slice(a, b + 1).map(r => r.id);
      } else anchor.current = id;
      for (const i of ids) on ? next.add(i) : next.delete(i);
      return next; });
  }
  const th = (key: keyof Row, label: string, right = false) => { const on = sort.key === key; return (
    <th scope="col" aria-sort={on ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}
      className={`${HEAD} px-3 font-semibold text-text ${right ? 'text-right' : 'text-left'}`}>
      <button type="button" className={`inline-flex h-11 w-full items-center gap-2 ${RING} ${right ? 'justify-end' : ''}`}
        onClick={() => setSort(s => ({ key, dir: s.key === key && s.dir === 'asc' ? 'desc' : 'asc' }))}>{label}
        <span aria-hidden="true" className={on ? 'text-accent' : 'text-text-subtle'}>{on ? (sort.dir === 'asc' ? '↑' : '↓') : '↕'}</span></button></th>); };

  if (total === 0 && !hasFilters) return (                     // empty A: first run — no header row
    <div className="rounded-md border border-border bg-surface px-6 py-12 text-center">
      <h2 className="text-h4 text-text">No deployments yet</h2>
      <p className="mx-auto mt-2 max-w-prose text-body text-text-muted">
        Deployments appear here once you ship a service. Logs are kept for 30 days.</p>
      <button type="button" onClick={onCreate} className={`mt-6 ${BTN}`}>New deployment</button></div>);
  return (<>                                                   {/* count line + bulk bar + table */}
    <div className="flex items-center justify-between px-3 py-2">
      <p className="text-body-sm text-text-muted">{rows.length === total
        ? `${nf.format(total)} deployments` : `${nf.format(rows.length)} of ${nf.format(total)}`}</p>
      {sel.size > 0 && (<div className="flex items-center gap-3">
        <span role="status" className="text-body-sm text-text">{nf.format(sel.size)} selected</span>
        <button type="button" onClick={() => setSel(new Set())}
          className={`min-h-11 text-body-sm text-accent hover:underline ${RING}`}>Clear selection</button></div>)}</div>
    <div role="region" aria-label="Deployments, scrollable" tabIndex={0}
      className={`max-h-[70vh] overflow-auto rounded-md border border-border ${RING}`}>
      <table className="w-full table-fixed border-separate border-spacing-0 text-body-sm">
        <caption className="sr-only">Deployments, sorted by {String(sort.key)} {sort.dir === 'asc' ? 'ascending' : 'descending'}</caption>
        <colgroup><col className="w-11" /><col /><col className="w-32" /><col className="w-28" /><col className="w-44" /></colgroup>
        <thead><tr>
          <th scope="col" className={`${HEAD} text-center`}>
            <input type="checkbox" checked={allOnPage} ref={el => { if (el) el.indeterminate = someOnPage; }}
              aria-label="Select all deployments on this page"
              onChange={e => setSel(e.target.checked ? new Set(sorted.map(r => r.id)) : new Set())} /></th>
          {th('name', 'Name')}{th('status', 'Status')}{th('cost', 'Cost', true)}{th('at', 'Started')}</tr></thead>
        <tbody>
          {sorted.length === 0 ? (                             // empty B: filtered to nothing
            <tr><td colSpan={5} className="px-3 py-12 text-center">
              <p className="text-body font-semibold text-text">No deployments match these filters</p>
              <p className="mt-1 text-body-sm text-text-muted">0 of {nf.format(total)} deployments.</p>
              <button type="button" onClick={onClearFilters} className={`mt-4 ${BTN}`}>Clear all filters</button>
            </td></tr>) : sorted.map(r => { const on = sel.has(r.id); return (
              <tr key={r.id} className={`transition-colors duration-fast ${on
                ? 'bg-accent-50 shadow-[inset_2px_0_0_var(--color-accent)] hover:bg-accent-100' : 'hover:bg-neutral-100'}`}>
                <td className="h-10 px-3 text-center"><input type="checkbox" checked={on} aria-label={`Select ${r.name}`}
                  onChange={e => toggle(r.id, (e.nativeEvent as MouseEvent).shiftKey)} /></td>
                <th scope="row" title={r.name} className={`${CELL} truncate text-left font-normal text-text`}>{r.name}</th>
                <td className={CELL}><span className={r.status === 'ok' ? 'text-ok' : 'text-danger'}>{r.status === 'ok' ? '● Healthy' : '▲ Failed'}</span></td>
                <td className={`${CELL} text-right tabular-nums text-text`}>{usd.format(r.cost)}</td>
                <td className={`${CELL} text-text-muted`}><time dateTime={r.at}>{dt.format(new Date(r.at))}</time></td>
              </tr>); })}</tbody></table></div></>);
}
```

## 16. Checklist — all sixteen before a table ships

1. Real `<table>` with `<caption>`, `<thead>`, `<tbody>`, `scope` on every `<th>`.
2. `role="grid"` absent, **or** the full cell-level keyboard model is implemented.
3. `border-collapse: separate; border-spacing: 0`, borders drawn as inset shadows.
4. Sticky header is opaque, `z-sticky`, and its scroll container actually scrolls.
5. `table-layout: fixed` + `<colgroup>`, a min-width per column, exactly one flexing.
6. Numbers right with `tabular-nums`; dates left in one absolute format; headers match.
7. `selected` differs from `hover`, and `selected + hover` differs from both.
8. Header checkbox is labelled and `indeterminate`; "N of M selected" is announced.
9. Bulk actions in a persistent bar; shift-click range works; selection scope is stated.
10. One sort column, `aria-sort` on it only, arrow + button, nulls last, direction announced.
11. Both empty states exist and differ; filtered-to-nothing keeps the header, clears filters.
12. Row actions always rendered, labelled per row, reachable by keyboard and touch.
13. Volume strategy matches the row count; if virtualized, a search covers all rows.
14. Refresh dims in place — scroll position, selection, and expansion survive.
15. A named mobile strategy from §12; horizontal scrollers are focusable and labelled.
16. Cell text stays selectable under a clickable row (drag + selection guards); IDs get a copy button.

Then run `python scripts/audit_ui.py <files>` and `python scripts/tokens.py contrast` (Gate 4) — both exit 0.
