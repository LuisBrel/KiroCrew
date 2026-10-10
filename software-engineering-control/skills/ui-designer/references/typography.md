# Typography — typefaces, scale, leading, measure, numerals, i18n

This file owns type: which typeface to use, how to pair, what size and leading each
role gets, how wide a line may be, how numbers align, how text truncates and wraps, and
what breaks in German, Japanese, Arabic, and at 200% zoom. It is loaded in Mode B
(style), Mode C (spec), Mode D (build), and Mode F (critique) — any time the question is
*what size is this*, *why does this paragraph read badly*, or *why do the digits jitter*.

The numeric scale itself lives in `references/tokens.md` section 6 and is emitted by
`scripts/tokens.py`. This file assumes those tokens exist and never re-declares them; its
job is the craft and the decisions around them. Every value below is a default you may
use without justifying it. If you need one that is not here, take it from
`references/tokens.md`. If it is not there either, you are inventing, and inventing is
what this file exists to prevent.

**Vocabulary ban** (from `references/craft.md`): never write "clean", "modern",
"beautiful", "delightful", "seamless", "polished", "elegant". State the mechanism and its
consequence: not "nicer line length" but "65 characters, so the eye finds the next line
without re-reading the current one".

---

## 1. Choosing a typeface: four constraints, eight safe answers

### 1.1 The default answer

**Use the `system-ui` stack.** Not as a fallback — as the choice. It costs zero bytes,
renders on first paint with no layout shift, is already hinted for the user's OS and
subpixel geometry, covers every script the OS covers (including CJK, Arabic, Devanagari,
and emoji), and matches the platform's own controls. A downloaded webfont must beat all
five of those to be worth it.

Override it only when one of these is true:

| Reason to load a webfont | Not a reason |
|---|---|
| A brand mandate with a named licensed family | "It looks more designed" |
| You need identical rendering in screenshots/PDF across OSes | "Inter is what good products use" |
| You need a feature the system font lacks (slashed zero, true tabular figures, a mono for code) | "System fonts are boring" |
| Long-form reading (docs, editorial) where a serif measurably helps | A dashboard, admin tool, or console |

### 1.2 The four constraints, in the order they decide it

| # | Constraint | The question | Fails when |
|---|---|---|---|
| 1 | **Availability and loading cost** | Is it already on the device? If not, how many KB and how many files, and what happens during the 200ms it is missing? | Three weights × two families = 6 requests and a visible reflow. Budget: **≤ 2 files, ≤ 150 KB total, Latin subset, woff2 only** |
| 2 | **x-height and legibility at 13–14px** | Render `Illegal1O0 rn m` at 13px and 14px. Can you tell `I`/`l`/`1`, `O`/`0`, and `rn`/`m` apart at arm's length? | Geometric/humanist display faces with small x-heights (Futura-likes) turn to mush at 13px. Dense UI (`references/purpose.md`: dashboard, data-tool) lives at 13–14px |
| 3 | **Numeral design** | Are the figures **lining** (cap-height, aligned) and is a **tabular** set available? | Georgia ships **old-style** figures by default — `3`, `4`, `7`, `9` drop below the baseline. Correct in a paragraph, wrong in a table. §7 |
| 4 | **Language coverage** | Which scripts does the product ship in? Does the family cover them, or does a fallback take over mid-sentence? | A Latin-only webfont plus Japanese content = two visibly different faces in one paragraph, and different metrics per line |

Answer all four before naming a font. If you cannot answer #4, use the `system-ui` stack.

### 1.3 The eight safe choices

Copy the stack verbatim. Do not add or reorder entries.

| Family | Full CSS stack | Use for | Numerals | Coverage / cost |
|---|---|---|---|---|
| **system-ui stack** | `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif, "Apple Color Emoji", "Segoe UI Emoji"` | **The default.** Every archetype. Mandatory for `native-platform` | Lining; `tabular-nums` works on Segoe UI, SF, and Roboto — glyph shapes differ per OS, which is correct | Whatever the OS has, incl. CJK/Arabic. **0 KB** |
| **Inter** | `Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif` | UI where a fixed cross-OS look is required. `swiss-utility`, `soft-product` | Lining; `tnum` tabular; slashed zero via the `zero` feature | Latin, Greek, Cyrillic. Variable woff2 Latin subset ≈ 100–130 KB (approx) |
| **IBM Plex Sans** | `"IBM Plex Sans", system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif` | Technical products; pairs with its own mono and serif. `technical-dense` | Lining; `tnum` tabular | Latin, Greek, Cyrillic. Separate sibling families exist for Arabic, Hebrew, Thai, Devanagari, JP, KR, SC, TC — you must load them explicitly |
| **Source Sans 3** | `"Source Sans 3", "Source Sans Pro", system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif` | Dense text UI; narrower than Inter, so more characters per row | Lining; `tnum` tabular | Latin, Greek, Cyrillic |
| **Georgia** | `Georgia, "Times New Roman", "Noto Serif", serif` | Body copy in `warm-editorial`, docs, long articles. Preinstalled on Windows and macOS, so **0 KB** | **Old-style by default.** Never use in a table or a metric. See §7.4 | Latin + WGL. 0 KB |
| **IBM Plex Serif** | `"IBM Plex Serif", Georgia, "Times New Roman", serif` | Editorial body where Georgia's figures or width are wrong; pairs with IBM Plex Sans | Lining; `tnum` tabular | Latin, Greek, Cyrillic |
| **JetBrains Mono** | `"JetBrains Mono", ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace` | Code blocks, logs, terminals. `dark-console` | Monospaced by definition; slashed zero by default | Latin, Greek, Cyrillic |
| **ui-monospace stack** | `ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", "Courier New", monospace` | Inline code, IDs, hashes, ARNs — anywhere you need mono but not a download | Monospaced; zero is **not** slashed on all platforms | Whatever the OS has. **0 KB** |

Nothing else. A ninth family means an unmeasured x-height, an unknown numeral set, and an
unbudgeted download.

### 1.4 Typeface per style system

The type half of the decision in `references/style-systems.md`. If that file disagrees,
it wins — but it should say exactly this.

