# Purpose — Mode A (Frame)

This file owns **Mode A**: turning a request for an interface into the four
decisions that every later decision depends on. It is loaded before any design,
token, or code work, and it is the only file that may be read before
`assets/templates/ui-brief.md` is filled. Nothing here is about how things look;
it is about what the thing is for, and therefore what "correct" means.

---

## 1. Why purpose comes first

Purpose determines exactly four things, and each one is unrecoverable if guessed
wrong: **density** (a compact 32px row for a trader vs. a 48px row for a
one-handed phone user — get it wrong and you either waste the screen someone
stares at for eight hours or you build targets a thumb cannot hit), **style
system** (one of the nine in `references/style-systems.md`, chosen from the job,
never from taste), **which affordances are critical** (a docs site that blocks
text selection is broken; a kiosk that requires a keyboard is unusable; neither
problem exists in the other product), and **what "done" means** (a marketing page
is done when one CTA converts; a data tool is done when 10 000 rows sort in under
100ms and the filtered-empty state offers to clear the filter). A weaker model
that skips this section will default to marketing-site whitespace, a centered
`max-w-4xl` container, and 16px text — which is correct for exactly one of the
eight archetypes below.

---

## 2. The intake brief

Gate 1 requires `assets/templates/ui-brief.md` filled before design. These are its
questions, verbatim from SKILL.md. (SKILL.md says "six empty slots"; it counts
device and environment as one. Answer them separately anyway — they diverge
often, as in "desktop Chrome, in a sunlit warehouse".)

Ask all seven in **one message**, as a numbered list, with your proposed default
next to each so the user can reply "1, 3 as stated, rest default". Do not ask
them one at a time across seven turns.

### 2.1 Who uses this?

*Why it changes the design:* expertise sets density, label verbosity, and whether
you may use jargon or keyboard-only paths.

| Answer | Consequence |
|---|---|
| "Three internal ops engineers, trained, daily" | compact density, jargon allowed, keyboard shortcuts are a feature, no onboarding, no tooltips explaining obvious fields |
| "Anyone who lands on the page from a search" | comfortable density, zero jargon, every term defined inline, no shortcuts, progressive disclosure |

### 2.2 How often do they use it?

*Why:* frequency decides whether to optimize for learnability or for speed after
learning. These are opposites.

| Answer | Consequence |
|---|---|
| "40 times a day" | persistent controls (no hidden menus for frequent actions), keyboard first, remembers last state, short labels, no confirmation dialogs on reversible actions — use undo |
| "Twice a year" | self-describing controls, no memorized shortcuts, confirmation before anything destructive, re-explains context every time, nothing depends on remembered state |

### 2.3 On what device?

*Why:* pointer type sets minimum target size; viewport sets layout; input method
sets the whole keyboard model.

| Answer | Consequence |
|---|---|
| "Two 27-inch monitors, mouse and keyboard" | multi-column, 32px rows legal, hover affordances legal (with a non-hover fallback), tables up to 40 columns, side-by-side panels |
| "iPhone SE in one hand" | single column at 320px, ≥44×44px targets, primary action in the bottom third, no hover-only anything, `env(safe-area-inset-bottom)` respected |

### 2.4 In what environment?

*Why:* the environment overrides every other decision. Full list in section 6.

| Answer | Consequence |
|---|---|
| "Quiet office, controlled lighting" | normal contrast targets (4.5:1 body), subtle borders legal, sound feedback legal |
| "Outdoors, gloved hands, direct sunlight" | 7:1 body contrast, `border-strong` everywhere instead of `border`, ≥64×64px targets, no gestures requiring precision, no reliance on thin 1px lines |

### 2.5 What is the single primary action?

*Why:* exactly one control per screen gets `accent` as its background. Everything
else is secondary or tertiary. If the answer names two actions, the screen is two
screens, or one of them is secondary — say which.

| Answer | Consequence |
|---|---|
| "Start a free trial" | one filled accent button, repeated at top and bottom with the *same* label, nothing else filled; page measured by clicks on it |
| "Find the one failing order among 8 000" | no filled accent button at all; the primary action is *search + filter*, so the filter bar is the visual center and gets the top of the layout |

