# Style systems — the nine, and how to execute exactly one

This file owns the choice of visual system: what each of the nine is, its exact type stack, its generated hex values in
light and dark, its density, its separation strategy, and the two specific ways a model wrecks it. It loads in Mode B
(style) before `references/tokens.md`, and again in Mode F when a critique judges whether one system was executed
consistently.

Every value here is what `scripts/tokens.py new --style <name>` emits, and it already sits in
`assets/tokens/<system>.json`. Read this file to **choose**; read `references/tokens.md` to **build**. Never retype a
hex from here into a component — §1 of that file forbids literals.

---

## 1. The rule: one system, fully. Never two.

**Pick one system. Execute every one of its decisions. Do not import a decision from another system because it looked
nice.**

A style system is ~12 interlocking decisions — type, radius, shadow, density, separation strategy, motion amplitude —
and they interlock because each compensates for the others. `technical-dense` has no shadows *because* it separates
with borders, and affords hairline borders *because* its rows are 32px. Move one and the compensation breaks.

**Why blending is the most reliable way to look unprofessional.** A blend gives two answers to one question on a single
screen, and a user reads that as a bug without being able to name it.

| Blend | The visible symptom |
|---|---|
| `soft-product` shadows + `technical-dense` 32px rows | a 12px-blur shadow on a 32px row overlaps the row below; the table looks out of focus |
| `brutalist-clarity` 2px borders + `soft-product` 12px radii | a 2px stroke at radius 12 renders a visibly thicker corner than edge on every card |
| `warm-editorial` 48px rows + `swiss-utility` 14px type | 14px text floating in a 48px row reads as a rendering error, not as generosity |

**When a request implies a blend, name the conflict and pick the closer one.** Do not average. Do not invent a tenth
system.

```text
WRONG   "dense like Linear, but warm and friendly with big rounded cards"
        → builds 36px rows, radius 10, one soft shadow, serif headings.
        Diagnosis: invented a tenth system. 36px is off the density set {32,40,48},
        radius 10 is off {4,8,12}, and no decision in the result is checkable.

RIGHT   "Those pull opposite ways. 'Dense like Linear' means 32px rows and 13px type
        (technical-dense); 'warm, friendly, rounded' means 48px rows and 12px radii
        (playful-consumer). Density is the one you can't fake — a power user notices
        wasted rows in a minute; nobody notices a 4px radius. I'll build
        technical-dense and warm it from inside: warmer neutral hue, sentence-case
        labels, copy that sounds human. Say so if you want the other one instead."
```

Legal warmth-inside-a-system moves: neutral hue, accent hue, copy voice, illustration style, one radius step up on the
outermost container. Illegal: density, separation strategy, shadow family, type scale.

---

## 2. The nine at a glance

| System | Character (6 words) | Best for | Never for | Density | Signature detail |
|---|---|---|---|---|---|
| `swiss-utility` | grid-true, borders not shadows, restrained | dashboard, internal-admin, data-tool | mobile-consumer, kiosk | default 40/14 | 1px border grid, zero decoration |
| `warm-editorial` | serif headings, long measure, reading-first | docs, marketing | data-tool, internal-admin | comfortable 48/16 | 65ch measure, space as divider |
| `technical-dense` | maximum information per pixel, tabular | data-tool, internal-admin, dashboard | marketing, kiosk | compact 32/13 | tabular numerals, no shadows |
| `soft-product` | rounded, elevated, consumer-SaaS calm | dashboard, marketing, mobile-consumer | data-tool, kiosk | default 40/14 | 12px radii + one layered shadow |
| `brutalist-clarity` | heavy rules, no decoration, unmissable hierarchy | internal-admin, kiosk, docs | marketing, mobile-consumer | default 40/14 | 2px borders, no webfont, achromatic |
| `native-platform` | defers to the OS, invisible chrome | editor, mobile-consumer, internal-admin | marketing | default 40/14 | `system-ui` stack, native controls |
| `dark-console` | dark-first, monospace data, terminal lineage | data-tool, editor, dashboard | marketing, kiosk, mobile-consumer | compact 32/13 | mono data, elevation by lightness |
| `high-contrast-a11y` | AAA contrast, large targets, no ambiguity | kiosk, internal-admin, docs | marketing | comfortable 48/16 | 7:1 body, 48px targets, 3px ring |
| `playful-consumer` | saturated, rounded, motion-forward, friendly | mobile-consumer, marketing | data-tool, internal-admin | comfortable 48/16 | full-radius pills, scale-in motion |

Which archetype gets which system by default is in `references/purpose.md`; when that default and a stated preference
disagree, name the tradeoff and let the user choose.

**Reading §3–§11.** The number after a hex is that colour's ratio against the `surface` on its own row. `accent-hover`
is one ramp step further from that surface than `accent`; `accent-text` — the label on an accent fill — is `#ffffff` in
light and `#111318` in dark for all nine, the most-missed dark-mode bug. The 4px base unit never moves; row/font/gap do.

---

## 3. `swiss-utility`

The default and the safest. Grid discipline, one accent, a 1px border wherever another system would reach for a shadow.
Nothing on screen that is not information.

