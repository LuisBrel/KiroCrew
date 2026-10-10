# Craft — what "premium" actually means

This file owns the definition of quality for every artifact this desk produces: the six
properties from `SKILL.md`, expanded into mechanisms, exact values, and before/after pairs.
Load it in Mode B (style), Mode C (spec), Mode D (build), and Mode F (critique) — any time a
judgment call is about *how good* something looks rather than *whether it works*.

Rules here are defaults, not suggestions. If you cannot find a value in this file, take it
from `references/tokens.md`; if it is not there either, you are inventing, and inventing is
the failure this file exists to prevent.

**Vocabulary ban.** Never write "delightful", "seamless", "beautiful", "modern", "clean and
simple", "elevated", "polished", "sleek" in output, commit messages, or code comments. State
the mechanism and the consequence instead: not "cleaner spacing" but "gap 8px inside the
group, 24px between groups, so the grouping is readable without a divider".

---

## 1. Restraint

**Definition.** One accent color, two font weights, three type sizes, one shadow level per
view — and one element that is visibly the most important thing on screen.

**Mechanism.** A target is found instantly (pre-attentively) only when it differs from
everything else on *one* dimension. Two accent colors, or a filled button next to a colored
badge next to a colored heading, forces the eye into serial search: it now has to check each
candidate. The screen does not become twice as clear, it becomes unranked. Emphasis is a
fixed budget — spending it on three things spends it on none.

**Rules.**

| # | Rule | Exact value |
|---|---|---|
| 1.1 | Exactly one `accent`-filled element per view | 1. A second call-to-action is `border`+`text`, not `accent` |
| 1.2 | Max 2 font weights per screen | 400 and 600. Never 300, 500, 700 in the same view |
| 1.3 | Max 3 type sizes in the main content area | e.g. 24 / 16 / 13px. Chrome and meta text do not count toward the 3 |
| 1.4 | Max 1 shadow level visible at a time | A raised card OR an open menu, not a raised card containing a raised card |
| 1.5 | Color carries state, not decoration | `danger`/`warn`/`ok`/`info` appear only on actual state; never as a category palette |

**Before / after.**

```html
<!-- BEFORE -->
<div class="rounded-lg bg-gradient-to-br from-accent-500 to-accent-700 p-6 shadow-xl">
  <span class="rounded-full bg-warn px-2 text-xs font-bold uppercase">New</span>
  <h3 class="text-2xl font-bold text-accent-100">Storage</h3>
  <p class="text-sm font-medium text-accent-200">82% of 500 GB used</p>
  <button class="rounded-md bg-ok px-4 py-2 font-bold text-white">Upgrade</button>
</div>

<!-- AFTER -->
<div class="rounded-md border border-border bg-surface-raised p-4">
  <h3 class="text-base font-semibold text-text">Storage</h3>
  <p class="mt-1 text-sm text-text-muted">82% of 500 GB used</p>
  <button class="mt-4 rounded-sm bg-accent px-4 py-2 text-sm font-semibold text-accent-text">
    Upgrade
  </button>
</div>
```

*Diagnosis: BEFORE spends emphasis five times (gradient, badge, 2xl, bold, two hues), so the
button — the only thing the user can act on — is the fourth most prominent element.*

**Over-applied failure: the gray screen.** Every token is `text-muted` on `surface`, no
element is filled, borders are the only structure. Nothing is wrong and nothing is findable.
Detection: look at the screen for two seconds and name the primary action. If you cannot,
restraint has eaten the hierarchy. Fix: promote exactly one element to `accent` fill; leave
everything else alone.

---

## 2. Predictable consistency

**Definition.** Every spacing, radius, duration, and shadow value in the build comes from a
closed set, and the same situation always gets the same value.

**Mechanism.** After three or four repetitions the viewer holds an internal template of the
layout and stops measuring. A value that is off by 1–2px does not get consciously noticed,
but it breaks the template — the eye is sensitive to misalignment down to roughly half a
pixel (vernier acuity) even when the observer cannot say what changed. The result is the
report "something looks off and I can't tell what", which is the most expensive bug class in
UI because it has no locatable cause.

**Rules.**

