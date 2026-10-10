# Tokens — the contract every component consumes

This file owns the token system: the three layers, the exact seventeen semantic names, the
ramp arithmetic, dark mode, the type/space/radius/shadow/z/motion scales, the JSON format
`scripts/tokens.py` reads and writes, and the theming mechanism. It is loaded in Mode B
(style) after `references/style-systems.md`, and again in Modes C, D and E whenever a value
is needed. If a number is not in this file or in `references/craft.md`, you are inventing it,
and inventing is the failure this file exists to prevent.

Every value below is what `scripts/tokens.py` actually emits. When this file and the script
disagree, the script is the fact and one of the two is a bug — fix it, do not route around it.

---

## 1. The rule: no literal values in a component

**A component may not contain a hex color, an `rgb()`, an `hsl()`, a px spacing value, a px
font size, a raw duration, or a raw z-index.** Not "prefer tokens". Not "mostly". Ever.

```tsx
// WRONG
<div style={{ background: '#ffffff', border: '1px solid #e5e7eb', padding: 15 }}>
  <span style={{ color: '#6b7280', fontSize: 13 }}>Last synced 4 min ago</span>
  <button className="bg-blue-600 text-white transition-all duration-300">Retry</button>
</div>

// RIGHT
<div className="bg-surface border border-border p-4">
  <span className="text-text-muted text-body-sm">Last synced 4 min ago</span>
  <button className="bg-accent text-accent-text hover:bg-accent-hover
                     transition-colors duration-fast">Retry</button>
</div>
```

*Diagnosis: WRONG has six independent defects — the theme cannot switch (`#ffffff` is not a
variable), dark mode inverts nothing (`#e5e7eb` stays a light border on a dark page), `15px`
is off the 4px scale, `#6b7280` on `#ffffff` is 4.83:1 which passes but was never checked,
`transition-all` animates layout properties, and `300ms` is at the ceiling. RIGHT is four
words shorter and every value is verifiable by a script.*

What each literal specifically breaks:

| Literal | What breaks |
|---|---|
| `#6b7280` in a component | `scripts/tokens.py contrast` cannot see it, so Gate 4 passes while the text is unreadable on `surface-sunken` |
| any hex at all | dark mode. `:root[data-theme="dark"]` overrides variables; it cannot reach a hex baked into JSX |
| `bg-gray-100`, `text-slate-600` | same as a hex — Tailwind's default palette is not the token set. `audit_ui.py` rule `TOKEN001` |
| `padding: 15px` | the 4px rhythm; two components 1px apart is a bug, not a nuance (`TOKEN002`) |
| `fontSize: 13` | density switching. `compact`/`default`/`comfortable` move the base size; a hard number does not move |
| `z-index: 9999` | the stacking order, permanently (`TOKEN003`) |
| `duration: 300ms` | the reduced-motion collapse, which only rewrites `--duration-*` |

Two narrow exemptions, and no others: `transparent` / `currentColor` / `inherit`, and the
`:root` (or `@theme`) block itself where the literals are the point. `audit_ui.py` already
encodes both exemptions, so a finding is a real finding.

---

## 2. Three layers

```text
PRIMITIVES        accent-600  neutral-100  danger-500
                  raw ramp steps. Ten per family. NEVER referenced by a component.
      │
      ▼
SEMANTIC ALIASES  surface  text-muted  border-strong  accent-hover
                  sixteen names, fixed. This is the only layer components read.
      │
      ▼
COMPONENT TOKENS  --button-primary-bg: var(--color-accent);
                  a CSS alias of a semantic token, defined once next to the component.
```

**Why primitives are off-limits to components.** `accent-600` is correct on `surface` and
fails on `surface-sunken`; it is correct in light mode and invisible in dark. The semantic
layer is where that decision was made and verified. A component that reaches past it into
`accent-600` has silently re-made the decision without the contrast check.

The one legitimate use of a primitive in component CSS: a fill or tint with **no** contrast
requirement of its own — a selected-row wash (`accent-50`), a chart band, a hover tint on a
neutral row (`neutral-100`). `references/states.md` §2.1 lists exactly which ramp steps are
sanctioned per control class. Anything carrying text or acting as a boundary goes through a
semantic alias.

**When a new semantic alias is justified.** All three must be true:

1. **Three or more unrelated components need it.** Two is a coincidence.
2. **It has a contrast requirement of its own** that no existing alias already expresses.
3. **It flips independently between light and dark** — if it always equals `accent-600` in
   light and `accent-300` in dark, it is already `accent`.

If all three hold, add the name to `SEMANTIC_NAMES` in `scripts/tokens.py`, to §3 of this
file, and to `PAIRS` with its target. Until then `tokens.py validate` exits 1 on it:
`unknown semantic token 'x' — add it to references/tokens.md and SEMANTIC_NAMES`. That
refusal is the feature.

**When a component token is justified.** Exactly one component needs a value that is not
directly one of the sixteen — a fill built from a ramp step, a fixed control height, a
component-local motion duration. Define it in CSS as an alias, in the component's own file:

```css
.btn-primary {
  --button-bg: var(--color-accent);
  --button-bg-hover: var(--color-accent-hover);
  background: var(--button-bg);
  min-height: var(--row-height);           /* follows density, not a magic 40px */
}
```

Component tokens do **not** go in the token JSON. The `emit` command only outputs the ten
top-level keys in §10, so a `component` block you add there passes `validate` and then
silently never reaches the CSS. Keep them in CSS where they are visible.

---

## 3. The complete semantic set — sixteen names

Fixed. Not extensible without §2's three tests. Values shown are `swiss-utility`, light
mode, accent `#1f6feb`, as generated — use them as the shape, not as universal constants.

