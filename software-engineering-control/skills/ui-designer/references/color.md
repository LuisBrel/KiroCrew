# Color — perception, semantics, contrast

This file owns *how a color is chosen and why it is legible*: ramp construction from one
accent, neutral temperature, the five status roles, the WCAG arithmetic and the full pair
list, colorblind safety, data palettes, alpha, and selection/highlight colors. It loads in
Mode B alongside `references/tokens.md` and in Modes C/D/E/F when a color is questioned.
`references/tokens.md` owns the token *names*, the emitted values, and dark mode — do not
restate those here; look them up there.

---

## 1. Building a ramp from one accent, by hand

`scripts/tokens.py ramp --accent "<hex>"` does this for you and you should use it. This
section is what the script does, so you can predict its output and read a ramp critically.

Ten steps: `50 100 200 300 400 500 600 700 800 900`. Four moves, in this order.

**Step 1 — read the accent as HSL.** Keep hue `h` and saturation `s`. Throw the lightness
away; it is the one thing a ramp overrides.

**Step 2 — place lightness on a perceptual curve, not a linear one.** These are the HSL
lightness values the generator actually lands on for `#1f6feb`. They are the defaults.

| Step | HSL L | Sat multiplier | Hue offset | Reads as |
|---:|---:|---:|---:|---|
| 50 | 97% | ×0.65 | +6° | barely-tinted wash |
| 100 | 95% | ×0.75 | +4.6° | selected-row fill |
| 200 | 89% | ×0.86 | +3.2° | selection background, chart band |
| 300 | 80% | ×0.94 | +1.7° | dark-mode accent text |
| 400 | 68% | ×0.99 | +0.3° | dark-mode fill |
| 500 | 55% | ×1.00 | −1.1° | the pure hue; focus ring |
| 600 | 43% | ×0.96 | −2.5° | light-mode accent fill and link |
| 700 | 33% | ×0.89 | −4.0° | light-mode hover |
| 800 | 24% | ×0.80 | −5.4° | dark-mode selection background |
| 900 | 15% | ×0.65 | −6° | near-ink |

Lightness steps are 2 → 6 → 9 → 12 → 13 → 12 → 10 → 9 → 9 points. **Non-uniform on purpose.**
The eye discriminates lightness best in the midtones, so the midtones get the widest steps
and the ends get narrow ones; a uniform 9-point step makes 50/100/200 look like one color and
700/800/900 look like three shades of black.

**Step 3 — reduce saturation at both ends.** Multiplier `1 − 0.35·e²`, where `e` is the
distance from step 500 normalized to 1 at either end. Measured on `#1f6feb`: 0.54 at step 50,
0.84 at 500, 0.54 at 900. Skipping this is the single most recognizable machine-generated
ramp tell — a light tint that keeps full chroma reads as a printing error, and a dark step
that keeps full chroma goes muddy navy.

**Step 4 — drift hue ±6°: warm at the light end, cool at the dark end.** For a blue accent
that is 223° at step 50 → 216° at 500 → 209° at 900. Pigment and phosphor both shift hue with
lightness; a ramp with a single fixed hue looks synthetic and, worse, its adjacent steps are
hard to tell apart — which is exactly what a heatmap using four steps of one family needs.

```text
WRONG   #1f6feb → lighten/darken by fixed 10% HSL lightness, hue and sat locked
        50:#e9f0fd 100:#d3e2fc ... 500:#1f6feb ... 900:#04173a
RIGHT   the four moves above
```
*Diagnosis: WRONG has three defects. Contrast against white clusters — steps 600–900 all sit
above 8:1 while 100–400 all sit under 3:1, so there is no step for large text. Step 50 keeps
sat 0.84 and looks like a blue screen tint rather than a neutral wash. And which step gives
you 4.5:1 changes with hue, so a yellow accent and a blue accent need different step numbers
for the same job — the ramp stops being a contract.*

