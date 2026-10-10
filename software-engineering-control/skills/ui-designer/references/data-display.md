# Data display — numbers, dates, charts, cards

This file owns every decision about *showing* data: which representation answers the question,
how numbers and dates are formatted, what a KPI must carry, the chart rules, cards vs tables,
export and print. Loaded in Mode C and Modes D/E whenever a value, chart, or card grid appears.
Table *mechanics* — sort, selection, sticky headers, resize, keyboard — belong to
`references/components/table.md`; this file decides what goes in the cells. Every value comes
from `references/tokens.md`: no literal hex, px, or duration.

---

## 1. Pick the representation from the question

Ask "what sentence does the user want to finish?", then read the row. Never pick by what looks
impressive.

| The user's question | Representation | Not this, because |
|---|---|---|
| "What is the value for *this specific* row?" | Table, sortable, searchable | A chart cannot be read to 4 digits |
| "Which of these is biggest?" (2–12 categories) | Horizontal bar, sorted descending | Pie: angles judged worse than lengths. Column: labels collide |
| "Is it going up?" (≥ 7 ordered points) | Line, one per series | Bars over time make the reader compare heights instead of following a slope |
| "What makes up the total?" | 100% stacked bar, total stated | Pie — see below |
| "How are values spread?" | Histogram, bin width labelled | A mean hides bimodality; a box plot needs training |
| "Does X move with Y?" | Scatter, X = the controlled thing | Two lines on two y-axes (§5) |
| "What is the number right now?" | Big number + delta + sparkline (§4) | A gauge: a whole card to encode one value badly |
| "How many in each state?" (2–6) | Labelled count row: `184 open · 12 blocked · 9 done` | A donut with a legend: three saccades for three numbers |
| "Where is this happening?" | Map **only if** the geography's shape is the answer, else a bar by region | A choropleth encodes population, not rate, unless normalised |
| "What changed between two points?" | Dumbbell, or paired before/after bars | An animation the reader cannot re-watch |

**The case against pie charts, once.** A pie asks the reader to compare angles and areas; a bar
asks them to compare lengths on a shared baseline. Length on a common scale is the most
accurately judged encoding and angle/area is near the bottom, so the same data costs more reader
error in a pie. One acceptable case: **≤ 3 slices and the question is "is this roughly half?"**
Anything with a legend, per-slice percentage labels, or 4+ slices is a sorted bar chart that has
not been converted yet.

---

## 2. Numbers

### 2.1 Precision discipline

Pick decimals from what the reader can *act on*, then hold it constant down the whole column;
precision varying row to row destroys the digit column.

| Quantity | Dec. | Quantity | Dec. |
|---|---:|---|---:|
| Counts, people, events → `1,284` | 0 | Rate or multiple → `1.8×` | 1 |
| Money under 10 → `$4.99` | 2 | Latency ms → `240 ms` | 0 |
| Money ≥ 10,000 → `$128,400` | 0 | Latency s → `1.24 s` | 2 |
| Percent of a whole → `34%` (1 dp only if sub-1% moves matter) | 0 | Bytes → `4.2 GB` | 1 |

**Never show more precision than the measurement carries.** 1 of 3 items is `33%`, not
`33.333333%`. A rate from 12 sessions is `1 of 12` — a decimal on a denominator under 100 is a
claim you cannot support.

### 2.2 Alignment and figures

```css
/* RIGHT */ .num { text-align: right; font-variant-numeric: tabular-nums; }
/* WRONG */ .num { text-align: left; }
```
*Diagnosis: proportional digits make `1` narrower than `8`, so every row starts the number at a
different optical position and the column cannot be scanned; left-aligning puts the least
significant digit in a ragged edge, the one place the eye needs a straight line.* Numbers right,
text left, header cell aligned like its data. No cross-browser CSS aligns on the decimal point —
get it by padding every value to the **same decimal count** (`4.50`).

### 2.3 Thousands separators and compact notation

Group from 5 digits up (`9999`, then `10,000`). Locale decides the separator: use
`Intl.NumberFormat`, never a hand-rolled regex, or German and French readers see wrong values.

Compact notation (`12.4K`, `1.2M`, `3.4B`, one decimal) is allowed **only** at ≥ 10,000 and **only**
where width is fixed and values are not compared digit-for-digit: stat cards, axis ticks, sparkline
endpoints, chips. Banned in table cells, inputs, totals, and exports. Wherever you compact, the
exact value stays reachable.

