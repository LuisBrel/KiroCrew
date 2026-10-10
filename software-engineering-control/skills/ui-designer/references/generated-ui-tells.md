# Generated-UI Tells

This file owns the catalogue of what generated UI looks like and the exact replacement for
each tell. It is required reading before writing any component, spec, or CSS — load it in
Mode C, D, E, and F. Every entry names the tell, why a model emits it, the fix with exact
values, and a detection command.

---

## 1. How to use this file

**Before you write:** read the tell names in §2–§7. You do not need the bodies until you hit
one; the names alone are the checklist.

**After you write:** run the 10-second detector in §8 against your own output, then
`python scripts/audit_ui.py <file>` (Gate 4).

**Tell IDs** are `A1`–`F6`. Cite them in critiques (`references/critique.md`) so a finding
has a fix attached instead of an opinion.

### 1.1 The four root causes

Almost every tell below comes from one of these. Knowing which one lets you predict the
tell before you make it.

| Cause | Mechanism | Tells it produces |
|---|---|---|
| **Training-distribution mode** | Bootstrap-era templates and landing-page tutorials are massively over-represented, so the highest-probability layout is a hero + three cards regardless of the brief. | A1, A2, A3, A8, B2 |
| **Path of least tokens** | One class (`opacity-50`, `text-gray-600`, `gap-4`) satisfies the sentence "make it look styled" with the fewest decisions. Decisions get collapsed, not made. | B1, B3, C2, C4, D3 |
| **No state matrix** | Nothing in the prompt forces enumeration, so only the state visible in the request gets written — which is always `default` with data present. | C1, C5, C7, C8, C9, F1 |
| **No rendering feedback loop** | You cannot see the output, so failures that are only visible when rendered (overflow, 320 px, 200 % zoom, layout shift) are invisible while writing. | F2, F3, F4, F5, A4, A6 |

### 1.2 Two rules that prevent more tells than any single fix

1. **Write the extreme case first.** Build the table with 0 rows and with a 240-character
   name in it, then add the normal case. The reverse order never gets done.
2. **Every value comes from a token.** A hard-coded `#3b82f6`, `gap: 14px`, or
   `transition: 0.3s` is itself a tell, because the token sets in
   `references/tokens.md` contain no such values.

---

## 2. Group A — Layout tells

### A1. Three cards in a row

**Looks like** `grid grid-cols-3 gap-6` holding three feature cards, three stats, or three
plan tiers — where the brief named two things or five.

**Why** The 3-column feature grid is the single most common layout in the training data. It
is emitted as a default container, then content is invented to fill slot 3 (see E7).

**Fix**
- Card count comes from the data, not the grid. If you cannot name item 3 from the filled
  `assets/templates/ui-brief.md`, there are two items.
- 2 items: `grid-cols-1 md:grid-cols-2`. 4+ items of unknown count:
  `grid-template-columns: repeat(auto-fill, minmax(280px, 1fr))`.
- Unequal importance means unequal size — see A4.

```html
<!-- WRONG: grid dictates content count; third card is padding -->
<div class="grid grid-cols-3 gap-6">
  <Card title="Fast" /><Card title="Secure" /><Card title="Scalable" />
</div>

<!-- RIGHT: count from data, wraps by measured width, single column at 320px -->
<div class="grid gap-4 [grid-template-columns:repeat(auto-fill,minmax(280px,1fr))]">
  {features.map(f => <Card key={f.id} {...f} />)}
</div>
```

**Detect** `rg -n 'grid-cols-3' --glob '*.{tsx,jsx,html}'` then check the mapped array
length is genuinely 3.

---

### A2. The centered gradient hero

**Looks like** A full-bleed `bg-gradient-to-br from-indigo-500 to-purple-600`, centered
`text-5xl` headline, two buttons, `py-24`.

**Why** It is the highest-probability answer to "make a landing page", and it is
symmetrical, which requires no hierarchy decisions.

**Fix**
- Default marketing hero: flat `surface`, one `accent` element, asymmetric split
  `grid-template-columns: minmax(0,7fr) minmax(0,5fr)` at `lg` (1024px), stacked below.
- Gradients are permitted in exactly two places: (a) a 2-stop black scrim at 0→60 % alpha
  over a photo, so text hits 4.5:1; (b) `surface` → `surface-raised`, a lightness delta
  of ≤ 4 %. Never two saturated hues.
- Hero vertical rhythm: `py-16` (64px) at `sm`, `py-24` (96px) at `lg`. Not `py-32`.

**The measured reason to avoid it:** white text at 80 % opacity over `#8b5cf6` is
**3.29:1** — fails SC 1.4.3 (4.5:1) for body text. Over `#3b82f6` it is **2.92:1**. Gradient
heroes fail contrast at one end of the gradient nearly every time.

**Detect** `rg -n 'bg-gradient|linear-gradient' --glob '*.{tsx,jsx,css,html}'`

---

### A3. `max-w-7xl` on everything

**Looks like** Every page wrapped in `mx-auto max-w-7xl px-4` — including a dashboard that
should use the whole screen and a docs page whose text is now 1200px wide.

**Why** One container class works everywhere without thinking about content type, so it is
emitted once and copied.

**Fix** Container width comes from the archetype (`references/purpose.md`):

| Archetype | Container | Reason |
|---|---|---|
| dashboard | `width: 100%`, padding 24px, no max | The screen is the resource being spent |
| data-tool | `width: 100%`, padding 16px | Columns need the pixels |
| marketing | 1120px (`max-w-6xl`); prose column 65ch | 45–75 char measure |
| docs | Content 68ch + 240px nav rail | Reading measure dominates |
| editor | `100%`; document body 80ch | Chrome full-width, content measured |
| mobile-consumer | `100%`, 16px gutters | No max ever applies |
| internal-admin | `100%` up to 1536px, then centered | Tables want width, forms do not |
| kiosk | `100%`, fixed viewport, no scroll | Single-screen |

Text measure rule: **45–75 characters per line, target 66.** `max-w-prose` is `65ch`. A
1280px container at 16px is roughly 150 characters — twice the readable maximum.

**Detect** `rg -n 'max-w-7xl|max-w-screen-'` — every hit needs a justification from the
table above.

---

### A4. Equal-width columns for unequal content

**Looks like** `grid-cols-2` with a 3-line form on the left and a 40-row log on the right;
or a sidebar and main content both at `1fr`.

**Why** Equal fractions are the default output of a grid statement, and the model cannot see
that one side is now 60 % empty.

**Fix**
- Fixed-purpose rails get fixed widths: nav 240–280px, filter panel 280–320px, detail
  drawer 360–420px, all paired with `minmax(0, 1fr)` for the flexible side.
- Two content areas of different weight: `minmax(0,7fr) minmax(0,5fr)` or `2fr 1fr`.
- **`minmax(0, 1fr)` not `1fr`** — plain `1fr` has `min-width: auto`, so one long
  unbreakable string blows the column past the container. This is the most common cause of
  a horizontal scrollbar in generated grids.

```css
/* WRONG: 1fr floors at content width; a long URL overflows the page */
.layout { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }

/* RIGHT: fixed rail, shrinkable main, no overflow */
.layout { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 24px; }
```

**Detect** `rg -n 'grid-template-columns:\s*(1fr\s+)+1fr|grid-cols-2'`

---

### A5. A 12-column grid for a 2-element layout

**Looks like** `<div class="grid grid-cols-12"><div class="col-span-8">…</div><div
class="col-span-4">…</div></div>` for a page with a main area and a sidebar.

**Why** "Responsive layout" retrieves the 12-column Bootstrap pattern, which brings its own
vocabulary whether or not 12 tracks are used.

**Fix** Use 12 columns only when **three or more distinct span values** appear across the
page or across breakpoints. Otherwise: `flex` with one `min-w-0 flex-1`, or an explicit
2-value `grid-template-columns`. Two elements need two numbers, not twelve.

**Detect** `rg -n 'grid-cols-12'` then count distinct `col-span-*` values in the file; fewer
than 3 means collapse it.

---

### A6. Marketing padding on dense data

**Looks like** Table rows at `py-6` (48px of vertical padding), `space-y-8` between
dashboard cards, `p-8` inside a stat tile. Six rows fill a 1080px screen.

**Why** Padding values are retrieved from the same distribution as the hero (A2). Nothing in
the prompt says the user stares at this for eight hours.