| # | Rule | Exact value |
|---|---|---|
| 2.1 | Gaps and paddings come from the named 4px scale only | 0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96. **Never** 6, 10, 14, 15, 18, 30 |
| 2.2 | Radii are three values plus full | `sm` 4px, `md` 8px, `lg` 12px, `full` 9999px. Nothing else |
| 2.3 | Durations are four values | `instant` 0, `fast` 120ms, `base` 180ms, `slow` 240ms |
| 2.4 | Nesting rule for radii | An inner element's radius = outer radius − its inset, floored at 4px. 12px card with 4px inset → 8px inner |
| 2.5 | One shadow ladder, tied to elevation | level 1 = resting card, 2 = dropdown/popover, 3 = modal. Never a fourth |
| 2.6 | Proximity beats dividers | Inside a group use one scale step; between groups use at least two steps up (8 inside → 24 between) |

Heights of controls and rows may be any 4px multiple (28, 32, 36, 44, 48) — the closed set
governs *gaps and paddings*, which are what the eye compares.

**Before / after.**

```css
/* BEFORE */
.card    { padding: 18px; border-radius: 6px; gap: 10px; }
.card h3 { margin-bottom: 14px; }
.card__footer { padding: 15px 18px 17px; border-radius: 5px; }

/* AFTER */
.card    { padding: 16px; border-radius: var(--radius-md); gap: 8px; }
.card h3 { margin-bottom: 12px; }
.card__footer { padding: 12px 16px; border-radius: var(--radius-sm); }
```

*Diagnosis: BEFORE has six values (18, 6, 10, 14, 15, 17) that exist nowhere else in the
system, so no two cards in the app will ever agree, and the footer's 15/17 asymmetry reads as
a rendering bug.*

**Over-applied failure: mechanical uniformity.** The scale is obeyed so literally that
related and unrelated items sit at the same distance, every card is the same size regardless
of importance, and the page has rhythm but no structure. Detection: squint at the page; if
you cannot see where one group ends, spacing is uniform where it should be contrastive. Fix:
rule 2.6 — inner gap must differ from outer gap by two scale steps, not zero.

---

## 3. Optical correction over arithmetic

**Definition.** When a measured value and the eye disagree, the eye wins, and the correction
is written into the component so it is reproducible.

**Mechanism.** The visual system estimates *mass and area*, not bounding boxes. A circle
inscribed in a 24px square covers about 78% of that square's area (πd²/4 ÷ d²), so it reads
as smaller. A right-pointing triangle carries its mass in the left third, so bounding-box
centering makes it look shoved left. Uppercase text has no descenders, so line boxes computed
from the full font metric leave visible slack. Every one of these is arithmetically correct
and perceptually wrong.

**Rules.**

| # | Rule | Exact value |
|---|---|---|
| 3.1 | Asymmetric glyphs get an optical nudge | play/send/chevron icons: `transform: translateX(1px)` on a 20–24px icon |
| 3.2 | Round shapes overshoot square ones | multiply the size by 1.02–1.04 (24px square badge → 25px circle) |
| 3.3 | Nudges live in the component, capped at 2px | never inline, never more than one nudge per component, never > 2px |

Full inventory with values: **section 7** below.

**Before / after.**

```css
/* BEFORE — geometrically centered, visually left-heavy and 1px small */
.btn-play svg { margin: auto; width: 20px; }
.avatar-dot   { width: 24px; height: 24px; border-radius: 9999px; }

/* AFTER */
.btn-play svg { margin: auto; width: 20px; transform: translateX(1px); }
.avatar-dot   { width: 25px; height: 25px; border-radius: var(--radius-full); }
```

*Diagnosis: the play triangle's visual centroid sits at 1/3 of its width, so centering the
bounding box centers the wrong point; the 24px circle next to a 24px square avatar reads as
a size mismatch, not as a shape difference.*

**Over-applied failure: value drift.** Once nudging is allowed, three buttons end up 1px
apart, the corrections are inline, and nothing is reproducible — the system has silently
returned to the failure in section 2. Detection: `grep` the codebase for `translate`,
`margin: -`, and `top: -`; more than a handful of one-off negative values means drift. Fix:
every correction becomes a class or a token, and section 7 is the closed list of which
corrections are allowed at all.

---

## 4. Density that matches the job

**Definition.** Information per screen is set by how long the user stares at it and how many
items they compare, not by taste.

**Mechanism.** Reading and scanning cost roughly one fixation per element, about 200–250ms
each, plus scroll actions. An operator comparing 40 rows for eight hours pays that cost
thousands of times a day, so whitespace that halves rows-per-screen doubles their scrolling.
The inverse is equally real: on a first-run or marketing screen the user has no task yet, so
a dense grid gives the eye no entry point and nothing pops. Density is a per-archetype
decision — see `references/purpose.md` for the mapping of all eight archetypes.