```html
<!-- RIGHT --> <span title="1,284,507 sessions">1.28M</span>
<!-- WRONG --> <span>1.28M</span>
```
*Diagnosis: the reader who needs the exact figure has no path to it, and a screen reader
announces "one point two eight M".*

### 2.4 Money

- **Never a float.** Store and transport integer minor units (cents); format at the edge. `0.1 + 0.2` is `0.30000000000000004`, and a summed column will be visibly off.
- **Always the currency.** Bare symbol (`$1,284.00`) only in a single-currency view that says so. Multi-currency views use the ISO code: `USD 1,284.00`, `EUR 1,190.00`.
- **Never sum a column mixing currencies.** Convert with a shown FX rate and as-of date, or give per-currency subtotals.
- Negatives follow the domain: accounting `(1,284.00)`, everything else `-1,284.00`. One per product.

### 2.5 Percentages and deltas

A percentage with no baseline is not a fact: `34%` → `34% of 1,284 sessions`.

**Percent vs percentage point.** A rate moving 20% → 25% is **+5 pp** and **+25% relative**. Say
which; this is the most common data-display error in dashboards. A delta carries five things: sign,
magnitude, unit, comparison window, and whether up is good.

```html
<!-- RIGHT -->
<span class="delta delta--bad" aria-label="up 12 percent versus last week">
  <svg aria-hidden="true" …></svg>+12% vs last week</span>
<!-- WRONG -->
<span style="color:#16a34a">12%</span>
```
*Diagnosis: WRONG conveys direction by color alone (fails 1.4.1), has no sign so `12%` could be a
level, names no comparison window, hard-codes a hex, and paints a churn increase green because the
component assumed rising = good.* For latency, cost, churn, and error rate, up is `danger` — expose
that as a prop (`goodDirection: 'up' | 'down' | 'none'`), never infer it from the sign.

### 2.6 Zero, null, and unknown are three displays

| Meaning | Display | Note |
|---|---|---|
| Measured, and it is zero | `0`, same font, same alignment, `text` | Never blank a zero; blank reads as "no data" |
| Does not apply to this row | `—` em dash in `text-subtle` + visually hidden "not applicable" | An em dash alone may announce as nothing |
| Not known / not yet measured | The word: `Pending`, `Not measured`, `text-subtle` | Never `0`, never `null`, never `N/A` if you can name the reason |

Wrong: `-` for all three. It hides a real zero, invents a value never collected, and makes an outage
look like a quiet day.

---

## 3. Dates, times, durations

**Absolute ISO in every data context.** `2026-07-28`, `2026-07-28 14:32:07 UTC`. Never `07/28/26` —
half the world reads it as 28 July and the other half as nothing valid.

| Context | Format |
|---|---|
| Table column, log line, audit trail, export | `2026-07-28 14:32:07 UTC` |
| Activity feed / "last synced", under ~7 days | `4 min ago` — absolute in `title` and in `<time datetime>` |
| Older than ~7 days | `21 Jul 2026` (always the year; a missing year is a bug in January) |
| Chart axis within a day / across days | `14:00` / `21 Jul` |

**Relative time expires at ~7 days.** "43 days ago" makes the reader do arithmetic to recover a
date they could have read. It is also stale the moment it renders — either tick it or do not claim
a granularity finer than the tick.

**State the timezone whenever the viewer's zone could differ from the data's** — once per view, not
per cell: a header saying `All times UTC` or `All times local (UTC+02:00)`, plus a switch. A bare
local time in a multi-region tool causes real incidents: two people read one timeline hours apart.

**Durations by magnitude, max two units, drop empty units.** `< 1 s` → `240 ms`; `1–60 s` →
`1.24 s`; `1–60 min` → `4 m 12 s`; `1–24 h` → `3 h 14 m`; `> 1 day` → `2 d 3 h`. Wrong:
`0.0041 h`, `194 min`, `1 d 0 h 0 m 3 s`.

**Ranges.** En dash with spaces; collapse shared parts; state inclusivity and granularity:
`21 – 28 Jul 2026`, `Last 30 days (1 – 30 Jun 2026, inclusive)`. A range labelled only "last 30
days" with no endpoints cannot be reproduced tomorrow.

---

## 4. KPI and stat display

Six parts. Missing any of the first four makes it decoration.

| Part | Example | Required |
|---|---|---|
| Label | `Checkout conversion` | yes |
| Value / Unit | `3.42` / `%` | yes / unless dimensionless |
| Comparison | `+0.31 pp vs prior 7 days` | yes |
| Timeframe | `7 days ending 2026-07-27` | yes |
| Source / as-of | `Warehouse, refreshed 06:00 UTC` | yes when data can be stale |

