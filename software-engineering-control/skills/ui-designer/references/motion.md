# Motion — durations, easing, direction, and what not to animate

This file owns every moving pixel: which situation gets which duration token, which CSS
properties may be animated, which direction a thing enters from, the `prefers-reduced-motion`
pattern, and loading motion. It loads in Mode D and Mode E whenever a component has an
open/close/appear/disappear state, and in Mode F under the interaction-states lens. The token
values themselves live in `references/tokens.md` §9 — this file says *when* to spend them.

Motion is where a model over-produces. The correct amount of animation in a professional
interface is much less than a generated one contains.

---

## 1. The one rule

**Motion explains a change of state or position. If it does not, delete it.** There is no
third category. "It looks nicer with a fade" is not an explanation.

| Motion | Verdict | What it explains, or why it does not |
|---|---|---|
| A menu scales and fades from the button that opened it | **keep** | this panel belongs to that trigger |
| A drawer slides in from the right edge | **keep** | it came from off-screen and will go back there |
| A deleted table row collapses its height over 180ms | **keep** | the rows below did not teleport upward |
| Every card fades up 20px on load, staggered | **delete** | nothing changed state; the page arrived. The most recognisable generated-UI motion tell (`references/generated-ui-tells.md`) |
| A gradient that shifts hue on a 4s loop | **delete** | pulls attention off content, forever. Trips `MOTION004` |
| An icon that rotates 360° on hover | **delete** | hover already has a color change; rotation adds nothing |

```css
/* WRONG */
.card { animation: floatUp 600ms ease-out both; }
@keyframes floatUp { from { opacity: 0; transform: translateY(24px); } }

/* RIGHT */
.card { /* no animation. It is present at first paint because it is part of the page. */ }
```
*Diagnosis: 600ms is 2× the ceiling, 24px of travel is 6× the maximum entrance offset, and
the card entered no state — it was simply rendered. Motion on first paint delays the content
it is decorating.*

---

## 2. Situation → token

Durations and easings are the four tokens in `references/tokens.md` §9: `instant` 0ms,
`fast` 120ms, `base` 180ms, `slow` 240ms; `--ease-enter` (out-curve, entering), `--ease-exit`
(in-curve, leaving), `--ease-move` (in-out, repositioning). **Nothing over 300ms.** Look the
situation up; do not derive a number.

| Situation | Enter | Exit | Easing | Animate |
|---|---|---|---|---|
| Hover on a button, row, link, card | `fast` 120 | `fast` 120 | `enter` / `exit` | `background-color`, `border-color`, `color` |
| Focus ring appearing | `instant` 0 | `instant` 0 | — | nothing. The ring is present or absent |
| Button press | `instant` 0 | `fast` 120 | `exit` on release | `transform: scale(0.98)` on `:active` |
| Checkbox / radio / toggle-selected | `instant` 0 | `instant` 0 | — | the mark. Knob travel may use `fast` |
| Tooltip | `base` 180 after a 400ms open delay | `fast` 120, no delay | `enter` / `exit` | `opacity` + `translate` 4px |
| Dropdown, select menu, popover | `base` 180 | `fast` 120 | `enter` / `exit` | `opacity` + `scale(0.98)` + `translate` 4px |
| Modal / dialog | `slow` 240 | `base` 180 | `enter` / `exit` | `opacity` + `scale(0.98)`; backdrop `opacity` only |
| Drawer / sheet | `slow` 240 | `base` 180 | `enter` / `exit` | `translateX`/`translateY` 100% along its own edge |
| Toast | `base` 180 | `fast` 120 | `enter` / `exit` | in: `opacity` + `translateY` 8px. Out: `opacity` only |
| Page / route transition | `fast` 120 | `fast` 120 | `enter` / `exit` | `opacity` only. No movement, ever |
| Accordion / disclosure | `base` 180 | `base` 180 | `move` | size (§3) + inner `opacity` at `fast` |
| Tab or segmented-control indicator | `base` 180 | — | `move` | `transform: translateX` of one bar |
| Skeleton shimmer | 1400ms `linear` `infinite` | — | `linear` | `transform: translateX` of a highlight (§6) |
| Spinner rotation | 700ms `linear` `infinite` | — | `linear` | `transform: rotate` (§6) |

