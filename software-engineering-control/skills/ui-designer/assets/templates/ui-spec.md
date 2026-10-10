# UI spec — Gate 5

The artifact the user approves **before** any code is written. Complete enough that
implementation is transcription, not invention.

Rewriting a spec costs a paragraph. Rewriting a component tree costs an afternoon.

Full protocol and a fully worked example in `references/spec-protocol.md`.

---

## 1. Purpose and success
From `assets/templates/ui-brief.md`. The one primary action, and what "done" means.

## 2. Users and context
Device, environment, frequency, expertise, assistive technology.

## 3. Scope
**In:** · **Out:** · **Later:**

## 4. Information architecture
The screens and how they connect. A list, plus a small ASCII map.

```
Requests list ──select──> Detail drawer ──approve──> confirm ──> list (toast)
      │
      └──filter──> filtered list ──none match──> filtered-empty state
```

## 5. Layout
Skeleton (one of the five in `references/layout.md` §3), container widths, what
scrolls and what is fixed, and the behaviour at each breakpoint: 320, 640, 768,
1024, 1280, 1536.

## 6. Style
The style system, the token file path, and any deliberate deviation **with its
justification**. One system, never blended.

## 7. Component inventory

| Component | Source | Variants | Riskiest state |
|---|---|---|---|
| | existing / new | | |

## 8. State matrices
One per interactive component and per view. Use
`assets/templates/component-spec.md`. This section is the bulk of the spec and it
is Gate 2 — a component listed above with no matrix here is not specified.

## 9. Data contract

| Field | Type | Format / unit | Empty | Overflow |
|---|---|---|---|---|

Volumes designed for: **0 · 1 · 10 · 10 000**. Longest realistic string:

## 10. Interaction and keyboard model
Tab order, shortcuts, focus rules on open/close/delete/route-change.

## 11. Content
**Every visible string.** Labels, buttons, all error copy, both empty states,
loading text, confirmations, toasts.

This is the section skipped most often and it costs the most: unwritten copy
becomes "Something went wrong" and "Submit" at implementation time.

## 12. Accessibility contract
The specific criteria this UI must meet and how each is met. Not "WCAG AA" — the
numbered criteria that this screen can plausibly fail, with the mitigation.

## 13. Performance budget
First paint, interaction latency, payload, and the row count at which the list
strategy changes.

## 14. Assumptions and open questions
Numbered, each with an owner, so the user can correct one cheaply.

---

## Completeness gate — 12 checks before showing this for approval

- [ ] The primary action is one action
- [ ] Every screen in §4 appears in §5
- [ ] Every component in §7 has a matrix in §8
- [ ] Every interactive element has all ten element states
- [ ] Every view has empty, loading, error, and too-much-data
- [ ] **Every string in §11 is written**, including both empty states
- [ ] All four data volumes are answered
- [ ] The longest realistic string is stated
- [ ] The token file exists and `tokens.py contrast` exits 0
- [ ] One style system
- [ ] Keyboard path to every action
- [ ] Assumptions are numbered

---

## From spec to code

Transcribe in this order: tokens → layout shell → static states → interaction →
async → edge cases → audit.

A deviation discovered during implementation goes **back into the spec**, not into
a code comment. The spec is what the next person reads.