**Fix** Density is a decision, made once per screen, from `references/purpose.md`:

| Density | Row height | Cell padding (y/x) | Gap between groups | Use for |
|---|---|---|---|---|
| compact | 32px | 4px / 8px | 12px (space-3) | data-tool, technical-dense, log views |
| default | 40px | 8px / 12px | 16px (space-4) | internal-admin, dashboard tables |
| comfortable | 48px | 12px / 16px | 24px (space-6) | mobile-consumer, forms, settings |

Dashboard section gap: **16–24px**, not 64–96px. Reserve `space-16` (64px) and above for
marketing and docs page sections.

**Detect** `rg -n 'p[xy]?-(8|10|12|16|20|24)' --glob '*table*'` and any `space-y-(8|10|12)`
inside a dashboard or data-tool file.

---

### A7. No visual grouping — everything at one level

**Looks like** Twelve controls, all `space-y-4` apart, no borders, no headings, no surface
change. The eye has no entry point.

**Why** A flat list of siblings is the shortest correct-looking markup. Grouping requires
deciding what belongs together, which the brief rarely states explicitly.

**Fix** Exactly **three** elevation levels per screen, and grouping expressed by proximity
before it is expressed by borders:

| Level | Token | Treatment |
|---|---|---|
| 0 page | `surface-sunken` or `surface` | no border, no shadow |
| 1 section | `surface-raised` | `1px solid border`, radius `md` (8px), padding 16px |
| 2 overlay | `surface-raised` + shadow rung 2–3 | popover, modal — see B3 |

Proximity ratio **1:3**: related items 8px apart, the gap to the next group 24px. If two
groups are 16px and 20px apart, they read as one group; the reader cannot resolve a 4px
difference.

Section headings: 14px / weight 600 / `text-muted`, `margin-bottom: 8px`. Not 24px bold.

**Detect** A container with more than 6 direct children and no `border`, `bg-`, or heading
element among them.

---

### A8. The lone icon in a circle

**Looks like** `<div class="w-12 h-12 rounded-full bg-indigo-100 flex items-center
justify-center"><Icon class="w-6 h-6 text-indigo-600"/></div>` above every card title.

**Why** It fills vertical space and looks designed at zero information cost. Feature-card
templates in the training data almost all have it.

**Fix**
- An icon must disambiguate, indicate state, or replace a word. A generic
  `sparkles`/`shield`/`zap` above a heading does none of those — delete it.
- When an icon is warranted, put it **inline with the label**: 16px icon with 14px text,
  20px with 16px text, `gap: 8px`, `flex-shrink: 0`, and `aria-hidden="true"` when the label
  is adjacent.
- Circular containers are reserved for things that are actually round: avatars, status
  dots, radio inputs, progress rings.
- Icon-only controls need `aria-label` and a ≥44×44px hit area (padding, not icon size).

```html
<!-- WRONG: decorative chrome, no information, announced as nothing -->
<div class="w-12 h-12 rounded-full bg-indigo-100 grid place-items-center">
  <SparklesIcon class="w-6 h-6 text-indigo-600" />
</div>
<h3 class="mt-4 text-lg font-bold">Automations</h3>

<!-- RIGHT: heading carries it; icon only where it marks state -->
<h3 class="text-base font-semibold">Automations</h3>
<p class="mt-1 text-sm text-[--text-muted]">Runs when a deal closes.</p>
```

**Detect** `rg -n 'rounded-full' -A2 | rg 'w-(10|12|14|16)'` — inspect each for whether the
circle carries meaning.

---

## 3. Group B — Color and type tells

### B1. `text-gray-600` for all secondary text

**Looks like** Every non-heading string is `text-gray-600`; sometimes `text-gray-500` and
`text-gray-400` appear too, with no rule for which.

**Why** It is the single most frequent secondary-text class in the corpus and it always
looks acceptable at first glance, so it is emitted instead of a hierarchy decision.

**Fix** Three text tiers, and only three. Values and measured ratios on white (`#ffffff`):

| Token | Light value | On `surface` | Use for |
|---|---|---|---|
| `text` | `#16181d` | 17.8:1 | headings, body, table cells, labels |
| `text-muted` | `#4b5563` | 7.6:1 | secondary description, section headings, metadata |
| `text-subtle` | `#6b7280` | 4.8:1 | timestamps, placeholders, disabled-adjacent hints |

Rules:
- A fourth tier is a bug. If something needs to recede further, it should be removed or moved.
- **`text-subtle` (`#6b7280`) on `surface-sunken` (`#f4f5f7`) is 4.43:1 — it fails SC 1.4.3.**
  On any tinted surface, step up to `text-muted`. Verify with
  `python scripts/tokens.py contrast --tokens <file>`, which checks pairs, not colors.
- Never Tailwind's palette directly in a component; use the semantic token
  (`references/tokens.md` §2). `text-gray-400` on white is **2.54:1** and is never legal
  for text.

**Detect** `rg -n 'text-(gray|slate|zinc|neutral)-(300|400|500|600|700)'` — any hit is both a
hard-coded color and, at 300/400, a contrast failure.

---

### B2. Purple-to-blue gradients

**Looks like** `from-purple-500 to-blue-500` on the hero, the primary button, the avatar
fallback, and the empty-state illustration.

**Why** Indigo/violet is the default accent of the frameworks the model saw most, and a
2-stop gradient reads as "designed" for one token of effort.

**Fix**
- One flat `accent`. Default `#1f6feb` (4.63:1 white-on-accent, passes 4.5:1 for body).
  `accent-hover` `#1a5fd0` (5.85:1).
- If a gradient is genuinely required (a chart fill, a scrim), keep **one hue** and a
  lightness delta ≤ 8 %.
- Text over any gradient must clear 4.5:1 at **both** stops — measure both, not the middle.
- Accent surface area budget: ≤ 10 % of the viewport. If two things are accent-colored in
  one view, one of them is not the primary action.

**Detect** `rg -n 'from-(purple|violet|indigo|fuchsia)-\d00'`

---

### B3. The same shadow on every surface

**Looks like** `shadow-lg` on cards, dropdowns, modals, and the header — so nothing reads as
closer to the user than anything else, and the page looks fuzzy.

**Why** One shadow class is the minimum-decision way to "add depth"; shadow-as-elevation
requires a z-order model that no prompt supplies.

**Fix** One shadow per elevation rung, and elevation equals z-order:

| Rung | Where | Shadow |
|---|---|---|
| 0 | resting card, table, input | none — `1px solid var(--border)` |
| 1 | raised card, sticky header | `0 1px 2px rgb(0 0 0 / .06), 0 1px 3px rgb(0 0 0 / .10)` |
| 2 | dropdown, popover, tooltip | `0 4px 8px -2px rgb(0 0 0 / .10), 0 2px 4px -2px rgb(0 0 0 / .06)` |
| 3 | modal, drawer | `0 16px 32px -8px rgb(0 0 0 / .18), 0 4px 8px -4px rgb(0 0 0 / .10)` |

- Borders do the work at rung 0. A shadow with no border on a light surface reads as blur.
- **In dark mode shadows are nearly invisible.** Replace them with a surface lightness step
  (`surface` `#16181a` → `surface-raised` `#1f2226`) plus a `border` one step lighter.
  Keeping `shadow-lg` in dark mode is itself a tell.

**Detect** `rg -c 'shadow-(md|lg|xl|2xl)'` — more than two distinct shadow values, or the
same value on both a card and a modal, is the failure.

---

### B4. Five font sizes that differ by 1px

**Looks like** `text-[15px]`, `text-base`, `text-[17px]`, `text-lg` on one screen; or 13/14/15
all present with no rule.

**Why** Sizes are chosen locally, per element, in separate generation steps, with no scale in
context. Nothing forces reconciliation afterwards.

**Fix** One scale, ratio ≈1.20, rounded to whole px:

`12 · 14 · 16 · 18 · 20 · 24 · 30 · 36 · 48`

- **At most 4 sizes on one screen.** A dashboard usually needs 3: 12 (meta), 14 (body/cells),
  20 (section title).
- Any two sizes within 2px of each other collapse to one. 15px does not exist.
- Line height: 1.5 for body ≤16px, 1.4 at 18–20px, 1.25 at ≥24px, 1.1 at ≥36px. Larger text
  needs *less* leading, not more.