**Rules.**

| # | Rule | Exact value |
|---|---|---|
| 4.1 | Pick one of three presets and apply it everywhere | dense / default / airy — table below |
| 4.2 | Density has floors | body ≥ 13px; interactive row ≥ 32px; ≥ 8px between adjacent hit targets |
| 4.3 | Touch overrides density | inside `@media (pointer: coarse)`, every target becomes ≥ 44×44px |

| Preset | Use for | Body | Line-height | Row height | Control height | Card padding | Section gap |
|---|---|---|---|---|---|---|---|
| dense | data-tool, dark-console, internal-admin | 13px | 18px | 32px | 28px | 12px | 16px |
| default | dashboard, docs, editor, mobile-consumer | 16px | 24px | 44px | 36px | 16px | 32px |
| airy | marketing, kiosk, first-run | 18px | 28px | 48px | 44px | 24px | 64px |

**Before / after** — a 40-row invoice table in an internal admin tool:

```
BEFORE (airy preset misapplied)      AFTER (dense preset)
row height 64px                      row height 32px
cell padding 24px                    cell padding 8px 12px
body 18px / 28px                     body 13px / 18px
section gap 64px above the table     section gap 16px
→ 7 rows visible at 900px            → 19 rows visible at 900px
```

*Diagnosis: the user's job is comparing amounts across rows; at 7 rows per screen every
comparison needs a scroll, so the whitespace directly buys errors.*

**Over-applied failure: the wall.** 11px type, 26px rows, zero grouping, borders on every
cell. Scanning speed collapses because there is no coarse structure to land on, and touch
becomes unusable. Detection: count adjacent interactive elements less than 8px apart, and
check body size against the 13px floor. Fix: apply rule 4.2 floors, then buy structure with
grouping (a 16px gap every 5 rows, or a `surface-sunken` header band) rather than with
uniform padding.

---

## 5. Motion that explains

**Definition.** Every animation answers "where did this come from or go to"; anything that
does not is deleted.

**Mechanism.** The eye treats a moving object as the same object; a transition is therefore a
statement of identity — this panel *is* the row you clicked. Without it the user must
re-locate everything (change blindness). Past roughly 200ms the motion stops being
information and becomes waiting: total system response beyond about 400ms is perceived as
lag, and animation spends that budget before the data even arrives.

**Rules.**

| # | Rule | Exact value |
|---|---|---|
| 5.1 | State feedback uses `fast` | hover, focus, press, toggle, tooltip: 120ms |
| 5.2 | Element entrances use `base`; only viewport-scale travel uses `slow` | 180ms; drawer/sheet/full-screen dialog 240ms. Hard ceiling 300ms |
| 5.3 | Easing is decided by direction | entering `ease-out`, leaving `ease-in`, moving in place `ease-in-out` |
| 5.4 | Name the properties; never `transition: all` | `transition: background-color 120ms ease-out, box-shadow 120ms ease-out` |
| 5.5 | Animate only compositor-friendly properties | `opacity`, `transform`. Not `width`, `height`, `top`, `margin` |
| 5.6 | Every animation has a reduced-motion branch | `@media (prefers-reduced-motion: reduce) { transition-duration: 0.01ms }` |

`slow` (240ms) exceeds the 200ms guidance in `SKILL.md` and is reserved for exactly one case:
an element travelling more than half the viewport. Everything else stays ≤ 180ms. Details and
the reduced-motion policy live in `references/motion.md`.

**Before / after.**

```css
/* BEFORE */
.card { transition: all 400ms ease-in-out; }
.card:hover { transform: translateY(-4px) scale(1.02); box-shadow: var(--shadow-3); }

/* AFTER */
.card { transition: background-color 120ms ease-out, box-shadow 120ms ease-out; }
.card:hover { background: var(--surface-raised); box-shadow: var(--shadow-1); }
@media (prefers-reduced-motion: reduce) { .card { transition-duration: 0.01ms; } }
```

*Diagnosis: BEFORE animates every animatable property including layout ones, lifts a card
that is not going anywhere (the motion explains nothing), and at 400ms the hover state lags
the pointer enough to feel broken.*

**Over-applied failure: choreography.** Staggered entrances on twelve list items, a fade on
every route change, a page that takes 900ms to settle. It reads as impressive once and as a
toll booth every time after. Detection: navigate the same route three times; if you are
waiting on the third, cut it. Fix: max one entrance animation per view, never stagger more
than 8 items, total settle ≤ 300ms. The single sanctioned looping animation in this skill is
a loading skeleton (section 9, item 7).