**When it is the WRONG choice.** (a) A consumer mobile app for first-time users: 40px rows and hairline borders give no
thumb affordance and no warmth; it reads as a leaked admin panel. (b) A kiosk read from 2 metres: 14px body and a 4.19:1
border vanish at distance — use `high-contrast-a11y`.

**Type.** One family, two weights; a second family is the first blend. `h2` 24/1.3, `h4` 18/1.4, `body` 14/1.5,
`caption` 12/1.5; weights 400 and 600 only, never 700, never letter-spaced headings.
```css
--font-sans: 'Inter', 'Helvetica Neue', Helvetica, Arial, system-ui, sans-serif;
```

**Colour** (`assets/tokens/swiss-utility-light.json`, accent `#1f6feb`, neutral hue 220 sat 0.10):

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#24272c` 14.98 | `#5c6371` 6.04 | `#747c8d` 4.19 | `#1560c6` 5.97 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#959ca8` 6.85 | `#747c8d` 4.52 | `#a3c0f4` 10.28 |

| | |
|---|---|
| **Space** | row 40 / font 14 / gap 12; container `max-width: 1280px`, prose `65ch`, card padding `4` (16px) |
| **Radius + shadow** | `sm` (4px) everywhere, `full` for status dots only. Family `minimal`: `sm` `0 1px 2px rgba(16,22,26,.08)` scrolled sticky header, `md` `0 2px 4px ….10` dropdown, `lg` `0 4px 8px ….12` modal. Never two levels at once |
| **Separation** | **BORDER** — every boundary is `1px solid var(--color-border)`. Reaching for a shadow to separate two things means the border is missing or the spacing is wrong |
| **Motion** | `fast` 120ms colour and opacity; `instant` 0ms for checkbox, radio, tab commit; `base` 180ms dropdown. No hover transform, no card lift |

**Signature details.** (1) A table showing three weights of one idea — header strip `surface-sunken`, outer rule
`border-strong`, row rules `border`, no shadows. (2) Numbers right-aligned with tabular numerals, so a refreshing column
never jitters. (3) One accent on screen — primary button, active nav item, or link, whichever is the real next step.

**Two ways models get this wrong.**
```tsx
// WRONG
<div className="rounded-xl shadow-lg p-6 bg-white hover:shadow-xl hover:-translate-y-0.5">
// RIGHT
<div className="rounded-sm border border-border p-4 bg-surface hover:border-border-strong">
```
*(1) Diagnosis: WRONG is `soft-product` wearing swiss labels — 12px radius, layered shadow, hover lift, 24px padding at
40px density. RIGHT separates with a border and escalates by strengthening it, which is this system's own move.*

**(2) Mistaking restraint for emptiness.** Models delete the borders too and ship white blocks
floating on white with 96px gaps. Restraint is *one* separation mechanism everywhere, not zero.

---

## 4. `warm-editorial`

Built for reading a screenful of prose without fatigue: serif headings, a hard measure cap, a warm neutral, space
instead of lines. A typographic system, not a decorative one.

**When it is the WRONG choice.** (a) Any table over four columns: a 65ch measure and 48px rows force horizontal scroll
at six columns, and serif headings in a `<th>` read as decoration. (b) An operational dashboard opened 40 times a day:
comfortable density costs ~40% of the vertical rows versus compact, every visit.

**Type.** Two families — the one system where two are correct. `h1` 32/1.2 serif 600, `h3` 20/1.4 serif 600, `body-lg`
16/1.5 sans 400, `caption` 12/1.5. Body copy is never serif; screen serifs at 16px lose too much x-height.
```css
--font-serif: 'Source Serif 4', 'Iowan Old Style', 'Palatino Linotype', Georgia,
              'Times New Roman', serif;   /* h1-h4 only */
--font-sans:  'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial,
              sans-serif;                 /* body, UI, captions */
```

**Colour** (accent `#9a3412`, neutral hue 35 sat 0.09 — the warmth lives in the *neutral*):

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#292622` 15.06 | `#696258` 6.02 | `#837a6e` 4.22 | `#b23917` 6.02 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#a29a90` 6.81 | `#837a6e` 4.48 | `#f0b197` 10.31 |

| | |
|---|---|
| **Space** | row 48 / font 16 / gap 16; prose column `max-width: 65ch` (≈550px at 16px) — the load-bearing number; page shell 1120px; paragraph gap `4` (16px), section gap `12` (48px) |
| **Radius + shadow** | `md` (8px) on cards, images, pull-quotes; `sm` on inline controls. Family `soft`: `sm` `0 1px 3px rgba(16,22,26,.10)`, `md` `0 3px 8px ….12` — floating menu only, never a content block |
| **Separation** | **SPACE** — sections separated by 48px of nothing. A horizontal rule is a last resort, twice per page maximum. If space is not separating things, the 2:1 grouping rule (`references/tokens.md` §7) is broken |
| **Motion** | almost none: `base` 180ms opacity fade for a menu, `fast` 120ms links and focus. No scroll-triggered reveals ever — they break find-in-page and re-flow text under the eye |

