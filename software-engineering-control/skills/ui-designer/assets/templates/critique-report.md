# Critique report — the output format for Mode F

A useful critique is ranked by user impact, and every finding names the concrete
situation where it fails. A finding without a reproducible situation is deleted.

Full rubric and the five lenses in `references/critique.md`.

---

## Before you write a single finding

Run the mechanical checks first, so no human review slot is spent on something a
script could have caught:

```bash
python scripts/audit_ui.py <path>
python scripts/tokens.py contrast --tokens assets/tokens/app.json
```

And get the intake, or the critique will be generic advice: the purpose brief, the
target archetype, the token file, and which states exist. Reviewing UI without
knowing what it is for produces a list of things that differ from your taste.

---

## Severity

| Level | Definition |
|---|---|
| **BLOCKER** | A user cannot complete the task, or it is accessibly untenable |
| **MAJOR** | A common path is degraded, or a state is unhandled |
| **MINOR** | Polish, or an inconsistency with the token system |
| **NOTE** | A judgment call worth raising once |

---

## The format

```
Critique — RequestReview screen, internal-admin, swiss-utility
Mechanical: audit_ui 3 ERROR 6 WARN · contrast 2 fail (see below)
Findings: 2 blocker · 4 major · 5 minor · 2 note

BLOCKER
1. Row actions are hover-only, so keyboard and touch users cannot approve.
   Where:     RequestTable.tsx:88, .row-actions { opacity: 0 }
   Fails when: a keyboard user tabs to a row — the Approve button is
              focusable but invisible, so focus lands on nothing they can see.
   Fix:       show actions on focus-within as well as hover, or make them
              always visible in a dedicated column.
   Lens:      interaction-states

2. text-muted on surface-raised is 2.9:1 — under the 4.5:1 floor (1.4.3).
   Where:     tokens/app.json, semantic.text-muted #9aa0aa
   Fails when: every secondary label on every card, for anyone with reduced
              contrast sensitivity or on a dim laptop screen outdoors.
   Fix:       darken to the neutral-600 step. Fix it in the token file, not in
              a component. tokens.py contrast will then pass.
   Lens:      accessibility

MAJOR
3. Filtered-to-nothing shows the first-run empty state, so a user with an
   active filter is told to "create your first request".
   Where:     RequestTable.tsx:142
   Fails when: filter status=denied on a set with no denials.
   Fix:       two distinct empty states; the filtered one shows the active
              filters and a Clear all. references/states.md section 4.
   Lens:      interaction-states

[... remaining findings, same shape ...]

FIX THESE FIRST
1. Finding 1 — blocks a whole class of user, one CSS change.
2. Finding 2 — one token value, fixes every screen at once.
3. Finding 3 — the most-hit confusing moment in the flow.

WHAT IS GOOD
- The table uses tabular figures and right-aligns amounts, so columns do not
  jitter when the data refreshes.
- Every destructive action is undoable rather than confirmed, which is the
  harder and better choice.
```

---

## The rules

- **Ranked, not exhaustive.** Forty unranked nitpicks get ignored entirely.
- **Every finding cites evidence** — a file and line, a selector, or a token name.
- **Every finding has a failure situation.** "Inconsistent spacing" is not a
  finding; "the 14px gap here against 16px everywhere else makes the third card
  look detached from its heading" is.
- **The fix is specific.** A value, a property, a token, or a named pattern.
- **"Fix these first" is three items.** Not the three worst — the three with the
  best ratio of impact to effort.
- **"What is good" is 2–3 specific items.** This is not padding: a critique with
  nothing good in it gets dismissed wholesale, and then none of it lands.
- **One lens owns each finding.** The same missing focus style can appear in three
  lenses; dedup rules are in `references/critique.md` §6.

## What not to do

Do not rewrite their product strategy. Do not moralize. Do not report a
deliberate deviation as a fault once it has been explained — note it once and move
on. Do not pad the count.
