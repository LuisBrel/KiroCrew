# Controlled Encrypted Real-User Pilot Runbook

## Objective

Validate the release candidate with a real encrypted LifeOS instance without putting personal content in pilot receipts. The explicit user operates the pilot; agents and automated tests cannot self-certify it.

## Preconditions

- Use a fresh external state directory and authenticated encrypted canonical store.
- Preserve the current verified source recovery archive.
- Do not enable live providers unless their deployment configuration and grants are deliberately reviewed.
- Use non-critical sample information for the first pass.

## Required checks

1. Encrypted store opens and closes successfully.
2. SQLite integrity check passes.
3. A verified encrypted backup is created.
4. Restore rehearsal succeeds into a separate target.
5. Temporary journal content is absent after close/reopen.
6. User-selected evidence persists with correct provenance.
7. A Luis-B correction preserves version history.
8. Lineage-aware erasure invalidates the intended derived records.
9. A connector grant is revoked and subsequent use fails closed.
10. Sealed data remains absent from ambient retrieval and browser views.
11. KCE capability state changes only from accepted user-produced evidence.
12. The instance closes and reopens cleanly after the full sequence.

## Recording

Use `runtime.pilot_protocol.PilotProtocol`. Record only bounded operational fields such as operation, object count, integrity result, duration, error class and artifact SHA-256. Do not place journal text, identity content, credentials or provider content in receipts.

## Pass criterion

All required checks must be recorded as `pass`, with no failed or blocked check. Any problem pauses final-release packaging until corrected and rerun.