### 2.6 What data volumes are realistic — 0, 1, 10, 10 000?

*Why:* volume decides pagination vs. virtualization vs. neither, and it is the
single most common omission. Design the 0 case and the 10 000 case first; the 10
case designs itself.

| Answer | Consequence |
|---|---|
| "Usually 3–8 items, never more than 20" | no pagination, no search box, no virtualization; a plain list; sort is optional; empty state is the most-seen state and must be designed properly |
| "10 000 rows, 30 columns, grows daily" | virtualization, server-side sort/filter, sticky header, column min-widths, a result count *and* a total, URL-persisted filter state, a defined too-much-data state |

### 2.7 What does "finished" mean?

*Why:* this is the acceptance test. Without it, "done" is decided by whoever gets
bored first. It must be checkable by someone other than you.

| Answer | Consequence |
|---|---|
| "A support agent resolves a ticket without opening the database" | finished = the 6 fields they need are on one screen, copyable, with no navigation; measured by a walkthrough of one real ticket |
| "It looks credible enough to demo to an investor Thursday" | finished = the happy path of 3 screens, at 1440px only, with realistic seeded content — and you say out loud that responsive, empty, and error states are deferred (see section 7) |

### 2.8 Defaults when the user will not answer

Never stall, and never silently invent. Write the assumption into the brief on a
line beginning `ASSUMED:` so it is visible and correctable.

| Slot | Default if unanswered |
|---|---|
| Who | one competent user, no training, not a developer |
| Frequency | weekly |
| Device | desktop 1440px **and** mobile 390px, both required |
| Environment | indoor office, no constraint |
| Primary action | ask again — this one may not be defaulted; a screen with no known primary action cannot be laid out |
| Volumes | 0, 1, 25, 500 |
| Finished | all Gate 2 states handled for the primary flow, Gate 4 exits 0 |

---

## 3. The 8 archetypes

Pick exactly one. If two fit, the product is two products with different
archetypes per area (a docs site with an embedded playground is `docs` plus an
`editor` region) — declare both and the boundary between them, and never mix
their densities inside one view (section 5).

| Archetype | Optimize for | Density | Row / base font / gap | Default style system | Session | Frequency |
|---|---|---|---|---|---|---|
| dashboard | scan speed | compact | 32 / 13 / 8 | `technical-dense` | 20s–2min | many times/day |
| data-tool | precision | compact | 32 / 13 / 8 | `technical-dense` | 10–45min | daily, work hours |
| marketing | conversion | comfortable | 48 / 16 / 16 | `soft-product` | 20–90s | once or twice ever |
| docs | reading | comfortable | 48 / 16 / 16 | `warm-editorial` | 2–15min | daily while stuck |
| editor | precision | default | 40 / 14 / 12 | `swiss-utility` | 20min–4h | daily |
| mobile-consumer | conversion | comfortable | 48 / 16 / 16 | `native-platform` | 20–120s | several times/day |
| internal-admin | throughput | default | 40 / 14 / 12 | `swiss-utility` | 3–20min | daily or weekly |
| kiosk | conversion | comfortable + 1.5× root scale | 48 / 16 / 16 | `high-contrast-a11y` | 30s–3min | once per person |

### dashboard

- **Primary goal:** answer "is anything wrong right now?" without clicking.
- **Session / frequency:** 20s–2min, many times a day, often on a second monitor.
- **Density:** compact — row 32px, base font 13px, gap 8px.
- **Style:** `technical-dense`. `dark-console` if it lives on a wall display or an
  ops room screen.
- **Top 3 affordances:** (1) a visible as-of timestamp and a distinct
  loading-refresh state, so a stale number is never mistaken for a live one;
  (2) status never by color alone — pair every color with a glyph or a word
  (WCAG 1.4.1); (3) skeletons that occupy the final dimensions so no tile shifts
  on load.
- **Top 3 mistakes:** a 2×2 grid of huge tiles that shows six numbers on a screen
  that could show forty; sparklines with no axis, no scale, and no last value;
  auto-refresh that silently replaces the number the user was reading.