---

## 6. Finished edges

**Definition.** The states and surfaces that only appear once someone actually uses the
thing — scrollbar, text selection, focus ring, caret, empty state, overlong string, skeleton,
dark mode, 200% zoom, print — are specified, not defaulted.

**Mechanism.** Quality is inferred from the rarest surface, not the average one. A user who
hits a default-blue selection highlight, a browser scrollbar that ignores the theme, or a
table that renders "No data" in gray has found proof that nobody used the screen before
shipping it. One such moment reframes everything else as untested, because these are exactly
the surfaces a real session touches and a screenshot never does.

**Rules.**

| # | Rule | Exact value |
|---|---|---|
| 6.1 | Run the 10-item finishing pass before saying "done" | section 9. All ten, every time |
| 6.2 | Content stays selectable; chrome does not | `user-select: none` only on buttons, tabs, drag handles. IDs, codes, hashes keep selection **and** get a copy button |
| 6.3 | Truncation is always recoverable | `text-overflow: ellipsis` + full value in `title` + reachable on `:focus-visible`, never truncation alone |

**Before / after.**

```html
<!-- BEFORE -->
<td class="select-none truncate">inv_9f3c8a21b7e4d05f</td>

<!-- AFTER -->
<td class="max-w-[22ch] truncate font-mono tabular-nums"
    title="inv_9f3c8a21b7e4d05f">inv_9f3c8a21b7e4d05f</td>
<td><button aria-label="Copy invoice ID inv_9f3c8a21b7e4d05f">Copy</button></td>
```

*Diagnosis: the one thing a user needs from an invoice ID is to paste it into a support
ticket; BEFORE blocks selection and hides the second half with no way to read it.*

**Over-applied failure: yak-shaving.** A custom scrollbar so restyled it is no longer
recognizable as a scrollbar, a hand-built `<select>` that loses type-ahead and mobile native
pickers, a selection color that fails 4.5:1. Detection: any native control replaced by
`div`s. Fix: restyle native controls, do not replace them — the only sanctioned replacement
is a listbox that needs in-menu search or multi-select (see `references/components.md`).

---

## 7. Optical corrections — the closed list

These are the only hand-corrections allowed. Each is a class or token, capped at 2px, applied
once per component.

| Situation | Symptom without it | Correction |
|---|---|---|
| Asymmetric icon in an icon-only button (play, send, chevron-right) | glyph looks left of center | `transform: translateX(1px)` on a 20–24px icon; 2px at 32px+ |
| Trailing icon after a label (`Filter ⌄`) | right side looks over-padded | right padding one step below left: `padding: 8px 12px 8px 16px` |
| Circle or pill next to a square of the same nominal size | circle looks smaller | scale the circle 1.02–1.04× (24 → 25px; 40 → 41px) |
| Uppercase-only label | leading looks loose, letters look cramped | `line-height: 1.2` (vs 1.5 body) and `letter-spacing: 0.02em`; at ≤ 12px use `0.06em` |
| Display text ≥ 32px | letters look scattered, word shapes break up | `letter-spacing: -0.02em`; at ≥ 48px `-0.03em` |
| Text inside a scrollable container | last characters touch the scrollbar thumb | `scrollbar-gutter: stable;` on the scroller **and** `padding-right: 12px` |
| Opening quote or bullet at the left margin | the text block's left edge looks ragged | pull the mark out of the measure: `text-indent: -0.4em` on the quote paragraph; keep list markers outside with `list-style-position: outside` |
| Border added on hover / selection | box grows 2px, content reflows 1px | keep geometry constant — see code below |
| Card whose first child is a heading | top padding looks larger than bottom | reduce top padding one step: `padding: 12px 16px 16px` (cap-height leaves ~4px of slack) |
| Numeric column in a table | digits jitter between rows, totals misalign | `font-variant-numeric: tabular-nums; text-align: right` |
| Icon beside a text label | icon sits high relative to the text | align on the text's optical center, not the line box: `align-items: center` on the flex row plus `translateY(0.5px)` if the icon still reads high |