- Full scale, pairings, and measure in `references/typography.md`.

**Detect** `rg -no 'text-\[\d+px\]|font-size:\s*\d+px' | sort -u` — arbitrary sizes are all
off-scale by definition.

---

### B5. Bold applied to whole sentences

**Looks like** `<p class="font-bold">Your subscription renews on the 14th and you will be
charged $29 unless you cancel before then.</p>`

**Why** "Emphasize this" maps to `font-bold` on the nearest block element. Emphasis at
sentence scale is indistinguishable from no emphasis.

**Fix**
- Weight 600 on **≤ 6 words**. Beyond that, emphasis comes from a leading label, a color
  tier, or position — not weight.
- Two weights per screen maximum: 400/600 (or 500/700 for a display pairing). Three weights
  is a system with no rule.
- Never bold + accent color + larger size on the same string. One emphasis channel.

```html
<!-- WRONG: whole sentence bold = nothing emphasized -->
<p class="font-bold">Renews 14 Aug and charges $29 unless you cancel first.</p>

<!-- RIGHT: label + value carries the hierarchy -->
<p class="text-sm text-[--text-muted]">
  Renews <span class="font-semibold text-[--text]">14 Aug</span> · $29
</p>
```

**Detect** `rg -n 'font-bold' -g '*.{tsx,jsx,html}'` and check word count of the wrapped
string.

---

### B6. Pure `#000` on pure `#fff`

**Looks like** `color: #000; background: #fff;` or `text-black bg-white`.

**Why** They are the two named colors that always exist, and 21:1 sounds like the best
possible contrast, so it is chosen as a safe answer.

**Fix**
- Light: `text` `#16181d` on `surface` `#ffffff` or `#fdfdfc` — **17.8:1**. Enough headroom
  for AAA, without the halation that pure black on pure white produces at small sizes.
- Dark: `text` `#e6e8eb` on `surface` `#16181a` — **14.5:1**. Never `#fff` on `#000`; the
  luminance step causes visible smearing on OLED and for astigmatic readers.
- 21:1 is not a target. 4.5:1 body / 3:1 large is the floor; 7–17:1 is the working range.

**Detect** `rg -n '#000\b|#000000|text-black|bg-black|#fff\b|#ffffff|bg-white' -g '!*token*'`

---

### B7. Accent used for both a link and a danger action

**Looks like** A blue "Delete account" button; or `text-red-600` used for a required-field
asterisk, a nav item, and a real error, so red no longer means danger.

**Why** Colors are selected per element for local legibility, not from a role table. There is
no global check that a color still means one thing.

**Fix** One token, one role. No overlap:

| Role | Token | Light value | Ratio on `surface` |
|---|---|---|---|
| primary action, links | `accent` | `#1f6feb` | 4.63:1 |
| primary action hover | `accent-hover` | `#1a5fd0` | 5.85:1 |
| text/icon on accent fill | `accent-text` | `#ffffff` | 4.63:1 on accent |
| destructive action, error | `danger` | `#b42318` | 6.57:1 |
| caution, degraded | `warn` | `#b54708` | 5.43:1 |
| success, healthy | `ok` | `#067647` | 5.69:1 |
| neutral information | `info` | `#175cd3` | 5.99:1 |
| focus indicator | `focus-ring` | `= accent` | needs ≥3:1 vs both sides |

- Destructive buttons: `danger` background + `#ffffff`, or `danger` text with a `danger`
  border. Never `accent`.
- Required-field marker is not `danger` — use `text-subtle` and the word "Required".
- **Nothing is conveyed by color alone** (SC 1.4.1). Status needs an icon or a word next to
  the color. See `references/color.md` for the colorblind-safe pairings.

**Detect** `rg -n 'bg-(red|rose)-\d00' -A3 | rg -i 'delete|remove|cancel|save|submit'` — and
inspect any accent-colored destructive control by hand.

---

### B8. Dark mode by inverting lightness

**Looks like** `.dark { filter: invert(1) hue-rotate(180deg) }`, or a token file where every
dark value is the light ramp read backwards: `gray-50 ↔ gray-900`, accent unchanged.

**Why** Inversion is a one-line transform that produces something that renders. A second
ramp requires a second contrast pass, which nothing demands.

**Fix** Dark is a separate ramp with its own rules:

| Rule | Light | Dark |
|---|---|---|
| Elevation direction | raised is *lighter* + shadow | raised is *lighter*, no shadow |
| `surface` | `#ffffff` | `#16181a` |
| `surface-raised` | `#ffffff` + border | `#1f2226` |
| `surface-sunken` | `#f4f5f7` | `#101214` |
| `text` | `#16181d` (17.8:1) | `#e6e8eb` (14.5:1) |
| `text-muted` | `#4b5563` (7.6:1) | `#a3aab8` (7.6:1) |
| `text-subtle` | `#6b7280` (4.8:1) | `#8b929e` (5.7:1) |
| `accent` | `#1f6feb` (4.6:1) | `#4f9bff` (6.3:1) |
| `border-strong` | `#868d97` (3.35:1) | `#6e7681` (3.9:1) |

- Accent must be **lightened** in dark mode; the light-mode accent on a dark surface usually
  lands under 3:1.
- Large saturated fills get desaturated 5–10 % in dark mode or they vibrate.
- Never `filter: invert()` — it inverts photos, logos, and syntax highlighting too.
- Elevation in dark mode comes from lightness, not shadow (see B3).
- Both themes must pass `python scripts/tokens.py contrast --tokens <file>`. Full theming model in
  `references/tokens.md` §5.

**Detect** `rg -n 'filter:\s*invert|invert\(1\)|hue-rotate'`

---

## 4. Group C — State tells

`references/states.md` holds the full matrices; this section holds the failures.

### C1. No hover state at all

**Looks like** `<button class="bg-[--accent] text-white px-4 py-2 rounded-md">Save</button>`
— no `hover:` anything.

**Why** The default state is the only one named in the request, and there is no rendering
step where the absence becomes visible.

**Fix** Every clickable element changes **background or border** on hover, in `fast` (120ms):

| Element | Hover change |
|---|---|
| filled button | `accent` → `accent-hover` |
| outline / ghost button | background `transparent` → `surface-sunken` |
| table row | background → `surface-sunken` |
| list item / menu item | background → `surface-sunken`, no text change |
| link | `text-decoration-thickness` 1px → 2px, or add underline |
| icon-only control | background → `surface-sunken`, radius `sm` |

```css
.btn { background: var(--accent); transition: background-color 120ms ease-out; }
.btn:hover { background: var(--accent-hover); }
```

**Detect** count interactive elements vs `:hover`/`hover:` occurrences in the file; a gap is
the finding.

---

### C2. Hover that only changes opacity

**Looks like** `hover:opacity-80` or `hover:opacity-90` on a button.

**Why** One class covers every element type without knowing its background, so it
generalizes — which is exactly why it is wrong.

**Fix** Opacity fades the **label along with the background**, so contrast drops on hover: a
white-on-`#1f6feb` button at `opacity: .8` over a white page composites to `#ffffff` on
`#4c8cef` — **3.33:1**, down from 4.63:1, so hovering breaks SC 1.4.3. Change
the background token instead (C1). Opacity is legitimate only for a whole element
entering/leaving, never as a hover treatment.

**Detect** `rg -n 'hover:opacity-|:hover\s*\{[^}]*opacity'`

---

### C3. No `:focus-visible` style

**Looks like** No focus rule anywhere, or `focus:outline-none` with nothing replacing it
(see D3).

**Why** Focus is invisible when driving with a mouse and is never mentioned in a request, so
it is the first state dropped.

**Fix** One global rule, then component overrides only where the outline is clipped:

```css
:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
  border-radius: inherit;
}
```

- The ring must be **≥3:1 against the component and against the adjacent background**
  (SC 1.4.11, SC 2.4.7). On a dark control, use a 2px light inner ring plus the accent outer.
- `outline-offset: 2px` keeps it off the control edge; inside a `overflow: hidden` parent use
  `box-shadow: 0 0 0 2px var(--surface), 0 0 0 4px var(--focus-ring)`.
- Tailwind: `focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2`
  plus a ring color token — `outline-none` is only acceptable when a `ring` replaces it in
  the same class list.