**Never hand-edit one step of a generated ramp.** A ramp is a curve; patching one value puts
a kink in it that is visible in any chart or heatmap using three consecutive steps. Change the
accent and regenerate.

---

## 2. Neutral temperature — three options, no fourth

The neutral ramp carries almost every pixel on the screen, so its temperature is the loudest
quiet decision in the system. Exactly three choices. Hue and saturation are the generator's
`neutral_hue` / `neutral_sat` inputs.

| Temperature | Hue | Sat | Step 500 | Reads as | Style systems |
|---|---:|---:|---|---|---|
| **Pure** | 0° | 0.00 | `#7c7c7c` | mechanical, uninflected, printer's gray | `brutalist-clarity`, `high-contrast-a11y` |
| **Cool** | 210–250° | 0.04–0.14 | `#747c8d` | software, screen-native, precise | `swiss-utility` 220/0.10 · `technical-dense` 215/0.06 · `native-platform` 210/0.04 · `dark-console` 220/0.14 · `soft-product` 240/0.08 · `playful-consumer` 250/0.07 |
| **Warm** | 30–45° | 0.06–0.10 | `#837a6e` | paper, print, ink | `warm-editorial` 35/0.09 |

Three rules:

1. **Saturation stays under 0.15.** At 0.20 the "neutral" is a color and it fights the accent.
   `dark-console`'s 0.14 is the ceiling and it is deliberate — a slightly blue gray is what a
   terminal looks like.
2. **One temperature per interface.** A warm gray card on a cool gray page looks like two
   products stapled together, and the visible symptom is that the card looks dirty rather
   than warm. This is the most common "it looks muddy" cause.
3. **Match the neutral to the accent's temperature, or go pure.** A warm neutral (35°) under a
   cyan accent (196°) reads as a mistake; either move the neutral to 210° or set sat 0.00.

---

## 3. Semantic color — five roles

`accent` plus four status roles. That is the whole set. A sixth status color is not a color
problem, it is a taxonomy problem.

| Role | Hue range | Generator seed | Means | Never used for |
|---|---|---|---|---|
| `accent` | any | user's hex | **you can act on this**: primary fill, link, selected | headings, decoration, a second brand color |
| `danger` | 350–10° | `#d1242f` (356°) | destructive, failed, invalid | "important", emphasis, a red brand accent |
| `warn` | 35–50° | `#9a6700` (40°) | needs attention, not yet broken | errors — an error is `danger` |
| `ok` | 130–150° | `#1a7f37` (137°) | succeeded, healthy, passing | a green brand accent, "go" buttons |
| `info` | 200–220° | `#0969da` (212°) | neutral notice, help, tip | anything clickable — `info` is **not** actionable |

**The accent/danger collision rule.** If the accent's hue is within **30° of 0/360°**, the
primary button and the delete button are the same color and users will misfire. Two legal
resolutions, and you must state which you used:

- Move the accent hue at least 30° away — a red brand at 356° becomes a `#c2410c`-family
  orange at 24° for UI purposes, with the true brand red reserved for the logo and marketing.
- Keep the red accent and **restyle destructive actions by form, not hue**: `danger` actions
  become outlined with `border-strong` + `danger` text on `surface`, never a filled button,
  so filled-red always means "primary" and outlined-red always means "destructive".

The same 30° test applies to `accent` vs `info` (they collide constantly, both being blue) —
resolve it by never using `info` as a fill, only as a left border plus an icon on a tinted
panel.

**Status is never hue alone (1.4.1 Use of Color, level A).** Every status carries **an icon
and a word**, always both.

```html
<!-- WRONG: a red dot. Invisible to ~8% of men, and to anyone printing this. -->
<span class="h-2 w-2 rounded-full bg-danger"></span> api-gateway

<!-- RIGHT -->
<span class="inline-flex items-center gap-2 text-danger">
  <svg aria-hidden="true" width="14" height="14"><!-- filled triangle --></svg>
  Failed
</span>
<span class="text-text">api-gateway</span>
```
*Diagnosis: WRONG encodes the entire message in one hue at 8×8px. Shape differs per status
too — triangle for `warn`, octagon or filled circle-x for `danger`, check for `ok`, "i" in a
circle for `info` — so the icon works in grayscale. Copy rules: `references/content.md`.*