- **Volumes to design for:** 6–12 tiles; sparklines of 30–90 points; top-N lists
  of 5–10 rows; at most one table of ≤50 rows. Also: the tile whose value is
  `0`, the tile whose value is `1 284 993`, and the tile whose data failed to
  load while its neighbours succeeded (partial state).

### data-tool

- **Primary goal:** locate, compare, and act on specific records among many.
- **Session / frequency:** 10–45min of focused work, daily, during work hours.
- **Density:** compact — row 32px, base font 13px, gap 8px.
- **Style:** `technical-dense`.
- **Top 3 affordances:** (1) sticky header, per-column min-width, right-aligned
  `tabular-nums` for every number; (2) active filters as removable chips with a
  count plus one **Clear all**, and filter state in URL query params so a view is
  shareable; (3) a keyboard path to every row action and to bulk selection —
  including a selection count and partial-failure reporting.
- **Top 3 mistakes:** one empty state reused for both "no records yet" and
  "your filter matched nothing" (they need different copy and the second needs a
  clear-filter button); a centered `max-w-4xl` container that wastes 60% of a
  1920px screen; truncating a value with no way to see or copy the full string.
- **Volumes to design for:** 0, 1, 25, and 10 000 rows; 8–40 columns; single cell
  values up to 200 characters; a 10 000-row export; a sort on a column where 90%
  of values are identical.

```html
<!-- WRONG: marketing whitespace in a data tool. 4 rows visible on a 900px screen. -->
<div class="mx-auto max-w-4xl p-12 space-y-6 text-base">
  <div class="rounded-xl p-6 shadow-lg">Order #10241 — $412.00</div>
</div>
```

```html
<!-- RIGHT: compact density. ~24 rows visible in the same space. -->
<table class="w-full text-[13px]">
  <tbody>
    <tr class="h-8 border-b border-[var(--border)] hover:bg-[var(--surface-raised)]">
      <td class="px-2">Order #10241</td>
      <td class="px-2 text-right tabular-nums">412.00</td>
    </tr>
  </tbody>
</table>
```

*Diagnosis: the wrong version costs 6× the vertical space per record and forces
the user to scroll and re-scroll to compare two rows. Comparison is the job.*

### marketing

- **Primary goal:** decide whether to try the product, then click one thing.
- **Session / frequency:** 20–90 seconds, once or twice in a lifetime.
- **Density:** comfortable — row 48px, base font 16px, gap 16px. Long-form body
  copy may step to the 18px size from `references/typography.md`; that is a type
  step, not a density change.