```css
/* WRONG — hover adds 1px on every side: the box grows 2px and the label shifts */
.row        { padding: 8px 12px; }
.row:hover  { border: 1px solid var(--border-strong); }

/* RIGHT (a) — geometry is constant; only the color changes */
.row        { padding: 8px 12px; border: 1px solid transparent; }
.row:hover  { border-color: var(--border-strong); }

/* RIGHT (b) — when the 1px must not eat into the padding */
.row:hover  { box-shadow: inset 0 0 0 1px var(--border-strong); }

/* RIGHT (c) — outline never participates in layout */
.row:hover  { outline: 1px solid var(--border-strong); outline-offset: -1px; }
```

---

## 8. Hierarchy with three tools only

Size, weight, color. Nothing else creates hierarchy — not uppercase, not letter-spacing, not
italics, not a background tint, not an icon.

**The hard rule: no element changes more than two of the three at once, measured against the
body baseline.** Three simultaneous changes is the single most reliable tell of generated UI,
because a model with no budget spends every available dimension on the same heading.

| Level | Role | Size / line-height | Weight | Color token | Tools spent |
|---|---|---|---|---|---|
| 1 | Page title (one per view) | 24 / 32px | 600 | `text` | size + weight (2) |
| 2 | Section heading | 18 / 28px | 600 | `text` | size + weight (2) |
| 3 | Body — the baseline | 16 / 24px | 400 | `text` | — (0) |
| 4 | Supporting text, secondary labels | 16 / 24px | 400 | `text-muted` | color (1) |
| 5 | Meta: timestamps, counts, captions, help | 13 / 20px | 400 | `text-subtle` | size + color (2) |

Inline emphasis inside body text: weight 600, same size, same `text` color — one tool. Never
`accent` color for emphasis; `accent` means "actionable".

Dense preset shifts every size down one step (20 / 16 / 13 / 13 / 12px) and keeps the weights
and tokens identical. Full scale, pairings, and measure rules: `references/typography.md`.

**Contrast trap.** `text-subtle` is used at 13px in level 5, which is body text under WCAG
SC 1.4.3 and therefore needs **4.5:1**, not 3:1. A "subtle" token set at 3:1 fails the moment
it renders real copy. Verify with `python scripts/tokens.py contrast --tokens <file>`.

```html
<!-- WRONG — 5 tools on one element, and accent used for a non-action -->
<h2 class="text-3xl font-bold uppercase tracking-widest text-accent">Recent activity</h2>

<!-- RIGHT — 2 tools -->
<h2 class="text-lg font-semibold text-text">Recent activity</h2>
```

*Diagnosis: size, weight, case, tracking, and hue all shout at once, so this heading now
outranks the page title and competes with the primary button for the accent.*

---

## 9. The 10-item finishing pass

Run all ten before calling any UI done. This is Gate 3's tail end; it takes about ten minutes
and it is where "looks generated" is usually cured.

| # | Item | Test | Fix |
|---|---|---|---|
| 1 | Scrollbar | Scroll any overflow container on Windows | `scrollbar-width: thin; scrollbar-color: var(--border-strong) transparent;` + `scrollbar-gutter: stable` |
| 2 | Selection color | Drag-select a paragraph and a table cell | Set both sides: `::selection { background: var(--accent-100); color: var(--text); }`, verified ≥ 4.5:1 |
| 3 | Focus ring | Tab through every control; check inside dark and light surfaces | `:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }`, ≥ 3:1 against both adjacent colors (SC 1.4.11), and not clipped by `overflow: hidden` (SC 2.4.11) |
| 4 | Caret | Click into every text input, including on `surface-sunken` | `caret-color: var(--accent);` — the default black caret disappears in dark mode |
| 5 | Empty state | Load with 0 rows, then filter to 0 rows | Two different states: first-run = what this is + one primary action; filtered = "No invoices match these filters" + **Clear all**. See `references/states.md` |
| 6 | Longest realistic string | Replace every label with a 47-character value and a 2-line translation | `min-width: 0` on flex children, `truncate` + `title`, or `overflow-wrap: anywhere`. No fixed-height text containers |
| 7 | Loading skeleton | Throttle to Slow 3G and watch first paint | Skeleton blocks match the final box sizes so nothing shifts; opacity-only pulse, cycle ≥ 1000ms, disabled under `prefers-reduced-motion`. This is the only sanctioned loop |
| 8 | Dark mode | Toggle `prefers-color-scheme` | Not an inversion: surfaces get *lighter* as they rise, shadows are replaced by `border`, accent lightness drops ~8–12% to stop it glowing. `references/tokens.md` §dark mode |
| 9 | 200% zoom | Browser zoom to 200%, then 400% at 1280px wide (= 320px reflow) | Type and container widths in `rem`; `min-height` not `height`; no horizontal scrollbar (SC 1.4.4, SC 1.4.10) |
| 10 | Print | Ctrl+P on the main view | `@media print`: hide nav and sticky bars, un-truncate values, convert background fills to 1px borders (backgrounds are dropped by default), force `break-inside: avoid` on cards |