---

## 4. Contrast, practically

**The numbers, with criterion numbers.** AA is the bar for every desk output.

| Content | Ratio | Criterion |
|---|---:|---|
| Body text — under 24px, or under 18.66px at any weight | **4.5:1** | 1.4.3 Contrast (Minimum), AA |
| Large text — ≥ 24px, or ≥ 18.66px bold | **3:1** | 1.4.3, AA |
| Body text, enhanced | 7:1 | 1.4.6 Contrast (Enhanced), AAA — `high-contrast-a11y` only |
| Large text, enhanced | 4.5:1 | 1.4.6, AAA |
| Icons, borders, control boundaries, chart strokes, focus rings | **3:1** | 1.4.11 Non-text Contrast, AA |
| Focus indicator must exist and be visible | no ratio stated | 2.4.7 Focus Visible, AA (the 3:1 comes from 1.4.11) |
| Focus indicator ≥ 2px thick and ≥ 3:1 against adjacent colors | 3:1 | 2.4.13 Focus Appearance, AAA — the desk's emitted ring meets it |
| Disabled controls | **exempt** from 1.4.3 and 1.4.11 | 1.4.3, 1.4.11 — see the warning below |

**Relative luminance, in one paragraph.** Take each of the three 8-bit sRGB channels and
divide by 255 to get `c` in 0–1. Linearize it: if `c ≤ 0.04045`, use `c / 12.92`; otherwise
use `((c + 0.055) / 1.055) ^ 2.4`. Weight the three linear values `L = 0.2126·R + 0.7152·G +
0.0722·B` — green dominates because human luminance sensitivity peaks near 555nm, which is
why a mid green and a mid blue of the same HSL lightness have wildly different contrast.
Contrast ratio is `(L_lighter + 0.05) / (L_darker + 0.05)`, so it ranges 1:1 to 21:1 and is
symmetric — order of arguments never matters. (WCAG's published text writes the threshold as
0.03928 rather than the sRGB spec's 0.04045; the two disagree only for channel values ≤ 10 and
never move a pair across a threshold.) This is a **luminance** formula, not a perceptual one:
it ignores hue entirely, so two colors at 4.6:1 can differ hugely in how readable they feel.
Passing is the floor, not the goal.

**Every pair that must be checked.** `scripts/tokens.py contrast` checks the 20 token pairs
listed in its `PAIRS` table and exits 1 on a failure. The pairs it *cannot* see are the ones
built inside components — check these by hand, every time.

| # | Pair | Target | Why it is missed |
|---|---|---:|---|
| 1 | `text` / `text-muted` on each of `surface`, `surface-raised`, `surface-sunken` | 4.5 | only `surface` gets checked by eye |
| 2 | `text-subtle` on `surface-sunken` | 3.0 | a sunken well is the darkest light background |
| 3 | **placeholder text** on the input's fill | 4.5 | placeholders are treated as decoration; they are text |
| 4 | **disabled label** on the disabled fill | see below | assumed exempt |
| 5 | `accent-text` on `accent` **and** on `accent-hover` | 4.5 | hover is never checked |
| 6 | text on a **hover row wash** (`neutral-100`) and a **selected row wash** (`accent-100`) | 4.5 | the wash changes the background under existing text |
| 7 | `accent` link text sitting **inside** a tinted callout, not on `surface` | 4.5 | `#1560c6` on `#cddaf7` is 4.25 — it fails |
| 8 | `border` on `surface` **and** on `surface-raised` **and** on `surface-sunken` | 3.0 | a border that passes on white fails on a card |
| 9 | `focus-ring` against `surface`, `surface-raised`, `surface-sunken` — its three possible neighbors | 3.0 | only the page is tested |
| 10 | `focus-ring` vs the fill it surrounds, **or** proof of `outline-offset` | 3.0 | see the offset note below |
| 11 | a `danger` fill under white text, and `danger` text on a `danger-50` panel | 4.5 | the panel tint is added later |
| 12 | chart series color vs the plot background, and vs its neighbor series | 3.0 | charts skip the audit entirely |
| 13 | text over an image or gradient, at its **lightest** and **darkest** pixel | 4.5 | measured at one spot |
| 14 | every pair above **again in dark mode** | same | dark is assumed to be free |

