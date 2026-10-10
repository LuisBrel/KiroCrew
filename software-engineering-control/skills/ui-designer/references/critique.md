# Critique — Mode F: the five lenses, the severity rubric, the fan-out

This file owns reviewing an interface: what counts as a finding, how findings are ranked, the
five non-overlapping lenses, and how to run those lenses as five parallel agents. It loads in
Mode F ("review my UI", "why does this look off") and again when you critique your own work
before showing it. The output *format* is owned by `assets/templates/critique-report.md` — fill
that template; this file decides what goes in it.

## 1. What a useful critique is

Ranked by **user impact**; every finding names the **concrete situation where a person fails**;
every fix is a value, a property, a token, or a named pattern.

**The deletion rule.** A finding without a reproducible situation is deleted, not softened — not
moved to NOTE, not prefixed with "consider". If you cannot write "fails when: a keyboard user
tabs to row 3 and…", you have a preference, and a preference reported as a finding costs you the
reader's trust on the findings that were real.

```text
WRONG
4. Spacing is inconsistent and the hierarchy could be stronger. Consider tightening
   things up and using more whitespace to let the content breathe.
```
*Diagnosis: no location, no situation, no measurement, no fix. Inconsistent with what? Tighten
to which value? The reader cannot act on it, verify it, or disagree with it — so it is not a
claim.*

```text
RIGHT
4. MAJOR — Card heading sits 14px above its body but 12px below the card edge,
   so the heading reads as attached to the card, not to its text.
   Where:     RequestCard.tsx:31, className="pt-3 pb-3.5"
   Fails when: any card with a two-line title — the title visually joins the card
              above it and the user scans past it.
   Fix:       space-2 (8px) heading→body, space-4 (16px) card padding. The 2:1
              grouping rule, references/tokens.md §7.
   Lens:      visual-system
```

What a critique is **not**:

| Not this | Because |
|---|---|
| Exhaustive | Forty unranked nitpicks get ignored *in full*, including the two blockers |
| A redesign | You are reviewing their interface, not proposing yours |
| Product strategy | "Users probably don't want this feature" is outside all five lenses |
| A style-preference list | Not in the token file, the brief, or WCAG means it is your taste |
| Things a script caught | §7's two commands run first. A slot spent on a hex literal is wasted |

## 2. Severity

Four levels, defined exactly as in `assets/templates/critique-report.md`.

| Level | Definition |
|---|---|
| **BLOCKER** | A user cannot complete the task, or it is accessibly untenable |
| **MAJOR** | A common path is degraded, or a state is unhandled |
| **MINOR** | Polish, or an inconsistency with the token system |
| **NOTE** | A judgment call worth raising once |

**BLOCKER** — impossible for someone, or indefensible as shipped.
1. Row actions are `opacity: 0` until hover: keyboard and touch users cannot approve anything.
2. `text` on `surface` is 2.8:1 — body copy on every screen unreadable for low-vision users.
3. Confirm dialog has no ✕, no Escape, and a non-dismissing backdrop: opened by accident = stuck.

**MAJOR** — the path works, but a common one is degraded or a state is missing.
1. Filtered-to-nothing renders the first-run empty state, so a user with `status=denied` active
   is told to "create your first request".
2. Submit does not disable in flight; a double-click files the request twice.
3. A 60-option dropdown with no search and no type-ahead — finding "Netherlands" means scrolling.

**MINOR** — polish, or drift a careful user feels but cannot name.
1. Three radii in one card (4/6/12px); 6px is not in the set.
2. Amounts left-aligned with proportional figures, so the column jitters on refresh.
3. Hover transition 300ms — at the ceiling, visibly laggy beside every other control at 120ms.

**NOTE** — raised once, no action expected.
1. `technical-dense` on onboarding is defensible, but the 13px base will read as unfinished to
   first-timers. A decision, not a change.
2. Undo instead of a confirm on delete is the harder and better choice — flagged so nobody
   "fixes" it later by adding a confirm.
3. Two blues on one toolbar (`accent-600`, `info-600`); if unintended, `info` is not actionable.