- Focused element must not be hidden behind a sticky header (SC 2.4.11): add
  `scroll-margin-top` equal to the header height.

**Detect** `rg -c 'focus-visible'` — zero in a file with interactive elements is a blocker.

---

### C4. Disabled done with opacity only

**Looks like** `<button className="opacity-50" onClick={submit}>Save</button>` — still
clickable, still focusable, and the label is now unreadable.

**Why** `opacity-50` is the shortest expression of "looks off". The functional half of
disabled (no activation, announced state) is a separate concern that nothing prompts for.

**Fix** Three things must all be true:

1. **Behavior:** the native `disabled` attribute on `<button>`/`<input>`, which blocks the
   click and removes it from the tab order. If the control must stay focusable so a
   screen-reader user can find out *why*, use `aria-disabled="true"` and return early in the
   handler — do not use both.
2. **Appearance from tokens, not opacity:** background `surface-sunken` `#f1f2f4`, text
   `#6b7280` (**4.32:1** on that background), border `--border`. WCAG exempts disabled
   controls from 1.4.3, but a label the user cannot read is still a defect.
3. **Explanation:** never a disabled control with no reason. Put the reason in adjacent text
   or a `title`/tooltip on a wrapper — a `disabled` element does not fire hover events, so
   the tooltip must sit on the parent.

`cursor: not-allowed` on the disabled control. Never `pointer-events: none` as the only
guard — it also blocks the explanatory tooltip.

**Detect** `rg -n 'opacity-(40|50|60)' -g '*.{tsx,jsx,html}'` and
`rg -n 'disabled' -A1 | rg 'onClick'`

---

### C5. No loading state

**Looks like** A component that renders `data.map(...)` with no branch for `data === undefined`
— so the first paint is a blank region, then content appears and shifts the page.

**Why** The example data is inline and synchronous in the model's mental model of the
component; async only exists if the prompt mentions fetching.

**Fix** Every data-backed view declares four branches: `loading`, `empty`, `error`, `data`.
Timing thresholds:

| Elapsed | Show |
|---|---|
| 0–150ms | nothing (a flash of skeleton is worse than a pause) |
| 150ms–1s | in-place inline indicator; keep the previous content visible for refreshes |
| > 1s | skeleton matching the final geometry |
| > 10s | progress with a count ("142 of 3,000") or a cancel control |

Mark the region `aria-busy="true"` while loading and announce completion in a
`role="status"` live region.

---

### C6. Spinner over a blank page instead of a skeleton

**Looks like** `{loading ? <Spinner/> : <Table/>}` — a centered spinner, then the table
appears at a different height and everything below jumps.

**Why** A spinner is one component and works for any content; a skeleton requires knowing the
final layout, which means reading your own component again.

**Fix**
- Skeleton = the **same box geometry as the real content**: same row height, same column
  widths, radius `sm` (4px), fill `surface-sunken`. Render the real number of rows if known,
  otherwise 5.
- Reserve the space so nothing shifts: `min-height` on the container equal to the loaded
  height, or `aspect-ratio` for media.
- The shimmer animation must be behind `@media (prefers-reduced-motion: no-preference)`, and
  it never loops faster than 1.5s. See `references/motion.md`.
- Spinners are for in-place, sub-second, single-control waits (a button that is submitting),
  not for regions.

```jsx
// WRONG: layout jumps, no shape information
{loading ? <Spinner /> : <Table rows={rows} />}

// RIGHT: same geometry, no shift, announced
<div aria-busy={loading}>
  {loading ? <TableSkeleton rows={5} rowHeight={40} /> : <Table rows={rows} />}
</div>
```

**Detect** `rg -n 'loading\s*\?\s*<(Spinner|Loader|Loading)'`

---

### C7. No empty state

**Looks like** A table that renders `<tbody>` with zero `<tr>` — a header, then nothing. Or
the text "No data".

**Why** Zero rows is not in the sample data, and "No data" satisfies the shape of an empty
state while carrying no information.

**Fix** Four parts, in this order, and never an illustration in place of them:

1. **What this list is** — "No invoices yet"
2. **Why it is empty / what fills it** — "Invoices appear here after you send your first one."
3. **One primary action** — the same button as the toolbar's primary action
4. Optional: one link to docs

Sizing: centered in the content area, `max-width: 44ch`, `padding: 32px`, title 16px/600,
body 14px `text-muted`. Not a full-page hero.

**Detect** `rg -n '(rows|items|data)\.map' -B3` and confirm a `length === 0` branch exists.

---

### C8. The same empty state for first-run and filtered-to-nothing

**Looks like** "No invoices yet — create your first invoice" shown to a user who has 400
invoices and typed a search that matched none. The primary action creates a record they did
not want.

**Why** One empty branch (`length === 0`) is one condition; distinguishing causes requires
knowing whether a filter is active, which is a second piece of state.

**Fix** Branch on `hasFilters`, not just on `length`:

| Condition | Title | Body | Action |
|---|---|---|---|
| 0 records, no filter | "No invoices yet" | "Invoices appear here after you send your first one." | **New invoice** |
| 0 results, filter active | "No invoices match these filters" | Echo the filters: "Status: overdue · Last 7 days" | **Clear all filters** (secondary: remove one chip) |
| 0 results, search query | "No results for \"acme corp\"" | "Check the spelling or search all fields." | **Clear search** |
| error, not empty | see C9 | | |

```jsx
if (error) return <ErrorState error={error} onRetry={refetch} />;
if (loading) return <TableSkeleton rows={5} />;
if (rows.length === 0 && hasActiveFilters) return <NoMatches filters={filters} onClear={clearAll} />;
if (rows.length === 0) return <FirstRun onCreate={create} />;
```

**Detect** `rg -n 'length === 0|length == 0|!.*\.length'` — one occurrence per view means one
empty state, which is the bug.

---

### C9. "Something went wrong"

**Looks like** `<p>Something went wrong. Please try again later.</p>`, or a `toast.error("An
error occurred")`.

**Why** It is safe under uncertainty: it is never factually wrong. It is also never
actionable, and it discards the one thing support needs.

**Fix** Four parts:

1. **What failed**, in the user's terms — "Could not save the invoice."
2. **Why**, if known — "The connection timed out." If not known, say so: "The server did not
   explain why."
3. **What to do next** — one concrete instruction, plus a **Retry** control if retryable.
4. **A copyable code** — request id / error code in a monospace element that is
   selectable, with a copy button. This is the reason blanket `user-select: none` (D2) is a
   real defect.

Also: distinguish retryable from permanent. A 403 with a Retry button is a lie. Never lose
the user's input on a failed submit — the form keeps its values (F1). Field-level errors go
next to the field, not in a toast (a toast disappears before it can be acted on).

```html
<!-- WRONG -->
<p>Something went wrong. Please try again later.</p>

<!-- RIGHT -->
<div role="alert" class="…">
  <p class="font-semibold">Could not save the invoice.</p>
  <p class="text-sm text-[--text-muted]">The server timed out after 30 seconds.
     Your changes are still here — try again.</p>
  <button type="button" class="…">Retry</button>
  <code class="select-text text-xs text-[--text-subtle]">req_8f21c0ad</code>
</div>
```

**Detect** `rg -in 'something went wrong|an error occurred|oops|unexpected error|invalid input'`

---

## 5. Group D — Interaction tells

### D1. `<div onClick>`

**Looks like** `<div onClick={select} className="cursor-pointer">…</div>` — not focusable,
no role, no keyboard activation, announced as nothing.

**Why** A `div` accepts any styling with no default behavior to override, so it is the least
resistant container. `cursor-pointer` makes it look interactive, which hides the defect.

**Fix**
- Navigation → `<a href>`. Action → `<button type="button">`. Always. `type="button"` matters:
  a `<button>` inside a form defaults to `submit`.
- Reset button styling with `appearance: none; background: none; border: 0; padding: 0;
  font: inherit; color: inherit; text-align: inherit;` rather than avoiding the element.
- If a non-native element is unavoidable (a whole row, a card), it needs **all four**:
  `role="button"`, `tabIndex={0}`, `onKeyDown` handling Enter **and** Space with
  `preventDefault()` on Space, and an accessible name.

```jsx
// WRONG: mouse-only, invisible to assistive tech (SC 2.1.1, 4.1.2)
<div onClick={select} className="cursor-pointer">Select plan</div>

// RIGHT
<button type="button" onClick={select} className="…">Select plan</button>
```