**The disabled trap.** 1.4.3 exempts "inactive user interface components", so a 2.6:1 disabled
label is technically conformant. It is still a defect: users cannot tell a disabled control
from a broken one, and low-vision users cannot read the label to learn *what* is unavailable.
**Desk rule: disabled text ≥ 3:1.** Use `neutral-600` on `surface-sunken` (5.20:1), not
`neutral-400` on `surface-raised` (2.58:1). Signal disabled with `cursor: not-allowed`,
`aria-disabled`, a flat fill, and no hover response — not by fading the text into the page.

**The focus-ring offset is load-bearing.** No step of a ramp holds 3:1 against the middle of
its own ramp: `focus-ring` `#2b78ec` on `accent` `#1560c6` is **1.42:1**. The emitted style —
`outline: 2px solid var(--color-focus-ring); outline-offset: 2px` on `:focus-visible` — puts a
2px band of `surface` between ring and fill, making `surface` the adjacent color. Delete the
offset and the conformance claim is false, not merely uglier.

**Five near-misses, with the fix.** All measured.

| Near-miss | Actual | Verdict | Fix |
|---|---:|---|---|
| `#6b7280` (Tailwind `gray-500`) as 14px body on white | 4.83 | passes on `#ffffff`, **fails at 4.16 on `surface-sunken`** | `text-muted` `#5c6371` — 6.04 on white, 5.20 on sunken |
| `focus-ring` step 500 `#2b78ec` on white | 4.20 | passes 3:1 as a ring, **fails 4.5:1 as text** | never use step 500 for text; step 600+ |
| `#22c55e` (`green-500`) as "Healthy" text | 2.28 | fails everything | `ok` `#197230` (6.02) — mid greens have high luminance, so they always fail |
| `#eab308` (raw yellow) as `warn` text | 1.92 | fails by 2.3× | `warn` `#895902` (6.01). Yellow can never be text on white; it goes to step 600 |
| `#9ca3af` placeholder on white | 2.54 | fails; and it is *text* | `text-muted`. If it looks too heavy, the field needs a label, not a fainter placeholder |

Run the gate rather than reasoning about it:
`python scripts/tokens.py contrast --tokens assets/tokens/<theme>.json` (exit 0 required).
A failing pair is fixed **in the token file** — move the foreground one ramp step, or move the
surface. Never inline a "looks fine" hex in a component; `audit_ui.py` `TOKEN001` fires and it
is right to.

---

## 5. Colorblind safety

| Type | Missing/shifted | Prevalence | Confuses |
|---|---|---|---|
| **Deuteranomaly / deuteranopia** | green cones | ~6% of men, ~0.4% of women | red↔green, green↔brown, blue↔purple |
| **Protanomaly / protanopia** | red cones | ~2% of men, ~0.03% of women | red↔green plus red darkens dramatically |
| **Tritanopia** | blue cones | < 0.01% of all | blue↔green, yellow↔pink, yellow↔white |

Red-green types together are **~8% of men and ~0.5% of women** — in any product with 1000 male
users, roughly 80 cannot use hue-coded red/green.

**Pairs to avoid as the only difference:** red/green, green/brown, green/gray, blue/purple,
light green/yellow, pink/gray, cyan/light gray, and any two colors within 30° of hue at the
same lightness.