| Token | Means | Required partner (target) | Light value | Most common misuse |
|---|---|---|---|---|
| `surface` | the page background. Every other token's ratio is measured from here | `text` ≥ 4.5:1 (1.4.3) | `#ffffff` | using `surface-raised` as the page, leaving raised cards nowhere to go |
| `surface-raised` | one level up: cards, menus, popovers, sticky headers, tooltips | `text` ≥ 4.5:1; `border` ≥ 3:1 | `#f7f7f8` | a raised surface nested inside a raised surface — `craft.md` §1 rule 1.4 |
| `surface-sunken` | one level down: table header strips, inset wells, disabled fills, code blocks | `text` ≥ 4.5:1; `text-subtle` ≥ 3:1 | `#edeef0` | inverting the convention (sunken page + white cards). Pick one; it is this one |
| `text` | primary reading color, all body copy and headings | `surface` ≥ 4.5:1, AAA 7:1 | `#24272c` | `#000000` in light, `#ffffff` in dark. See §5 |
| `text-muted` | secondary text that still must be **read**: help text, timestamps, second column | `surface` **and** `surface-raised` ≥ 4.5:1 | `#5c6371` (6.04:1) | using it for most of the page — the gray screen, `craft.md` §1 |
| `text-subtle` | large or non-essential labels, disabled labels, placeholder text. 3:1 tier only | `surface` ≥ 3:1; `surface-sunken` ≥ 3:1 | `#747c8d` (4.19:1) | 13px body copy. 13px is *body* under 1.4.3 and needs 4.5:1 — use `text-muted` |
| `border` | the default 1px boundary: inputs, cards, table rules, dividers | `surface` and `surface-raised` ≥ 3:1 (1.4.11) | `#747c8d` | using it as a text color; assuming it equals `text-subtle` (it coincides here, not always) |
| `border-strong` | emphasised boundary: hover, table outer rule, selected-row edge, brutalist frames | `surface` ≥ 4.5:1 (solved at 3:1+1.5) | `#5c6371` | using it everywhere, so nothing reads as emphasised |
| `accent` | the one actionable color: primary fill, links, selected state | `surface` ≥ 4.5:1 as link text **and** ≥ 3:1 as a fill; `accent-text` ≥ 4.5:1 | `#1560c6` | a second accent; using `accent` on a heading. `accent` means *you can act on this* |
| `accent-hover` | the hover fill for `accent`. One ramp step darker (light) / lighter (dark) | `accent-text` ≥ 4.5:1 | `#154d93` | equal to `accent` (dead control) or three steps away (reads as a different color) |
| `accent-text` | the label drawn on an `accent` fill. Solved as whichever of `#111318`/`#ffffff` wins | `accent` and `accent-hover` ≥ 4.5:1 | `#ffffff` | hard-coding white — fails on a yellow or lime accent |
| `danger` | destructive action, error state, validation failure | `surface` ≥ 4.5:1 | `#bf2432` | used as a fill behind `accent-text` without re-checking that pair |
| `warn` | needs attention, not yet broken: quota at 90%, deprecation, unsaved changes | `surface` ≥ 4.5:1 | `#895902` | a raw yellow. `#eab308` on white is 1.92:1. The generator solves warn to step 600 for this reason |
| `ok` | success, healthy, passing | `surface` ≥ 4.5:1 | `#197230` | a mid-ramp green as text — Tailwind `green-500` `#22c55e` is 2.28:1 on white |
| `info` | neutral informational callout, help, "did you know" | `surface` ≥ 4.5:1 | `#0b62bd` | using `info` where `accent` belongs — `info` is not actionable |
| `focus-ring` | the 2px `outline` on `:focus-visible` | `surface`, `surface-raised`, `surface-sunken` ≥ 3:1 (1.4.11 + 2.4.7) | `#2b78ec` | setting it equal to `accent`, so the ring vanishes on the button it outlines |
| `selection` | the `::selection` wash behind selected text | `text` ≥ 4.5:1 — it carries body text | `#699cf1` | pinning it to `accent-200`. That reads in light mode and is 1.19:1 in dark mode, so selected text disappears exactly while the user is selecting it |

**The focus-ring / accent problem, solved once.** No step of a ramp can hold 3:1 against the
middle of its own ramp, so a ring solved against the accent fill would make every accent
unusable. The fix is `outline-offset: 2px`: a 2px band of `surface` sits between ring and
fill, so `surface` is the ring's adjacent color. That is why `PAIRS` in `tokens.py` checks
`accent` against `surface` at 3:1 — the band is only perceivable if the fill separates from
the page. The offset is load-bearing; deleting it breaks a WCAG conformance claim.
`references/interaction.md` §4.

**Nothing is conveyed by `danger`/`warn`/`ok`/`info` alone** (1.4.1 Use of Color). Each
carries an icon or a word. `references/content.md` owns the copy.

---

## 4. Ramps — ten steps, perceptually even

`RAMP_STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900]`. **Ten**, not nine. Six
families are generated: `accent`, `neutral`, `danger`, `warn`, `ok`, `info`.

**The perceptual-lightness rule.** Steps are placed at fixed *relative luminance* targets,
not at equal hex distances. Equal hex steps cluster contrast in the dark half and waste the
light half; the step you need for 4.5:1 then depends on the hue, which is unusable.