**Detect** `rg -n '<(div|span|li|tr|td)[^>]*onClick'`

---

### D2. `user-select: none` inherited over content

**Looks like** `body { user-select: none }` or `.card { user-select: none }` — so the user
cannot copy an error code, an API key, a hash, or a log line.

**Why** It is copied from drag-and-drop and canvas tutorials where it belongs on the handle,
and CSS inheritance carries it to everything inside.

**Fix**
- Allowed on: `button`, `[role="button"]`, `[role="tab"]`, `label`, drag handles, resize
  grips, the numbers on a stepper. Nothing else.
- Never on `body`, `main`, a card, a table, a modal, or any text container.
- Content that is copied often — IDs, error codes, hashes, keys, URLs, log lines, SQL —
  gets `user-select: text` explicitly **and** a copy button. Both, not either.
- Truncated values stay fully copyable: truncation is visual (`text-overflow: ellipsis`), so
  the full string is still in the DOM and still selectable.

```css
/* WRONG: inherits to every descendant */
body { user-select: none; }

/* RIGHT: chrome only */
button, [role="button"], [role="tab"], label, [data-drag-handle] { user-select: none; }
code, kbd, samp, .id, .log-line { user-select: text; }
```

**Detect** `rg -n 'user-select:\s*none|select-none'` and check the selector is chrome-only.

---

### D3. `outline: none`

**Looks like** `*:focus { outline: none }`, `.btn:focus { outline: 0 }`, or
`focus:outline-none` with no `ring` in the same class list.

**Why** The default browser focus ring looks unstyled, so it gets removed as a cleanup step,
and the replacement is a separate decision that does not happen.

**Fix** `outline: none` is legal **only** on the same selector that adds a visible
replacement. See C3 for the exact rule. `:focus-visible` already suppresses the ring for
mouse users — that is what it is for, so there is no reason to remove the outline at all.

Never `* { outline: none }`. This is the most common WCAG failure in generated UI
(SC 2.4.7 Focus Visible).

**Detect** `rg -n 'outline:\s*(none|0)|outline-none'` then confirm a `ring-`/`box-shadow`/
`outline` replacement on the same selector.

---

### D4. Modal with no Escape and no focus return

**Looks like** A fixed overlay div, a ✕ that calls `setOpen(false)`, and nothing else. Tab
walks out into the page behind it; Escape does nothing; on close, focus is on `<body>` so the
next Tab starts from the top of the document.

**Why** Visual containment is what "modal" means in the training data. Focus management is
invisible and has no visual symptom.

**Fix** Prefer the native element — it provides Escape, the top layer, `::backdrop`, focus
containment, and focus return for free:

```html
<dialog id="confirm" aria-labelledby="confirm-title">
  <h2 id="confirm-title">Delete 3 invoices?</h2>
  <p>This cannot be undone.</p>
  <button type="button" data-close>Cancel</button>
  <button type="button" class="danger">Delete 3 invoices</button>
</dialog>
<script>
  const d = document.getElementById('confirm');
  document.getElementById('open').addEventListener('click', () => d.showModal());
  d.querySelector('[data-close]').addEventListener('click', () => d.close());
</script>
```

If you hand-roll it, all seven are required: `role="dialog"` + `aria-modal="true"`;
`aria-labelledby` pointing at the title; focus moved to the first interactive element (or the
dialog) on open; focus cycled at both ends; Escape closes; focus returned to the trigger on
close; background made non-interactive (`inert` on the page wrapper) and page scroll locked.

**Dismissal rules:** backdrop click closes informational overlays only. A destructive
confirmation or a form with unsaved input must **not** close on backdrop click, and Escape on
a dirty form asks before discarding.

**Detect** `rg -n 'role="dialog"|<dialog' -A20 | rg -c 'Escape|aria-modal'`

---

### D5. Dropdown with no keyboard model

**Looks like** A `<button>` that toggles a `<div>` of `<div onClick>` options. Arrow keys
scroll the page; the current value is not marked; Escape does nothing.

**Why** Open/closed is one boolean; a listbox is a roving-focus state machine. The boolean
renders correctly, so it looks finished.

**Fix** Use `<select>` when the options are a plain list — it is free and correct on every
platform. For a custom listbox, this key table is the contract:

| Key | Behavior |
|---|---|
| Enter / Space / Down on trigger | open, focus the selected option (or the first) |
| Up / Down | move active option, wrap off |
| Home / End | first / last option |
| A–Z typed | type-ahead to the first match, 500ms buffer reset |
| Enter | commit and close, return focus to trigger |
| Escape | close, **restore the previous value**, return focus to trigger |
| Tab | commit, close, move to the next control |

Structure: trigger has `aria-expanded`, `aria-haspopup="listbox"`, `aria-controls`; the list
has `role="listbox"`; options have `role="option"` and `aria-selected`; the active option is
tracked with `aria-activedescendant` on the trigger (keeps DOM focus on the trigger so
type-ahead works).

Plus, from Gate 3: group headers are non-focusable; a search field appears inside the menu
above ~10 options and is autofocused with a "no matches" state; above ~100 options,
virtualize; the selected option shows a **check mark**, not only a background highlight
(SC 1.4.1); the trigger shows the chosen value, not the placeholder.

Full spec in `references/components/` (index in `references/components.md`).

**Detect** `rg -n 'aria-expanded' -A15 | rg -c 'onKeyDown|ArrowDown'`

---

### D6. A table with clickable rows and no keyboard path

**Looks like** `<tr onClick={() => navigate(row.id)}>` — mouse-only navigation, plus
row-action buttons whose clicks also trigger the row handler.

**Why** Row click is one handler on the element that already exists. Per-cell interactive
elements mean restructuring the cell.

**Fix**
- The **primary cell contains a real link**: `<td><a href={`/invoices/${row.id}`}>INV-1042</a></td>`.
  That gives Tab access, Enter activation, middle-click, and a status-bar URL for free.
- Keep the `<tr onClick>` as a mouse convenience if you want, but it is never the only path.
- Nested controls call `event.stopPropagation()` so the row handler does not also fire.
- Selectable rows: a real `<input type="checkbox">` per row with an accessible name that
  includes the row identity ("Select invoice INV-1042"), plus `aria-selected` on the `<tr>`.
- Sortable headers: the header is a `<button>` inside `<th>`, `<th aria-sort="ascending" |
  "descending" | "none">`, and the direction is shown with an icon, not only by color.
- Row actions that appear on hover must also appear on focus-within and on coarse pointers
  (D8).

**Detect** `rg -n '<tr[^>]*onClick'`

---

### D7. Tooltip as the only source of information

**Looks like** A truncated column header, an icon-only button, or a validation rule whose
only explanation is a `title` attribute or a hover card.

**Why** A tooltip attaches information without changing the layout, which resolves an
apparent space constraint at zero layout cost.

**Fix**
- A tooltip is **redundant enrichment**. If the information is required to complete the
  task, it belongs in the visible layout: helper text under the field, a visible label, an
  expanded column.
- Requirements (SC 1.4.13): triggered by hover **and** focus, dismissible with Escape while
  the pointer stays put, hoverable so the pointer can move onto it, and persistent until
  dismissed or focus moves.
- Timing: 300–500ms open delay, 0ms close, `fast` (120ms) fade. Never a tooltip on a
  touch-only affordance.
- Never on a `disabled` element — it does not fire pointer events. Wrap it (C4).
- The `title` attribute alone is not a tooltip: it does not appear on keyboard focus, cannot
  be styled, and is unreliable on touch. Use it only as a redundant fallback.

**Detect** `rg -n 'title="' -g '*.{tsx,jsx,html}'` — every hit needs the same content visible
or reachable elsewhere.

---

### D8. Hover-only reveal on touch devices

**Looks like** `.row .actions { opacity: 0 } .row:hover .actions { opacity: 1 }` — the
delete and edit buttons do not exist on a phone or tablet.

**Why** The development mental model is a mouse. Coarse pointers have no hover, and
`:hover` on touch fires inconsistently (often sticking after a tap).

**Fix**