**Signature details.** (1) The measure never exceeds 65ch even on a 2560px monitor; the page grows margins, not lines.
(2) `text-wrap: balance` on headings, so a two-line title never leaves one orphan word. (3) Links are `accent` plus a
1px underline offset from the baseline (`text-underline-offset: 3px`) — underlined, because colour alone fails 1.4.1
in body copy.

**Two ways models get this wrong.**
```css
/* WRONG */
.article { max-width: 1200px; font-family: Georgia, serif; font-size: 18px; }
/* RIGHT */
.article { max-width: 65ch; font-family: var(--font-sans); font-size: 1rem; }
.article h2 { font-family: var(--font-serif); }
```
*(1) Diagnosis: WRONG sets a 1200px measure (~150 characters, twice the readable maximum) and puts the serif on the body
instead of the headings — the two decisions that define this system, both inverted. `18px` also defeats OS text
scaling.*

**(2) Confusing "warm" with beige.** Models set `surface: #fdf6e3`. The surface stays `#ffffff`;
warmth lives in the neutral ramp hue (35°), which is why `text-muted` is `#696258` and not a
   blue-grey. A cream page spends 1.07:1 of contrast for nothing.

---

## 5. `technical-dense`

Maximum information per pixel for someone who lives in the tool eight hours a day. Every pixel of padding is a row
they cannot see, so padding is argued for, never assumed.

**When it is the WRONG choice.** (a) A marketing or signup page: 13px type and 32px rows read as "internal tool", and no
first-time visitor has reason to endure a scan-optimised layout. (b) A touch-primary product: a 32px row cannot hold a
44×44 hit target without overlapping its neighbour, so every row action becomes a mis-tap — use `soft-product`.

**Type.** A sans with a real mono sibling, so tabular data and prose share metrics. `h4` 18/1.4, `body` 14/1.5 (page
chrome), `body-sm` 13/1.5 (all table content), `caption` 12/1.5; weights 400/600. Three sizes on screen, no more.
```css
--font-sans: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica,
             Arial, sans-serif;
--font-mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas,
             'Liberation Mono', monospace;
```

**Colour** (accent `#0969da`, neutral hue 215 sat 0.06 — near-neutral so data colour reads). `accent` equals `info`
here, deliberately: the colour budget goes to data, not chrome.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#25272a` 14.98 | `#5f646b` 5.96 | `#767c85` 4.21 | `#0b62bd` 6.01 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#979ca3` 6.85 | `#767c85` 4.50 | `#9bc2f8` 10.33 |

| | |
|---|---|
| **Space** | row 32 / font 13 / gap 8; cell padding `2` (8px) horizontal. Full viewport width minus a 32px gutter and **no `max-width`** — a wide monitor should show more columns, not more margin |
| **Radius + shadow** | `sm` (4px) only. **No shadows** — all four levels emit `"none"`; a dropdown is `surface-raised` plus a 1px `border`, and that is the entire elevation model |
| **Separation** | **BORDER** — 1px `border` between every row and column that needs distinguishing. Zebra striping is an *alternative*, never an addition: rules or stripes, pick one |
| **Motion** | `instant` 0ms for selection, sort, filter, checkbox; `fast` 120ms hover tint and focus ring; nothing else. A table that animates row reordering on sort costs the user the scan they were mid-way through |

**Signature details.** (1) `font-variant-numeric: tabular-nums` on every numeric cell, right-aligned, fixed decimal
count per column, so magnitudes compare by eye. (2) Sticky header *and* sticky first column, both `surface-sunken`
with a `border-strong` edge, so a 40-column table stays orientable. (3) IDs, hashes and error codes in `--font-mono`
at `0.92em`, selectable, with a copy button — never truncated without a hover/focus reveal of the full value.

**Two ways models get this wrong.**
```tsx
// WRONG
<td className="px-6 py-4 text-sm text-gray-500">{row.amount}</td>
// RIGHT
<td className="px-2 h-8 text-body-sm text-text text-right tabular-nums">{row.amount}</td>
```
*(1) Diagnosis: WRONG is the generated-table default. 24px horizontal + 16px vertical padding makes a 52px row, so the
screen holds half the data it should; `text-gray-500` is off-token and muted, so the content reads as secondary; the
number is left-aligned and proportional, so columns cannot compare.*

**(2) "Dense" as licence to break the floors.** Models reach for 11px type and 24px rows. 12px is the
absolute type floor (`audit_ui.py TOKEN004`) and 32px is the row floor. Density comes from cutting
   padding and chrome, never from shrinking text below legibility.

---

## 6. `soft-product`

The mainstream modern-SaaS look done with discipline: 12px radii, one layered shadow ladder, generous but not
editorial spacing. Reads as calm and current, and it is easy to overdo.

**When it is the WRONG choice.** (a) A data tool with tables over ~20 rows: 12px radii on cells look wrong, layered
shadows on 40px rows bleed into each other, and cards-around-rows waste ~30% of the viewport. (b) Anything read at
distance or in bright light (kiosk, warehouse, vehicle): 1.07:1 surface steps and soft shadows disappear outdoors.