**The severity trap.** Everything feels MAJOR while you look at it. Test: *name the person who
cannot finish* → BLOCKER. Name the person slowed or confused → MAJOR. Can only name the person
who would notice → MINOR.

## 3. The five lenses

Named exactly: `accessibility` · `interaction-states` · `visual-system` ·
`responsive-performance` · `content-copy`. The non-overlap is the whole reason the fan-out is
worth running: five agents all reporting "the focus ring is missing" produce one finding at five
times the cost. Obey each **Must not** list even when you can see the problem — another lens owns
it and your duplicate gets dropped.

### 3.1 accessibility

**Owns:** WCAG 2.2 AA conformance, assistive-technology behaviour, contrast arithmetic, keyboard
reachability, the semantics of the element chosen. See `references/accessibility.md`.
**Must not comment on:** which visual state is missing (interaction-states owns the matrix),
off-scale token values (visual-system), 320px survival (responsive-performance), error wording
(content-copy). You own "the error is not announced"; content-copy owns "the error says nothing".

**Inspect**
1. Contrast: body ≥ 4.5:1, large ≥ 3:1, non-text and focus ≥ 3:1 — for **every** state pair.
2. Every input has a programmatic label. A placeholder is not a label.
3. Heading levels descend with no skips; one `h1` per view; no heading used for font size.
4. Every `<img>` has `alt`; decorative ones have `alt=""`.
5. Icon-only controls have an accessible name that survives replacing the icon.
6. Interactive things are real `<button>`/`<a href>`/`<input>`, not a div with a click handler.
7. Tab reaches every action in order; no positive `tabindex`; nothing focusable in `aria-hidden`.
8. Overlays: focus in on open, confined while open, back to the trigger on close; role + name.
9. Nothing conveyed by color alone — `danger`/`warn`/`ok`/`info` each carry an icon or a word.
10. Async results are announced; field errors are programmatically tied to their field.
11. 200% zoom and OS text scaling: nothing clipped, nothing lost, reflow at 320px.
12. `prefers-reduced-motion` honoured; nothing flashes more than three times per second.

**Most often produces:** (1) `:focus-visible` unstyled or `outline: none` with no replacement;
(2) a `<div onClick>` or `<a href="#">` doing a button's job; (3) placeholder as the only label;
(4) `text-muted`/`text-subtle` under 4.5:1 on `surface-raised`/`surface-sunken`; (5) a modal
that never moves focus in, or never returns it.
**Must cite:** file:line or selector, **plus** the measured ratio or the success-criterion
number, **plus** the `audit_ui.py` rule ID where one exists (`FOCUS001`, `A11Y003`, `SEM001`,
`SEL001`). "This is inaccessible" with no ratio and no criterion is deleted.

### 3.2 interaction-states

**Owns:** the Gate 2 state matrices, the keyboard model of composite widgets, feedback timing,
destructive-action handling, filter and selection behaviour. See `references/states.md` and
`references/interaction.md`.
**Must not comment on:** the contrast of a state (accessibility), the color or duration *value*
it uses (visual-system), its behaviour at 320px (responsive-performance), the words inside an
empty or error state (content-copy). You own "there is no filtered-empty state", not its copy.

**Inspect**
1. Every interactive element covers `default · hover · active · focus-visible · disabled ·
   loading · error · selected · indeterminate · read-only`, or says why one does not apply.
2. Every view covers `empty-first-run · empty-filtered · loading-first-paint · loading-refresh ·
   partial · error-retryable · error-permanent · offline · success · too-much-data · overflow`.
3. Empty-because-filtered is a different message from empty-because-new and offers Clear all.
4. Disabled is distinguishable and says *why* — not opacity alone.
5. Every hover-only affordance has a focus and a touch equivalent.
6. Menu keyboard model: Up/Down, Home/End, type-ahead, Enter commits, Escape cancels and restores
   the previous value, Tab closes.
7. Selected is marked with a check, not only a highlight; the trigger shows the chosen value.
8. Close: labelled ✕ + Escape + backdrop click — **no** backdrop dismissal for destructive
   confirms or forms with unsaved input.