```css
/* Actions always present by default */
.row .actions { opacity: 1; }

/* Only fine pointers get the reveal, and focus-within also reveals */
@media (hover: hover) and (pointer: fine) {
  .row .actions { opacity: 0; transition: opacity 120ms ease-out; }
  .row:hover .actions,
  .row:focus-within .actions { opacity: 1; }
}
```

- `:focus-within` is mandatory alongside `:hover` — otherwise Tab moves focus to an invisible
  button.
- Hidden-by-opacity elements are still focusable and still announced. If they must truly be
  absent, use `display: none`, not `opacity: 0`.
- On coarse pointers, either show the actions or put them behind an always-visible overflow
  menu with a ≥44×44px target.

**Detect** `rg -n ':hover' -B2 | rg 'opacity:\s*0|invisible|hidden'` and
`rg -c 'hover: hover'`

---

### D9. Positive `tabindex`

**Looks like** `tabIndex={1}`, `tabIndex={2}` to "control the order".

**Why** It reads as an explicit ordering mechanism. It actually creates a separate,
higher-priority tab sequence ahead of every natural element on the page, in a way that
composes badly with anything added later.

**Fix** Only two values exist: `0` (make a non-native element focusable, in DOM order) and
`-1` (focusable by script only, e.g. a roving-tabindex list item or a dialog container).
**Tab order is DOM order** — to change the order, change the DOM, or use CSS `order`/grid
placement only where the visual and DOM orders can stay aligned. A visual order that
contradicts DOM order is itself a failure (SC 2.4.3, SC 1.3.2).

**Detect** `rg -n 'tabindex="[1-9]|tabIndex=\{?[1-9]'`

---

## 6. Group E — Content tells

Voice rules live in `references/content.md`. These are the
mechanical tells.

### E1. Lorem ipsum shipped

**Looks like** `Lorem ipsum dolor sit amet…` in a card body, `John Doe`, `example@example.com`,
`$99`, `Item 1 / Item 2 / Item 3`.

**Why** Placeholder text is the fastest way to fill a layout, and the layout is what the
request is about.

**Fix** Write the real domain content, and deliberately include the hard cases in the fixture
data: one string at the **longest realistic length** (a 47-character company name), one
2-line label, one non-Latin string, one `0`, one negative number, one 9-digit number, one
null. Layout that has never seen those values has not been tested.

**Detect** `rg -in 'lorem ipsum|john doe|jane doe|example\.com|placeholder text|foo bar|item [123]'`

---

### E2. Placeholder used as the label

**Looks like** `<input placeholder="Email address">` with no `<label>`.

**Why** It looks cleaner and takes one attribute instead of an element plus an `id`/`for`
pair.

**Fix** A real `<label for>` (or a wrapping `<label>`), always visible. The placeholder
disappears the moment the user types — exactly when they need to confirm which field they are
in — is invisible to some screen readers, and typically renders at 2–3:1 contrast. If space
is genuinely tight, a floating label that moves above the field is acceptable; a visually
hidden label (`sr-only`) is acceptable only where the purpose is unambiguous from context
(a search field with a magnifier icon).

Placeholders are for **format examples only**: `placeholder="+44 20 7123 4567"`.

```html
<!-- WRONG: label vanishes on input (SC 3.3.2, 1.3.1) -->
<input type="email" placeholder="Email address" />

<!-- RIGHT -->
<label for="email" class="block text-sm font-medium">Email address</label>
<input id="email" type="email" autocomplete="email" inputmode="email"
       aria-describedby="email-hint" class="…" />
<p id="email-hint" class="mt-1 text-xs text-[--text-subtle]">We use this for receipts.</p>
```

**Detect** `rg -n '<input' -g '*.{tsx,jsx,html}'` and confirm each has a matching `<label
for>`, wrapping label, or `aria-label`.

---

### E3. "Click here" / "Learn more" ×6

**Looks like** Six links on one page all reading "Learn more"; "Click here to read the docs".

**Why** Link text is generated at the moment of the link, without the page-level view that
would reveal the repetition.

**Fix** Link text names its destination and is unique on the page (a screen reader can list
links out of context — SC 2.4.4). "Click" is also wrong on touch and keyboard.

| Wrong | Right |
|---|---|
| Click here | Read the API reference |
| Learn more | Learn more about rate limits |
| Read more | Full changelog for 2.4 |
| here | the migration guide |

**Detect** `rg -in '>\s*(click here|learn more|read more|here|this link)\s*<'`

---

### E4. Button labels that are verbs with no object

**Looks like** `Submit`, `Save`, `Delete`, `OK`, `Continue`, `Confirm`.

**Why** They are the highest-frequency button strings and they fit any context, so they
survive without a decision.

**Fix** `verb + object`, matching the words in the heading. Destructive buttons state the
scope and the count, so the confirmation is not ambiguous:

| Wrong | Right |
|---|---|
| Submit | Create account |
| Save | Save changes |
| Delete | Delete 3 invoices |
| OK (on "Discard draft?") | Discard draft |
| Continue | Continue to payment |
| Yes / No | Delete workspace / Keep workspace |

A dialog's confirm button repeats the dialog's verb. A user who reads only the buttons must
still make the right choice. Keep labels to 1–3 words after the verb; a button is not a
sentence.

**Detect** `rg -in '>\s*(submit|ok|yes|no|continue|confirm|done)\s*<'`

---

### E5. Microcopy with exclamation marks

**Looks like** "Welcome back!", "Success! Your changes are saved!", "Oops! Something went
wrong!", "Let's get started!"

**Why** Cheerful microcopy is heavily represented in onboarding UI copy, and enthusiasm is
the default register when no voice is specified.

**Fix** No exclamation marks in UI copy. State what happened: "Changes saved" · "Invoice sent
to 3 recipients" · "2 of 5 rows failed to import". Also denied in this skill's output:
*delightful, seamless, beautiful, modern, clean and simple, effortless, powerful,
game-changer, unlock, elevate, supercharge, whoops, oops, uh-oh*. Do not open with a
rhetorical question. Do not use "just" ("just click here").

Sentence case for every label, heading, button, and menu item. Not Title Case, not ALL CAPS
(all-caps drops reading speed and is announced letter-by-letter by some screen readers when
faked with `text-transform` on an acronym).

**Detect** `rg -n '!["<]' -g '*.{tsx,jsx,html}'` and
`rg -in 'delightful|seamless|beautiful|effortless|supercharge|game.changer|oops|whoops'`

---

### E6. Emoji as iconography

**Looks like** `<span>✅</span> Passed`, `🚀 Deploy`, `⚠️ Warning`, emoji bullets in a
feature list.

**Why** An emoji is an inline character that needs no icon library, no SVG, and no import —
the lowest-cost way to produce a glyph.

**Fix** Use an icon set (Lucide, Heroicons, Phosphor, or inline SVG). Reasons emoji fail as
icons: they render differently on every OS and change with vendor updates; they cannot inherit
`currentColor` for a hover or dark-mode change; they are announced by their full Unicode name
("white heavy check mark") which is rarely the intended label; they do not align to the text
baseline consistently; and their intrinsic size does not follow the icon scale.

Icon rules: sizes 16 / 20 / 24px only, stroke 1.5–2px, `currentColor`, `aria-hidden="true"`
when a text label is adjacent, `aria-label` when the icon is the only content, `flex-shrink:
0`, and one set per project. Never mix two icon families.

Emoji are acceptable only as **content** the user typed or picked (a reaction, a message
body), never as UI chrome.

**Detect** `rg -nP '[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}\x{2B00}-\x{2BFF}]' -g '*.{tsx,jsx,html,css,md}'`

---

### E7. Three-item lists where item 3 is filler

**Looks like** "Fast, secure, and scalable." "Save time, reduce errors, and improve
collaboration." The third item restates the first at a lower specificity.

**Why** Three is the rhythmically satisfying list length in prose, so the list length is
chosen before the content, and item 3 is generated to satisfy the shape (see also A1).

**Fix** Say the two things that are true and specific. Two strong items beat three where one
is padding. Test: delete item 3 — if nothing is lost, it was filler. If the third item is a
restatement of the first, merge them.

| Wrong | Right |
|---|---|
| Fast, secure, and scalable | Median query 40ms; SOC 2 Type II |
| Save time, reduce errors, improve collaboration | Cuts month-end close from 5 days to 1 |

**Detect** No reliable grep. Manual check on every 3-item list and every 3-card grid.

---

### E8. Counts with no units

