# Layout — structure, spacing rhythm, responsive strategy

This file owns where things sit: the method for deriving a layout from content, the five page
skeletons with exact container widths and gutters, the flex/grid/subgrid decision, breakpoint
strategy, scroll and overflow behaviour, layout stability (CLS), and the z-index scale's
usage rules. It is loaded in Mode C (spec), Mode D (build), and Mode F (critique) — any time a
question is *where does this go* or *what happens at 320px*.

Every number here is a default you may use without justifying it. If you need a value that is
not here, take it from `references/tokens.md`; if it is not there either, you are inventing,
and inventing is what this file prevents. Spacing values are the 4px scale
(`0,1=4,2=8,3=12,4=16,5=20,6=24,8=32,10=40,12=48,16=64,20=80,24=96`), radii are
`sm=4 / md=8 / lg=12 / full=9999`, durations are `instant=0 / fast=120 / base=180 / slow=240`.

**Vocabulary ban** (from `references/craft.md`): never write "clean", "modern", "seamless",
"beautiful", "delightful", "polished". State the mechanism: not "better spacing" but "8px
inside the group, 24px between groups, so grouping reads without a divider".

---

## 1. Layout starts from content, not a grid

The failure this section prevents: emitting `grid grid-cols-3 gap-6` or
`mx-auto max-w-7xl px-4` **before** knowing what goes inside, then inventing content to fill
the tracks. That is tell A1 and A3 in `references/generated-ui-tells.md`. A container chosen
first becomes a constraint the content must lie about.

### 1.1 The four steps, in order

| # | Step | Output | Blocking rule |
|---|---|---|---|
| 1 | **Inventory** | A flat list of every piece of content, with its realistic size | Each item gets a longest-realistic value: `customer: "Interkontinentalflugverkehr GmbH" (34ch)`. No item may be listed as "some text" |
| 2 | **Group** | Items bracketed into 2–5 groups, each with a name | If a group has one member, it is not a group — merge it. More than 5 groups on one screen means a second screen or a tab |
| 3 | **Rank** | Exactly ONE primary action, named, plus at most 2 secondary | Written as verb + object: "Approve invoice", not "Submit". This is the only element that gets `accent` fill (`references/craft.md` §1) |
| 4 | **Choose container** | One of the 5 skeletons in §3 | Chosen from the archetype in `references/purpose.md`, not from the item count |

Do steps 1–3 in text before writing any markup. Six lines of inventory is enough; the point
is that the grid is the *last* decision, not the first.

### 1.2 The same content, two archetypes, two layouts

Content inventory (identical in both): order id `INV-2026-08841` (14ch, monospace,
copyable) · status `Awaiting approval` (17ch max) · customer (34ch max) · 4–40 line items
(description 60ch, qty, unit price, amount) · total · 3 actions (Approve, Request change,
Download PDF) · audit trail, 12 entries.

Groups: **identity** (id, status, customer) · **contents** (line items, total) ·
**actions** · **history** (audit trail). Primary action: Approve.

```text
ARCHETYPE internal-admin, desktop 1440px, operator does this 60x/day
skeleton: list-detail (§3.3), dense preset, two scroll regions

┌────────────────┬──────────────────────────────────────────────┐
│ 360px list     │ detail  minmax(0,1fr)                        │
│ ▸ INV-…8839    │ INV-2026-08841  ·  Awaiting approval         │  identity: one 
│ ▸ INV-…8840    │ Interkontinentalflug…  [Approve] [Change] [⤓]│  line, actions
│ ▪ INV-…8841 ◀  ├──────────────────────────────────────────────┤  inline (24px
│ ▸ INV-…8842    │ 32px rows, sticky header, amounts right-aligned│ from identity)
│   (scrolls)    │   (scrolls independently)                     │
│                ├──────────────────────────────────────────────┤
│                │ History  (collapsed, 12)                     │
└────────────────┴──────────────────────────────────────────────┘
```

```text
ARCHETYPE mobile-consumer, 375px, customer looks at this twice a year
skeleton: centered document (§3.2), airy preset, one scroll region

┌───────────────────────┐
│ ‹ Orders              │  history moved to its own route: at 375px it is
├───────────────────────┤  never the reason someone opened this screen
│ Awaiting approval     │  status FIRST (the question being asked)
│ INV-2026-08841   [⧉]  │  id second, with a copy button
│ Interkontinental…     │
│                       │  ← 24px group gap
│ 4 items       €1,240  │  line items collapsed to a summary row;
│ ▸ show items          │    expand is a tap, not a scroll
│                       │  ← 24px
│ ┌───────────────────┐ │  primary action full-width, 48px tall,
│ │     Approve       │ │    pinned to the bottom inset with
│ └───────────────────┘ │    env(safe-area-inset-bottom)
│ Request change        │  secondary as a text button, not a second fill
└───────────────────────┘
```

