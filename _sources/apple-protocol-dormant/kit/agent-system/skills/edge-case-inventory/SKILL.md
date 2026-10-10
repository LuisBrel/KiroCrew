---
name: edge-case-inventory
description: "Use when specifying or reviewing a feature for boundary inputs, double taps, concurrent edits, interrupted work, permission changes, long localized strings, or old data formats."
---

> Detailed compatibility reference. Start with `product-specification`; this retained card is not separately auto-discovered.

# Edge-case inventory

## Purpose

Systematically enumerate boundary inputs, repeated actions, concurrency, interrupted work, lifecycle changes, permission shifts, localization expansion, and data incompatibility.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Systematically enumerate boundary inputs, repeated actions, concurrency, interrupted work, lifecycle changes, permission shifts, localization expansion, and data incompatibility.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Enumerate input boundaries for every field: empty, whitespace only, maximum length plus one, emoji and combining characters, right-to-left text, and negative, zero and overflowing numbers.
- Cover repeated and racing actions: double-tap submit, retry while the first request is in flight, two devices editing the same record, and offline edits that sync later.
- Interrupt work at each stage: app backgrounded or terminated mid-save, network lost mid-upload, a write failing on low storage; each needs a defined recovery outcome.
- Change permissions and state mid-flow: the user revokes location, photos or notifications, signs out, or loses access to a shared item while the screen is open.
- Test with pseudo-localization and long languages such as German and Finnish, the largest Dynamic Type size, and right-to-left layout.
- Load data written by the previous app version and by a newer one, plus records with corrupt or missing optional fields; a crash or silent data loss is a failure.
- Record each case as a row with its expected behavior and the test that covers it; a case without an expected behavior is an open question, not coverage.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Edge-case inventory** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `product-manager`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
