# Independent Review Packet

## Scope

This packet defines the external reviews required before a production-final LifeOS ZIP. Internal automated checks provide evidence but do not count as independent review.

## Accessibility and usability

Review keyboard-only operation, focus order, visible focus, landmarks, names/roles/states, screen-reader output, zoom/reflow, contrast, reduced motion, error recovery, comprehension of privacy controls and completion of onboarding, calibration, journal, KCE, life-graph and grant-revocation tasks.

## Localization

Review locale-sensitive dates, times, time zones, number formatting, text expansion, Unicode, translation readiness, right-to-left risk, plain-language clarity and culturally dependent assumptions.

## Privacy and security

Review encrypted-state handling, secret boundaries, authentication, same-origin/CSRF protection, confirmation and idempotency, sealed-data isolation, prompt-injection/taint boundaries, connector scopes, grant revocation, audit redaction, deletion propagation, backup/restore and package hygiene.

## Performance and reliability

Review startup, representative dashboard loads, bounded searches, long-running pilot stability, crash recovery, migration, backup/restore and behavior under unavailable providers.

## Required deliverable

The independent reviewer should produce dated findings with severity, reproduction steps, affected version, remediation status and an explicit release recommendation. Critical or high findings block production-final packaging.

## Current learning boundary — Phase 1 and Phase 2

As of 2026-08-23, learning-session ownership is intentionally split by
boundary: `/Users/luisbrel/Desktop/agents/learning-protocol` is the canonical
learner-side implementation, while this engine retains only shared KCE
curriculum/review primitives. The engine's former learning runtime, learning
session test, learning-session schemas and 15 unavailable learning skill
documents are removed. Seven former live learning contracts and those 15
unavailable contracts are recorded as 22 fail-closed retirement dispositions
in `config/release_scope.json`, all redirecting to learning-protocol.

Current machine evidence is in `reports/PHASE2_LEARNING_RETIREMENT.json` and
the 708-entry `MANIFEST.sha256`. Older release receipts that report 219 or
226 skills predate this retirement and must not be used as current catalog
evidence until the dependency-backed full preflight is rerun.