**A number with no comparison is not information.** `3.42%` cannot be judged — the reader does not
know whether that is a triumph or an outage. Use at least one of four comparisons, named in words:
**prior period** (same length, say the length); **target or plan** (show distance to it, not just
the value); **peer or segment** (this cohort vs all); **normal range** (a band from history — the
only one that says whether a move is noise).

```html
<article class="rounded-md border border-border bg-surface-raised p-4">
  <h3 class="text-caption font-semibold uppercase tracking-wide text-text-muted">
    Checkout conversion</h3>
  <p class="mt-1 flex items-baseline gap-1">
    <span class="text-h1 font-semibold tabular-nums text-text">3.42</span>
    <span class="text-body text-text-muted">%</span></p>
  <p class="mt-1 text-body-sm text-ok"><svg aria-hidden="true" class="inline size-3" …></svg>
    +0.31 pp <span class="text-text-muted">vs prior 7 days</span></p>
  <svg role="img" aria-label="Daily conversion 1 Jun–27 Jul: rose from 2.9% to 3.4%"
       class="mt-3 h-8 w-full" …></svg>
  <p class="mt-2 text-caption text-text-subtle">
    7 days ending 2026-07-27 · warehouse, refreshed 06:00 UTC</p>
</article>
```

Failure modes this avoids: a giant number with nothing else; a coloured arrow with no sign or
window; `+0.31%` where the truth is `+0.31 pp`; a sparkline with no described range; a stale figure
with no as-of. Label copy rules: `references/content.md`.

---

## 5. Charts, practically

**Bars start at zero. No exceptions.** A bar encodes value as length, so a truncated axis multiplies
the apparent difference by an arbitrary factor. A **line** axis may be truncated when the metric is
bounded and variation is small relative to level (CPU 94–99%, an exchange rate, a temperature) —
then label the axis with its real minimum and do **not** fill the area, because fill reintroduces
the length encoding you just invalidated.

**No dual y-axes.** Two independent scales let the author choose where the lines cross, so the
correlation becomes a design decision. Instead: index both series to 100 at t₀ on one axis; or
small multiples (two charts, shared x-axis, stacked); or one chart plus a stated correlation.

**Direct labelling beats a legend.** Put the series name at the end of its line or inside its bar;
a legend costs a saccade and a color-match per lookup. Use one only above 4 series or when marks
are too dense to label — then order it as the series appear at the right edge, not alphabetically.

**Order and count.** Nominal categories: sort by value descending, longest bar at top. Ordinal or
time: natural order, never sorted by value. Max **6–8 series**; past that show top 5 plus a
computed `Other`, or switch to small multiples. Never ask a reader to separate 11 hues.

**Gridlines and ink.** Horizontal gridlines only, 4–6, `border` at 1px. No vertical gridlines on a
categorical chart. Zero line at `border-strong` so bars have an anchor. Delete the chart border,
the plot-area fill, and every third tick label before adding anything.

**A data table sits behind every chart** — the accessibility answer and the "exact number" answer
at once.

```html
<figure>
  <svg role="img" aria-label="Weekly signups 1 Jun–27 Jul 2026: rose from 412 to 1,284,
       dipping in the week of 22 Jun."></svg>
  <figcaption>Weekly signups · 7-day buckets · UTC</figcaption>
  <details><summary>View as table</summary>
    <table><!-- same numbers, ISO dates, unformatted values --></table></details>
</figure>
```

**Color.** Palette rules, ramp steps, and colorblind-safe sequences: `references/color.md`.
Non-negotiable here: never red-vs-green as the only difference (≈8% of men cannot separate them);
encode by position and direct label first, hue last; add a dash pattern or marker shape for
anything printed; every series stroke ≥ 3:1 against the plot background.

**The four chart states** — this is where the happy-path habit shows most.

| State | What to draw |
|---|---|
| Empty, no data ever | Axes at final size, plot empty, one `text-muted` line: what produces data and the action that starts it |
| Empty, filtered to nothing | Different message: name the filters, offer `Clear filters`. Never the first-run copy |
| Loading | Skeleton at **final** dimensions with axes drawn, `surface-sunken` bars, no spinner over a blank box. Reserve the height so nothing shifts |
| One data point | Do not draw a line through one point: the number large, plus `1 of 30 days reported` |

Also missed: the **in-progress last bucket**. Today's partial day beside complete days always looks
like a crash. Hatch it and label it `in progress`, or drop it.

---