| Step | Target luminance | L\* | vs `#ffffff` | vs `#f7f7f8` | vs `#edeef0` | vs `#0d1117` | vs `#161b22` |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 0.930 | 97 | 1.07 | 1.00 | 1.08 | 17.7 | 16.2 |
| 100 | 0.855 | 94 | 1.16 | 1.08 | 1.00 | 16.3 | 14.9 |
| 200 | 0.700 | 87 | 1.40 | 1.31 | 1.21 | 13.5 | 12.4 |
| 300 | 0.520 | 77 | 1.84 | 1.72 | 1.59 | 10.3 | 9.4 |
| 400 | 0.330 | 64 | 2.76 | 2.58 | 2.38 | 6.9 | 6.3 |
| 500 | 0.200 | 52 | 4.20 | 3.92 | 3.62 | 4.5 | 4.1 |
| 600 | 0.125 | 42 | 6.00 | 5.60 | 5.17 | 3.2 | 2.9 |
| 700 | 0.075 | 33 | 8.40 | 7.85 | 7.24 | 2.3 | 2.1 |
| 800 | 0.040 | 24 | 11.7 | 10.9 | 10.1 | 1.6 | 1.5 |
| 900 | 0.020 | 16 | 15.0 | 14.0 | 12.9 | 1.3 | 1.2 |

Because the target is luminance, these ratios hold **for every hue** within about ±0.15 —
measured across blue, magenta, green, amber, red and grey accents. That is the property that
makes the table below a rule instead of a guess.

**Legal pairings.** Read the row, take the column, obey the verdict.

| Use | On `surface` (`#ffffff`) | On `surface-raised`/`sunken` | On dark `surface` (`#0d1117`) |
|---|---|---|---|
| Body text (< 18.66px, or any weight under 24px) — needs 4.5:1 | **600–900** | **600–900** | **50–500** |
| Large text (≥ 24px, or ≥ 18.66px bold) — needs 3:1 | **500–900** | 600–900 | 50–600 |
| Border, icon, focus ring, chart stroke — needs 3:1 (1.4.11) | **500–900** | 600–900 | 50–600 |
| AAA body (`high-contrast-a11y`) — needs 7:1 | **700–900** | 700–900 | 50–400 |
| Fill behind `accent-text` | 500–900 (re-check the pair) | same | 200–500 |
| Decorative tint, selected wash, hover row, chart band — no requirement | 50–200 | 50–100 | 700–900 |
| **Never** | 50–400 as any text | 50–500 as any text | 600–900 as any text |

`500` is the boundary case and the most common error: 4.20:1 on white **fails** body text
(4.5:1) and **passes** large text and non-text (3:1). Do not use step 500 for 14px copy.

**Why hue drifts across a ramp.** `build_ramp()` rotates hue by ±6° across the range and
pulls saturation down ~35% at both ends. Measured on `#1f6feb`: 223° at step 50 → 216° at
500 → 209° at 900, saturation 0.54 → 0.84 → 0.54. Two consequences, both visible:

- Without the drift, step 50 reads as a flat wash of the accent (a light tint of a
  saturated hue keeps its full chroma and looks like a printing error) and step 900 goes
  muddy-navy. Real pigment and real screens both shift hue with lightness; a ramp that does
  not is the "machine-generated tint stack" look.
- Warming the light end and cooling the dark end makes adjacent steps distinguishable at a
  glance, which is what lets a chart or a heatmap use four steps of one family.

Do not hand-edit a generated ramp to "fix" a step. Change the accent and regenerate.

---

## 5. Dark mode — not an inversion

**`filter: invert()` is never the answer.** It inverts photographs, logos, syntax
highlighting and chart colors along with the chrome, and it produces cyan from red.
`audit_ui.py` flags it. Six rules instead:

| # | Rule | Mechanism / consequence |
|---|---|---|
| 5.1 | **Elevation comes from lightness, not shadow** | A `0 4px 12px rgba(0,0,0,.14)` shadow on a `#0d1117` page is 1.02:1 — physically present, perceptually absent. `tokens.py` therefore emits `"shadow": {"sm":"none", ...}` for every dark set. A raised card is `#161b22` (1.09:1 above the page) plus a `border`. §8 covers the substitution |
| 5.2 | **Pure black is wrong.** Use `#0d1117`–`#111318` | Two reasons, both measurable. (a) `#000000` has luminance 0, so there is no step *below* it — `surface-sunken` becomes impossible and every elevation must go upward, inverting the whole system. (b) On OLED, white text on `#000` produces halation (the glyph edges bloom) and the pixel-level on/off transition causes visible smearing while scrolling. `#0d1117` is L\* 5.0, dark enough to read as black and light enough to sit above `#010409` |
| 5.3 | **Reduce accent saturation** | A fill that held 0.84 saturation on white vibrates against a dark page — the eye cannot fix on the edge. `build_ramp()`'s end-desaturation already delivers this: the dark-mode accent lands at step 300 (saturation 0.79) or 200 (0.72), not 500 (0.84) |
| 5.4 | **Text is never pure white.** Use `#e6edf3` | `#ffffff` on `#0d1117` is 18.9:1; `#e6edf3` is 16.0:1. Both clear AAA twice over, and the 2.9-ratio you give up buys the elimination of halation and of the "glowing text" fatigue reported in long-session reading. There is no accessibility argument for the extra contrast — 16:1 is already 2.3× the AAA requirement |
| 5.5 | **Borders get lighter, not darker** | In light mode a border is darker than its surface; in dark mode it must be *lighter*, which means walking the ramp the other way. `pick_step(..., direction="lighter")` does this. A border that stays at `neutral-700` in dark mode is invisible (1.6:1) and the audit will not catch it because no text is involved |
| 5.6 | **Images and illustrations need dimming** | A photo authored for a white page is 3–4× brighter than its dark surroundings. Apply `filter: brightness(0.85) contrast(1.05)` to photographic content inside a dark theme — but never to logos, avatars, screenshots the user must read, or anything where color accuracy is the content |

**Light → dark mapping, all sixteen tokens** (`swiss-utility`, accent `#1f6feb`, as generated;
the right-hand ratio is against dark `surface`):