```css
/* Paste-able baseline for items 1-4 */
:root { color-scheme: light dark; }
*      { scrollbar-width: thin; scrollbar-color: var(--border-strong) transparent; }
.scroll-y { overflow-y: auto; scrollbar-gutter: stable; padding-right: 12px; }
::selection      { background: var(--accent-100); color: var(--text); }
input, textarea  { caret-color: var(--accent); }
:focus-visible   { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
```

Then run Gate 4 — `python scripts/audit_ui.py <path>` and
`python scripts/tokens.py contrast --tokens <file>` — both must exit 0.

---

## 10. Looks generated vs looks designed

The same screen twice: **Invoices**, an internal admin list view. 200 invoices, filters for
status and date, a row action to download a PDF.

**Generated version.** Centered page title in 30px bold, a gradient band behind it. Three
stat cards in an equal row — Total, Paid, Overdue — each with an icon in a colored circle and
a percentage in green. Below, a card containing the table: 12 columns all equal width, 64px
rows, every cell left-aligned, amounts as `1234.5`, status as a colored pill with no text
difference between Paid and Pending beyond hue. Row actions are a three-dot menu that appears
on hover. No result count. Pagination is "Previous / Next". Filters are two `<select>`s with
"Select status..." showing even after a choice. With no invoices it renders "No data".

**Designed version.** Left-aligned 24px/600 title with the result count beside it as
`13 of 200`. No stat cards — or one line of text, because the operator's job is finding an
invoice, not admiring a total. The table fills the viewport: 32px rows, sticky header, amount
column right-aligned with `tabular-nums` and a fixed 2-decimal format, status as a text label
plus a 8px dot, ID column monospaced and copyable. Row action is a persistent icon button in
the last column, reachable by Tab. Active filters show as removable chips with one **Clear
all**, and the filter state is in the URL query string.

| # | Generated | Designed | Why the difference reads |
|---|---|---|---|
| 1 | Three stat cards because three fills a row | The one number the operator actually needs, as text | Card count was chosen by the grid, not by the task |
| 2 | 64px rows, 7 visible | 32px rows, 19 visible | Density copied from marketing instead of from the eight-hour job (§4) |
| 3 | Amounts left-aligned, `1234.5` | Right-aligned, `1,234.50`, `tabular-nums` | Left-aligned decimals cannot be compared down a column |
| 4 | Status = colored pill only | Text label + dot | Color alone fails SC 1.4.1 and dies in print and in grayscale |
| 5 | Actions appear on hover | Always-visible icon button in its own column | Hover-only has no touch and no keyboard path |
| 6 | Gradient header, 30px bold centered | 24px/600 left-aligned, no fill | Emphasis spent on the title, which nobody clicks (§1) |
| 7 | "No data" for both empty cases | First-run copy vs "No invoices match these filters" + Clear all | The two states need opposite next actions (§9 item 5) |
| 8 | `Select status...` still showing after choosing | Trigger shows the chosen value; chips show all active filters | The user cannot tell what they are looking at, so they re-filter |

The full catalogue of these tells, including the ones that show up in code rather than on
screen, is in `references/generated-ui-tells.md`. Read it before writing a component; use
this section only as the short calibration.

---

## 11. The 60-second self-check

Before handing over any screen, answer all six out loud. A "no" is a blocking finding.

1. **Restraint** — how many `accent`-filled elements? (Must be 1.) How many font weights?
   (Must be ≤ 2.)
2. **Consistency** — `grep` the diff for `[0-9]+px`. Is every gap and padding in
   {4,8,12,16,20,24,32,40,48,64,80,96} and every radius in {4,8,12,9999}?
3. **Optical** — are the corrections used from §7's list only, all ≤ 2px, all in classes?
4. **Density** — which of the three presets is this, and does it match the archetype in
   `references/purpose.md`?
5. **Motion** — is any duration > 180ms other than a viewport-scale entrance? Is there a
   `transition: all`? Is there a `prefers-reduced-motion` branch?
6. **Edges** — all ten items in §9 checked, and both Gate 4 scripts exit 0?
