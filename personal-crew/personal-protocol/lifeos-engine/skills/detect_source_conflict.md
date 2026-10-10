# Detect Source Conflict

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Create an explicit conflict record for materially incompatible verified claims.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A conflict identifier with type, severity, summary, status and linked claims.

## Failure behavior

Do not hide or average away high-quality disagreement. Publication remains blocked while a material conflict is open.
