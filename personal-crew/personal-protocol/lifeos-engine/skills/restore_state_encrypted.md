# Restore State Encrypted

- **Category:** core
- **Action level:** A3
- **Risk:** high
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** true

## Purpose

Dispatcher command `restore_state_encrypted` — restore state encrypted. Requires: The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate. Produces: A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Preconditions

The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate.

## Output

A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Failure behavior

Fail closed on unknown inputs, missing grants, sensitivity excess, stale approval, provider uncertainty or schema failure.