**How to test, in 15 seconds, with no plugin.** Screenshot the screen and apply
`filter: grayscale(1)` to the whole page in devtools, or view the PNG in any grayscale
preview. **If two things that mean different things now look the same, the encoding is
broken** — grayscale is a strictly harsher test than any dichromat simulation, so passing it
means passing all three types. Then check the lightness numbers: two categories whose CIE L\*
differ by less than 15 will always be confusable for someone.

**Four redundant encodings, in order of preference.**

1. **Text.** A word next to the mark. "Failed", "3 of 4 healthy". Always available, always
   correct, never needs a legend.
2. **Shape or icon.** Triangle/octagon/check/circled-i for status; circle/square/triangle/
   diamond markers on a line chart; direction arrows for deltas (▲/▼ plus a sign).
3. **Lightness.** Vary L\* by ≥ 15 between categories, which is what makes the palette in §6
   survive grayscale. Weakest-looking, but it costs nothing.
4. **Position, texture or weight.** Direct labels at the end of each line instead of a legend;
   a hatched fill for "projected"; `font-weight: 600` for the selected item.

```jsx
// WRONG — hue is the whole message, twice
<td className={pct > 0 ? "text-ok" : "text-danger"}>{pct}%</td>

// RIGHT — sign + arrow + color; readable in grayscale and when read aloud
<td className={pct > 0 ? "text-ok" : "text-danger"}>
  <span aria-hidden="true">{pct > 0 ? "▲" : "▼"}</span>
  {pct > 0 ? "+" : "−"}{Math.abs(pct)}%
</td>
```
*Diagnosis: WRONG loses the entire signal in grayscale and a screen reader announces "3%" for
both a gain and a loss. RIGHT keeps color as the fast path and the glyph plus sign as the
guarantee. Note the explicit minus sign U+2212, not a hyphen — it aligns with the plus.*

---

## 6. Color in data display

Chart marks are non-text: **3:1 against the plot background** (1.4.11), and each series
distinguishable from its neighbors. See also `references/data-display.md` for form choice.

**Categorical, 8 colors, ordered.** Use the first *n*; the order is the fill order, so a
2-series chart gets blue and red, a 5-series chart gets the first five. Verified: every color
≥ 4.36:1 on `#ffffff`, and the worst pairwise separation under simulated deuteranopia,
protanopia and tritanopia is ΔE 11.2 (≥ 10 is the desk floor).

```text
LIGHT (on #ffffff)
1 #1c66e6  blue      5.13:1   L* 46
2 #de3d31  red       4.36:1   L* 51
3 #0d4c2b  green    10.07:1   L* 28
4 #b12a7f  magenta   5.99:1   L* 42
5 #77610a  olive     6.00:1   L* 42
6 #12607d  teal      7.01:1   L* 38
7 #945fd0  purple    4.37:1   L* 51
8 #653708  brown     9.98:1   L* 28

DARK (on #0d1117) — a separate palette, not the light one lightened
1 #7daafc  8.14:1   2 #fa534a  5.77:1   3 #00b35a  6.85:1   4 #d368b0  5.75:1
5 #97800c  4.87:1   6 #85d2ee 11.22:1   7 #b16ef3  5.76:1   8 #f5bb89 11.13:1
```

*Why two palettes:* lightening each light color to clear 3:1 on a dark page washes the chroma
out and collapses separation to ΔE 1.4 — three of the eight become indistinguishable beiges.
The dark set re-picks saturation per hue at the new lightness.

**Above 8 categories, stop using color.** Nine or more legend entries cannot be matched to
marks. Options: group the tail into "Other", switch to small multiples, sort and direct-label,
or switch to a form that does not need categorical color (a sorted bar chart needs one).

**Sequential — one hue, six steps, light→dark = low→high.** Use ramp steps
`100 200 300 400 500 600` of any one family. Six is the maximum a reader can match to a
legend; use 4 for a choropleth. Never rainbow: rainbow scales are not monotonic in luminance,
so readers invent boundaries at the yellow band that are not in the data.