| Style system | Text | Mono |
|---|---|---|
| `swiss-utility` | system-ui stack, or Inter | ui-monospace stack |
| `warm-editorial` | Georgia (body) + system-ui stack (UI chrome) | ui-monospace stack |
| `technical-dense` | IBM Plex Sans, or Source Sans 3 | JetBrains Mono |
| `soft-product` | system-ui stack, or Inter | ui-monospace stack |
| `brutalist-clarity` | system-ui stack (one family, weights 400/700) | ui-monospace stack |
| `native-platform` | system-ui stack — **required**, no substitution | ui-monospace stack — required |
| `dark-console` | JetBrains Mono (chrome may use system-ui stack) | JetBrains Mono |
| `high-contrast-a11y` | system-ui stack — high x-height, OS-hinted, respects OS font size | ui-monospace stack |
| `playful-consumer` | system-ui stack, or Inter; one display face allowed for the largest step only (§2.3) | ui-monospace stack |

---

## 2. Pairing: three strategies, two families

### 2.1 The hard limit

**Two text families per screen, maximum, plus one monospace for code and data.** A
monospace used for inline IDs and code blocks does not count toward the two. A third text
family is a system with no rule; a reader cannot learn what the third one means.

### 2.2 The three strategies

| Strategy | What it is | Use when | Risk |
|---|---|---|---|
| **1. One family, weights only** (usually best) | One family at 400/500/600, hierarchy from size + weight + color only | Every UI archetype: dashboard, data-tool, editor, internal-admin, kiosk, mobile-consumer | None. This is the default. If you cannot justify a second family in one sentence, stop here |
| **2. Sans + serif, role split** | Serif for running body copy, sans for every UI control, label, table, and number | docs, marketing, `warm-editorial` — screens with paragraphs someone actually reads | The split must be **absolute**. A serif button label or a serif table cell means the rule is decorative, not structural |
| **3. Display + text** | One face for the single largest step (≥ 36px), one for everything else | marketing hero, `playful-consumer` — one element per page | The display face is used twice, then five times, and now it is a second body font |

For strategy 2, write the split down as two rules before coding:

```css
/* Role split, stated once, at the top of the stylesheet. */
--font-body: Georgia, "Times New Roman", "Noto Serif", serif;      /* prose only */
--font-ui:   system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue",
             Arial, "Noto Sans", sans-serif;                        /* everything else */
```

Then expose each as exactly one class — `.font-body` and `.font-ui`, or Tailwind theme keys
`fontFamily.body` / `fontFamily.ui`, which give you `font-body` and `font-ui`. Do not write
`font-[var(--font-ui)]`: bare `font-[…]` is ambiguous between `font-family` and
`font-weight`, so it needs the hint `font-[family-name:var(--font-ui)]`. A theme key avoids
the question.

```html
<!-- WRONG — the split leaked into a control and a number -->
<article class="font-body">
  <p>Renewal is annual.</p>
  <button class="font-body">Change plan</button>
  <span class="font-body">$1,204.00</span>
</article>

<!-- RIGHT — serif is scoped to prose; controls and figures stay on the UI font -->
<article class="font-ui">
  <p class="font-body">Renewal is annual.</p>
  <button>Change plan</button>
  <span class="tabular-nums">$1,204.00</span>
</article>
```

*Diagnosis: Georgia's old-style figures make `$1,204.00` sit below the baseline and its
lowercase in a 32px-high button reads as body text, so the button stops looking pressable.*

### 2.3 The display-face gate

A display face is allowed only if all four hold: it is used at **≥ 36px**, on **≤ 1
element per view**, at **one weight**, and the page still works if it fails to load
(§11.1 `font-display: optional`). Otherwise it is a second body font.

---

## 3. Scale: one ratio, five sizes

### 3.1 Why a modular scale

Sizes get picked one element at a time, in separate steps, with nothing forcing
reconciliation. The result is 13/14/15/17 on one screen — tell B4 in
`references/generated-ui-tells.md`. A ratio is not aesthetic; it is the mechanism that
makes two independently-written components land on the same number.

### 3.2 The three ratios, computed

Raw = base × ratio^n, rounded to whole px. **Ship** = the raw value snapped to the token
scale in `references/tokens.md` section 6.

**Ratio 1.2 — dense UI** (dashboard, data-tool, internal-admin, dark-console):

| Step | −1 | base | +1 | +2 | +3 | +4 | +5 |
|---|---|---|---|---|---|---|---|
| base 14, raw | 12 | 14 | 17 | 20 | 24 | 29 | 35 |
| base 14, **ship** | **12** | **14** | **18** | **20** | **24** | **30** | **36** |
| base 16, raw | 13 | 16 | 19 | 23 | 28 | 33 | 40 |
| base 16, **ship** | **13** | **16** | **20** | **24** | **30** | **36** | **48** |

**Ratio 1.25 — typical** (editor, mobile-consumer, soft-product, swiss-utility):

| Step | −1 | base | +1 | +2 | +3 | +4 |
|---|---|---|---|---|---|---|
| base 14, raw | 11 | 14 | 18 | 22 | 27 | 34 |
| base 14, **ship** | **12** | **14** | **18** | **24** | **30** | **36** |
| base 16, raw | 13 | 16 | 20 | 25 | 31 | 39 |
| base 16, **ship** | **13** | **16** | **20** | **24** | **30** | **36** |

**Ratio 1.333 — editorial** (docs, marketing, warm-editorial, kiosk):

| Step | −1 | base | +1 | +2 | +3 |
|---|---|---|---|---|---|
| base 14, raw | 11 | 14 | 19 | 25 | 33 |
| base 14, **ship** | **12** | **14** | **20** | **24** | **36** |
| base 16, raw | 12 | 16 | 21 | 28 | 38 |
| base 16, **ship** | **12** | **16** | **20** | **30** | **36** |

### 3.3 The shipped scale, and where it deliberately breaks the ratio

`12 · 13 · 14 · 16 · 18 · 20 · 24 · 30 · 36 · 48` px

It is **not** a strict geometric series, on purpose, at both ends:

