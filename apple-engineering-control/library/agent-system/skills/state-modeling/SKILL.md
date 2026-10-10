---
name: state-modeling
description: "Use when specifying screen or feature states: loading, empty, partial, stale, offline, permission-denied, validation and error states, cancellation, and restoration after backgrounding or relaunch."
---

> Detailed compatibility reference. Start with `product-specification`; this retained card is not separately auto-discovered.

# State modeling

## Purpose

Define mutually comprehensible loading, empty, populated, partial, stale, offline, permission, validation, failure, cancellation, and restoration transitions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Define mutually comprehensible loading, empty, populated, partial, stale, offline, permission, validation, failure, cancellation, and restoration transitions.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Model the states as one enum (for example `idle`, `loading`, `loaded(data)`, `empty`, `failed(error)`) rather than independent booleans that allow impossible combinations such as loading and failed at once.
- Write a transition table listing, for each state, the events it accepts and the state each leads to; an event with no defined transition is a gap.
- Specify content per state: the empty state says what to do next, the error state offers retry or recovery, and the stale state shows when data was last updated.
- Cover offline and permission-denied paths explicitly, including what happens when connectivity or permission comes back.
- Define cancellation: leaving the screen or starting a new request cancels the old one, and a late response can never overwrite newer state.
- Define restoration: which state survives backgrounding, termination and relaunch, and which is recomputed.
- Exercise every state with a preview or fixture and every transition with a unit test; a state no test can produce is unverified.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **State modeling** is checked.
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
Responsible persona: `specification-agent`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