| Token | Light | step | Dark | step | dark ratio |
|---|---|---|---|---|---:|
| `surface` | `#ffffff` | literal | `#0d1117` | literal | 1.00 |
| `surface-raised` | `#f7f7f8` | `neutral-50` | `#161b22` | literal | 1.09 ↑ |
| `surface-sunken` | `#edeef0` | `neutral-100` | `#010409` | literal | 1.09 ↓ |
| `text` | `#24272c` | `neutral-900` | `#e6edf3` | literal | 16.02 |
| `text-muted` | `#5c6371` | `neutral-600` | `#959ca8` | `neutral-400` | 6.85 |
| `text-subtle` | `#747c8d` | `neutral-500` | `#747c8d` | `neutral-500` | 4.52 |
| `border` | `#747c8d` | `neutral-500` | `#747c8d` | `neutral-500` | 4.52 |
| `border-strong` | `#5c6371` | `neutral-600` | `#959ca8` | `neutral-400` | 6.85 |
| `accent` | `#1560c6` | `accent-600` | `#a3c0f4` | `accent-300` | 10.28 |
| `accent-hover` | `#154d93` | `accent-700` | `#cddaf7` | `accent-200` | 13.49 |
| `accent-text` | `#ffffff` | literal | `#111318` | literal | — |
| `danger` | `#bf2432` | `danger-600` | `#efafb0` | `danger-300` | 10.30 |
| `warn` | `#895902` | `warn-600` | `#f5d785` | `warn-200` | 13.46 |
| `ok` | `#197230` | `ok-600` | `#54d77f` | `ok-300` | 10.28 |
| `info` | `#0b62bd` | `info-600` | `#9bc2f8` | `info-300` | 10.33 |
| `focus-ring` | `#2b78ec` | `accent-500` | `#2b78ec` | `accent-500` | 4.51 |

Read the shape, not just the values:

- Surfaces are the only tokens that are **literals** in dark mode; everything else is a ramp
  step, so a custom accent still works.
- `text-muted` moves 600 → 400 and `border` moves 500 → 500 (it happens to satisfy both
  directions). The *direction of travel* reverses; the step numbers are not mirrored.
- `accent` and `accent-hover` swap direction: hover gets **darker** in light mode and
  **lighter** in dark mode. A component that hard-codes `hover:bg-accent-700` is wrong in
  exactly one of the two themes, which is why the alias exists.
- `accent-text` flips from `#ffffff` to `#111318`, because the dark-mode accent is a light
  fill. This is the single most-missed dark-mode bug: white label on a pale blue button.
- `focus-ring` is the same in both modes and legitimately so — step 500 is the one step that
  clears 3:1 against white (4.20) *and* against `#0d1117` (4.51).

**Do not author a dark token file by hand.** Run `new --mode dark`. Two commands, and the
contrast is solved for you.

**One caveat the generator does not fix.** The emitted `::selection { background:
var(--accent-200); color: var(--color-text); }` is correct in light mode (10.68:1) and wrong
in dark: `text` `#e6edf3` on `accent-200` `#cbdbf9` is 1.18:1. In a dark theme, override the
selection background to `--accent-800` (9.93:1 against `text`). Check it; do not assume.

---

## 6. Type scale — nine steps

Nine named steps, fixed. Sizes are px in the token file; emit them and reference them as
`rem` for anything body-sized so OS text scaling to 200% works (1.4.4 Resize Text).

| Name | Size | Line-height | Computed | Weight | Where it is used |
|---|---:|---:|---:|---:|---|
| `display` | 48px | 1.1 | 52.8px | 600 | one hero number or marketing headline per page. Never in a dashboard |
| `h1` | 32px | 1.2 | 38.4px | 600 | page title, one per view. Marketing/docs; `h2` is the dashboard equivalent |
| `h2` | 24px | 1.3 | 31.2px | 600 | page title in an app view; top section heading in docs |
| `h3` | 20px | 1.4 | 28px | 600 | section heading, card title in a comfortable layout |
| `h4` | 18px | 1.4 | 25.2px | 600 | subsection, card title, modal title, table group header |
| `body-lg` | 16px | 1.5 | 24px | 400 | body in `comfortable` density: marketing, docs, onboarding, kiosk |
| `body` | 14px | 1.5 | 21px | 400 | body in `default` density: most app UI, form inputs, buttons |
| `body-sm` | 13px | 1.5 | 19.5px | 400 | body in `compact` density: table cells, dense dashboards |
| `caption` | 12px | 1.5 | 18px | 400 | timestamps, counts, help text, axis labels. **Absolute floor** |

Rules that are not negotiable:

- **12px is the floor.** `audit_ui.py` `TOKEN004` fires below it. 10px and 11px are not
  small text, they are unreadable text.
- **Which step is "body" is set by density, not by taste.** `compact` → `body-sm` (13px),
  `default` → `body` (14px), `comfortable` → `body-lg` (16px). This matches
  `DENSITY[*]["base_font"]` exactly. `references/purpose.md` §5 maps archetype → density.
- **Max three sizes in the main content area** (`craft.md` §1 rule 1.3). Chrome and meta
  text do not count. Nine steps exist so that three of them fit the job, not so you use nine.
- **Two weights: 400 and 600.** Never 300, 500 or 700 in the same view.
- There is **no `code` size token.** Code inherits the size of its context and changes only
  the family (`font-family: ui-monospace, SFMono-Regular, Menlo, monospace`) plus
  `font-variant-numeric: tabular-nums`. A separate code size would be a fourth size on the
  screen. Optical caveat: most monospace faces run visually larger than a sans at the same
  px, so inline code inside body text takes `font-size: 0.92em` — a ratio, not a token.

