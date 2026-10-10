# Create Plan

- **Category:** runtime
- **Action level:** A2
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Dispatcher command `create_plan` — create Plan. Requires: The caller must have an explicit role grant. Inputs are schema checked, privacy ceilings apply, and sealed or raw-journal data is never returned ambiently. Produces: A deterministic, auditable result. No unlisted external side effect is permitted.

## Preconditions

The caller must have an explicit role grant. Inputs are schema checked, privacy ceilings apply, and sealed or raw-journal data is never returned ambiently.

## Output

A deterministic, auditable result. No unlisted external side effect is permitted.

## Failure behavior

Fail closed on missing grants, invalid schemas, sensitivity excess, stale approval, unavailable providers, or ambiguous authority.