- **Small end (12/13/14 differ by 1px).** A strict 1.2 ratio below 14px produces 11.7 and
  9.7 — unusable. Dense UI needs a body size (13 or 14) *and* a distinct meta size (12) and
  there is nothing between them. So the small end is quantized to whole px, and only ever
  **two** of `12/13/14` appear on one screen.
- **Display end (36 → 48 is 1.333).** Above ~30px the ratio must widen or two headings a
  step apart look like a rendering error rather than a hierarchy.

### 3.4 The count rule

**At most 5 sizes on a screen. Three is typical.** A dashboard needs exactly three:
meta (12), body/cells (14), section title (20). Adding a fourth requires naming the role
it serves that none of the three covers.

Two sizes within 2px of each other collapse to one. **15px does not exist.** Neither does
17, 22, or 26.

```html
<!-- WRONG — 5 sizes, two of them 2px apart, one off-scale -->
<h2 class="text-[22px]">Deployments</h2>
<p class="text-[15px]">12 in the last hour</p>
<span class="text-[13px]">updated 14:02</span>
<span class="text-[14px]">us-east-1</span>

<!-- RIGHT — 3 sizes, all on scale, roles distinct -->
<h2 class="text-xl">Deployments</h2>              <!-- 20px, section title -->
<p class="text-sm">12 in the last hour</p>        <!-- 14px, body -->
<span class="text-xs text-[--text-subtle]">updated 14:02 · us-east-1</span>  <!-- 12px, meta -->
```

*Diagnosis: 22 vs 20 and 15 vs 14 are invisible as hierarchy but visible as
inconsistency; and `us-east-1` at 14px claimed body rank for a piece of metadata.*

Tailwind's default scale maps as: `text-xs`=12, `text-sm`=14, `text-base`=16,
`text-lg`=18, `text-xl`=20, `text-2xl`=24, `text-3xl`=30, `text-4xl`=36, `text-5xl`=48.
Use those class names; never `text-[15px]`.

### 3.5 Where to deviate

Exactly three sanctioned deviations:

1. **13px body** for `compact` density (`references/purpose.md` section 5). Not below 13.
2. **A viewing-distance scale** for kiosk: keep every size in `rem` and set
   `:root { font-size: 24px }` — one global multiplier, not a second set of sizes.
3. **A fluid display step** for the single largest heading:
   `font-size: clamp(1.5rem, 1.25rem + 1.25vw, 2.25rem)` (24 → 36px). Never fluid on body
   text, and never `vw` alone — see §10.5.

---

## 4. Line height

### 4.1 The table

Set line-height **unitless** so it multiplies the computed font-size and survives user
font scaling and zoom. The px column is informational.

| font-size | line-height | ≈ px | Used for |
|---|---|---|---|
| 12px | 1.5 | 18 | Meta, captions, help text, chip counts |
| 13px | 1.5 | 20 | Dense body, table cells at `compact` |
| 14px | 1.5 | 21 | Body, table cells, control labels |
| 16px | 1.5 | 24 | Body at `default`/`comfortable` |
| 18px | 1.5 | 27 | Section heading (round to 28 when it sits in a 4px-gridded stack) |
| 20px | 1.4 | 28 | Section heading, dense page title |
| 24px | 1.3 | 31 | Page title (rounding up to 32 is allowed) |
| 30px | 1.2 | 36 | Display |
| 32px | 1.2 | 38 | Display — 32 is not on the §3.3 scale; the row exists because `craft.md` section 7's tracking rule keys off 32px. Prefer 30 or 36 |
| 36px | 1.15 | 41 | Display |
| 48px | 1.1 | 53 | Hero, one per page |

Three overrides:

- **All-caps labels: 1.2 regardless of size** (`references/craft.md` section 7). Uppercase
  has no descenders, so the normal gap looks like a blank row.
- **CJK body text: 1.7 minimum.** See §10.2.
- **Dense/compact density tightens body leading**, and it wins over this table for body and
  cells: `references/purpose.md` section 5 sets 13px→18px (1.38) and 14px→20px (1.43),
  because a 32px row cannot hold a 21px line box plus 8px of padding. Use 1.5 everywhere
  else, including in a dense screen's prose and help text.

### 4.2 Why it tightens as size grows

Line-height is doing one job: making the *gap between lines* larger than the *gap between
words*, so the eye tracks horizontally instead of vertically. That gap scales with the
font size, but the descender-to-ascender collision that leading protects against does not
scale as fast. At 48px a 1.5 multiplier puts 24px of air between lines — the heading
stops reading as one object and becomes three stacked strings. At 12px a 1.2 multiplier
puts 2.4px between the descender of one line and the ascender of the next, and the lines
visually merge.

```css
/* WRONG — one leading for everything */
h1, h2, p, .meta { line-height: 1.5; }

/* RIGHT — leading is a function of size */
.meta { font-size: 0.75rem; line-height: 1.5; }   /* 12/18 */
p     { font-size: 1rem;    line-height: 1.5; }   /* 16/24 */
h2    { font-size: 1.25rem; line-height: 1.4; }   /* 20/28 */
h1    { font-size: 1.5rem;  line-height: 1.3; }   /* 24/31 */
```

*Diagnosis: `1.5` on a 24px title adds 12px of air inside the title, which then reads as
farther from itself than from the paragraph below it — the hierarchy inverts.*

### 4.3 The vertical-rhythm trap

Do **not** force line-heights onto the 4px spacing scale. `references/layout.md` section 6
owns this: adjust the *gap* (24 → 20 or 28), never the leading, and never with a
per-instance `leading-[1.37]`.

---

## 5. Measure

### 5.1 The target

**45–75 characters per line for prose. 66 is the aim.** Below 45 the eye sweeps too often
and the reader loses the sentence across breaks; above 75 the return sweep gets lost.

Measure applies to **prose**: paragraphs, descriptions, help text, error explanations,
docs, empty-state copy. It does not apply to table cells, single-line labels, or code
(which gets a different limit — 100 columns, wrapped with an indent marker or scrolled).

### 5.2 Enforcing it

Two mechanisms. Use the rem table; use `ch` only if you check the result.

| font-size | `max-width` (rem) | ≈ px | Renders ≈ |
|---|---|---|---|
| 13px | 26rem | 416 | 64 chars |
| 14px | 28rem | 448 | 64 chars |
| 16px | 32rem | 512 | 64 chars |
| 18px | 36rem | 576 | 64 chars |
| 20px | 37rem | 592 | 59 chars |