**Diverging — two hues meeting at a neutral midpoint, 7 steps.**

```text
#8c2d1c  #c1663f  #e5b596  #f2f2f2  #9dc0d8  #3f7fa8  #12496b
   low  ←──────────  neutral midpoint  ──────────→  high
```
Adjacent steps differ by 1.65–2.28× in luminance, so the sequence survives grayscale. Use a
warm/cool pair (orange↔blue, as above) rather than red↔green.

**The zero point rule.** A diverging scale is correct **only when the midpoint is a real,
meaningful zero** — profit vs loss, above vs below target, change vs a baseline. If the data
has no natural zero (population, revenue, latency), a diverging scale invents a boundary and
readers will believe it. Two hard consequences: the midpoint color must sit at the data value
0, not at the median of the range; and the two arms must span the same distance, so
−20…+60 either clips to ±20 or extends to ±60 — never −20…+60 with the neutral at +20.

---

## 7. Transparency

Alpha is correct for exactly three things and is a bug everywhere else.

| Correct | Value | Why |
|---|---|---|
| Modal / drawer backdrop | `rgba(0,0,0,0.5)` light, `rgba(0,0,0,0.65)` dark | the content behind is *meant* to be dimmed and unreadable |
| Hover/press wash on a neutral row | `rgba(0,0,0,0.04)` / `0.07` light; `rgba(255,255,255,0.06)` / `0.10` dark | must sit over unknown row backgrounds (striped, selected, warning) and compose correctly |
| Dark-mode top hairline on a modal | `inset 0 1px 0 rgba(255,255,255,0.06)` | simulates a light source; replaces the shadow that dark mode cannot use |

Everything else takes an opaque token, because **contrast against an alpha color is
unknowable**: the effective color depends on what is behind it, so no script can check it and
no ratio you compute is a fact.

```css
/* WRONG */
.meta      { color: rgba(36,39,44,0.6); }        /* "muted" via alpha */
.card      { border: 1px solid rgba(0,0,0,0.1); }
.badge     { background: rgba(31,111,235,0.15); color: var(--color-accent); }

/* RIGHT */
.meta      { color: var(--color-text-muted); }
.card      { border: 1px solid var(--color-border); }
.badge     { background: var(--accent-100); color: var(--color-accent); }
```
*Diagnosis: `rgba(36,39,44,0.6)` is 3.1:1 over white and **1.6:1 over `surface-sunken`** — the
same declaration passes in one place and fails in another, and `tokens.py contrast` cannot see
either. `rgba(0,0,0,0.1)` is 1.2:1 on white: an invisible border, and invisible in dark mode
too since black over near-black is nothing. The badge tint is unpredictable the moment the row
is hovered or striped. `--accent-100` is opaque, checked, and one token lookup.*

Three more rules: never put alpha on `text`, `border`, `focus-ring`, or any chart mark; never
use `opacity` on a container to fade text, because it fades the border and background with it
and compounds when nested; and if a translucent surface is genuinely required (a sticky header
over scrolling content), use `background: var(--color-surface)` at full opacity plus a
`border-bottom` — `backdrop-filter: blur()` is not supported everywhere and produces
unverifiable text contrast where it is.

---

## 8. Selection, highlight and caret — the forgotten four

These are default browser colors until you set them, and the browser default is the OS accent
color, which no one checked against your surfaces.

| Thing | Light | Dark | Requirement |
|---|---|---|---|
| `::selection` | `background: var(--accent-200)`, `color: var(--color-text)` | `background: var(--accent-800)`, `color: var(--color-text)` | selected text is still text: **4.5:1**. Light measures 10.68:1; dark measures 9.88:1 |
| Search-hit highlight (`<mark>`) | `background: var(--warn-200)` (`#f5d785`), `color: var(--color-text)` | `background: #5a3a01`, `color: var(--color-text)` | **4.5:1** for the text, **and 3:1 between the highlight fill and the surrounding page** so the hit is findable |
| Current/active search hit | same fill + `outline: 2px solid var(--color-border-strong)` | same | must differ from the other hits by more than hue |
| Caret | `caret-color: var(--color-accent)` | `caret-color: var(--color-accent)` | 3:1 against the field fill; a 1px caret at 2:1 is invisible |

