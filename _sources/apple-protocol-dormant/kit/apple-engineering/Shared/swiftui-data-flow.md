# Swiftui Data Flow

**Last verified:** 2026-07-30  
**Status:** stable guidance; recheck within 90 days  
**Responsible persona:** Principal Apple Architect

## When to use

Use this guidance whenever a feature touches the relevant API, lifecycle, state, or distribution boundary. Assign one source of truth, keep view identity stable, and separate durable model state from transient presentation.

## When not to use

Do not introduce the mechanism only to follow a pattern. Prefer a simpler platform-native path when the product requirement, deployment target, data lifetime, or interaction budget does not need it.

## Correctness rules

1. Define the user-visible outcome, failure states, cancellation semantics, ownership, and availability before selecting an API.
2. Keep UI updates on the main actor and isolate mutable shared state. Cross isolation domains with `Sendable` values.
3. Make external effects protocol-based, observable, time-bounded, and replaceable by deterministic test adapters.
4. Preserve compatibility across current and previous major platform families through availability checks and tested fallbacks.
5. Minimize data, permissions, background time, energy, and irreversible state changes.

## Common failure modes

- Hidden synchronous work on the main actor or unbounded detached tasks.
- State duplicated across views, services, and persistence without a reconciliation owner.
- Retry of unsafe writes without idempotency, or silent conflict overwrite.
- UI that works at one device size but fails Dynamic Type, RTL, keyboard, reduced motion, or restoration.
- A build or release claim without an exact command and retained result artifact.

## Review checklist

- [ ] Acceptance criteria map to tests.
- [ ] Actor isolation, cancellation, and error mapping are explicit.
- [ ] Empty, loading, stale, partial, offline, denied, and server-failure states are covered where applicable.
- [ ] Localization, accessibility, privacy, performance, and platform adaptation were assessed.
- [ ] No unapproved entitlement, dependency, network destination, or stored secret was added.

## Test procedure

Run focused unit tests first, then integration and UI critical flows. Exercise cancellation, process restoration, unavailable service, large data, slow/offline transport, localization, Dynamic Type, VoiceOver/keyboard, Reduced Motion, and Increased Contrast as applicable. Capture toolchain, destination, command, exit code, and artifacts; mark unavailable steps explicitly.

## References

See `docs/sources/source-index.yaml` for canonical Apple and Swift sources, access dates, status, and affected areas.