The two `infinite` rows are the only loops allowed, and they are the only place a duration
over 300ms is allowed. `scripts/audit_ui.py` will still raise `MOTION002` and `MOTION004`
(both WARN) on them — that is the expected pair of warnings for a loading indicator, and it
is the *only* pair you may leave standing. Every other MOTION finding is a defect.

---

## 3. What to animate

Three tiers, from `references/tokens.md` §9. Restated because this is the rule most often
broken in practice:

| Tier | Properties | Verdict |
|---|---|---|
| Compositor | `transform`, `opacity` | **Default.** Animate these and stop |
| Paint | `background-color`, `color`, `border-color`, `box-shadow`, `outline-color` | Fine at ≤120ms on a small element. Never on a full-page background |
| Layout | `width`, `height`, `top`/`left`/`right`/`bottom`, `margin`, `padding`, `font-size`, `gap` | **Never.** `audit_ui.py` `MOTION003` |

Why layout costs: the browser recomputes geometry for the animated element *and every sibling
and descendant whose position depends on it*, then repaints, then composites — every frame. A
`height` transition on a list item reflows the whole list 60 times a second. `transform` and
`opacity` skip to compositing.

```css
/* WRONG */
.panel { transition: all 300ms ease; }
.panel[hidden] { height: 0; padding: 0; }

/* RIGHT */
.panel { transition: transform var(--duration-base) var(--ease-enter),
                     opacity   var(--duration-base) var(--ease-enter); }
```
*Diagnosis: `transition: all` animates `height` and `padding` — two layout properties — plus
any property added to the class next year. Name the properties. `all` is never correct.*

**The three sanctioned ways to animate size**, when a panel genuinely must grow:

| Technique | How | Tradeoff |
|---|---|---|
| `max-height` to a known bound | `max-height: 0` → `320px`, `overflow: hidden` | Layout, so `MOTION003` fires. Acceptable only when the element is alone in its container *and* a real upper bound exists. If content is shorter than the bound, the easing tail plays on empty space and the panel looks stalled |
| `grid-template-rows: 0fr → 1fr` | parent `display: grid`, one child with `overflow: hidden` | Reaches intrinsic height with no measurement and no magic number; layout, but one row deep. `0fr`→`1fr` interpolation is not universally supported — verify in the target browsers and keep the `max-height` form as fallback |
| `transform: scaleY()` + `transform-origin` | `scaleY(0.96)` → `scaleY(1)` | Compositor-only, cheapest. But it *distorts content* — text squashes. Only for small deltas (≥0.96) with inner content fading separately. Never 0 → full height |

Do not animate a `height` to `auto`. It does not interpolate; the element jumps.

---

## 4. Direction and origin

A moving thing must move the way its meaning implies. Four rules and their exact values.

**4.1 A thing appears from where it was triggered.** Set `transform-origin` to the edge
nearest the trigger, and travel **4px, never more**. A menu opening downward from a button:
`transform-origin: top center; opacity 0 → 1; translateY(-4px) → 0; scale(0.98) → 1`. Opening
upward: `transform-origin: bottom center` and `translateY(4px)`.

```css
/* WRONG */
.menu { animation: pop 250ms cubic-bezier(0.34, 1.56, 0.64, 1); }
@keyframes pop { from { opacity: 0; transform: translateY(20px) scale(0.8); } }

/* RIGHT */
.menu { transform-origin: top center;
        animation: menu-in var(--duration-base) var(--ease-enter); }
@keyframes menu-in { from { opacity: 0; transform: translateY(-4px) scale(0.98); } }
```
*Diagnosis: WRONG travels 20px upward — away from the trigger it belongs to — scales from
0.8, which reads as a zoom rather than an appearance, and overshoots (the `1.56` control
point) in a productivity UI. Three separate errors in one line.*

**4.2 A drawer moves along its own edge.** Right-side drawer: `translateX(100%) → 0`. Bottom
sheet: `translateY(100%) → 0`. It never fades in place and never scales — a panel anchored to
an edge came from beyond that edge, and any other motion contradicts the layout.

**4.3 A modal scales from 0.98, not 0.8.** It is centred, so it has no origin edge; the 2%
scale plus opacity is the entire cue. `scale(0.8)` implies the dialog flew in from a distance —
10× the perceived movement of the change that happened. The backdrop animates `opacity` only,
`0 → 0.5`, same duration.