These assume an average lowercase advance of ~0.5em, true for the eight faces in §1.3 in
English. Verify by counting characters on the longest rendered line, not by trusting the
number.

**The `ch` trap.** `1ch` is the advance width of the `0` glyph, which in a UI sans is
~0.55–0.6em — wider than the average lowercase letter. So `max-width: 65ch` renders about
**78–85 characters**, over the limit. If you use `ch`, target **50–60ch**.

```css
/* WRONG — reads as 65 but renders ~80 characters */
.prose { max-width: 65ch; }

/* RIGHT — either of these */
.prose { max-width: 32rem; }   /* explicit, checkable at 16px body */
.prose { max-width: 55ch; }    /* ch, corrected for the 0-glyph advance */
```

Tailwind: `max-w-prose` is `65ch` — the same trap. Prefer `max-w-lg` (32rem) for 16px
body. Do **not** centre prose with `text-center`; `references/layout.md` section 6 covers
that.

### 5.3 What goes wrong at 120 characters

A 16px paragraph with no `max-width` on a 1440px viewport renders roughly **170
characters** per line. Concretely:

- The **return sweep fails.** After finishing a line the eye jumps back and down; over ~75
  characters the horizontal distance exceeds what the saccade can land accurately, so the
  reader re-reads the line just finished or skips the next one. Both feel like the text is
  hard rather than the layout being wrong.
- **No fixation rhythm.** Long lines give no regular break to consolidate meaning, so
  comprehension drops even at the same reading speed.
- It is the single most common reason a page of correct copy "reads badly", and it is
  invisible on a narrow laptop — always check at 1440px and 2560px
  (`references/layout.md` section 10, items 1 and 2).

---

## 6. Weight and emphasis

### 6.1 Which weights to load

**400, 500, 600.** Three, and only three.

| Weight | Role | Never |
|---|---|---|
| 400 | Body, table cells, help text, meta, input values | Headings |
| 500 | Control labels, table column headers, tabs, dense section labels, badge text | Running prose |
| 600 | Headings, inline emphasis, the primary button label, a value being highlighted | A whole sentence (§6.4) |

Three is enough because hierarchy has exactly three tools — size, weight, color — and no
element may spend more than two of them (`references/craft.md` section 8). A fourth weight
adds a distinction no reader can name.

Do not load or use **300** for anything: thin strokes at 13–16px reduce perceived contrast
even when the computed ratio passes 4.5:1, and the failure is invisible to
`scripts/tokens.py contrast`. Do not use **700** unless the style system is
`brutalist-clarity`, which uses 400/700 and no 500/600.

With a variable font, one file covers the whole axis. Declare the range and still use only
three values:

```css
@font-face {
  font-family: Inter;
  src: url("/fonts/inter-var-latin.woff2") format("woff2");
  font-weight: 100 900;      /* variable axis */
  font-style: normal;
  font-display: optional;    /* §11.1 */
}
```

### 6.2 Never faux-bold

If you write `font-weight: 700` and only 400 is loaded, the browser **synthesizes** it by
smearing the outline. The result has broken stem widths, filled counters at 13px, and a
different advance width than the real bold, so text reflows if the real weight arrives
later.

```css
/* Put this in the reset while developing: synthesis off makes the bug visible. */
* { font-synthesis: none; }
```

With `font-synthesis: none`, a missing weight renders at the weight you have — so a
heading that suddenly looks like body text tells you the file is not loaded. Ship it or
remove it; either is better than silent smearing. Same rule for italic: if you have no
italic file, `font-style: italic` produces a slanted upright, which is a different thing.

### 6.3 500 vs 600

| Situation | Weight | Reason |
|---|---|---|
| Table column header at 13px | 500 | 600 at 13px closes the counters and the header out-shouts the data |
| Table column header at 14–16px | 600 | Enough size for the counters to survive |
| Control label, tab, chip, badge | 500 | Sits above the value without competing with the heading |
| Any heading (18px and up) | 600 | Needs to win against a 4× larger area of body text |
| Inline emphasis in a paragraph | 600 | Must be detectable while scanning, at the same size and color |
| Number in a stat tile | 600 | The value is the content; the label above it is 400 or 500 |

### 6.4 Bold marks a word, not a sentence

Emphasis is relative. A bold sentence has nothing to be emphatic against, so it reads as a
different font, not as emphasis. Limit: **6 words** (matching
`references/generated-ui-tells.md` tell B5).

```html
<!-- WRONG — the whole sentence is bold, so nothing is emphasized -->
<p class="font-bold">Your plan renews on 14 August and you will be charged $29
unless you cancel before then.</p>

<!-- RIGHT — label + value; weight marks the two facts that matter -->
<p class="text-sm text-[--text-muted]">
  Renews <span class="font-semibold text-[--text]">14 Aug</span> ·
  <span class="font-semibold tabular-nums text-[--text]">$29</span>
</p>
```

*Diagnosis: bolding 20 words spends the only emphasis channel on the sentence's
connective tissue; the two facts a user needs (date, amount) get no more weight than
"unless".*

Two more rules:

- **One emphasis channel per string.** Never bold *and* `accent` color *and* a larger size.
- **`accent` is never emphasis.** `accent` means actionable
  (`references/craft.md` section 1). Emphasis inside text is weight 600 at the same size
  and the same `text` token.
- Use `<strong>` when the emphasis is semantic (the reader needs it) and a class when it is
  visual only. `<b>` and `<i>` carry no emphasis semantics; `<em>` is stress emphasis and
  screen readers may change intonation — do not use it for a UI label.

---

## 7. Numerals and data

### 7.1 The rule

**`tabular-nums` on every number in a column and every number that changes in place.
Proportional (the default) in prose.**

```css
.num  { font-variant-numeric: tabular-nums; text-align: right; }
.prose-figure { font-variant-numeric: proportional-nums; }   /* usually just the default */
```

