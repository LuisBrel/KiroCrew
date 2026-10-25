---
name: implement
description: "Carry accepted work from plan to evidence: one coherent slice at a time, with checks, an independent review and the repository's own commit policy. Includes prototype mode, a throwaway build that answers a design question."
disable-model-invocation: true
---

# Implement

Use this once the work is accepted and a plan exists. It is the one delivery
coordinator for the request: other skills add a method, not a second plan. Read
`references/delivery-contract.md` before the first write. Before committing in a checkout
other sessions share, read `references/shared-checkout.md`; before a bulk write to a shared
store or handing over a function bundle, read `references/bulk-writes-and-bundles.md`.

## Steps

1. **Pin the starting point.** Record the repository, its HEAD, what is already
   changed, the scope you own and the acceptance checks. Reuse the plan you were
   given; do not plan again from zero.
2. **Choose the method for this slice:** test-first for new behaviour, a diagnosis
   pass for a defect (the `tdd` and `diagnosing-bugs` skills), or prototype
   mode while a design question is still open (below).
   Interfaces that were already agreed need no new agreement for each slice.
3. **Build one slice.** Change only the paths you own, run the checks that cover
   them, and write down each command, its exit code and what you saw. Leave every
   other change exactly as you found it.
4. **Get an independent review** from someone who did not write it
   (`code-reviewer-swe`, using the `code-review` skill), plus `security-review`
   when the slice crosses a trust boundary. A UI change also needs its behaviour
   seen in a browser, or a stated gap. You never sign off your own work.
5. **Report** what now works, the evidence, and what blocks the rest. Commit only
   when asked or when repository policy says so, staging the exact paths you
   changed. Push, publish and deploy are separate steps, each needing its own yes.

## Prototype mode

When a design question can only be answered by running something, build a
throwaway prototype first. Read `references/prototype.md`.

- When you build one, do not use real credentials, real data or a public server:
  use fake data and in-memory state, in a scratch folder the repository owns, and
  label it plainly as a prototype.
- When a prototype has answered its question, do not ship it as it is. Record the
  question, the assumptions, what you saw, the limits and the decision, then bring
  the useful part in through steps 1-5.
- Do not create or commit a branch for a prototype unless repository policy and
  the user both allow it. A repository that has only `main` stays that way.
