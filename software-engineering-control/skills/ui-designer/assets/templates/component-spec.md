# Component spec — Gate 2

One per interactive component. No component ships until every state below is
filled. This is the most-skipped and highest-value gate in the skill: missing
states are the difference between a demo and a product.

Definitions in `references/states.md`. Affordances in `references/affordances.md`.

---

## Component: `<Name>`

**Purpose:** <one sentence — what it lets the user do>
**Native element it is built on:** <button / input / dialog / table / ...>

If the answer to that second line is "a div", justify it. Six cases where custom
is genuinely necessary are listed in `references/components.md` §7; everything
else is a native element you are re-implementing badly.

**Variants:** <primary, secondary, danger — or "one">
**Sizes:** sm (h28) · md (h36) · lg (h44) — <which apply>

---

## Element state matrix

Fill every row. Use semantic token names, never hex. "n/a" is an acceptable
answer; blank is not.

| State | Background | Text | Border | Other | Must NOT change |
|---|---|---|---|---|---|
| default | | | | | |
| hover | | | | | size or position |
| active / pressed | | | | | size or position |
| focus-visible | | | | 2px ring, 2px offset | anything else |
| disabled | | | | cursor: not-allowed | still readable at 3:1 |
| loading | | | | aria-busy | **width** |
| error | | | | aria-invalid | layout |
| selected / checked | | | | check mark, not colour alone | |
| indeterminate | | | | aria-checked="mixed" | |
| read-only | | | | | |

**State precedence** when two apply at once:
> disabled beats hover · error and focus both show · loading suppresses hover ·
> <any component-specific rule>

Hover and active must not change the element's size. Use a transparent border or
an inset shadow — a border appearing on hover shifts the layout by 1px, and that
shift is visible.

---

## Keyboard model

| Key | Behaviour |
|---|---|
| Tab | <enters / single tab stop with arrows inside> |
| Enter | |
| Space | |
| Escape | <and does it restore the previous value?> |
| Arrows | |
| Home / End | |
| type-ahead | <matches what, buffer 500–1000ms> |

**Focus on open:** <which element, and why>
**Focus on close:** <returns to the trigger — including when the trigger unmounted>
**Focus trap:** <yes/no>

---

## Accessibility contract

- **Accessible name comes from:** <label / aria-label / visually-hidden text>
- **Role:** <native, or the explicit role and why>
- **State communicated by:** <aria-* attributes>
- **Announced changes:** <what goes in a live region, politeness>
- **Nothing conveyed by colour alone:** <how status is also shown>
- **Touch target ≥ 44×44:** <how, at the sm size>

---

## Content

Every visible string, written out. This is the section that gets skipped and
costs the most later.

| Slot | String |
|---|---|
| label | |
| loading label | |
| disabled reason | |
| error, validation | |
| error, system | |
| empty, first-run | |
| empty, filtered | |
| success confirmation | |

Rules in `references/content.md`: verb + object, sentence case, no "Submit", no
"Something went wrong", errors say how to fix it.

---

## Overflow and robustness

- **Long label:** <truncate with title + copyable / wrap / two lines>
- **At 320px wide:** <what changes>
- **At 200% zoom:** <what changes>
- **Empty data:** <which empty state>
- **Slow response:** <under 150ms nothing · 150ms–1s inline · over 1s skeleton>

---

## Verification

```bash
python scripts/audit_ui.py <path to the component>
python scripts/tokens.py contrast --tokens assets/tokens/app.json
```

Both must exit 0. Then the eight manual checks from `references/components.md` §8:

- [ ] Keyboard only, complete the primary task
- [ ] Screen reader announces name, role, and state
- [ ] 200% zoom
- [ ] 320px wide
- [ ] Longest realistic string
- [ ] Disabled cannot be activated
- [ ] Rapid double-activation does not double-submit
- [ ] `prefers-reduced-motion` respected