**Type.** `h1` 32/1.2, `h3` 20/1.4, `body` 14/1.5, `caption` 12/1.5; weights 400/600. Headings at 24px and above take
`letter-spacing: -0.01em`; body takes none.
```css
--font-sans: 'Plus Jakarta Sans', 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto,
             Helvetica, Arial, sans-serif;
```

**Colour** (accent `#6366f1`, neutral hue 240 sat 0.08 — cool neutral under the indigo). The `accent-text` flip
matters more here than anywhere: `#ffffff` on `#bab9f7` is 1.6:1.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#25252b` 15.24 | `#626273` 5.98 | `#7a7a8d` 4.20 | `#434ceb` 6.05 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#9a9aa9` 6.82 | `#7a7a8d` 4.50 | `#bab9f7` 10.25 |

| | |
|---|---|
| **Space** | row 40 / font 14 / gap 12; card padding `6` (24px) at ≥768px and `4` (16px) below; container `max-width: 1280px`, content column `65ch` |
| **Radius + shadow** | `lg` (12px) cards, modals, images; `sm` (4px) inputs, buttons, chips — an input at 12px radius reads as a pill and loses its "type here" affordance. Family `layered`: `sm` `0 1px 2px rgba(16,22,26,.10)`, `md` `0 4px 12px ….14`, `lg` `0 12px 28px ….18` |
| **Separation** | **SHADOW** — a card is `surface-raised` plus `sm`, and does not *also* get a border. In dark mode all four levels become `none`; separation falls back to the lightness step plus a 1px border (`references/tokens.md` §8) |
| **Motion** | `base` 180ms `--ease-enter` for a menu or popover entering as `opacity 0→1` plus `translateY(4px→0)`; `slow` 240ms modal, `scale(0.98→1)` plus opacity; `fast` 120ms hover colour. Never a hover lift on a list row — only on a genuinely clickable card |

**Signature details.** (1) Radius nesting is computed, not copied: a 12px card with 4px of inner padding gives its
child 8px, so the inner corner does not bulge. (2) Exactly one shadow level per stacking context — a card (`sm`) may
host a dropdown (`md`); a card inside a card is the bug this rule prevents. (3) Empty states are one neutral shape,
one sentence and one primary button — not a stock illustration and three links.

**Two ways models get this wrong.**
```tsx
// WRONG
<div className="rounded-2xl shadow-xl bg-gradient-to-br from-indigo-50 to-white p-8
                border border-gray-100 backdrop-blur-sm">
// RIGHT
<div className="rounded-lg shadow-sm bg-surface-raised p-6">
```
*(1) Diagnosis: WRONG stacks four separation mechanisms (radius 16 off the set, `xl` shadow, gradient, border) plus a
`backdrop-blur` with nothing behind it. Each alone is defensible; together they are the generated-SaaS-card tell.
RIGHT uses one surface step and one shadow.*

**(2) Radius inflation.** `rounded-2xl` and `rounded-3xl` are not in the set — the four values are 4,
8, 12, 9999. 16px and 24px radii turn this into `playful-consumer` without any of playful's
   density or motion decisions, which is a blend.

---

## 7. `brutalist-clarity`

Heavy rules, no decoration, hierarchy you cannot misread. Achromatic by default — the accent resolves to a grey, so
`danger` /`warn`/`ok` are the only colour on screen and are unmissable.

**When it is the WRONG choice.** (a) Any consumer acquisition surface: a 2px-bordered grey page reads as unfinished or
legacy, and the trust cues that convert (photography, soft shapes) fight the system. (b) A dense multi-column table:
2px borders at 32px rows make ~14% of the table area border, and the rules out-weigh the data — use `technical-dense`.

**Type.** No webfont at all — a signature, not a shortcut: zero font loading, no FOUT, identical rendering everywhere.
`h1` 32/1.2 600, `h3` 20/1.4 600, `body` 14/1.5 400, `caption` 12/1.5; weights 400/600. `text-transform: uppercase`
with `letter-spacing: 0.04em` is permitted on `h4` and below — the one place uppercase labels are correct.
```css
--font-sans: 'Helvetica Neue', Helvetica, Arial, 'Liberation Sans', sans-serif;
```

**Colour** (accent source `#000000` → resolves to grey; neutral hue 0 sat 0.00, achromatic). Because `accent` is grey,
a primary button is distinguished by its **fill**, not its hue, so `accent-text` and the 2px border carry the whole
affordance.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#282828` 14.74 | `#646464` 5.92 | `#7c7c7c` 4.17 | `#646464` 5.92 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#9b9b9b` 6.81 | `#7c7c7c` 4.53 | `#bfbfbf` 10.29 |

| | |
|---|---|
| **Space** | row 40 / font 14 / gap 12; container `max-width: 1280px`; padding `4` (16px), square and equal on all four sides |
| **Radius + shadow** | `sm` (4px), and 0px is acceptable on full-bleed sections. **No shadows** — all four levels are `"none"`. Nothing floats; things are framed |
| **Separation** | **BORDER, 2px** — `2px solid var(--color-border-strong)` on every container, `1px solid var(--color-border)` on internal rules only. Two border weights are the entire hierarchy system |
| **Motion** | effectively none: `instant` 0ms for every state change, `fast` 120ms for the focus ring alone. No fades, no slides. A menu appears; it does not animate in |

