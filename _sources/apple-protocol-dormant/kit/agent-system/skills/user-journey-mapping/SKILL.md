---
name: user-journey-mapping
description: "Use when mapping how users reach and finish a task: entry points such as deep links, notifications, widgets or Spotlight, the states and decisions on the way, failure recovery, and cross-device continuation."
---

> Detailed compatibility reference. Start with `product-specification`; this retained card is not separately auto-discovered.

# User journey mapping

## Purpose

Map intent, entry points, system states, transitions, recovery, accessibility, and cross-device continuation while distinguishing observed journeys from assumptions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Map intent, entry points, system states, transitions, recovery, accessibility, and cross-device continuation while distinguishing observed journeys from assumptions.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- List every entry point (launch, deep link, push notification, widget, share sheet, Spotlight, Siri) and map the journey from each one that applies.
- Mark each step as observed, citing the research or analytics source, or as assumed; assumed steps become questions to validate.
- For each step record the user's goal, the system state, the decision they face, and where they can abandon the task.
- Map the unhappy paths (no network, expired session, permission denied, validation error) and how the user recovers without losing input.
- Walk each journey with VoiceOver, with keyboard or Switch Control only, and at the largest text size; a step that cannot be completed is a journey break.
- Cover continuation: starting on one device and finishing on another, or returning after the app was terminated, and whether progress is kept.
- Tie each pain point to a metric or acceptance criterion so the map drives work instead of sitting as documentation.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **User journey mapping** is checked.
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
Responsible persona: `ux-researcher`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
