# Detect Health Scope Boundary

- **Category:** health
- **Action level:** A1
- **Risk:** low
- **Status:** unavailable
- **External effect:** false
- **Explicit user required:** false

## Purpose

Dispatcher command `detect_health_scope_boundary` — detect health scope boundary. Requires: The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate. Produces: A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Preconditions

The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate.

## Output

A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Failure behavior

Fail closed on unknown inputs, missing grants, sensitivity excess, stale approval, provider uncertainty or schema failure.