**Signature details.** (1) Two border weights (2px outer, 1px inner) doing the job other systems split across shadow,
radius and fill. (2) Buttons are rectangles with a 2px border and a pressed state that shifts the label 1px down and
darkens the fill — the only movement in the system. (3) Status is a word plus an icon in `danger` /`warn`/`ok`, and it
is the only saturated colour on the page, so it cannot be missed.

**Two ways models get this wrong.**
```css
/* WRONG */
.card { border: 3px solid #000; box-shadow: 8px 8px 0 #000; background: #ffe600; }
/* RIGHT */
.card { border: 2px solid var(--color-border-strong); background: var(--color-surface-raised); }
```
*(1) Diagnosis: WRONG is the "neo-brutalist" web trend — hard offset shadows, 3px strokes, saturated yellow — which is a
decorative style. This system is the opposite: clarity through subtraction. The offset shadow is pure decoration,
`#ffe600` signals nothing, and 3px is off the two-weight set.*

**(2) Reaching for pure `#000000`.** `text` is `#282828` (14.74:1) and `border` is `#7c7c7c`. Black
on white at 21:1 produces visible halation on LCD and leaves no step above `text` for emphasis.

---

## 8. `native-platform`

Defers to the operating system: system font stack, platform control shapes, platform motion timings. The goal is
chrome the user does not notice, because it matches everything else on their machine.

**When it is the WRONG choice.** (a) A brand-led marketing site: the system deliberately has no identity, so the page
looks like a settings dialog and carries none of the brand. (b) A product whose screenshots must match across platforms:
`system-ui` is SF Pro on macOS, Segoe UI Variable on Windows, Roboto on Android — use `swiss-utility`.

**Type.** The stack *is* the decision; adding a webfont defeats the system. `h2` 24/1.3, `h4` 18/1.4, `body` 14/1.5,
`caption` 12/1.5; weights 400/600. Because metrics differ per platform, never set a fixed height that depends on a
glyph — use padding plus `min-height: var(--row-height)`.
```css
--font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI Variable Text', 'Segoe UI',
             system-ui, Roboto, 'Helvetica Neue', Arial, sans-serif;
```

**Colour** (accent `#0b6bcb`, neutral hue 210 sat 0.04 — a near-grey close to both OS greys). This is the one system
that should also honour the OS accent colour where the platform exposes it, falling back to these values.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#262829` 14.81 | `#606468` 5.97 | `#787d81` 4.16 | `#0c65b3` 5.95 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#989ca0` 6.85 | `#787d81` 4.55 | `#96c2f6` 10.22 |

| | |
|---|---|
| **Space** | row 40 / font 14 / gap 12. The container is the window; sidebars are resizable, 240px default and 180px minimum. Honour safe-area insets (`env(safe-area-inset-*)`) and `prefers-color-scheme` without being asked |
| **Radius + shadow** | `md` (8px) cards, popovers, menus, sheets; `sm` (4px) inputs and buttons. Family `soft`: `md` `0 3px 8px rgba(16,22,26,.12)` popover, `lg` `0 8px 20px ….14` sheet |
| **Separation** | **SHADOW** — popovers and menus float with `md`; in-page regions separate with a 1px `border`. In dark mode shadows go to `none` and the lightness step takes over |
| **Motion** | match the platform: `fast` 120ms hover, `base` 180ms popover and disclosure, `slow` 240ms sheet or drawer slide with `--ease-enter`. Respect `prefers-reduced-motion` strictly — a user who set it OS-wide expects every app to obey |

**Signature details.** (1) Native form controls kept native: a real `<select>`, a real `<input type="date">`, and
`accent-color: var(--color-accent)` on checkboxes and radios. (2) `color-scheme: light dark` on `:root`, so
scrollbars, the caret and default controls follow the theme with no custom CSS. (3) Keyboard conventions follow the
host OS, and the modifier renders as `⌘K` on macOS and `Ctrl+K` elsewhere — detected, never hard-coded.

**Two ways models get this wrong.**
```css
/* WRONG */
select { appearance: none; background: url(chevron.svg) no-repeat right 8px center; }
/* RIGHT */
select { accent-color: var(--color-accent); min-height: var(--row-height); }
```
*(1) Diagnosis: WRONG replaces the platform control with a custom one — exactly the decision this system exists to avoid —
and silently loses the native option list, the mobile wheel picker, type-ahead and the screen-reader rotor behaviour
that came free.*

**(2) Calling it "native" and shipping an Apple pastiche everywhere.** Frosted translucency,
`-apple-system` with no Segoe fallback, and iOS-shaped switches on a Windows desktop is not
   `native-platform`; it is one platform's costume worn on all of them.

---

## 9. `dark-console`

Dark-first: the dark token file is the source of truth and the light file is the port. Monospace for all data,
terminal lineage without terminal cosplay — no scanlines, no green phosphor, no CRT curvature.

**When it is the WRONG choice.** (a) A marketing or onboarding page for a non-technical audience: dark-first plus 13px
mono reads as "not for me" to anyone who does not already live in a terminal. (b) Any surface read in bright sun or under
warehouse lighting: dark themes lose contrast once ambient light exceeds screen brightness — use `high-contrast-a11y`.