9. Over ~150ms shows progress; over ~1s a skeleton matching the final layout; nothing shifts.
10. Destructive actions are undoable or confirmed, never both silent and permanent.
11. Submit disables in flight, says what it is doing, loses no input on failure.
12. Filter/sort/pagination state survives navigation and reload where it is shareable; sort
    direction and the sorted column are both visible.

**Most often produces:** (1) one empty state doing the work of two; (2) hover-only row actions;
(3) no loading state, so the view flips blank→full and the layout jumps; (4) Escape does not close
an overlay, or closes it and silently discards typed input; (5) an instant irreversible action.
**Must cite:** the **state name** from the matrix that is missing or wrong, the file/component
where it belongs, and the exact input sequence that reaches it ("Filter → status=denied → Apply").

### 3.3 visual-system

**Owns:** token adherence, hierarchy, spacing rhythm, type scale, radii, shadows, density,
alignment, motion values, dark-mode correctness, one-style-system discipline. See
`references/tokens.md`, `references/craft.md`, `references/style-systems.md`.
**Must not comment on:** whether a pair passes contrast (accessibility owns the ratio; you own
"that is a literal hex, not a token"), whether a state exists (interaction-states), whether the
grid holds at a breakpoint (responsive-performance), any wording (content-copy).

**Inspect**
1. No literal hex/`rgb()`/`hsl()`/raw px/raw duration in a component; the seventeen semantic tokens
   only, never a raw ramp step for text or a boundary.
2. One accent. A second competing action color is a finding on its own.
3. At most three type sizes in the main content area; exactly two weights (400 and 600).
4. Every spacing value on the 4px scale; the 2:1 grouping rule holds (inside ≤ half of around).
5. Radii only `sm` 4 / `md` 8 / `lg` 12 / `full`; a nested radius = outer minus the gap.
6. One shadow level visible at a time; a raised surface inside a raised surface is a finding.
7. Density matches the archetype, uniform per view: compact 32/13, default 40/14, comfortable 48/16.
8. One style system executed fully — no blend of two.
9. Alignment: one left edge per column of content; icons optically centred, not arithmetically.
10. Numbers right-aligned with tabular figures so columns do not jitter on refresh.
11. Motion from `instant` 0 / `fast` 120 / `base` 180 / `slow` 240, nothing over 300ms,
    `ease-out` entering and `ease-in` leaving, and never `transition: all`.
12. Dark mode: `accent-text` flips, borders go lighter not darker, no pure-black surface, no
    pure-white text, shadows replaced by a lightness step plus a border.

**Most often produces:** (1) hard-coded colors, or Tailwind's default palette (`bg-gray-100`,
`text-slate-600`) standing in for the token set (`TOKEN001`); (2) off-scale spacing — 14, 15,
18, 22px; (3) four or five type sizes on one screen, so nothing is primary; (4) two stacked
shadow levels, or a shadow surviving into dark mode where it is invisible; (5) marketing
whitespace in a data tool — comfortable density on a screen read all day.
**Must cite:** the token name that should have been used, or the two conflicting values with
both locations ("16px at Card.tsx:12, 14px at Panel.tsx:20"). "Spacing is inconsistent" without
both numbers is deleted.

### 3.4 responsive-performance

**Owns:** behaviour from 320px to 2560px, breakpoint discipline, touch ergonomics, layout
stability, large-data strategy, animation cost, load behaviour. See `references/layout.md` and
`references/motion.md`.
**Must not comment on:** reflow as a WCAG criterion (accessibility cites 1.4.10; you cite the
pixel width and what breaks), which states exist (interaction-states), whether a gutter value is
on the scale (visual-system), the wording of truncated copy (content-copy).