Tailwind: `tabular-nums`, `proportional-nums`, `slashed-zero`, `lining-nums`,
`oldstyle-nums`, `ordinal`, `diagonal-fractions`. Values from different sub-groups
combine: `font-variant-numeric: tabular-nums lining-nums slashed-zero;`.

If the font has no `tnum` feature the declaration does nothing — it never fakes it. That
is one of the four constraints in §1.2.

Legacy fallback if you must support a very old engine:
`font-feature-settings: "tnum" 1;`. Prefer `font-variant-numeric`, which is the high-level
property and does not clobber other features.

### 7.2 Why a live counter jitters without it

Proportional figures have per-glyph advance widths — `1` is narrow, `0` and `8` are wide.
So a timer going `0:59 → 1:00` gets *narrower*, and everything after it slides left. A
polling count going `9 → 10 → 9` shifts twice per second. In a right-aligned column, the
decimal points of `1,204.00` and `981.11` do not line up, so amounts cannot be compared
down the column even though they are all right-aligned.

Applies to: timers, countdowns, progress percentages, live counts, anything inside an
`aria-live` region (the visual shift and the announcement happen together, which is twice
the disruption), and every numeric table column.

Do **not** put `tabular-nums` on a whole page. Tabular figures in a paragraph render with
visible gaps around `1` and `.`, which makes prose look like a spreadsheet
(`references/affordances.md` T6).

### 7.3 Alignment and format

| Content | Align | Format | Notes |
|---|---|---|---|
| Integers, counts | right (`text-align: end`) | Grouped: `12,480` | `tabular-nums`. Unit in the column header, not in every cell |
| Currency | right | `$1,204.00` — **fixed** decimal places for the whole column | Never mix `$1,204` and `$1,204.00` in one column. Symbol before the digits in en-US; `Intl.NumberFormat` decides per locale |
| Percentages | right | One decimal place or zero, consistently: `82.4%` or `82%` | The `%` sign belongs in the cell for a single value, in the header for a column |
| Large numbers, tight space | right | `Intl.NumberFormat(locale, {notation:'compact'})` → `12.5K` | Only where the exact value is available elsewhere (tooltip, detail view). Never in a financial total |
| Deltas | right | `signDisplay: 'exceptZero'` → `+4.2%`, `−1.1%` | Sign **and** color and an arrow — never color alone (`references/color.md`) |
| IDs, hashes, ARNs, order numbers | left (`start`) | Monospace, `user-select: all` | These are strings, not numbers. Right-aligning them is wrong; `tabular-nums` is irrelevant |
| Dates and times | left | ISO `2026-07-28` in data views; localized in prose | `references/data-display.md` owns the full rule |

```js
// One formatter per column, created once — not inside the row render.
const money = new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD",
  minimumFractionDigits: 2, maximumFractionDigits: 2,
});
money.format(1204);   // "$1,204.00"
money.format(981.1);  // "$981.10"   ← same decimal count, so the column aligns
```

### 7.4 Old-style figures