**Type.** Mono for data, sans for prose; splitting them by role is the system, not a blend. `h4` 18/1.4 sans, `body`
14/1.5 sans (prose and labels), `body-sm` 13/1.5 mono (data, logs, IDs, cells), `caption` 12/1.5. Inline mono inside
sans body takes `0.92em`.
```css
--font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas,
             'Liberation Mono', monospace;
--font-sans: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial,
             sans-serif;
```

**Colour** — dark is primary (`assets/tokens/dark-console-dark.json`, `meta.mode: "dark"`), accent `#2f81f7`; the light
row is the port. `surface-raised` `#161b22`, `surface-sunken` `#010409`. `text` is never `#ffffff`
(`references/tokens.md` §5.4), and `accent-text` is `#111318` in dark because the accent is a *light* fill.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Dark (primary) | `#0d1117` | `#e6edf3` 16.02 | `#939cae` 6.86 | `#707c93` 4.50 | `#9fc0f8` 10.25 |
| Light (port) | `#ffffff` | `#22262d` 15.18 | `#5a6477` 5.96 | `#707c93` 4.21 | `#0b5fca` 5.99 |

| | |
|---|---|
| **Space** | row 32 / font 13 / gap 8; cell padding `2` (8px). Full viewport width minus a 32px gutter, no `max-width` — a wide monitor earns columns |
| **Radius + shadow** | `sm` (4px) only. **No shadows** in either mode: in dark they are imperceptible (a `.14` black shadow over `#0d1117` is a 1.02:1 change), and the light port keeps `none` for consistency |
| **Separation** | **FILL (lightness step)** — `surface` `#0d1117` → `surface-raised` `#161b22` is 1.09:1, backed by a 1px `border` on any floating overlay so its boundary is findable. This is why `references/tokens.md` §5.2 forbids `#000000`: pure black leaves no step below it |
| **Motion** | `instant` 0ms for selection, filter, sort, tab; `fast` 120ms focus ring and hover tint. No transforms at all — a log tail that animates cannot be read |

**Signature details.** (1) Log and diff lines in mono, horizontally scrollable rather than wrapped, fully selectable,
with line numbers in `text-subtle` and `user-select: none` on the gutter *only*. (2) Status is a coloured dot plus a
mono word (`RUNNING`, `FAILED`) — `ok` `#54d77f`, `danger` `#efafb0`, `warn` `#f5d785` on dark, each ≥10:1. (3) A
`⌘K` /`Ctrl+K` command palette as primary navigation, every action showing its shortcut right-aligned in mono.

**Two ways models get this wrong.**
```css
/* WRONG */
body { background: #000; color: #0f0; font-family: monospace; text-shadow: 0 0 6px #0f0; }
/* RIGHT */
body { background: var(--color-surface); color: var(--color-text);
       font-family: var(--font-sans); }
```
*(1) Diagnosis: WRONG is terminal cosplay. `#00ff00` on `#000` measures 15.3:1 and is still unreadable for prose because
the glow destroys glyph edges; pure black kills `surface-sunken`; and mono for every string, prose included, drops
reading speed measurably.*

**(2) Treating the dark palette as the whole system.** A model ships these colours on `soft-product`
geometry — 12px radii, 40px rows, layered shadows that render as nothing. `dark-console` is
   compact, square-cornered and shadowless; the palette is one decision, not the identity.

---

## 10. `high-contrast-a11y`

Built for low vision, bright ambient light and distance reading: AAA body contrast (7:1), 48px rows, 2px borders, and
nothing conveyed by a cue a user might not perceive. Choose it deliberately for public-sector, kiosk and
accessibility-committed products.

**When it is the WRONG choice.** (a) A brand-led marketing page: 8:1-and-up everything plus 2px borders flatten every
subtle brand cue, and a mid-tone brand colour cannot survive the AAA gate at all. (b) A dense data tool: 48px rows and
16px body show roughly half the rows of `technical-dense`, a real cost to an operator — offer a `compact` density
inside another system instead of degrading this one.

**Type.** A face built for legibility, with unambiguous 1/l/I and 0/O. `h2` 24/1.3, `h4` 18/1.4, `body-lg` 16/1.5 (the
body size), `body` 14/1.5 for chrome only; weights 400/600. Never distinguish two things by weight alone — pair it
with size or colour.
```css
--font-sans: 'Atkinson Hyperlegible', 'Inter', system-ui, -apple-system, 'Segoe UI',
             Arial, sans-serif;
```

**Colour** (accent `#0b3d91`, `meta.contrast_target: "AAA"` — every text pair ≥ 7:1). `text-muted` clears 7:1 on
`surface` and `surface-raised` both; that is the point of the AAA target — muted text stays fully readable.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#282828` 14.74 | `#4e4e4e` 8.32 | `#7c7c7c` 4.17 | `#134c98` 8.35 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#bfbfbf` 10.29 | `#7c7c7c` 4.53 | `#a5bff5` 10.25 |