**Inspect**
1. At 320px: no horizontal scrollbar, nothing clipped, no overlapping text.
2. At 2560px: a `max-width` caps content and prose stays inside 45–75 characters.
3. Breakpoints only at 640/768/1024/1280/1536; a one-off `@media (max-width: 812px)` is a finding.
4. Page gutters follow the ladder: 16px under 640, 24px to 1023, 32px to 1535, 40px above.
5. Touch hit areas ≥ 44×44px at every width, including a 32px compact control padded out.
6. Tables below 768px declare a strategy — scroll with a sticky first column, or stacked cards.
7. At 320px: modals fit without scroll traps, dropdowns stay in the viewport, sheets respect insets.
8. Sticky headers and bottom bars clear the notch and the home indicator.
9. Media has width and height; skeletons reserve the final space; nothing reflows after first paint.
10. Long lists are paginated or virtualized above the row count the brief calls realistic.
11. Web fonts do not produce invisible text; the fallback is metric-close enough not to reflow.
12. No animating layout properties (`width`, `height`, `top`, `margin`, `padding`, `gap`), no
    infinite animation, no main-thread work blocking input during a transition.

**Most often produces:** (1) a fixed-width or `min-width` element forcing horizontal scroll at
320px; (2) a table unusable between 320 and 768px with no declared strategy; (3) full-width text
at 1536px+ running 150 characters per line; (4) layout shift on load from an image or list with
no reserved height; (5) animating `height` for expand/collapse, reflowing the page per frame.
**Must cite:** the **viewport width in px** where it breaks and the specific symptom ("at 360px
the toolbar's three buttons total 384px, so Export is off-screen"). "Not responsive" is deleted.

### 3.5 content-copy

**Owns:** every string a user reads — labels, buttons, errors, empty states, confirmations,
tooltips, counts, units, dates, tone, terminology consistency. See `references/content.md`.
**Must not comment on:** whether an error is *announced* (accessibility), whether the error state
*exists* (interaction-states), the type size it is set in (visual-system), whether it wraps at
320px (responsive-performance).

**Inspect**
1. Labels use the user's noun, not the database field (`Requester`, not `user_id`).
2. Buttons name the outcome: "Send invite", "Delete 4 requests". Never "Submit", "OK", "Click here".
3. Errors say what happened, what to do next, and preserve what was typed. Never "Invalid input".
4. Empty states say what belongs here and offer the one action that creates it.
5. One concept, one word, everywhere — no drift between archive / hide / remove.
6. Dates, numbers, currency, units localized and labelled; relative time exposes the absolute one.
7. Sentence case for labels and buttons. No Title Case On Every Word, no ALL CAPS body text.
8. Truncated values are recoverable — a title attribute, tooltip, expand, or copy button.
9. No lorem ipsum, no placeholder names, no `TODO`, no emoji standing in for an icon.
10. Tone is peer-level: no "Oops!", no "Uh oh", no exclamation marks, no apology theatre.
11. Destructive confirmations state consequence and scope: "Delete 4 requests. This cannot be
    undone."
12. Counts pluralize correctly at 0, 1 and many; icon-only meaning has a text equivalent.

Banned vocabulary, reported on sight: *seamless, delightful, powerful, robust, effortless,
unlock, supercharge, revolutionary, game-changer, dive in, elevate, curated.*

**Most often produces:** (1) "Something went wrong" / "Invalid input" — nothing actionable;
(2) a generic button label where the outcome is unclear ("Continue" on a two-path page); (3) the
same object called three names on three screens; (4) an empty state describing the emptiness
instead of offering the action; (5) field labels that are the API's names.
**Must cite:** the string **quoted verbatim**, its file:line, and the replacement written out in
full. "The copy could be clearer" with no proposed sentence is deleted.

## 4. The intake — refuse to review without it

| # | Intake | Why the review fails without it |
|---|---|---|
| 1 | **Purpose brief** (`assets/templates/ui-brief.md`): who, how often, what device, what environment, the one primary action, realistic data volumes | Density, hierarchy and every "too much/too little whitespace" judgment come from here |
| 2 | **Archetype** — one of `dashboard`, `data-tool`, `marketing`, `docs`, `editor`, `mobile-consumer`, `internal-admin`, `kiosk` | 24px section gaps are right in a dashboard and wrong in marketing |
| 3 | **Token file** (`assets/tokens/<style>-<mode>.json`) and the style system | Without it every color observation is an opinion, and `tokens.py contrast` cannot run |
| 4 | **The code or the screens** — files, a URL, or images | Findings need a `where`; reviewing a description produces unlocatable findings |
| 5 | **Which states exist** — Gate 2 entries implemented vs not yet built | Otherwise you report unbuilt states as defects and the real defects drown in that noise |

**Reviewing UI without knowing its purpose produces generic advice** — a list of things that
differ from your taste. If any of 1–3 is missing, say exactly that and ask once: "Which archetype
is this, and is there a token file?" If the user declines, proceed with an explicit assumption
line at the top of the report — `Assumed: internal-admin, default density, no token file` — and
**drop every finding that depended on the missing input** rather than guessing. Never silently
substitute your own defaults.

## 5. The fan-out — five lens agents

Aligned with Personal Crew `skills/briefing/references/CONCURRENCY.md` §7: `ui-designer` typical 0–2, **peak 5 concurrent**, **≤ 12
total per invocation**, nesting depth 1 — a lens agent never spawns an agent.

- **One agent per lens; five lenses, five agents, maximum.** Never two agents on one lens.
- **Go inline instead** when the surface is one component, under ~200 lines, or you have already
  read all the code. A fan-out for one button is pure overhead; walk the five lenses yourself.
- Each agent gets: the §4 intake, its own §3 subsection **verbatim**, the paths it may read
  (≤ 3 files read in full), and the schema below. Never send it the other lenses' sections —
  its ignorance of them is what keeps returns non-overlapping.

```text
Return JSON only:
{"findings":[{"lens","severity","title","where","situation","fix"}]}

  lens      — exactly your assigned lens name, unchanged
  severity  — one of BLOCKER, MAJOR, MINOR, NOTE
  title     — the defect in one clause, <= 70 characters
  where     — file:line, or a selector, or a token name. REQUIRED
  situation — the concrete failing case: inputs or action -> wrong result.
              <= 200 characters. Not an adjective.
  fix       — a value, property, token, or named pattern. <= 200 characters.

Maximum 8 findings. Fewer is better: 8 weak findings score worse than 3 real ones.
Report only inside your lens; if something is outside it, drop it silently.
A finding with no reproducible situation must not be returned at all.

Return the JSON object and nothing else. No preamble, no summary of your process,
no "I reviewed the files and found...", no restatement of the brief, no closing
offer to help, no markdown fence around the JSON.
```

**The orchestrator does dedup, ranking and the final cut. Never a subagent.** A lens agent
cannot see the other four returns, the user's history, or the deviations already explained. It
returns data; deciding what the person reads is not delegated (`CONVENTIONS.md` §7).

Orchestrator sequence: collect → drop any finding with an empty `where` or an adjective for a
situation → dedup per §6 → re-rank by user impact **across** all lenses (not by lens, not by
arrival order) → cut to at most 12 shown → pick three best impact-to-effort for FIX THESE FIRST
→ write 2–3 specific WHAT IS GOOD items → fill `assets/templates/critique-report.md`. If an
agent returns `null` or malformed JSON, name the missing lens rather than implying coverage.

## 6. Dedup — one problem, three lenses

A missing focus style is visible from three lenses: `accessibility` (2.4.7 fails),
`interaction-states` (the focus-visible row is empty), `visual-system` (no `focus-ring` token is
consumed). Three findings, one CSS change — shipping all three makes the report look padded and
the fix look like three tasks.

**Ownership rule: the lens that names the smallest fix which makes the finding disappear owns
it.** Here that fix is one declaration — `outline: 2px solid var(--color-focus-ring);
outline-offset: 2px` on `:focus-visible` — and the lens that would have written it is
`accessibility`.

| One underlying problem | Seen by | Owner | Why |
|---|---|---|---|
| No `:focus-visible` style | a11y, states, visual | **accessibility** | The fix is a conformance requirement, not a matrix gap |
| Disabled button at 2.1:1 | a11y, states | **accessibility** | The ratio is the fix |
| Disabled button gives no reason | states, content | **interaction-states** | The missing thing is the affordance; wording is secondary |
| Hover-only row actions | a11y, states, resp | **interaction-states** | The fix is `:focus-within` plus a touch path |
| One empty state for both cases | states, content | **interaction-states** | Two states must exist before either can be worded |
| Empty state says nothing useful | states, content | **content-copy** | The state is built; only the string is wrong |
| `text-muted` too light | a11y, visual | **accessibility** | The fix is a ratio in the token file |
| Hard-coded `#6b7280` that passes | a11y, visual | **visual-system** | Nothing fails contrast; the defect is token adherence |
| Table unusable at 360px | resp, states | **responsive-performance** | The width is the trigger |
| Truncated ID, no way to see it | a11y, content, resp | **content-copy** | The fix is exposing the full value |
| 320ms transition | visual, resp | **visual-system** | It is a token-value violation |
| Animating `height` on expand | visual, resp | **responsive-performance** | The defect is per-frame reflow cost |

**Tiebreak** when the table does not cover it: `accessibility` → `interaction-states` →
`responsive-performance` → `visual-system` → `content-copy`. First match owns it.

**Merge, do not just delete.** Keep the **highest** severity any lens assigned, the **most
specific** `where` (file:line beats a component name), and the clearest `fix`; add `also flagged
by: <lens>, <lens>` — a problem three lenses found independently is a strong FIX THESE FIRST
candidate. Two findings are the same problem when **the same edit** resolves both; different edits
means two findings even if they read alike.

## 7. Self-critique before you ship your own work

Run the mechanical checks **first**, so no review slot is spent on what a script catches.

```bash
python scripts/audit_ui.py src/
python scripts/tokens.py contrast --tokens assets/tokens/app.json
```

Both exit 0. `audit_ui.py` carries 41 rules across `A11Y`, `FOCUS`, `SEL`, `SEM`, `STATE`,
`TOKEN`, `MOTION`, `ROBUST`, `CONTENT`; `--explain <RULE_ID>` gives the rationale; findings are
blocking. Then answer these eight in writing, in order:

1. **Purpose** — which of the eight archetypes is this, and does the density match it (compact
   32/13, default 40/14, comfortable 48/16)?
2. **States** — walk the Gate 2 matrix aloud. Which entry is unimplemented: decided, or forgotten?
3. **Keyboard only** — do the primary task with no mouse. Where does focus go that I cannot see?
4. **320 and 2560** — what breaks at each? Name the pixel width and the element.
5. **Empty, one, ten thousand** — does the view work at all three volumes the brief declared?
6. **Tokens** — any literal value in any component? What would dark mode break, and do I know it?
7. **The tells** — reread `references/generated-ui-tells.md`. Which signature is present here?
8. **The one thing I hope nobody clicks** — name it. It is usually the review's worst finding.

Any answer of "I don't know" is the next thing to check, not the next thing to ship.

## 8. Delivering a critique to a person

They built this. It is only useful if it gets acted on, which depends on how it reads.

- **No moralising.** "You should care about accessibility" is worthless; "keyboard users cannot
  approve a request — one CSS change at RequestTable.tsx:88" is actionable. State the defect and
  the cost to a user, never the author's diligence or character.
- **Do not rewrite their product strategy.** "This screen shouldn't exist" is outside all five
  lenses. If you truly believe the archetype is wrong for the audience: one NOTE, once, then
  review the thing in front of you.
- **Respect a deliberate deviation once explained.** If the 6px radius is a brand constant, or undo
  replaces the confirm dialog on purpose, it stops being a finding — permanently. Record it in the
  report's assumption line so the next reviewer does not re-file it; re-raising a settled decision
  gets the whole critique dismissed.
- **Lead with the fix, not the wound.** FIX THESE FIRST is three items chosen for impact-to-effort.
- **WHAT IS GOOD is 2–3 specific items and is not optional.** Specific enough that it cannot read
  as softening: "destructive actions are undoable rather than confirmed, the harder and better
  choice." A critique with nothing good in it is dismissed whole, and then no blocker lands.
- **Say what you did not review.** "I did not check the print stylesheet or RTL" is honest;
  silence reads as coverage.