**4.4 Exits are faster than entrances: one token step down, roughly 0.66×.** `slow` 240 in →
`base` 180 out. `base` 180 in → `fast` 120 out. Entering earns attention because something new
needs reading; leaving is already decided and delay reads as lag. An exit may also drop the
movement and fade only — a closing toast is better as a 120ms opacity fade than a slide.

**4.5 No bounce, no overshoot, no spring** in any of the nine systems except
`playful-consumer`, and there only on a non-blocking element, once per screen. The three easing
tokens cover everything else; a fourth `cubic-bezier` is a signal you are decorating.

---

## 5. prefers-reduced-motion — reduce, do not delete

The user has told the OS that movement makes them ill. Honour it precisely: strip the
*movement*, keep the *information*.

| Remove entirely | Keep |
|---|---|
| Translation, slide, any travel over 2px | Opacity crossfades at ≤150ms |
| `scale`, `rotate`, skew, 3D transforms | `background-color`, `color`, `border-color` transitions |
| Parallax, scroll-linked motion, `scroll-behavior: smooth` | The appearance of a focus ring, error state, or check mark |
| Autoplaying video, carousels, marquees, looping shimmer | A determinate progress bar filling — that is data, not decoration |
| Staggered entrances of any kind | Anything that is the *only* signal a state changed |

The mechanism has two halves. Half one is already emitted by `scripts/tokens.py`: inside
`@media (prefers-reduced-motion: reduce)` it sets `--duration-fast/base/slow: 0ms`, so every
transition still fires and completes instantly. Half two is per-component: swap the keyframe
for a movement-free one, and use a duration token the reduce block does **not** zero.

```css
:root { --duration-crossfade: 120ms; }   /* deliberately not collapsed to 0 */

@keyframes menu-in      { from { opacity: 0; transform: translateY(-4px) scale(0.98); } }
@keyframes menu-in-calm { from { opacity: 0; } }

.menu { animation: menu-in var(--duration-base) var(--ease-enter); }

@media (prefers-reduced-motion: reduce) {
  .menu     { animation: menu-in-calm var(--duration-crossfade) linear; }
  .skeleton { animation: none; background: var(--color-surface-sunken); }
  html      { scroll-behavior: auto; }
}
```

**The trap you are about to fall into:** `@media (prefers-reduced-motion: reduce) { * {
transform: none !important; } }`. `transform` also *positions* things — `translate(-50%,-50%)`
centring, `translateX` on a tab indicator, `scaleX` on a progress bar. A blanket
`transform: none` relocates half the layout. Override the *animation*, never the property.

`animation: none` alone is also wrong for anything that animates *in*: an element whose only
opacity source was `@keyframes` becomes permanently invisible. Swap keyframes as above, or make
the resting state the visible one.

JS check when a library needs telling: `window.matchMedia('(prefers-reduced-motion:
reduce)').matches`. Read it at the moment of the animation and listen for changes — the user
can flip the OS setting while the page is open.

`audit_ui.py` `MOTION001` fires on any stylesheet with a transition or `@keyframes` and no
`prefers-reduced-motion` anywhere in the file. WCAG 2.3.3; details in
`references/accessibility.md`.

---

## 6. Loading and progress

Latency bands, with exact thresholds:

| Wait | Show | Why |
|---|---|---|
| 0–150ms | nothing | An indicator that appears and vanishes inside 150ms reads as a flicker, and it is more distracting than the wait |
| 150ms–1s | a spinner or inline progress, **after** a 150ms delay | Long enough to notice, too short to describe |
| over 1s | a skeleton matching the final layout | The user needs to know *what* is coming, not merely that something is |
| over 10s, or a known total | a determinate bar plus a step count | "3 of 7 files" is information; a bar at an unknown position is not |

**Skeletons.** Same box count as the real content, same heights (`var(--row-height)` for rows),
radius `sm`, fill `surface-sunken`, `aria-busy="true"` on the region. The shimmer is a highlight
band swept with `transform: translateX(-100% → 100%)` over **1400ms linear infinite**, alpha
≤0.06 — visible as motion, too dim to pulse. **One shimmer per region**, all boxes on the same
clock; staggering skeleton boxes makes the placeholder busier than the content.

**Spinners.** 16px inside a control, 20px standing alone, `transform: rotate` at 700ms linear
infinite, `currentColor`. Never a spinner alone on an empty page for a slow load — it reserves
no space, so content lands with a layout shift, and it says nothing about what is coming.