| | |
|---|---|
| **Space** | row 48 / font 16 / gap 16. **Every** target ≥ 48×48px, not the usual 44 — this system takes 2.5.5 AAA as its floor. Container `max-width: 1280px`, prose `65ch`, form fields 16px vertical padding minimum |
| **Radius + shadow** | `sm` (4px). **No shadows** — a shadow is a low-contrast cue by definition and cannot be relied on; separation must survive 200% zoom and forced-colours mode |
| **Separation** | **BORDER, 2px** — `2px solid var(--color-border-strong)` on containers and controls. Borders survive forced-colours mode; shadows and background fills do not, which is the mechanical reason for the choice |
| **Motion** | `fast` 120ms colour transitions only, each collapsing to 0ms under `prefers-reduced-motion: reduce`. No transforms, no parallax, no auto-advancing carousels, nothing that moves for more than 5 seconds without a pause control |

**Signature details.** (1) A 3px focus ring — `outline: 3px solid var(--color-focus-ring)`, same `outline-offset: 2px`
— the only sanctioned deviation from the emitted default, applied system-wide, not per component. (2) Every status is
icon + text + colour, all three, always; `ok` is never a green dot alone. (3) Text-spacing overrides are survivable —
no clipping at `line-height: 1.5`, `letter-spacing: 0.12em`, `word-spacing: 0.16em`, paragraphs `2em` (WCAG 1.4.12).

**Two ways models get this wrong.**
```tsx
// WRONG
<span className="text-text-subtle text-caption">Optional</span>
// RIGHT
<span className="text-text-muted text-body">Optional</span>
```
*(1) Diagnosis: `text-subtle` is a 3:1-tier token and 12px `caption` is below this system's floor. Under an AAA target
there is no legitimate small-and-low-contrast combination; if a label is worth showing, it is worth reading.*

**(2) Announcing AAA and shipping AA.** Models generate the file with the default
`"contrast_target": "AA"` and then claim AAA in the spec. The gate is one command:
   `python scripts/tokens.py contrast --tokens assets/tokens/high-contrast-a11y-light.json`. Note 1.4.11
   has no AAA level — non-text staying at 3:1 is correct, not a gap.

---

## 11. `playful-consumer`

Saturated accent, full-radius pills, motion with real amplitude, copy that sounds like a person. It earns attention
from someone who did not have to come here — and it is the easiest system to push past the point where it stops being
trustworthy.

**When it is the WRONG choice.** (a) Any tool used under time pressure or where errors cost money — trading, medical
dosing, incident response, payroll: pill buttons and 240ms scale-in read as unserious, and the motion is latency the
operator did not ask for. (b) Enterprise procurement or admin surfaces: 48px rows plus a magenta accent lose the
buyer's confidence, and a 200-row table is unusable at comfortable density.

**Type.** Rounded terminals, high x-height, friendly without being a novelty face. `display` 48/1.1 600 (hero only,
one per page), `h1` 32/1.2, `h3` 20/1.4, `body-lg` 16/1.5, `caption` 12/1.5; weights 400/600 — an 800 "extra bold" is
the first thing to resist.
```css
--font-sans: 'Nunito', 'Quicksand', 'Segoe UI', system-ui, -apple-system, Roboto,
             Helvetica, Arial, sans-serif;
```

**Colour** (accent source `#db2777`, neutral hue 250 sat 0.07). The usable accent is `#b9226a`, **not** the source
`#db2777` (4.13:1, fails body text) — the generator solved it. Use light ramp steps (`accent-50`/`accent-100`) for
tint fills; never the source hex for text.

| | `surface` | `text` | `text-muted` | `border` | `accent` |
|---|---|---|---|---|---|
| Light | `#ffffff` | `#26252b` 15.20 | `#646170` 6.02 | `#7d7a8b` 4.18 | `#b9226a` 6.00 |
| Dark | `#0d1117` | `#e6edf3` 16.02 | `#9c9aa7` 6.84 | `#7d7a8b` 4.53 | `#efacc7` 10.27 |

| | |
|---|---|
| **Space** | row 48 / font 16 / gap 16; card padding `6` (24px). Container `max-width: 1280px`, gutter stays 16px at every width, targets 48×48px because the audience is thumb-first |
| **Radius + shadow** | `lg` (12px) cards and modals, `full` (9999px) buttons, chips, avatars, toggles — pill buttons are the signature; inputs stay `sm` (4px) so a text field never reads as a button. Family `layered`: `md` `0 4px 12px rgba(16,22,26,.14)`, `lg` `0 12px 28px ….18` |
| **Separation** | **FILL** — sections alternate `surface` and `surface-raised`; cards use a light accent tint wash rather than a border. Shadow is reserved for genuinely floating things: menu, modal, toast |
| **Motion** | `base` 180ms `--ease-enter` with `opacity 0→1` plus `scale(0.96→1)` for cards and menus; `slow` 240ms modal or bottom sheet. Energy comes from **amplitude, not duration** — nothing exceeds 300ms, the three emitted curves are the whole set (no custom spring), and everything collapses to 0ms under `prefers-reduced-motion` |

