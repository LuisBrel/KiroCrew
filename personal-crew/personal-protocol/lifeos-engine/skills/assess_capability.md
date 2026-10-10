# Assess Capability

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Evaluate evidence against one level of the human capability ladder.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A capability assessment and an updated capability state only when evidence supports the target level.

## Failure behavior

No advancement from exposure, model output, self-report alone or opening a digest. Failed higher-level attempts must not erase a previously demonstrated lower level.
