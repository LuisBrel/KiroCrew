# Build Weekly Plan

- **Category:** goals
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Dispatcher command `build_weekly_plan` — execute `build_weekly_plan`. Requires: The calling role must hold the skill grant, remain within its action ceiling and access profile, and satisfy any explicit-user or source-lineage requirement. Produces: A schema-enforced canonical result with bounded provenance and no undeclared external side effect.

## Preconditions

The calling role must hold the skill grant, remain within its action ceiling and access profile, and satisfy any explicit-user or source-lineage requirement.

## Output

A schema-enforced canonical result with bounded provenance and no undeclared external side effect.

## Failure behavior

Fail closed on unknown objects, missing lineage, stale state, identity impersonation, insufficient sensitivity access or missing explicit user authorization.