**Looks like** A stat tile reading `1284` in 36px type with the label "Events".
`98.2` with no `%`. `4.3` with no unit. `2.1M` with no time window.

**Why** The number is the data field; the unit and the window are context the model does not
have and does not ask for.

**Fix** Every number carries **unit**, **scope**, and **time window** where any of them could
be ambiguous:

| Wrong | Right |
|---|---|
| 1284 / Events | 1,284 events · last 24 h |
| 98.2 | 98.2 % uptime · 30 d |
| 4.3 | 4.3 s median response |
| 0 | 0 of 42 checks failing |

Also: thousands separators via `Intl.NumberFormat` (F6), `font-variant-numeric: tabular-nums`
on any column or live-updating value so digits do not jitter, right-align numeric columns,
align the decimal point, and state the delta's baseline ("+12 % vs. last week", not "+12 %").
Full rules in `references/data-display.md`.

**Detect** `rg -n '>\{?\s*[\d,.]+\s*\}?<'` on stat components and check for an adjacent unit.

---

## 7. Group F — Robustness tells

### F1. Designed only for the 3-row, short-string case

**Looks like** A table that looks correct with 3 rows of `Acme Inc` and breaks with 400 rows
of `Vereinigte Papierwarenfabriken Nordwest GmbH & Co. KG`.

**Why** The sample data is written by the same pass that writes the layout, so it is always
the data that fits.

**Fix** Build against a fixture set and check each: **0, 1, 3, 47, 10 000 rows**; strings at
**1, 40, and 240 characters**; a value of `0`, a negative, a 9-digit number, `null`; a 2-line
label; one RTL string. Then confirm: pagination or virtualization above ~100 rows, a result
count ("1–50 of 1,284"), a sticky header, and a defined `min-width` per column so nothing
collapses to zero. Fixtures live in `assets/fixtures/`.

---

### F2. No overflow handling

**Looks like** A flex row where a long filename pushes the delete button off-screen; a card
with a horizontal scrollbar; a nav item that wraps into three lines.

**Why** Overflow only exists when rendered, and the string used while writing always fits.

**Fix** Three mechanisms, chosen deliberately:

| Intent | CSS |
|---|---|
| Single line, truncate | `min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;` |
| Two lines, then truncate | `display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;` |
| Break anywhere (URLs, hashes, user input) | `overflow-wrap: anywhere;` |

- **`min-width: 0` on the flex child is required** — flex items default to `min-width: auto`,
  so `text-overflow` never triggers and the item pushes its siblings out instead. This one
  line fixes most generated-layout overflow.
- Buttons and icons next to flexible text get `flex-shrink: 0`.
- A truncated value must expose the full text on hover **and** focus, and stay selectable
  (D2, D7).
- `scrollbar-gutter: stable` on scroll containers so content does not shift when the
  scrollbar appears.

```html
<!-- WRONG: long name pushes the button out of the row -->
<div class="flex items-center gap-2">
  <span class="truncate">{name}</span><button>Delete</button>
</div>

<!-- RIGHT -->
<div class="flex items-center gap-2">
  <span class="min-w-0 truncate" title={name}>{name}</span>
  <button class="shrink-0">Delete</button>
</div>
```

**Detect** `rg -n 'truncate|text-ellipsis' -g '*.{tsx,jsx,html}'` and confirm `min-w-0` /
`min-width: 0` on the same element or its flex parent.

---

### F3. Fixed pixel heights that break at 200 % zoom

**Looks like** `h-16` on a header with text inside, `height: 40px` on a button, `h-[600px]`
on a modal body, `max-h-96` on a list with no scroll.

**Why** A fixed height is a deterministic layout and always renders as drawn at 100 % zoom,
which is the only condition ever observed.

**Fix**
- `min-height` instead of `height` on anything containing text.
- Vertical sizing from padding + line-height, not from a fixed number: a 40px default button
  is `padding: 8px 12px` with `line-height: 20px` and a `1px` border.
- Overflow containers get `max-height` **and** `overflow-y: auto` — a `max-height` with no
  scroll clips content.
- Verify at browser zoom 200 % and at OS text scaling 200 % (SC 1.4.4: no loss of content or
  function up to 200 %). Also check SC 1.4.12 text spacing: line-height 1.5×, paragraph
  spacing 2×, letter-spacing 0.12em, word-spacing 0.16em applied on top of your CSS must not
  clip anything.
- Never `overflow: hidden` as a layout fix; it deletes content silently.

**Detect** `rg -n 'h-\[?\d+(px)?\]?|height:\s*\d+px' -g '*.{tsx,jsx,css}'` — each hit needs
to be a genuinely fixed-aspect element (an icon, an avatar), not a text container.

---

### F4. Images with no `width`/`height`

**Looks like** `<img src={url} alt="" className="w-full rounded-lg" />` — the page reflows
when it loads, and everything below jumps.

**Why** Intrinsic dimensions are properties of the asset, which the writer does not have, so
the attributes are omitted rather than researched.

**Fix**
- Always set the intrinsic `width` and `height` attributes (the browser derives the aspect
  ratio and reserves the box), then override presentation with CSS
  (`width: 100%; height: auto`).
- Unknown intrinsic size: `aspect-ratio` on the wrapper plus `object-fit: cover`.
- `loading="lazy"` and `decoding="async"` for below-the-fold images; **never** `lazy` on the
  largest above-the-fold image.
- `alt=""` **only** for genuinely decorative images. Informative images get alt text that
  says what the image conveys, not "image of…" (SC 1.1.1).

```html
<!-- WRONG: cumulative layout shift on load -->
<img src="/hero.jpg" class="w-full rounded-lg" alt="" />

<!-- RIGHT: box reserved before the bytes arrive -->
<img src="/hero.jpg" width="1600" height="900"
     class="w-full h-auto rounded-lg" alt="Warehouse floor with three picking stations" />
```

**Detect** `rg -n '<img' -g '*.{tsx,jsx,html}' | rg -v 'width=' `

---

### F5. No 320px case

**Looks like** A fixed `min-w-[480px]` table, a `grid-cols-3` that never collapses, a modal at
`w-[600px]`, a toolbar of 6 buttons in one row. Result: a horizontal scrollbar on a small
phone or a 400 %-zoomed desktop.

**Why** The default mental viewport is a laptop. `sm:`/`md:` prefixes get added as decoration
rather than from testing the narrow case.

**Fix**
- **Write the 320px layout first, then add `sm:`(640) `md:`(768) `lg:`(1024) `xl:`(1280)
  `2xl:`(1536).** Mobile-first is not a preference; unprefixed classes are the base, so
  narrow is what you get by default.
- SC 1.4.10 Reflow: no two-dimensional scrolling at 320 CSS px width (equivalent to a 1280px
  viewport at 400 % zoom). Data tables are the documented exception — they may scroll
  horizontally, but in their own container with a `sticky` first column, not the whole page.
- Modals: `width: min(100vw - 32px, 480px)`. Full-screen sheet below `sm`.
- Toolbars collapse into an overflow menu; the primary action stays visible.
- Respect safe-area insets on notched devices: `padding-bottom: max(16px,
  env(safe-area-inset-bottom))`.
- Check the top end too: at 2560px, nothing stretches a text column past 75 characters.

**Detect** `rg -n 'w-\[\d{3,}px\]|min-w-\[\d{3,}px\]|width:\s*\d{3,}px'`

---

### F6. Date and number formatting hard-coded to en-US

**Looks like** `${date.getMonth()+1}/${date.getDate()}/${date.getFullYear()}`,
`"$" + amount.toFixed(2)`, `n.toLocaleString()` with no locale, `"2 days ago"` computed by
hand.

**Why** Manual formatting is deterministic and needs no locale decision. `Intl` requires
knowing which locale to pass, which the prompt does not state.

**Fix** Use the platform formatters and pass an explicit locale (a resolved user preference,
or `undefined` to mean "the browser's"):

```js
new Intl.DateTimeFormat(locale, { dateStyle: 'medium' }).format(d);       // 14 Aug 2026
new Intl.NumberFormat(locale, { style: 'currency', currency }).format(n); // currency is data
new Intl.NumberFormat(locale, { maximumFractionDigits: 1, notation: 'compact' }).format(n);
new Intl.RelativeTimeFormat(locale, { numeric: 'auto' }).format(-2, 'day'); // 2 days ago
```

