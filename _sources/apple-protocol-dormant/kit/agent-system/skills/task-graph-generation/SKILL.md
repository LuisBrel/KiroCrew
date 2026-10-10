---
name: task-graph-generation
description: "Use when breaking a goal into dependent tasks for several agents: an acyclic graph with file scopes, acceptance criteria, tests, reviewers, risks, and readiness gates."
---

> Detailed compatibility reference. Start with `agent-orchestration`; this retained card is not separately auto-discovered.

# Task graph generation

## Purpose

Create an acyclic dependency graph with capability assignments, exclusive file scopes, criteria, tests, reviewers, risks, and readiness gates.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Create an acyclic dependency graph with capability assignments, exclusive file scopes, criteria, tests, reviewers, risks, and readiness gates.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Build the graph as explicit nodes and edges and run a cycle check with a topological sort; a cycle or a dangling dependency fails generation.
- Give each node one capability owner, an exclusive write scope and a shared-read scope, and check that no two nodes that can run in parallel share an exclusive path.
- Attach to each node a concrete acceptance criterion and the command that proves it (test file, build target, lint rule), not a prose description.
- Mark readiness gates: a node becomes ready only when every predecessor is accepted, and a failed predecessor blocks its descendants instead of letting them run on stale inputs.
- Assign each node a reviewer who did not implement it, and record its main risk with a stop or rollback condition.
- Compute the critical path and the maximum parallel width, and check the plan fits the available agent slots and never has two nodes editing one shared file at once.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Task graph generation** is checked.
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
Responsible persona: `task-graph-planner`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