**Line-height gets tighter as size grows.** 1.5 at 12–16px, 1.4 at 18–20px, 1.3 at 24px,
1.2 at 32px, 1.1 at 48px. Mechanism: leading exists to keep the eye from re-reading the same
line, and the risk of that scales with line *length in characters*, not with px. A 48px
headline at 1.5 has a visible gap that reads as two unrelated lines.

**Measure: 45–75 characters per line, target 66.** Not a suggestion — outside that band
reading speed drops measurably. `max-width: 65ch` is the mechanism (Tailwind's `max-w-prose`
is exactly `65ch`). A 1280px container at 16px is roughly 150 characters, twice the maximum;
that is why the container widths in `references/generated-ui-tells.md` A3 are per-archetype.
The measure cap applies to prose, not to table cells or code blocks.

Full pairing, numerals, `font-variant-numeric`, and i18n rules: `references/typography.md`.

---

## 7. Spacing — one 4px scale

```text
0=0  1=4  2=8  3=12  4=16  5=20  6=24  8=32  10=40  12=48  16=64  20=80  24=96
```

The key **is** the step, the value is px. There is no 7, 9, 11, 13, 14, 15, 18, 22. Gaps,
padding, margins and offsets come from this scale and nowhere else. `audit_ui.py`
`TOKEN002` fires on any off-scale px value in a spacing property, with three deliberate
exemptions: `1px` and `3px` (hairlines and optical nudges, `craft.md` §3), `2px` (the focus
ring offset), and `44px` (the touch-target minimum).

The scale never changes with density. Density changes `--row-height`, `--gap-base` and
`--font-size-base` only (§11).

**Situation → token.** Use the table; do not derive.

| Situation | Token | px | Note |
|---|---|---:|---|
| Icon to its label, inside a button or menu item | `2` | 8 | 4 looks collided at 16px icons, 12 breaks the pair |
| Between two icons in a toolbar group | `1` | 4 | groups separated by `3` |
| Label to its input | `1` | 4 | `2` if the label carries help text under it |
| Input to its error/help message | `1` | 4 | the message must read as belonging to the field |
| Field to field, vertical, in a form | `4` | 16 | `5` (20) in `comfortable` |
| Inside a form row, between two side-by-side fields | `3` | 12 | |
| Between items in a list or menu | `0` | 0 | separation is the row's own padding + `border`, not a gap |
| Card / panel padding | `4` | 16 | `3` (12) compact, `6` (24) comfortable |
| Modal / dialog padding | `6` | 24 | header, body, footer each get `6`; `4` at < 640px |
| Table cell horizontal padding | `3` | 12 | `2` (8) compact, `4` (16) comfortable |
| Heading to its first paragraph | `2` | 8 | |
| Paragraph to paragraph | `4` | 16 | |
| Between related groups inside a section | `6` | 24 | |
| Section to section | `8` | 32 | `12` (48) in marketing, `6` (24) compact |
| Major page region to region | `12` | 48 | |
| Marketing hero block, above and below | `20`/`24` | 80/96 | the only place these two steps are used |

**The 2:1 grouping rule.** Space *inside* a group must be at most half the space *around*
it, or the grouping is not readable and you will reach for a divider to fix it. `8` inside,
`24` between is the canonical pair. If inside-space ≥ around-space, the layout is wrong; a
`border` does not repair it.

**Page gutter by breakpoint** (Tailwind defaults: `sm`=640, `md`=768, `lg`=1024, `xl`=1280,
`2xl`=1536):

| Viewport | Gutter | Token | Note |
|---|---:|---|---|
| 320–639px | 16px | `4` | never smaller; 320px is the floor the layout must survive |
| 640–1023px (`sm`, `md`) | 24px | `6` | |
| 1024–1535px (`lg`, `xl`) | 32px | `8` | |
| ≥ 1536px (`2xl`) | 40px | `10` | plus a `max-width` from the archetype, or the measure breaks |

`mobile-consumer` keeps 16px at every width; `kiosk` and `dashboard` override — see
`references/purpose.md`. Grid, rhythm and responsive strategy: `references/layout.md`.

**Touch targets ≥ 44×44px**, which is stricter than WCAG 2.2 AA (2.5.8 Target Size
(Minimum) is 24×24) and matches 2.5.5 AAA and both platform HIGs. A 32px-tall compact button
still needs 44px of *hit area* — extend it with padding or a pseudo-element, not by growing
the visual control.

---

## 8. Radii, borders, shadows, z-index

**Radii — four values, no others.** `audit_ui.py` and `tokens.py validate` both reject a
fifth.

| Token | px | Used for |
|---|---:|---|
| `sm` | 4 | inputs, buttons, table cells, chips, badges — `swiss-utility`, `technical-dense`, `brutalist-clarity`, `dark-console`, `high-contrast-a11y` |
| `md` | 8 | cards, panels, menus, tooltips — `warm-editorial`, `native-platform` |
| `lg` | 12 | cards and modals in `soft-product`, `playful-consumer` |
| `full` | 9999 | pills, avatars, toggle knobs, status dots only |

Nesting rule: an inner radius equals the outer radius minus the gap between them. A 12px
card with 4px of padding around an inner element gives that element 8px, not 12px — equal
radii make the inner corner look like it is bulging out. This is optical, not arithmetic
(`craft.md` §3).

**Borders.** `1px solid var(--color-border)` is the default and covers ~90% of cases. `2px
solid var(--color-border-strong)` is `brutalist-clarity` and `high-contrast-a11y` only.
Never `0.5px` (it disappears on a 1× display). A 1px border added on hover shifts layout —
use `inset 0 0 0 1px` box-shadow or `outline` with `outline-offset: -1px` instead
(`craft.md` §7).

**Shadow ladder — four levels.** `tokens.py` picks one of four families per style system.
`sm`/`md`/`lg`/`xl` and nothing between.

