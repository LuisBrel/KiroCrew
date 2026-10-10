# ADR: Reference backend stack

- **Status:** Accepted
- **Date:** 2026-07-30
- **Decision owners:** Principal Apple Architect; Security and Privacy Reviewer

## Context

The system must be locally executable, bounded, reviewable, packageable, and honest about unavailable Apple or production environments. It must preserve explicit trust boundaries while supporting parallel product delivery.

## Decision

Use a dependency-light Swift core and optional Vapor production adapter with PostgreSQL and optional Redis.

## Consequences

Core behavior validates without Docker/network; production framework adoption is pinned and replaceable. The decision is enforced through repository validation, tests, manifests, and handoff evidence rather than documentation alone.

## Alternatives considered

A fully hosted control plane, unrestricted shell agents, duplicated standalone repositories, and implicit configuration were rejected because they increase credential, drift, recovery, and provenance risk.

## Verification

Run the related unit/integration gates and inspect `docs/reports/QUALITY_GATE_REPORT.json`. Revisit when an official source changes compatibility or the decision no longer meets measurable acceptance criteria.
