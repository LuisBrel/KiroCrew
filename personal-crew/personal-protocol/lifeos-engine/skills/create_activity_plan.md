# Create Activity Plan

- **Category:** health
- **Action level:** A2
- **Risk:** medium
- **Status:** unavailable
- **External effect:** false
- **Explicit user required:** false

## Purpose

Dispatcher command `create_activity_plan` — create activity plan. Requires: The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate. Produces: A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Preconditions

The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate.

## Output

A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Failure behavior

Fail closed on unknown inputs, missing grants, sensitivity excess, stale approval, provider uncertainty or schema failure.