| Level | `minimal` (swiss-utility) | `soft` (warm-editorial, native-platform) | `layered` (soft-product, playful-consumer) | When |
|---|---|---|---|---|
| `sm` | `0 1px 2px rgba(16,22,26,.08)` | `0 1px 3px rgba(16,22,26,.10)` | `0 1px 2px rgba(16,22,26,.10)` | a resting card, a sticky header once it scrolls |
| `md` | `0 2px 4px rgba(16,22,26,.10)` | `0 3px 8px rgba(16,22,26,.12)` | `0 4px 12px rgba(16,22,26,.14)` | dropdown, popover, tooltip, autocomplete list |
| `lg` | `0 4px 8px rgba(16,22,26,.12)` | `0 8px 20px rgba(16,22,26,.14)` | `0 12px 28px rgba(16,22,26,.18)` | modal, dialog, command palette |
| `xl` | `0 8px 16px rgba(16,22,26,.14)` | `0 16px 32px rgba(16,22,26,.16)` | `0 24px 48px rgba(16,22,26,.22)` | full-screen sheet, drag preview. Rare |

`technical-dense`, `brutalist-clarity`, `dark-console` and `high-contrast-a11y` emit
`"none"` for all four and separate with `border` instead. **Max one shadow level visible at
a time** (`craft.md` §1 rule 1.4).

**In dark mode all four are `none`, and that is deliberate.** A shadow works by darkening
what is behind it; on a `#0d1117` page there is nothing left to darken (a `.14` black shadow
over it is a 1.02:1 change). Three replacements, in priority order:

1. **Lightness step.** `surface` `#0d1117` → `surface-raised` `#161b22`. This is the primary
   mechanism and it is why §5.2 forbids pure black.
2. **A 1px `border`.** Cheapest unambiguous edge; required on menus and modals so the
   overlay boundary is findable.
3. **A top hairline** — `box-shadow: inset 0 1px 0 rgba(255,255,255,0.06)` — simulating a
   light source above. Use on modals only; on every card it becomes noise.

Never compensate by making the dark shadow stronger. `0 8px 24px rgba(0,0,0,0.6)` produces a
visible dark halo against a dark page and reads as a rendering artifact.

**Z-index — six layers, no others.** `audit_ui.py` `TOKEN003` rejects anything else.

| Layer | Value | Contents |
|---|---:|---|
| `base` | 0 | normal document flow |
| `raised` | 10 | hover-lifted card, focused input's ring, sticky table column |
| `sticky` | 100 | sticky table header, sticky page header, sticky footer bar |
| `overlay` | 1000 | dropdown, popover, tooltip, select menu, backdrop |
| `modal` | 1100 | dialog, drawer, command palette — above its own backdrop |
| `toast` | 1200 | toast and snackbar. Highest, because it reports on the layer below |

The gaps (10 → 100 → 1000) exist so a third-party widget can be slotted between two layers
without renumbering. If you need a seventh layer, you have a nesting problem: a dropdown
inside a modal uses `overlay` and works, because the modal establishes the stacking context.

---

## 9. Motion tokens

| Token | Duration | Easing | Used for |
|---|---:|---|---|
| `instant` | 0ms | — | state that must feel like a physical switch: checkbox tick, radio, tab selection |
| `fast` | 120ms | `enter` / `exit` | hover, focus ring, button press, color and opacity changes |
| `base` | 180ms | `enter` for open, `exit` for close | dropdown, tooltip, popover, toast, accordion |
| `slow` | 240ms | `enter` / `exit` | modal, drawer, sheet, page-level transition |

Easing is emitted as three tokens, matching the entering/leaving/moving rule:

```css
--ease-enter: cubic-bezier(0, 0, 0.2, 1);    /* ease-out: fast start, settles */
--ease-exit:  cubic-bezier(0.4, 0, 1, 1);    /* ease-in: leaves, accelerating */
--ease-move:  cubic-bezier(0.4, 0, 0.2, 1);  /* ease-in-out: repositioning */
```

**Nothing over 300ms.** `tokens.py validate` exits 1 on a duration above it and
`audit_ui.py` `MOTION002` flags it in CSS. Entering uses `--ease-enter`, leaving uses
`--ease-exit`, an element moving from A to B uses `--ease-move`. Linear is for progress
indicators and nothing else.

**What is safe to animate.**

| Tier | Properties | Cost | Verdict |
|---|---|---|---|
| Compositor only | `transform` (translate/scale/rotate), `opacity` | no layout, no paint | **Default.** Animate these |
| Paint only | `background-color`, `color`, `border-color`, `box-shadow`, `outline-color`, `filter` | repaint, no reflow | Fine on a small element for ≤ 120ms — this is how hover states work. Not on a full-page background |
| Layout | `width`, `height`, `top`/`left`/`right`/`bottom`, `margin`, `padding`, `font-size`, `border-width`, `gap` | reflow every frame, cascades to siblings | **Never animate.** `audit_ui.py` `MOTION003` |

Consequences you must apply, not just know:

- Never `transition: all`. It silently animates layout properties as they change and it
  animates properties added later. Name them: `transition: background-color 120ms
  var(--ease-enter), border-color 120ms var(--ease-enter);`
- A panel that "grows" animates `transform: scaleY()` plus `opacity`, or `max-height` with
  the acknowledgement that `max-height` is a layout property and is only acceptable because
  the element is alone in its container.
- Reduced motion **collapses durations to 0ms, it does not delete transitions**. The emitted
  CSS sets `--duration-fast/base/slow: 0ms` inside `@media (prefers-reduced-motion:
  reduce)`, so the state change still happens instantly and remains perceivable. Deleting
  the rule instead makes some components fail to update at all.