- **Style:** `soft-product`. Use `warm-editorial` when the page is
  content-led (long argument, essays, a founder's letter) rather than feature-led.
- **Top 3 affordances:** (1) one primary CTA, identical label everywhere it
  appears, stating what happens next ("Start a 14-day trial, no card" not "Get
  started"); (2) every `<img>` carries `width`, `height`, and meaningful `alt` so
  nothing shifts during load; (3) every scroll or entrance animation wrapped in a
  `prefers-reduced-motion: reduce` guard — see `references/motion.md`.
- **Top 3 mistakes:** three cards in a row where the third is filler; a gradient
  hero with glass panels standing in for an actual value proposition; a page that
  works at 1440px and breaks at 320px (WCAG 1.4.10 Reflow).
- **Volumes to design for:** 5–9 sections; 3–6 testimonials; 3–4 pricing tiers
  against a 12–20 row feature table; one headline of 4 words and one of 14; a
  testimonial of 12 words and one of 60.

### docs

- **Primary goal:** find the answer to one question and copy the snippet.
- **Session / frequency:** 2–15min, daily while blocked on something else.
- **Density:** comfortable — row 48px, base font 16px, gap 16px; measure 60–75
  characters for body text.
- **Style:** `warm-editorial`. `technical-dense` if it is an API reference where
  the reader scans tables of parameters rather than reading prose.
- **Top 3 affordances:** (1) code blocks stay selectable **and** get a copy
  button — never one instead of the other, and never `user-select: none`;
  (2) sidebar nav with `aria-current="page"`, preserved scroll position, and
  anchor links on every heading; (3) search reachable by keyboard with a visible
  shortcut hint, a "no matches" state, and results that show which page each hit
  is on.
- **Top 3 mistakes:** full-width prose at 140 characters per line; a copy button
  that appears only on hover, so touch users cannot reach it; code blocks that
  scroll horizontally inside a page that also scrolls horizontally.
- **Volumes to design for:** 40–400 pages; 3 levels of nav; code blocks of 3
  lines and of 200 lines; tables of 4 columns × 30 rows; one page that is 40
  words and one that is 6 000.

### editor

- **Primary goal:** produce an artifact without ever losing work.
- **Session / frequency:** 20 minutes to 4 hours, daily, deep focus.
- **Density:** default — chrome rows 40px, base font 14px, gap 12px. The content
  canvas follows the document's own typography, not the chrome's.
- **Style:** `swiss-utility`. `dark-console` when the artifact is code.
- **Top 3 affordances:** (1) undo/redo with `Ctrl/Cmd+Z` and `Shift+Ctrl/Cmd+Z`,
  a visible history depth, and no action outside undo's reach; (2) an explicit
  save-state indicator with four distinct states — `saved` / `saving` /
  `unsaved changes` / `save failed, retrying` — plus a warning before navigating
  away with unsaved work; (3) focus never taken from the caret by a background
  event, and `Escape` closes a panel without discarding the selection.
- **Top 3 mistakes:** a toolbar of 30 icons at equal visual weight, so nothing is
  findable; autosave with no indicator, so the user cannot tell whether their work
  is safe; a toast or modal that appears mid-typing and swallows keystrokes.
- **Volumes to design for:** one document of 50 000 characters; 500
  layers/blocks/lines in a panel; 50 undo steps; 20 open tabs with 40-character
  names; a paste of 10 000 characters.

### mobile-consumer

- **Primary goal:** finish one task with one thumb, standing up, distracted.
- **Session / frequency:** 20–120 seconds, several times a day.
- **Density:** comfortable — row 48px, base font 16px, gap 16px. 16px minimum on
  form inputs specifically, because smaller values trigger zoom-on-focus in
  mobile Safari.
- **Style:** `native-platform`. `playful-consumer` only when the brand requires
  it and the audience is consumer-leisure, not transactional.
- **Top 3 affordances:** (1) every target ≥44×44px with the primary action in the
  bottom third of the viewport, inside `env(safe-area-inset-bottom)`; (2) correct
  `type`, `inputmode`, and `autocomplete` on every field so the right keyboard
  appears and autofill works; (3) no hover-only affordance anywhere — a swipe
  action always has a visible equivalent.
- **Top 3 mistakes:** a desktop layout scaled down (13px text, 30px targets);
  a fixed bottom bar that the software keyboard covers or the home indicator
  overlaps; a horizontally scrolling row with no visible indication that more
  content exists off-screen.
- **Volumes to design for:** an infinite list at 20 per page up to 500; forms of
  ≤6 fields per step; images at 1×/2×/3×; a 4-second network; a name of 40
  characters in a 200px-wide row.

### internal-admin

- **Primary goal:** perform an operational task correctly, then leave.
- **Session / frequency:** 3–20 minutes, daily or weekly, by trained staff.
- **Density:** default — row 40px, base font 14px, gap 12px. Forms and tables mix
  here, so `default` is the compromise that keeps one density in the view.
- **Style:** `swiss-utility`.
- **Top 3 affordances:** (1) destructive actions are undoable, or confirmed by
  typing the resource name, and never dismissible by backdrop click; (2) bulk
  actions report partial failure item by item ("34 updated, 2 failed — retry
  those 2"), never a single "something went wrong"; (3) every ID, ARN, error
  code, and request ID is selectable and has a copy button.
- **Top 3 mistakes:** a bulk operation whose only outcomes are total success and
  total failure; a confirmation dialog for a reversible action and none for the
  irreversible one next to it; building a marketing-grade landing page for a tool
  with 12 users while the error states are unhandled.
- **Volumes to design for:** 0, 1, 200, 5 000 records; a bulk action on 500
  selected items where 3 fail; an audit log of 50 000 entries; a JSON blob of
  30 KB shown in a detail panel.

### kiosk

- **Primary goal:** complete one transaction unattended, standing, in public.
- **Session / frequency:** 30 seconds to 3 minutes, once per person, no learning.
- **Density:** comfortable — row 48px, base font 16px, gap 16px — then apply a
  single global `1.5×` root scale (`:root { font-size: 24px }` with all sizes in
  `rem`) for a 60–90cm viewing distance. This is a viewing-distance scale, not a
  second density: every element scales together. Targets ≥64×64px.
- **Style:** `high-contrast-a11y`.
- **Top 3 affordances:** (1) a complete no-keyboard, no-hover, no-right-click
  path to every action, with an on-screen keypad where text is unavoidable;
  (2) an idle timeout with a visible countdown, an "I need more time" control
  (WCAG 2.2.1 Timing Adjustable), and a hard reset that wipes the previous
  person's data; (3) everything reachable between 0.9m and 1.4m from the floor —
  no controls in screen corners, no small close control.
- **Top 3 mistakes:** an affordance that only exists on hover or long-press; no
  timeout, so the next person sees the last person's data; a primary button below
  the fold, requiring a scroll gesture the user does not know is available.
- **Volumes to design for:** menus of 6–40 items paged at 6–9 per screen; one
  transaction at a time; a receipt/summary of 20 lines; the offline case, since
  kiosk networks fail and the screen must say so in words.

---

## 4. "User says X" → archetype

Match on the *work being done*, not on the nouns. When two rows tie, ask the one
disambiguating question in the right-hand column rather than guessing.

| User says | Archetype | Note |
|---|---|---|
| "a dashboard for our metrics" | dashboard | if they then ask to filter and export, it is `data-tool` |
| "an admin panel" | internal-admin | |
| "a table of our orders with filters" | data-tool | |
| "a landing page" / "a homepage" | marketing | |
| "docs for our API" | docs | API reference tables lean `technical-dense` |
| "a settings page" | internal-admin | settings are a form, not a marketing page |
| "an app for customers to book X" | mobile-consumer | ask: phone-first, or desktop too? |
| "a CRM" | data-tool | records + search + bulk actions |
| "a form" | internal-admin | unless it is a signup form → `marketing` |
| "an analytics tool" | data-tool | **ambiguous:** "watch it" → dashboard; "query it" → data-tool |
| "a portal" | internal-admin | **ambiguous:** ask what the first thing they do in it is |
| "an internal tool" | internal-admin | **ambiguous:** if it is mostly a table, `data-tool` |
| "a dashboard where they can also edit records" | data-tool | editing means precision beats scan speed |
| "something like Notion / Figma / VS Code" | editor | |
| "a chat interface" | editor | the composer is a text editor with save/undo semantics |
| "a self-service screen in our lobby" | kiosk | |
| "a tablet app for our warehouse staff" | kiosk | plus the gloves and sunlight overrides in section 6 |
| "make it look premium" | *not an archetype* | ask questions 2.1–2.7 first; then `references/craft.md` |
| "a page to show our pricing" | marketing | |
| "a status page" | dashboard | design the all-green case *and* the incident case |
| "an onboarding flow" | mobile-consumer | if desktop-only, `marketing` density, `internal-admin` form rules |
| "a report" | data-tool | if it is print/PDF-first, say so — it changes the layout entirely |

---

## 5. Density — exact definitions

Three densities. No fourth. All values are for the archetype's *primary* control
and row; the spacing scale (`references/tokens.md`) is unchanged in all three.

| | compact | default | comfortable |
|---|---|---|---|
| Table/list row height | 32px | 40px | 48px |
| Base font size | 13px | 14px | 16px |
| Body line-height | 18px | 20px | 24px |
| Gap between related items | 8px (scale 2) | 12px (scale 3) | 16px (scale 4) |
| Section gap | 16px (scale 4) | 24px (scale 6) | 32px (scale 8) |
| Control height (button, input, select) | 32px | 40px | 48px |
| Horizontal cell padding | 8px | 12px | 16px |
| Icon size | 16px | 16px | 20px |
| Used by | dashboard, data-tool | editor, internal-admin | marketing, docs, mobile-consumer, kiosk |

**compact is pointer-only.** A 32px control violates the 44×44px touch minimum.
If a compact view must also work on touch, do one of exactly two things: switch
the whole view to `comfortable` below the `md` breakpoint (768px), or keep the
32px visual box and extend the hit area to 44px with a pseudo-element:

```css
.row-action { position: relative; height: 32px; }
.row-action::after {          /* 44px hit area, 32px visual box */
  content: ""; position: absolute; inset: -6px;
}
```

### The one rule: never mix densities in a view

One view, one density. A view is anything the user sees at once, including a
modal over a table — the modal takes the underlying view's density.

```html
<!-- WRONG: comfortable card wrapping a compact table. -->
<section class="p-8 text-base space-y-6">
  <table class="text-[13px]"><tr class="h-8">…</tr></table>
</section>
```

```html
<!-- RIGHT: compact throughout. Section padding drops to 16px, heading to 13px/600. -->
<section class="p-4 text-[13px] space-y-4">
  <h2 class="text-[13px] font-semibold">Orders</h2>
  <table class="text-[13px]"><tr class="h-8">…</tr></table>
</section>
```

*Diagnosis: 32px rows inside 32px padding reads as two products stitched
together. The mismatch is visible even to someone who cannot name it — that is
what "inconsistent" looks like in practice.*

The two legal exceptions, and only these: (1) the kiosk root scale in section 3,
which scales everything uniformly; (2) a responsive density switch at a
breakpoint, where the whole view changes together.

---

## 6. Environment factors that override everything

These beat the archetype defaults. If an environment factor applies, it wins over
density, style system, and the archetype's own affordance list. Say in the brief
which factor is active and what you changed because of it.

| Factor | Concrete consequence |
|---|---|
| **One-handed mobile** | Primary action in the bottom third of the viewport, never the top-right. Nothing critical above 60% of viewport height. Bottom sheet instead of centered modal. Reachable spacing: 8px minimum *between* adjacent 44px targets so a thumb cannot hit two. |
| **Gloves** | Targets ≥64×64px with ≥12px separation. No drag, no swipe, no long-press, no two-finger gesture, no precise slider — replace sliders with stepper buttons and text entry. Assume a 30% mis-tap rate: every destructive action gets undo. |
| **Direct sunlight** | Body contrast ≥7:1 (exceeds WCAG 1.4.3's 4.5:1). `border-strong` in place of `border` everywhere; drop 1px hairlines to 2px. No color-only status. No subtle shadows — they vanish; use borders. Light theme by default; a dark theme is unreadable in glare. |
| **Shared / projected screen** | Base font 16px minimum regardless of density. Never show personal data by default — mask and reveal on demand. No hover-revealed content, because the audience cannot hover. Assume 1024×768 projection and 4.5:1 minimum even for large text. |
| **Kiosk, no keyboard** | Every action reachable by touch alone. On-screen keypad for any text entry, numeric keypad for numbers. No text field that expects more than 20 characters. No `Escape`-only dismissal — every overlay has a visible, large close control. Idle timeout with a countdown and data wipe (WCAG 2.2.1, 2.2.6). |
| **Screen reader is the primary interface** | Correct heading order (single `h1`, no skipped levels), landmark regions, real form labels, `aria-live="polite"` on async result counts and `assertive` on errors. Every icon-only control has an accessible name. Order in the DOM equals reading order — no CSS reordering of meaningful sequences. Full requirements in `references/accessibility.md`. |
| **Low bandwidth** | Content and layout render before any JS. Total initial payload budget ≤200 KB. No web font in the critical path — system font stack first, swap later with `font-display: swap`. Images lazy below the fold with explicit `width`/`height`. Every request has a visible retry, and the offline state is designed, not a blank page. |
| **Eight hours of staring** | compact density (this is why dashboard and data-tool are compact). Reduce accent usage to state changes and the one primary action; a saturated accent that is always on screen causes eye strain. Support `prefers-color-scheme` in both directions. No animation on a loop, no auto-advancing carousel, nothing that moves while the user reads. |

```html
<!-- WRONG: sunlight + gloves. 1px hairline, 32px target, color-only status. -->
<button class="h-8 px-2 border border-slate-200 text-[13px]">
  <span class="text-red-500">●</span> Reject
</button>
```

```html
<!-- RIGHT: 64px target, 2px strong border, status carries a word. -->
<button class="h-16 px-4 text-base border-2 border-[var(--border-strong)]">
  <span class="text-[var(--danger)]">●</span> Rejected — Reject
</button>
```

*Diagnosis: in glare, `border-slate-200` on white is invisible and a red dot is
indistinguishable from a dark dot. Contrast and redundant encoding are not
polish here; they are the difference between working and not.*

---

## 7. Scope discipline — what NOT to build

Every feature costs its full state matrix, not its happy path. A table is not a
table until it has 10 states (Gate 2). So the v1 cut is not about ambition, it is
about arithmetic: **10 features at 60% completeness is a worse product than 3
features at 100%, and it is also more code.**

### 7.1 The v1 cut

v1 is: **one primary flow, one screen family, every Gate 2 state handled, one
theme, one breakpoint range that covers 320–2560px.** Nothing else.

Deferred in v1 unless the user names it as the primary action:

| Deferred | Why it is not v1 |
|---|---|
| Theme switcher beyond light/dark | dark mode via `prefers-color-scheme` is v1; a picker is a settings surface with its own states |
| Drag-to-reorder | needs keyboard equivalent, drop-target states, and mid-drag cancel — 6 extra states minimum |
| Inline table editing | doubles the table's state matrix (per-cell dirty, saving, invalid, conflict) |
| Bulk multi-select actions | needs selection count, partial failure, undo per item |
| Real-time collaboration | presence, conflict, and reconnect states; not additive to anything |
| Onboarding tour | it is a patch for an unclear interface; fix the interface |
| Command palette | earn it after the actions exist and are named |
| Dashboard tile customization | persistence, reset, and per-user state |
| Animated illustrations, parallax, custom cursors, custom scrollbars | no state, no function, and each one needs a reduced-motion path |
| Full i18n | v1: no concatenated strings, no text baked into images, layout survives a 40%-longer German string. Translation files come later. |

### 7.2 How to say no to a feature with no state matrix

The rule: **a feature with no enumerated states is not a feature, it is a
sentence.** It goes into the brief's `Deferred` list along with the specific
states nobody has decided yet. Naming the missing states converts "no" from an
opinion into an observation.

```text
WRONG: "Great idea, I'll add drag-and-drop reordering too."
```

```text
RIGHT: "Reordering is deferred from v1. To build it I need decisions on six
states nobody has made yet: keyboard reorder (which keys?), the drop-target
indicator, an invalid drop, cancel mid-drag, save failure after a reorder, and
what happens when the list is filtered. That is a bigger decision set than the
table itself. I have written it into the brief under Deferred; the table ships
with a sort control instead, which covers the same need for 90% of cases."
```

*Diagnosis: the wrong answer commits to unknowable work and produces a
drag-and-drop that cannot be operated by keyboard — a WCAG 2.1.1 failure shipped
to be discovered later. The right answer names the cost in states, offers the
cheaper substitute, and leaves a written record.*

Three more sentences that are always available:

- "That is a second primary action. Which of the two is primary?" (question 2.5)
- "That needs a screen I do not have a purpose for yet. Who opens it, and why?"
- "That is a v2 feature that changes the v1 data model. If it is likely, tell me
  now and I will leave room; if not, I will not pay for it today."

### 7.3 Exit criteria for Mode A

Do not proceed to Mode B until all four are true:

- [ ] All seven brief slots filled, or marked `ASSUMED:` with a default.
- [ ] Exactly one archetype named (or two named with an explicit boundary).
- [ ] One density chosen, and any environment override from section 6 listed
      with what it changed.
- [ ] The primary action named as a single verb phrase, and the v1 `Deferred`
      list written down.

Then load `references/style-systems.md` (Mode B) with the archetype's default
style system as the starting proposal — not as a fait accompli. Style is argued
from purpose; if the user wants a different one of the nine, the archetype's
density and affordance list still apply.