**In-flight buttons.** Swap the label ("Save" → "Saving…"), put a 16px spinner where the icon
was, and **reserve the width** so the button does not resize mid-click.

```tsx
// WRONG — width jumps, and the label vanishes
<button disabled={busy}>{busy ? <Spinner/> : 'Save changes'}</button>

// RIGHT — one label slot, one icon slot, width fixed by the longer string
<button disabled={busy} aria-busy={busy} className="min-w-[9rem] gap-2">
  {busy && <Spinner className="size-4" aria-hidden="true" />}
  {busy ? 'Saving…' : 'Save changes'}
</button>
```
*Diagnosis: WRONG replaces the text with a 16px glyph, so the button collapses and the
neighbouring buttons slide. It also loses the label, leaving a screen-reader user with an
unnamed disabled control.*

Determinate whenever a total exists — bytes, rows, steps. Never fake it: a bar that eases to
90% and waits is a lie the user learns to distrust. Progress never runs backwards. Announce
completion via a `role="status"` live region, not by motion alone.

---

## 7. Anti-patterns

Named, because you are about to do one of them.

| Anti-pattern | What it does |
|---|---|
| **Scroll-jacking** — hijacking wheel/touch to drive a scripted sequence | Breaks find-in-page, keyboard scrolling, screen readers, and every scroll-position restore. There is no version of this that is acceptable in these nine style systems |
| **Entrance animation on every card at load** | Delays first read of content that was never hidden, and produces the generated-UI signature. Animate on *state change*, not on render |
| **Staggers over ~6 items** | At 40ms per item, item 12 arrives 480ms after item 1 — past the ceiling, and the list appears to load slowly. Cap the stagger at 6 items or drop it |
| **Animating on every re-render** | An animation restarted by a key change or re-mount flashes on unrelated state updates. Bind it to the element's mount or to a `data-state` attribute the component actually toggles |
| **Looping attention-seeking motion** — pulsing badge, bouncing arrow, shimmering CTA | WCAG 2.2.2 if it runs over 5s, and it competes with real notifications forever. `MOTION004`. Use color, position, or a count |
| **Gating interactivity on an animation** | A 240ms modal entrance that swallows clicks and keystrokes for 240ms feels broken. Focus moves and inputs accept events at frame 1; the animation is cosmetic and non-blocking |
| **Animating layout to hide a measurement problem** | A card that grows on hover shifts its neighbours. Use `box-shadow` or `outline` for the lift; `references/craft.md` §7 |
| **Hover motion on touch** | There is no hover. A translate-on-hover control sticks in its hovered state after a tap. Guard with `@media (hover: hover)` |

Before using any newer entry-animation mechanism, confirm support in the target browsers and
keep a resting-state fallback that is fully visible — an unsupported entrance must degrade to
"already there", never to "invisible".

---

## 8. Motion review checklist

Run this before declaring any component done. Ten items; every one is a yes/no.

1. Every animation in the diff explains a state or position change. Anything else is deleted.
2. Every duration is `instant`/`fast`/`base`/`slow` from the tokens, and nothing exceeds 300ms
   except a `linear infinite` loading loop.
3. Entering uses `--ease-enter`, leaving `--ease-exit`, repositioning `--ease-move`. No
   fourth curve, no overshoot outside `playful-consumer`.
4. Exits are one token step faster than their entrance.
5. Only `transform` and `opacity` animate, apart from ≤120ms color changes on small elements.
   No `transition: all` anywhere.
6. Entrance travel is ≤4px (8px for a toast) and moves toward, not away from, the trigger.
   Modals scale from 0.98. Drawers move along their own edge.
7. `prefers-reduced-motion: reduce` swaps to a movement-free keyframe and keeps a ≤150ms
   crossfade; no blanket `transform: none`; nothing becomes invisible.
8. Every wait has the right indicator for its band: nothing under 150ms, spinner under 1s,
   layout-matching skeleton over 1s, determinate whenever a total is known.
9. No loop except one skeleton shimmer or spinner per region, and it stops under reduced
   motion.
10. `python scripts/audit_ui.py <dir>` reports no MOTION findings other than the
    `MOTION002`/`MOTION004` pair on one documented loading loop.

Per-component motion specs live in `references/components/` — `modal-dialog.md` and
`select-menu.md` carry the most. State definitions: `references/states.md`. Focus behaviour
during a transition: `references/interaction.md` §4.