The inventory did not change. What changed: **ordering** (status first on mobile because it
is the user's question; id first on desktop because the operator arrives with an id),
**what is hidden** (history is a route on mobile, a collapsed section on desktop),
**density** (32px rows vs a summary row), and **action placement** (inline vs pinned). None
of those four decisions is derivable from a grid; all four are derivable from steps 1–3.

---

## 2. Proximity and grouping: space is the grouping mechanism

**Mechanism.** Grouping is read pre-attentively from relative distance, and the eye resolves
*ratios*, not absolute gaps. Two items 8px apart inside a boundary of 24px read as one unit
at a glance. The same two items at 16px inside a 20px boundary read as an undifferentiated
list, because a 1.25:1 ratio is below the threshold at which grouping is perceived — roughly
**2:1 is the minimum, 3:1 is the default.** Borders and background fills are a *second*
grouping channel; reach for space first, because space costs nothing and does not add a line
the eye must parse.

### 2.1 The spacing ladder — memorise these four numbers

| Relationship | Gap | Scale step | Example |
|---|---|---|---|
| Label ↔ its own control; icon ↔ its text | **4px** | 1 | `<label>` above `<input>`; `gap-1` in a button |
| Items inside one group | **8px** | 2 | Two related fields; a row of chips; list items in a menu |
| Between groups inside a section | **24px** | 6 | Identity block ↔ line items block |
| Between sections of a page | **48px** | 12 | Form ↔ audit trail; two dashboard regions |

Two extra rungs, used only as stated: **12px** for items in a group when the density preset
is `dense` (`references/craft.md` §4), and **64px / 96px** for marketing and docs page
sections only — never inside a dashboard.

### 2.2 The failure: everything at 16px

```html
<!-- WRONG: uniform 16px everywhere. Nothing groups; 4 fields read as 4 unrelated things. -->
<form class="space-y-4">
  <div class="space-y-4">
    <label for="fn">First name</label><input id="fn" />
  </div>
  <div class="space-y-4">
    <label for="cc">Card number</label><input id="cc" />
  </div>
</form>

<!-- RIGHT: the 4 / 8 / 24 ladder. Two groups appear without a single border. -->
<form class="space-y-6">                          <!-- 24px BETWEEN groups -->
  <fieldset class="space-y-2">                    <!-- 8px INSIDE the group -->
    <legend class="mb-2 text-sm font-semibold text-text">Name</legend>
    <div class="space-y-1">                       <!-- 4px label to its control -->
      <label for="fn" class="block text-sm text-text">First name</label>
      <input id="fn" name="fn" autocomplete="given-name" class="h-9 w-full" />
    </div>
  </fieldset>
  <fieldset class="space-y-2">
    <legend class="mb-2 text-sm font-semibold text-text">Card</legend>
    <div class="space-y-1">
      <label for="cc" class="block text-sm text-text">Card number</label>
      <input id="cc" name="cc" inputmode="numeric" autocomplete="cc-number"
             class="h-9 w-full" />
    </div>
  </fieldset>
</form>
```

*Diagnosis: in WRONG, the label-to-input distance (16px) equals the field-to-field distance
(16px), so a label is as likely to belong to the input above it as the one below it. The 4:1
ratio in RIGHT makes that unambiguous, and the 24px group gap replaces a card border.*

Both examples use `for`/`id` pairs because a label that is merely *near* an input is not
associated with it — see `references/forms.md`. Proximity is the visual channel; `for` is the
programmatic one, and you need both.

### 2.3 Three grouping rules

1. **Never two adjacent gaps that differ by less than 2×.** 16px next to 20px is a bug, not
   a nuance. Either they are the same relationship (make both 16) or different (make it 8 and
   24).
2. **Space before borders before fills.** Add a `1px solid border` only when proximity cannot
   express the grouping — usually when two groups must sit side by side. Add
   `surface-raised`/`surface-sunken` only when the group needs to survive being scrolled past
   other content.
3. **Vertical gap ≥ horizontal gap inside a group.** Rows are scanned; a 24px column gap with
   an 8px row gap makes a 2-column form read down instead of across, which is usually wrong
   for label/value pairs. Default `gap: 8px 24px` (row-gap first) for a 2-column
   label/value block.

---

## 3. The five page skeletons

Pick exactly one per route. A page that is two skeletons stitched together (a marketing hero
above a data table) is two pages.

Shared tokens for all five: **gutter** = page padding-inline, **rail** = a fixed-width
column, **main** = `minmax(0, 1fr)` always (never bare `1fr` — see §4.4).

### 3.1 App shell — fixed sidebar + one scroll region

Use for: dashboard, internal-admin, data-tool, editor.

```text
┌──────────────────────────────────────────────────┐ ← header 56px, own grid row, cannot move
│ ▤ Logo        search                    ⚙ avatar │
├────────────┬─────────────────────────────────────┤
│ sidebar    │ main                                │
│ 240/280px  │ minmax(0,1fr)   ← THE scroll region │
│ own scroll │ padding = gutter                    │
│ if taller  │                                     │
│            │                                     │
└────────────┴─────────────────────────────────────┘
```

| Breakpoint | Sidebar | Main gutter | Content max-width inside main |
|---|---|---|---|
| < 768 (`md`) | Off-canvas drawer, 280px, over a scrim | 16px | none |
| 768–1023 | Drawer still (default), **or** an optional 64px icon rail with labels on hover/focus plus a persistent expand button — never icon-only with no label path | 24px | none |
| ≥ 1024 (`lg`) | 240px, labels visible | 24px | none for tables/dashboards; **720px** for a form or settings pane |
| ≥ 1536 (`2xl`) | 280px | 32px | as above; do not add a max to a table |

Default to two states (drawer below `lg`, 240px rail at and above `lg`) — that is the CSS
below. Add the 64px icon rail only when the brief says the sidebar has ≤ 7 destinations, since
an icon-only rail with more than that is unmemorable.

```css
.shell {                                    /* base = narrowest; nav is a drawer */
  display: grid;
  grid-template-areas: "header" "main";
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: 56px minmax(0, 1fr);
  height: 100dvh;                 /* dvh, not vh: mobile browser chrome changes vh */
}
.shell > header { grid-area: header; }
.shell > nav    { grid-area: sidebar; overflow-y: auto; overscroll-behavior: contain; }
.shell > main   { grid-area: main;   overflow-y: auto; scrollbar-gutter: stable;
                  padding: var(--space-4); }
@media (min-width: 1024px) {                /* lg: the rail becomes permanent */
  .shell { grid-template-areas: "header header" "sidebar main";
           grid-template-columns: 240px minmax(0, 1fr); }
  .shell > main { padding: var(--space-6); }
}
```

Scrolls: `main` (primary), `nav` (only when its own content overflows). Fixed: header,
sidebar frame. Note that the header needs **no** `position: sticky` here — it occupies a
fixed 56px grid row and the scrolling happens in a sibling, so it cannot move. Adding
`sticky` to it is a common redundancy that then requires a `z-index` and a
`scroll-padding-top` that nothing needs. Sticky is for §3.2 and §3.5, where the *document*
scrolls.

### 3.2 Centered document — the page scrolls

Use for: docs, marketing article, mobile-consumer, any prose.

```text
┌──────────────────────────────────────────┐
│            ┌──────────────┐              │  the DOCUMENT scrolls (no inner
│  gutter    │  measure     │   gutter     │  overflow container at all)
│            │  65–68ch     │              │  → browser find, anchors, and
│            └──────────────┘              │    scroll restoration all work
└──────────────────────────────────────────┘
```

| Breakpoint | Gutter | Container | Notes |
|---|---|---|---|
| 320–639 | 16px | 100% | Single column, always |
| 640–1023 (`sm`–`md`) | 24px | 100%, prose capped at 68ch | |
| ≥ 1024 (`lg`) | 32px | prose 68ch centered; docs add a 240px left nav rail | Rail is `position: sticky` at `calc(var(--header-h) + var(--space-4))` — see §7.2 |
| ≥ 1280 (`xl`) | 32px | + 200px right table-of-contents rail | Drop the ToC below 1280 rather than shrinking it |

```css
.doc { max-width: 68ch; margin-inline: auto; padding-inline: clamp(1rem, 4vw, 2rem); }
```

`68ch` is the measure rule (45–75 characters, target 66) — see `references/typography.md`.
Do not use `max-w-7xl` (1280px) on prose; at 16px that is roughly 150 characters per line.

### 3.3 List-detail — two independent scroll regions

Use for: mail, inbox-shaped tools, internal-admin record browsing, log inspection.
(Called *list-detail*. Never the older term for this pattern.)

```text
≥ 768px                                    < 768px
┌───────────┬─────────────────────┐        ┌───────────┐   ┌───────────┐
│ list      │ detail              │        │ list      │ → │ ‹ detail  │
│ 320-400px │ minmax(0,1fr)       │        │ full      │   │ full      │
│ scroll A  │ scroll B            │        │ width     │   │ width     │
│ selected  │ sticky sub-header   │        └───────────┘   └───────────┘
│ row =     │ with the record     │        one pane at a time; Back returns
│ accent-50 │ title + actions     │        focus to the row that was opened
│ + 2px bar │                     │
└───────────┴─────────────────────┘
```

| Breakpoint | List | Detail | Behaviour |
|---|---|---|---|
| < 768 | 100% | 100% | Routed: `/items` → `/items/:id`. Back button restores list scroll position and focus |
| 768–1023 | 320px | `minmax(0,1fr)` | Both visible |
| ≥ 1024 | 360px | `minmax(0,1fr)` | |
| ≥ 1536 | 400px | `minmax(0,1fr)`, detail content capped at 960px, left-aligned | Left-aligned, not centered — the list is the left anchor |

Required behaviours, all three: selected row is marked with `accent-50` fill **plus** a 2px
`accent` inset bar on the leading edge (not fill alone — `references/states.md`); the two
scroll regions have `overscroll-behavior: contain` so scrolling the list to its end does not
scroll the detail; Up/Down arrows move the list selection while focus is in the list, and the
detail updates.

### 3.4 Dashboard grid — tiles, count unknown

Use for: dashboard, status overview, metric walls.

```text
┌──────────┬──────────┬──────────┐   gap 16px (dense) / 24px (default)
│ tile     │ tile     │ tile     │   tracks wrap by MEASURED width, never
├──────────┴────┬─────┴──────────┤   by a hard-coded column count
│ wide tile     │ tile           │   wide tile: grid-column: span 2, ONLY at ≥1024
│ span 2        │                │
└───────────────┴────────────────┘
```

```css
.tiles {
  display: grid;
  gap: var(--space-4);                                   /* 16px, dense dashboard */
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
}
@media (min-width: 1024px) { .tile--wide { grid-column: span 2; } }
```

- `auto-fill`, not `auto-fit`, when the tile count is small and known-ish: `auto-fit`
  collapses empty tracks, so two tiles stretch to 1400px each and a "card" becomes a band.
  Use `auto-fit` only when the count is genuinely open-ended and a stretched tile is fine.
- `minmax(280px, 1fr)`: 280px is the smallest width at which a label + a 7-character number +
  a sparkline still fits. Use 320px if the tile holds a 2-line label.
- Page padding 24px; no `max-width` — the screen is the resource being spent.
- Tile heights: let content set them, then use `align-items: start` so a tall tile does not
  stretch its neighbours. If tiles must line up internally, use subgrid (§4.2, situation 5).

### 3.5 Full-bleed marketing — banded sections

Use for: marketing only.

```text
├──────────────────── full-bleed band (background) ────────────────────┤
│          ┌────────────── inner 1120px ──────────────┐                │
│          │ 7fr copy (prose 65ch)   │ 5fr visual     │                │
│          └──────────────────────────────────────────┘                │
├──────────────────────── next band, different surface ────────────────┤
```

```css
.band        { padding-block: var(--space-16); }            /* 64px */
.band__inner { max-width: 70rem;                            /* 1120px */
               margin-inline: auto;
               padding-inline: clamp(1rem, 4vw, 2rem); }    /* 16px → 32px */
@media (min-width: 1024px) {
  .band { padding-block: var(--space-24); }                 /* 96px */
  .band__inner--split { display: grid; gap: var(--space-8);
                        grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); }
}
```

| Breakpoint | Gutter | Inner max-width | Section padding-block |
|---|---|---|---|
| 320–639 | 16px | 100% | 64px |
| 640–1023 | 24px | 100% | 64px |
| ≥ 1024 | 32px | 1120px | 96px |
| ≥ 1536 | 32px | 1120px (do not grow) | 96px |

The band's background is full-bleed; its content is not. Asymmetric `7fr / 5fr` split, not
centered — a centered `text-5xl` headline over a two-hue gradient is tell A2 in
`references/generated-ui-tells.md`. The whole page scrolls; nothing is a scroll container.

---

## 4. CSS layout decisions

### 4.1 flex vs grid vs subgrid — eight situations

| # | Situation | Use | Exact declaration |
|---|---|---|---|
| 1 | One row/column, widths from content (toolbar, button group, chip row) | **flex** | `display:flex; align-items:center; gap:8px; flex-wrap:wrap` |
| 2 | Page shell with named regions | **grid + areas** | `grid-template-areas: "header header" "sidebar main"` |
| 3 | Fixed rail + flexible main | **grid** | `grid-template-columns: 280px minmax(0,1fr)` |
| 4 | Unknown item count, wrap by measured width | **grid** | `repeat(auto-fill, minmax(280px,1fr))` |
| 5 | Sibling cards whose titles/footers must align on one line | **subgrid** | parent rows defined; card = `grid-row: span 3; grid-template-rows: subgrid` |
| 6 | Label column + control column aligned down a form, stacked below 768 | **grid** | `grid-template-columns: max-content minmax(0,1fr); gap: 8px 16px` |
| 7 | Center one thing in a box | **grid** | `display:grid; place-items:center` (2 properties, not 3) |
| 8 | Push the last item to the far end of a bar with 3+ children | **flex + auto margin** | `.spacer-before { margin-inline-start: auto }` — not `justify-content: space-between`, which spreads all gaps |

Deciding rule when both work: **grid when the parent decides the positions, flex when the
children do.** A navbar's items size themselves → flex. A shell's regions are assigned →
grid.

### 4.2 Subgrid, concretely

The one case worth the syntax: three cards of unequal text length, whose "Title / body /
footer button" must line up horizontally across all three.

```css
.cards { display: grid; gap: 16px; grid-template-columns: repeat(auto-fill, minmax(280px,1fr));
         grid-template-rows: auto 1fr auto; }   /* title / body / footer */
.card  { display: grid; grid-row: span 3; grid-template-rows: subgrid; gap: 8px; }
```

Without subgrid, the alternative is `flex-direction: column` + `margin-top: auto` on the
footer, which aligns footers to the *card* bottom but leaves titles ragged when one wraps to
two lines. Subgrid is supported in current Chrome, Firefox, and Safari; the flex fallback
degrades to per-card alignment, which is acceptable.

### 4.3 The primitives to prefer, and what each replaces

| Prefer | Over | Why |
|---|---|---|
| `gap` | `margin-right` + `:last-child` reset | No trailing-margin cleanup, survives reordering and wrapping, works in flex and grid |
| `grid-template-areas` | nested divs with widths | The layout is readable as ASCII in the CSS, and a media query re-spells the areas in one declaration |
| `clamp(min, preferred, max)` | breakpoint-stepped font sizes | One declaration replaces four media queries; no jump at the boundary |
| `min()` / `max()` | `width: 100%` + `max-width` | `width: min(68ch, 100%)` is one property; also works inside `calc()` |
| `aspect-ratio: 16/9` | padding-top percentage hack | Reserves space before load without a wrapper element (§8) |
| `inset-inline-start`, `padding-inline`, `margin-inline` | `left`, `padding-left/right` | RTL works with no extra rules. Tailwind: `ps-*`, `pe-*`, `ms-*`, `me-*`, `start-*`, `end-*` |
| `100dvh` | `100vh` | `vh` on mobile is the *largest* viewport, so `100vh` overflows by the browser chrome height |
| `overflow: clip` | `overflow: hidden` | `clip` does not create a scroll container, so a stray focus does not silently scroll the box (§4.5) |

### 4.4 Container queries, and when they beat media queries

A media query asks about the **viewport**. A container query asks about the **element's own
available width**. Use a container query whenever the component is placed in more than one
column width — which is every reusable component in an app shell, because the same card sits
in a 1400px main area and a 320px sidebar.

```css
.tile-host { container-type: inline-size; }        /* the ancestor being measured */
.tile      { display: grid; gap: 8px; }
@container (min-width: 400px) {
  .tile { grid-template-columns: 1fr auto; align-items: baseline; }
}
```

| Use a container query | Use a media query |
|---|---|
| A card, tile, table cell, form row, or media object that appears in ≥ 2 column widths | The page skeleton itself: rail widths, gutters, sidebar → drawer |
| Component ships to unknown parents (design-system components) | Anything keyed to input type or user preference (`pointer: coarse`, `prefers-reduced-motion`) |
| The breakpoint is "when the byline no longer fits beside the title" | The breakpoint is "at `lg` the third region appears" |

Two rules: `container-type: inline-size` on the *parent* of the component, never on the
component itself (an element cannot query its own size); and `container-type` establishes
containment, so a child cannot visually overflow it the way it could before — check any
absolutely positioned decoration after adding it.

### 4.5 Two traps that produce almost all layout bugs

**Trap 1 — flex/grid child will not shrink, so truncation never happens.**
A flex item's `min-width` computes to `auto`, meaning "at least as wide as my content". One
unbreakable 60-character token therefore pushes the row wider than the page instead of
triggering `text-overflow: ellipsis`. Same for `1fr` grid tracks, whose minimum is also
`auto`.

```html
<!-- WRONG: title never truncates; the badge is pushed off-screen -->
<div class="flex items-center gap-2">
  <span class="truncate">interkontinentalflugverkehrsgesellschaft-2026-final.pdf</span>
  <span class="badge">Shared</span>
</div>

<!-- RIGHT: min-w-0 lets the flex item shrink below its content width -->
<div class="flex items-center gap-2">
  <span class="min-w-0 flex-1 truncate" title="interkontinentalflug…-final.pdf">
    interkontinentalflugverkehrsgesellschaft-2026-final.pdf
  </span>
  <span class="badge shrink-0">Shared</span>
</div>
```

*Diagnosis: `truncate` sets `overflow:hidden; text-overflow:ellipsis; white-space:nowrap`,
all of which are inert while the box is still wide enough for the text — and `min-width:auto`
guarantees it is.* Grid form: `minmax(0, 1fr)` instead of `1fr`. `scripts/audit_ui.py` flags
this as **ROBUST004**.

**Trap 2 — `overflow: hidden` clips the focus ring.**
A 2px outline with `outline-offset: 2px` sits 4px outside the element's border box. Any
ancestor with `overflow: hidden` clips it, so a keyboard user sees nothing. This fails
SC 2.4.11 Focus Not Obscured (Minimum) and SC 1.4.11 Non-text Contrast (3:1) at once.

```css
/* WRONG: rounded card clips the ring of every control inside it */
.card { overflow: hidden; border-radius: 8px; }

/* RIGHT, pick one */
.card { overflow: clip; border-radius: 8px; }          /* 1. clip, not hidden, when
                                                             nothing needs to scroll */
.card :focus-visible { outline-offset: -2px; }         /* 2. draw the ring INSIDE the box */
.card > img { border-radius: 8px; }                    /* 3. round the child, drop the
                                                             clip on the parent entirely */
```

Option 3 is the default: most `overflow: hidden` on a card exists only to round an image
corner. Option 2 is required for a sticky table header, where the container must scroll.

---

## 5. Responsive strategy

### 5.1 A breakpoint exists because the content broke

Do not add a breakpoint because a device has that width. Add one at the width where you can
*name* what stops working: "below 900px the three tile columns fall under 280px and the
sparkline clips". Then round that number to the nearest scale value below.

The base case plus the five Tailwind-default breakpoints, and what changes at each:

| Token | px | What changes |
|---|---|---|
| (base) | 320 | Single column. Every layout must work here. No horizontal scrollbar |
| `sm` | 640 | Gutter 16 → 24. Two-up for small tiles. Bottom sheets may become centered dialogs |
| `md` | 768 | The **structural** break: list-detail becomes two panes; a table regains its hidden columns; a 2-column form appears |
| `lg` | 1024 | Sidebar drawer → permanent 240px rail with labels; marketing splits 7fr/5fr; docs gains its nav rail; wide tiles may span 2 |
| `xl` | 1280 | A third region appears (ToC, inspector, detail drawer). Gutter 24 → 32 |
| `2xl` | 1536 | Rails widen (240 → 280, list 360 → 400). Content **stops** growing; nothing is centered that was left-aligned |

Those six are the ceiling. A seventh custom breakpoint means the component needed a container
query (§4.4), not another viewport rule.

### 5.2 Mobile-first as the default, and the two cases where it is wrong

Mobile-first (`min-width` queries, base styles = narrowest) is the default because the narrow
case forces the content ranking from §1 step 3 — you cannot defer the "what matters most"
decision when only one column exists.

It is genuinely the wrong starting point in two cases:

| Archetype | Why desktop-first is correct | What you still owe |
|---|---|---|
| **internal-admin / data-tool** used only on managed desktops | The design problem is 12 columns at 1440px, not 1 column at 375px. Starting mobile-first means every real rule is an override, which is more code and worse | SC 1.4.10 Reflow still applies: **400% browser zoom at 1280px produces a 320px viewport.** A zooming low-vision desktop user hits the 320px layout. It may be ugly. It may not scroll horizontally or lose content |
| **kiosk** on one known display | There is exactly one resolution; breakpoints are dead code | Write the resolution in `assets/templates/ui-brief.md`. If the OS allows text scaling, 200% must still not clip (SC 1.4.4) |

Every other archetype: mobile-first, `min-width` only. Never mix `min-width` and `max-width`
queries for the same property — the override order becomes unreadable.

### 5.3 The 320px and 2560px requirements

**At 320px** (SC 1.4.10 Reflow — 320 CSS px wide, 256 CSS px tall, no two-dimensional
scrolling): no horizontal scrollbar; nothing clipped; no fixed element covering more than
~25% of the height; every control still ≥ 44×44px. Common breaks and fixes:

| Break | Fix |
|---|---|
| A fixed-width element wider than the 288px of usable space (`width: 360px`) | `width: min(360px, 100%)` |
| A long id/URL/hash | `overflow-wrap: anywhere` on the container, or truncate + copy button |
| A 4-column table | One of the four strategies in §5.5 |
| A modal at `width: 480px` | `width: min(480px, calc(100vw - 32px))` |
| A 2-column form | `grid-template-columns: minmax(0,1fr)` at base, 2 columns from `md` |

**At 2560px**: no horizontal scrollbar and no line of prose longer than 75 characters. The
rule is that at `2xl` content **stops growing**; it does not suddenly center. Centering a
left-aligned dashboard at 1600px moves every control the user has muscle memory for. Cap the
*measure* (68ch), not the *shell*.

### 5.4 Fluid type with `clamp()`

```css
/* 24px at 320px viewport → 36px at 1280px, then flat */
h1 { font-size: clamp(1.5rem, 1.25rem + 1.25vw, 2.25rem); line-height: 1.15; }
```

The middle term must contain a `rem` component. `clamp(1.5rem, 4vw, 2.25rem)` scales with the
viewport but **not** with the user's font size, so a 200% browser text setting does nothing
to it — that fails SC 1.4.4. With `1.25rem + 1.25vw`, the rem part still scales, so zoom
works.

Deriving the middle term (do this arithmetic, do not guess):

```text
slope    = (maxPx - minPx) / (maxVw - minVw)      = (36-24)/(1280-320) = 0.0125 → 1.25vw
intercept= minPx - slope * minVw                  = 24 - 0.0125*320 = 20px → 1.25rem
result   = clamp(1.5rem, 1.25rem + 1.25vw, 2.25rem)
check    @320: 20 + 4  = 24 ✓        @1280: 20 + 16 = 36 ✓
```

Use `clamp()` on: page titles, section headings, hero copy, section padding-block, gutters.
Do **not** use it on body text — body stays at a fixed size from the density preset in
`references/craft.md` §4 (13 / 16 / 18px), because fluid body text makes the measure drift
outside 45–75 characters. Do not use it on control heights either; a fluid 41.3px button is
not on the 4px scale.

### 5.5 A data table on mobile — four options, pick by column count

| # | Strategy | How | Cost | Use when |
|---|---|---|---|---|
| 1 | **Horizontal scroll region** with the first column sticky | `overflow-x: auto` on a wrapper; `th:first-child, td:first-child { position: sticky; left: 0 }`; `min-width` on the table so columns do not crush | Two-axis scrolling inside the region (allowed by SC 1.4.10 for data tables); a visible affordance is mandatory (§7.5) | Comparison across columns is the actual job (financials, logs) |
| 2 | **Stack each row as a labelled block** | Each row becomes a `<dl>`: label + value pairs, 8px inside, 24px between rows | Sorting and column comparison are gone; 5× the vertical space | ≤ 6 columns and the job is reading one record at a time |
| 3 | **Priority columns + expandable row** | Show 2–3 columns; a per-row disclosure reveals the rest. `aria-expanded` on the toggle | Two taps to see a value; the disclosure must be a real `<button>` | 7+ columns with a clear priority order |
| 4 | **Transpose to a single-record view** | The table becomes a list of records; tapping one opens the full record (list-detail §3.3, narrow mode) | A route change; back must restore scroll + focus | The desktop layout is already list-detail |

Do not: shrink the font below 13px; rotate headers; use `display: block` on `<table>` parts
without re-adding roles (it drops the table semantics for screen readers). Never hide a
column on mobile with no way to reach the value: `display: none` removes it from the
accessibility tree too, so the data is gone for every user, not just hidden. Options 1, 3,
and 4 all keep every value reachable; option 2 does as well.

---

## 6. Vertical rhythm and alignment

### 6.1 Rhythm without over-engineering

Snap **spacing** to the 4px scale. Do **not** force line-heights onto it — the density
presets in `references/craft.md` §4 use 13/18, 16/24, 18/28, and 18px is not a multiple of 4
on purpose. Chasing a strict baseline grid means either wrong leading or wrong gaps.

The workable rule: **absorb the residual into the group gap.** If a text block's height is
4px off a multiple of 4, adjust the 24px group gap to 20 or 28 — never the leading, and never
a 1px nudge on the text.

| Do | Do not |
|---|---|
| `margin-top` on headings from the scale (24px above an h2, 16px above an h3) | Set a `line-height` to make a total add to 96 |
| One `line-height` per type size, defined in the token set | Per-instance `leading-[1.37]` |
| `margin-block-end: 8px` on a heading, so it binds to the text below it (2.1) | Equal margins above and below a heading |

Headings bind downward: 24px above, 8px below. Equal margins make a heading float between two
paragraphs and belong to neither.

### 6.2 The optical-left-edge rule

Everything in a column shares **one** left edge, and that edge is optical, not arithmetic.
Round shapes, quotation marks, and glyph side-bearings need to overhang it slightly to look
aligned.

| Element | Correction | Value |
|---|---|---|
| A large quotation mark or opening bracket starting a line | Pull left | `text-indent: -0.35em` on the first line |
| A bulleted list inside prose | Hang the marker into the gutter | `list-style-position: outside` (default) + `padding-inline-start: 1.25em` |
| A leading icon beside text | Icon's *optical* mass, not its bounding box, aligns | Icon box 20px for 16px text, `flex-shrink: 0`, no extra nudge — the box already centers it |
| A circular avatar next to a square card | Circle overshoots to read the same size | +1px diameter per 32px (see `references/craft.md` §7) |

Corrections are ≤ 2px, applied in a class, and taken only from `references/craft.md` §7's
closed list. A 3px nudge is a spacing bug being papered over.

### 6.3 Labels and inputs

| Layout | When | Rule |
|---|---|---|
| **Label above input** (default) | Always, unless the row below applies | `margin-bottom: 4px`, left edges of label and input flush. Fastest to complete, survives 320px and translation |
| Label left of input | Dense internal-admin forms ≥ 768px only | Labels **right**-aligned against the input column, `gap: 8px 16px`, `align-items: baseline` — not `center`, or a 2-line label sits wrong against a 36px input |
| Label inside (floating) | Never | It becomes a placeholder at rest, and the reduced-size state fails 4.5:1 in most token sets |

Checkbox and radio: label to the **right** of the control, vertically aligned to the label's
first line (`align-items: flex-start` + `margin-top` on the control of `(lineHeight - boxSize)
/ 2`, e.g. `(24-16)/2 = 4px`), and the whole label is the click target.

Help text sits **below** the input at 4px, error text replaces or follows it, and both are
wired with `aria-describedby` — see `references/forms.md`.

### 6.4 Why centered body text is almost always wrong

Reading uses a return sweep: the eye jumps back to a *predictable* x-position at the start of
each line. Centered text gives every line a different start, so the reader must re-locate the
line beginning after every sweep. The cost is small per line and compounds; it is why no book
sets body copy centered.

**Rule.** Centered text is permitted only when all three hold: ≤ 3 lines, ≤ 60 characters
total, and it is not the thing being read for content (a page title, an empty-state message,
a single-sentence dialog body). Everything else is start-aligned (`text-align: start`, which
is RTL-correct where `left` is not).

```html
<!-- WRONG: 5 lines of centered marketing copy; every return sweep hunts -->
<p class="mx-auto max-w-2xl text-center text-lg">…120 words…</p>

<!-- RIGHT: centered container, start-aligned text -->
<p class="mx-auto max-w-[65ch] text-start text-lg">…120 words…</p>
```

Never `text-align: justify` on the web: no hyphenation dictionary by default, so it produces
rivers of white space. If you must, pair it with `hyphens: auto` and a `lang` attribute.

---

## 7. Scroll and overflow

### 7.1 One primary scroll container

Decide, per route, which single region scrolls, and write it down in the spec. Nested scroll
regions are the most common source of "I cannot reach the button": the user scrolls the outer
container while the content they want is in an inner one that never received the wheel event.

| Skeleton | Primary scroller | Allowed secondary |
|---|---|---|
| App shell (§3.1) | `main` | `nav` when its own items overflow |
| Centered document (§3.2) | the document | none |
| List-detail (§3.3) | list **and** detail (by design, side by side) | none inside either |
| Dashboard grid (§3.4) | the document | a table inside one tile, `overflow-x` only |
| Marketing (§3.5) | the document | none |

Prefer the **document** as the scroller when nothing needs to be pinned: browser find-in-page
scrolling, scroll restoration on back, and anchor links all work without code.

### 7.2 Sticky headers and the anchor offset problem

A sticky header covers the top of whatever an in-page anchor scrolls to. The fix is one
declaration, and it belongs on the **scroll container** so it applies to every target at once:

```css
:root      { --header-h: 56px; }
.scroller  { scroll-padding-top: calc(var(--header-h) + var(--space-4)); }  /* 56 + 16 */
:target    { scroll-margin-top: calc(var(--header-h) + var(--space-4)); }
html       { scroll-behavior: smooth; }
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
```

Derive the offset with `calc()` from the header height plus one scale step; do not write the
sum as a literal. `72px` is not on the 4px scale, so a literal both fails the `TOKEN002` audit
rule and silently goes stale the moment the header height changes.

`scroll-padding-top` on the scroller is the default choice — one rule instead of one per
target. Use `scroll-margin-top` when only some targets need the offset (a sticky table header
over table rows).

Sticky header requirements: `position: sticky; top: 0` (not `fixed` — sticky keeps the
element in flow, so no space needs reserving), `z-index: var(--z-sticky)` (§9), and a bottom
`border` or a shadow **added only once scrolled** so the header does not float over content
with no separation at scroll position 0. Detect with an `IntersectionObserver` on a 1px
sentinel above it, not on a scroll listener.

For a sticky *table* header also set `th { position: sticky; top: 0; background: var(--surface); }`
— without an opaque background the rows show through, since sticky does not create a new
paint surface.

### 7.3 `overscroll-behavior` for overlays

When a modal, drawer, or menu has its own scroll area, scrolling past its end chains to the
page behind it — the page moves under the overlay, and on iOS Safari it triggers pull-to-refresh.

```css
.overlay-body { overflow-y: auto; overscroll-behavior: contain; }
```

`contain` stops the chaining and keeps the local bounce. Use `none` only to also kill the
bounce (kiosk). Apply it to every scroll region in §7.1's "allowed secondary" column too.

### 7.4 Scroll lock without layout shift

Locking the page behind a modal by setting `overflow: hidden` on `<html>` removes the
scrollbar, which widens the viewport by 15–17px on Windows and shifts the entire page left as
the modal opens.

```css
html { scrollbar-gutter: stable; }   /* the fix: the gutter is always reserved */
html:has(dialog[open]) { overflow: hidden; }
```

`scrollbar-gutter: stable` on the scrolling element reserves the gutter whether or not a
scrollbar is present, so locking removes nothing. Fallback for older engines: measure
`window.innerWidth - document.documentElement.clientWidth` and add it as `padding-right`
while locked. Do not use `position: fixed` on the body — it discards the scroll position.

### 7.5 Horizontal scroll only when deliberate, and always signposted

Horizontal scroll is legitimate in exactly three places: a wide data table (§5.5 option 1), a
carousel/media shelf, and a code block. In all three it needs a **visible affordance** — a
scrollbar the user can see, or an edge fade, or paging buttons. A scroll region with no
affordance is invisible to a mouse user with no horizontal wheel.

```css
.shelf {
  display: flex; gap: 16px; overflow-x: auto;
  scroll-snap-type: x mandatory;              /* optional: snap to items */
  scrollbar-width: thin;                      /* keep the bar visible, do not hide it */
  overscroll-behavior-x: contain;             /* no back-navigation swipe hijack */
  padding-bottom: 8px;                        /* room for the bar, so it never covers content */
}
.shelf > * { scroll-snap-align: start; flex: 0 0 280px; }
```

Also required: the region is focusable and arrow-scrollable for keyboard users
(`tabindex="0"` plus `role="group"` and an `aria-label`, or paging buttons — see
`references/interaction.md`), and paging buttons are additive, never the only mechanism.

Never `overflow-x: hidden` on `<body>` to hide an overflow bug. It hides the symptom, leaves
the content unreachable, and can silently break `position: sticky` in ancestors.

### 7.6 Scrollbar defaults

```css
* { scrollbar-width: thin; scrollbar-color: var(--border-strong) transparent; }
.scroll-y { overflow-y: auto; scrollbar-gutter: stable; }
```

`scrollbar-gutter: stable` on every inner scroll region as well, not just `<html>` — a list
that gains a scrollbar when the 7th item arrives otherwise shifts all its text 15px left.

---

## 8. Layout stability

Target: **Cumulative Layout Shift ≤ 0.1**. Every rule below is "reserve the space before the
content exists".

| # | Cause | Fix | Check |
|---|---|---|---|
| 8.1 | `<img>` / `<video>` with no dimensions | `width` and `height` attributes (the real pixel values — the browser derives the ratio and reserves the box) **or** `aspect-ratio` + `width: 100%` | `scripts/audit_ui.py` **ROBUST001** |
| 8.2 | Async content replacing nothing | Render a skeleton with the **same box size** as the final content: `min-height` on the container from the row count × row height | Throttle to Slow 3G, watch for jump |
| 8.3 | Element grows on hover (`padding`, `font-size`, `border-width`, `scale` on a layout box) | Change only `background`, `color`, `border-color`, `box-shadow`, `outline`. Need a border on hover? Give it a transparent border at rest | `references/states.md` |
| 8.4 | Scrollbar appears when content grows | `scrollbar-gutter: stable` (§7.6) | Resize until content crosses the threshold |
| 8.5 | Web font swap re-flows text | `font-display: swap` **plus** a fallback with matched metrics (`size-adjust`, `ascent-override` in `@font-face`), or `font-display: optional` | Compare first paint and post-swap line counts |
| 8.6 | Banner/toast inserted above content | Overlay it (`position: fixed`) or reserve its height from the start. Never insert into flow above the fold after paint | Reload with the banner condition true |
| 8.7 | Fixed pixel height on a text container | `min-height`, never `height` — text at 200% zoom or in German does not fit | `scripts/audit_ui.py` **ROBUST002** |
| 8.8 | Content appended while the user reads | Browser scroll anchoring usually handles it; if a wrapper has `overflow-anchor: none`, remove it | Append an item to a long list mid-scroll |

```html
<!-- WRONG: box is 0 tall until the bytes arrive, then jumps to its full height -->
<img src="/hero.jpg" alt="" class="w-full rounded-md" />

<!-- RIGHT: intrinsic ratio known at parse time; h-auto lets it scale down -->
<img src="/hero.jpg" alt="" width="1200" height="675" class="h-auto w-full rounded-md" />

<!-- ALSO RIGHT when the real dimensions are unknown (a remote thumbnail) -->
<img src={url} alt="" class="w-full rounded-md" style={{ aspectRatio: "16 / 9" }} />
```

*Diagnosis: `w-full` gives the element a width but nothing gives it a height, so the content
below occupies that space and is displaced when the image arrives. `width`/`height` attributes
are honoured before the image decodes, and the browser derives the ratio from them — so
`aspect-ratio` alongside them is redundant. Use one path or the other, not both.*

For a skeleton whose height must match a real list: `min-height: calc(var(--row-h) * 8)` with
`--row-h: 32px` for the dense preset — see `references/states.md` for skeleton visuals.

---

## 9. Z-index

Six layers, and only six. The values are generated by `scripts/tokens.py` and documented in
`references/tokens.md`; this section owns how to use them.

| Layer | Token | Value | Holds |
|---|---|---|---|
| 1 | `--z-base` | 0 | Normal flow content |
| 2 | `--z-raised` | 10 | Cards, hovered table rows, a lifted list item during drag |
| 3 | `--z-sticky` | 100 | Sticky headers, sticky table `th`, sticky toolbars, sticky rails |
| 4 | `--z-overlay` | 1000 | Dropdown menu, popover, tooltip, and the scrim behind a modal |
| 5 | `--z-modal` | 1100 | Dialog and drawer panels — above their own scrim |
| 6 | `--z-toast` | 1200 | Toasts and other transient top-most notices |

The gap between rungs is deliberate: 100 → 1000 leaves room for a portal root to sit between
sticky chrome and overlays without inventing a token. Tailwind users get these as
`z-base`, `z-raised`, `z-sticky`, `z-overlay`, `z-modal`, `z-toast` from the emitted config
(`python scripts/tokens.py emit --format tailwind`).

**Rules.**

1. **No literal `z-index` in a component.** `z-index: 9999` and `z-index: 51` are the same
   bug: a value chosen by comparing against one other element instead of against the system.
   Only the six tokens. (`z-index: 1000` written as a literal is the same bug even though it
   happens to equal `--z-overlay` — use the variable, so a change to the scale reaches it.)
2. **Same layer → order by DOM.** Two popovers both live at `--z-overlay`; the later one wins
   because it comes later in the DOM. Do not add +1.
3. **A menu opened from inside a dialog** does not need a higher value if both use the
   browser top layer — native `<dialog>` opened with `showModal()` and elements using the
   Popover API paint in the top layer, where `z-index` does not order them; the
   most-recently-shown wins. Prefer those primitives over hand-rolled portals for exactly
   this reason.
4. **Sticky at `--z-sticky` (100), not 1.** A sticky table header at `z-index: 1` is painted
   under a hovered row that got `--z-raised` (10).

### 9.1 Stacking-context traps

A stacking context is a self-contained z-ordering world: a child inside it can never paint
above a sibling of its *parent*, no matter how large its `z-index`.

Created by (the ones that surprise people): `transform` other than `none`, `filter`,
`backdrop-filter`, `opacity` < 1, `will-change: transform|opacity`, `isolation: isolate`,
`mix-blend-mode` other than `normal`, `contain: paint|layout|content`, and
`position: fixed|sticky`.

| Symptom | Cause | Fix |
|---|---|---|
| A dropdown at `--z-overlay` (1000) is still behind a sibling card | The dropdown's ancestor has `transform` or `opacity: .99`, creating a context that ranks below the card | Render the dropdown in a portal at the document root, or use the Popover API / `<dialog>` top layer |
| A `position: fixed` modal is positioned inside a panel instead of the viewport | An ancestor has `transform`, `filter`, `perspective`, or `will-change: transform` — these make it the **containing block** for fixed descendants | Portal the modal out, or remove the transform from the ancestor (a common culprit is a `transform: translateZ(0)` "GPU hint" or an animation left in place) |
| A sticky header stops sticking | An ancestor has `overflow: hidden|auto|scroll`, so the sticky element sticks to *that* box, which may have no scrollable extent | Move the `overflow` to the correct level, or use `overflow: clip` where nothing needs to scroll |
| Hover lift on a card covers the sticky header | Card at `--z-raised` (10) but header left at `z-index: 1` | Header to `--z-sticky` (rule 4) |

Debug order: find the nearest ancestor of the misbehaving element with any property in the
list above. That, not the `z-index` value, is nearly always the answer.

---

## 10. Layout review checklist

Twelve items. Run all twelve before calling a layout done. Each has a "no" that is a blocking
finding, not a note. This is Gate 3's layout portion; the rest is in
`references/affordances.md`.

| # | Test | Pass condition | Fails on |
|---|---|---|---|
| 1 | **320px wide** | No horizontal scrollbar, nothing clipped, all targets ≥ 44×44px | Fixed widths, 2-column forms, wide tables (§5.3) |
| 2 | **2560px wide** | Content stops growing; no prose line over 75 characters; nothing re-centers | `width: 100%` on prose; a `max-w` that only appears at `2xl` |
| 3 | **200% browser zoom** at 1280px | No clipping, no overlap, no horizontal scroll (SC 1.4.4) | `height` on text boxes, `vw`-only `clamp()` (§5.4) |
| 4 | **400% zoom** at 1280px (= a 320px viewport, SC 1.4.10) | Reflows to one column, nothing lost | Desktop-only layouts that skipped §5.2's obligation |
| 5 | **Longest realistic string** in every label, name, and cell | Truncates with an ellipsis + full value on hover/focus, or wraps; no overflow | Missing `min-width: 0` (§4.5 trap 1) |
| 6 | **Longest translation** — pad every label by +40% (German) and check a 2-line label | Rows grow, nothing overlaps, no fixed-height labels | `height`, `whitespace-nowrap` on buttons, icon-and-text bars |
| 7 | **Empty content** — 0 rows, no avatar, no description | Layout holds its shape; the empty state is not a collapsed 0px box | Containers sized only by children |
| 8 | **10× content** — 10 000 rows, 40 tiles, a 4000-character description | One scroll region, virtualized or paginated; no unbounded growth of a sticky area | Nested scrollers appearing (§7.1) |
| 9 | **Keyboard scroll** — Tab through, then PageDown/Space/arrows | Focus never lands in an invisible region; the scroll container that visibly moves is the one with focus; focus ring never clipped (SC 2.4.11) | `overflow: hidden` clipping (§4.5 trap 2); unfocusable scroll regions (§7.5) |
| 10 | **In-page anchors under the sticky header** | The target's heading is fully visible after the jump | Missing `scroll-padding-top` (§7.2) |
| 11 | **RTL** — set `dir="rtl"` on `<html>` | Rails, icons, chevrons, and padding mirror; nothing overlaps | `left`/`right`, `margin-left`, `padding-left`, `text-align: left` instead of logical properties (§4.3) |
| 12 | **Layout shift** — reload on Slow 3G, hover every interactive element | Nothing jumps; CLS ≤ 0.1; scrollbar never toggles | All of §8 |

Then run Gate 4: `python scripts/audit_ui.py <path>` and
`python scripts/tokens.py contrast --tokens <file>`. Both exit 0. The audit's `ROBUST001`,
`ROBUST002`, and `ROBUST004` rules are this file's mechanical portion; the other nine items
above are manual and get checked by hand.