**The dark-mode selection bug, named.** `scripts/tokens.py emit` writes
`::selection { background: var(--accent-200); color: var(--color-text); }` for both modes.
In light that is 10.68:1. In dark, `text` `#e6edf3` on `accent-200` `#cbdbf9` is **1.19:1** —
selected text vanishes the instant the user drags across it. Override it in the dark block; do
not assume the generator handled it. Verify with
`python scripts/tokens.py contrast --pair "#e6edf3" "#143964"`.

Two more, both easy:

- **Scrollbars.** Set `color-scheme: light` / `dark` on `:root` (the emitted CSS already does)
  and the native scrollbar, caret and form controls follow the theme. Do not restyle
  scrollbars with `::-webkit-scrollbar` unless the design requires it — a custom scrollbar
  that is thinner than the native one is a smaller drag target.
- **Autofill.** Chrome overrides an input's background with its own pale yellow, which can drop
  your `text` to an unchecked ratio. Neutralize it with
  `input:-webkit-autofill { -webkit-text-fill-color: var(--color-text); box-shadow: inset 0 0 0 100px var(--color-surface); }`
  — the inset shadow is the only reliable way to repaint that background.

---

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "It looks muddy" | two neutral temperatures on one screen — a warm gray card on a cool gray page | pick one row of §2 and regenerate; every neutral from one `neutral_hue`/`neutral_sat` |
| "It looks like a template" | Tailwind's default palette used raw: `bg-gray-50`, `text-gray-600`, `bg-blue-600` | generate a token set (`tokens.py new`); `audit_ui.py` `TOKEN001` finds every instance |
| "The accent is shouting" | accent used as decoration — headings, icons, borders, section backgrounds | accent only on things you can act on (§3). Target: under 10% of pixels. Headings are `text` |
| "Dark mode looks flat" | elevation attempted with shadows, which are 1.02:1 on `#0d1117` | elevate with lightness: `#0d1117` page → `#161b22` raised, plus a 1px `border` |
| "Dark mode glows / text buzzes" | `#ffffff` text on `#000000`, full-saturation accent | `text` `#e6edf3` on `surface` `#0d1117`; dark accent at ramp step 300, not 500 |
| "Everything looks the same weight" | one text color for all text, or three colors 0.5 ratio apart | three tiers with real separation on white: `text` 15.0:1, `text-muted` 6.0:1, `text-subtle` 4.2:1 |
| "The gray text is hard to read" | `gray-500` `#6b7280` (4.83 on white, **4.16 on sunken**) | `text-muted` `#5c6371`; 12px+ body always ≥ 4.5:1 on *every* surface it appears on |
| "Focus ring is invisible on buttons" | ring color checked against the page, drawn against the fill | keep `outline-offset: 2px`; verify `focus-ring` ≥ 3:1 on all three surfaces |
| "The chart is unreadable / legend is useless" | > 8 series, or hue-only encoding, or a rainbow scale | first *n* of §6's palette, max 8; direct-label lines; sequential = one hue |
| "Red and green mean opposite things and I can't tell" | hue-only status on ~8% of male users | add icon + word (§3); confirm by viewing the screenshot in grayscale |
| "The border disappeared on the card" | `border` solved against `surface` only, or `rgba(0,0,0,0.1)` used | opaque `--color-border`, verified ≥ 3:1 on `surface`, `surface-raised` **and** `surface-sunken` |
| "Selected/hovered rows make the text unreadable" | a wash added under existing text without re-checking | tints from steps 50–200 only, then check `text` on the wash (`text` on `accent-200` = 10.68:1) |