**Signature details.** (1) Pill buttons (`radius: full`) with a pressed state of `scale(0.97)` at 120ms — the press
feels physical, and the only place scale is used on interaction. (2) One illustrative accent per view — an icon in a
tinted circle, or a single coloured shape — never three competing. (3) Copy in second person with contractions ("You're
all set"), and errors that say what to do next. Microcopy: `references/content.md`.

**Two ways models get this wrong.**
```css
/* WRONG */
.hero { background: linear-gradient(135deg, #ec4899, #8b5cf6, #3b82f6);
        animation: gradient-shift 8s infinite alternate; }
/* RIGHT */
.hero { background: var(--color-surface-raised); }
.hero h1 { color: var(--color-text); }
.hero .badge { background: var(--accent-100); color: var(--color-accent); }
```
*(1) Diagnosis: WRONG has three accents where the system allows one, an 8-second looping animation where the ceiling is
300ms and looping is banned outright, and no defined text colour over a moving background, so contrast is unknowable.
Playful means saturated and rounded, not gradient and animated.*

**(2) Playful as an excuse to skip the states.** This system draws the most confident visual output
and the least complete state coverage — no error state on the friendly form, no empty state on the
   colourful dashboard, no disabled style on the pill button. Gate 2 in `SKILL.md` applies
   identically; the matrices are in `references/states.md`.

---

## 12. Chooser — what the user said → which system

Pick from this table. If a phrase is not here, ask which of two *named* systems is closer. Do not interpolate.

| The user said | Choose | Confirm before building |
|---|---|---|
| "premium", "high-end", "expensive-looking" | `swiss-utility` | "Premium here means restraint — one accent, borders not shadows, no gradients. Dashboard or landing page?" |
| "minimal", "clean", "simple" | `swiss-utility` | "Minimal as *restraint* (one separation mechanism everywhere) or as *sparse* (fewer features)? Different asks." |
| "corporate", "enterprise", "professional" | `swiss-utility` | Whether an existing brand accent must be honoured — run it through `tokens.py new --accent` before promising it. |
| "modern SaaS", "like Stripe", "like Vercel" | `soft-product` | "Any table over ~20 rows? If yes I'd use `technical-dense` for those screens and keep this for the shell." |
| "like Linear", "like GitHub" | `technical-dense` | "Light or dark first? If you mean Linear's dark UI specifically, that is `dark-console`." |
| "for developers", "terminal-ish", "CLI-adjacent" | `dark-console` | That dark is the *default*, not just an option — the light port is secondary. |
| "fun", "friendly", "playful", "for kids" | `playful-consumer` | "Anywhere in here that a mistake costs money or time? Those screens should not be playful." |
| "accessible", "WCAG", "government", "low vision" | `high-contrast-a11y` | "AA or AAA? AAA means 7:1 body text, which rules out most mid-tone brand colours." |
| "dense", "power user", "lots of data", "trading" | `technical-dense` | "Touch anywhere? A 32px row can't hold a 44px target, so touch needs a different system." |
| "editorial", "blog", "magazine", "long-form" | `warm-editorial` | "Reading-first means a 65ch measure — confirm there are no wide tables in the content." |
| "native", "like a Mac app", "desktop" | `native-platform` | Which platforms, and whether identical cross-platform screenshots are needed (if yes → `swiss-utility`). |
| "bold", "brutalist", "raw", "no-nonsense" | `brutalist-clarity` | "The disciplined kind (2px rules, achromatic, no decoration) or the web-trend kind (offset shadows, hot yellow)? I build the first." |

**Three things that sound like style requests and are not.** Do not answer these with a system:

| Sounds like a style | Actually a | Do this |
|---|---|---|
| "dark mode" | mode | Eight systems ship both; only `dark-console` is dark-first. `tokens.py new --style <chosen> --mode dark` |
| "denser" / "roomier" | density | `compact` 32/13, `default` 40/14, `comfortable` 48/16, switchable at runtime via `data-density` (`references/tokens.md` §11) |
| "use our brand blue" | accent | `tokens.py new --accent "#hex"` solves it to the ramp step clearing 4.5:1. Never paste a brand hex into a token file — a mid-tone brand colour is usually 3–4:1 and fails Gate 4 |

---

## 13. Where the tokens live

Every system has a generated, contrast-verified token file at `assets/tokens/<system>.json` — nine files, names matching
the nine identifiers exactly. Each carries `meta.style`, `meta.density`, `meta.contrast_target`, six ramps, the sixteen
semantic aliases, and its shadow family (`"none"` for `technical-dense`, `brutalist-clarity`, `dark-console`,
`high-contrast-a11y`). Only `dark-console.json` has `meta.mode: "dark"`; dark counterparts are not pre-generated:

```bash
python scripts/tokens.py new --style warm-editorial --mode dark \
  --out assets/tokens/warm-editorial-dark.json
python scripts/tokens.py contrast --tokens assets/tokens/warm-editorial-dark.json
```

The emitted focus style is identical across all nine and is **not** a per-system decision:

```css
:focus-visible { outline: 2px solid var(--color-focus-ring); outline-offset: 2px; }
```

The only sanctioned variation is `high-contrast-a11y`'s 3px width (§10). The `outline-offset` is load-bearing —
`references/tokens.md` §3 explains why removing it breaks the contrast claim.
