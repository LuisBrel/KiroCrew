# Backup State

- **Category:** core
- **Action level:** A1
- **Risk:** low
- **Status:** unavailable
- **External effect:** false
- **Explicit user required:** false

## Purpose


DEVELOPMENT-ONLY plaintext variant. Production use requires the `_encrypted` variant of this operation.
Backup state through the governed LifeOS dispatcher.

## Preconditions

The calling agent must have an explicit grant, required context must be available within its access profile, and structured inputs must validate.

## Output

A deterministic result or staged proposal with provenance, audit metadata, uncertainty where relevant, and no undeclared side effect.

## Failure behavior

Fail closed on unknown inputs, missing grants, sensitivity excess, stale approval, provider uncertainty or schema failure.