Georgia (and IBM Plex Serif's `onum` feature) render `0123456789` at mixed heights with
descenders. That is correct inside a paragraph — the figures sit in the lowercase rhythm
instead of interrupting it. It is wrong in any table, metric, badge, or input, where the
digits must align on a baseline.

```css
/* Georgia body copy: keep old-style in prose, force lining in data. */
.article p           { font-family: Georgia, "Times New Roman", serif; }
.article table,
.article .metric     { font-variant-numeric: lining-nums tabular-nums; }
```

Georgia as installed on Windows and macOS has no lining alternate, so the override above
may not take effect. If the product has tables, do not use Georgia for them — use the UI
font (§2.2 strategy 2).

### 7.5 Slashed zero

Turn it on wherever a `0` and an `O` can be confused: IDs, hashes, license keys, MFA
codes, log output. `font-variant-numeric: slashed-zero;` (Tailwind `slashed-zero`).
JetBrains Mono slashes by default; the `ui-monospace` stack does not on all platforms, so
declare it explicitly rather than assuming.

---

## 8. Case and tracking

| Rule | Value | Why |
|---|---|---|
| All-caps only for **≤ 3 words** | e.g. `IN PROGRESS`, `BETA`, `STEP 2 OF 4` | Uppercase removes word-shape (ascender/descender silhouette), which is how readers identify words without reading letters. Beyond ~3 words the reader must spell |
| When you do use all-caps, add tracking | `letter-spacing: 0.02em` at 14px+; `0.06em` at ≤ 12px | Capitals are wider and were spaced for mixed-case; at default tracking they crowd |
| All-caps leading | `line-height: 1.2` | No descenders, so normal leading looks like a blank line |
| Negative tracking above 32px | `-0.01em` at 32px; `-0.02em` at 36px; `-0.03em` at 48px+ | Metrics are optimized for text sizes; at display sizes the same relative spacing looks scattered and word shapes break apart |
| **No `letter-spacing` on body text** | `0` (i.e. omit it) | The face is already spaced for its size. Any change measurably slows reading, and it fights WCAG 2.2 SC 1.4.12, which requires that a user can set `letter-spacing: 0.12em` without losing content |
| Small-caps | `font-variant-caps: small-caps` only if the font has real small caps | Synthesized small caps are scaled-down capitals with wrong stem weights |

**Never put uppercase in the HTML.** Use `text-transform: uppercase` and keep sentence
case in the markup, so the accessible name, the copied text, and the search index all stay
readable, and so a translation that must not be uppercased (German nouns, CJK) can opt out
with one CSS rule.

```html
<!-- WRONG — caps in the content, no tracking, default leading, 7 words -->
<span class="text-xs">DEPLOYMENT FAILED — CHECK THE BUILD LOG FOR DETAILS</span>

<!-- RIGHT — a 2-word caps label plus sentence-case detail -->
<span class="text-xs uppercase tracking-[0.06em] leading-[1.2] text-[--danger]">Failed</span>
<span class="text-sm text-[--text]">Deployment stopped — check the build log.</span>
```

*Diagnosis: seven uppercase words with no tracking force letter-by-letter reading of the
one string the user needs fastest; and the caps live in the DOM, so a screen reader may
spell them and a copy-paste into a ticket arrives shouting.*

---

## 9. Practical text handling

### 9.1 Truncation

| Case | Implementation | Required companions |
|---|---|---|
| Single line (table cell, list item, chip, tab) | `overflow: hidden; text-overflow: ellipsis; white-space: nowrap;` | `min-width: 0` on the flex item (or `overflow: hidden`), a `max-width` in `ch`, the full value on hover **and** focus, and the text still selectable |
| Multi-line (card description, comment preview) | `display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden;` (Tailwind `line-clamp-2`) | Reserve the height so nothing shifts; a "Show more" control if the hidden text matters |
| Never truncate | IDs, error codes, amounts, dates, anything the user must copy | Wrap or scroll instead — §9.2 |

```html
<!-- WRONG — no min-width, so the flex item never shrinks and the ellipsis never appears -->
<div class="flex gap-2">
  <span class="truncate">Interkontinentalflugverkehr GmbH</span>
  <button>Edit</button>
</div>

<!-- RIGHT — min-w-0 lets it shrink; title exposes the full value; text stays selectable -->
<div class="flex gap-2">
  <span class="min-w-0 max-w-[24ch] truncate" title="Interkontinentalflugverkehr GmbH"
        tabindex="0">Interkontinentalflugverkehr GmbH</span>
  <button class="shrink-0">Edit</button>
</div>
```

*Diagnosis: a flex item's default `min-width: auto` is its content width, so `truncate`
does nothing and the button gets pushed out of the row instead.*

`title` is a weak affordance — it does not appear on touch and has a ~1s delay. For
anything load-bearing use a real tooltip on hover **and** focus
(`references/affordances.md`), plus a copy button for atomic values.

### 9.2 Long unbroken strings

URLs, ARNs, JWTs, base64 blobs, file paths, and German compounds have no break
opportunity, so they overflow their container or force a horizontal scrollbar on the page.

| Property | Effect | Use for |
|---|---|---|
| `overflow-wrap: break-word` | Breaks a word only if it cannot fit on a line of its own. Does **not** change the element's `min-content` size | Prose that may contain one long word |
| `overflow-wrap: anywhere` | Same breaking, **and** reduces `min-content` size, so a flex/grid item can actually shrink | The reliable choice inside flex and grid — the one you want in a table cell or card |
| `word-break: break-all` | Breaks mid-word even when unnecessary | CJK-adjacent edge cases only. Never for Latin prose — it hyphenlessly chops normal words |
| `hyphens: auto` | Adds real hyphenation | **Requires a `lang` attribute** on the element or an ancestor. No `lang` = no hyphenation, silently |

```html
<!-- RIGHT — a long identifier in a fixed-width detail panel -->
<html lang="en">
<dd class="[overflow-wrap:anywhere] font-mono text-xs select-all">
  arn:aws:iam::123456789012:role/service-role/AppRuntimeExecutionRole-2f9c
</dd>
```

For code and logs use `white-space: pre-wrap` plus `overflow-wrap: anywhere` — preserves
the author's line breaks and indentation while still wrapping the one 400-character line.

### 9.3 `text-wrap: balance` and `pretty`

| Value | What it does | Where |
|---|---|---|
| `text-wrap: balance` | Evens the line lengths of a short block | **Headings, blockquotes, card titles, empty-state titles, button labels that wrap.** Browsers only balance short blocks (Chrome caps it around 6 lines), so it is not a paragraph tool |
| `text-wrap: pretty` | Avoids a last line holding one short word, and avoids runs of hyphenated lines | **Body paragraphs.** Support is uneven; treat it as progressive enhancement — never rely on it to fix a widow |

```css
h1, h2, h3, .card-title, .empty-title { text-wrap: balance; }
p, li, .help                          { text-wrap: pretty; }
```

Do not put `balance` on body copy: on a long paragraph it is either ignored or costs
layout time for no visible change.

### 9.4 Non-breaking spaces

Put a no-break space where a line break would create a false reading:

| Pattern | Write | Not |
|---|---|---|
| Number + unit | `10&nbsp;MB`, `44&nbsp;px`, `200&nbsp;ms` | `10 MB` breaking after `10` |
| Keyboard shortcut | `Ctrl&nbsp;+&nbsp;K` | `Ctrl +` / `K` on two lines |
| Name + number | `Step&nbsp;2`, `v2.4&nbsp;beta`, `INV&#8209;2026&#8209;08841` (`&#8209;` = non-breaking hyphen) | An ID split across a line |
| Before the last word of a heading | `Deployment&nbsp;history` | A one-word last line (§9.5) |

### 9.5 Widow control in headings

A heading whose last line is one word looks like a mistake. Fix in this order:

1. `text-wrap: balance` — handles it for free at every width.
2. `max-width` in `ch` on the heading (e.g. `max-w-[28ch]`), so the break is chosen by you
   rather than by the viewport.
3. `&nbsp;` between the last two words — a manual fix that must be re-checked in every
   translation, so use it last and only for a fixed string.

Never `<br>` in a heading: it breaks in the wrong place at every other width, and screen
readers may pause mid-phrase.

---

## 10. Internationalization and accessibility

### 10.1 Text expansion

Translated UI strings get longer, and the shortest strings grow the most (W3C i18n
guidance):

| Source length (English chars) | Plan for |
|---|---|
| 1–10 (`Save`, `Next`) | **+100–200%** — `Save` → `Speichern`; `Next` → `Weiter` |
| 11–20 (`Add filter`) | **+80–100%** |
| 21–30 | **+60%** |
| 31–50 | **+40%** |
| 50+ (sentences, help text) | **+30%** |

German is the usual worst case for width; Finnish and Russian compete. Consequences:

- No `white-space: nowrap` on a button, tab, or chip label. Let it wrap to two lines and
  make sure the control's height is set by padding + line-height, not a fixed `height`.
- No fixed-height rows containing labels.
- Test by padding every label with +40% (`references/layout.md` section 10, item 6).
- Icon-and-text toolbars are the first thing to break: at +40% they either overlap or push
  a control off-screen. Give the bar `flex-wrap: wrap` or an overflow menu.

```html
<!-- WRONG — nowrap + fixed height: the German label is clipped -->
<button class="h-9 whitespace-nowrap px-4 text-sm">Add filter</button>

<!-- RIGHT — height comes from padding + line-height, so 2 lines just make it taller -->
<button class="min-h-[36px] px-4 py-2 text-sm leading-5">Add filter</button>
```

*Diagnosis: `Filter hinzufügen` is 17 characters against `Add filter`'s 10; `h-9` plus
`whitespace-nowrap` guarantees a clip rather than a reflow.*

### 10.2 CJK

- **Line-height 1.7 minimum** for body text (1.75–1.8 is better). CJK glyphs fill their
  em box completely, so 1.5 leaves almost no gap between lines.
- **No `letter-spacing`** — it breaks the character grid. **No `text-transform`** — no case.
  **No italic** — synthesized slant on CJK is not a convention and reads as a rendering
  fault; use a weight change or a bracket instead.
- **No `overflow-wrap`/`word-break` hacks needed** — CJK breaks between characters
  natively. Use `line-break: strict` so leading punctuation is not orphaned.
- **Font stack must name a CJK family** or the system fallback will differ from the Latin
  face mid-sentence, with different metrics per line. The `system-ui` stack solves this for
  free; a Latin-only webfont does not.
- Numerals and Latin words inside CJK text stay in the Latin face — that is correct, not
  a bug.

### 10.3 RTL: logical properties

Set `dir="rtl"` on `<html>` and the whole layout must mirror. It only mirrors if you never
wrote `left` or `right`. Replace on sight:

| Never | Always | Tailwind |
|---|---|---|
| `margin-left` / `margin-right` | `margin-inline-start` / `margin-inline-end` | `ms-*` / `me-*` |
| `padding-left` / `padding-right` | `padding-inline-start` / `padding-inline-end` | `ps-*` / `pe-*` |
| `border-left` / `border-right` | `border-inline-start` / `border-inline-end` | `border-s-*` / `border-e-*` |
| `left` / `right` | `inset-inline-start` / `inset-inline-end` | `start-*` / `end-*` |
| `text-align: left` / `right` | `text-align: start` / `end` | `text-start` / `text-end` |
| `margin-top` / `-bottom` (when block direction may change) | `margin-block-start` / `-end` | `mt-*` / `mb-*` are fine for LTR+RTL; only vertical scripts need these |
| `border-top-left-radius` | `border-start-start-radius` | (arbitrary value) |
| `float: left` | `float: inline-start` | — |
| `overflow-x` on a scroller | `overflow-inline` where supported; otherwise keep `overflow-x` and test | — |

Also: shorthands `margin-inline: 0 16px`, `padding-inline`, `inset-inline`, `border-inline`
all take start/end pairs. Directional **icons** must flip too — chevrons, back arrows,
progress arrows, and the "next" affordance. Do not flip: clocks, media play buttons,
checkmarks, logos, or anything showing a real-world object.

`references/layout.md` section 4.3 owns the layout half; this table is the text half.

### 10.4 `rem`, user font scaling, and minimum sizes

- **Every `font-size` in `rem`.** `px` font sizes ignore the browser's default-font-size
  setting, which is the control a low-vision user actually changes. Zoom works either way;
  the font-size setting only affects `rem` and `em`.
- Never set `:root { font-size: 62.5% }` to make `1rem = 10px`. It multiplies the user's
  chosen size by 0.625.
- `line-height` unitless, `max-width` for measure in `rem` or `ch` — both scale with the
  root size. `max-width` in `px` does not, so at 200% root size the measure halves in
  characters.
- **Minimum 12px** for anything a user reads to complete a task. `13px` is the floor for
  body text in `compact` density (`references/purpose.md` section 5).
- **11px is acceptable only** for non-essential decoration whose information is available
  elsewhere: an axis tick label duplicated in the tooltip, a chart's unit annotation, a
  watermark. It must still meet 4.5:1 contrast. If removing it loses information, it is
  not non-essential and it must be 12px or larger.
- Below 11px, nothing. Ever.

### 10.5 Zoom and text spacing

| Success criterion | Requirement | How type breaks it |
|---|---|---|
| **SC 1.4.4 Resize text** (AA) | Text scales to 200% with no loss of content or function | Fixed `height` on a text container; `overflow: hidden` on a box sized for one line; `vw`-only `clamp()` (which does not respond to text zoom at all) |
| **SC 1.4.10 Reflow** (AA) | Content reflows to a 320px-wide viewport (= 400% zoom at 1280px) with no two-dimensional scrolling | Multi-column prose; a fixed-width sidebar of labels; a `min-width` on a text block |
| **SC 1.4.12 Text spacing** (AA) | No loss of content when the user sets `line-height: 1.5×`, paragraph spacing `2×`, `letter-spacing: 0.12em`, `word-spacing: 0.16em` | Any container that clips; `!important` on `letter-spacing` or `line-height`, which blocks the user stylesheet |

For a fluid heading, always include a `rem` term so the value still responds to root font
size:

```css
/* WRONG — vw only: at 200% text zoom this heading does not grow at all. */
h1 { font-size: clamp(24px, 4vw, 36px); }

/* RIGHT — the middle term includes rem, so both zoom and font-size settings work. */
h1 { font-size: clamp(1.5rem, 1.25rem + 1.25vw, 2.25rem); }
```

Full WCAG mapping in `references/accessibility.md`.

---

## 11. Font loading

If §1.1 applies, skip this section entirely — the `system-ui` stack has no loading
behavior, no shift, and no budget. That is the escape hatch, and taking it is the right
call more often than not.

### 11.1 `font-display`

| Value | Behavior | Use |
|---|---|---|
| `optional` | ~100ms block period, **no swap period**. If the font is not ready, the fallback is used for the whole page load (the font is still cached for the next navigation). Zero layout shift | **Body and UI text.** The default choice |
| `swap` | ~100ms block, then the fallback renders and is **replaced** whenever the font arrives — a visible reflow, possibly seconds in | A brand display face where the exact letterforms are the point, paired with §11.3 metric matching |
| `fallback` | Short block, short swap window, then locks to whatever it has | Rarely the right answer; `optional` is more predictable |
| `block` | Invisible text for up to ~3s | **Never** for body text. This is the flash-of-invisible-text bug |

### 11.2 Preload

Preload only the files needed for first paint — usually one variable file, one weight
range, Latin subset. `crossorigin` is **required** even for same-origin fonts (fonts are
fetched in CORS mode); without it the preload is discarded and the file is fetched twice.

```html
<link rel="preload" href="/fonts/inter-var-latin.woff2" as="font"
      type="font/woff2" crossorigin>
```

Preloading more than two font files delays the first contentful paint by competing with
CSS. Two is the cap.

### 11.3 The metric-compatible fallback

`swap` causes layout shift because the fallback and the webfont have different metrics:
different x-height, different advance widths, different ascent/descent. Fix it by
declaring a second `@font-face` that *is* a local system font, scaled to match:

```css
@font-face {
  font-family: "Inter Fallback";
  src: local("Arial"), local("Helvetica Neue");
  size-adjust: 107%;          /* scale so x-heights match — measure, do not guess */
  ascent-override: 90%;
  descent-override: 22%;
  line-gap-override: 0%;
}
body { font-family: Inter, "Inter Fallback", system-ui, sans-serif; }
```

`size-adjust` multiplies the fallback's glyph outlines and advances, so the line count and
line lengths match the real font and nothing moves when it swaps in.

**How to get the number**, rather than copying it: render `x` at 100px in both faces,
measure the x-height of each, and set
`size-adjust = (webfont x-height ÷ fallback x-height) × 100%`. Do the same for
ascent/descent from the font's own metrics divided by its units-per-em. The ≈107% above is
the measured Inter-over-Arial value; treat it as approximate and verify. Some build
frameworks compute these automatically for self-hosted fonts — if yours does, use that
rather than hand-maintaining the numbers.

Verify the result: reload with the font blocked in devtools and confirm the text occupies
the same number of lines with the same break points. If it does, CLS from fonts is 0.

### 11.4 Subsetting and file count

| Rule | Value |
|---|---|
| Format | `woff2` only. No `woff`, `ttf`, `eot`, or `svg` fallbacks |
| Files | **≤ 2.** One variable text file, optionally one mono. Static weights = one file each, which is how you get to six |
| Subset | Latin (+ Latin-ext if the product ships European languages). Declare it: `unicode-range: U+0000-00FF, U+0131, U+2000-206F, U+2074, U+20AC, U+2122, U+2212;` |
| Budget | ≤ 150 KB total for all fonts |
| Self-host | Yes. A third-party font CDN adds a DNS lookup, a connection, and a privacy question; it is not shared-cached across sites any more |

Do not load a CJK webfont subset for a UI. A single CJK weight is 3–8 MB before
subsetting; the OS already has one.

---

## 12. Type audit checklist

Ten items. Run all ten before calling any screen done. A "no" is a blocking finding, not a
note. This is the type portion of Gate 3; the rest is in `references/affordances.md`.

| # | Test | Pass condition | Common failure |
|---|---|---|---|
| 1 | **Count the sizes** — `rg -o 'text-\[[0-9]+px\]\|font-size:\s*[0-9.]+' <path> \| sort -u` | Every size is on `12·13·14·16·18·20·24·30·36·48`; **≤ 5** distinct sizes on one screen; no two within 2px | `text-[15px]`, and 13/14/15 all present (§3) |
| 2 | **Count the weights** | ≤ 3 loaded, ≤ 2 on one screen; no 300; no 700 outside `brutalist-clarity`; no faux bold (test with `font-synthesis: none`) | A 700 that is synthesized from 400 (§6.2) |
| 3 | **Count the families** | ≤ 2 text families + 1 mono; the sans/serif role split, if any, has zero leaks into controls or numbers | Serif on a button or a table cell (§2.2) |
| 4 | **Leading matches size** | Body/small ≤ 16px at 1.5 (1.38–1.43 in `compact`); 20px at 1.4; 24px at 1.3; ≥ 32px at 1.1–1.2; all-caps at 1.2; CJK ≥ 1.7; unitless everywhere | One `line-height: 1.5` applied to a 36px heading (§4) |
| 5 | **Measure** — count characters on the longest line of every paragraph at 1440px and 2560px | 45–75 characters. `max-width` present on all prose | No `max-width`, giving ~170 characters (§5.3) |
| 6 | **Numbers** — scroll a numeric column; watch a live counter for 10s | Every column and every changing number has `tabular-nums` and right alignment; fixed decimal count per column; no `tabular-nums` on prose | A `9 → 10` counter shifting its neighbors (§7.2) |
| 7 | **Caps and tracking** | No all-caps string over 3 words; caps have `0.02–0.06em` tracking and `1.2` leading; body has no `letter-spacing`; ≥ 32px has `-0.01` to `-0.03em`; caps live in CSS not HTML | An uppercase sentence in the DOM (§8) |
| 8 | **Longest realistic string** in every label, cell, and heading | Truncates with a visible ellipsis + full value on hover **and** focus, or wraps; `min-width: 0` on flex items; long IDs use `overflow-wrap: anywhere`; nothing overflows | Missing `min-width: 0`, so `truncate` does nothing (§9.1) |
| 9 | **+40% label padding and `dir="rtl"`** | No clipping, no `whitespace-nowrap` on wrapping controls, no fixed heights on text; every directional property is logical (§10.3) | `Filter hinzufügen` clipped by `h-9 whitespace-nowrap` (§10.1) |
| 10 | **200% text zoom and 400% zoom at 1280px** | All sizes in `rem`; no clipping, no overlap, no horizontal scroll; fluid steps include a `rem` term; nothing under 12px except sanctioned non-essential labels | `clamp(24px, 4vw, 36px)`, which ignores text zoom (§10.5) |

Then run Gate 4:

```bash
python scripts/tokens.py contrast --tokens assets/tokens/<theme>.json
python scripts/audit_ui.py <file-or-dir>
```

Both exit 0. Note the trap in `references/craft.md` section 8: 13px `text-subtle` meta text
is **body text** under WCAG SC 1.4.3 and needs **4.5:1**, not 3:1. Large-text 3:1 applies
only at ≥ 24px, or ≥ 18.66px when the weight is 700 or heavier — which, given §6.1, means
almost nothing in these systems qualifies as large text. Assume 4.5:1.