Full easing rationale, choreography, and the reduced-motion matrix: `references/motion.md`.

---

## 10. The JSON format

Ten top-level keys, all required. This is the complete, valid, minimal example — it passes
`validate` (0 problems) and `contrast` (20/20 pairs) as written. Two ramp families are shown;
a real file from `new` has six (`accent`, `neutral`, `danger`, `warn`, `ok`, `info`) and any
family referenced by a semantic token must be present.

```json
{
  "meta": {
    "style": "swiss-utility",
    "mode": "light",
    "density": "default",
    "accent_source": "#1f6feb",
    "contrast_target": "AA",
    "generator": "ui-designer/scripts/tokens.py",
    "note": "grid-disciplined, borders over shadows, one accent"
  },
  "ramps": {
    "accent":  {"50":"#f5f7fc","100":"#e9eefa","200":"#cddaf7","300":"#a3c0f4","400":"#699cf1",
                "500":"#2b78ec","600":"#1560c6","700":"#154d93","800":"#143964","900":"#12283d"},
    "neutral": {"50":"#f7f7f8","100":"#edeef0","200":"#d8dadf","300":"#bbbfc7","400":"#959ca8",
                "500":"#747c8d","600":"#5c6371","700":"#484d58","800":"#363a42","900":"#24272c"}
  },
  "semantic": {
    "surface": "#ffffff", "surface-raised": "#f7f7f8", "surface-sunken": "#edeef0",
    "text": "#24272c", "text-muted": "#5c6371", "text-subtle": "#747c8d",
    "border": "#747c8d", "border-strong": "#5c6371",
    "accent": "#1560c6", "accent-hover": "#154d93", "accent-text": "#ffffff",
    "danger": "#bf2432", "warn": "#895902", "ok": "#197230", "info": "#0b62bd",
    "focus-ring": "#2b78ec"
  },
  "type": {
    "caption": {"size": 12, "line_height": 1.5, "weight": 400},
    "body-sm": {"size": 13, "line_height": 1.5, "weight": 400},
    "body":    {"size": 14, "line_height": 1.5, "weight": 400},
    "body-lg": {"size": 16, "line_height": 1.5, "weight": 400},
    "h4": {"size": 18, "line_height": 1.4, "weight": 600},
    "h3": {"size": 20, "line_height": 1.4, "weight": 600},
    "h2": {"size": 24, "line_height": 1.3, "weight": 600},
    "h1": {"size": 32, "line_height": 1.2, "weight": 600},
    "display": {"size": 48, "line_height": 1.1, "weight": 600}
  },
  "space": {"0":0,"1":4,"2":8,"3":12,"4":16,"5":20,"6":24,
            "8":32,"10":40,"12":48,"16":64,"20":80,"24":96},
  "radius": {"sm": 4, "md": 8, "lg": 12, "full": 9999},
  "motion": {
    "duration": {"instant": 0, "fast": 120, "base": 180, "slow": 240},
    "easing": {"enter": "cubic-bezier(0, 0, 0.2, 1)",
               "exit":  "cubic-bezier(0.4, 0, 1, 1)",
               "move":  "cubic-bezier(0.4, 0, 0.2, 1)"}
  },
  "z": {"base": 0, "raised": 10, "sticky": 100, "overlay": 1000, "modal": 1100, "toast": 1200},
  "density": {"row": 40, "base_font": 14, "gap": 12},
  "shadow": {"sm": "0 1px 2px rgba(16,22,26,0.08)", "md": "0 2px 4px rgba(16,22,26,0.10)",
             "lg": "0 4px 8px rgba(16,22,26,0.12)", "xl": "0 8px 16px rgba(16,22,26,0.14)"}
}
```

Contract details `validate` enforces, so getting them wrong is an `exit 1` not a surprise:

| Key | Rule |
|---|---|
| `meta.style` | one of the nine systems, spelled exactly. `"Swiss-Utility"` fails |
| `meta.mode` | `"light"` or `"dark"`. Nothing else |
| `meta.contrast_target` | `"AA"` or `"AAA"`. `"AAA"` raises body pairs to 7:1 and leaves non-text at 3:1, because 1.4.11 has no AAA level |
| `ramps.*` | every one of the ten steps present. Keys may be JSON strings (`"500"`) or ints; the script accepts both, JSON round-trips make them strings |
| `semantic` | exactly the sixteen names. A missing one **or an extra one** is a problem |
| all colors | `#rrggbb` or `#rgb`. Named colors, `rgb()` and `hsl()` are rejected on purpose — a token file must be unambiguous |
| `space.*` | every value a multiple of 4 (or 0) |
| `radius` | keys only `sm`/`md`/`lg`/`full` |
| `motion.duration.*` | nothing above 300 |

Location convention: `assets/tokens/<style>-<mode>.json`, one file per style system and mode.

---

## 11. Theming — style, density and accent, all at runtime

One mechanism handles all three: **CSS custom properties declared on `:root`, switched by
data attributes.** No rebuild, no second stylesheet load, no flash of the wrong theme if the
attribute is set before first paint.