Rules:
- Currency code is **data**, never a hard-coded `$`. `1,000.50` vs `1.000,50` vs `1 000,50`
  are all correct somewhere.
- Ambiguous dates are a defect: `03/04/2026` is two different days. Use `dateStyle: 'medium'`
  in UI, ISO-8601 (`2026-08-14`) in logs, exports, filenames, and anything machine-read.
- Show a timezone whenever a timestamp crosses one, and put the absolute value in a `title`
  next to any relative one ("2 days ago", title `2026-08-12 14:03 CEST`).
- `<time datetime="2026-08-14">` for machine-readable dates.
- Do not concatenate translated fragments; a sentence's word order is not portable.

**Detect** `rg -n 'getMonth\(\)|toFixed\(2\)|toLocaleString\(\)\s*[;)]|"\$"\s*\+'`

---

## 8. The 10-second detector

Eight checks, in order of how much generated UI they catch. Run them on your own output
before claiming Gate 3 or Gate 4. Any hit means read the linked tell.

| # | Check | Command / look-for | Tell |
|---|---|---|---|
| 1 | Is there a `:focus-visible` style anywhere? | `rg -c 'focus-visible'` → 0 is a fail | C3, D3 |
| 2 | Any `<div onClick>` / positive `tabindex`? | `rg -n '<(div\|span\|li\|tr)[^>]*onClick\|tabindex="[1-9]'` | D1, D9 |
| 3 | Any hard-coded gray/color class or hex outside the token file? | `rg -n 'text-gray-\|#[0-9a-fA-F]{6}'` | B1, B6 |
| 4 | Does every data view have all four of loading / empty / error / data? | count branches per view | C5, C7, C8, C9 |
| 5 | Is the empty state different when a filter is active? | `rg -c 'length === 0'` → 1 per view is a fail | C8 |
| 6 | Is there a `grid-cols-3` whose array is not length 3, or a gradient? | `rg -n 'grid-cols-3\|bg-gradient'` | A1, A2 |
| 7 | Does every flexible text child have `min-w-0`, and every `<img>` a `width`? | `rg -n 'truncate'`, `rg -n '<img' \| rg -v width=` | F2, F4 |
| 8 | Does it work at 320px, and is `user-select: none` scoped to chrome? | `rg -n 'w-\[\d{3,}px\]\|select-none'` | F5, D2 |

Then the two mechanical gates, which are not optional:

```bash
python scripts/tokens.py contrast --tokens assets/tokens/app.json
python scripts/audit_ui.py <file-or-dir>
```

---

## 9. Tell → audit rule family

Proposed rule IDs for `scripts/audit_ui.py`, so the script author and this file agree on one
name per failure. Severity: **B** blocking (Gate 4 exits 1), **W** warning.

| Tell | Rule ID | Sev | What the rule fires on |
|---|---|---|---|
| A1 | `SEM-031` | W | `grid-cols-3` where the mapped collection length is not 3 |
| A2 | `CONTENT-041` | W | `bg-gradient-*` / `linear-gradient` with two different hues |
| A3 | `ROBUST-021` | W | `max-w-7xl` / `max-w-screen-*` in a dashboard or data-tool file |
| A4 | `ROBUST-022` | B | `grid-template-columns` using bare `1fr` with text children (no `minmax(0,…)`) |
| A5 | `SEM-032` | W | `grid-cols-12` with fewer than 3 distinct `col-span-*` values |
| A6 | `CONTENT-042` | W | `p[xy]-(8..24)` or `space-y-(8..24)` inside a table/row component |
| A7 | `SEM-033` | W | container with >6 element children, no border/bg/heading among them |
| A8 | `SEM-034` | W | `rounded-full` box ≥40px whose only child is an icon |
| B1 | `A11Y-011` | B | contrast < 4.5:1 for body / < 3:1 for large text, per token pair |
| B1 | `SEM-011` | B | `text-(gray\|slate\|zinc\|neutral)-*` or raw hex in a component |
| B2 | `CONTENT-041` | W | see A2 |
| B3 | `SEM-012` | W | >2 distinct shadow values, or the same shadow on card and modal |
| B4 | `SEM-013` | W | `font-size` / `text-[Npx]` off the 12–48 scale, or two sizes within 2px |
| B5 | `CONTENT-043` | W | `font-bold` / `font-weight:700` wrapping >6 words |
| B6 | `SEM-014` | W | `#000`, `#fff`, `text-black`, `bg-black` outside a token file |
| B7 | `SEM-015` | B | `accent` token on a destructive control, or `danger` on a non-destructive one |
| B8 | `A11Y-012` | B | `filter: invert`, or a dark theme failing the contrast pass |
| C1 | `STATE-001` | B | interactive element with no `:hover` / `hover:` rule |
| C2 | `STATE-002` | B | `hover:opacity-*` or `:hover { opacity }` as the only hover change |
| C3 | `A11Y-001` | B | no `:focus-visible` style for a focusable element |
| C4 | `STATE-003` | B | `opacity-*` as the only disabled treatment; `disabled` with a live `onClick` |
| C5 | `STATE-004` | B | data-backed view with no loading branch |
| C6 | `STATE-005` | W | `loading ? <Spinner>` for a region; skeleton missing `aria-busy` |
| C7 | `STATE-006` | B | collection render with no `length === 0` branch |
| C8 | `STATE-007` | B | only one empty branch where filters/search exist |
| C9 | `CONTENT-001` | B | "something went wrong", "an error occurred", "invalid input", "oops" |
| D1 | `SEM-001` | B | `onClick` on `div`/`span`/`li`/`tr`/`td` without role + tabindex + keydown |
| D2 | `SEL-001` | B | `user-select: none` / `select-none` on a non-chrome selector |
| D2 | `SEL-002` | W | id / code / hash / key rendered with no copy affordance |
| D3 | `A11Y-002` | B | `outline: none` / `outline-none` with no visible replacement |
| D4 | `A11Y-003` | B | dialog without `aria-modal`, Escape handler, or focus return |
| D5 | `A11Y-004` | B | `aria-expanded` trigger with no `onKeyDown` / arrow-key handling |
| D6 | `A11Y-005` | B | `<tr onClick>` with no link, button, or keyboard path in the row |
| D7 | `A11Y-006` | W | `title=` or tooltip carrying information not present elsewhere |
| D8 | `STATE-008` | B | `:hover`-gated visibility with no `hover: hover` guard or `:focus-within` |
| D9 | `SEM-002` | B | positive `tabindex` |
| E1 | `CONTENT-011` | B | lorem ipsum, `John Doe`, `example.com`, `Item 1` |
| E2 | `SEM-021` | B | `<input>` with no associated `<label>` / `aria-label` |
| E3 | `CONTENT-012` | W | link text "click here", "learn more", "read more", "here" |
| E4 | `CONTENT-013` | W | button label in {Submit, OK, Yes, No, Continue, Confirm, Done} |
| E5 | `CONTENT-014` | W | `!` in UI copy; denied adjective list; Title Case labels |
| E6 | `CONTENT-015` | W | emoji code point used as an icon in chrome |
| E7 | — | — | not mechanically detectable; manual review (`references/critique.md`) |
| E8 | `CONTENT-016` | W | numeric-only stat with no adjacent unit or time window |
| F1 | `ROBUST-001` | W | no fixture coverage for 0 / 1 / many rows |
| F2 | `ROBUST-002` | B | `truncate` / `text-ellipsis` without `min-width: 0` on the flex child |
| F3 | `ROBUST-003` | W | fixed `height` on a text-containing element; `max-height` with no scroll |
| F4 | `ROBUST-004` | B | `<img>` with no `width`/`height` or `aspect-ratio`; missing `alt` |
| F5 | `ROBUST-005` | B | fixed width ≥320px on a non-scroll container |
| F6 | `ROBUST-006` | W | manual date/number formatting; `toLocaleString()` with no locale |
| — | `MOTION-001` | B | `transition`/`animation` duration > 300ms |
| — | `MOTION-002` | B | animation with no `prefers-reduced-motion` guard |
| — | `MOTION-003` | W | `animation-iteration-count: infinite` on non-loading content |
| — | `A11Y-021` | B | `aria-*` on an element whose role does not support it |
| — | `A11Y-022` | B | heading level skipped (`h1` → `h3`) |
