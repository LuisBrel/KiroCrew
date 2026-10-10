# Create Research Grant

- **Category:** research

- **Status:** implemented

## Purpose

Explicit-user creation of a bounded read-only research grant for one registered agent.

## Boundary

- Operates through the governed LifeOS service and dispatcher boundary.
- Stores no credentials or raw external-content payloads in audit traces.
- Does not convert research content into personal evidence or Luis-B identity.
- External research content remains tainted until separately verified and synthesized.