## 6. Lists and cards

| Card grid when | Table when |
|---|---|
| The object has an image or avatar that identifies it | Values are compared across items |
| Fields are heterogeneous (some items have a badge, some don't) | Fields are homogeneous; every item has every field |
| ≤ ~24 items and browsing is the point | > 24 items, or sorting/filtering is the point |
| The action is "open one of these" | The action is "find the outlier in column 3" |
| Under 640px, where a table would scroll sideways | The user scans one column top to bottom |

A card grid is *worse* than a table whenever the user compares numbers: values land at a different
x-position in every card, so there is no column to scan. Three cards in a row each holding a number
is the canonical generated-UI tell (`references/generated-ui-tells.md`).

**Card anatomy, in order, nothing else:** optional media at a fixed aspect ratio (so the grid does
not jitter as images load); title of 1–2 lines, truncating at 2; one or two metadata lines; at most
one status indicator; at most one action zone.

**The clickability rule.** A card is **either** exactly one target **or** a plain container
with individually labelled controls. Never a nest.

```html
<!-- WRONG -->
<a href="/orders/8841" class="card"><h3>Order 8841</h3>
  <button onclick="archive(8841)">Archive</button></a>
<!-- RIGHT -->
<div class="card"><h3><a href="/orders/8841">Order 8841</a></h3>
  <button type="button" aria-label="Archive order 8841">Archive</button></div>
```
*Diagnosis: an interactive element inside a link is invalid, gives the keyboard user two overlapping
targets with undefined activation, and makes the mouse user's click depend on pixels. RIGHT has two
named targets and a predictable tab order.* For a whole-card hit area, wrap the card in the link and
move every action to a row below it or into a menu with its own trigger.

---

## 7. Hierarchy inside data

- **Totals.** Bottom when rows are a ledger scanned through; top when the total *is* the answer and rows are evidence. Long tables get a sticky total row at the `sticky` z-layer. A total states what it totals (`Total, 1,284 orders`) and either reflects the active filter or says it does not.
- **Subtotals** get their own row style: `surface-sunken` fill, weight 600, label in the first cell. Bold alone reads at a glance as just an important data row.
- **Grouped rows.** Group header is one cell spanning all columns with name and count (`Europe · 41`). Non-focusable if it cannot collapse; a real `<button>` with `aria-expanded` if it can.
- **Expandable detail.** Chevron in the first cell, rotated over `fast` (120ms); child rows indented one space step; child rows are never reordered by a sort on the parent grid — sorting either collapses everything or sorts within groups, and you must say which.
- **Aggregate/detail toggle.** A two-option segmented control labelled with the real granularity (`Daily` / `Weekly`), not `Summary` / `Detail`. Put the choice in a URL query param so the view is shareable, and keep y-axis units labelled — daily→weekly changes the numbers 7× and readers do not notice.

---

## 8. Long values, IDs, and codes

| Value type | Truncation | Font |
|---|---|---|
| Hash, SHA, ARN, UUID — both ends informative | **Middle**: 6 leading + 4 trailing, `a3f9c1…8b7e` | monospace, tabular |
| Person or file name | End, `text-overflow: ellipsis` | body |
| URL | Middle, keeping scheme+host and last path segment | monospace |
| Error code, license key, API key | None; wrap or scroll | monospace |

- **A copy button on every identifier**, labelled (`Copy order ID`), with a success state that is text, not only a color.
- **Selection must yield the real value.** Never build truncation by slicing the string in JS — the DOM then contains a value that is not the value.

```html
<!-- WRONG: the user copies "a3f9c1…8b7e", which matches nothing -->
<span>{id.slice(0,6) + '…' + id.slice(-4)}</span>
<!-- RIGHT: full value in the DOM, visual truncation only -->
<span class="font-mono truncate" title={id}>{id}</span>
<button type="button" onClick={() => copy(id)} aria-label="Copy full ID">Copy</button>
```
*Diagnosis: WRONG makes the primary use of an ID — pasting it into a search box or a ticket —
impossible, and no audit catches it because the markup is valid.* For true middle truncation, keep
the whole string in the DOM and hide the middle with two spans; or accept end truncation. Never
mutate the copyable text. Never `user-select: none` on a value, and never a tooltip as the *only*
path to the full value: hover does not exist on touch, so expose it on focus or in a detail view.

---

## 9. Density and scanning

**Five techniques that make a dense table readable:**

1. Right-align + `tabular-nums` on every numeric column, padded to constant decimals, so digits form a real column.
2. Choose **one** row separator: a 1px `border` rule per row, *or* a zebra wash at `neutral-100`. Both is graph paper. Plus a hover wash (`neutral-100`; `neutral-800` in dark).
3. Order columns by scan priority: identity, then the one number being compared, then status, then timestamps and metadata. The eye returns to a fixed left edge.
4. Cap column widths so text truncates instead of reflowing rows to two lines — one 3-line row destroys the rhythm of the 40 rows around it.
5. Cut non-data ink: no vertical rules, no per-cell borders, header row as `caption` weight 600 on `surface-sunken`, row height from the density token (compact 32 / default 40 / comfortable 48).

**Three that make it worse:**

1. **Shrinking the font below 13px to fit more.** 12px is the floor, 13px is compact body; smaller trades all readability for a column that belonged in a detail view.
2. **Colour-coding cell backgrounds by status.** Ten pastel fills turn the table into confetti and still fail 1.4.1. One 8px status dot plus the word, in one column.
3. **Adding columns instead of a detail view.** Past ~9 columns each new one costs the readability of all the others. Overflow goes to a row-expand or a side panel.

---

## 10. Export and print

**A CSV export is a data contract, not a screenshot.** It must contain:

- ISO-8601 with offset: `2026-07-28T14:32:07Z`. Never the rendered "4 min ago".
- **Raw numbers**: no thousands separators, `.` decimal, no `%`, no currency symbol, no compact notation. `0.0342`, not `3.42%`.
- Currency and unit as **their own columns** (`amount_minor`, `currency`).
- A stable machine-named header row in view order (`order_id`, `created_at`, `amount_minor`); column order must not change when the user reorders the UI.
- One row per record. No merged cells, no subtotal rows, no blank spacers.
- RFC-4180 quoting for any field containing a comma, quote, or newline; UTF-8 (BOM if Excel is a target); one consistent line ending.
- The active filter reflected in the data **and** named in the filename: `orders_2026-07-01_2026-07-28_status-open.csv`.

```csv
order_id,created_at,customer,amount_minor,currency,status
8841,2026-07-28T14:32:07Z,"Nakamura, Rei",128400,USD,open
```
The same row done wrong: `8841,4 min ago,Nakamura Rei,"$1,284.00",Open` — unsortable date, a
lost comma in the name, a number that is now a string, no currency column.

**Print stylesheet for a report.** Ship it; it is a finished edge (SKILL.md §6).

```css
@media print {
  @page { margin: 16mm; }
  nav, .filters, .toolbar, .pagination, button { display: none; }
  .app { position: static; overflow: visible; }      /* kill sticky/fixed */
  body { background: #fff; color: #000; }
  thead { display: table-header-group; }             /* repeat header per page */
  tr, figure, .card { break-inside: avoid; }
  .truncate { overflow: visible; text-overflow: clip; white-space: normal; }
  .print-header { display: block; }   /* title, active filters, generated-at, URL */
}
```

Also: force the light theme for print (a dark-console screen prints as a black rectangle); print
the chart *and* its data table; expand every truncated value; put the active filters and the
generated-at timestamp in the printed header, because a report with no filter statement is
unreproducible. CSS-counter page numbers have uneven support — if they matter, render server-side.

---

## 11. Checklist — all twelve, before a data view ships

1. Every representation answers a stated question from §1; no pie above 3 slices.
2. Every numeric column: right-aligned, `tabular-nums`, constant decimal count.
3. Compact notation only where §2.3 allows, and the exact value is reachable.
4. Money is integer minor units, carries its currency, and no column sums two currencies.
5. Every percentage names its baseline; every rate change says `pp` or `relative`.
6. Every delta has sign, comparison window, a non-color direction cue, and the correct good-direction for cost / latency / churn.
7. Zero, not-applicable, and unknown render as three distinct things.
8. Dates are ISO in data contexts; relative only under 7 days with the absolute available; the timezone is stated once per view.
9. Every KPI has label, value, unit, comparison, timeframe, and as-of.
10. Bar axes start at zero; no dual y-axis; ≤ 8 series; a data table behind every chart; the empty / filtered-empty / loading / single-point states all specified.
11. Cards are one target or none — no interactive element inside a link.
12. IDs are copyable in full (no JS-sliced text); a CSV export exists with ISO dates and raw numbers; a `@media print` block exists.

Then run Gate 4: `python scripts/audit_ui.py <dir>` and `python scripts/tokens.py contrast --tokens
assets/tokens/<theme>.json`. Chart strokes and `text-subtle` on `surface-sunken` fail most often.
