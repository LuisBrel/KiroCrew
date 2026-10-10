# Authentication and session security: deep checklist

## Design and correctness

- State the invariant that authentication and session security must preserve.
- Identify the authoritative data owner and each external boundary.
- List invalid, empty, interrupted, duplicate, stale, permission-denied, and recovery cases that apply.
- Confirm cancellation and retry behavior cannot duplicate an unsafe side effect.

## Review evidence

- Link every finding or change to a criterion, policy rule, or measured budget.
- Include a minimal reproduction, exact environment, expected result, actual result, and severity rationale.
- Check public API, persistence, contract, localization, accessibility, privacy, and rollout compatibility where the diff crosses those surfaces.

## Test procedure

1. Run the narrow deterministic test for the changed unit.
2. Run the containing package tests.
3. Run contract, UI, integration, device, security, or performance checks required by the task graph.
4. Retest resolved findings from a clean state.
5. Preserve logs without secrets and mark unavailable checks honestly.

## Failure patterns specific to this skill

A common failure is treating **protect credential handling, password storage, token rotation, revocation, expiry, replay resistance, rate limits, and account lifecycle without logging secrets.** as documentation rather than an enforceable behavior. Another is testing only the default state while leaving lifecycle, error, or permission transitions implicit. Reject evidence that cannot be reproduced or that relies on unreviewed generated prose.
