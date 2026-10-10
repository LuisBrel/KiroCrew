---
name: implement
description: "Coordinate accepted work through scoped implementation, testing, independent review and evidence; respects repository commit policy."
disable-model-invocation: true
---

# Delivery coordinator

Read `references/delivery-contract.md`. This is the only implementation
coordinator for the request; specialist skills supply modes, not rival plans.

1. Resolve repository identity/HEAD, scope, existing changes, requirements and
   acceptance criteria. Reuse the accepted planning context; do not restart it.
2. Select the narrow method: `tdd` for test-first slices, `diagnosing-bugs` for
   defects, `prototype` for a genuinely unresolved design question. Existing
   approved seams need not be re-approved every cycle.
3. Implement one coherent slice, run its relevant checks, and preserve unrelated
   changes. Record commands, exit codes and observed outcomes.
4. Request independent `code-review`; add `security-review` when applicable.
   Browser changes still require observed behavior through an authorized browser
   or an explicit coverage gap; the retired Browser QA skill must not be invoked. The implementer does not certify its own output.
5. Report completed behavior, evidence and blockers. Commit only when requested
   or covered by repository policy, staging exact intended paths. Pushing,
   publishing and deployment are distinct actions, never implicit completion.