```css
/* 1. Light is the baseline. Semantic aliases point at ramp steps, never at hex. */
:root {
  color-scheme: light;                     /* native scrollbars, caret, form controls */
  --accent-200:#cddaf7; --accent-300:#a3c0f4; --accent-500:#2b78ec;
  --accent-600:#1560c6; --accent-700:#154d93;
  --color-surface:#ffffff; --color-text:#24272c; --color-focus-ring:var(--accent-500);
  --color-accent:var(--accent-600); --color-accent-hover:var(--accent-700);
  --color-accent-text:#ffffff;
  --row-height:40px; --gap-base:12px; --font-size-base:14px;   /* density only */
}
/* 2. Mode. Same names, different values. The `:not()` is what lets an explicit
      user choice of light survive an OS preference for dark — not specificity;
      both selectors compute to the same specificity. */
:root[data-theme="dark"] { color-scheme: dark;
  --color-surface:#0d1117; --color-text:#e6edf3;
  --color-accent:var(--accent-300); --color-accent-hover:var(--accent-200);
  --color-accent-text:#111318;                       /* flips — see section 5 */
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { /* identical declarations to the block above */ }
}
/* 3. Density. Only these three; the 4px scale never moves. */
:root[data-density="compact"]     { --row-height:32px; --gap-base:8px;  --font-size-base:13px; }
:root[data-density="comfortable"] { --row-height:48px; --gap-base:16px; --font-size-base:16px; }
```

- **Switch style system:** load a different emitted file. A style system changes the neutral
  hue, the radius family, the shadow family and the density default — that is a different
  token *set*, not an override. Emit each into `tokens-<style>-<mode>.css` and swap the
  `<link>`. Do not attempt to express nine style systems as attribute overrides on one file.
- **Switch mode:** `document.documentElement.dataset.theme = 'dark' | 'light'`; delete the
  key to fall back to the OS. The dark declarations appear twice (once under the attribute,
  once under the media query) — that duplication is *generated* by running `new --mode dark`
  and `emit`, not hand-maintained. Set the attribute in a blocking inline `<script>` in
  `<head>` or the page paints light first.
- **Switch density:** `dataset.density`. Only `--row-height`, `--gap-base` and
  `--font-size-base` move. If a density switch changes your card padding, a component is
  reading `--gap-base` where it should read `--space-4`, or vice versa.
- **User accent override:** set the *ramp steps*, not the semantic aliases, and everything
  downstream follows because the aliases are `var()` references:

```js
// The five steps the aliases depend on. Regenerate them with
// `python scripts/tokens.py ramp --accent "<hex>"` and ship the result —
// do not interpolate a ramp in the browser.
for (const [step, hex] of Object.entries(ramp)) {
  document.documentElement.style.setProperty(`--accent-${step}`, hex);
}
```

**A user-supplied hex is not accepted as-is.** Run it through
`tokens.py new --accent "<hex>"`; the generator solves `accent` to whichever step clears
4.5:1, which is why every accent from `#000000` to `#ffff00` lands on step 600 in light mode
and passes. Offering a free color picker with no ramp regeneration is how a product ships a
2:1 primary button.

React/Tailwind wiring — the emitted config maps every Tailwind color to `var(--color-*)`,
which is what makes the runtime switch work: `references/react-tailwind.md`. Zero-build path:
`references/html-css.md`.

---

## 12. How to verify

Two commands. Both are Gate 4. Run them; do not reason about whether they would pass.

```bash
python scripts/tokens.py validate --tokens assets/tokens/app.json
python scripts/tokens.py contrast --tokens assets/tokens/app.json
```

| Exit | Meaning | What to do |
|---|---|---|
| `0` | 20/20 pairs pass, shape is legal | proceed to `emit` |
| `1` | a contrast pair failed, or `validate` found a shape problem | fix the token file. See below |
| `2` | usage error, missing file, or malformed JSON | fix the path or the JSON |

**Read the failing line, not the summary.** Output is
`FAIL  <fg>  on <bg>  <ratio>:1  need <target>  <label>`. The label names the real-world
situation, e.g. `label on a hovered accent button` — that is the pixel a user will be looking
at when they cannot read it.

**A failing pair is fixed in the token file. Never in a component.** The three legal fixes,
in order:

1. Move the foreground one ramp step darker (light mode) or lighter (dark mode). `accent-600`
   → `accent-700`. This fixes ~90% of failures and costs nothing.
2. Move the surface: `surface-sunken` `#edeef0` → `#f2f3f5` buys ~0.4 of ratio.
3. Change the accent hue and regenerate. A near-yellow accent genuinely cannot make a
   readable link at step 500; the generator will solve it, but if the result is too dark to
   read as the brand color, the brand color is the constraint that has to move.

Three fixes that are **not** legal, and what each one actually does:

- Lowering the target, or adding an exception to `PAIRS`. The ratio is arithmetic from the
  1.4.3 formula; editing the threshold changes the report, not the screen.
- Setting the color inline in the component to something that "looks fine". The next theme
  or mode breaks it and no script can see it (`audit_ui.py` `TOKEN001` will fire, correctly).
- Bumping the text to 24px so the 3:1 large-text tier applies. That is legal *only if the
  text was always going to be 24px*. Resizing content to dodge a contrast check is how a
  dashboard ends up with 24px table labels.

Then, before shipping:

```bash
python scripts/tokens.py emit --tokens assets/tokens/app.json --format css --out src/tokens.css
python scripts/audit_ui.py src/
```

Four behaviours of the CLI that will otherwise mislead you:

- **`new` writes the file even when contrast fails**, then exits 1. A written file is not a
  passing file — read the exit code.
- **`emit` is not a gate.** It refuses an *invalid* file (exit 1) but happily emits a
  contrast-*failing* valid one (exit 0). Run `contrast` yourself.
- **`contrast --pair FG BG` exits 0 at 3:1**, not 4.5:1, because a pair may legitimately be a
  border or a large heading. It prints a PASS/FAIL line per tier — read the `body text
  (4.5:1)` line, not the exit code, when you are checking body text.
- **`--strict`** additionally requires every ramp step 600–900 to clear 4.5:1 on white. Use
  it when ramp steps are being used as text directly, e.g. in a chart legend.

`python scripts/tokens.py self-test` runs 157 cases including "every one of the nine style
systems passes its own contrast gate in both modes". If that fails, the generator is broken
and no token file produced from it can be trusted.
