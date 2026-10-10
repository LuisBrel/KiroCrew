---
name: analytics-event-planning
description: "Use when adding or reviewing analytics events, property schemas, tracking plans, consent gating, or retention rules for product metrics and funnels."
---

> Detailed compatibility reference. Start with `privacy-compliance`; this retained card is not separately auto-discovered.

# Analytics event planning

## Purpose

Tie minimal events to product decisions, define bounded property allowlists, prohibit sensitive/free-text values, and establish validation and retention ownership.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Tie minimal events to product decisions, define bounded property allowlists, prohibit sensitive/free-text values, and establish validation and retention ownership.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Map every event to a named product decision or metric in the tracking plan; an event no one can tie to a decision is removed, not kept just in case.
- Define each property as an enum, bounded integer or boolean allowlist; reject free text, email, names, precise location and raw identifiers in the SDK wrapper, and test that a disallowed value is dropped.
- Gate emission on the user's consent state, and on App Tracking Transparency where cross-app tracking applies; verify no event fires before consent is resolved.
- Fix a naming convention (object_action, past tense) and a schema version per event; a renamed or retyped property without a version bump is a failure.
- Validate in a debug build with a local event inspector or the vendor's live debugger: the expected count per action, and no duplicates on retry or view re-render.
- Record retention period, owner and deletion path per event, and confirm the App Store privacy label and privacy manifest declare the collected data types.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Analytics event planning** is checked.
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
Responsible persona: `analytics-specialist`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
