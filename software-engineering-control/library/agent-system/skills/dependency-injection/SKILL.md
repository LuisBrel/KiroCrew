---
name: dependency-injection
description: Use when a task requires dependency injection; it provides a bounded, evidence-based procedure and explicit stop conditions.
---

> Detailed compatibility reference. Start with `software-architecture`; this retained card is not separately auto-discovered.

# Dependency injection

## Purpose

Inject clocks, UUIDs, storage, networking, analytics, schedulers, and external services through narrow protocols with production and test compositions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Inject clocks, UUIDs, storage, networking, analytics, schedulers, and external services through narrow protocols with production and test compositions.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Dependency injection** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `docs/sources/source-index.yaml` — official-source provenance and verification dates.
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `software-architect`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
